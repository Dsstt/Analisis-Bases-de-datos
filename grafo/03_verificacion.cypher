// Verificaciones después de cada carga. Todo lo marcado "debe ser 0" tiene que dar 0.
MATCH (n) RETURN labels(n)[0] AS tipo, count(*) AS nodos ORDER BY tipo;
MATCH ()-[r]->() RETURN type(r) AS relacion, count(*) AS cantidad ORDER BY relacion;
MATCH (e:Estacion) WHERE NOT EXISTS { (e)-[:CONECTA]-() } RETURN count(e) AS estaciones_aisladas_debe_ser_0;
MATCH (e:Estacion) WHERE NOT EXISTS { (e)-[:EN_TRONCAL]->() } RETURN count(e) AS estaciones_sin_troncal_debe_ser_0;
MATCH ()-[r:CONECTA]->() WHERE r.distancia_m IS NULL OR r.distancia_m <= 0 RETURN count(r) AS conexiones_sin_distancia_debe_ser_0;
MATCH (e:Estacion) WITH toLower(e.nombre) AS nombre, count(*) AS n WHERE n > 1 RETURN count(nombre) AS nombres_duplicados_debe_ser_0;
MATCH (u:UPZ) WHERE NOT EXISTS { (u)-[:CERCA_DE]->() } RETURN count(u) AS upz_sin_estacion_cercana;
