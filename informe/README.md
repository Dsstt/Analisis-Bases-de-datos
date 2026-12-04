# Sistema de análisis y estimación de tiempos de viaje para el transporte urbano de Bogotá

**Integrantes**
* Sara Sofia Rivera Sanabria
* Pedro Jose Ocampo Rodriguez
* Inka Michelle Hernandez Vasquez
* David Santiago Sanchez Torres

---

## Introducción
Bogotá cuenta con diversas fuentes de información relacionadas con la movilidad urbana. Entre ellas se encuentra la Encuesta de Movilidad 2023 de la Secretaría Distrital de Movilidad, que contiene información sobre personas, hogares, vehículos, viajes y etapas de desplazamiento, además de información de zonificación. Esta fuente permite analizar viajes reales realizados por sus habitantes

Este proyecto propone integrar esta información en la construcción de una base de datos relacional con los registros históricos, complementados con un modelo de base de datos gráfica en Neo4j que represente la red de estaciones y rutas como un grafo[cite: 10]. Esta doble representación permite, por un lado, realizar consultas SQL y un análisis estadístico sobre los tiempos de espera, y por otro, aplicar algoritmos de teoría de grafos para identificar estaciones críticas, rutas óptimas y patrones de conectividad

## Pregunta de Investigación
¿Cómo utilizar información histórica de movilidad de Bogotá para estimar el tiempo de viaje entre diferentes zonas de origen y destino, considerando el medio de transporte, las características del viaje y la disponibilidad de rutas?

## Objetivo general
Diseñar e implementar una base de datos relacional y gráfica integrada de movilidad de Bogotá que permita analizar los patrones de desplazamiento y estimar la duración de viajes entre zonas de origen y destino, utilizando información de la Encuesta de Movilidad 2023 y datos abiertos sobre la infraestructura y operación del transporte público.

## Objetivos específicos
* Extraer y depurar la información de viajes y etapas de la Encuesta de Movilidad 2023.
* Analizar los tiempos de espera y la conectividad del sistema Transmilenio entre estaciones, troncales y UPL.
* Aplicar consultas SQL y técnicas de preprocesamiento para limpiar y agregar los datos de tiempos de espera por franja horaria, estación y UPZ.
* Modelar la red de estaciones y rutas del sistema como una base de datos gráfica en Neo4j, representando estaciones como nodos/conexiones y rutas como relaciones, para calcular métricas de centralidad y detectar cuellos de botella.
* Estimar el tiempo esperado de viaje y proporcionar un intervalo o rango de duración basado en viajes observados con características similares.
* El resultado busca aportar una herramienta analítica que evidencie las zonas de la ciudad con mayor déficit de servicio.

## Datos, zonificación y procesamiento SQL

Esta sección explica de dónde salen los datos del proyecto, cómo se ordenaron en una base de datos relacional en PostgreSQL y cómo se limpiaron antes de usarlos para estimar tiempos de viaje. En resumen: la Encuesta de Movilidad 2023 trae **100.174 viajes** en un solo archivo grande y desordenado. Se guardó una copia fiel sin tocar, se separó en tablas ordenadas: hogares, personas, viajes y catálogos, y se aplicaron reglas de calidad. De ahí quedaron **72.339 viajes dentro de Bogotá** listos para el estimador.

### 1. Fuente de datos: la Encuesta de Movilidad 2023

La fuente principal es el módulo de viajes de la **Encuesta de Movilidad 2023 (EODH).** A cada persona se le pregunta qué viajes hizo el día hábil anterior. Los archivos originales se guardan en `data/crudo_eodh/` sin modificar.

Las otras fuentes: GTFS de TransMilenio, capa oficial de UPZ y proyecciones de población, las trabajan los frentes de grafo e integración.

### 2. Exploración inicial

Antes de limpiar se hizo un inventario del archivo. Revisa filas, nulos, duplicados y si las llaves identifican bien a cada viaje, persona y hogar. Lo que se encontró:

| Revisión | Resultado | Qué significa |
| --- | --- | --- |
| `cod_vj` único por viaje | Sí | Cada viaje se identifica sin ambigüedad |
| Cada viaje pertenece a una sola persona y cada persona a un solo hogar | Sí | Se puede separar la tabla en hogares, personas y viajes sin perder información |
| Los datos del hogar y de la persona son iguales en todas sus filas | Sí | Se pueden guardar una sola vez |
| Duraciones que son múltiplo de 5 minutos | 76,3 % | Se esperaría cerca del 20 %: la gente redondea sus respuestas. Como las personas responden "me demoré 45 minutos" y no "43", los datos de duración tienen un ruido de redondeo que ningún modelo puede eliminar. |

### 3. Zonificación: ZAT, UTAM, UPL y UPZ

Bogotá se puede dividir de varias formas, y la encuesta usa unas distintas a las que pide el proyecto:

