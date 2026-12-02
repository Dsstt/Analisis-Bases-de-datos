from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

from analisis.comun import LIMPIO, fmt, utam_norm
from estimacion.estimador import EstimadorJerarquico

MODOS_VALIDOS = [
    "tm_troncal",
    "bus_zonal_sitp",
    "otro_tp",
    "automovil",
    "taxi_plataformas",
    "moto",
    "bicicleta",
    "caminata",
    "otros",
]

FRANJAS_VALIDAS = [
    "pico_manana",
    "valle",
    "pico_tarde",
    "noche",
]

RANGOS_VALIDOS = ["0-1", "1-2", "2-4", "4-7", "7-12", "12-20", "20+"]

DESCRIPCION_NIVELES = {
    1: "Nivel 1 (UTAM origen, UTAM destino, modo, franja)",
    2: "Nivel 2 (UPL origen, UPL destino, modo, franja)",
    3: "Nivel 3 (UPL origen, modo, franja, rango de distancia)",
    4: "Nivel 4 (Modo, franja, rango de distancia)",
    5: "Nivel 5 (Modo, rango de distancia)",
}


def normalizar_zona(codigo: str) -> str:
    """Normaliza códigos como 'utam035' -> 'UTAM35' o 'upr001' -> 'UPR1'."""
    return str(utam_norm(pd.Series([codigo.strip()])).iloc[0])


def cargar_viajes(ruta: Path) -> pd.DataFrame:
    """Lee la base limpia y filtra los viajes válidos dentro de Bogotá."""
    if not ruta.exists():
        raise FileNotFoundError(
            f"No se encontró el archivo de datos limpios en: {ruta}\n"
            "Genéralo primero ejecutando: python analisis/01_preparar_viajes.py"
        )
    dtypes = {
        "zat_ori": str,
        "zat_des": str,
        "utam_ori": str,
        "utam_des": str,
        "upl_ori": str,
        "upl_des": str,
    }
    df = pd.read_csv(ruta, dtype=dtypes)
    if "excluido_motivo" in df.columns:
        df = df[df["excluido_motivo"].isna()].reset_index(drop=True)
    return df


def evaluar_todos_los_modos(
    estimador: EstimadorJerarquico,
    origen: str,
    destino: str,
    franja: str,
    minimo: int,
    rango_dist: str | None,
) -> tuple[list[dict], list[str]]:
    """Evalúa todos los modos válidos y los ordena de menor a mayor mediana (P50)."""
    disponibles: list[dict] = []
    sin_datos: list[str] = []

    for modo in MODOS_VALIDOS:
        res = estimador.estimar(
            origen=origen,
            destino=destino,
            modo=modo,
            franja=franja,
            minimo=minimo,
            rango_dist=rango_dist,
        )
        if res["nivel"] is None:
            sin_datos.append(modo)
        else:
            disponibles.append({"modo": modo, **res})

    # Ordena por menor mediana (P50); desempata por nivel espacial más fino y menor ancho P10-P90
    disponibles.sort(
        key=lambda item: (
            float(item["p50"]),
            int(item["nivel"]),
            float(item["p90"]) - float(item["p10"]),
        )
    )
    return disponibles, sin_datos


