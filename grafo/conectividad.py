"""UPZ alcanzables en TransMilenio troncal desde cada UPZ, sin transbordo y con un transbordo.

    python grafo/conectividad.py
    python grafo/conectividad.py --min-viajes 5      # ignora patrones con menos de 5 viajes al día

Usa los recorridos reales de cada servicio en día hábil (servicio_paradas.csv: un patrón = una secuencia
de paradas en un sentido). Desde una UPZ se puede abordar en cualquier estación a 800 m o menos (tabla
puente) y bajarse en cualquier parada posterior del mismo patrón (que no sea una estación de la propia UPZ). Un transbordo es bajarse y abordar otro
patrón en la misma estación o al otro lado del transbordo a pie (AV. Jiménez, 164 m). Una UPZ B es
alcanzable desde A si alguna estación a 800 m de B es una parada a la que se llega así.

Escribe tablas/upz_alcanzables.csv, una fila por UPZ (las 116 zonas; las 28 sin estación cerca quedan en 0):
  upz_directas, upz_1_transbordo, upz_2_transbordos   UPZ distintas alcanzables (acumulado: "1" es con 0 o 1)
  pct_directas, pct_1_transbordo                      sobre las 115 UPZ restantes de Bogotá
  pct_poblacion_1_transbordo                          población 2023 de las UPZ alcanzables con hasta un
                                                      transbordo sobre la población de las demás UPZ urbanas
Es el insumo del componente "UPZ alcanzables con un transbordo" que el plan proponía para el índice de déficit.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from pathlib import Path

import pandas as pd

from red_comun import RED, TABLAS, accesos, grafo_estaciones, leer, zonas as leer_zonas


def patrones(carpeta: Path, min_viajes: int) -> dict[str, list[str]]:
    sp = leer(carpeta, "servicio_paradas.csv")
    sp = sp[sp["viajes_dia"].astype(int) >= min_viajes].copy()
    sp["orden"] = sp["orden"].astype(int)
    return {p: list(g.sort_values("orden")["estacion_id"]) for p, g in sp.groupby("patron_id")}


def alcance_directo(pats: dict[str, list[str]]) -> dict[str, set[str]]:
    """Estación -> paradas a las que se llega sin transbordo (posteriores en algún patrón que para en ella)."""
    r: dict[str, set[str]] = defaultdict(set)
    for paradas in pats.values():
        for i, s in enumerate(paradas):
            r[s].update(paradas[i + 1:])
    return r


def calcular(carpeta: Path, min_viajes: int = 1, poblacion: Path | None = None) -> tuple[pd.DataFrame, int]:
    G = grafo_estaciones(carpeta)
    pats = patrones(carpeta, min_viajes)
    directo = alcance_directo(pats)
    # Dónde se puede volver a abordar al bajarse en t: la misma estación y el otro lado de un transbordo a pie
    abordar = {t: {t} | {u for u in G.neighbors(t) if G.edges[t, u]["tipo"] == "transbordo"} for t in G.nodes}

    def siguiente(paradas: set[str]) -> set[str]:
        out = set(paradas)
        for t in paradas:
            for b in abordar.get(t, {t}):
                out |= directo.get(b, set())
        return out

    acc = accesos(carpeta)
    z = leer_zonas(carpeta)
    upz_de = defaultdict(set)                      # estación -> UPZ que la tienen a 800 m
    for zona, est in acc.items():
        for e in est:
            upz_de[e].add(zona)
    pob = {}
    if poblacion is not None and Path(poblacion).exists():
        pt = pd.read_csv(poblacion, dtype={"upz_codigo": str})
        pob = dict(zip(pt["upz_codigo"], pt["poblacion_2023"]))

    filas = []
    n_otras = len(z) - 1
    for r in z.itertuples():
        origen = set(acc.get(r.upz_codigo, {}))
        r0 = set().union(*(directo.get(s, set()) for s in origen)) if origen else set()
        r1 = siguiente(r0)
        r2 = siguiente(r1)
        # Solo cuentan las paradas a las que se llega viajando (no las estaciones de la propia UPZ, a las que
        # se volvería en un viaje de ida y vuelta).
        alc = [{w for e in paradas - origen for w in upz_de[e]} - {r.upz_codigo} for paradas in (r0, r1, r2)]
        pob_otras = sum(v for k, v in pob.items() if k != r.upz_codigo)
        filas.append({
            "upz_codigo": r.upz_codigo, "nombre": r.nombre, "estaciones_800m": len(origen),
            "upz_directas": len(alc[0]), "upz_1_transbordo": len(alc[1]), "upz_2_transbordos": len(alc[2]),
            "pct_directas": round(100 * len(alc[0]) / n_otras, 1),
            "pct_1_transbordo": round(100 * len(alc[1]) / n_otras, 1),
            "pct_poblacion_1_transbordo": round(100 * sum(pob.get(w, 0) for w in alc[1]) / pob_otras, 1) if pob_otras else None,
        })
    orden = lambda s: s.str.replace("UPR", "100", regex=False).astype(int)   # UPZ 1..117 y luego UPR1..UPR5
    return pd.DataFrame(filas).sort_values("upz_codigo", key=orden), len(pats)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--red", default=str(RED))
    p.add_argument("--salida", default=str(TABLAS / "upz_alcanzables.csv"))
    p.add_argument("--min-viajes", type=int, default=1, help="viajes diarios mínimos de un patrón para contarlo")
    p.add_argument("--poblacion", default=str(TABLAS / "poblacion_upz_2023.csv"))
    a = p.parse_args()
    out, n_pat = calcular(Path(a.red), a.min_viajes, Path(a.poblacion))
    out.to_csv(a.salida, index=False)

    con = out[out["estaciones_800m"] > 0]
    print(f"{n_pat} patrones de servicio con >= {a.min_viajes} viajes al día · {len(out)} UPZ ({len(con)} con estación) -> {a.salida}")
    for c in ["upz_directas", "upz_1_transbordo", "upz_2_transbordos"]:
        print(f"  {c:18s} en las UPZ con estación: mediana {con[c].median():.0f}, mínimo {con[c].min()}, máximo {con[c].max()} "
              f"(de {len(con) - 1} UPZ con estación)")
    pd.set_option("display.width", 140)
    cols = ["upz_codigo", "nombre", "estaciones_800m", "upz_directas", "upz_1_transbordo", "pct_poblacion_1_transbordo"]
    print("\nUPZ con estación que menos UPZ alcanzan sin transbordo:")
    print(con.sort_values(["upz_directas", "upz_1_transbordo", "upz_codigo"]).head(10)[cols].to_string(index=False))
    print("\nLas que más alcanzan sin transbordo:")
    print(con.sort_values(["upz_directas", "upz_codigo"], ascending=[False, True]).head(5)[cols].to_string(index=False))


if __name__ == "__main__":
    main()
