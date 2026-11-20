import numpy as np
import pandas as pd

from estimacion.regresion import RegresionDuracion, predecir_linea_base
from estimacion.validacion import ejecutar_validacion


def _base_sintetica_cv() -> pd.DataFrame:
    rng = np.random.default_rng(42)
    filas = []
    for fold in range(5):
        for i in range(12):
            modo = "automovil" if i % 2 == 0 else "tm_troncal"
            franja = "pico_manana" if i % 3 == 0 else "valle"
            dist = 2.0 + (i % 5) * 2.5
            dur = 10.0 + dist * (2.5 if modo == "automovil" else 3.5) + rng.normal(0, 1.5)
            filas.append(
                {
                    "fold": fold,
                    "utam_ori": "UTAM35" if i < 6 else "UTAM37",
                    "utam_des": "UTAM36",
                    "upl_ori": "UPL01",
                    "upl_des": "UPL02",
                    "modo_grupo": modo,
                    "franja": franja,
                    "distancia_km": dist,
                    "rango_dist": "4-7",
                    "duracion_min": max(5.0, round(dur, 1)),
                }
            )
    return pd.DataFrame(filas)


def test_regresion_y_linea_base():
    df = _base_sintetica_cv()
    tr, te = df[df["fold"] != 0], df[df["fold"] == 0]

    modelo = RegresionDuracion().ajustar(tr)
    pred = modelo.predecir_df(te)
    assert list(pred.columns) == ["p10", "p50", "p90"]
    assert (pred["p10"] <= pred["p50"]).all()
    assert (pred["p50"] <= pred["p90"]).all()

    base = predecir_linea_base(tr, te)
    assert len(base) == len(te)


def test_validacion_cruzada_completa(tmp_path):
    df = _base_sintetica_cv()
    csv_tmp = tmp_path / "viajes_test.csv"
    df.to_csv(csv_tmp, index=False)

    res = ejecutar_validacion(ruta_viajes=csv_tmp, minimo=5, guardar_tablas=False)
    assert {"jerarquico", "regresion", "linea_base"} == set(
        res["resultados_validacion"].query("nivel_agregacion == 'general'")["modelo"]
    )
    assert "pct_niveles_1_3" in res["error_por_upz"].columns
