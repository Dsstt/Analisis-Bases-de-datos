"""04 · Primeras tablas del objetivo 3: tiempos de viaje y de espera, ponderados con fexp_vj.

Produce tablas/tiempos_modo_franja.csv, tablas/tiempos_upl_transporte_publico.csv
y docs/tiempos_agregados.md. Celdas con menos de 10 viajes ocultas.
"""
import numpy as np
import pandas as pd
from comun import LIMPIO, DOCS, TABLAS, fmt, suprimir

v = pd.read_csv(LIMPIO / "viajes_bogota.csv", dtype={"upl_ori": str})
v = v[v["excluido_motivo"].isna()]


def wq(x, w, q):
    """Percentil ponderado (interpolación sobre el peso acumulado)."""
    m = x.notna() & w.notna()
    x, w = x[m].to_numpy(), w[m].to_numpy()
    if len(x) == 0:
        return np.nan
    o = np.argsort(x); x, w = x[o], w[o]
    c = (np.cumsum(w) - 0.5 * w) / w.sum()
    return float(np.interp(q, c, x))


def agregar(df, por):
    def f(g):
        w = g["fexp_vj"]
        esp = g["t_espera_min"]
        return pd.Series({
            "viajes": len(g), "viajes_expandidos": w.sum(),
            "p10_min": wq(g["duracion_min"], w, 0.1), "mediana_min": wq(g["duracion_min"], w, 0.5),
            "p90_min": wq(g["duracion_min"], w, 0.9),
            "espera_mediana_min": wq(esp, w, 0.5) if esp.notna().sum() >= 10 else np.nan,
        })
    return suprimir(df.groupby(por).apply(f, include_groups=False).reset_index())


mf = agregar(v, ["modo_grupo", "franja"])
mf.round(1).to_csv(TABLAS / "tiempos_modo_franja.csv", index=False)
tp = agregar(v[v["modo_grupo"].isin(["tm_troncal", "bus_zonal_sitp"])], ["upl_ori", "modo_grupo"])
tp.round(1).to_csv(TABLAS / "tiempos_upl_transporte_publico.csv", index=False)
# TransMilenio troncal en pico de la mañana por UPL de origen: a esa hora casi todos los viajes salen
# de la casa, así que describe el tiempo de quienes viven en la UPL (insumo del índice de déficit).
tpm = agregar(v[(v["modo_grupo"] == "tm_troncal") & (v["franja"] == "pico_manana")], ["upl_ori"])
tpm.round(1).to_csv(TABLAS / "tiempos_upl_tm_pico_manana.csv", index=False)

orden = ["pico_manana", "valle", "pico_tarde", "noche"]
piv = mf.pivot(index="modo_grupo", columns="franja", values="mediana_min")[orden]
espv = mf.pivot(index="modo_grupo", columns="franja", values="espera_mediana_min")[orden]
md = ["# Tiempos de viaje por modo y franja (ponderados)", "",
      "Mediana de la duración del viaje en minutos, ponderada con el factor de expansión. Viajes dentro de Bogotá que pasan la limpieza.", "",
      "| Modo | Pico mañana | Valle | Pico tarde | Noche |", "| --- | --- | --- | --- | --- |"]
for g, r in piv.iterrows():
    md.append(f"| {g} | " + " | ".join("–" if pd.isna(x) else fmt(x) for x in r) + " |")
md += ["", "## Espera mediana en transporte público (minutos)", "",
       "| Modo | Pico mañana | Valle | Pico tarde | Noche |", "| --- | --- | --- | --- | --- |"]
for g in ["tm_troncal", "bus_zonal_sitp", "otro_tp"]:
    md.append(f"| {g} | " + " | ".join("–" if pd.isna(x) else fmt(x) for x in espv.loc[g]) + " |")
md += ["", "Detalle por UPL de origen para TransMilenio troncal y SITP en `tablas/tiempos_upl_transporte_publico.csv`, "
       "y solo TransMilenio troncal en pico de la mañana en `tablas/tiempos_upl_tm_pico_manana.csv`."]
(DOCS / "tiempos_agregados.md").write_text("\n".join(md), encoding="utf-8")
print("\n".join(md))
