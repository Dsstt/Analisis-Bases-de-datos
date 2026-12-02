# Índice de déficit de acceso troncal por UPZ

Responsable: Persona 4. Revisa: Persona 2.

Calcula, para las 112 UPZ urbanas de Bogotá, qué tan mal servidas están por la red troncal de TransMilenio de 2023. Combina cuánta gente vive en la UPZ, cuántas estaciones tiene cerca y cuánto tardan sus habitantes en TransMilenio.

## Cómo se ejecuta

```bash
python analisis/04_tiempos_agregados.py      # solo si cambió la encuesta: regenera tablas/tiempos_upl_tm_pico_manana.csv
python integracion/tabla_deficit_acceso.py   # escribe tablas/deficit_transporte.csv e imprime el top 10
```

| Entrada | De dónde sale | ¿Está en GitHub? |
| --- | --- | --- |
| `tablas/poblacion_upz_2023.csv` | `integracion/preparar_poblacion.py`, desde el Excel de proyecciones en `data/zonas/poblacion/` | Sí |
| `tablas/equivalencia_zat_utam_upl.csv` | `analisis/01_preparar_viajes.py` | Sí |
| `tablas/tiempos_upl_tm_pico_manana.csv` | `analisis/04_tiempos_agregados.py` | Sí |
| `data/red/limpio/zona_estacion.csv` y `upz.csv` | `grafo/gtfs_a_csv.py` (los mismos archivos que carga Neo4j) | No: se regeneran con el script o se descomprimen de `red_limpio_2023_v2.zip` |

## Método

```
Índice = 0,40 × demanda + 0,40 × (1 − cobertura) + 0,20 × tiempo
```

| Componente | Qué mide | Fuente |
| --- | --- | --- |
| Demanda | Población 2023 de la UPZ (usuarios potenciales) | Proyecciones por UPZ |
| Cobertura | Estaciones troncales a 800 m o menos de la UPZ (distancia caminable) | Tabla puente del grafo |
| Tiempo | Mediana de duración en TransMilenio de los viajes que salen de su UPL en pico de la mañana, cuando casi todos salen de la casa | Encuesta de Movilidad 2023 |

Cada componente se normaliza entre 0 y 1 (mínimo-máximo); más alto significa más déficit. El tiempo pesa la mitad porque depende mucho de la distancia al centro. Si falta un componente, se promedian los otros dos con sus pesos y se marca en `componentes_faltantes`; con dos o más faltantes no se calcula. Niveles: Bajo hasta 0,3, Medio hasta 0,6 y Alto por encima.

## Resultado: 10 UPZ con mayor déficit

| Puesto | UPZ | Nombre | Población 2023 | Estaciones a 800 m | Tiempo TM pico mañana (min) | Índice | Nivel |
| :---: | :---: | :--- | ---: | :---: | ---: | :---: | :---: |
| 1 | 71 | Tibabuyes | 305.907 | 0 | 93,7 | **0,942** | Alto |
| 2 | 84 | Bosa Occidental | 199.365 | 1 | 108,6 | **0,842** | Alto |
| 3 | 85 | Bosa Central | 237.111 | 3 | 90,0 | **0,799** | Alto |
| 4 | 67 | Lucero | 163.588 | 1 | 100,1 | **0,766** | Alto |
| 5 | 28 | El Rincón | 295.322 | 4 | 55,2 | **0,739** | Alto |
| 6 | 75 | Fontibón | 139.257 | 0 | 92,0 | **0,719** | Alto |
| 7 | 86 | El Porvenir | 143.758 | 0 | 90,2 | **0,718** | Alto |
| 8 | 58 | Comuneros | 101.345 | 0 | 95,5 | **0,681** | Alto |
| 9 | 69 | Ismael Perdomo | 166.602 | 5 | 90,0 | **0,680** | Alto |
| 10 | 87 | Tintal Sur | 113.534 | 0 | 90,2 | **0,678** | Alto |

En total: 29 UPZ en nivel Alto, 73 en Medio y 10 en Bajo. Dos UPZ tienen un componente faltante: San Isidro-Patios (sin viajes en la encuesta, así que sin tiempo) y El Mochuelo (no existe como zona en la encuesta, así que sin cobertura; tiene 30 habitantes).

## Cambios respecto a la primera versión (2026-12-02)

| Problema | Efecto | Corrección |
| --- | --- | --- |
| La UPL de `upz.csv` usaba la numeración oficial del POT y la tabla de tiempos usa la de la encuesta (Bosa es 17 en una y 23 en la otra) | Ninguna UPZ recibía los datos de su UPL: Bosa Central tomaba los viajes y tiempos de Chapinero | La UPL se toma de la equivalencia de la encuesta (`upl_encuesta`); la oficial queda como `upl_oficial` solo para mostrar |
| `tiempo_total = mediana de duración + mediana de espera` | La espera se contaba dos veces: la duración del viaje ya la incluye | Se usa solo la duración |
| Los vacíos se llenaban con 0 antes de normalizar | Las 6 UPZ sin dato de tiempo quedaban entre las mejor atendidas (5 en nivel Bajo) | Los vacíos se dejan vacíos y se marcan |
| Demanda = viajes de TransMilenio que salen de la UPL, repartidos por población | Los viajes de regreso del trabajo inflaban las zonas de empleo; además mide uso actual, que es bajo justo donde no hay estaciones | Demanda = población (los usuarios potenciales que describía la versión original) |
| Tiempo por UPL de origen a toda hora | Mismo sesgo: las zonas centrales heredaban los viajes largos de regreso a la periferia | Solo viajes en pico de la mañana, que salen de la casa |
| La columna decía 1.000 m | La tabla puente solo llega a 800 m | Se llama `estaciones_800m` |
| `zona_estacion.csv` propio, con ids `ESTACION_xxxx` y una parada de Bus Dual (`T_11528_STOP`, Museo Nacional) | No coincidía con el grafo de Neo4j | Se usa la tabla puente del grafo |
| Copias de `upz.csv`, `zona_estacion.csv` y el Excel de población en `tablas/` | Dos versiones de los mismos datos y una fuente original en GitHub | Se leen de `data/red/limpio/`; la población queda resumida en `tablas/poblacion_upz_2023.csv` |

## Pendiente de decidir con el equipo

- **Componentes distintos a los del plan.** El plan definía distancia a la estación más cercana, cociente transporte público / auto y UPZ alcanzables con un transbordo. Este índice usa población, número de estaciones y tiempo. Hay que anotar la decisión en `docs/decisiones.md`; el componente de UPZ alcanzables puede sumarse cuando la Persona 2 entregue `tablas/upz_alcanzables.csv`.
- **Normalización.** Con mínimo-máximo, La Sabana (30 estaciones) comprime al resto: tener 0 o 3 estaciones da casi el mismo puntaje (1,0 frente a 0,9). El plan proponía rango percentil.
- **Sensibilidad.** Falta probar otros pesos y reportar cuántas UPZ cambian de nivel.
