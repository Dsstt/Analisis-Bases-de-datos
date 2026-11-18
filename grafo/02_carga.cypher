// Carga de la red desde CSV. Parámetro $dir: 'ejemplo' o 'red/limpio' (carpetas montadas en /import).
// Usa MERGE en todo: correrlo dos veces no duplica nada. Formato de los CSV en grafo/README.md.

LOAD CSV WITH HEADERS FROM 'file:///' + $dir + '/troncales.csv' AS f
MERGE (t:Troncal {id: f.troncal_id})
SET t.nombre = f.nombre;

LOAD CSV WITH HEADERS FROM 'file:///' + $dir + '/estaciones.csv' AS f
MERGE (e:Estacion {id: f.estacion_id})
SET e.nombre = f.nombre,
    e.ubicacion = point({longitude: toFloat(f.lon), latitude: toFloat(f.lat)});

LOAD CSV WITH HEADERS FROM 'file:///' + $dir + '/estacion_troncal.csv' AS f
MATCH (e:Estacion {id: f.estacion_id}), (t:Troncal {id: f.troncal_id})
MERGE (e)-[r:EN_TRONCAL]->(t)
SET r.orden = toInteger(f.orden);

LOAD CSV WITH HEADERS FROM 'file:///' + $dir + '/upz.csv' AS f
MERGE (u:UPZ {codigo: f.upz_codigo})
SET u.nombre = f.nombre, u.upl = f.upl;

// Consecutivas (misma troncal) y transbordos (estaciones a menos de 150 m en troncales distintas)
LOAD CSV WITH HEADERS FROM 'file:///' + $dir + '/conexiones.csv' AS f
MATCH (a:Estacion {id: f.origen_id}), (b:Estacion {id: f.destino_id})
MERGE (a)-[r:CONECTA {tipo: f.tipo, troncal: coalesce(f.troncal_id, '')}]->(b)
SET r.distancia_m = toFloat(f.distancia_m),
    r.servicios = CASE WHEN f.servicios IS NULL THEN [] ELSE split(f.servicios, '|') END;

LOAD CSV WITH HEADERS FROM 'file:///' + $dir + '/zona_estacion.csv' AS f
MATCH (u:UPZ {codigo: f.upz_codigo}), (e:Estacion {id: f.estacion_id})
MERGE (u)-[r:CERCA_DE]->(e)
SET r.distancia_m = toFloat(f.distancia_m);
