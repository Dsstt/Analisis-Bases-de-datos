import json
import pandas as pd

from estimacion.consulta import main


def _crear_csv_prueba(tmp_path):
    filas = [
        # automovil: mediana 30.0 min
        ("UTAM35", "UTAM36", "UPL01", "UPL02", "automovil", "pico_manana", "4-7", 20.0),
        ("UTAM35", "UTAM36", "UPL01", "UPL02", "automovil", "pico_manana", "4-7", 30.0),
        ("UTAM35", "UTAM36", "UPL01", "UPL02", "automovil", "pico_manana", "4-7", 40.0),
        # moto: mediana 18.0 min (alternativa más corta)
        ("UTAM35", "UTAM36", "UPL01", "UPL02", "moto", "pico_manana", "4-7", 15.0),
        ("UTAM35", "UTAM36", "UPL01", "UPL02", "moto", "pico_manana", "4-7", 18.0),
        ("UTAM35", "UTAM36", "UPL01", "UPL02", "moto", "pico_manana", "4-7", 22.0),
        # tm_troncal: mediana 45.0 min
        ("UTAM35", "UTAM36", "UPL01", "UPL02", "tm_troncal", "pico_manana", "4-7", 40.0),
        ("UTAM35", "UTAM36", "UPL01", "UPL02", "tm_troncal", "pico_manana", "4-7", 45.0),
        ("UTAM35", "UTAM36", "UPL01", "UPL02", "tm_troncal", "pico_manana", "4-7", 55.0),
        # UPR1
        ("UPR1", "UTAM35", "UPL_RURAL", "UPL01", "bus_zonal_sitp", "valle", "12-20", 50.0),
        ("UPR1", "UTAM35", "UPL_RURAL", "UPL01", "bus_zonal_sitp", "valle", "12-20", 60.0),
    ]
    df = pd.DataFrame(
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
    ruta = tmp_path / "viajes_test.csv"
    df.to_csv(ruta, index=False)
    return ruta


def test_consulta_salida_texto_y_normalizacion(tmp_path, capsys):
    ruta = _crear_csv_prueba(tmp_path)
    codigo = main(["utam035", "UTAM036", "automovil", "pico_manana", "--minimo", "3", "--datos", str(ruta)])
    salida = capsys.readouterr().out

    assert codigo == 0
    assert "UTAM35 -> UTAM36" in salida
    assert "30,0 min" in salida
    assert "Nivel 1" in salida


def test_consulta_salida_json_y_upr(tmp_path, capsys):
    ruta = _crear_csv_prueba(tmp_path)
    codigo = main(["upr001", "UTAM35", "bus_zonal_sitp", "valle", "--minimo", "2", "--datos", str(ruta), "--json"])
    datos = json.loads(capsys.readouterr().out)

    assert codigo == 0
    assert datos["origen"] == "UPR1"
    assert datos["p50"] == 55.0
    assert datos["nivel"] == 1


def test_consulta_comparar_modos_y_recomendacion(tmp_path, capsys):
    ruta = _crear_csv_prueba(tmp_path)
    codigo = main(
        ["UTAM35", "UTAM36", "tm_troncal", "pico_manana", "--comparar-modos", "--minimo", "3", "--datos", str(ruta)]
    )
    salida = capsys.readouterr().out

    assert codigo == 0
    assert "Recomendación más corta: moto" in salida
    assert "Ahorro estimado frente a tm_troncal: 27,0 min." in salida


def test_consulta_modo_todos_json(tmp_path, capsys):
    ruta = _crear_csv_prueba(tmp_path)
    codigo = main(["UTAM35", "UTAM36", "todos", "pico_manana", "--minimo", "3", "--datos", str(ruta), "--json"])
    datos = json.loads(capsys.readouterr().out)

    assert codigo == 0
    assert [m["modo"] for m in datos["comparacion_modos"]] == ["moto", "automovil", "tm_troncal"]
    assert datos["recomendacion"]["modo"] == "moto"
    assert datos["recomendacion"]["ahorro_min"] is None


def test_consulta_archivo_inexistente(tmp_path, capsys):
    codigo = main(["UTAM35", "UTAM36", "automovil", "pico_manana", "--datos", str(tmp_path / "no_existe.csv")])
    err = capsys.readouterr().err

    assert codigo == 1
    assert "No se encontró" in err
