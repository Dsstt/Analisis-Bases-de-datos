-- =====================================================================
-- 01_crear_esquema.sql
-- Crea desde cero los esquemas `crudo` y `limpio` de la EODH 2023
-- (modulo de viajes).
--
-- Como usarlo:   psql -d NOMBRE_DE_LA_BASE -f sql/01_crear_esquema.sql
--                (o abrirlo en pgAdmin / DBeaver y ejecutarlo completo)
--
-- ATENCION: borra y vuelve a crear ambos esquemas. Si ya cargaste datos,
-- se pierden y hay que volver a cargarlos.
--
-- Todo va dentro de una transaccion: si algo falla, no queda nada a medias.
-- =====================================================================

BEGIN;

DROP SCHEMA IF EXISTS limpio CASCADE;
DROP SCHEMA IF EXISTS crudo  CASCADE;

CREATE SCHEMA crudo;
CREATE SCHEMA limpio;

COMMENT ON SCHEMA crudo  IS 'Copia fiel del archivo de la encuesta. Sin restricciones y sin correcciones.';
COMMENT ON SCHEMA limpio IS 'Datos validados y separados en hogares, personas y viajes, con restricciones.';

-- =====================================================================
-- ESQUEMA CRUDO
-- =====================================================================

-- Las 47 columnas del archivo, en el mismo orden y con los mismos nombres.
-- Sin PRIMARY KEY, sin NOT NULL y sin CHECK a proposito: aqui solo se guarda lo
-- que trae la fuente. Las correcciones se hacen al pasar a `limpio`.
CREATE TABLE crudo.viajes (
    cod_hg                       integer,
    nom_mun_hg                   text,
    cod_upl_hg                   integer,
    cod_utam_hg                  text,
    zat_hg                       integer,
    estra_hg                     text,
    cod_pers                     integer,
    cod_vj                       integer,
    orden_vj                     integer,
    otro_vj                      text,
    zat_ori                      integer,
    utam_ori                     text,
    upl_ori                      text,
    localidad_ori                text,
    nom_mun_ori                  text,
    zat_des                      integer,
    utam_des                     text,
    upl_des                      text,
    localidad_des                text,
    nom_mun_des                  text,
    hora_ini                     double precision,
    hora_fin                     double precision,
    duracion_min                 double precision,
    t_acceso_min                 integer,
    t_espera_min                 integer,
    t_egreso_min                 integer,
    modo_principal_agrupado      text,
    modo_principal_desagrupado   text,
    motivo_viaje                 text,
    motivo_viaje_cuidado         text,
    frecuencia_viaje             text,
    etapas                       integer,
    app_antes_vj                 text,
    app_durante_vj               text,
    edad                         integer,
    sexo                         text,
    genero                       text,
    orien_sexual                 text,
    identidad_etnica             text,
    madre_cab_familia            text,
    max_nivel_edu                text,
    ocupacion_principal          text,
    key_hg                       text,
    key_pers                     text,
    key_pers_viaja               text,
    key_viaje                    text,
    fexp_vj                      double precision
);

COMMENT ON TABLE crudo.viajes IS 'Modulo de viajes tal como viene en el archivo (base procesada EODH 2023). Una fila por viaje.';

-- Registro de cada carga: sirve para comprobar que lo cargado coincide con el archivo.
CREATE TABLE crudo.control_carga (
    carga_id          integer     GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    archivo           text        NOT NULL,
    fecha_carga       timestamptz NOT NULL DEFAULT now(),
    filas_archivo     integer,
    filas_cargadas    integer,
    suma_verificacion text
);

COMMENT ON TABLE crudo.control_carga IS 'Una fila por carga: archivo, fecha, filas esperadas vs cargadas y suma de verificacion (por ejemplo SHA-256).';

-- =====================================================================
-- ESQUEMA LIMPIO: catalogos
-- =====================================================================

-- Zonas de la encuesta. En los viajes, el ZAT determina UTAM, UPL, localidad y
-- municipio, asi que se guardan una sola vez aqui. Los codigos son texto.
-- Se llena al limpiar los datos (script 02).
CREATE TABLE limpio.zona (
    zat        text PRIMARY KEY CHECK (zat ~ '^[0-9]+$'),
    utam       text,
    upl        text,
    localidad  text,
    municipio  text NOT NULL,
    -- Los municipios fuera de Bogota no tienen UPL (en la fuente dice 'No aplica': aqui es NULL).
    CONSTRAINT zona_upl_en_bogota CHECK (municipio <> 'Bogotá' OR upl IS NOT NULL)
);

COMMENT ON TABLE  limpio.zona      IS 'Catalogo de ZAT con su UTAM, UPL, localidad y municipio.';
COMMENT ON COLUMN limpio.zona.upl  IS 'UPL tal como aparece en origen/destino de los viajes. No usar cod_upl_hg del hogar: tiene otra numeracion.';

