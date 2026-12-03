"""Convierte el shapefile de ZAT de la encuesta en un CSV con geometría WKT para cargarlo en PostGIS.

    python sql/preparar_zat.py

Lee data/crudo_eodh/03_Zonificacion (extraído o dentro de su .zip) y escribe data/limpio/zat_geom.csv
con las columnas zat y wkt (EPSG:3116, metros). `python tareas.py db` lo corre solo antes de los .sql.
"""
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "analisis"))
from comun import leer_shape, LIMPIO  # noqa: E402

LIMPIO.mkdir(parents=True, exist_ok=True)
zat = leer_shape("ZAT").to_crs(3116)
zat = zat[zat["ZAT"].notna()].copy()
zat["zat"] = zat["ZAT"].astype(int).astype(str)
zat["wkt"] = zat.geometry.to_wkt()
zat[["zat", "wkt"]].to_csv(LIMPIO / "zat_geom.csv", index=False)
print(f"{len(zat)} ZAT escritas en {LIMPIO / 'zat_geom.csv'}")
