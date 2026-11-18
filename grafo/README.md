# Grafo de la red troncal (Neo4j)

Responsable: Persona 2. Revisa: Persona 4.

## Modelo

- Nodos: `Estacion {id, nombre, ubicacion}`, `Troncal {id, nombre}`, `UPZ {codigo, nombre, upl}`.
- `(:Estacion)-[:EN_TRONCAL {orden}]->(:Troncal)`: una estación puede estar en varias troncales.
- `(:Estacion)-[:CONECTA {tipo, troncal, distancia_m, servicios}]->(:Estacion)`: `tipo` es `consecutiva` (misma troncal) o `transbordo` (estaciones a menos de 150 m en troncales distintas). `servicios` es la lista de servicios del GTFS que recorren el tramo.
- `(:UPZ)-[:CERCA_DE {distancia_m}]->(:Estacion)`: estaciones dentro de la UPZ o a menos de 800 m de su borde.
- Las rutas son propiedades de las relaciones, no nodos. Las métricas se calculan solo sobre las estaciones; las UPZ nunca son paso intermedio.

## Formato de los CSV (acordado con la Persona 4)

UTF-8, separador coma, coordenadas en grados WGS84 y distancias en metros (calculadas en EPSG:3116). Solo red troncal de TransMilenio tal como operaba en 2023.

| Archivo | Columnas |
| --- | --- |
| `troncales.csv` | `troncal_id, nombre` |
| `estaciones.csv` | `estacion_id, nombre, lon, lat` |
| `estacion_troncal.csv` | `estacion_id, troncal_id, orden` (orden de 1 a n sin saltos en cada troncal) |
| `conexiones.csv` | `origen_id, destino_id, troncal_id, distancia_m, tipo, servicios` (servicios separados por `\|`; en transbordos `troncal_id` y `servicios` van vacíos) |
| `upz.csv` | `upz_codigo, nombre, upl` (código de UPZ = número de UTAM de la encuesta, como texto) |
| `zona_estacion.csv` | `upz_codigo, estacion_id, distancia_m` |

`grafo/ejemplo/` tiene una red inventada con este formato para probar todo sin datos reales.

## Cómo cargar

```bash
python tareas.py up            # levanta Neo4j
python tareas.py grafo         # valida y carga grafo/ejemplo
python tareas.py grafo red     # valida y carga data/red/limpio (entrega de la Persona 4)
```

Cada carga corre `validar_csv.py`, `01_esquema.cypher`, `02_carga.cypher` y `03_verificacion.cypher`. Los resultados marcados "debe ser 0" tienen que dar 0; deja el resultado de la carga real en `grafo/reporte_carga.md`.

## Pendiente

- `04_metricas.cypher`: proyección de estaciones y métricas con GDS (semana 8).
- `cuellos_botella.py` y `conectividad.py` en NetworkX (semana 9).