-- Franjas horarias. Las horas son enteras e inclusivas: 5 a 8 significa 05:00 a 08:59.
-- La franja 4 cruza la medianoche (20:00 a 04:59).
CREATE TABLE limpio.franja (
    franja_id   smallint PRIMARY KEY,
    nombre      text     NOT NULL UNIQUE,
    hora_desde  smallint NOT NULL CHECK (hora_desde BETWEEN 0 AND 23),
    hora_hasta  smallint NOT NULL CHECK (hora_hasta BETWEEN 0 AND 23)
);

INSERT INTO limpio.franja (franja_id, nombre, hora_desde, hora_hasta) VALUES
    (1, 'Pico de la mañana',   5,  8),
    (2, 'Valle',               9, 15),
    (3, 'Pico de la tarde',   16, 19),
    (4, 'Noche y madrugada',  20,  4);

-- Devuelve la franja de una hora decimal (7.5 = 07:30). Lee la tabla de franjas,
-- asi la definicion vive en un solo lugar.
CREATE FUNCTION limpio.franja_de_hora(hora double precision)
RETURNS smallint
LANGUAGE sql
STABLE
AS $$
    SELECT f.franja_id
    FROM limpio.franja f
    WHERE (f.hora_desde <= f.hora_hasta
           AND floor(hora) BETWEEN f.hora_desde AND f.hora_hasta)
       OR (f.hora_desde >  f.hora_hasta
           AND (floor(hora) >= f.hora_desde OR floor(hora) <= f.hora_hasta))
$$;

-- Grupos de modo del proyecto.
CREATE TABLE limpio.modo_grupo (
    modo_grupo_id         smallint PRIMARY KEY,
    nombre                text     NOT NULL UNIQUE,
    es_transporte_publico boolean  NOT NULL
);

INSERT INTO limpio.modo_grupo (modo_grupo_id, nombre, es_transporte_publico) VALUES
    (1, 'TransMilenio',            true),
    (2, 'SITP y bus zonal',        true),
    (3, 'Otro transporte público', true),
    (4, 'Taxi y plataformas',      false),
    (5, 'Automóvil',               false),
    (6, 'Moto',                    false),
    (7, 'Bicicleta',               false),
    (8, 'Caminata',                false),
    (9, 'Otros',                   false);

-- Los 33 modos detallados de la encuesta (sin espacios sobrantes), con el grupo
-- de la encuesta y el grupo del proyecto. Para cambiar un grupo basta con
-- editar `modo_grupo_id` de la fila correspondiente.
CREATE TABLE limpio.modo (
    modo_id                smallint PRIMARY KEY,
    nombre_detalle         text     NOT NULL UNIQUE,
    modo_agrupado_encuesta text     NOT NULL,
    modo_grupo_id          smallint NOT NULL REFERENCES limpio.modo_grupo (modo_grupo_id)
);

INSERT INTO limpio.modo (modo_id, nombre_detalle, modo_agrupado_encuesta, modo_grupo_id) VALUES
    ( 1, 'TransMilenio',                                             'TRANSPORTE PÚBLICO', 1),
    ( 2, 'SITP – Urbano/ Complementario/Especial /Provisional',      'TRANSPORTE PÚBLICO', 2),
    ( 3, 'Bus Dual',                                                 'TRANSPORTE PÚBLICO', 2),
    ( 4, 'Alimentador',                                              'TRANSPORTE PÚBLICO', 3),
    ( 5, 'Bus/Buseta/Microbús intermunicipal',                       'TRANSPORTE PÚBLICO', 3),
    ( 6, 'TransMicable',                                             'TRANSPORTE PÚBLICO', 3),
    ( 7, 'Taxi convencional',                                        'TAXI OCUPADO',       4),
    ( 8, 'Taxi solicitado por app',                                  'TAXI OCUPADO',       4),
    ( 9, 'Taxi colectivo',                                           'TAXI OCUPADO',       4),
    (10, 'Transporte individual app móvil (placa blanca/amarilla)',  'ESPECIAL OCUPADO',   4),
    (11, 'Vehículo privado como conductor',                          'AUTO',               5),
    (12, 'Vehículo privado como pasajero',                           'AUTO',               5),
    (13, 'Auto compartido',                                          'AUTO',               5),
    (14, 'Auto alquilado',                                           'AUTO',               5),
    (15, 'Auto eléctrico',                                           'AUTO',               5),
    (16, 'Motocicleta como conductor',                               'MOTO',               6),
    (17, 'Motocicleta como pasajero',                                'MOTO',               6),
    (18, 'Bicicleta convencional como conductor',                    'BICICLETA',          7),
    (19, 'Bicicleta convencional como pasajero',                     'BICICLETA',          7),
    (20, 'Bicicleta con motor como conductor',                       'BICICLETA',          7),
    (21, 'Bicicleta con motor como pasajero',                        'BICICLETA',          7),
    (22, 'Sistema de Bicicletas de Bogotá (Bicicleta pública)',      'BICICLETA',          7),
    (23, 'A pie (Mayores de 15 min)',                                'A PIE > 15 MIN',     8),
    (24, 'A pie (Menores de 15 min)',                                'A PIE <15 MIN',      8),
    (25, 'Transporte escolar',                                       'TRANSPORTE ESCOLAR', 9),
    (26, 'Bus privado/de empresa',                                   'ESPECIAL OCUPADO',   9),
    (27, 'Bus/automóvil/Van informal o pirata',                      'INFORMAL',           9),
    (28, 'Bicitaxi',                                                 'INFORMAL',           9),
    (29, 'Motocarro de pasajeros/ carga',                            'INFORMAL',           9),
    (30, 'Camión/Volqueta /Tractomula',                              'OTRO',               9),
    (31, 'Patineta/Scooter',                                         'OTRO',               9),
    (32, 'Vehículo de tracción humana/animal',                       'OTRO',               9),
    (33, 'Otro',                                                     'OTRO',               9);

