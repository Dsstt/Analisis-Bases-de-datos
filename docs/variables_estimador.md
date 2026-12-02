# Variables del estimador de tiempos de viaje

## 1. Variables específicas que entran al estimador

El modelo solo utiliza variables conocidas antes de iniciar el viaje (más `duracion_min` como variable objetivo):

| Variable | Rol en el modelo | Uso en el estimador |
| :--- | :--- | :--- |
| `duracion_min` | Variable objetivo (`numeric`) | **Jerárquico:** cálculo de mediana (`P50`) e intervalo (`P10`–`P90`). **Regresión:** `log(duracion_min)` |
| `utam_ori`, `utam_des` | Predictor espacial fino (`text`) | **Jerárquico Nivel 1:** UPZ de origen y destino (`111` urbanas + `5` rurales `UPR1`–`UPR5` conservadas) |
| `upl_ori`, `upl_des` | Predictor espacial agregado (`text`) | **Jerárquico:** Nivel 2 (`upl_ori`, `upl_des`) y Nivel 3 (`upl_ori`). **Regresión:** efectos fijos de origen y destino |
| `modo_grupo` (`modo_grupo_id`) | Predictor modal (`text` / `smallint`) | **Jerárquico:** Niveles 1 a 5. **Regresión:** efecto principal e interacción con `log(distancia_km)` |
| `franja` (`franja_id`) | Predictor temporal (`text` / `smallint`, nominal) | **Jerárquico:** Niveles 1 a 4. **Regresión:** efecto fijo |
| `rango_dist` | Predictor de distancia (`text`, ordinal) | **Jerárquico:** Niveles 3, 4 y 5 (`0-1`, `1-2`, `2-4`, `4-7`, `7-12`, `12-20`, `20+` km) |
| `distancia_km` | Predictor continuo (`numeric`) | **Regresión:** entra como `log(distancia_km)` y define los tramos de `rango_dist` |

## 2. Catálogo completo de variables (`viajes_bogota.csv`)

| Nombre | Tipo de variable | Explicación resumida |
| :--- | :--- | :--- |
| `duracion_min` | Numérica continua (`numeric`) | **Variable objetivo:** tiempo total declarado del viaje en minutos. |
| `utam_ori`, `utam_des` | Categórica nominal (`text`) | **Predictor (Nivel 1):** UPZ de origen y destino; incluye las 5 `UPR` rurales que se conservan. |
| `upl_ori`, `upl_des` | Categórica nominal (`text`) | **Predictor (Niveles 2–3 y regresión):** sector agregado de origen y destino. |
| `modo_grupo` (`modo_grupo_id`) | Categórica nominal (`text` / `smallint`) | **Predictor:** medio de transporte principal (`tm_troncal`, `bus_zonal_sitp`, `automovil`, etc.). |
| `franja` (`franja_id`) | Categórica nominal (`text` / `smallint`) | **Predictor:** bloque horario (`pico_manana`, `valle`, `pico_tarde`, `noche`); es nominal, no ordinal. |
| `distancia_km` | Numérica continua (`numeric`) | **Predictor / Insumo:** distancia en línea recta entre centroides de ZAT (`0,905 × radio` si es intra-ZAT). |
| `rango_dist` | Categórica ordinal (`text`) | **Predictor (Niveles 3–5):** tramo de distancia (`0-1` a `20+` km) derivado de `distancia_km`. |
| `zat_ori`, `zat_des` | Categórica nominal (`text`) | **No entra al estimador:** zona más fina usada solo para medir distancia y cruzar con UTAM y UPL. |
| `t_acceso_min`, `t_espera_min`, `t_egreso_min` | Numérica discreta (`smallint`) | **No son predictores:** tiempos fuera del vehículo (solo para EDA; vacío = no aplica, `≠ 0`). |
| `fexp_vj` | Numérica continua (`numeric`) | **No entra al estimador principal:** peso muestral usado solo en análisis de sensibilidad. |
| `fold` | Índice (`integer`) | **Validación:** pliegue `0`–`4` calculado con `int(md5("em2023" + key_hg).hexdigest()[:8], 16) % 5`. |
| `key_viaje`, `key_hg`, `key_pers` | Identificador (`text`) | **Llaves de texto:** códigos únicos de viaje, hogar y persona (`key_hg` agrupa cada hogar en un mismo `fold`). |
| `excluido_motivo` | Filtro (`text`) | **Filtro de limpieza:** vacío indica viaje válido dentro de Bogotá (`72.339` viajes). |

## Notas clave

- **Exclusión de tiempos parciales:** `t_acceso_min`, `t_espera_min` y `t_egreso_min` no entran como predictores porque quien consulta no los conoce antes de viajar.
- **Conservación de las UPR:** las zonas rurales `UPR1`–`UPR5` (`3.126` viajes válidos de origen) se mantienen en el estimador y solo se excluyen al calcular el indicador de déficit troncal.
- **Pliegues por hogar:** `fold` se calcula sobre la llave de texto `key_hg` (y no sobre un entero) para evitar que los viajes de ida y vuelta de un hogar queden divididos entre entrenamiento y prueba.