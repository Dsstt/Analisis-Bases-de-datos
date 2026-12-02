"""Verifica la carga del grafo en Neo4j contra los CSV y escribe grafo/reporte_carga.md.

    python tareas.py reporte                  # lo mismo que la línea siguiente
    python grafo/reporte_carga.py             # compara con data/red/limpio
    python grafo/reporte_carga.py --red grafo/ejemplo --salida /tmp/reporte_ejemplo.md

Necesita Neo4j encendido (python tareas.py up) y la red cargada (python tareas.py grafo red). Lee la
contraseña de .env (NEO4J_PASSWORD) y se conecta a bolt://localhost:7687 (otra dirección: variable NEO4J_URI).
Compara cada conteo del grafo con el que dan los CSV, corre las verificaciones "debe ser 0" de
03_verificacion.cypher y, si ya se corrió 04_metricas.cypher (python tareas.py gds), compara las métricas
de GDS con las de NetworkX en tablas/metricas_estacion.csv. Sale con código 1 si algo de la carga no coincide.
"""
from __future__ import annotations

import argparse
import os
from datetime import date
from pathlib import Path
from typing import Callable

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
Consulta = Callable[[str], list[dict]]


def leer_env() -> dict[str, str]:
    vals = {}
    f = RAIZ / ".env"
    if f.exists():
        for linea in f.read_text(encoding="utf-8").splitlines():
            if "=" in linea and not linea.strip().startswith("#"):
                k, v = linea.split("=", 1)
                vals[k.strip()] = v.strip()
    return vals


def esperado(carpeta: Path) -> dict:
    """Lo que debería haber en el grafo según los CSV."""
    leer = lambda n: pd.read_csv(carpeta / n, dtype=str, keep_default_na=False)
    est, tro, upz = leer("estaciones.csv"), leer("troncales.csv"), leer("upz.csv")
    et, con, ze = leer("estacion_troncal.csv"), leer("conexiones.csv"), leer("zona_estacion.csv")
    return {
        "Estacion": len(est), "Troncal": len(tro), "UPZ": len(upz),
        "EN_TRONCAL": len(et), "CONECTA": len(con), "CERCA_DE": len(ze),
        "consecutiva": int((con["tipo"] == "consecutiva").sum()), "transbordo": int((con["tipo"] == "transbordo").sum()),
        "upz_sin_estacion": len(set(upz["upz_codigo"]) - set(ze["upz_codigo"])),
        "distancia_total_km": round(con["distancia_m"].astype(float).sum() / 1000, 1),
        "ids_estacion": set(est["estacion_id"]),
        "estacion_troncal": set(zip(et["estacion_id"], et["troncal_id"])),
    }


