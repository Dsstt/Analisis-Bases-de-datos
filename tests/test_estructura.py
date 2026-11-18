"""Pruebas básicas del repositorio: que no se suban datos y que la red de ejemplo sea válida."""
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "grafo"))
from validar_csv import validar  # noqa: E402


def archivos_versionados():
    r = subprocess.run(["git", "ls-files"], cwd=RAIZ, capture_output=True, text=True)
    return r.stdout.splitlines()


def test_no_hay_datos_versionados():
    permitidos = {"Data/Crudo/viajes.csv", "Data/Crudo/viajes.xlsx"}  # decisión del equipo, ver docs/decisiones.md
    malos = [f for f in archivos_versionados()
             if (f.lower().startswith("data/") and f not in permitidos) or f.endswith(".env")](".env")]
    assert not malos, f"Archivos que no deben estar en el repositorio: {malos[:10]}"


def test_gitignore_protege_datos():
    texto = (RAIZ / ".gitignore").read_text(encoding="utf-8")
    assert "data/" in texto and ".env" in texto


def test_red_de_ejemplo_valida():
    assert validar(RAIZ / "grafo" / "ejemplo") == []
