-- =====================================================================
-- 01_crear_esquema.sql
-- Crea desde cero los esquemas `crudo` y `limpio` de la EODH 2023 (modulo de viajes).
--
-- Como usarlo:   python tareas.py db      (corre todos los .sql de sql/ en orden)
--
-- ATENCION: borra y vuelve a crear ambos esquemas. Los datos se recargan con 02 y 03.
-- Todo va dentro de una transaccion: si algo falla, no queda nada a medias.
--
-- Cambios respecto a la primera version (revision del 2026-11-19):
--   - crudo.viajes: todas las columnas son text (copia fiel: el CSV trae coma decimal y '-').
--   - crudo.zat_geom: geometria de las ZAT para distancia y regla de velocidad.
--   - limpio.zona: codigos UTAM sin ceros (UTAM43, UPR1) y geometria, centroide y radio.
--   - Catalogo de modos alineado con tablas/catalogo_modos.csv y con codigos de texto.
--   - key_hg, key_pers y key_viaje guardados (el fold se calcula con key_hg).
--   - Tiempos parciales permiten NULL (vacio = no aplica, no 0).
--   - Sin UNIQUE (cod_pers, orden_vj): hay 2 viajes repetidos en la fuente.
--   - Las reglas de validez aplican solo a los viajes incluidos (los excluidos no se borran).
-- =====================================================================

BEGIN;

CREATE EXTENSION IF NOT EXISTS postgis;

DROP SCHEMA IF EXISTS limpio CASCADE;
DROP SCHEMA IF EXISTS crudo  CASCADE;

CREATE SCHEMA crudo;
CREATE SCHEMA limpio;

COMMENT ON SCHEMA crudo  IS 'Copia fiel de los archivos de la encuesta. Todo es texto, sin restricciones ni correcciones.';
COMMENT ON SCHEMA limpio IS 'Datos validados y separados en hogares, personas y viajes, con restricciones.';

-- =====================================================================
-- ESQUEMA CRUDO
-- =====================================================================

-- Las 47 columnas de "d. Modulo viajes.csv", en el mismo orden. Todo text: el archivo
-- trae coma decimal (274,9) y guion para vacio; la conversion se hace en 03_limpieza.sql.
CREATE TABLE crudo.viajes (
    cod_hg text, nom_mun_hg text, cod_upl_hg text, cod_utam_hg text, zat_hg text, estra_hg text,
    cod_pers text, cod_vj text, orden_vj text, otro_vj text,
    zat_ori text, utam_ori text, upl_ori text, localidad_ori text, nom_mun_ori text,
    zat_des text, utam_des text, upl_des text, localidad_des text, nom_mun_des text,
    hora_ini text, hora_fin text, duracion_min text, t_acceso_min text, t_espera_min text, t_egreso_min text,
    modo_principal_agrupado text, modo_principal_desagrupado text,
    motivo_viaje text, motivo_viaje_cuidado text, frecuencia_viaje text, etapas text,
    app_antes_vj text, app_durante_vj text,
    edad text, sexo text, genero text, orien_sexual text, identidad_etnica text, madre_cab_familia text,
    max_nivel_edu text, ocupacion_principal text,
    key_hg text, key_pers text, key_pers_viaja text, key_viaje text, fexp_vj text
);
COMMENT ON TABLE crudo.viajes IS 'Modulo de viajes tal como viene en el CSV procesado de la EODH 2023. Una fila por viaje.';

-- Geometria de las ZAT (EPSG:3116, metros), generada por sql/preparar_zat.py desde el shapefile.
CREATE TABLE crudo.zat_geom (
    zat text,
    wkt text
);

-- Registro de cada carga: lo cargado debe coincidir con el archivo.
CREATE TABLE crudo.control_carga (
    carga_id          integer     GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    archivo           text        NOT NULL,
    fecha_carga       timestamptz NOT NULL DEFAULT now(),
    filas_esperadas   integer,
    filas_cargadas    integer,
    suma_verificacion text
);
COMMENT ON TABLE crudo.control_carga IS 'Una fila por carga: archivo, fecha, filas esperadas y cargadas, y md5 de las llaves cargadas.';

-- =====================================================================
-- ESQUEMA LIMPIO: funciones auxiliares
-- =====================================================================

-- Texto de la encuesta a numero: ' 274,9 ' -> 274.9 ; '-', '' o 'No aplica' -> NULL.
CREATE FUNCTION limpio.num(t text) RETURNS numeric
LANGUAGE sql IMMUTABLE AS $$
    SELECT CASE WHEN btrim(t) IN ('', '-', 'No aplica') OR t IS NULL THEN NULL
                ELSE replace(replace(btrim(t), '.', ''), ',', '.')::numeric END