def verificar(consulta: Consulta, carpeta: Path) -> list[tuple[str, object, object]]:
    """Lista de (verificación, esperado, obtenido)."""
    e = esperado(carpeta)
    uno = lambda q: list(consulta(q)[0].values())[0]
    nodos = {r["tipo"]: r["n"] for r in consulta("MATCH (n) RETURN labels(n)[0] AS tipo, count(*) AS n")}
    rels = {r["tipo"]: r["n"] for r in consulta("MATCH ()-[r]->() RETURN type(r) AS tipo, count(*) AS n")}
    tipos = {r["tipo"]: r["n"] for r in consulta("MATCH ()-[r:CONECTA]->() RETURN r.tipo AS tipo, count(*) AS n")}
    ids = {r["id"] for r in consulta("MATCH (s:Estacion) RETURN s.id AS id")}
    et = {(r["e"], r["t"]) for r in consulta("MATCH (s:Estacion)-[:EN_TRONCAL]->(t:Troncal) RETURN s.id AS e, t.id AS t")}
    filas = [
        ("Nodos Estacion", e["Estacion"], nodos.get("Estacion", 0)),
        ("Nodos Troncal", e["Troncal"], nodos.get("Troncal", 0)),
        ("Nodos UPZ", e["UPZ"], nodos.get("UPZ", 0)),
        ("Nodos de otro tipo", 0, sum(v for k, v in nodos.items() if k not in ("Estacion", "Troncal", "UPZ"))),
        ("Relaciones EN_TRONCAL", e["EN_TRONCAL"], rels.get("EN_TRONCAL", 0)),
        ("Relaciones CONECTA", e["CONECTA"], rels.get("CONECTA", 0)),
        ("  de tipo consecutiva", e["consecutiva"], tipos.get("consecutiva", 0)),
        ("  de tipo transbordo", e["transbordo"], tipos.get("transbordo", 0)),
        ("Relaciones CERCA_DE", e["CERCA_DE"], rels.get("CERCA_DE", 0)),
        ("Estaciones del grafo que no están en estaciones.csv (p. ej., restos de la red de ejemplo)", 0, len(ids - e["ids_estacion"])),
        ("Pares estación-troncal distintos a estacion_troncal.csv (troncal vieja sin borrar)", 0, len(et ^ e["estacion_troncal"])),
        ("Pares de estaciones con más de un CONECTA", 0,
         uno("MATCH (a:Estacion)-[r:CONECTA]-(b:Estacion) WHERE elementId(a) < elementId(b) "
             "WITH a, b, count(r) AS n WHERE n > 1 RETURN count(*) AS n")),
        ("Longitud total de CONECTA (km)", e["distancia_total_km"],
         round(uno("MATCH ()-[r:CONECTA]->() RETURN coalesce(sum(r.distancia_m), 0) AS n") / 1000, 1)),
        ("Estaciones aisladas", 0, uno("MATCH (s:Estacion) WHERE NOT EXISTS { (s)-[:CONECTA]-() } RETURN count(s) AS n")),
        ("Estaciones sin troncal", 0, uno("MATCH (s:Estacion) WHERE NOT EXISTS { (s)-[:EN_TRONCAL]->() } RETURN count(s) AS n")),
        ("Conexiones sin distancia", 0, uno("MATCH ()-[r:CONECTA]->() WHERE r.distancia_m IS NULL OR r.distancia_m <= 0 RETURN count(r) AS n")),
        ("Nombres de estación duplicados", 0,
         uno("MATCH (s:Estacion) WITH toLower(s.nombre) AS nombre, count(*) AS n WHERE n > 1 RETURN count(nombre) AS n")),
        ("UPZ sin estación a 800 m", e["upz_sin_estacion"],
         uno("MATCH (u:UPZ) WHERE NOT EXISTS { (u)-[:CERCA_DE]->() } RETURN count(u) AS n")),
    ]
    return filas


def comparar_gds(consulta: Consulta, metricas: Path) -> list[str] | None:
    """Compara las métricas de GDS escritas en el grafo con las de NetworkX. None si no se ha corrido GDS."""
    g = pd.DataFrame(consulta("MATCH (s:Estacion) WHERE s.intermediacion_gds IS NOT NULL "
                              "RETURN s.id AS estacion_id, s.grado AS grado_gds, s.intermediacion_gds AS bet_gds, "
                              "s.pagerank_gds AS pr_gds"))
    if g.empty:
        return None
    if not metricas.exists():
        return [f"| Hay métricas de GDS en el grafo, pero falta tablas/{metricas.name} | corre python grafo/metricas.py |"]
    m = pd.read_csv(metricas, dtype={"estacion_id": str}).merge(g, on="estacion_id", how="inner")
    rango = lambda s: s.rank(method="average")
    spearman = lambda a, b: rango(a).corr(rango(b))
    top = lambda col, n=10: set(m.sort_values([col, "estacion_id"], ascending=[False, True]).head(n)["estacion_id"])
    con_bet = m[m["intermediacion_pares"] > 0]
    razon = (con_bet["bet_gds"] / con_bet["intermediacion_pares"]).median() if len(con_bet) else float("nan")
    grado_igual = int((m["grado"] == m["grado_gds"].astype(float).round().astype(int)).sum())
    return [
        f"| Estaciones comparadas | {len(m)} |",
        f"| Grado igual en GDS y NetworkX | {grado_igual} de {len(m)} |",
        f"| Intermediación: correlación de Spearman | {spearman(m['bet_gds'], m['intermediacion_pares']):.3f} |",
        f"| Intermediación: estaciones comunes en el top 10 | {len(top('bet_gds') & top('intermediacion_pares'))} de 10 |",
        f"| Intermediación: GDS / NetworkX sin normalizar (mediana) | {razon:.2f} (si da 2, GDS cuenta cada par en los dos sentidos) |",
        f"| PageRank: correlación de Spearman | {spearman(m['pr_gds'], m['pagerank']):.3f} |",
        f"| PageRank: estaciones comunes en el top 10 | {len(top('pr_gds') & top('pagerank'))} de 10 |",
    ]


