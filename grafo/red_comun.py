"""Funciones comunes para analizar la red troncal en Python (NetworkX), sin pasar por Neo4j.

Leen los mismos CSV que carga Neo4j (data/red/limpio, formato en grafo/README.md), así que los resultados
de metricas.py, cuellos_botella.py y conectividad.py corresponden al grafo cargado.
"""
from __future__ import annotations

from collections import defaultdict
from pathlib import Path

import networkx as nx
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
RED = RAIZ / "data" / "red" / "limpio"
TABLAS = RAIZ / "tablas"


def leer(carpeta: Path, nombre: str) -> pd.DataFrame:
    p = Path(carpeta) / nombre
    if not p.exists():
        raise SystemExit(f"No encuentro {p}. Genera la red con: python grafo/gtfs_a_csv.py "
                         "(o descomprime red_limpio_2023 en data/red/limpio)")
    return pd.read_csv(p, dtype=str, keep_default_na=False)


def servicios(texto: str) -> frozenset:
    return frozenset(s for s in texto.split("|") if s)


def grafo_estaciones(carpeta: Path = RED) -> nx.Graph:
    """Grafo no dirigido de estaciones. Peso `w` = distancia del tramo en metros (los transbordos a pie
    pesan su distancia: 164 m en AV. Jiménez). Cada arista guarda `tipo` y el conjunto de `servicios`."""
    est = leer(carpeta, "estaciones.csv")
    con = leer(carpeta, "conexiones.csv")
    et = leer(carpeta, "estacion_troncal.csv")
    troncales = et.groupby("estacion_id")["troncal_id"].agg(lambda s: "|".join(sorted(set(s)))).to_dict()
    G = nx.Graph()
    for r in est.itertuples():
        G.add_node(r.estacion_id, nombre=r.nombre, troncal=troncales.get(r.estacion_id, ""))
    for r in con.itertuples():
        G.add_edge(r.origen_id, r.destino_id, w=float(r.distancia_m), tipo=r.tipo, servicios=servicios(r.servicios))
    return G


def accesos(carpeta: Path = RED) -> dict[str, dict[str, float]]:
    """{upz: {estación: distancia en metros}} con las estaciones a 800 m o menos (tabla puente)."""
    ze = leer(carpeta, "zona_estacion.csv")
    acc: dict[str, dict[str, float]] = defaultdict(dict)
    for r in ze.itertuples():
        acc[r.upz_codigo][r.estacion_id] = float(r.distancia_m)
    return dict(acc)


def zonas(carpeta: Path = RED) -> pd.DataFrame:
    return leer(carpeta, "upz.csv")
