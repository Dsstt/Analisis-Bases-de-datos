// Métricas de centralidad de las estaciones con Graph Data Science (GDS 2.x, incluido en docker-compose).
// Correr después de cargar la red real:  python tareas.py gds
// Escribe en cada :Estacion las propiedades grado, intermediacion_gds y pagerank_gds.
// Las mismas métricas se calculan en Python con grafo/metricas.py (tablas/metricas_estacion.csv);
// python tareas.py reporte compara las dos.

// 1. Proyección en memoria: estaciones y tramos CONECTA (consecutivos y el transbordo) sin dirección,
//    con la distancia del tramo como peso. Si quedó una proyección de una corrida anterior, se borra.
CALL gds.graph.drop('red_troncal', false) YIELD graphName
RETURN graphName AS proyeccion_anterior_borrada;

CALL gds.graph.project('red_troncal', 'Estacion',
  {CONECTA: {orientation: 'UNDIRECTED', properties: 'distancia_m'}})
YIELD graphName, nodeCount, relationshipCount
RETURN graphName, nodeCount AS estaciones, relationshipCount AS tramos_en_ambos_sentidos;

// 2. Grado: número de estaciones vecinas.
CALL gds.degree.write('red_troncal', {writeProperty: 'grado'})
YIELD nodePropertiesWritten
RETURN nodePropertiesWritten AS grado_escrito;

// 3. Intermediación con la distancia como peso: caminos más cortos que pasan por la estación.
CALL gds.betweenness.write('red_troncal', {relationshipWeightProperty: 'distancia_m', writeProperty: 'intermediacion_gds'})
YIELD nodePropertiesWritten
RETURN nodePropertiesWritten AS intermediacion_escrita;

// 4. PageRank sin pesos (amortiguación 0,85, como en metricas.py).
CALL gds.pageRank.write('red_troncal', {writeProperty: 'pagerank_gds', dampingFactor: 0.85, maxIterations: 100, tolerance: 0.0000001})
YIELD nodePropertiesWritten, ranIterations, didConverge
RETURN nodePropertiesWritten AS pagerank_escrito, ranIterations AS iteraciones, didConverge AS convergio;

// 5. Las 10 estaciones con mayor intermediación y las 10 con mayor PageRank.
MATCH (e:Estacion)
RETURN e.id AS estacion, e.nombre AS nombre, toInteger(e.grado) AS grado,
       round(e.intermediacion_gds, 1) AS intermediacion, round(e.pagerank_gds, 4) AS pagerank
ORDER BY e.intermediacion_gds DESC, e.id
LIMIT 10;

MATCH (e:Estacion)
RETURN e.id AS estacion, e.nombre AS nombre, round(e.pagerank_gds, 4) AS pagerank
ORDER BY e.pagerank_gds DESC, e.id
LIMIT 10;

// 6. Se libera la memoria de la proyección.
CALL gds.graph.drop('red_troncal') YIELD graphName
RETURN graphName AS proyeccion_borrada;