El proyecto necesita la UPZ, pero la encuesta no la incluye. Al revisar los datos se encontró que **en Bogotá el código de la UTAM es el número de la UPZ**: por ejemplo, la UTAM 35 es Ciudad Jardín, igual que la UPZ 35. Por eso se decidió **usar la UTAM como UPZ.** La tabla `tablas/equivalencia_zat_utam_upl.csv` guarda la equivalencia.

### 4. Modelo relacional

#### Por qué una base de datos relacional

La tabla original mezcla hogar, persona y viaje en cada fila, lo que repite información y facilita errores. En una base relacional cada dato se guarda **una sola vez** en su propia tabla y se enlaza con las demás mediante llaves. Así, si una persona hizo tres viajes, sus datos personales se guardan una vez y los tres viajes apuntan a ella.

#### Dos esquemas: `crudo` y `limpio`

| Esquema | Contenido | Para qué sirve |
| --- | --- | --- |
| `crudo` | Copia exacta del archivo de la encuesta, con todas las columnas como texto y sin reglas | Conservar el original: si una regla de limpieza cambia, se puede volver a empezar sin recargar nada |
| `limpio` | Datos separados en tablas, con tipos de dato correctos y restricciones | Es lo que consultan el estimador y los demás análisis |

#### Diagrama de las tablas (esquema `limpio`)

```mermaid
erDiagram
    ZONA ||--o{ HOGARES : "ubica"
    ZONA ||--o{ VIAJES : "origen y destino"
    HOGARES ||--|{ PERSONAS : "reside"
    PERSONAS ||--|{ VIAJES : "realiza"
    MODO_GRUPO ||--|{ MODO : "agrupa"
    MODO ||--o{ VIAJES : "se usa en"
    FRANJA ||--o{ VIAJES : "clasifica"

    ZONA { text zat PK
           text utam
           text upl
           text localidad }
    HOGARES { int cod_hg PK
              text zat_hg FK
              text estrato }
    PERSONAS { int cod_pers PK
               int cod_hg FK
               smallint edad
               text sexo }
    VIAJES { int cod_vj PK
             int cod_pers FK
             text zat_ori FK
             text zat_des FK
             smallint modo_id FK
             smallint franja_id FK
             numeric duracion_min
             numeric fexp_vj
             text excluido_motivo }
    MODO { smallint modo_id PK
           text nombre_detalle
           smallint modo_grupo_id FK }
    MODO_GRUPO { smallint modo_grupo_id PK
                 text nombre
                 boolean es_transporte_publico }
    FRANJA { smallint franja_id PK
             text nombre
             smallint hora_desde
             smallint hora_hasta }
```

#### Qué guarda cada tabla

| Tabla | Filas | Contenido |
| --- | --- | --- |
| `crudo.viajes` | 100.174 | Copia fiel de la encuesta |
| `crudo.zat_geom` | una por ZAT | Geometría de las ZAT, tomada del shapefile |
| `crudo.control_carga` | una por carga | Archivo, fecha, filas esperadas y cargadas, y una suma de verificación |
| `limpio.zona` | 1.162 | Cada ZAT con su UTAM, UPL, localidad, municipio y geometría |
| `limpio.hogares` | 21.508 | Hogar, su ZAT y su estrato |
| `limpio.personas` | 48.539 | Persona, su hogar, edad, sexo, nivel educativo y ocupación |
| `limpio.viajes` | 100.174 | Viajes con zonas, hora, franja, duración, tiempos parciales, modo y factor de expansión |
| `limpio.modo` | 33 | Los 33 modos de transporte detallados de la encuesta |
| `limpio.modo_grupo` | 9 | Los 9 grupos de modo del proyecto |
| `limpio.franja` | 4 | Las franjas horarias |

#### Catálogos

- **Modos :** la encuesta distingue 33 modos, muchos con muy pocos viajes (por ejemplo, 8 viajes en vehículo de tracción humana o animal). Se agruparon en 9 para que haya datos suficientes en cada grupo: `tm_troncal`, `bus_zonal_sitp`, `otro_tp`, `taxi_plataformas`, `automovil`, `moto`, `bicicleta`, `caminata` y `otros`.
- **Franjas horarias:** pico de la mañana (05:00 a 08:59), valle (09:00 a 15:59), pico de la tarde (16:00 a 19:59) y noche y madrugada (20:00 a 04:59). La franja se calcula con una función que lee esta tabla, así que la definición vive en un solo lugar.

#### Reglas que protegen los datos

La base rechaza datos que no tengan sentido. En `limpio.viajes`, por ejemplo: la duración debe ser mayor que 0; los tiempos de acceso, espera y egreso no pueden ser negativos; las horas deben estar entre 0 y 24; y cada viaje debe tener una persona, dos zonas, un modo y una franja que existan en sus tablas.

