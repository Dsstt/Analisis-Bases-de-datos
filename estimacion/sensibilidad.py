"""Sensibilidad del estimador jerárquico al mínimo de viajes por celda (10, 20, 30 y 50).

    python -m estimacion.sensibilidad

Misma validación cruzada de 5 pliegues por hogar que estimacion/validacion.py.
Incluye el respaldo de 10 viajes con confianza baja (como la consulta). Escribe tablas/sensibilidad_minimo.csv.
"""
from __future__ import annotations

import pandas as pd

from analisis.comun import LIMPIO, TABLAS, fmt
from estimacion.estimador import MINIMO, EstimadorJerarquico

MINIMOS = [10, 20, 30, 50]


def main() -> pd.DataFrame:
    v = pd.read_csv(LIMPIO / "viajes_bogota.csv", dtype={c: str for c in
                    ["zat_ori", "zat_des", "utam_ori", "utam_des", "upl_ori", "upl_des"]})
    v = v[v["excluido_motivo"].isna()].reset_index(drop=True)
    modelos = [EstimadorJerarquico(v[v["fold"] != f]) for f in range(5)]   # las tablas no dependen del mínimo

    filas = []
    for m in MINIMOS:
        P = pd.concat([modelos[f].predecir_df(v[v["fold"] == f], minimo=m).assign(y=v.loc[v["fold"] == f, "duracion_min"])
                       for f in range(5)])
        err = (P["p50"] - P["y"]).abs()
        cubre = (P["y"] >= P["p10"]) & (P["y"] <= P["p90"])
        filas.append({
            "minimo": m,
            "error_abs_medio": round(err.mean(), 2),
            "error_abs_mediano": round(err.median(), 2),
            "cobertura": round(cubre.mean(), 3),
            "ancho_mediano": round((P["p90"] - P["p10"]).median(), 1),
            "pct_niveles_1_3": round(P["nivel"].isin([1, 2, 3]).mean() * 100, 1),
            "pct_confianza_baja": round((P["confianza"] == "baja").mean() * 100, 2),
            "pct_sin_estimacion": round(P["nivel"].isna().mean() * 100, 2),
        })
    out = pd.DataFrame(filas)
    out.to_csv(TABLAS / "sensibilidad_minimo.csv", index=False)
    for r in out.itertuples():
        marca = "  <- valor por defecto" if r.minimo == MINIMO else ""
        print(f"mínimo {r.minimo:>2}: error mediano {fmt(r.error_abs_mediano, 1)} min, cobertura {fmt(100 * r.cobertura, 1)} %, "
              f"niveles 1-3 {fmt(r.pct_niveles_1_3, 1)} %{marca}")
    return out


if __name__ == "__main__":
    main()
