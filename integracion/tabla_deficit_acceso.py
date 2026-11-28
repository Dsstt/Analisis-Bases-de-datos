import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
TABLAS_DIR = BASE_DIR / "tablas"

def normalizar(serie):
  s = pd.to_numeric(serie, errors="coerce").fillna(0.0)
  rango = s.max() - s.min()
  return pd.Series(0.0, index=s.index) if rango == 0 else (s - s.min()) / rango

def funcion_deficit( info_upz = TABLAS_DIR /"upz.csv", zona_estacion = TABLAS_DIR /"zona_estacion.csv", tiempos_upl = TABLAS_DIR /"tiempos_upl_transporte_publico.csv", pobl = TABLAS_DIR /"poblacion-bogota2018-2024UPZ.xlsx",deficit = TABLAS_DIR /"deficit_transporte.csv"):

  upz = pd.read_csv(info_upz, dtype={"upz_codigo": str})
  zona_e = pd.read_csv(zona_estacion, dtype={"upz_codigo": str})
  tiempos = pd.read_csv(tiempos_upl)
  infop = pd.read_excel(pobl, sheet_name="UPZ Bogota 2018_2024", header=7)

  upz["upz_codigo"] = upz["upz_codigo"].str.strip()
  upz["upl"] = pd.to_numeric(upz["upl"] )
  zona_e["upz_codigo"] = zona_e["upz_codigo"].str.strip()
  poblacion = infop[infop["AÑO"] == 2023].copy()
  poblacion["upz_codigo"] = poblacion["UPZ"].astype(int).astype(str)
  poblacion["poblacion_2023"] = pd.to_numeric(poblacion["Total"])

  df = upz.merge(poblacion[["upz_codigo", "poblacion_2023"]], on="upz_codigo", how="left")

  distancia_estacion = ( zona_e.groupby("upz_codigo").agg(estaciones_1000m=("distancia_m", lambda d: (d <= 1000).sum())).reset_index())

  df = df.merge(distancia_estacion, on="upz_codigo", how="left")
  df["estaciones_1000m"] = df["estaciones_1000m"].fillna(0).astype(int)

  tm_upl = tiempos[tiempos["modo_grupo"] == "tm_troncal"].copy()
  tm_upl["tiempo_total_tm_min"] = tm_upl["mediana_min"] + tm_upl["espera_mediana_min"]
  
  df = df.merge( tm_upl[["upl_ori", "viajes_expandidos", "mediana_min", "espera_mediana_min", "tiempo_total_tm_min"]], left_on="upl", right_on="upl_ori", how="left")
  df["poblacion_upl"] = df.groupby("upl")["poblacion_2023"].transform("sum")
  df["viajes_tm_upz"] = (df["viajes_expandidos"] * (df["poblacion_2023"] / df["poblacion_upl"])).round(2)
  df["estaciones_por_10k_hab"] = ((df["estaciones_1000m"] / df["poblacion_2023"]) * 10000).round(2)

  df["demanda"] = normalizar(df["viajes_tm_upz"])
  df["cobertura"] = 1 - normalizar(df["estaciones_1000m"])
  df["tiempo"] = normalizar(df["tiempo_total_tm_min"])

  df["indice_deficit"] = (0.40 * df["demanda"]+ 0.40 * df["cobertura"]+ 0.20 * df["tiempo"]).round(4)

  df["nivel_deficit"] = pd.cut(df["indice_deficit"], bins=[0, 0.3, 0.6, 1], labels=["Bajo", "Medio", "Alto"])

  df_final = (df.drop(columns=["upl_ori"])).sort_values("indice_deficit", ascending=False).reset_index(drop=True)
  df_final.to_csv(deficit, index=False, encoding="utf-8")
  return df_final

if __name__ == "__main__":
    tabla = funcion_deficit()
