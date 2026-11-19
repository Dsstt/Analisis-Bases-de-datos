"""Convierte el GTFS de TransMilenio (corte 2023-08-30) en los CSV del grafo de la red troncal.

    python grafo/gtfs_a_csv.py
    python grafo/gtfs_a_csv.py --gtfs data/red/crudo/gtfs_2023 --zonas data/crudo_eodh/03_Zonificacion --salida data/red/limpio

Reglas (anotadas en docs/decisiones.md):
  - Solo la agencia 1 (Transmilenio-Troncal) y servicios de día hábil (lunes a viernes).
  - Cada vagón (parada hija) se agrupa en su estación madre (location_type = 1).
  - Conexiones físicas: pares de estaciones consecutivas en algún viaje. Los servicios expresos
    que se saltan estaciones no crean atajos: su paso se reparte entre los tramos físicos que recorren
    (por patrones con paradas intermedias o, si no los hay, por una cadena de tramos <= 1,35 veces más larga).
  - Troncal = primer dígito del código de estación (zona troncal de TransMilenio).
  - Transbordo = estaciones de troncales distintas a menos de 200 m sin conexión directa (AV. Jiménez:
    164 m entre la estación de la Calle 13 y la de la Caracas).
  - Zonas = UTAM de la encuesta (en Bogotá, UTAM N = UPZ N; incluye las UPR).
  - Tabla puente = estaciones dentro de la zona o a menos de 800 m de su borde.

Salida en --salida: troncales.csv, estaciones.csv, estacion_troncal.csv, conexiones.csv, upz.csv,
zona_estacion.csv (formato de grafo/README.md) y servicio_paradas.csv (paradas de cada servicio, para
el análisis de conectividad; no se carga en Neo4j).
"""
import argparse
import zipfile
from collections import defaultdict, deque
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
TRONCALES = {
    "1": "Calle 13, Eje Ambiental y Carrera 10", "2": "Autopista Norte", "3": "Suba", "4": "Calle 80",
    "5": "Américas", "6": "Calle 26", "7": "NQS", "8": "Tunal", "9": "Caracas",
}
MAX_TRANSBORDO_M, MAX_PUENTE_M, ALFA = 200, 800, 1.35


def abrir(gtfs: Path, nombre: str, **kw):
    if gtfs.suffix == ".zip":
        return pd.read_csv(zipfile.ZipFile(gtfs).open(nombre), dtype=str, **kw)
    return pd.read_csv(gtfs / nombre, dtype=str, **kw)


def limpiar(s: pd.Series) -> pd.Series:
    return s.str.replace(r"\s+", " ", regex=True).str.strip()


def leer_utam(zonas: Path) -> gpd.GeoDataFrame:
    """Lee el shapefile de UTAM desde una carpeta (extraído o como .zip de la publicación SIMUR) o un .zip directo."""
    def desde_zip(z):
        interno = next(n for n in zipfile.ZipFile(z).namelist() if n.lower().endswith(".shp"))
        return gpd.read_file(f"zip://{z}!{interno}")
    if zonas.suffix == ".zip":
        return desde_zip(zonas)
    shp = next(zonas.glob("**/UTAM*.shp"), None)
    if shp:
        return gpd.read_file(shp)
    z = next((f for f in zonas.glob("**/*.zip") if "UTAM" in f.name.upper()), None)
    if z is None:
        raise SystemExit(f"No encuentro el shapefile de UTAM en {zonas}")
    return desde_zip(z)


