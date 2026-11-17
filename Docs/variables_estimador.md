| Nombre | Tipo de variable | Rol |
| :--- | :--- | :--- |
| `duracion_min` | Numérica continua (`numeric`) | Variable objetivo |
| `zat_ori`, `zat_des` | Categórica nominal (`text`) | Zona fina (nivel 1) |
| `utam_ori`, `utam_des` | Categórica nominal (`text`) | Zona intermedia (UPZ) |
| `upl_ori`, `upl_des` | Categórica nominal (`text`) | Zona agregada y predictor |
| `modo_grupo_id` | Categórica nominal (`smallint`) | Modo de transporte |
| `franja_id` | Categórica ordinal (`smallint`) | Franja horaria |
| `distancia_km` | Numérica continua (`numeric`) | Predictor de distancia |
| `t_acceso_min`, `t_espera_min`, `t_egreso_min` | Numérica discreta (`smallint`) | Tiempos parciales (EDA) |
| `fexp_vj` | Numérica continua (`numeric`) | Ponderación (sensibilidad) |
| `fold` | Categórica / Índice (`integer`) | Pliegue de validación |
| `cod_vj`, `id_hogar` | Identificador (`integer`) | Llaves de viaje y hogar |
| `excluido_motivo` | Categórica / Filtro (`text`) | Filtro de viajes válidos |
