# Inventario del modulo de viajes (EODH 2023)

Archivo de origen: `viajes.xlsx`. Generado con `sql/00_inventario_viajes.py`.

## Revisiones de calidad

| Revision | Resultado |
| --- | --- |
| Viajes (filas) | 100174 |
| Hogares distintos | 21508 |
| Personas distintas | 48539 |
| `cod_vj` es unico por viaje | True |
| Filas duplicadas | 0 |
| Viajes con origen y destino en Bogota | 76170 |
| Viajes con duracion mayor a 240 min | 27 |
| Viajes con hora_fin menor que hora_ini (cruzan la medianoche) | 66 |
| Viajes donde acceso + espera + egreso supera la duracion | 2807 |
| % de duraciones multiplo de 5 min (esperado ~20 %; indica redondeo) | 37.9 |
| Suma del factor de expansion (viajes diarios estimados) | 16723044 |

## Columnas

| Columna | Tipo | Nulos | Distintos | Resumen |
| --- | --- | --- | --- | --- |
| `cod_hg` | int64 | 0 | 21508 | 1 a 22755 |
| `nom_mun_hg` | object | 0 | 21 | mas frecuente: Bogotá |
| `cod_upl_hg` | int64 | 0 | 53 | 1 a 899 |
| `cod_utam_hg` | object | 0 | 142 | mas frecuente: UTAM575 |
| `zat_hg` | int64 | 0 | 696 | 7 a 1950 |
| `estra_hg` | object | 0 | 7 | mas frecuente: 2 |
| `cod_pers` | int64 | 0 | 48539 | 1 a 67555 |
| `cod_vj` | int64 | 0 | 100174 | 1 a 100174 |
| `orden_vj` | int64 | 0 | 13 | 1 a 13 |
| `otro_vj` | object | 0 | 2 | mas frecuente: Sí |
| `zat_ori` | int64 | 0 | 1156 | 1 a 1950 |
| `utam_ori` | object | 0 | 142 | mas frecuente: UTAM097 |
| `upl_ori` | object | 0 | 34 | mas frecuente: No aplica |
| `localidad_ori` | object | 0 | 21 | mas frecuente: No aplica |
| `nom_mun_ori` | object | 0 | 36 | mas frecuente: Bogotá |
| `zat_des` | int64 | 0 | 1159 | 1 a 1950 |
| `utam_des` | object | 0 | 142 | mas frecuente: UTAM097 |
| `upl_des` | object | 0 | 34 | mas frecuente: No aplica |
| `localidad_des` | object | 0 | 21 | mas frecuente: No aplica |
| `nom_mun_des` | object | 0 | 34 | mas frecuente: Bogotá |
| `hora_ini` | float64 | 0 | 1964 | 0 a 23.9833 |
| `hora_fin` | float64 | 0 | 1522 | 0 a 23.9833 |
| `duracion_min` | float64 | 0 | 1204 | 3 a 485 |
| `t_acceso_min` | int64 | 0 | 56 | 0 a 80 |
| `t_espera_min` | int64 | 0 | 81 | 0 a 162 |
| `t_egreso_min` | int64 | 0 | 79 | 0 a 182 |
| `modo_principal_agrupado` | object | 0 | 11 | mas frecuente: TRANSPORTE PÚBLICO |
| `modo_principal_desagrupado` | object | 0 | 33 | mas frecuente:  A pie (Mayores de 15 min) |
| `motivo_viaje` | object | 0 | 16 | mas frecuente:  A regresar al hogar |
| `motivo_viaje_cuidado` | object | 0 | 6 | mas frecuente: No aplica |
| `frecuencia_viaje` | object | 0 | 5 | mas frecuente: Prácticamente todos los días |
| `etapas` | int64 | 0 | 6 | 1 a 6 |
| `app_antes_vj` | object | 0 | 2 | mas frecuente: No |
| `app_durante_vj` | object | 0 | 2 | mas frecuente: No |
| `edad` | int64 | 0 | 94 | 5 a 99 |
| `sexo` | object | 0 | 3 | mas frecuente: Mujer |
| `genero` | object | 0 | 5 | mas frecuente: Femenino |
| `orien_sexual` | object | 0 | 4 | mas frecuente: Heterosexual |
| `identidad_etnica` | object | 0 | 6 | mas frecuente: Ninguno |
| `madre_cab_familia` | object | 0 | 3 | mas frecuente: No aplica |
| `max_nivel_edu` | object | 0 | 14 | mas frecuente: Media completa (10° y 11°) |
| `ocupacion_principal` | object | 0 | 24 | mas frecuente:  Empleado de empresa particular |
| `key_hg` | object | 0 | 21508 | identificador unico |
| `key_pers` | object | 0 | 48539 | identificador unico |
| `key_pers_viaja` | object | 0 | 48539 | identificador unico |
| `key_viaje` | object | 0 | 100174 | identificador unico |
| `fexp_vj` | float64 | 0 | 16954 | 1.47787 a 1741.15 |
