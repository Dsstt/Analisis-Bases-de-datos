from __future__ import annotations

import inspect
from pathlib import Path

import numpy as np
import pandas as pd

from analisis.comun import LIMPIO, TABLAS, fmt, suprimir
from estimacion.estimador import EstimadorJerarquico
from estimacion.regresion import RegresionDuracion, predecir_linea_base


def _ocultar_celdas_pequenas(df: pd.DataFrame, col_n: str = "viajes", minimo: int = 10) -> pd.DataFrame:
    """Aplica suprimir() de analisis/comun.py respetando su firma."""
    params = inspect.signature(suprimir).parameters
    if len(params) == 1:
        return suprimir(df)
    if "col_n" in params:
        return suprimir(df, col_n=col_n)
    if "col" in params:
        return suprimir(df, col=col_n)
    return suprimir(df, col_n)


def calcular_metricas(df: pd.DataFrame, grupo: str | list[str]) -> pd.DataFrame:
    """Calcula error absoluto medio, mediano, cobertura P10-P90 y ancho mediano."""
    g = df.groupby(grupo, observed=True)
    return pd.DataFrame(
        {
            "viajes": g.size(),
            "error_abs_medio": g["err"].mean(),
            "error_abs_mediano": g["err"].median(),
            "cobertura": g["cubre"].mean(),
            "ancho_mediano": g["ancho"].median(),
        }
    ).round(3)


def ejecutar_validacion(
    ruta_viajes: Path | None = None,
    minimo: int = 30,
    guardar_tablas: bool = True,
) -> dict[str, pd.DataFrame]:
    """Corre validación cruzada de 5 pliegues y genera tablas agregadas."""
    ruta = ruta_viajes or (LIMPIO / "viajes_bogota.csv")
    dtypes = {
        "zat_ori": str,
        "zat_des": str,
        "utam_ori": str,
        "utam_des": str,
        "upl_ori": str,
        "upl_des": str,
    }
    v = pd.read_csv(ruta, dtype=dtypes)
    if "excluido_motivo" in v.columns:
        v = v[v["excluido_motivo"].isna()].reset_index(drop=True)

    predicciones = []
    for f in range(5):
        tr = v[v["fold"] != f]
        te = v[v["fold"] == f]

        est_jer = EstimadorJerarquico(tr)
        reg = RegresionDuracion().ajustar(tr)

        modelos_fold = [
            ("jerarquico", est_jer.predecir_df(te, minimo=minimo)),
            ("regresion", reg.predecir_df(te)),
            ("linea_base", predecir_linea_base(tr, te)),
        ]
        for nombre, pred in modelos_fold:
            bloque = pred.copy()
            bloque["modelo"] = nombre
            bloque["fold"] = f
            bloque[["duracion_min", "modo_grupo", "franja", "utam_ori"]] = te[
                ["duracion_min", "modo_grupo", "franja", "utam_ori"]
            ]
            predicciones.append(bloque)

    P = pd.concat(predicciones, axis=0)
    P["err"] = (P["p50"] - P["duracion_min"]).abs()
    P["cubre"] = (P["duracion_min"] >= P["p10"]) & (P["duracion_min"] <= P["p90"])
    P["ancho"] = P["p90"] - P["p10"]

    res_general = calcular_metricas(P, "modelo").reset_index()
    res_general.insert(0, "nivel_agregacion", "general")
    res_general.insert(1, "segmento", "todos")

    res_modo = calcular_metricas(P, ["modo_grupo", "modelo"]).reset_index()
    res_modo = res_modo.rename(columns={"modo_grupo": "segmento"})
    res_modo.insert(0, "nivel_agregacion", "modo")

    resultados_val = pd.concat([res_general, res_modo], ignore_index=True)
    resultados_val = _ocultar_celdas_pequenas(resultados_val, col_n="viajes")

    jer = P[P["modelo"] == "jerarquico"].copy()
    jer["en_niveles_1_3"] = jer["nivel"].isin([1, 2, 3])
    res_nivel = calcular_metricas(jer, "nivel").reset_index()

    g_upz = jer.groupby("utam_ori", observed=True)
    error_upz = pd.DataFrame(
        {
            "utam_ori": g_upz.size().index,
            "viajes": g_upz.size().to_numpy(),
            "error_abs_medio": g_upz["err"].mean().round(3).to_numpy(),
            "error_abs_mediano": g_upz["err"].median().round(3).to_numpy(),
            "cobertura": g_upz["cubre"].mean().round(3).to_numpy(),
            "ancho_mediano": g_upz["ancho"].median().round(3).to_numpy(),
            "pct_niveles_1_3": (g_upz["en_niveles_1_3"].mean() * 100).round(1).to_numpy(),
        }
    )
    error_upz = _ocultar_celdas_pequenas(error_upz, col_n="viajes")

    if guardar_tablas:
        TABLAS.mkdir(parents=True, exist_ok=True)
        resultados_val.to_csv(TABLAS / "resultados_validacion.csv", index=False)
        error_upz.to_csv(TABLAS / "error_por_upz.csv", index=False)

    pct_1_3 = float(jer["en_niveles_1_3"].mean() * 100)
    print(f"Viajes evaluados: {fmt(len(v))} | Mínimo jerárquico: {minimo}")
    print(f"Resueltos en niveles 1 a 3: {fmt(pct_1_3, 1)} % (umbral mínimo: 50,0 %)")
    print("\n--- Resultados generales ---")
    print(res_general.drop(columns=["nivel_agregacion", "segmento"]).to_string(index=False))
    print("\n--- Jerárquico por nivel ---")
    print(res_nivel.to_string(index=False))

    return {
        "resultados_validacion": resultados_val,
        "error_por_upz": error_upz,
        "por_nivel": res_nivel,
    }


if __name__ == "__main__":
    ejecutar_validacion()
