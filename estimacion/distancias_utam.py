"""Distancia y rango de distancia para todos los pares de UTAM de Bogotá (116 x 116).

    python -m estimacion.distancias_utam

Escribe tablas/distancia_utam.csv, que usa la consulta para elegir el rango de distancia de un par:
  - pares con viajes en la encuesta (en cualquier sentido): mediana de la distancia de esos viajes, la
    misma medida con que se entrenó el estimador (centroides de ZAT); es igual en ambos sentidos;
  - pares sin viajes: distancia entre centroides de las dos UTAM (dentro de una misma UTAM,
    0,905 x radio equivalente).
Así la consulta puede usar los niveles 3 a 5 para cualquier par, sin pedir --rango-dist.
Necesita data/limpio/viajes_bogota.csv y el shapefile de UTAM en data/crudo_eodh/03_Zonificacion.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from analisis.comun import LIMPIO, TABLAS, leer_shape, utam_norm
from estimacion.estimador import clasificar_rango_dist


def main() -> None:
    u = leer_shape("UTAM").to_crs(3116)
    u = u[u["MUNCodigo"] == 11001].copy()
    u["utam"] = utam_norm(u["UTAM"])
    u = u.set_index("utam")
    ids = list(u.index)
    xy = np.array([[p.x, p.y] for p in u.geometry.centroid])
    dist = np.hypot(xy[:, None, 0] - xy[None, :, 0], xy[:, None, 1] - xy[None, :, 1]) / 1000
    np.fill_diagonal(dist, 0.905 * np.sqrt(u.geometry.area.to_numpy() / np.pi) / 1000)
    d = pd.DataFrame([(a, b, dist[i, j]) for i, a in enumerate(ids) for j, b in enumerate(ids)],
                     columns=["utam_ori", "utam_des", "distancia_km"])
    d["fuente"] = "centroides"

    v = pd.read_csv(LIMPIO / "viajes_bogota.csv", dtype=str)
    v = v[v["excluido_motivo"].isna()]
    # Se juntan los viajes de ida y de vuelta para que la distancia del par sea la misma en ambos sentidos
    # (en zonas grandes, como las UPR, unos pocos viajes de un solo sentido daban rangos distintos).
    v = v.assign(d=v["distancia_km"].astype(float))
    ambos = pd.concat([v[["utam_ori", "utam_des", "d"]],
                       v[["utam_des", "utam_ori", "d"]].set_axis(["utam_ori", "utam_des", "d"], axis=1)])
    med = ambos.groupby(["utam_ori", "utam_des"])["d"].median().rename("mediana").reset_index()
    d = d.merge(med, on=["utam_ori", "utam_des"], how="left")
    obs = d["mediana"].notna()
    d.loc[obs, "distancia_km"] = d.loc[obs, "mediana"]
    d.loc[obs, "fuente"] = "viajes"
    d["rango_dist"] = d["distancia_km"].map(clasificar_rango_dist)   # antes de redondear
    d["distancia_km"] = d["distancia_km"].round(2)
    d[["utam_ori", "utam_des", "distancia_km", "rango_dist", "fuente"]].to_csv(TABLAS / "distancia_utam.csv", index=False)
    print(f"{len(d)} pares de UTAM ({obs.sum()} con viajes, {(~obs).sum()} por centroides) -> tablas/distancia_utam.csv")


if __name__ == "__main__":
    main()
