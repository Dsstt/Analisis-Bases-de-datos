"""Métricas de centralidad de las estaciones de la red troncal (NetworkX).

    python grafo/metricas.py                 # red real de data/red/limpio
    python grafo/metricas.py --red grafo/ejemplo --salida /tmp/metricas.csv

Escribe tablas/metricas_estacion.csv, una fila por estación:
  grado                 estaciones vecinas (tramos consecutivos y el transbordo a pie)
  servicios_paran       servicios del GTFS que paran en la estación (de servicio_paradas.csv)
  upz_800m              UPZ que tienen la estación a 800 m o menos (tabla puente)
  intermediacion        intermediación (betweenness) con peso = distancia del tramo, normalizada entre 0 y 1:
                        fracción de los caminos más cortos entre pares de estaciones que pasan por ella
  intermediacion_pares  la misma, sin normalizar: número de pares de estaciones cuyo camino más corto la cruza
  distancia_media_km    distancia media por la red hasta las demás estaciones
  cercania              1 / distancia_media_km (más alto = más central)
  pagerank              PageRank sin pesos (amortiguación 0,85)
El grado, la intermediación y el PageRank también se calculan en Neo4j con grafo/04_metricas.cypher (GDS);
grafo/reporte_carga.py compara los dos resultados. Esta tabla es la que se usa en el informe.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import networkx as nx
import pandas as pd

from red_comun import RED, TABLAS, accesos, grafo_estaciones, leer


def pagerank(G: nx.Graph, alpha: float = 0.85, tol: float = 1e-12, max_iter: int = 1000) -> dict[str, float]:
    """PageRank sin pesos por iteración de potencias. Da lo mismo que nx.pagerank(G, weight=None), pero no
    necesita scipy (que no está en requirements.txt)."""
    nodos = list(G)
    n = len(nodos)
    x = dict.fromkeys(nodos, 1 / n)
    for _ in range(max_iter):
        colgantes = alpha * sum(x[v] for v in nodos if G.degree(v) == 0) / n
        nuevo = {v: (1 - alpha) / n + colgantes + alpha * sum(x[u] / G.degree(u) for u in G.neighbors(v)) for v in nodos}
        if sum(abs(nuevo[v] - x[v]) for v in nodos) < n * tol:
            return nuevo
        x = nuevo
    return x


def calcular(carpeta: Path) -> pd.DataFrame:
    G = grafo_estaciones(carpeta)
    if not nx.is_connected(G):
        print(f"Aviso: la red tiene {nx.number_connected_components(G)} componentes; la cercanía se calcula en cada una.")
    bet = nx.betweenness_centrality(G, weight="w", normalized=True)
    bet_pares = nx.betweenness_centrality(G, weight="w", normalized=False)
    largo = dict(nx.all_pairs_dijkstra_path_length(G, weight="w"))
    pr = pagerank(G, alpha=0.85)

    sp = Path(carpeta) / "servicio_paradas.csv"
    paran = leer(carpeta, "servicio_paradas.csv").groupby("estacion_id")["servicio"].nunique() if sp.exists() else pd.Series(dtype=int)
    n_upz = pd.Series({e: sum(e in d for d in accesos(carpeta).values()) for e in G.nodes})

    filas = []
    for e, at in G.nodes(data=True):
        otras = [d for k, d in largo[e].items() if k != e]
        media_km = sum(otras) / len(otras) / 1000 if otras else float("nan")
        filas.append({
            "estacion_id": e, "nombre": at["nombre"], "troncal": at["troncal"], "grado": G.degree(e),
            "servicios_paran": int(paran.get(e, 0)), "upz_800m": int(n_upz.get(e, 0)),
            "intermediacion": round(bet[e], 4), "intermediacion_pares": round(bet_pares[e], 1),
            "distancia_media_km": round(media_km, 2), "cercania": round(1 / media_km, 4),
            "pagerank": round(pr[e], 5),
        })
    m = pd.DataFrame(filas).sort_values(["intermediacion", "estacion_id"], ascending=[False, True])
    m.insert(0, "puesto_intermediacion", range(1, len(m) + 1))
    return m


def top(m: pd.DataFrame, col: str, n: int = 10, menor: bool = False) -> pd.DataFrame:
    return m.sort_values([col, "estacion_id"], ascending=[menor, True]).head(n)[["estacion_id", "nombre", "troncal", col]]


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--red", default=str(RED), help="carpeta con los CSV de la red")
    p.add_argument("--salida", default=str(TABLAS / "metricas_estacion.csv"))
    a = p.parse_args()
    m = calcular(Path(a.red))
    m.to_csv(a.salida, index=False)
    pd.set_option("display.width", 140)
    print(f"{len(m)} estaciones -> {a.salida}\n")
    print("Intermediación (pares de estaciones cuyo camino más corto pasa por la estación):")
    print(top(m, "intermediacion").to_string(index=False), "\n")
    print("Cercanía (distancia media por la red a las demás estaciones, km):")
    print(top(m, "distancia_media_km", menor=True).to_string(index=False), "\n")
    print("PageRank:")
    print(top(m, "pagerank").to_string(index=False), "\n")
    print("Grado:", m["grado"].value_counts().sort_index().to_dict())


if __name__ == "__main__":
    main()