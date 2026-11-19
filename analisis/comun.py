"""Funciones compartidas para leer la Encuesta de Movilidad 2023 (EODH).

Los microdatos viven en data/crudo_eodh/ (carpeta EODH de la publicación SIMUR),
que está en .gitignore y nunca se sube al repositorio.
"""
from pathlib import Path
import hashlib
import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
CRUDO = RAIZ / "data" / "crudo_eodh"
PROCESADA = CRUDO / "05_Base datos procesada" / "CSV"
ZONIF = CRUDO / "03_Zonificacion"
LIMPIO = RAIZ / "data" / "limpio"
DOCS = RAIZ / "docs"
TABLAS = RAIZ / "tablas"

ARCHIVOS = {
    "hogares": "a. Modulo hogares.csv",
    "vehiculos": "b. Modulo vehiculos.csv",
    "personas": "c. Modulo personas.csv",
    "viajes": "d. Modulo viajes.csv",
    "etapas": "e. Modulo etapas.csv",
}


def leer(tabla: str) -> pd.DataFrame:
    """Lee una tabla procesada como texto, con nombres y valores sin espacios sobrantes."""
    df = pd.read_csv(PROCESADA / ARCHIVOS[tabla], sep=";", encoding="cp1252", encoding_errors="replace", dtype=str)
    df.columns = [c.strip() for c in df.columns]
    df = df.loc[:, [c for c in df.columns if c and not c.startswith("Unnamed")]]
    return df.apply(lambda s: s.str.strip())


def num(s: pd.Series) -> pd.Series:
    """Convierte '1.234,5' o ' - ' a número (coma decimal, guion = vacío)."""
    s = s.str.replace(".", "", regex=False).str.replace(",", ".", regex=False)
    return pd.to_numeric(s.replace({"-": np.nan, "": np.nan, "No aplica": np.nan}), errors="coerce")


def utam_norm(s: pd.Series) -> pd.Series:
    """'UTAM043' -> 'UTAM43' y 'UPR0001' -> 'UPR1' (la encuesta rellena con ceros, el shapefile no)."""
    return s.str.upper().str.replace(r"^(UTAM|UPR)0*(\d+)$", r"\1\2", regex=True)


def fold_hogar(key_hg: pd.Series, semilla: str = "em2023") -> pd.Series:
    """Pliegue 0-4 determinista por hogar: md5(semilla + key_hg), primeros 8 hex, mod 5.

    Equivalente en PostgreSQL:
      ('x' || lpad(substr(md5('em2023' || key_hg), 1, 8), 16, '0'))::bit(64)::bigint % 5
    """
    return key_hg.map(lambda k: int(hashlib.md5((semilla + k).encode()).hexdigest()[:8], 16) % 5)


def fmt(x, dec=0):
    """Número con formato colombiano: 12.345,6"""
    t = f"{x:,.{dec}f}"
    return t.replace(",", "_").replace(".", ",").replace("_", ".")


def leer_shape(tipo: str):
    """Lee el shapefile de 'UTAM' o 'ZAT' de 03_Zonificacion, ya sea extraído o dentro de su .zip."""
    import zipfile
    import geopandas as gpd
    shp = next((p for p in ZONIF.glob("**/*.shp") if p.stem.upper().startswith(tipo)), None)
    if shp:
        return gpd.read_file(shp)
    z = next(p for p in ZONIF.glob("*.zip") if tipo in p.name.upper())
    interno = next(n for n in zipfile.ZipFile(z).namelist() if n.lower().endswith(".shp"))
    return gpd.read_file(f"zip://{z}!{interno}")


def suprimir(df: pd.DataFrame, col_n: str = "viajes", minimo: int = 10) -> pd.DataFrame:
    """Oculta las estadísticas de celdas con menos de `minimo` viajes (regla de privacidad)."""
    df = df.copy()
    otras = [c for c in df.columns if c != col_n and pd.api.types.is_numeric_dtype(df[c])]
    df.loc[df[col_n] < minimo, otras] = np.nan
    df.loc[df[col_n] < minimo, col_n] = np.nan
    return df
