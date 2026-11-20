"""
00_inventario_viajes.py

Que hace:
  1. Lee el Excel del modulo de viajes y lo guarda como CSV en la misma carpeta.
     (El CSV se abre en segundos; el Excel tarda cerca de 30 s cada vez.)
  2. Escribe docs/inventario_viajes.md con cada columna: tipo, nulos,
     valores distintos y un resumen (rango o categoria mas frecuente).
  3. Hace las revisiones de calidad basicas y las anota en el mismo archivo.

Como usarlo (desde la carpeta raiz del repositorio):
    python sql/00_inventario_viajes.py Data/Crudo/viajes.xlsx

No lo corre `python tareas.py db` (solo corre los preparar_*.py y los .sql).
La base de datos se carga desde el CSV oficial de la encuesta en data/crudo_eodh/, no desde este Excel.

Necesita: pip install pandas openpyxl
"""
import pathlib
import sys

import pandas as pd

# ---------------------------------------------------------------- 1. Leer
origen = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "Data/Crudo/viajes.xlsx")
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
    ("Viajes con la misma persona y el mismo orden_vj (no se usa UNIQUE por esto)",
     int(df.duplicated(["cod_pers", "orden_vj"]).sum())),
    ("Viajes con origen y destino en Bogota", en_bogota),
    ("Viajes con duracion mayor a 240 min", int((df.duracion_min > 240).sum())),
    ("Viajes con hora_fin menor que hora_ini (cruzan la medianoche)", cruza_medianoche),
    ("Viajes donde acceso + espera + egreso supera la duracion", int((suma_t > df.duracion_min).sum())),
    ("% de duraciones multiplo de 5 min (esperado ~20 %; indica redondeo)",
     round(float((df.duracion_min.round(6) % 5 == 0).mean()) * 100, 1)),
    ("Suma del factor de expansion (viajes diarios estimados)", round(float(df.fexp_vj.sum()))),
]

# ------------------------------------------------------------- Llaves
# Este archivo mezcla hogar + persona + viaje en una sola tabla. Verificamos
# que se pueda separar en tres: cada atributo debe tener un solo valor por
# hogar (o por persona), y cada viaje debe pertenecer a una sola persona.
cols_hogar = ["cod_hg", "nom_mun_hg", "cod_upl_hg", "cod_utam_hg", "zat_hg", "estra_hg"]
cols_persona = ["cod_pers", "edad", "sexo", "genero", "orien_sexual", "identidad_etnica",
                "madre_cab_familia", "max_nivel_edu", "ocupacion_principal"]
hogar_ok = bool((df.groupby("key_hg")[cols_hogar].nunique() == 1).all().all())
persona_ok = bool((df.groupby("key_pers")[cols_persona].nunique() == 1).all().all())
persona_un_hogar = bool((df.groupby("key_pers").key_hg.nunique() == 1).all())
viaje_una_persona = bool((df.groupby("key_viaje").key_pers.nunique() == 1).all())

# ------------------------------------------------------------ 4. Escribir
with open(salida, "w", encoding="utf-8") as f:
    f.write("# Inventario del modulo de viajes (EODH 2023)\n\n")
    f.write(f"Archivo de origen: `{origen.name}`. Generado con `sql/00_inventario_viajes.py`.\n\n")
    f.write("## Revisiones de calidad\n\n| Revision | Resultado |\n| --- | --- |\n")
    for nombre, valor in calidad:
        f.write(f"| {nombre} | {valor} |\n")
    f.write("\n## Llaves\n\n| Entidad | Llave | Filas |\n| --- | --- | --- |\n")
    f.write(f"| Viaje | `cod_vj` (equivale a `key_viaje`) | {df.cod_vj.nunique()} |\n")
    f.write(f"| Persona | `cod_pers` (equivale a `key_pers`) | {df.cod_pers.nunique()} |\n")
    f.write(f"| Hogar | `cod_hg` (equivale a `key_hg`) | {df.cod_hg.nunique()} |\n\n")
    f.write("Comprobaciones para separar la tabla en hogares, personas y viajes:\n\n")
    f.write(f"- Cada viaje pertenece a una sola persona: {viaje_una_persona}\n")
    f.write(f"- Cada persona pertenece a un solo hogar: {persona_un_hogar}\n")
    f.write(f"- Los atributos de hogar ({', '.join(cols_hogar)}) tienen un solo valor por hogar: {hogar_ok}\n")
    f.write(f"- Los atributos de persona ({', '.join(cols_persona)}) tienen un solo valor por persona: {persona_ok}\n")
    f.write("\n## Columnas\n\n")
    f.write("| Columna | Tipo | Nulos | Distintos | Resumen |\n| --- | --- | --- | --- | --- |\n")
    f.write("\n".join(filas) + "\n")

print(f"Inventario escrito en {salida}")
