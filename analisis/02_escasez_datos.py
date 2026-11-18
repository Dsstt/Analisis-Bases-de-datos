"""02 · ¿Cuántos viajes hay en cada celda de la jerarquía del estimador?

Responde la pregunta que bloquea a la Persona 3: con qué nivel se resolvería
cada viaje si el mínimo fuera 20, 30 o 50 viajes por celda.
Produce docs/escasez_datos.md y tablas/escasez_por_nivel.csv.
"""
import pandas as pd
from comun import LIMPIO, DOCS, TABLAS, fmt

v = pd.read_csv(LIMPIO / "viajes_bogota.csv", dtype=str)
v = v[v["excluido_motivo"].isna()].copy()

NIVELES = {
    1: ["utam_ori", "utam_des", "modo_grupo", "franja"],
    2: ["upl_ori", "upl_des", "modo_grupo", "franja"],
    3: ["upl_ori", "modo_grupo", "franja", "rango_dist"],
    4: ["modo_grupo", "franja", "rango_dist"],
    5: ["modo_grupo", "rango_dist"],
}
NOMBRE = {1: "UPZ-UPZ, modo, franja", 2: "UPL-UPL, modo, franja", 3: "UPL origen, modo, franja, distancia",
          4: "modo, franja, distancia", 5: "modo, distancia"}

for k, cols in NIVELES.items():
    v[f"n{k}"] = v.groupby(cols)["key_viaje"].transform("size")

filas = []
for k, cols in NIVELES.items():
    celdas = v.groupby(cols).size()
    fila = {"nivel": k, "definicion": NOMBRE[k], "celdas_con_datos": len(celdas)}
    for m in (20, 30, 50):
        fila[f"celdas_>={m}"] = int((celdas >= m).sum())
        fila[f"viajes_cubiertos_>={m}"] = round((v[f"n{k}"] >= m).mean(), 3)
    filas.append(fila)
niv = pd.DataFrame(filas)
niv.to_csv(TABLAS / "escasez_por_nivel.csv", index=False)

def nivel_usado(minimo):
    out = pd.Series(6, index=v.index)
    for k in sorted(NIVELES, reverse=True):
        out[v[f"n{k}"] >= minimo] = k
    return out

res = pd.DataFrame({m: nivel_usado(m).value_counts(normalize=True).sort_index() for m in (20, 30, 50)}).fillna(0)
v["nivel30"] = nivel_usado(30)
por_modo = pd.crosstab(v["modo_grupo"], v["nivel30"], normalize="index")
n_utam = v["utam_ori"].nunique()

md = ["# Escasez de datos por nivel del estimador", "",
      f"Base: {fmt(len(v))} viajes dentro de Bogotá que pasan la limpieza, {n_utam} UPZ de origen (UTAM), "
      f"{v['upl_ori'].nunique()} UPL, {v['modo_grupo'].nunique()} grupos de modo, 4 franjas y 7 rangos de distancia.", "",
      "## Celdas con datos y viajes cubiertos", "",
      "| Nivel | Definición | Celdas con datos | Celdas ≥ 30 | Viajes en celdas ≥ 20 | ≥ 30 | ≥ 50 |",
      "| --- | --- | --- | --- | --- | --- | --- |"]
for _, r in niv.iterrows():
    md.append(f"| {r.nivel} | {r.definicion} | {fmt(r.celdas_con_datos)} | {fmt(r['celdas_>=30'])} | "
              f"{fmt(100*r['viajes_cubiertos_>=20'])} % | {fmt(100*r['viajes_cubiertos_>=30'])} % | {fmt(100*r['viajes_cubiertos_>=50'])} % |")
md += ["", "## Nivel con el que se resolvería cada viaje", "",
       "| Nivel | Mínimo 20 | Mínimo 30 | Mínimo 50 |", "| --- | --- | --- | --- |"]
for k, r in res.iterrows():
    md.append(f"| {k if k < 6 else 'sin celda'} | {fmt(100*r[20])} % | {fmt(100*r[30])} % | {fmt(100*r[50])} % |")
md += ["", "## Por modo, con mínimo de 30 viajes", "",
       "| Modo | " + " | ".join(("Sin celda" if c == 6 else f"Nivel {c}") for c in por_modo.columns) + " |",
       "| --- | " + " | ".join("---" for _ in por_modo.columns) + " |"]
for g, r in por_modo.iterrows():
    md.append(f"| {g} | " + " | ".join(f"{fmt(100*x)} %" for x in r) + " |")
r13 = res.loc[[1, 2, 3], 30].sum()
md += ["", "## Conclusión", "",
       f"Con mínimo de 30 viajes, el {fmt(100*res.loc[1, 30], 1)} % de los viajes se resuelve en el nivel 1 y el {fmt(100*r13, 1)} % en los niveles 1 a 3. "
       + ("Se cumple la condición del plan (al menos la mitad en los niveles 1 a 3): el estimador jerárquico sigue como principal."
          if r13 >= 0.5 else "No se llega a la mitad en los niveles 1 a 3: según el plan, la regresión pasa a ser el modelo principal."),
       "", "El conteo usa todos los viajes; en la validación cruzada cada celda tiene un 20 % menos de datos, así que el reparto real será algo peor."]
(DOCS / "escasez_datos.md").write_text("\n".join(md), encoding="utf-8")
print("\n".join(md))