### 5. Procesamiento en PostgreSQL

Todo el proceso está escrito en scripts SQL numerados que se corren en orden con un solo comando `python tareas.py db` dentro de un contenedor de Docker con PostgreSQL y PostGIS.

| Paso | Archivo | Qué hace |
| --- | --- | --- |
| 0 | `preparar_zat.py` | Convierte el shapefile de las ZAT en un CSV con la geometría en metros (sistema de coordenadas EPSG:3116, el oficial para Colombia) |
| 1 | `01_crear_esquema.sql` | Crea los esquemas `crudo` y `limpio`, los catálogos, las tablas y sus restricciones |
| 2 | `02_cargar_crudo.sql` | Copia el CSV de la encuesta y la geometría a `crudo` sin cambios, y registra la carga. Si no se cargaron exactamente 100.174 filas, cancela todo |
| 3 | `03_limpieza.sql` | Llena las tablas de `limpio`: zonas, hogares, personas y viajes, con las variables derivadas y el motivo de exclusión |
| Prueba | `tests/01_conteos.sql` | Comprueba que los conteos coincidan con lo esperado |

### 6. Reglas de calidad y exclusión de viajes

Al limpiar no se borra ningún viaje: los 100.174 quedan en `limpio.viajes`, y los que no sirven para estimar tiempos reciben un motivo de exclusión. Como fuera_de_bogota, duracion_vacia, duracion_menor_1, duracion_mayor_240, sin_zat, sin_hora, velocidad_implausible.

#### Resultado de la limpieza

```
100.174 viajes en la encuesta
   └─ 76.170 con origen y destino en Bogotá (76,0 %)
         └─ 72.339 incluidos en el estimador (95,0 % de los de Bogotá)
```

### 7. Variables que se calculan en la limpieza

Además de limpiar, el script agrega columnas que necesita el estimador:

| Variable | Qué es | Cómo se calcula |
| --- | --- | --- |
| `franja_id` | Franja horaria del viaje | Según la hora de inicio |
| `distancia_km` | Distancia entre origen y destino | Distancia entre los centros (centroides) de las dos ZAT. En viajes dentro de una misma ZAT se usa 0,905 veces el radio de un círculo de igual área, que es la distancia media entre dos puntos al azar dentro de un círculo |
| `rango_dist` | Rango de distancia | `0-1`, `1-2`, `2-4`, `4-7`, `7-12`, `12-20` o `20+` km |
| `intrazonal` | Si el viaje empieza y termina en la misma ZAT | Comparación de origen y destino |
| `fold` | Grupo (de 0 a 4) para la validación cruzada | Se calcula con el **hogar** (ver abajo) |
| `en_bogota` | Si origen y destino están en Bogotá | Municipio de origen y destino |
| `excluido_motivo` | Motivo de exclusión (vacío si el viaje se usa) | Reglas de la sección 6 |

**El pliegue (`fold`) se asigna por hogar.** Para evaluar un modelo se separan los datos en 5 grupos: se entrena con 4 y se prueba con el que queda. Si dos personas de un mismo hogar quedaran en grupos distintos, el modelo vería en el entrenamiento viajes casi idénticos a los de la prueba (mismo origen, destino y hora) y parecería más preciso de lo que es. Por eso todos los miembros de un hogar van al mismo pliegue.

## Modelado de red y análisis de conectividad en grafo

## Estimación estadística de tiempos de viaje

## Integración: Indicador de déficit de accesibilidad por UPZ


Para evaluar la brecha existente en la prestación del servicio de transporte público en la ciudad, se planteó un **índice de déficit** cuyo objetivo es medir la capacidad que tiene la red de transporte con respecto a la demanda existente por cada Unidad de Planeamiento Zonal (UPZ).

Se toman como principales indicadores aquellos que permiten describir la dinámica de la red de transporte casi en su totalidad:
* La cobertura existente de estaciones y rutas de transporte.
* El volumen de usuarios recibidos a diario por cada una de estas.
* La presión demográfica propia de cada unidad de planeamiento.

Inicialmente se contaba con información valiosa pero con diferentes escalas territoriales: los registros de tiempo y viajes se encontraban organizados por **Unidad de Planeamiento Local (UPL)**, mientras que la información poblacional y la ubicación detallada de estaciones estaban organizadas por **Unidades de Planeamiento Zonal (UPZ)**. Por lo tanto, para comparar la información adecuadamente, fue necesaria la creación de una **tabla puente** que permitiera unificar ambas bases de datos.

---

### Indicadores del modelo

#### Demanda
Se utiliza la población registrada por UPZ del año 2023 para su estimación. 

#### Cobertura
Se calcula el numero de estaciones a una distancia caminable de **800 m**. 

