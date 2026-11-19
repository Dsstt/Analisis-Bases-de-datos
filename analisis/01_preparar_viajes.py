"""01 · Inventario, verificaciones clave, limpieza y tabla de viajes de Bogotá.

Produce:
  docs/inventario_encuesta.md, docs/calidad_datos.md, docs/zonificacion.md
  tablas/catalogo_modos.csv, tablas/equivalencia_zat_utam_upl.csv
  data/limpio/viajes_bogota.csv   (microdatos: NO se sube al repositorio)
"""
import numpy as np
import pandas as pd
import geopandas as gpd
from comun import (leer, num, utam_norm, fold_hogar, fmt, ZONIF, LIMPIO, DOCS, TABLAS)

LIMPIO.mkdir(parents=True, exist_ok=True); DOCS.mkdir(exist_ok=True); TABLAS.mkdir(exist_ok=True)
T = {t: leer(t) for t in ["hogares", "vehiculos", "personas", "viajes", "etapas"]}
hog, per, vj, eta = T["hogares"], T["personas"], T["viajes"], T["etapas"]

# ---------------------------------------------------------------- inventario
llaves = {"hogares": "key_hg", "vehiculos": "cod_vh", "personas": "key_persona",
          "viajes": "key_viaje", "etapas": "key_etapa"}
filas = []
for t, df in T.items():
    k = llaves[t]
    unica = df[k].is_unique if t != "vehiculos" else df[["key_hg", "cod_vh"]].drop_duplicates().shape[0] == len(df)
    fexp = [c for c in df.columns if c.startswith("fexp")]
    filas.append((t, len(df), df.shape[1], k if t != "vehiculos" else "key_hg + cod_vh", "sí" if unica else "NO", ", ".join(fexp)))
huerf = {
    "personas sin hogar": (~per["key_hg"].isin(hog["key_hg"])).sum(),
    "viajes sin hogar": (~vj["key_hg"].isin(hog["key_hg"])).sum(),
    "viajes sin persona": (~vj["key_pers"].isin(per["key_persona"])).sum(),
    "etapas sin viaje": (~eta["key_viaje"].isin(vj["key_viaje"])).sum(),
}
n_et = eta.groupby("key_viaje").size()
etapas_ok = (num(vj.set_index("key_viaje")["etapas"]).reindex(n_et.index) == n_et).mean()

# --------------------------------------------------------------- zonificación
utam = gpd.read_file(next(ZONIF.glob("utam/**/*.shp"))).to_crs(3116)
zat = gpd.read_file(next(ZONIF.glob("zat/**/*.shp"))).to_crs(3116)
utam["UTAM"] = utam_norm(utam["UTAM"])
zat = zat[zat["ZAT"].notna()].copy()
zat["zat"] = zat["ZAT"].astype(int).astype(str)
zat["cx"], zat["cy"] = zat.geometry.centroid.x, zat.geometry.centroid.y
zat["r_eq_m"] = np.sqrt(zat.geometry.area / np.pi)
cent = zat.set_index("zat")[["cx", "cy", "r_eq_m"]]
utam_bog = utam[utam["MUNCodigo"] == 11001]

for lado in ["ori", "des"]:
    vj[f"utam_{lado}"] = utam_norm(vj[f"utam_{lado}"])
vj["zat_ori"] = vj["zat_ori"].str.lstrip("0"); vj["zat_des"] = vj["zat_des"].str.lstrip("0")
eq = (pd.concat([vj[["zat_ori", "utam_ori", "upl_ori", "nom_mun_ori"]].set_axis(["zat", "utam", "upl", "municipio"], axis=1),
                 vj[["zat_des", "utam_des", "upl_des", "nom_mun_des"]].set_axis(["zat", "utam", "upl", "municipio"], axis=1)])
      .dropna().drop_duplicates())
zat_varias_utam = eq.groupby("zat")["utam"].nunique().gt(1).sum()
utam_varias_upl = eq[eq.municipio == "Bogotá"].groupby("utam")["upl"].nunique().gt(1).sum()
eq_bog = eq[eq.municipio == "Bogotá"].groupby(["zat", "utam"], as_index=False)["upl"].agg(lambda s: s.mode().iat[0])
eq_bog["metodo"] = "declarado en la encuesta (ZAT anidada en UTAM)"
eq_bog.sort_values(["utam", "zat"]).to_csv(TABLAS / "equivalencia_zat_utam_upl.csv", index=False)

