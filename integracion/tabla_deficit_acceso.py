"""Índice de déficit de acceso troncal por UPZ (versión de la Persona 4, corregida el 2026-12-02).

    python integracion/tabla_deficit_acceso.py

Entradas:
  tablas/poblacion_upz_2023.csv            población 2023 por UPZ (integracion/preparar_poblacion.py)
  tablas/equivalencia_zat_utam_upl.csv     UPZ -> UPL de la encuesta (analisis/01_preparar_viajes.py)
  tablas/tiempos_upl_tm_pico_manana.csv    duración de TransMilenio en pico de la mañana por UPL (analisis/04_tiempos_agregados.py)
  data/red/limpio/zona_estacion.csv        estaciones troncales a <= 800 m de cada UPZ (grafo/gtfs_a_csv.py)
  data/red/limpio/upz.csv                  zonas del grafo (UTAM N = UPZ N)
Salida:
  tablas/deficit_transporte.csv

Índice = 0,40 x demanda + 0,40 x (1 - cobertura) + 0,20 x tiempo, cada componente normalizado entre 0 y 1:
  demanda   = población 2023 de la UPZ (usuarios potenciales)
  cobertura = estaciones troncales a <= 800 m
  tiempo    = mediana de duración en TransMilenio de los viajes que salen de su UPL en pico de la mañana
Si a una UPZ le falta un componente, se promedian los otros dos con sus pesos y se marca en
`componentes_faltantes` (regla del plan); con dos o más faltantes no se calcula. Detalle en integracion/README.md.
"""
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
TABLAS = RAIZ / "tablas"
RED = RAIZ / "data" / "red" / "limpio"
PESOS = {"demanda": 0.40, "cobertura": 0.40, "tiempo": 0.20}
RADIO_M = 800          # radio de la tabla puente del grafo (gtfs_a_csv.py, MAX_PUENTE_M)


def normalizar(serie):
    """Min-max entre 0 y 1. Los vacíos siguen vacíos (antes se llenaban con 0, que es el mejor valor)."""
    s = pd.to_numeric(serie, errors="coerce")
    rango = s.max() - s.min()
    return s * 0.0 if rango == 0 else (s - s.min()) / rango


def upl_encuesta():
    """UPZ -> UPL con la numeración de la encuesta (distinta de la oficial del POT)."""
    eq = pd.read_csv(TABLAS / "equivalencia_zat_utam_upl.csv", dtype=str)
    eq = eq[eq["utam"].str.startswith("UTAM")]
    eq["upz_codigo"] = eq["utam"].str.replace("UTAM", "", regex=False)
    return eq.groupby("upz_codigo")["upl"].agg(lambda s: s.mode().iat[0]).rename("upl_encuesta")


def funcion_deficit(salida=TABLAS / "deficit_transporte.csv"):
    df = pd.read_csv(TABLAS / "poblacion_upz_2023.csv", dtype={"upz_codigo": str})
    df = df.merge(upl_encuesta(), left_on="upz_codigo", right_index=True, how="left")

    # Cobertura: estaciones troncales a <= 800 m. NaN si la UPZ no existe como zona en la encuesta.
    zonas = set(pd.read_csv(RED / "upz.csv", dtype=str)["upz_codigo"])
    ze = pd.read_csv(RED / "zona_estacion.csv", dtype={"upz_codigo": str, "estacion_id": str})
    n_est = ze.groupby("upz_codigo")["estacion_id"].nunique()
    df[f"estaciones_{RADIO_M}m"] = np.where(df["upz_codigo"].isin(zonas),
                                           df["upz_codigo"].map(n_est).fillna(0), np.nan)
    df["estaciones_por_10k_hab"] = (df[f"estaciones_{RADIO_M}m"] / df["poblacion_2023"] * 10000).round(2)

    # Tiempo: TransMilenio troncal en pico de la mañana por UPL de origen. A esa hora casi todos los
    # viajes salen de la casa, así que representa a quienes viven en la UPL. Celdas de < 10 viajes vacías.
    tm = pd.read_csv(TABLAS / "tiempos_upl_tm_pico_manana.csv", dtype={"upl_ori": str}).rename(columns={
        "upl_ori": "upl_encuesta", "viajes": "viajes_tm_pico_upl",
        "mediana_min": "duracion_tm_mediana_min", "espera_mediana_min": "espera_tm_mediana_min"})
    df = df.merge(tm[["upl_encuesta", "viajes_tm_pico_upl", "duracion_tm_mediana_min", "espera_tm_mediana_min"]],
                  on="upl_encuesta", how="left")

    # Componentes (más alto = más déficit). La duración ya incluye la espera: no se suman.
    comp = pd.DataFrame({
        "demanda": normalizar(df["poblacion_2023"]),
        "cobertura": 1 - normalizar(df[f"estaciones_{RADIO_M}m"]),
        "tiempo": normalizar(df["duracion_tm_mediana_min"]),
    })
    pesos = comp.notna().mul(pd.Series(PESOS))
    df[list(PESOS)] = comp.round(4)
    df["indice_deficit"] = (comp.fillna(0).mul(pd.Series(PESOS)).sum(axis=1) / pesos.sum(axis=1)).round(4)
    df.loc[comp.isna().sum(axis=1) >= 2, "indice_deficit"] = np.nan
    df["componentes_faltantes"] = comp.isna().apply(lambda r: ", ".join(c for c in PESOS if r[c]), axis=1)
    df["nivel_deficit"] = pd.cut(df["indice_deficit"], bins=[0, 0.3, 0.6, 1],
                                 labels=["Bajo", "Medio", "Alto"], include_lowest=True)

    df = df.sort_values("indice_deficit", ascending=False, na_position="last").reset_index(drop=True)
    df.to_csv(salida, index=False, encoding="utf-8")
    return df


if __name__ == "__main__":
    tabla = funcion_deficit()
    print(f"{len(tabla)} UPZ -> tablas/deficit_transporte.csv")
    print(tabla["nivel_deficit"].value_counts(dropna=False).to_string())
    incompletas = tabla[tabla["componentes_faltantes"] != ""]
    if len(incompletas):
        print(f"UPZ con componentes faltantes: {len(incompletas)} "
              f"({', '.join(incompletas['nombre'].str.title())})")
    cols = ["upz_codigo", "nombre", "poblacion_2023", f"estaciones_{RADIO_M}m", "duracion_tm_mediana_min",
            "indice_deficit", "nivel_deficit"]
    print(tabla[cols].head(10).to_string(index=False))