$$;

-- Codigo de UTAM sin ceros a la izquierda: 'UTAM043' -> 'UTAM43', 'UPR0001' -> 'UPR1'.
CREATE FUNCTION limpio.utam_norm(t text) RETURNS text
LANGUAGE sql IMMUTABLE AS $$
    SELECT regexp_replace(upper(btrim(t)), '^(UTAM|UPR)0*([0-9]+)$', '\1\2')
$$;

-- Pliegue 0-4 por hogar, identico al de analisis/comun.py: md5('em2023' + key_hg), 8 hex, mod 5.
CREATE FUNCTION limpio.fold_hogar(key_hg text) RETURNS smallint
LANGUAGE sql IMMUTABLE AS $$
    SELECT (('x' || lpad(substr(md5('em2023' || key_hg), 1, 8), 16, '0'))::bit(64)::bigint % 5)::smallint
$$;

-- =====================================================================
-- ESQUEMA LIMPIO: catalogos
-- =====================================================================

-- Zonas de la encuesta. El ZAT determina UTAM, UPL, localidad y municipio.
CREATE TABLE limpio.zona (
    zat        text PRIMARY KEY CHECK (zat ~ '^[0-9]+$'),
    utam       text,
    upl        text,
    localidad  text,
    municipio  text NOT NULL,
    geom       geometry(MultiPolygon, 3116),
    centroide  geometry(Point, 3116),
    r_eq_m     double precision,
    -- Los municipios fuera de Bogota no tienen UPL (en la fuente dice 'No aplica': aqui es NULL).
    CONSTRAINT zona_upl_en_bogota CHECK (municipio <> 'Bogotá' OR upl IS NOT NULL)
);
COMMENT ON TABLE  limpio.zona        IS 'Catalogo de ZAT con su UTAM (= UPZ en Bogota), UPL, localidad, municipio y geometria.';
COMMENT ON COLUMN limpio.zona.utam   IS 'Sin ceros a la izquierda (UTAM43, UPR1), igual que el shapefile, analisis/ y el grafo.';
COMMENT ON COLUMN limpio.zona.upl    IS 'UPL tal como aparece en origen/destino de los viajes. No usar cod_upl_hg del hogar: tiene otra numeracion.';
COMMENT ON COLUMN limpio.zona.r_eq_m IS 'Radio del circulo de igual area; distancia intrazonal = 0,905 * r_eq_m.';
CREATE INDEX zona_geom_idx ON limpio.zona USING gist (geom);

-- Franjas horarias. Horas enteras e inclusivas: 5 a 8 significa 05:00 a 08:59.
-- La franja 4 cruza la medianoche (20:00 a 04:59).
CREATE TABLE limpio.franja (
    franja_id   smallint PRIMARY KEY,
    codigo      text     NOT NULL UNIQUE,
    nombre      text     NOT NULL UNIQUE,
    hora_desde  smallint NOT NULL CHECK (hora_desde BETWEEN 0 AND 23),
    hora_hasta  smallint NOT NULL CHECK (hora_hasta BETWEEN 0 AND 23)
);
INSERT INTO limpio.franja VALUES
    (1, 'pico_manana', 'Pico de la mañana',   5,  8),
    (2, 'valle',       'Valle',               9, 15),
    (3, 'pico_tarde',  'Pico de la tarde',   16, 19),
    (4, 'noche',       'Noche y madrugada',  20,  4);

-- Devuelve la franja de una hora decimal (7.5 = 07:30).
CREATE FUNCTION limpio.franja_de_hora(hora double precision)
RETURNS smallint LANGUAGE sql STABLE AS $$
    SELECT f.franja_id
    FROM limpio.franja f
    WHERE (f.hora_desde <= f.hora_hasta AND floor(hora) BETWEEN f.hora_desde AND f.hora_hasta)
       OR (f.hora_desde >  f.hora_hasta AND (floor(hora) >= f.hora_desde OR floor(hora) <= f.hora_hasta))
$$;

