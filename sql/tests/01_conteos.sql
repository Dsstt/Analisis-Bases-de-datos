-- =====================================================================
-- sql/tests/01_conteos.sql
-- Comprueba que la carga y la limpieza den lo mismo que el prototipo de analisis/.
-- Uso: python tareas.py dbtest   (falla con un mensaje si algo no cuadra)
-- =====================================================================

DO $$
DECLARE
    n_crudo integer; n_limpio integer; n_bog integer; n_incl integer;
    n_hog integer; n_hog_esp integer; n_sin_geom integer; n_folds integer; n_dup integer;
BEGIN
    SELECT count(*) INTO n_crudo  FROM crudo.viajes;
    SELECT count(*) INTO n_limpio FROM limpio.viajes;
    SELECT count(*) INTO n_bog    FROM limpio.viajes WHERE en_bogota;
    SELECT count(*) INTO n_incl   FROM limpio.viajes WHERE excluido_motivo IS NULL;
    SELECT count(*) INTO n_hog    FROM limpio.hogares;
    SELECT count(DISTINCT btrim(key_hg)) INTO n_hog_esp FROM crudo.viajes;
    SELECT count(*) INTO n_sin_geom FROM limpio.zona WHERE geom IS NULL
        AND zat IN (SELECT zat_ori FROM limpio.viajes WHERE excluido_motivo IS NULL);
    SELECT count(DISTINCT fold) INTO n_folds FROM limpio.viajes;
    SELECT count(*) - count(DISTINCT (cod_pers, orden_vj)) INTO n_dup FROM limpio.viajes;

    IF n_crudo  <> 100174 THEN RAISE EXCEPTION 'crudo.viajes: % filas, se esperaban 100174', n_crudo; END IF;
    IF n_limpio <> 100174 THEN RAISE EXCEPTION 'limpio.viajes: % filas, se esperaban 100174', n_limpio; END IF;
    IF n_bog    <> 76170  THEN RAISE EXCEPTION 'viajes en Bogota: %, se esperaban 76170', n_bog; END IF;
    IF n_incl   <> 72339  THEN RAISE EXCEPTION 'viajes incluidos: %, se esperaban 72339', n_incl; END IF;
    IF n_hog    <> n_hog_esp THEN RAISE EXCEPTION 'hogares: %, se esperaban %', n_hog, n_hog_esp; END IF;
    IF n_sin_geom > 0 THEN RAISE EXCEPTION '% ZAT de viajes incluidos sin geometria', n_sin_geom; END IF;
    IF n_folds  <> 5 THEN RAISE EXCEPTION 'fold tiene % valores distintos, se esperaban 5', n_folds; END IF;

    RAISE NOTICE 'OK: % viajes, % en Bogota, % incluidos, % hogares. Viajes con (persona, orden) repetido: %',
        n_limpio, n_bog, n_incl, n_hog, n_dup;
END $$;

-- Resumen para revisar a ojo: motivos de exclusion dentro de Bogota.
SELECT coalesce(excluido_motivo, 'incluido') AS estado, count(*) AS viajes
FROM limpio.viajes WHERE en_bogota
GROUP BY 1 ORDER BY 2 DESC;