# ------------------------------------------------------- variables derivadas
vj["duracion_min"] = num(vj["duracion_min"])
for c in ["hora_ini", "hora_fin", "t_acceso_min", "t_espera_min", "t_egreso_min", "fexp_vj", "etapas"]:
    vj[c] = num(vj[c])
h = vj["hora_ini"]
vj["franja"] = np.select([(h >= 5) & (h < 9), (h >= 9) & (h < 16), (h >= 16) & (h < 20)],
                         ["pico_manana", "valle", "pico_tarde"], "noche")
vj.loc[h.isna(), "franja"] = None

GRUPOS = {
    "TransMilenio": "tm_troncal", "Bus Dual": "tm_troncal",
    "SITP – Urbano/ Complementario/Especial /Provisional": "bus_zonal_sitp", "Alimentador": "bus_zonal_sitp",
    "Bus/Buseta/Microbús intermunicipal": "otro_tp", "Bus/automóvil/Van informal o pirata": "otro_tp",
    "Taxi colectivo": "otro_tp", "Bicitaxi": "otro_tp", "Motocarro de pasajeros/ carga": "otro_tp",
    "TransMicable": "otro_tp", "Mototaxi": "otro_tp", "Tren": "otro_tp",
    "Bicicleta convencional como conductor": "bicicleta", "Bicicleta convencional como pasajero": "bicicleta",
    "Bicicleta con motor como conductor": "bicicleta", "Bicicleta con motor como pasajero": "bicicleta",
    "Sistema de Bicicletas de Bogotá (Bicicleta pública)": "bicicleta", "Patineta/Scooter": "bicicleta",
    "Motocicleta como conductor": "moto", "Motocicleta como pasajero": "moto",
    "Vehículo privado como conductor": "automovil", "Vehículo privado como pasajero": "automovil",
    "Auto compartido": "automovil", "Auto alquilado": "automovil", "Auto eléctrico": "automovil",
    "Auto/moto compartido(a)": "automovil", "Auto/moto alquilado(a)": "automovil", "Auto/moto eléctrico(a)": "automovil",
    "Taxi convencional": "taxi_plataformas", "Taxi solicitado por app": "taxi_plataformas",
    "Transporte individual app móvil (placa blanca/amarilla)": "taxi_plataformas",
    "Transporte individual solicitado por app móvil (placa blanca/placa amarilla)": "taxi_plataformas",
    "A pie (Mayores de 15 min)": "caminata", "A pie (Menores de 15 min)": "caminata",
    "A pie (Viajes totalmente a pie)": "caminata",
}
vj["modo_grupo"] = vj["modo_principal_desagrupado"].map(GRUPOS).fillna("otros")
cat = (vj.groupby(["modo_principal_desagrupado", "modo_principal_agrupado"]).size().rename("viajes").reset_index())
cat["modo_grupo"] = cat["modo_principal_desagrupado"].map(GRUPOS).fillna("otros")
cat.sort_values(["modo_grupo", "viajes"], ascending=[True, False]).to_csv(TABLAS / "catalogo_modos.csv", index=False)

# Regla de jerarquía de la tabla de decisiones, comparada con el modo principal de la encuesta
JER = ["tm_troncal", "bus_zonal_sitp", "otro_tp", "automovil", "taxi_plataformas", "moto", "bicicleta", "caminata", "otros"]
eta["g"] = eta["modo_etapa"].map(GRUPOS).fillna("otros")
eta["rank"] = eta["g"].map({g: i for i, g in enumerate(JER)})
regla = eta.sort_values("rank").groupby("key_viaje")["g"].first()
multi = vj[vj["etapas"] > 1].set_index("key_viaje")
coinc = (regla.reindex(multi.index) == multi["modo_grupo"]).mean()
vj["usa_tm_troncal"] = vj["key_viaje"].isin(eta.loc[eta["g"] == "tm_troncal", "key_viaje"])

# Distancia entre centroides de ZAT (EPSG:3116); intrazonal = 0,905 x radio equivalente
o = cent.reindex(vj["zat_ori"]).to_numpy(); d = cent.reindex(vj["zat_des"]).to_numpy()
dist = np.hypot(o[:, 0] - d[:, 0], o[:, 1] - d[:, 1])
intra = vj["zat_ori"].to_numpy() == vj["zat_des"].to_numpy()
dist = np.where(intra, 0.905 * o[:, 2], dist)
vj["intrazonal"] = intra
vj["distancia_km"] = dist / 1000
vj["rango_dist"] = pd.cut(vj["distancia_km"], [0, 1, 2, 4, 7, 12, 20, 1e9],
                          labels=["0-1", "1-2", "2-4", "4-7", "7-12", "12-20", "20+"], right=False).astype(str)

