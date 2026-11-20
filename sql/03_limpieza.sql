-- =====================================================================
-- 03_limpieza.sql
-- Pasa los datos de `crudo` a `limpio` con las mismas reglas que analisis/01_preparar_viajes.py.
-- Resultado esperado (lo comprueba sql/tests/01_conteos.sql):
--   100.174 viajes; 76.170 con origen y destino en Bogota; 72.339 incluidos (excluido_motivo NULL).
-- =====================================================================

BEGIN;

TRUNCATE limpio.viajes, limpio.personas, limpio.hogares, limpio.zona CASCADE;

-- ---------------------------------------------------------------- zona
-- Una fila por ZAT con su UTAM, UPL, localidad y municipio tal como aparecen en los viajes
-- (origen y destino). Si un ZAT aparece con valores distintos, gana el mas frecuente.
INSERT INTO limpio.zona (zat, utam, upl, localidad, municipio, geom, centroide, r_eq_m)
WITH lados AS (
    SELECT zat_ori AS zat, utam_ori AS utam, upl_ori AS upl, localidad_ori AS localidad, nom_mun_ori AS municipio FROM crudo.viajes
    UNION ALL
    SELECT zat_des, utam_des, upl_des, localidad_des, nom_mun_des FROM crudo.viajes
), normal AS (
    SELECT nullif(ltrim(btrim(zat), '0'), '')          AS zat,
           limpio.utam_norm(utam)                      AS utam,
           nullif(nullif(btrim(upl), 'No aplica'), '-') AS upl,
           btrim(localidad)                            AS localidad,
           btrim(municipio)                            AS municipio
    FROM lados
), elegida AS (
    SELECT DISTINCT ON (zat) zat, utam, upl, localidad, municipio
    FROM (SELECT zat, utam, upl, localidad, municipio, count(*) AS n
          FROM normal WHERE zat IS NOT NULL
          GROUP BY 1, 2, 3, 4, 5) c
    ORDER BY zat, n DESC
), geo AS (
    SELECT btrim(zat) AS zat, ST_Multi(ST_Force2D(ST_GeomFromText(wkt, 3116))) AS geom FROM crudo.zat_geom
)
SELECT e.zat, e.utam, e.upl, e.localidad, e.municipio,
       g.geom, ST_Centroid(g.geom), sqrt(ST_Area(g.geom) / pi())
FROM elegida e
LEFT JOIN geo g USING (zat);

-- ------------------------------------------------------------- hogares
INSERT INTO limpio.hogares (cod_hg, key_hg, zat_hg, estrato)
SELECT DISTINCT ON (key_hg)
       limpio.num(cod_hg)::integer,
       btrim(key_hg),
       z.zat,                                   -- NULL si el ZAT del hogar no aparece en ningun viaje
       nullif(btrim(estra_hg), 'No aplica')
FROM crudo.viajes v
LEFT JOIN limpio.zona z ON z.zat = nullif(ltrim(btrim(v.zat_hg), '0'), '')
ORDER BY key_hg;

-- ------------------------------------------------------------ personas
INSERT INTO limpio.personas (cod_pers, key_pers, cod_hg, edad, sexo, nivel_educativo, ocupacion_principal)
SELECT DISTINCT ON (key_pers)
       limpio.num(cod_pers)::integer,
       btrim(key_pers),
       limpio.num(cod_hg)::integer,
       limpio.num(edad)::smallint,
       btrim(sexo),
       btrim(max_nivel_edu),
       btrim(ocupacion_principal)
FROM crudo.viajes
ORDER BY key_pers;

-- -------------------------------------------------------------- viajes
INSERT INTO limpio.viajes (
    cod_vj, key_viaje, cod_pers, orden_vj, zat_ori, zat_des, en_bogota,
    hora_inicio_h, hora_fin_h, franja_id, duracion_min, t_acceso_min, t_espera_min, t_egreso_min,
    modo_id, motivo_viaje, etapas, fexp_vj, distancia_km, rango_dist, intrazonal, fold, excluido_motivo)
