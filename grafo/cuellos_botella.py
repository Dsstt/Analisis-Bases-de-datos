"""Cuellos de botella: cuánto empeora la conexión entre UPZ si se cierra cada estación troncal.

    python grafo/cuellos_botella.py
    python grafo/cuellos_botella.py --red grafo/ejemplo --salida /tmp/cuellos.csv

Distancia entre dos UPZ A y B = la menor de (caminata de A a una estación) + (recorrido por la red) +
(caminata de la estación a B), con las estaciones a 800 m o menos de cada UPZ (tabla puente) y las
distancias en línea recta de los CSV. Solo entran las 88 UPZ con alguna estación cerca.

Eficiencia de la red entre UPZ (Latora y Marchiori) = promedio de 1 / distancia sobre todos los pares
ordenados de UPZ distintas; un par sin camino aporta 0. Para que las UPZ vecinas, que comparten estación,
no dominen el promedio, las distancias menores a --piso km cuentan como --piso km (por defecto 1 km:
a esa distancia nadie depende de TransMilenio).

Dos escenarios por estación (se prueban las 149):
  cierre      la estación no recibe ni deja pasajeros, pero los buses pasan: sus dos tramos se unen solo
              si algún servicio recorre ambos; se pierden su transbordo y el acceso desde las UPZ.
  remocion    la estación y sus tramos desaparecen (obra, bloqueo de la vía): nadie pasa por ahí.
Resultado en tablas/cuellos_botella.csv: pérdida de eficiencia (%), pares de UPZ que quedan sin camino,
UPZ que se quedan sin ninguna estación y aumento medio de la distancia de los pares que siguen conectados.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import networkx as nx
import numpy as np
import pandas as pd

from red_comun import RED, TABLAS, accesos, grafo_estaciones

PISO_KM = 1.0


def distancias_upz(G: nx.Graph, acc: dict[str, dict[str, float]], zonas: list[str]) -> np.ndarray:
    """Matriz (km) de distancias entre UPZ por la red; np.inf si no hay camino o la UPZ no tiene estación."""
    D = np.full((len(zonas), len(zonas)), np.inf)
    for i, a in enumerate(zonas):
        fuentes = {e: d for e, d in acc.get(a, {}).items() if e in G}
        if not fuentes:
            continue
        H = G.copy()
        H.add_node("_origen")
        for e, d in fuentes.items():
            H.add_edge("_origen", e, w=d)
        largo = nx.single_source_dijkstra_path_length(H, "_origen", weight="w")
        for j, b in enumerate(zonas):
            cand = [largo[e] + d for e, d in acc.get(b, {}).items() if e in largo and e != "_origen"]
            if cand:
                D[i, j] = min(cand) / 1000
    return D


def eficiencia(D: np.ndarray, piso: float) -> float:
    n = len(D)
    fuera = ~np.eye(n, dtype=bool)
    inv = np.where(np.isfinite(D), 1 / np.maximum(D, piso), 0.0)
    return inv[fuera].mean()


def cerrar(G: nx.Graph, s: str) -> nx.Graph:
    """La estación s deja de recibir pasajeros: los servicios que la cruzan siguen de un vecino al otro."""
    H = G.copy()
    vec = list(G.neighbors(s))
    for i, u in enumerate(vec):
        for v in vec[i + 1:]:
            comunes = G.edges[u, s]["servicios"] & G.edges[s, v]["servicios"]
            if comunes:
                w = G.edges[u, s]["w"] + G.edges[s, v]["w"]
                if H.has_edge(u, v):
                    H.edges[u, v]["w"] = min(H.edges[u, v]["w"], w)
                    H.edges[u, v]["servicios"] = H.edges[u, v]["servicios"] | comunes
                else:
                    H.add_edge(u, v, w=w, tipo="paso", servicios=frozenset(comunes))
    H.remove_node(s)
    return H


def calcular(carpeta: Path, piso: float = PISO_KM) -> tuple[pd.DataFrame, dict]:
    G = grafo_estaciones(carpeta)
    acc = accesos(carpeta)
    zonas = sorted(z for z, d in acc.items() if any(e in G for e in d))
    fuera = ~np.eye(len(zonas), dtype=bool)
    D0 = distancias_upz(G, acc, zonas)
    E0 = eficiencia(D0, piso)
    sin_camino0 = int((~np.isfinite(D0[fuera])).sum())
    base = {"upz": len(zonas), "pares": int(fuera.sum()), "eficiencia": E0, "sin_camino": sin_camino0,
            "distancia_media_km": float(D0[fuera][np.isfinite(D0[fuera])].mean())}

    bet = nx.betweenness_centrality(G, weight="w")
    filas = []
    for s in sorted(G.nodes):
        acc_sin = {z: {e: d for e, d in est.items() if e != s} for z, est in acc.items()}
        sin_acceso = [z for z in zonas if not acc_sin[z]]
        fila = {"estacion_id": s, "nombre": G.nodes[s]["nombre"], "troncal": G.nodes[s]["troncal"],
                "intermediacion": round(bet[s], 4), "upz_sin_estacion": len(sin_acceso),
                "upz_sin_estacion_lista": "|".join(sin_acceso)}
        for esc, H in (("cierre", cerrar(G, s)), ("remocion", G.subgraph(n for n in G if n != s))):
            D = distancias_upz(H, acc_sin, zonas)
            ok = np.isfinite(D0) & np.isfinite(D) & fuera
            fila[f"{esc}_perdida_eficiencia_pct"] = round(100 * (1 - eficiencia(D, piso) / E0), 2)
            fila[f"{esc}_pares_sin_camino"] = int((~np.isfinite(D[fuera])).sum()) - sin_camino0
            fila[f"{esc}_aumento_km"] = round(float((D[ok] - D0[ok]).mean()), 3) if ok.any() else 0.0
        filas.append(fila)

    r = pd.DataFrame(filas).sort_values(["cierre_perdida_eficiencia_pct", "estacion_id"], ascending=[False, True])
    r.insert(0, "puesto", range(1, len(r) + 1))
    r["top10pct_intermediacion"] = r["intermediacion"] >= r["intermediacion"].quantile(0.9)
    return r, base


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--red", default=str(RED))
    p.add_argument("--salida", default=str(TABLAS / "cuellos_botella.csv"))
    p.add_argument("--piso", type=float, default=PISO_KM, help="distancia mínima entre UPZ en km (por defecto 1)")
    a = p.parse_args()
    r, b = calcular(Path(a.red), a.piso)
    r.to_csv(a.salida, index=False)
    print(f"{b['upz']} UPZ con estación a 800 m · {b['pares']} pares ordenados · eficiencia base {b['eficiencia']:.4f} · "
          f"distancia media {b['distancia_media_km']:.1f} km · pares sin camino {b['sin_camino']}")

    pd.set_option("display.width", 160)
    cols = ["puesto", "estacion_id", "nombre", "troncal", "cierre_perdida_eficiencia_pct", "cierre_pares_sin_camino",
            "remocion_perdida_eficiencia_pct", "remocion_pares_sin_camino", "upz_sin_estacion", "top10pct_intermediacion"]
    print(f"\n{len(r)} estaciones -> {a.salida}\n\n10 estaciones cuyo cierre más reduce la eficiencia entre UPZ:")
    print(r.head(10)[cols].to_string(index=False))
    print("\n10 estaciones cuya remoción (sin paso de buses) más reduce la eficiencia:")
    rem = r.sort_values(["remocion_perdida_eficiencia_pct", "estacion_id"], ascending=[False, True])
    print(rem.head(10)[cols].to_string(index=False))
    n_top = int(r["top10pct_intermediacion"].sum())
    print(f"\nDe las {n_top} estaciones con mayor intermediación (10 % superior), {int(r.head(n_top)['top10pct_intermediacion'].sum())} "
          f"están entre las {n_top} cuyo cierre más reduce la eficiencia y {int(rem.head(n_top)['top10pct_intermediacion'].sum())} "
          f"entre las {n_top} cuya remoción más la reduce.")
    print(f"Estaciones cuya remoción deja pares de UPZ sin camino: {int((r['remocion_pares_sin_camino'] > 0).sum())} de {len(r)}.")


if __name__ == "__main__":
    main()