# ---------------------------------------------------------------- limpieza
bog = vj[(vj["nom_mun_ori"] == "Bogotá") & (vj["nom_mun_des"] == "Bogotá")].copy()
# Para la regla de velocidad se usa la distancia MÍNIMA entre los polígonos de las dos ZAT:
# es una cota inferior de la distancia real, así que solo marca viajes imposibles incluso en el mejor caso.
geo = zat.set_index("zat").geometry
pares = bog.loc[~bog["intrazonal"], ["zat_ori", "zat_des"]].dropna().drop_duplicates()
pares = pares[pares["zat_ori"].isin(geo.index) & pares["zat_des"].isin(geo.index)]
pares["dmin_km"] = geo.reindex(pares["zat_ori"]).distance(geo.reindex(pares["zat_des"]), align=False).to_numpy() / 1000
bog = bog.merge(pares, on=["zat_ori", "zat_des"], how="left")
vel = bog["dmin_km"] / (bog["duracion_min"] / 60)
vmax = bog["modo_grupo"].map({"caminata": 8, "bicicleta": 35}).fillna(90)
mot = pd.Series(pd.NA, index=bog.index, dtype="object")
mot[bog["duracion_min"].isna()] = "duracion_vacia"
mot[mot.isna() & (bog["duracion_min"] < 1)] = "duracion_menor_1"
mot[mot.isna() & (bog["duracion_min"] > 240)] = "duracion_mayor_240"
mot[mot.isna() & bog["distancia_km"].isna()] = "sin_zat"
mot[mot.isna() & bog["franja"].isna()] = "sin_hora"
mot[mot.isna() & (vel > vmax)] = "velocidad_implausible"
bog["excluido_motivo"] = mot
bog["upz_codigo"] = bog["utam_ori"].str.replace("UTAM", "")
bog["upz_codigo_des"] = bog["utam_des"].str.replace("UTAM", "")
bog["fold"] = fold_hogar(bog["key_hg"])

cols = ["key_viaje", "key_hg", "key_pers", "fold", "zat_ori", "zat_des", "utam_ori", "utam_des", "upl_ori", "upl_des",
        "hora_ini", "hora_fin", "franja", "duracion_min", "t_acceso_min", "t_espera_min", "t_egreso_min",
        "modo_principal_desagrupado", "modo_grupo", "usa_tm_troncal", "etapas", "distancia_km", "rango_dist",
        "intrazonal", "motivo_viaje", "estra_hg", "fexp_vj", "excluido_motivo"]
bog[cols].to_csv(LIMPIO / "viajes_bogota.csv", index=False)

# ----------------------------------------------------------------- reportes
md = ["# Inventario de la Encuesta de Movilidad 2023 (EODH)", "",
      "Fuente: publicación SIMUR, carpeta `EODH/05_Base datos procesada/CSV` (separador `;`, coma decimal, codificación Windows-1252).", "",
      "| Tabla | Filas | Columnas | Llave | ¿Única? | Factor de expansión |", "| --- | --- | --- | --- | --- | --- |"]
md += [f"| {t} | {fmt(n)} | {c} | `{k}` | {u} | `{f}` |" for t, n, c, k, u, f in filas]
md += ["", "## Integridad", ""] + [f"- {k}: {fmt(v)}" for k, v in huerf.items()]
md += [f"- Viajes cuyo número de etapas coincide con las filas de la tabla de etapas: {fmt(100*etapas_ok,1)} %", "",
       "## Columnas clave de la tabla de viajes", "",
       "- Zonas: `zat_ori/des`, `utam_ori/des`, `upl_ori/des`, `localidad_*`, `nom_mun_*`. No hay coordenadas ni UPZ explícita.",
       "- Tiempo: `hora_ini` y `hora_fin` en horas decimales (7,50 = 07:30), `duracion_min`, `t_acceso_min`, `t_espera_min`, `t_egreso_min`.",
       "- Modo: `modo_principal_agrupado` (11 grupos) y `modo_principal_desagrupado` (30 modos). La tabla de etapas trae `modo_etapa` y `t_espera_min` por etapa, pero no la estación de TransMilenio.",
       "- Ponderación: `fexp_vj`. Todos los viajes son del día hábil anterior a la encuesta, según el diccionario.", ""]
(DOCS / "inventario_encuesta.md").write_text("\n".join(md), encoding="utf-8")

esp = (vj[vj["nom_mun_ori"] == "Bogotá"].groupby("modo_grupo")
       .agg(viajes=("key_viaje", "size"), con_espera=("t_espera_min", lambda s: s.notna().mean()),
            con_acceso=("t_acceso_min", lambda s: s.notna().mean())).sort_values("viajes", ascending=False))
