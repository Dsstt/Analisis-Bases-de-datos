# Inventario de la Encuesta de Movilidad 2023 (EODH)

Fuente: publicación SIMUR, carpeta `EODH/05_Base datos procesada/CSV` (separador `;`, coma decimal, codificación Windows-1252).

| Tabla | Filas | Columnas | Llave | ¿Única? | Factor de expansión |
| --- | --- | --- | --- | --- | --- |
| hogares | 22.755 | 27 | `key_hg` | sí | `fexp_hg` |
| vehiculos | 17.392 | 18 | `key_hg + cod_vh` | sí | `fexp_vh` |
| personas | 67.556 | 40 | `key_persona` | sí | `fexp_per>5años` |
| viajes | 100.174 | 47 | `key_viaje` | sí | `fexp_vj` |
| etapas | 110.881 | 38 | `key_etapa` | sí | `fexp_eta` |

## Integridad

- personas sin hogar: 0
- viajes sin hogar: 0
- viajes sin persona: 0
- etapas sin viaje: 0
- Viajes cuyo número de etapas coincide con las filas de la tabla de etapas: 100,0 %

## Columnas clave de la tabla de viajes

- Zonas: `zat_ori/des`, `utam_ori/des`, `upl_ori/des`, `localidad_*`, `nom_mun_*`. No hay coordenadas ni UPZ explícita.
- Tiempo: `hora_ini` y `hora_fin` en horas decimales (7,50 = 07:30), `duracion_min`, `t_acceso_min`, `t_espera_min`, `t_egreso_min`.
- Modo: `modo_principal_agrupado` (11 grupos) y `modo_principal_desagrupado` (30 modos). La tabla de etapas trae `modo_etapa` y `t_espera_min` por etapa, pero no la estación de TransMilenio.
- Ponderación: `fexp_vj`. Todos los viajes son del día hábil anterior a la encuesta, según el diccionario.