-- Grupos de modo del proyecto. `codigo` es el mismo de analisis/, tablas/ y docs/.
CREATE TABLE limpio.modo_grupo (
    modo_grupo_id         smallint PRIMARY KEY,
    codigo                text     NOT NULL UNIQUE,
    nombre                text     NOT NULL UNIQUE,
    es_transporte_publico boolean  NOT NULL,
    vel_max_kmh           numeric  NOT NULL
);
INSERT INTO limpio.modo_grupo VALUES
    (1, 'tm_troncal',       'TransMilenio troncal',     true,  90),
    (2, 'bus_zonal_sitp',   'SITP y bus zonal',         true,  90),
    (3, 'otro_tp',          'Otro transporte público',  true,  90),
    (4, 'taxi_plataformas', 'Taxi y plataformas',       false, 90),
    (5, 'automovil',        'Automóvil',                false, 90),
    (6, 'moto',             'Moto',                     false, 90),
    (7, 'bicicleta',        'Bicicleta',                false, 35),
    (8, 'caminata',         'Caminata',                 false,  8),
    (9, 'otros',            'Otros',                    false, 90);
COMMENT ON COLUMN limpio.modo_grupo.vel_max_kmh IS 'Velocidad maxima creible para la regla de exclusion.';

-- Los 33 modos detallados de la encuesta, con el grupo de la encuesta y el del proyecto.
-- Agrupacion igual a tablas/catalogo_modos.csv. Para cambiar un grupo: editar modo_grupo_id
-- y anotarlo en docs/decisiones.md (cambia las cifras de todo el proyecto).
CREATE TABLE limpio.modo (
    modo_id                smallint PRIMARY KEY,
    nombre_detalle         text     NOT NULL UNIQUE,
    modo_agrupado_encuesta text     NOT NULL,
    modo_grupo_id          smallint NOT NULL REFERENCES limpio.modo_grupo (modo_grupo_id)
);
INSERT INTO limpio.modo VALUES
    ( 1, 'TransMilenio',                                             'TRANSPORTE PÚBLICO', 1),
    ( 2, 'Bus Dual',                                                 'TRANSPORTE PÚBLICO', 1),
    ( 3, 'SITP – Urbano/ Complementario/Especial /Provisional',      'TRANSPORTE PÚBLICO', 2),
    ( 4, 'Alimentador',                                              'TRANSPORTE PÚBLICO', 2),
    ( 5, 'Bus/Buseta/Microbús intermunicipal',                       'TRANSPORTE PÚBLICO', 3),
    ( 6, 'TransMicable',                                             'TRANSPORTE PÚBLICO', 3),
    ( 7, 'Taxi colectivo',                                           'TAXI OCUPADO',       3),
    ( 8, 'Bus/automóvil/Van informal o pirata',                      'INFORMAL',           3),
    ( 9, 'Bicitaxi',                                                 'INFORMAL',           3),
    (10, 'Motocarro de pasajeros/ carga',                            'INFORMAL',           3),
    (11, 'Taxi convencional',                                        'TAXI OCUPADO',       4),
    (12, 'Taxi solicitado por app',                                  'TAXI OCUPADO',       4),
    (13, 'Transporte individual app móvil (placa blanca/amarilla)',  'ESPECIAL OCUPADO',   4),
    (14, 'Vehículo privado como conductor',                          'AUTO',               5),
    (15, 'Vehículo privado como pasajero',                           'AUTO',               5),
    (16, 'Auto compartido',                                          'AUTO',               5),
    (17, 'Auto alquilado',                                           'AUTO',               5),
    (18, 'Auto eléctrico',                                           'AUTO',               5),
    (19, 'Motocicleta como conductor',                               'MOTO',               6),
    (20, 'Motocicleta como pasajero',                                'MOTO',               6),
    (21, 'Bicicleta convencional como conductor',                    'BICICLETA',          7),
    (22, 'Bicicleta convencional como pasajero',                     'BICICLETA',          7),
    (23, 'Bicicleta con motor como conductor',                       'BICICLETA',          7),
    (24, 'Bicicleta con motor como pasajero',                        'BICICLETA',          7),
    (25, 'Sistema de Bicicletas de Bogotá (Bicicleta pública)',      'BICICLETA',          7),
    (26, 'Patineta/Scooter',                                         'OTRO',               7),
    (27, 'A pie (Mayores de 15 min)',                                'A PIE > 15 MIN',     8),
    (28, 'A pie (Menores de 15 min)',                                'A PIE <15 MIN',      8),
    (29, 'Transporte escolar',                                       'TRANSPORTE ESCOLAR', 9),
    (30, 'Bus privado/de empresa',                                   'ESPECIAL OCUPADO',   9),
    (31, 'Camión/Volqueta /Tractomula',                              'OTRO',               9),
    (32, 'Vehículo de tracción humana/animal',                       'OTRO',               9),
    (33, 'Otro',                                                     'OTRO',               9);

