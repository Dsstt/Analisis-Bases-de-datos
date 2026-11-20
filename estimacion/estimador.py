from __future__ import annotations

import numpy as np
import pandas as pd

NIVELES = [
    ["utam_ori", "utam_des", "modo_grupo", "franja"],
    ["upl_ori", "upl_des", "modo_grupo", "franja"],
    ["upl_ori", "modo_grupo", "franja", "rango_dist"],
    ["modo_grupo", "franja", "rango_dist"],
    ["modo_grupo", "rango_dist"],
]

BINS_DIST = [0.0, 1.0, 2.0, 4.0, 7.0, 12.0, 20.0, np.inf]
LABELS_DIST = ["0-1", "1-2", "2-4", "4-7", "7-12", "12-20", "20+"]


def clasificar_rango_dist(distancia_km: float) -> str:
    """Convierte una distancia en km al tramo ordinal usado en los niveles 3 a 5."""
    idx = int(np.digitize(distancia_km, BINS_DIST[1:-1], right=False))
    return LABELS_DIST[idx]


def calcular_estadisticas(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    """Calcula n, P10, P50 y P90 de duracion_min agrupando por cols."""
    g = df.groupby(cols, observed=True)["duracion_min"]
    return pd.concat(
        [
            g.size().rename("n"),
            g.quantile(0.10).rename("p10"),
            g.median().rename("p50"),
            g.quantile(0.90).rename("p90"),
        ],
        axis=1,
    ).reset_index()


class EstimadorJerarquico:
    """Estimador jerárquico de 5 niveles para tiempos de viaje en Bogotá."""

    def __init__(
        self,
        viajes: pd.DataFrame,
        mapa_utam_upl: dict[str, str] | None = None,
        rangos_od: dict[tuple[str, str], str] | None = None,
    ) -> None:
        validos = viajes
        if "excluido_motivo" in validos.columns:
            validos = validos[validos["excluido_motivo"].isna()].copy()

        self.tablas: dict[int, pd.DataFrame] = {}
        for k, cols in enumerate(NIVELES, start=1):
            self.tablas[k] = calcular_estadisticas(validos, cols).set_index(cols)

        # Catálogo UTAM -> UPL (se completa con los viajes si no se pasa externo)
        self.mapa_utam_upl: dict[str, str] = {}
        for col_u, col_p in [("utam_ori", "upl_ori"), ("utam_des", "upl_des")]:
            if col_u in validos.columns and col_p in validos.columns:
                pares = validos[[col_u, col_p]].dropna().drop_duplicates()
                self.mapa_utam_upl.update(dict(zip(pares[col_u], pares[col_p])))
        if mapa_utam_upl:
            self.mapa_utam_upl.update(mapa_utam_upl)

        # Catálogo (utam_ori, utam_des) -> rango_dist
        self.rangos_od: dict[tuple[str, str], str] = {}
        if {"utam_ori", "utam_des", "rango_dist"}.issubset(validos.columns):
            pares_od = (
                validos[["utam_ori", "utam_des", "rango_dist"]]
                .dropna()
                .drop_duplicates(subset=["utam_ori", "utam_des"])
            )
            self.rangos_od.update(
                {
                    (row.utam_ori, row.utam_des): row.rango_dist
                    for row in pares_od.itertuples(index=False)
                }
            )
        if rangos_od:
            self.rangos_od.update(rangos_od)

    def estimar(
        self,
        origen: str,
        destino: str,
        modo: str,
        franja: str,
        minimo: int = 30,
        rango_dist: str | None = None,
    ) -> dict[str, float | int | None]:
        """Estima mediana (P50) e intervalo P10-P90 usando el primer nivel con n >= minimo."""
        upl_ori = self.mapa_utam_upl.get(origen)
        upl_des = self.mapa_utam_upl.get(destino)
        rango = rango_dist if rango_dist is not None else self.rangos_od.get((origen, destino))

        claves_por_nivel: dict[int, tuple | None] = {
            1: (origen, destino, modo, franja),
            2: (upl_ori, upl_des, modo, franja) if (upl_ori and upl_des) else None,
            3: (upl_ori, modo, franja, rango) if (upl_ori and rango) else None,
            4: (modo, franja, rango) if rango else None,
            5: (modo, rango) if rango else None,
        }

        for nivel in range(1, 6):
            clave = claves_por_nivel[nivel]
            if clave is None:
                continue
            tabla = self.tablas[nivel]
            if clave in tabla.index:
                fila = tabla.loc[clave]
                if int(fila["n"]) >= minimo:
                    return {
                        "p50": float(fila["p50"]),
                        "p10": float(fila["p10"]),
                        "p90": float(fila["p90"]),
                        "n": int(fila["n"]),
                        "nivel": nivel,
                    }

        return {"p50": None, "p10": None, "p90": None, "n": 0, "nivel": None}

    def predecir_df(self, df: pd.DataFrame, minimo: int = 30) -> pd.DataFrame:
        """Predicción vectorizada sobre un DataFrame (útil para validación cruzada)."""
        out = pd.DataFrame(
            {"p10": np.nan, "p50": np.nan, "p90": np.nan, "nivel": np.nan, "n": np.nan},
            index=df.index,
        )
        for k, cols in enumerate(NIVELES, start=1):
            stats_k = self.tablas[k].reset_index()
            s = df[cols].merge(stats_k, on=cols, how="left").set_index(df.index)
            usar = out["nivel"].isna() & (s["n"] >= minimo)
            out.loc[usar, ["p10", "p50", "p90", "n"]] = s.loc[usar, ["p10", "p50", "p90", "n"]]
            out.loc[usar, "nivel"] = k
        return out


def estimar(
    origen: str,
    destino: str,
    modo: str,
    franja: str,
    viajes: pd.DataFrame,
    minimo: int = 30,
    mapa_utam_upl: dict[str, str] | None = None,
    rangos_od: dict[tuple[str, str], str] | None = None,
    rango_dist: str | None = None,
) -> dict[str, float | int | None]:
    """Función directa compatible con el contrato del proyecto."""
    modelo = EstimadorJerarquico(
        viajes=viajes,
        mapa_utam_upl=mapa_utam_upl,
        rangos_od=rangos_od,
    )
    return modelo.estimar(
        origen=origen,
        destino=destino,
        modo=modo,
        franja=franja,
        minimo=minimo,
        rango_dist=rango_dist,
    )