-- =====================================================================
-- ESQUEMA LIMPIO: hogares, personas y viajes
-- (Se omiten a proposito genero, orientacion sexual, identidad etnica y
--  madre cabeza de familia: el proyecto no los usa.)
-- =====================================================================

CREATE TABLE limpio.hogares (
    cod_hg   integer PRIMARY KEY,
    zat_hg   text    NOT NULL REFERENCES limpio.zona (zat),
    estrato  text    NOT NULL
);

CREATE TABLE limpio.personas (
    cod_pers             integer  PRIMARY KEY,
    cod_hg               integer  NOT NULL REFERENCES limpio.hogares (cod_hg),
    edad                 smallint NOT NULL CHECK (edad BETWEEN 5 AND 120),
    sexo                 text     NOT NULL,
    nivel_educativo      text     NOT NULL,
    ocupacion_principal  text     NOT NULL
);

CREATE TABLE limpio.viajes (
    cod_vj          integer      PRIMARY KEY,
    cod_pers        integer      NOT NULL REFERENCES limpio.personas (cod_pers),
    orden_vj        smallint     NOT NULL CHECK (orden_vj >= 1),
    zat_ori         text         NOT NULL REFERENCES limpio.zona (zat),
    zat_des         text         NOT NULL REFERENCES limpio.zona (zat),
    hora_inicio_h   double precision NOT NULL CHECK (hora_inicio_h >= 0 AND hora_inicio_h < 24),
    hora_fin_h      double precision NOT NULL CHECK (hora_fin_h    >= 0 AND hora_fin_h    < 24),
    franja_id       smallint     NOT NULL REFERENCES limpio.franja (franja_id),
    duracion_min    numeric(6,2) NOT NULL CHECK (duracion_min > 0),
    t_acceso_min    smallint     NOT NULL DEFAULT 0 CHECK (t_acceso_min >= 0),
    t_espera_min    smallint     NOT NULL DEFAULT 0 CHECK (t_espera_min >= 0),
    t_egreso_min    smallint     NOT NULL DEFAULT 0 CHECK (t_egreso_min >= 0),
    modo_id         smallint     NOT NULL REFERENCES limpio.modo (modo_id),
    motivo_viaje    text         NOT NULL,
    etapas          smallint     NOT NULL CHECK (etapas >= 1),
    fexp_vj         numeric(12,6) NOT NULL CHECK (fexp_vj > 0),
    distancia_km    numeric(8,3) CHECK (distancia_km >= 0),
    excluido_motivo text,
    CONSTRAINT viajes_persona_orden_unico UNIQUE (cod_pers, orden_vj)
);

COMMENT ON COLUMN limpio.viajes.hora_inicio_h   IS 'Hora de salida en horas decimales (7.5 = 07:30).';
COMMENT ON COLUMN limpio.viajes.hora_fin_h      IS 'Hora de llegada en horas decimales. Puede ser menor que la de salida si el viaje cruza la medianoche.';
COMMENT ON COLUMN limpio.viajes.franja_id       IS 'Se calcula con limpio.franja_de_hora(hora_inicio_h).';
COMMENT ON COLUMN limpio.viajes.t_espera_min    IS 'Tiempo de espera declarado por el encuestado (en transporte publico siempre es mayor que 0).';
COMMENT ON COLUMN limpio.viajes.distancia_km    IS 'Se llena mas adelante (distancia entre centroides de zona). NULL mientras no se calcule.';
COMMENT ON COLUMN limpio.viajes.excluido_motivo IS 'NULL = el viaje se usa en el estimador. Si tiene texto, es el motivo de exclusion. Los viajes no se borran.';

-- Indices para los cruces que mas se van a usar.
CREATE INDEX viajes_cod_pers_idx    ON limpio.viajes (cod_pers);
CREATE INDEX viajes_modo_idx        ON limpio.viajes (modo_id);
CREATE INDEX viajes_estimador_idx   ON limpio.viajes (zat_ori, zat_des, modo_id, franja_id);
CREATE INDEX personas_cod_hg_idx    ON limpio.personas (cod_hg);
CREATE INDEX hogares_zat_idx        ON limpio.hogares (zat_hg);

COMMIT;