-- =====================================================================
-- ESQUEMA LIMPIO: hogares, personas y viajes
-- Se construyen desde el modulo de viajes, asi que solo incluyen hogares y personas que
-- reportaron al menos un viaje. Se omiten a proposito genero, orientacion sexual,
-- identidad etnica y madre cabeza de familia: el proyecto no los usa.
-- =====================================================================

CREATE TABLE limpio.hogares (
    cod_hg   integer PRIMARY KEY,
    key_hg   text    NOT NULL UNIQUE,
    zat_hg   text    REFERENCES limpio.zona (zat),
    estrato  text
);

CREATE TABLE limpio.personas (
    cod_pers             integer  PRIMARY KEY,
    key_pers             text     NOT NULL UNIQUE,
    cod_hg               integer  NOT NULL REFERENCES limpio.hogares (cod_hg),
    edad                 smallint CHECK (edad BETWEEN 0 AND 120),
    sexo                 text,
    nivel_educativo      text,
    ocupacion_principal  text
);

CREATE TABLE limpio.viajes (
    cod_vj          integer      PRIMARY KEY,
    key_viaje       text         NOT NULL UNIQUE,
    cod_pers        integer      NOT NULL REFERENCES limpio.personas (cod_pers),
    orden_vj        smallint     CHECK (orden_vj >= 1),
    zat_ori         text         REFERENCES limpio.zona (zat),
    zat_des         text         REFERENCES limpio.zona (zat),
    en_bogota       boolean      NOT NULL,
    hora_inicio_h   double precision CHECK (hora_inicio_h >= 0 AND hora_inicio_h < 24),
    hora_fin_h      double precision CHECK (hora_fin_h    >= 0 AND hora_fin_h    < 24),
    franja_id       smallint     REFERENCES limpio.franja (franja_id),
    duracion_min    numeric(7,2),
    t_acceso_min    numeric(6,1) CHECK (t_acceso_min >= 0),
    t_espera_min    numeric(6,1) CHECK (t_espera_min >= 0),
    t_egreso_min    numeric(6,1) CHECK (t_egreso_min >= 0),
    modo_id         smallint     NOT NULL REFERENCES limpio.modo (modo_id),
    motivo_viaje    text,
    etapas          smallint     CHECK (etapas >= 1),
    fexp_vj         numeric(14,6) CHECK (fexp_vj > 0),
    distancia_km    numeric(8,3) CHECK (distancia_km >= 0),
    rango_dist      text,
    intrazonal      boolean,
    fold            smallint     NOT NULL CHECK (fold BETWEEN 0 AND 4),
    excluido_motivo text,
    -- Los viajes no se borran: las reglas de validez se exigen solo a los incluidos.
    CONSTRAINT viajes_incluidos_validos CHECK (
        excluido_motivo IS NOT NULL
        OR (en_bogota AND duracion_min BETWEEN 1 AND 240 AND franja_id IS NOT NULL
            AND distancia_km IS NOT NULL)
    )
);
COMMENT ON COLUMN limpio.viajes.hora_inicio_h   IS 'Hora de salida en horas decimales (7.5 = 07:30).';
COMMENT ON COLUMN limpio.viajes.hora_fin_h      IS 'Hora de llegada en horas decimales. Puede ser menor que la de salida si el viaje cruza la medianoche.';
COMMENT ON COLUMN limpio.viajes.t_espera_min    IS 'Tiempo de espera declarado. NULL = no aplica (por ejemplo, caminata), que no es lo mismo que 0.';
COMMENT ON COLUMN limpio.viajes.distancia_km    IS 'Linea recta entre centroides de ZAT; dentro de una misma ZAT, 0,905 * radio equivalente.';
COMMENT ON COLUMN limpio.viajes.rango_dist      IS '0-1, 1-2, 2-4, 4-7, 7-12, 12-20, 20+ km.';
COMMENT ON COLUMN limpio.viajes.fold            IS 'Pliegue de validacion cruzada por hogar: limpio.fold_hogar(key_hg).';
COMMENT ON COLUMN limpio.viajes.excluido_motivo IS 'NULL = el viaje se usa en el estimador. Si tiene texto, es el motivo de exclusion.';

CREATE INDEX viajes_cod_pers_idx  ON limpio.viajes (cod_pers);
CREATE INDEX viajes_modo_idx      ON limpio.viajes (modo_id);
CREATE INDEX viajes_estimador_idx ON limpio.viajes (zat_ori, zat_des, modo_id, franja_id);
CREATE INDEX personas_cod_hg_idx  ON limpio.personas (cod_hg);
CREATE INDEX hogares_zat_idx      ON limpio.hogares (zat_hg);

COMMIT;