def main(a):
    gtfs, salida = Path(a.gtfs), Path(a.salida)
    salida.mkdir(parents=True, exist_ok=True)

    # 1. Rutas troncales y viajes de día hábil
    rutas = abrir(gtfs, "routes.txt")
    rutas = rutas[rutas["agency_id"] == "1"]
    cal = abrir(gtfs, "calendar.txt")
    habil = cal[(cal[["monday", "tuesday", "wednesday", "thursday", "friday"]] == "1").all(axis=1)]["service_id"]
    viajes = abrir(gtfs, "trips.txt")
    viajes = viajes[viajes["route_id"].isin(rutas["route_id"]) & viajes["service_id"].isin(habil)]
    viajes = viajes.merge(rutas[["route_id", "route_short_name"]], on="route_id")
    ids = set(viajes["trip_id"])
    print(f"Rutas troncales: {len(rutas)} · servicios: {rutas['route_short_name'].nunique()} · viajes de día hábil: {len(ids):,}")

    # 2. Paradas -> estación madre
    paradas = abrir(gtfs, "stops.txt")
    est = paradas[paradas["location_type"] == "1"].copy()
    madre = paradas.set_index("stop_id")["parent_station"].dropna().to_dict()
    madre.update({s: s for s in est["stop_id"]})

    # 3. stop_times por partes (563 MB): solo viajes troncales
    trozos = []
    for ch in abrir(gtfs, "stop_times.txt", usecols=["trip_id", "stop_id", "stop_sequence"], chunksize=2_000_000):
        trozos.append(ch[ch["trip_id"].isin(ids)])
    st = pd.concat(trozos)
    st["stop_sequence"] = st["stop_sequence"].astype(int)
    st["estacion"] = st["stop_id"].map(madre)
    sin_madre = st["estacion"].isna().mean()
    st = st.dropna(subset=["estacion"]).sort_values(["trip_id", "stop_sequence"])

    # 4. Patrones únicos de paradas por viaje (sin repetir estación consecutiva)
    seq = st.groupby("trip_id")["estacion"].agg(list).map(lambda l: tuple(x for i, x in enumerate(l) if i == 0 or x != l[i - 1]))
    pat = (viajes.set_index("trip_id").assign(patron=seq).dropna(subset=["patron"])
           .groupby(["route_id", "route_short_name", "patron"]).size().rename("viajes").reset_index())
    print(f"Patrones de paradas distintos: {len(pat)} · paradas sin estación madre: {sin_madre:.2%}")

    # Coordenadas de las estaciones en metros (EPSG:3116)
    gx = gpd.GeoSeries(gpd.points_from_xy(est["stop_lon"].astype(float), est["stop_lat"].astype(float)),
                       index=est["stop_id"], crs=4326).to_crs(3116)
    dist = lambda u, v: gx[u].distance(gx[v])

    # 5. Tramos físicos: un par consecutivo es atajo si otro patrón va de a a b pasando por estaciones intermedias
    pares = defaultdict(set)
    for _, r in pat.iterrows():
        for x, y in zip(r.patron, r.patron[1:]):
            pares[frozenset((x, y))].add(r.route_short_name)
    lejanos = set()
    for p in pat["patron"]:
        pos = {e: i for i, e in enumerate(p)}
        for par in pares:
            x, y = tuple(sorted(par))
            if x in pos and y in pos and abs(pos[x] - pos[y]) > 1:
                lejanos.add(par)
    fisicos = {par: s for par, s in pares.items() if par not in lejanos}
    vecinos = defaultdict(set)
    for par in fisicos:
        x, y = tuple(sorted(par))
        vecinos[x].add(y); vecinos[y].add(x)

    def camino(x, y):
        prev, q = {x: None}, deque([x])
        while q:
            n = q.popleft()
            if n == y:
                break
            for m in sorted(vecinos[n]):
                if m not in prev:
                    prev[m] = n; q.append(m)
        if y not in prev:
            return None
        out = [y]
        while out[-1] != x:
            out.append(prev[out[-1]])
        return out[::-1]

    atajos_sin_camino = 0
    for par in sorted(lejanos, key=lambda q: tuple(sorted(q))):
        x, y = tuple(sorted(par))
        c = camino(x, y)
        if c is None:                                   # no hay ruta física alternativa: se conserva
            fisicos[par] = set(pares[par]); atajos_sin_camino += 1
            vecinos[x].add(y); vecinos[y].add(x)
            continue
        for u, v in zip(c, c[1:]):                      # el expreso pasa por estos tramos sin parar
            fisicos[frozenset((u, v))] |= pares[par]
    # 5b. Expresos que no tienen un patrón paralelo con paradas intermedias: si existe otra cadena de
    #     tramos entre sus extremos de longitud <= ALFA veces la distancia directa, el tramo es un atajo.
    import networkx as nx
    G = nx.Graph()
    for par in sorted(fisicos, key=lambda q: tuple(sorted(q))):
        x, y = tuple(sorted(par))
        G.add_edge(x, y, w=dist(x, y))
    podados = 0
    for par in sorted(list(fisicos), key=lambda q: (-G.edges[tuple(sorted(q))]["w"], tuple(sorted(q)))):
        x, y = tuple(sorted(par))
        d = G.edges[x, y]["w"]
        G.remove_edge(x, y)
        try:
            c = nx.shortest_path(G, x, y, weight="w")
            largo = nx.path_weight(G, c, "w")
        except nx.NetworkXNoPath:
            c, largo = None, np.inf
        if c is not None and largo <= ALFA * d:
            for u, v in zip(c, c[1:]):
                fisicos[frozenset((u, v))] |= fisicos[par]
            del fisicos[par]; podados += 1
        else:
            G.add_edge(x, y, w=d)
    print(f"Pares consecutivos: {len(pares)} · atajos repartidos: {len(lejanos) - atajos_sin_camino + podados} · tramos físicos: {len(fisicos)}")

    # 6. Estaciones usadas, troncal por código, coordenadas
    usadas = set().union(*fisicos)
    est = est[est["stop_id"].isin(usadas)].copy()
    est["estacion_id"] = est["stop_code"].str.strip()
    est["nombre"] = limpiar(est["stop_name"])
    est["troncal_id"] = "T" + est["estacion_id"].str[0]
    est["lon"], est["lat"] = est["stop_lon"].astype(float), est["stop_lat"].astype(float)
    g = gpd.GeoDataFrame(est, geometry=gpd.points_from_xy(est["lon"], est["lat"]), crs=4326).to_crs(3116)
    cod = g.set_index("stop_id")["estacion_id"].to_dict()
    xy = g.set_index("estacion_id").geometry
    tron = g.set_index("estacion_id")["troncal_id"].to_dict()

    # 7. Orden de las estaciones dentro de cada troncal (recorrido desde un extremo)
    filas_et = []
    for t, d in g.groupby("troncal_id"):
        miembros = set(d["estacion_id"])
        vec = {m: [cod[n] for n in vecinos[s] if cod.get(n) in miembros] for s, m in zip(d["stop_id"], d["estacion_id"])}
        orden, vistos = [], set()
        for inicio in sorted(miembros, key=lambda m: (len(vec[m]), m)):
            if inicio in vistos:
                continue
            def lejano(o):
                dist, q = {o: 0}, deque([o])
                while q:
                    n = q.popleft()
                    for m in vec[n]:
                        if m not in dist:
                            dist[m] = dist[n] + 1; q.append(m)
                return max(dist, key=lambda k: (dist[k], k)), dist
            extremo, _ = lejano(inicio)
            pila = [extremo]
            while pila:                                  # recorrido en profundidad desde el extremo
                n = pila.pop()
                if n in vistos:
                    continue
                vistos.add(n); orden.append(n)
                pila.extend(sorted((m for m in vec[n] if m not in vistos), reverse=True))
        filas_et += [(e, t, i) for i, e in enumerate(orden, 1)]

    # 8. Conexiones consecutivas + transbordos
    con = []
    for par, servs in fisicos.items():
        x, y = sorted(cod[s] for s in par)
        con.append((x, y, tron[x], round(xy[x].distance(xy[y]), 1), "consecutiva", "|".join(sorted(servs))))
    conectados = {frozenset((c[0], c[1])) for c in con}
    ids_e = list(xy.index)
    for i, x in enumerate(ids_e):
        for y in ids_e[i + 1:]:
            d = xy[x].distance(xy[y])
            if d < MAX_TRANSBORDO_M and tron[x] != tron[y] and frozenset((x, y)) not in conectados:
                con.append((x, y, "", round(d, 1), "transbordo", ""))

    # 9. Zonas (UTAM de la encuesta) y tabla puente
    z = leer_utam(Path(a.zonas)).to_crs(3116)
    z = z[z["MUNCodigo"] == 11001].copy()
    z["upz_codigo"] = z["UTAM"].str.replace(r"^UTAM0*", "", regex=True).str.replace(r"^UPR0*", "UPR", regex=True)
    eq_p = RAIZ / "tablas" / "equivalencia_zat_utam_upl.csv"
    upl = {}
    if eq_p.exists():
        eq = pd.read_csv(eq_p, dtype=str)
        eq["c"] = eq["utam"].str.replace(r"^UTAM0*", "", regex=True).str.replace(r"^UPR0*", "UPR", regex=True)
        upl = eq.groupby("c")["upl"].agg(lambda s: s.mode().iat[0]).to_dict()
    z["upl"] = z["upz_codigo"].map(upl).fillna("")
    z["nombre"] = limpiar(z["UTAMNombre"].str.title())
    puente = []
    for _, r in z.iterrows():
        d = xy.distance(r.geometry)
        for e, dist in d[d <= MAX_PUENTE_M].items():
            puente.append((r.upz_codigo, e, round(float(dist), 1)))

    # 10. Paradas de cada servicio (para conectividad con un transbordo)
    sp = [(r.route_short_name, r.route_id, i, cod[s]) for _, r in pat.iterrows() for i, s in enumerate(r.patron, 1) if s in cod]

    # 11. Escribir
    pd.DataFrame([(t, TRONCALES.get(t[1], t)) for t in sorted(set(tron.values()))], columns=["troncal_id", "nombre"]).to_csv(salida / "troncales.csv", index=False)
    est[["estacion_id", "nombre", "lon", "lat"]].sort_values("estacion_id").to_csv(salida / "estaciones.csv", index=False)
    pd.DataFrame(filas_et, columns=["estacion_id", "troncal_id", "orden"]).to_csv(salida / "estacion_troncal.csv", index=False)
    pd.DataFrame(con, columns=["origen_id", "destino_id", "troncal_id", "distancia_m", "tipo", "servicios"]).to_csv(salida / "conexiones.csv", index=False)
    z[["upz_codigo", "nombre", "upl"]].sort_values("upz_codigo").to_csv(salida / "upz.csv", index=False)
    pd.DataFrame(puente, columns=["upz_codigo", "estacion_id", "distancia_m"]).to_csv(salida / "zona_estacion.csv", index=False)
    pd.DataFrame(sp, columns=["servicio", "ruta_id", "orden", "estacion_id"]).to_csv(salida / "servicio_paradas.csv", index=False)

    n_tr = sum(c[4] == "transbordo" for c in con)
    print(f"Estaciones: {len(est)} · troncales: {len(set(tron.values()))} · conexiones consecutivas: {len(con) - n_tr} · transbordos: {n_tr}")
    print(f"Zonas: {len(z)} · zonas con al menos una estación a {MAX_PUENTE_M} m: {len({p[0] for p in puente})} · filas de la tabla puente: {len(puente)}")
    print(f"Archivos escritos en {salida}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--gtfs", default=str(RAIZ / "data/red/crudo/gtfs_2023"), help="carpeta o .zip del GTFS")
    p.add_argument("--zonas", default=str(RAIZ / "data/crudo_eodh/03_Zonificacion"), help="carpeta o .zip con el shapefile de UTAM")
    p.add_argument("--salida", default=str(RAIZ / "data/red/limpio"))
    main(p.parse_args())