WITH base AS (
    SELECT limpio.num(v.cod_vj)::integer                         AS cod_vj,
           btrim(v.key_viaje)                                    AS key_viaje,
           btrim(v.key_hg)                                       AS key_hg,
           limpio.num(v.cod_pers)::integer                       AS cod_pers,
           limpio.num(v.orden_vj)::smallint                      AS orden_vj,
           nullif(ltrim(btrim(v.zat_ori), '0'), '')              AS zat_ori,
           nullif(ltrim(btrim(v.zat_des), '0'), '')              AS zat_des,
           (btrim(v.nom_mun_ori) = 'Bogotá' AND btrim(v.nom_mun_des) = 'Bogotá') AS en_bogota,
           limpio.num(v.hora_ini)::double precision              AS hora_ini,
           limpio.num(v.hora_fin)::double precision              AS hora_fin,
           limpio.num(v.duracion_min)                            AS duracion,
           limpio.num(v.t_acceso_min)                            AS t_acceso,
           limpio.num(v.t_espera_min)                            AS t_espera,
           limpio.num(v.t_egreso_min)                            AS t_egreso,
           m.modo_id, mg.vel_max_kmh,
           btrim(v.motivo_viaje)                                 AS motivo,
           limpio.num(v.etapas)::smallint                        AS etapas,
           limpio.num(v.fexp_vj)                                 AS fexp
    FROM crudo.viajes v
    JOIN limpio.modo m        ON m.nombre_detalle = btrim(v.modo_principal_desagrupado)
    JOIN limpio.modo_grupo mg ON mg.modo_grupo_id = m.modo_grupo_id
), dist AS (
    SELECT b.*,
           (b.zat_ori = b.zat_des) AS intrazonal,
           CASE WHEN b.zat_ori = b.zat_des THEN 0.905 * zo.r_eq_m / 1000
                ELSE ST_Distance(zo.centroide, zd.centroide) / 1000 END AS distancia_km,
           -- Distancia minima entre los dos poligonos: cota inferior para la regla de velocidad.
           CASE WHEN b.zat_ori <> b.zat_des AND b.en_bogota
                THEN ST_Distance(zo.geom, zd.geom) / 1000 END     AS dmin_km
    FROM base b
    LEFT JOIN limpio.zona zo ON zo.zat = b.zat_ori
    LEFT JOIN limpio.zona zd ON zd.zat = b.zat_des
)
SELECT cod_vj, key_viaje, cod_pers, orden_vj, zat_ori, zat_des, en_bogota,
       hora_ini, hora_fin, limpio.franja_de_hora(hora_ini), duracion, t_acceso, t_espera, t_egreso,
       modo_id, motivo, etapas, fexp,
       round(distancia_km::numeric, 3),
       CASE WHEN distancia_km IS NULL THEN NULL
            WHEN distancia_km < 1  THEN '0-1'  WHEN distancia_km < 2  THEN '1-2'
            WHEN distancia_km < 4  THEN '2-4'  WHEN distancia_km < 7  THEN '4-7'
            WHEN distancia_km < 12 THEN '7-12' WHEN distancia_km < 20 THEN '12-20' ELSE '20+' END,
       intrazonal,
       limpio.fold_hogar(key_hg),
       CASE WHEN NOT en_bogota                     THEN 'fuera_de_bogota'
            WHEN duracion IS NULL                  THEN 'duracion_vacia'
            WHEN duracion < 1                      THEN 'duracion_menor_1'
            WHEN duracion > 240                    THEN 'duracion_mayor_240'
            WHEN distancia_km IS NULL              THEN 'sin_zat'
            WHEN limpio.franja_de_hora(hora_ini) IS NULL THEN 'sin_hora'
            WHEN dmin_km / (duracion / 60.0) > vel_max_kmh THEN 'velocidad_implausible'
       END
FROM dist;

-- Si algun modo de la encuesta no esta en limpio.modo, el JOIN lo habria descartado: se detiene.
DO $$
DECLARE faltan integer;
BEGIN
    SELECT (SELECT count(*) FROM crudo.viajes) - (SELECT count(*) FROM limpio.viajes) INTO faltan;
    IF faltan <> 0 THEN
        RAISE EXCEPTION '% viajes no se cargaron en limpio.viajes (¿modo sin catalogar?)', faltan;
    END IF;
END $$;

COMMIT;