def escribir(filas, gds, carpeta: Path, salida: Path) -> bool:
    ok = all(esp == obt for _, esp, obt in filas)
    lineas = [
        "# Reporte de carga del grafo en Neo4j", "",
        f"Generado por `grafo/reporte_carga.py` el {date.today().isoformat()}, comparando el grafo con los CSV de "
        f"`{carpeta.relative_to(RAIZ) if carpeta.is_relative_to(RAIZ) else carpeta}`.", "",
        f"**Resultado: {'todo coincide' if ok else 'HAY DIFERENCIAS (ver filas marcadas con No)'}.**", "",
        "| Verificación | Esperado (CSV) | Obtenido (Neo4j) | Coincide |", "| --- | ---: | ---: | :---: |",
    ]
    lineas += [f"| {n} | {esp} | {obt} | {'Sí' if esp == obt else '**No**'} |" for n, esp, obt in filas]
    lineas += ["", "## Métricas de GDS frente a NetworkX", ""]
    if gds is None:
        lineas.append("Aún no se ha corrido `grafo/04_metricas.cypher` (`python tareas.py gds`).")
    else:
        lineas += ["| Comparación | Valor |", "| --- | --- |"] + gds
    if not ok:
        lineas += ["", "Si hay estaciones de más, troncales viejas o CONECTA repetidos, borra el grafo y vuelve a cargarlo:",
                   "`MATCH (n) DETACH DELETE n;` en cypher-shell y luego `python tareas.py grafo red`."]
    salida.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    return ok


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--red", default=str(RAIZ / "data" / "red" / "limpio"))
    p.add_argument("--salida", default=str(RAIZ / "grafo" / "reporte_carga.md"))
    p.add_argument("--metricas", default=str(RAIZ / "tablas" / "metricas_estacion.csv"))
    a = p.parse_args()
    from neo4j import GraphDatabase
    from neo4j.exceptions import ServiceUnavailable, AuthError

    uri = os.environ.get("NEO4J_URI", "bolt://localhost:7687")
    clave = os.environ.get("NEO4J_PASSWORD") or leer_env().get("NEO4J_PASSWORD")
    if not clave:
        raise SystemExit("No encuentro NEO4J_PASSWORD en .env.")
    try:
        with GraphDatabase.driver(uri, auth=("neo4j", clave)) as drv:
            drv.verify_connectivity()
            with drv.session() as s:
                consulta = lambda q: [r.data() for r in s.run(q)]
                filas = verificar(consulta, Path(a.red))
                gds = comparar_gds(consulta, Path(a.metricas))
    except ServiceUnavailable:
        raise SystemExit(f"No pude conectarme a Neo4j en {uri}. ¿Corriste python tareas.py up?")
    except AuthError:
        raise SystemExit("Neo4j rechazó la contraseña de .env (NEO4J_PASSWORD).")
    ok = escribir(filas, gds, Path(a.red).resolve(), Path(a.salida))
    print(Path(a.salida).read_text(encoding="utf-8"))
    if not ok:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