def construir_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m estimacion.consulta",
        description="Estima la duración de un viaje en Bogotá (mediana P50 e intervalo P10-P90).",
    )
    parser.add_argument("origen", help="Código UTAM/UPZ o UPR de origen (ej. UTAM35, UPR1)")
    parser.add_argument("destino", help="Código UTAM/UPZ o UPR de destino (ej. UTAM98)")
    parser.add_argument(
        "modo",
        choices=MODOS_VALIDOS + ["todos"],
        help="Grupo de modo de transporte (o 'todos' para comparar y recomendar el más corto)",
    )
    parser.add_argument("franja", choices=FRANJAS_VALIDAS, help="Franja horaria del viaje")
    parser.add_argument(
        "--comparar-modos",
        action="store_true",
        help="Prueba también los demás modos de transporte y recomienda la alternativa más corta",
    )
    parser.add_argument(
        "--minimo",
        type=int,
        default=10,
        help="Mínimo de viajes exigidos por celda en el estimador jerárquico (por defecto: 10)",
    )
    parser.add_argument(
        "--rango-dist",
        choices=RANGOS_VALIDOS,
        default=None,
        help="Tramo de distancia opcional en km si el par origen-destino no figura en la encuesta",
    )
    parser.add_argument(
        "--datos",
        type=Path,
        default=None,
        help="Ruta alternativa al CSV de viajes limpios (por defecto: data/limpio/viajes_bogota.csv)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="salida_json",
        help="Imprime el resultado en formato JSON",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = construir_parser()
    args = parser.parse_args(argv)

    if args.minimo < 1:
        parser.error("--minimo debe ser un entero mayor o igual a 1.")

    origen = normalizar_zona(args.origen)
    destino = normalizar_zona(args.destino)
    ruta_datos = args.datos or (LIMPIO / "viajes_bogota.csv")

    try:
        viajes = cargar_viajes(ruta_datos)
    except FileNotFoundError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    estimador = EstimadorJerarquico(viajes)

    rango = args.rango_dist
    if rango is None and (origen, destino) not in estimador.rangos_od:
        rango = estimador.rangos_od.get((destino, origen))

    modo_unico = None if args.modo == "todos" else args.modo
    comparar = args.comparar_modos or (args.modo == "todos")

    resultado_base = None
    if modo_unico is not None:
        resultado_base = estimador.estimar(
            origen=origen,
            destino=destino,
            modo=modo_unico,
            franja=args.franja,
            minimo=args.minimo,
            rango_dist=rango,
        )

    disponibles: list[dict] = []
    sin_datos: list[str] = []
    recomendacion: dict | None = None

    if comparar:
        disponibles, sin_datos = evaluar_todos_los_modos(
            estimador=estimador,
            origen=origen,
            destino=destino,
            franja=args.franja,
            minimo=args.minimo,
            rango_dist=rango,
        )
        if disponibles:
            mejor = disponibles[0]
            ahorro = None
            if resultado_base is not None and resultado_base["p50"] is not None:
                ahorro = round(float(resultado_base["p50"]) - float(mejor["p50"]), 2)
            recomendacion = {**mejor, "ahorro_min": ahorro}

    if args.salida_json:
        payload: dict = {
            "origen": origen,
            "destino": destino,
            "modo": args.modo,
            "franja": args.franja,
            "minimo": args.minimo,
        }
        if resultado_base is not None:
            payload.update(resultado_base)
        if comparar:
            payload["comparacion_modos"] = disponibles
            payload["modos_sin_datos"] = sin_datos
            payload["recomendacion"] = recomendacion
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    print(f"Consulta: {origen} -> {destino} | Modo: {args.modo} | Franja: {args.franja}")

    if resultado_base is not None:
        if resultado_base["nivel"] is None:
            print(
                f"Sin estimación para {modo_unico}: ninguna celda alcanzó el mínimo de {args.minimo} viajes."
            )
            if not comparar:
                print("Sugerencia: usa --comparar-modos, reduce --minimo o especifica --rango-dist.")
                return 2
        else:
            nivel = int(resultado_base["nivel"])
            print(f"Mediana estimada (P50): {fmt(resultado_base['p50'], 1)} min")
            print(f"Intervalo (P10 - P90):  {fmt(resultado_base['p10'], 1)} - {fmt(resultado_base['p90'], 1)} min")
            print(f"Viajes en la celda (n): {fmt(resultado_base['n'])} (mínimo exigido: {args.minimo})")
            print(f"Nivel utilizado:        {DESCRIPCION_NIVELES[nivel]}")

    if comparar:
        if not disponibles:
            print(
                f"\nSin estimación en ningún modo: ninguna celda alcanzó el mínimo de {args.minimo} viajes.\n"
                "Sugerencia: reduce --minimo o especifica --rango-dist (ej. --rango-dist 4-7)."
            )
            return 2

        print("\nComparación entre modos disponibles (ordenados por mediana P50):")
        print(f"{'Modo':<18} {'P50 (min)':>10} {'P10 - P90 (min)':>18} {'Viajes':>8} {'Nivel':>6}")
        print("-" * 64)
        for item in disponibles:
            marca = " *" if item["modo"] == modo_unico else ""
            etiqueta_modo = f"{item['modo']}{marca}"
            rango_txt = f"{fmt(item['p10'], 1)} - {fmt(item['p90'], 1)}"
            print(
                f"{etiqueta_modo:<18} {fmt(item['p50'], 1):>10} {rango_txt:>18} "
                f"{fmt(item['n']):>8} {int(item['nivel']):>6}"
            )

        if sin_datos:
            print(f"Modos sin mínimo de {args.minimo} viajes: {', '.join(sin_datos)}")

        assert recomendacion is not None
        print(
            f"\nRecomendación más corta: {recomendacion['modo']} "
            f"(mediana {fmt(recomendacion['p50'], 1)} min; "
            f"intervalo {fmt(recomendacion['p10'], 1)} - {fmt(recomendacion['p90'], 1)} min)."
        )
        if recomendacion["ahorro_min"] is not None:
            if recomendacion["modo"] == modo_unico:
                print(f"El modo consultado ({modo_unico}) ya es la alternativa más rápida.")
            elif recomendacion["ahorro_min"] > 0:
                print(
                    f"Ahorro estimado frente a {modo_unico}: {fmt(recomendacion['ahorro_min'], 1)} min."
                )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
