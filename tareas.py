"""Tareas del proyecto, iguales en Windows, macOS y Linux.

    python tareas.py entorno     revisa Docker, crea .env y las carpetas de datos
    python tareas.py up          levanta PostgreSQL y Neo4j y espera a que respondan
    python tareas.py down        los apaga (los datos se conservan)
    python tareas.py reset       los apaga y BORRA las bases (pide confirmación)
    python tareas.py db          prepara las ZAT y corre en orden los .sql de sql/ (sin sql/tests/)
    python tareas.py dbtest      corre las pruebas de sql/tests/
    python tareas.py grafo       carga el grafo con los CSV de ejemplo
    python tareas.py grafo red   carga el grafo con la red real de data/red/
    python tareas.py gds         grado, intermediación y PageRank en Neo4j con GDS (grafo/04_metricas.cypher)
    python tareas.py reporte     compara el grafo cargado con los CSV y escribe grafo/reporte_carga.md
    python tareas.py red         métricas, cuellos de botella y UPZ alcanzables en Python (no necesita Docker)
    python tareas.py avance      corre los scripts de analisis/ (necesita la encuesta en data/crudo_eodh/)
    python tareas.py test        corre las pruebas de tests/
"""
import shutil
import subprocess
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
COMPOSE = ["docker", "compose"]


def env():
    vals = {}
    f = RAIZ / ".env"
    if f.exists():
        for linea in f.read_text(encoding="utf-8").splitlines():
            if "=" in linea and not linea.strip().startswith("#"):
                k, v = linea.split("=", 1)
                vals[k.strip()] = v.strip()
    return vals


def run(cmd, cwd=RAIZ):
    print("$", " ".join(cmd))
    r = subprocess.run(cmd, cwd=cwd)
    if r.returncode != 0:
        sys.exit(r.returncode)
    return r


def entorno():
    if not shutil.which("docker"):
        sys.exit("No encuentro Docker. Instala Docker Desktop y vuelve a intentar (ver docs/entorno.md).")
    if not (RAIZ / ".env").exists():
        shutil.copy(RAIZ / ".env.example", RAIZ / ".env")
        print("Creé .env a partir de .env.example: cambia las contraseñas antes de seguir.")
    for d in ["data/crudo_eodh", "data/limpio", "data/red/crudo", "data/red/limpio"]:
        (RAIZ / d).mkdir(parents=True, exist_ok=True)
    e = env()
    if len(e.get("NEO4J_PASSWORD", "")) < 8:
        sys.exit("NEO4J_PASSWORD en .env debe tener al menos 8 caracteres.")
    print("Entorno listo.")


def up():
    entorno()
    run(COMPOSE + ["up", "-d"])
    print("Esperando a que las bases respondan (la primera vez Neo4j descarga GDS y tarda unos minutos)...")
    for _ in range(90):
        r = subprocess.run(COMPOSE + ["ps", "--format", "{{.Service}} {{.Health}}"], cwd=RAIZ, capture_output=True, text=True)
        estados = dict(l.split() for l in r.stdout.strip().splitlines() if len(l.split()) == 2)
        if estados and all(v == "healthy" for v in estados.values()):
            print("Listo. PostgreSQL en localhost:%s y Neo4j en http://localhost:7474" % env().get("PG_PORT", "5432"))
            return
        time.sleep(5)
    sys.exit("Las bases no respondieron a tiempo. Revisa: docker compose logs")


def down():
    run(COMPOSE + ["down"])


def reset():
    if input("Esto borra las bases de PostgreSQL y Neo4j. Escribe 'borrar' para seguir: ") == "borrar":
        run(COMPOSE + ["down", "-v"])


def psql(ruta_en_contenedor):
    e = env()
    run(COMPOSE + ["exec", "-T", "postgres", "psql", "-U", e.get("PG_USER", "equipo"), "-d", e.get("PG_DB", "movilidad"),
                   "-v", "ON_ERROR_STOP=1", "-f", ruta_en_contenedor])


def db():
    for prep in sorted((RAIZ / "sql").glob("preparar_*.py")):   # archivos que los .sql necesitan
        run([sys.executable, str(prep)])
    archivos = sorted(p for p in (RAIZ / "sql").glob("*.sql"))
    if not archivos:
        sys.exit("No hay archivos .sql en sql/.")
    for p in archivos:
        psql(f"/sql/{p.name}")


def dbtest():
    for p in sorted((RAIZ / "sql" / "tests").glob("*.sql")):
        psql(f"/sql/tests/{p.name}")


def cypher(archivo, carpeta=None):
    cmd = COMPOSE + ["exec", "-T", "neo4j", "cypher-shell", "-u", "neo4j", "-p", env()["NEO4J_PASSWORD"]]
    if carpeta:
        cmd += ["-P", "{dir: '%s'}" % carpeta]
    run(cmd + ["-f", f"/grafo/{archivo}"])


def grafo(fuente="ejemplo"):
    carpeta = "ejemplo" if fuente == "ejemplo" else "red/limpio"
    origen = RAIZ / ("grafo/ejemplo" if fuente == "ejemplo" else "data/red/limpio")
    run([sys.executable, "grafo/validar_csv.py", str(origen)])
    cypher("01_esquema.cypher")
    cypher("02_carga.cypher", carpeta)
    cypher("03_verificacion.cypher")


def gds():
    cypher("04_metricas.cypher")


def reporte():
    run([sys.executable, "grafo/reporte_carga.py"])


def red():
    for s in ["metricas.py", "cuellos_botella.py", "conectividad.py"]:
        run([sys.executable, f"grafo/{s}"])


def avance():
    for s in sorted((RAIZ / "analisis").glob("0*.py")):
        run([sys.executable, s.name], cwd=RAIZ / "analisis")


def test():
    run([sys.executable, "-m", "pytest", "-q", "tests"])


TAREAS = {"entorno": entorno, "up": up, "down": down, "reset": reset, "db": db, "dbtest": dbtest,
          "grafo": grafo, "gds": gds, "reporte": reporte, "red": red, "avance": avance, "test": test}

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in TAREAS:
        print(__doc__)
        sys.exit(1)
    TAREAS[sys.argv[1]](*sys.argv[2:])
