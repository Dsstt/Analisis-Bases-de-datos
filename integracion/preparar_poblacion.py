"""Extrae la población 2023 por UPZ del Excel de proyecciones y la guarda en tablas/poblacion_upz_2023.csv.

    python integracion/preparar_poblacion.py

Lee data/zonas/poblacion/poblacion-bogota2018-2024UPZ.xlsx (hoja "UPZ Bogota 2018_2024"; fuente en
docs/fuentes.md). El Excel no se sube; el CSV resultante (112 filas, solo totales públicos) sí.
La columna upl_oficial es la numeración de UPL que traía la primera versión de upz.csv (la oficial
del Distrito, según la Persona 4). NO es la misma de la encuesta: para cruzar con la encuesta se usa
upl_encuesta en tabla_deficit_acceso.py.
"""
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
EXCEL = RAIZ / "data" / "zonas" / "poblacion" / "poblacion-bogota2018-2024UPZ.xlsx"
SALIDA = RAIZ / "tablas" / "poblacion_upz_2023.csv"

# UPL oficial de cada UPZ, tal como la registró la Persona 4 en la primera versión de upz.csv.
UPL_OFICIAL = {
    "1": 7, "2": 7, "3": 7, "9": 26, "10": 26, "11": 26, "12": 26, "13": 25, "14": 25, "15": 25, "16": 25,
    "17": 8, "18": 8, "19": 8, "20": 27, "21": 33, "22": 33, "23": 8, "24": 27, "25": 27, "26": 29, "27": 9,
    "28": 28, "29": 29, "30": 29, "31": 30, "32": 21, "33": 21, "34": 21, "35": 22, "36": 22, "37": 23,
    "38": 22, "39": 22, "40": 31, "41": 31, "42": 19, "43": 31, "44": 18, "45": 18, "46": 13, "47": 18,
    "48": 18, "49": 17, "50": 21, "51": 5, "52": 5, "53": 20, "54": 20, "55": 20, "56": 20, "57": 20,
    "58": 5, "59": 5, "60": 20, "61": 5, "62": 19, "63": 4, "64": 2, "65": 3, "66": 3, "67": 4, "68": 4,
    "69": 3, "70": 3, "71": 10, "72": 11, "73": 11, "74": 11, "75": 12, "76": 12, "77": 12, "78": 13,
    "79": 13, "80": 14, "81": 16, "82": 14, "83": 15, "84": 16, "85": 17, "86": 15, "87": 15, "88": 24,
    "89": 6, "90": 24, "91": 23, "92": 23, "93": 23, "94": 23, "95": 23, "96": 23, "97": 24, "98": 33,
    "99": 24, "100": 32, "101": 32, "102": 23, "103": 33, "104": 32, "105": 30, "106": 32, "107": 32,
    "108": 31, "109": 32, "110": 30, "111": 31, "112": 30, "113": 13, "114": 30, "115": 30, "116": 30,
    "117": 12,
}

if __name__ == "__main__":
    d = pd.read_excel(EXCEL, sheet_name="UPZ Bogota 2018_2024", header=7)
    d = d[d["AÑO"] == 2023].copy()
    out = pd.DataFrame({
        "upz_codigo": d["UPZ"].astype(int).astype(str),
        "nombre": d["AREA GEOGRÁFICA"].str.strip(),
        "poblacion_2023": pd.to_numeric(d["Total"]).astype(int),
    })
    out["upl_oficial"] = out["upz_codigo"].map(UPL_OFICIAL)
    out.sort_values("upz_codigo", key=lambda s: s.astype(int)).to_csv(SALIDA, index=False)
    print(f"{len(out)} UPZ, {out.poblacion_2023.sum():,} habitantes en 2023 -> {SALIDA}")