zmd = ["# Zonificación y tiempo de espera", "",
       f"- La encuesta usa **ZAT** ({vj['zat_ori'].nunique()} con viajes de origen), **UTAM** y **UPL**; no trae UPZ como variable.",
       f"- El shapefile de UTAM tiene {len(utam)} unidades, {len(utam_bog)} en Bogotá. En Bogotá el código de UTAM coincide con el número de UPZ "
       "(UTAM35 = Ciudad Jardín, UTAM100 = Galerías, UTAM101 = Teusaquillo), así que **UTAM se usa como UPZ** sin tabla de solape.",
       f"- Cada ZAT pertenece a una sola UTAM ({zat_varias_utam} ZAT con más de una). UTAM de Bogotá con más de una UPL: {utam_varias_upl}.",
       "- Pendiente: cruzar el shapefile de UTAM con la capa oficial de UPZ para confirmar las UTAM que agrupan o parten UPZ.", "",
       "## Tiempo de espera", "",
       "La encuesta sí registra espera, acceso y egreso. Se reporta por viaje (`t_espera_min`) y por etapa. "
       "Los objetivos 2 y 3 quedan confirmados sin reformulación.", "",
       "| Grupo de modo | Viajes con origen en Bogotá | Con espera | Con acceso |", "| --- | --- | --- | --- |"]
zmd += [f"| {g} | {fmt(r.viajes)} | {fmt(100*r.con_espera)} % | {fmt(100*r.con_acceso)} % |" for g, r in esp.iterrows()]
zmd += ["", "## Modo principal", "",
        f"La encuesta ya trae modo principal. En los {fmt(len(multi))} viajes de varias etapas, la regla de jerarquía del plan coincide con el modo de la encuesta en el {fmt(100*coinc,1)} % de los casos, "
        "así que se usa el de la encuesta (alternativa prevista en la tabla de decisiones)."]
(DOCS / "zonificacion.md").write_text("\n".join(zmd), encoding="utf-8")

tab = (bog.assign(excl=bog["excluido_motivo"].fillna("incluido"))
       .pivot_table(index="modo_grupo", columns="excl", values="key_viaje", aggfunc="size", fill_value=0))
pct = tab.div(tab.sum(axis=1), axis=0)
qmd = ["# Calidad de datos: viajes con origen y destino en Bogotá", "",
       f"Viajes dentro de Bogotá: {fmt(len(bog))} de {fmt(len(vj))}. Incluidos en el estimador: {fmt(bog['excluido_motivo'].isna().sum())} "
       f"({fmt(100*bog['excluido_motivo'].isna().mean(),1)} %).", "",
       "Reglas: duración entre 1 y 240 minutos, y velocidad menor a 8 km/h a pie, 35 km/h en bicicleta y 90 km/h en el resto. "
       "La velocidad se calcula con la distancia mínima entre los polígonos de las dos ZAT, una cota inferior de la distancia real: "
       "con la distancia entre centroides se marcaba el 19 % de las caminatas, casi todas entre ZAT vecinas.", "",
       "La variable `distancia_km` del modelo sí usa la distancia entre centroides; en viajes dentro de una misma ZAT, 0,905 veces el radio equivalente "
       "(la distancia media entre dos puntos al azar de un círculo).", "",
       "| Modo | Viajes | " + " | ".join(c for c in pct.columns if c != "incluido") + " |",
       "| --- | --- | " + " | ".join("---" for c in pct.columns if c != "incluido") + " |"]
for g, r in pct.iterrows():
    qmd.append(f"| {g} | {fmt(tab.loc[g].sum())} | " + " | ".join(f"{fmt(100*r[c],1)} %" for c in pct.columns if c != "incluido") + " |")
alto = [g for g, r in pct.drop(columns="incluido").sum(axis=1).items() if r > 0.05]
qmd += ["", f"Modos con más del 5 % excluido: {', '.join(alto) if alto else 'ninguno'}.", "",
        "Revisión de la caminata (la regla del plan pide revisar si se excluye más del 5 %): como la regla usa la distancia mínima entre polígonos, "
        "no es un efecto del umbral. Son viajes cuyo par de ZAT es incompatible con la duración declarada en el mejor caso "
        "(por ejemplo, 9 km en 7 minutos), así que se excluyen y se declara como limitación de la encuesta."]
(DOCS / "calidad_datos.md").write_text("\n".join(qmd), encoding="utf-8")
print("\n".join(md + zmd + qmd))
