from __future__ import annotations

import numpy as np
import pandas as pd

COLS_BASE = ["modo_grupo", "franja"]
COLS_CATEGORICAS = ["modo_grupo", "franja", "upl_ori", "upl_des"]


def construir_matriz_diseno(
    df: pd.DataFrame,
    categorias: dict[str, list[str]],
) -> np.ndarray:
    """Construye la matriz X para log(duracion_min) con pendientes por modo."""
    log_dist = np.log(df["distancia_km"].clip(lower=0.1)).to_numpy(dtype=float)
    columnas = [np.ones(len(df), dtype=float), log_dist]

    for col in COLS_CATEGORICAS:
        niveles = categorias[col]
        for nivel in niveles[1:]:
            columnas.append((df[col] == nivel).to_numpy(dtype=float))

    for nivel_modo in categorias["modo_grupo"][1:]:
        columnas.append((df["modo_grupo"] == nivel_modo).to_numpy(dtype=float) * log_dist)

    return np.column_stack(columnas)


class RegresionDuracion:
    """Modelo de comparación: regresión log-lineal con intervalos empíricos por modo."""

    def __init__(self) -> None:
        self.categorias: dict[str, list[str]] = {}
        self.beta: np.ndarray | None = None
        self.cuantiles_modo: pd.DataFrame | None = None
        self.cuantiles_globales: np.ndarray | None = None

    def ajustar(self, tr: pd.DataFrame) -> RegresionDuracion:
        validos = tr
        if "excluido_motivo" in validos.columns:
            validos = validos[validos["excluido_motivo"].isna()].copy()

        self.categorias = {
            col: sorted(validos[col].dropna().unique().tolist())
            for col in COLS_CATEGORICAS
        }
        X = construir_matriz_diseno(validos, self.categorias)
        y = np.log(validos["duracion_min"].to_numpy(dtype=float))

        self.beta, *_ = np.linalg.lstsq(X, y, rcond=None)
        residuos = pd.Series(y - X @ self.beta, index=validos.index)

        self.cuantiles_modo = (
            residuos.groupby(validos["modo_grupo"])
            .quantile([0.10, 0.50, 0.90])
            .unstack()
        )
        self.cuantiles_globales = residuos.quantile([0.10, 0.50, 0.90]).to_numpy(dtype=float)
        return self

    def predecir_df(self, te: pd.DataFrame) -> pd.DataFrame:
        if self.beta is None or self.cuantiles_modo is None or self.cuantiles_globales is None:
            raise RuntimeError("Debes llamar a ajustar() antes de predecir.")

        X_te = construir_matriz_diseno(te, self.categorias)
        pred_log = X_te @ self.beta

        qq = self.cuantiles_modo.reindex(te["modo_grupo"]).to_numpy(dtype=float)
        faltantes = np.isnan(qq).any(axis=1)
        if faltantes.any():
            qq[faltantes] = self.cuantiles_globales

        return pd.DataFrame(
            {
                "p10": np.exp(pred_log + qq[:, 0]),
                "p50": np.exp(pred_log + qq[:, 1]),
                "p90": np.exp(pred_log + qq[:, 2]),
            },
            index=te.index,
        )


def predecir_linea_base(tr: pd.DataFrame, te: pd.DataFrame) -> pd.DataFrame:
    """Línea base: percentiles 10, 50 y 90 por modo_grupo y franja."""
    g = tr.groupby(COLS_BASE, observed=True)["duracion_min"]
    stats = pd.concat(
        [
            g.quantile(0.10).rename("p10"),
            g.median().rename("p50"),
            g.quantile(0.90).rename("p90"),
        ],
        axis=1,
    ).reset_index()

    s = te[COLS_BASE].merge(stats, on=COLS_BASE, how="left").set_index(te.index)
    return s[["p10", "p50", "p90"]]
