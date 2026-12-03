-- =====================================================================
-- 02_cargar_crudo.sql
-- Copia los archivos originales al esquema `crudo`, sin cambiar nada.
--
-- Necesita, dentro del contenedor (carpeta data/ del repositorio montada en /data):
--   /data/crudo_eodh/05_Base datos procesada/CSV/d. Modulo viajes.csv   (encuesta, carpeta EODH)
--   /data/limpio/zat_geom.csv                                         (lo genera sql/preparar_zat.py)
-- `python tareas.py db` genera zat_geom.csv y luego corre este archivo.
-- =====================================================================

BEGIN;

TRUNCATE crudo.viajes, crudo.zat_geom;

-- CSV de la encuesta: separador ';', codificacion Windows-1252, con encabezado.
\copy crudo.viajes FROM '/data/crudo_eodh/05_Base datos procesada/CSV/d. Modulo viajes.csv' WITH (FORMAT csv, DELIMITER ';', HEADER true, ENCODING 'WIN1252')

\copy crudo.zat_geom FROM '/data/limpio/zat_geom.csv' WITH (FORMAT csv, HEADER true)

-- Registro de la carga. Filas esperadas segun el inventario de la encuesta.
INSERT INTO crudo.control_carga (archivo, filas_esperadas, filas_cargadas, suma_verificacion)
SELECT 'd. Modulo viajes.csv', 100174, count(*), md5(string_agg(key_viaje, ',' ORDER BY key_viaje))
FROM crudo.viajes;

INSERT INTO crudo.control_carga (archivo, filas_esperadas, filas_cargadas, suma_verificacion)
SELECT 'zat_geom.csv', NULL, count(*), md5(string_agg(zat, ',' ORDER BY zat))
FROM crudo.zat_geom;

-- Si no se cargaron todas las filas, la transaccion se cancela.
DO $$
DECLARE n integer;
BEGIN
    SELECT count(*) INTO n FROM crudo.viajes;
    IF n <> 100174 THEN
        RAISE EXCEPTION 'crudo.viajes tiene % filas; se esperaban 100174', n;
    END IF;
END $$;

COMMIT;