Se compara la densidad poblacional de cada UPZ con respecto al número de estaciones para evaluar qué tan accesibles son estas estaciones para la comunidad de estudio.

Este ultimo nos sirve como indicador de cobertura, no obstante, no es utilizado en el calculo del índice. 

#### Tiempo
Se toma únicamente el promedio del tiempo total de viaje en horas de la mañana con el objetivo de evitar que los valores se vean inflados por los trayectos de retorno en los viajes redondos. 

A este valor se le otorga la mitad del peso asignado a la demanda y cobertura, dado que la duración del trayecto está fuertemente relacionada con la localización de los centros de empleo y qué tan alejados se encuentran de las zonas de vivienda ubicadas en la periferia de la ciudad. Asignarle un peso equivalente a las tres variables podría resultar en un sesgo geográfico que afectaría negativamente el estudio de los datos.

---

### Función de medición

Dado que cada una de estas variables difiere de las otras por sus respectivas unidades de medida y dimensiones, fue necesaria una estandarización y normalización de los indicadores para su correcta integración, resultando en la siguiente función:

$$\text{Índice de déficit} = 0.4 \cdot \text{Demanda} + 0.4 \cdot \text{falta_cobertura} + 0.2 \cdot \text{Tiempo}$$

---

### Resultados

Al procesar las **112 UPZ** propias del área urbana de la ciudad de Bogotá, se recopilan aquellas con mayor índice de déficit ordenadas de forma decreciente.

| upz_codigo | nombre | poblacion_2023 | upl_oficial | estaciones_800m | estaciones_por_10k_hab | viajes_tm_pico_upl | duracion_tm_mediana_min | espera_tm_mediana_min | demanda |falta_cobertura | tiempo | indice_deficit | nivel_deficit |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 71 | TIBABUYES | 305907 | 10 | 0.0 | 0.00 | 26.0 | 93.7 | 14.2 | 1.0000 | 1.0000 | 0.7120 | 0.9424 | Alto |
| 84 | BOSA OCCIDENTAL | 199365 | 16 | 1.0 | 0.05 | 54.0 | 108.6 | 20.0 | 0.6517 | 0.9667 | 0.9753 | 0.8424 | Alto |
| 85 | BOSA CENTRAL | 237111 | 17 | 3.0 | 0.13 | 100.0 | 90.0 | 10.0 | 0.7751 | 0.9000 | 0.6466 | 0.7994 | Alto |
| 67 | LUCERO | 163588 | 4 | 1.0 | 0.06 | 130.0 | 100.1 | 15.0 | 0.5347 | 0.9667 | 0.8251 | 0.7656 | Alto |
| 28 | EL RINCON | 295322 | 28 | 4.0 | 0.14 | 16.0 | 55.2 | 5.0 | 0.9654 | 0.8667 | 0.0318 | 0.7392 | Alto |
| 75 | FONTIBON | 139257 | 12 | 0.0 | 0.00 | 59.0 | 92.0 | 15.0 | 0.4552 | 1.0000 | 0.6820 | 0.7185 | Alto |
| 86 | EL PORVENIR | 143758 | 15 | 0.0 | 0.00 | 110.0 | 90.2 | 18.0 | 0.4699 | 1.0000 | 0.6502 | 0.7180 | Alto |
| 58 | COMUNEROS | 101345 | 5 | 0.0 | 0.00 | 197.0 | 95.5 | 20.0 | 0.3312 | 1.0000 | 0.7438 | 0.6813 | Alto |
| 69 | ISMAEL PERDOMO | 166602 | 3 | 5.0 | 0.30 | 233.0 | 90.0 | 13.0 | 0.5446 | 0.8333 | 0.6466 | 0.6805 | Alto |
| 87 | TINTAL SUR | 113534 | 15 | 0.0 | 0.00 | 110.0 | 90.2 | 18.0 | 0.3711 | 1.0000 | 0.6502 | 0.6785 | Alto |
```[cite: 1]

#### Principales razones de un alto déficit de cobertura
* **Alta densidad poblacional:** Zonas con un número razonable de estaciones troncales pero con una gran densidad poblacional, lo que ocasiona una desproporción entre la demanda y la capacidad establecida.
* **Ausencia de infraestructura troncal:** Inexistencia de estaciones troncales en un radio caminable, lo cual obliga a la totalidad de los usuarios a utilizar rutas alimentadoras y/o realizar caminatas prolongadas, independientemente de la hora a la que soliciten el servicio.
* **Saturación en nodos de atracción:** Estaciones bien abastecidas pero ubicadas en zonas laborales o muy concurridas, lo cual genera un flujo masivo de viajes diarios que sobrepasa la capacidad de la infraestructura.

## Conclusiones y recomendaciones

---

Cada sección la escribe quien hizo ese frente. Las figuras de `figuras/` se generan con scripts (Persona 1); ninguna cifra se escribe a mano.
