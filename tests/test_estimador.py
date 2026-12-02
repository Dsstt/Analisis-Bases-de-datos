import pandas as pd
import pytest

from estimacion.estimador import EstimadorJerarquico, clasificar_rango_dist, estimar


def _datos_sinteticos() -> pd.DataFrame:
    # Celda exacta (UTAM35 -> UTAM36, automovil, pico_manana): 2 viajes [10, 20]
    # Misma UPL (UPL01 -> UPL02, automovil, pico_manana) con otro par UTAM: 3 viajes [30, 40, 50]
    # Total en Nivel 2 = 5 viajes [10, 20, 30, 40, 50] -> P10=14.0, P50=30.0, P90=46.0
    filas = [
        ("UTAM35", "UTAM36", "UPL01", "UPL02", "automovil", "pico_manana", "4-7", 10.0),
        ("UTAM35", "UTAM36", "UPL01", "UPL02", "automovil", "pico_manana", "4-7", 20.0),
        ("UTAM37", "UTAM38", "UPL01", "UPL02", "automovil", "pico_manana", "4-7", 30.0),
        ("UTAM37", "UTAM38", "UPL01", "UPL02", "automovil", "pico_manana", "4-7", 40.0),
        ("UTAM37", "UTAM38", "UPL01", "UPL02", "automovil", "pico_manana", "4-7", 50.0),
        # Viajes con origen en zona rural UPR1 (se deben conservar)
        ("UPR1", "UTAM35", "UPL_RURAL", "UPL01", "bus_zonal_sitp", "valle", "12-20", 40.0),
        ("UPR1", "UTAM35", "UPL_RURAL", "UPL01", "bus_zonal_sitp", "valle", "12-20", 50.0),
        ("UPR1", "UTAM35", "UPL_RURAL", "UPL01", "bus_zonal_sitp", "valle", "12-20", 60.0),
    ]
    return pd.DataFrame(
        filas,
        columns=[
            "utam_ori",
            "utam_des",
            "upl_ori",
            "upl_des",
            "modo_grupo",
            "franja",
            "rango_dist",
            "duracion_min",
        ],
    )


def test_nivel_1_cuando_alcanza_minimo():
    df = _datos_sinteticos()
    res = estimar("UTAM35", "UTAM36", "automovil", "pico_manana", viajes=df, minimo=2)
    assert res["nivel"] == 1
    assert res["n"] == 2
    assert res["p50"] == pytest.approx(15.0)
    assert res["p10"] == pytest.approx(11.0)
    assert res["p90"] == pytest.approx(19.0)


def test_cascada_a_nivel_2_calculado_a_mano():
    df = _datos_sinteticos()
    # Nivel 1 tiene n=2 (< 3), así que cae a Nivel 2 con n=5: [10, 20, 30, 40, 50]
    res = estimar("UTAM35", "UTAM36", "automovil", "pico_manana", viajes=df, minimo=3)
    assert res["nivel"] == 2
    assert res["n"] == 5
    assert res["p10"] == pytest.approx(14.0)
    assert res["p50"] == pytest.approx(30.0)
    assert res["p90"] == pytest.approx(46.0)


def test_cascada_hasta_nivel_5():
    df = _datos_sinteticos()
    # Consulta de noche no existe en niveles 1..4, pero sí en Nivel 5 (modo, rango_dist)
    res = estimar("UTAM35", "UTAM36", "automovil", "noche", viajes=df, minimo=5)
    assert res["nivel"] == 5
    assert res["n"] == 5
    assert res["p50"] == pytest.approx(30.0)


def test_conserva_upr_rurales():
    df = _datos_sinteticos()
    res = estimar("UPR1", "UTAM35", "bus_zonal_sitp", "valle", viajes=df, minimo=3)
    assert res["nivel"] == 1
    assert res["n"] == 3
    assert res["p50"] == pytest.approx(50.0)


def test_sin_datos_suficientes_devuelve_none():
    df = _datos_sinteticos()
    res = estimar("UTAM35", "UTAM36", "automovil", "pico_manana", viajes=df, minimo=10)
    assert res["nivel"] is None
    assert res["n"] == 0
    assert res["p50"] is None


def test_clasificacion_rango_dist():
    assert clasificar_rango_dist(0.5) == "0-1"
    assert clasificar_rango_dist(1.0) == "1-2"
    assert clasificar_rango_dist(6.9) == "4-7"
    assert clasificar_rango_dist(25.0) == "20+"