"""Valida que los CSV de la red cumplan el formato acordado antes de cargarlos a Neo4j.

    python grafo/validar_csv.py grafo/ejemplo
    python grafo/validar_csv.py data/red/limpio

Sale con código 1 y lista los problemas si algo no cumple. Formato en grafo/README.md.
"""
import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path

COLUMNAS = {
    "troncales.csv": ["troncal_id", "nombre"],
    "estaciones.csv": ["estacion_id", "nombre", "lon", "lat"],
    "estacion_troncal.csv": ["estacion_id", "troncal_id", "orden"],
    "conexiones.csv": ["origen_id", "destino_id", "troncal_id", "distancia_m", "tipo", "servicios"],
    "upz.csv": ["upz_codigo", "nombre", "upl"],
    "zona_estacion.csv": ["upz_codigo", "estacion_id", "distancia_m"],
}
BOGOTA = (-74.35, -73.95, 4.40, 4.85)   # lon min, lon max, lat min, lat max


def leer(carpeta, nombre, errores):
    p = carpeta / nombre
    if not p.exists():
        errores.append(f"falta {nombre}")
        return []
    with open(p, encoding="utf-8-sig", newline="") as f:
        r = csv.DictReader(f)
        if r.fieldnames != COLUMNAS[nombre]:
            errores.append(f"{nombre}: columnas {r.fieldnames}, se esperaban {COLUMNAS[nombre]}")
            return []
        return list(r)


def validar(carpeta: Path):
    e = []
    T = {n: leer(carpeta, n, e) for n in COLUMNAS}
    if e:
        return e
    tron = {f["troncal_id"] for f in T["troncales.csv"]}
    est = [f["estacion_id"] for f in T["estaciones.csv"]]
    upz = {f["upz_codigo"] for f in T["upz.csv"]}
    for nombre, ids in [("estaciones.csv", est), ("troncales.csv", [f["troncal_id"] for f in T["troncales.csv"]]),
                        ("upz.csv", [f["upz_codigo"] for f in T["upz.csv"]])]:
        dup = [k for k, n in Counter(ids).items() if n > 1]
        if dup:
            e.append(f"{nombre}: ids repetidos {dup[:5]}")
    est = set(est)
    for f in T["estaciones.csv"]:
        try:
            lon, lat = float(f["lon"]), float(f["lat"])
            if not (BOGOTA[0] <= lon <= BOGOTA[1] and BOGOTA[2] <= lat <= BOGOTA[3]):
                e.append(f"estaciones.csv: {f['estacion_id']} fuera de Bogotá ({lon}, {lat}); ¿lon y lat invertidas?")
        except ValueError:
            e.append(f"estaciones.csv: {f['estacion_id']} sin coordenadas numéricas")
    ordenes = defaultdict(list)
    for f in T["estacion_troncal.csv"]:
        if f["estacion_id"] not in est: e.append(f"estacion_troncal.csv: estación desconocida {f['estacion_id']}")
        if f["troncal_id"] not in tron: e.append(f"estacion_troncal.csv: troncal desconocida {f['troncal_id']}")
        ordenes[f["troncal_id"]].append(int(f["orden"]))
    for t, o in ordenes.items():
        if sorted(o) != list(range(1, len(o) + 1)):
            e.append(f"estacion_troncal.csv: el orden de {t} no va de 1 a {len(o)} sin saltos")
    sin_troncal = est - {f["estacion_id"] for f in T["estacion_troncal.csv"]}
    if sin_troncal: e.append(f"estaciones sin troncal: {sorted(sin_troncal)[:5]}")
    for f in T["conexiones.csv"]:
        for c in ("origen_id", "destino_id"):
            if f[c] not in est: e.append(f"conexiones.csv: estación desconocida {f[c]}")
        if f["tipo"] not in ("consecutiva", "transbordo"): e.append(f"conexiones.csv: tipo inválido '{f['tipo']}'")
        if f["tipo"] == "consecutiva" and f["troncal_id"] not in tron: e.append(f"conexiones.csv: consecutiva sin troncal válida {f['origen_id']}-{f['destino_id']}")
        try:
            d = float(f["distancia_m"])
            if d <= 0 or (f["tipo"] == "transbordo" and d > 200): e.append(f"conexiones.csv: distancia fuera de rango {f['origen_id']}-{f['destino_id']}: {d}")
        except ValueError:
            e.append(f"conexiones.csv: distancia no numérica {f['origen_id']}-{f['destino_id']}")
    conectadas = {f[c] for f in T["conexiones.csv"] for c in ("origen_id", "destino_id")}
    if est - conectadas: e.append(f"estaciones sin ninguna conexión: {sorted(est - conectadas)[:5]}")
    for f in T["zona_estacion.csv"]:
        if f["upz_codigo"] not in upz: e.append(f"zona_estacion.csv: UPZ desconocida {f['upz_codigo']}")
        if f["estacion_id"] not in est: e.append(f"zona_estacion.csv: estación desconocida {f['estacion_id']}")
    return e


if __name__ == "__main__":
    carpeta = Path(sys.argv[1] if len(sys.argv) > 1 else "grafo/ejemplo")
    errores = validar(carpeta)
    if errores:
        print(f"{len(errores)} problema(s) en {carpeta}:")
        print("\n".join(f"  - {x}" for x in errores[:50]))
        sys.exit(1)
    print(f"{carpeta}: los CSV cumplen el formato acordado.")
