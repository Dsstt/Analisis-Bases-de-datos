"""Pruebas del estimador jerárquico con casos calculados a mano (no necesitan los datos de la encuesta)."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from estimacion.estimador import EstimadorJerarquico, clasificar_rango_dist  # noqa: E402


def viajes(n, duracion, utam_ori="UTAM1", utam_des="UTAM2", upl_ori="1", upl_des="2",
           modo="tm_troncal", franja="valle", distancia=5.0):
    return pd.DataFrame({
        "utam_ori": [utam_ori] * n, "utam_des": [utam_des] * n, "upl_ori": [upl_ori] * n, "upl_des": [upl_des] * n,
        "modo_grupo": [modo] * n, "franja": [franja] * n, "distancia_km": [distancia] * n,
        "rango_dist": [clasificar_rango_dist(distancia)] * n, "duracion_min": duracion,
        "excluido_motivo": [None] * n,
    })


def test_rangos_de_distancia():
    assert clasificar_rango_dist(0.5) == "0-1"
    assert clasificar_rango_dist(1.0) == "1-2"      # el límite inferior pertenece al rango
    assert clasificar_rango_dist(6.99) == "4-7"
    assert clasificar_rango_dist(25) == "20+"


def test_nivel_1_con_percentiles_a_mano():
    # 30 viajes de 1 a 30 minutos: mediana 15,5; P10 = 3,9; P90 = 27,1 (interpolación lineal)
    e = EstimadorJerarquico(viajes(30, list(range(1, 31))))
    r = e.estimar("UTAM1", "UTAM2", "tm_troncal", "valle", minimo=30)
    assert r["nivel"] == 1 and r["n"] == 30
    assert r["p50"] == 15.5
    assert abs(r["p10"] - 3.9) < 1e-9 and abs(r["p90"] - 27.1) < 1e-9


def test_baja_a_nivel_2_si_no_alcanza_el_minimo():
    # El par UTAM1-UTAM2 solo tiene 5 viajes, pero su UPL (1-2) suma 35 con otro par de las mismas UPL
    d = pd.concat([viajes(5, [100] * 5), viajes(30, [40] * 30, utam_ori="UTAM3", utam_des="UTAM4")])
    r = EstimadorJerarquico(d).estimar("UTAM1", "UTAM2", "tm_troncal", "valle", minimo=30)
    assert r["nivel"] == 2 and r["n"] == 35 and r["p50"] == 40


def test_excluidos_no_cuentan():
    d = viajes(30, [10] * 30)
    d.loc[:4, "excluido_motivo"] = "velocidad_implausible"          # quedan 25 válidos
    r = EstimadorJerarquico(d).estimar("UTAM1", "UTAM2", "tm_troncal", "valle", minimo=30, minimo_respaldo=None)
    assert r["nivel"] is None and r["n"] == 0


def test_respaldo_de_confianza_baja():
    # 25 viajes no llegan a 30, pero sí al respaldo de 10: responde con confianza baja
    r = EstimadorJerarquico(viajes(25, [20] * 25)).estimar("UTAM1", "UTAM2", "tm_troncal", "valle", minimo=30)
    assert r["nivel"] == 1 and r["n"] == 25 and r["confianza"] == "baja"
    # con 9 viajes no hay respaldo posible
    r = EstimadorJerarquico(viajes(9, [20] * 9)).estimar("UTAM1", "UTAM2", "tm_troncal", "valle", minimo=30)
    assert r["nivel"] is None


def test_rango_del_par_usa_la_mediana():
    # Tres viajes del mismo par a 3, 5 y 6 km: la mediana (5 km) cae en 4-7, aunque el primero sea 2-4
    d = pd.concat([viajes(1, [20], distancia=3.0), viajes(1, [30], distancia=5.0), viajes(1, [35], distancia=6.0)])
    assert EstimadorJerarquico(d).rangos_od[("UTAM1", "UTAM2")] == "4-7"


def test_predecir_df_coincide_con_estimar():
    d = pd.concat([viajes(30, list(range(1, 31))), viajes(40, [50] * 40, modo="automovil")])
    e = EstimadorJerarquico(d)
    p = e.predecir_df(d.iloc[[0, 35]], minimo=30)
    assert list(p["nivel"]) == [1, 1]
    assert p["p50"].tolist() == [15.5, 50.0]
