# Reporte de carga del grafo en Neo4j

Generado por `grafo/reporte_carga.py` el 2026-12-02, comparando el grafo con los CSV de `data/red/limpio`.

**Resultado: todo coincide.**

| Verificación | Esperado (CSV) | Obtenido (Neo4j) | Coincide |
| --- | ---: | ---: | :---: |
| Nodos Estacion | 149 | 149 | Sí |
| Nodos Troncal | 11 | 11 | Sí |
| Nodos UPZ | 116 | 116 | Sí |
| Nodos de otro tipo | 0 | 0 | Sí |
| Relaciones EN_TRONCAL | 149 | 149 | Sí |
| Relaciones CONECTA | 166 | 166 | Sí |
|   de tipo consecutiva | 165 | 165 | Sí |
|   de tipo transbordo | 1 | 1 | Sí |
| Relaciones CERCA_DE | 584 | 584 | Sí |
| Estaciones del grafo que no están en estaciones.csv (p. ej., restos de la red de ejemplo) | 0 | 0 | Sí |
| Pares estación-troncal distintos a estacion_troncal.csv (troncal vieja sin borrar) | 0 | 0 | Sí |
| Pares de estaciones con más de un CONECTA | 0 | 0 | Sí |
| Longitud total de CONECTA (km) | 138.6 | 138.6 | Sí |
| Estaciones aisladas | 0 | 0 | Sí |
| Estaciones sin troncal | 0 | 0 | Sí |
| Conexiones sin distancia | 0 | 0 | Sí |
| Nombres de estación duplicados | 0 | 0 | Sí |
| UPZ sin estación a 800 m | 28 | 28 | Sí |

## Métricas de GDS frente a NetworkX

| Comparación | Valor |
| --- | --- |
| Estaciones comparadas | 149 |
| Grado igual en GDS y NetworkX | 149 de 149 |
| Intermediación: correlación de Spearman | 1.000 |
| Intermediación: estaciones comunes en el top 10 | 10 de 10 |
| Intermediación: GDS / NetworkX sin normalizar (mediana) | 1.00 (si da 2, GDS cuenta cada par en los dos sentidos) |
| PageRank: correlación de Spearman | 1.000 |
| PageRank: estaciones comunes en el top 10 | 10 de 10 |
