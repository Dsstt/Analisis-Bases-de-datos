"""
inventario_viajes.py  (Persona 1: datos y SQL)

Que hace:
  1. Lee el Excel del modulo de viajes y lo guarda como CSV en la misma carpeta.
     (El CSV se abre en segundos; el Excel tarda cerca de 30 s cada vez.)
  2. Escribe docs/inventario_viajes.md con cada columna: tipo, nulos,
     valores distintos y un resumen (rango o categoria mas frecuente).
  3. Hace las revisiones de calidad basicas y las anota en el mismo archivo.

Como usarlo (desde la carpeta raiz del repositorio):
    python sql/00_inventario_viajes.py data/crudo/viajes.xlsx

Necesita: pip install pandas openpyxl
"""
import pathlib
import sys

import pandas as pd

# ---------------------------------------------------------------- 1. Leer
origen = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "data/crudo/viajes.xlsx")
csv = origen.with_suffix(".csv")
salida = pathlib.Path("docs/inventario_viajes.md")
salida.parent.mkdir(parents=True, exist_ok=True)

print(f"Leyendo {origen} (puede tardar cerca de 30 segundos)...")
# dtype=object evita que pandas cambie codigos como '015' por 15
pd.read_excel(origen, sheet_name=0, dtype=object).to_csv(csv, index=False)
df = pd.read_csv(csv, low_memory=False)
print(f"CSV guardado en {csv}: {df.shape[0]} filas y {df.shape[1]} columnas")

# ------------------------------------------------- 2. Inventario de columnas
def resumen(serie):
    if serie.name.startswith("key_"):
        return "identificador unico"
    if pd.api.types.is_numeric_dtype(serie):
        return f"{serie.min():g} a {serie.max():g}"
    mas_frecuente = str(serie.value_counts().index[0])
    return "mas frecuente: " + mas_frecuente[:40]

filas = []
for col in df.columns:
    s = df[col]
    filas.append(
        f"| `{col}` | {s.dtype} | {int(s.isna().sum())} | {s.nunique()} | {resumen(s)} |"
    )

# ------------------------------------------------- 3. Revisiones de calidad
n = len(df)
cruza_medianoche = int((df.hora_fin < df.hora_ini).sum())
suma_t = df.t_acceso_min + df.t_espera_min + df.t_egreso_min
en_bogota = int(((df.nom_mun_ori == "Bogotá") & (df.nom_mun_des == "Bogotá")).sum())

calidad = [
    ("Viajes (filas)", n),
    ("Hogares distintos", df.key_hg.nunique()),
    ("Personas distintas", df.key_pers.nunique()),
    ("`cod_vj` es unico por viaje", bool(df.cod_vj.is_unique)),
    ("Filas duplicadas", int(df.duplicated().sum())),
    ("Viajes con origen y destino en Bogota", en_bogota),
    ("Viajes con duracion mayor a 240 min", int((df.duracion_min > 240).sum())),
    ("Viajes con hora_fin menor que hora_ini (cruzan la medianoche)", cruza_medianoche),
    ("Viajes donde acceso + espera + egreso supera la duracion", int((suma_t > df.duracion_min).sum())),
    ("% de duraciones multiplo de 5 min (esperado ~20 %; indica redondeo)",
     round(float((df.duracion_min % 5 == 0).mean()) * 100, 1)),
    ("Suma del factor de expansion (viajes diarios estimados)", round(float(df.fexp_vj.sum()))),
]

# ------------------------------------------------------------ 4. Escribir
with open(salida, "w", encoding="utf-8") as f:
    f.write("# Inventario del modulo de viajes (EODH 2023)\n\n")
    f.write(f"Archivo de origen: `{origen.name}`. Generado con `sql/00_inventario_viajes.py`.\n\n")
    f.write("## Revisiones de calidad\n\n| Revision | Resultado |\n| --- | --- |\n")
    for nombre, valor in calidad:
        f.write(f"| {nombre} | {valor} |\n")
    f.write("\n## Columnas\n\n")
    f.write("| Columna | Tipo | Nulos | Distintos | Resumen |\n| --- | --- | --- | --- | --- |\n")
    f.write("\n".join(filas) + "\n")

print(f"Inventario escrito en {salida}")
