// Esquema del grafo de la red troncal (idempotente: se puede correr varias veces)
CREATE CONSTRAINT estacion_id IF NOT EXISTS FOR (e:Estacion) REQUIRE e.id IS UNIQUE;
CREATE CONSTRAINT troncal_id IF NOT EXISTS FOR (t:Troncal) REQUIRE t.id IS UNIQUE;
CREATE CONSTRAINT upz_codigo IF NOT EXISTS FOR (u:UPZ) REQUIRE u.codigo IS UNIQUE;
CREATE INDEX estacion_nombre IF NOT EXISTS FOR (e:Estacion) ON (e.nombre);
