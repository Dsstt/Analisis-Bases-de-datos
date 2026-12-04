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

La red troncal de TransMilenio se construyó a partir de su GTFS (General Transit Feed Specification, el formato estándar con que los sistemas de transporte publican rutas, paradas, horarios y trazados) del 30 de agosto de 2023. Se tomó la red troncal en día hábil: 101 rutas y 30.808 viajes. La red se guardó como grafo en Neo4j: **149 estaciones**, **165 tramos**, **1 transbordo a pie** y **11 troncales**, unida a las **116 UPZ** por las estaciones que tienen a 800 m o menos. El hallazgo principal es que las estaciones por donde pasan más caminos no son las más frágiles: lo frágil son los tramos sin alternativa.

### 1. Construcción de la red

El script `grafo/gtfs_a_csv.py` agrupa los vagones en su estación y define un tramo como un par de estaciones consecutivas. Los expresos no crean atajos: su paso se reparte entre los tramos físicos que recorren, y solo se asignan a un tramo si su trazado real pasa a menos de 60 m de las dos estaciones. Así se descartaron 639 asignaciones que ponían un expreso en un corredor paralelo. El único transbordo a pie entre troncales es AV. Jiménez (Calle 13) – AV. Jiménez (Caracas), a 164 m. Las distancias son en línea recta, en metros.

```mermaid
graph LR
    U((UPZ)) -- "CERCA_DE<br/>distancia_m" --> E((Estacion))
    E -- "EN_TRONCAL<br/>orden" --> T((Troncal))
    E -- "CONECTA<br/>tipo, distancia_m, servicios" --> E2((Estacion vecina))
```

Las rutas se guardan como propiedad de cada tramo y no como nodos, para que el grafo de estaciones quede limpio y una UPZ nunca sea paso intermedio entre estaciones. La carga (`python tareas.py grafo red`) valida los CSV, los carga con `MERGE` (correrla dos veces no duplica nada) y verifica el resultado, el reporte de carga confirmó que los 18 conteos del grafo coinciden con los CSV.

### 2. Centralidad

Cada tramo se pesa por su distancia en metros. Se calcularon tres métricas por estación:

- **Grado:** cuántas estaciones vecinas tiene. Una estación en medio de un corredor tiene 2, un cruce entre troncales, 3 o más.
- **Intermediación:** mide cuánto sirve la estación como paso obligado. Para cada par de estaciones de la red se busca el camino más corto entre ellas, y se cuenta en cuántos de esos caminos aparece la estación en medio (sin ser el origen ni el destino). Con 149 estaciones, cada una puede estar en medio de hasta 148 × 147 / 2 = 10.878 pares; la intermediación es la fracción de esos pares cuyo camino más corto la atraviesa. Una intermediación de 29 % significa que casi 3 de cada 10 recorridos más cortos entre estaciones pasan por ahí.
- **PageRank:** mide la importancia de una estación según la importancia de sus vecinas. Imagine a un viajero que va de estación en estación eligiendo al azar uno de los tramos disponibles y que, de vez en cuando (15 % de las veces), salta a cualquier estación de la red. El PageRank es la proporción del tiempo que ese viajero pasa en cada estación a largo plazo. Las estaciones con muchas vecinas, o vecinas a su vez bien conectadas, acumulan más, por eso destaca los cruces. Es el mismo algoritmo con el que Google ordenaba páginas web por los enlaces que reciben.

La diferencia práctica: la intermediación premia a las estaciones **por donde hay que pasar** para ir de un lado a otro de la red; el PageRank premia a las que están **bien conectadas con su entorno**.

Las estaciones con más intermediación son de la NQS: AV. El Dorado (29,4 % de los pares de estaciones), Guatoque - Veraguas (27,7 %) y NQS - Calle 75 (27,2 %). En grado y PageRank mandan los cruces: AV. Jiménez (Calle 13) y Calle 19, con 5 vecinas cada una, y Héroes. Las métricas se calcularon en Neo4j con su librería Graph Data Science (GDS) y en Python con NetworkX, y coinciden por completo: correlación de Spearman de 1,000 y el mismo top 10.

### 3. Cuellos de botella

Un cuello de botella es una estación cuya pérdida más daña la conexión entre zonas. La distancia $d_{AB}$ entre dos UPZ A y B es el camino más corto, en km: caminar de A a una estación cercana, recorrer la red y caminar de la estación de llegada hasta B. Con ella se mide la **eficiencia** de la red (Latora y Marchiori, 2001):

$$E = \frac{1}{N(N-1)} \sum_{A \neq B} \frac{1}{\max(d_{AB},\ 1\ \text{km})}$$

donde:

- **N = 88** es el número de UPZ que tienen al menos una estación troncal a 800 m o menos (las otras 28 no tienen cómo usar la red);
- **N(N − 1) = 7.656** es el número de pares ordenados de UPZ distintas (de A a B y de B a A cuentan por separado);
- un par sin camino aporta 0, porque su distancia es infinita;
- las distancias menores a 1 km cuentan como 1 km, porque a esa distancia nadie depende de TransMilenio y, sin ese piso, las zonas vecinas dominarían el promedio.

Con la red completa, E₀ = 0,1923. Después se removió cada una de las 149 estaciones (la estación y sus tramos desaparecen, como en una obra o un bloqueo de la vía), se recalculó la eficiencia E' y se midió la pérdida:

$$\text{Pérdida} = 100 \times \left(1 - \frac{E'}{E_0}\right)$$

| Estación removida | Troncal | Pérdida de eficiencia | Pares de UPZ sin camino |
| --- | --- | --- | --- |
| Recinto Ferial | Calle 26 | 8,3 % | 1.216 |
| Salitre - El Greco | Calle 26 | 7,5 % | 1.106 |
| Calle 127 | Autopista Norte | 7,2 % | 1.386 |

Por ejemplo, al remover Recinto Ferial la Calle 26 queda partida en dos: 1.216 pares pierden su camino, E baja de 0,1923 a 0,1764 y la pérdida es 100 × (1 − 0,1764 / 0,1923) = 8,3 %.

Ninguna de las 15 estaciones con más intermediación está entre las 15 más críticas: si se quita AV. El Dorado, los viajes se desvían por la Caracas y nadie queda incomunicado. La red es casi un árbol: quitar 84 de las 149 estaciones deja zonas sin camino. Si una estación solo se cierra y los buses siguen pasando sin parar, la red casi no cambia y lo que pesa es que una zona se quede sin su única estación: el cierre de Portal Américas deja sin acceso a Gran Britalia, Las Margaritas y Bosa Occidental (−4,0 %).

### 4. Conectividad

Se contó a cuántas UPZ se llega desde cada zona usando la secuencia real de paradas de los 175 recorridos de día hábil. Desde una UPZ se puede abordar en cualquier estación a 800 m y bajarse en cualquier parada posterior del mismo recorrido; un transbordo es bajarse y tomar otro recorrido en la misma estación o al otro lado del transbordo de AV. Jiménez.

**Sin transbordo**, una UPZ con estación llega a entre 38 y 87 de las otras 87 UPZ con estación (mediana: 66; las que menos alcanzan son San Rafael y Corabastos). **Con un transbordo** casi todas llegan a todas (entre 82 y 87), y las 28 zonas sin estación cercana no alcanzan ninguna.

**Limitaciones:** las distancias son en línea recta; solo se incluye la red troncal de 2023 (sin SITP zonal ni alimentadores); y la eficiencia mide si se puede llegar y a qué distancia, no la congestión ni la cantidad de pasajeros, que la encuesta no registra por estación.

**Referencia:** Latora, V. y Marchiori, M. (2001). Efficient behavior of small-world networks. *Physical Review Letters*, 87(19), 198701.


## Estimación estadística de tiempos de viaje

Se desarrolló una función estimadora que utiliza los datos que un usuario tendría antes de comenzar su viaje (origen, destino, medio de transporte y horario) para predecir la duración en minutos de un desplazamiento similar, empleando los datos de la Encuesta de Movilidad 2023.

El estimador funciona como un modelo estadístico jerárquico que consulta directamente los **72.339 viajes válidos** dentro de Bogotá. Dado que los tiempos declarados en la encuesta presentan asimetría positiva y un fuerte redondeo en múltiplos de 5 minutos, no es posible asumir una distribución normal. Por ello, el algoritmo agrupa viajes históricos similares y, debido a que la duración en Bogotá varía por congestión o transbordos, entrega tres métricas por consulta: la mediana **$P(50)$** como tiempo esperado y el rango interdecil (**$P(10)$ a $P(90)$**), que delimita el intervalo donde cae el 80 % de los viajes reales.

### Variables de entrada y derivadas

El usuario entrega cuatro datos principales:

* **Origen y destino (`utam_ori`, `utam_des`):** Códigos de las zonas donde inicia y termina el viaje. En el área urbana corresponden 1 a 1 con las 111 UPZ de Bogotá, e incluyen además las 5 Unidades de Planeamiento Rural (`UPR1` a `UPR5`).
* **Modo (`modo_grupo`):** Medio de transporte principal elegido (`tm_troncal`, `bus_zonal_sitp`, `otro_tp`, `automovil`, `taxi_plataformas`, `moto`, `bicicleta`, `caminata`).
* **Franja:** Bloque horario en el que comienza el recorrido (`pico_manana`, `valle`, `pico_tarde` o `noche`).

Con base en estos datos, el estimador también calcula otras variables para realizar la predicción: utiliza las Unidades de Planeamiento Local (`upl_ori` y `upl_des`), que son territorios más generales que las UTAM, y el rango de distancia en kilómetros entre el origen y el destino (`0-1`, `1-2`, `2-4`, `4-7`, `7-12`, `12-20` o `20+` km).

### Jerarquía de agregación

Teniendo en cuenta que Bogotá posee más de 115 zonas y 9 modos de transporte, múltiples combinaciones específicas registran un volumen bajo de datos en la encuesta. Para garantizar que la estimación sea representativa y prevenir distorsiones por observaciones atípicas, la función establece una cantidad de muestras mínima de **$n \geq 10$** desplazamientos por agrupación. Cuando el emparejamiento exacto no alcanza esta cantidad de registros, el procedimiento desciende jerárquicamente a través de 5 niveles hasta obtener suficientes datos para una estimación útil:

1. **Nivel 1 (detalle zonal exacto):** `utam_ori`, `utam_des`, `modo_grupo`, `franja`.
2. **Nivel 2 (agrupación por sector):** `upl_ori`, `upl_des`, `modo_grupo`, `franja`.
3. **Nivel 3 (origen y distancia):** `upl_ori`, `modo_grupo`, `franja`, `rango_dist`.
4. **Nivel 4 (promedio distrital por horario):** `modo_grupo`, `franja`, `rango_dist`.
5. **Nivel 5 (promedio distrital general):** `modo_grupo`, `rango_dist`.

### Ejecución y ejemplos de uso

En la práctica, el estimador se consulta directamente desde la terminal sobre la base limpia (`data/limpio/viajes_bogota.csv`) mediante el módulo `estimacion.consulta`, que normaliza los códigos de zona y devuelve la estimación junto con el nivel utilizado.

#### 1. Consulta individual
Para estimar un viaje en automóvil desde el Portal El Dorado (`UTAM117`) hasta Ciudad Universitaria (`UTAM107`) en hora pico de la mañana:

**Comando:**
```bash
python -m estimacion.consulta UTAM117 UTAM107 automovil pico_manana
```

**Salida:**
```yaml
Consulta: UTAM117 -> UTAM107 | Modo: automovil | Franja: pico_manana
Mediana estimada (P50): 72,0 min
Intervalo (P10 - P90):  30,0 - 118,0 min
Viajes en la celda (n): 23 (mínimo exigido: 10)
Nivel utilizado:        Nivel 3 (UPL origen, modo, franja, rango de distancia)
```

El sistema produce una estimación de **72 minutos**, con un intervalo de **30 a 118 minutos**, basándose en **23 viajes** encontrados en el **nivel 3**. Una limitación de este enfoque es que, aunque la base de datos es amplia, los viajes a estimar son muy específicos y hay pocos registros para cada combinación exacta; esto provoca que la mayoría de las estimaciones caigan en el nivel 3 o superior, restando precisión local.

#### 2. Comparación entre modos de transporte
El comando permite evaluar automáticamente todos los modos disponibles para un mismo origen, destino y franja usando el comodín `todos` (o la bandera `--comparar-modos`). El sistema ordena las opciones de menor a mayor mediana y recomienda el medio más rápido:

**Comando:**
```bash
python -m estimacion.consulta UTAM35 UTAM98 todos pico_manana
```

**Salida:**
```yaml
Consulta: UTAM35 -> UTAM98 | Modo: todos | Franja: pico_manana

Comparación entre modos disponibles (ordenados por mediana P50):
Modo                 P50 (min)   P10 - P90 (min)   Viajes   Nivel
-----------------------------------------------------------------
moto                      50,0       30,0 - 90,0      462       4
bicicleta                 50,0       27,0 - 90,0      226       4
taxi_plataformas          56,0       30,0 - 90,0      191       4
automovil                 57,0       37,0 - 91,4       15       3
otros                     60,0      30,0 - 100,0      131       4
otro_tp                   69,0      30,0 - 141,0       24       4
bus_zonal_sitp            72,0      55,0 - 145,0       41       3
tm_troncal                77,5       55,5 - 94,5       18       2
caminata                  82,0      20,0 - 179,2       39       4
```

En este caso —un viaje desde Ciudad Jardín (`UTAM35`) hasta Los Alcázares (`UTAM95`)— el modo recomendado es **moto**, con una mediana de **50 minutos** basada en **462 viajes** a **nivel 4**. Se observa nuevamente que el nivel más específico alcanzado en la consulta es el nivel 2, mientras que la estimación para la mayoría de los medios de transporte se apoya en el nivel 4.
## Integración: Indicador de déficit de accesibilidad por UPZ

Para evaluar la brecha en la prestación del servicio de transporte público, se planteó un **índice de déficit** que mide qué tan mal servida está cada Unidad de Planeamiento Zonal (UPZ) por la red troncal de TransMilenio de 2023. Combina tres indicadores:

* La **demanda potencial**: cuánta gente vive en la UPZ.
* La **cobertura**: cuántas estaciones troncales tiene a una distancia caminable.
* El **tiempo**: cuánto tardan en TransMilenio los viajes que salen de esa zona.

La información venía en escalas territoriales distintas: los tiempos de viaje de la encuesta están por **Unidad de Planeamiento Local (UPL)**, mientras que la población y las estaciones están por **UPZ**. Para unirlas se usaron dos tablas puente: la equivalencia de la encuesta entre UPZ y UPL (`tablas/equivalencia_zat_utam_upl.csv`) y la tabla del grafo que une cada UPZ con sus estaciones cercanas (`zona_estacion.csv`). La UPL de la encuesta tiene una numeración distinta a la oficial del Distrito (Bosa es 23 en la encuesta y 17 en la oficial), así que el cruce se hace con la numeración de la encuesta.

---

### Indicadores del modelo

#### Demanda
Población proyectada de la UPZ para 2023. Se usa la población, y no los viajes observados, porque mide a los usuarios potenciales: los viajes en TransMilenio son pocos justamente donde no hay estaciones, y usarlos haría ver bien servidas a las zonas sin servicio.

#### Cobertura
Número de estaciones troncales dentro de la UPZ o a menos de **800 m** de su borde, la distancia que se considera caminable. Sale de la tabla puente del grafo de la red troncal.

#### Tiempo
Mediana de la duración de los viajes en TransMilenio que salen de la UPL de la zona en el **pico de la mañana**. Se toma solo esa franja porque es cuando casi todos los viajes salen de la casa; a toda hora, las zonas de empleo heredarían los viajes de regreso hacia la periferia. La duración declarada ya incluye la espera, así que no se le suma.

A este valor se le otorga la mitad del peso de la demanda y la cobertura, porque la duración del trayecto depende mucho de qué tan lejos están las zonas de vivienda de los centros de empleo. Con el mismo peso, el índice castigaría la periferia solo por estar lejos.

---

### Función de medición

Como cada variable tiene unidades distintas (habitantes, estaciones y minutos), cada una se normaliza entre 0 y 1 con mínimo y máximo sobre las 112 UPZ urbanas:

$$x_{\text{norm}} = \frac{x - x_{\min}}{x_{\max} - x_{\min}}$$

y se combinan así:

$$\text{Índice de déficit} = 0{,}4 \cdot \text{Demanda} + 0{,}4 \cdot (1 - \text{Cobertura}) + 0{,}2 \cdot \text{Tiempo}$$

Un valor más alto significa más déficit. La cobertura entra como (1 − Cobertura) porque tener más estaciones reduce el déficit: una UPZ sin estaciones obtiene 1 en ese término y La Sabana, con 30, obtiene 0. Si a una UPZ le falta un componente, se promedian los otros dos con sus pesos; con dos o más faltantes no se calcula. Niveles: **bajo** hasta 0,3, **medio** hasta 0,6 y **alto** por encima.

---

### Resultados

De las **112 UPZ** urbanas, **29** quedan en déficit alto, **73** en medio y **10** en bajo. Estas son las 10 con mayor índice:

| UPZ | Nombre | Población 2023 | Estaciones a 800 m | Tiempo TM pico mañana (min) | Índice | Nivel |
| :---: | :--- | ---: | :---: | ---: | :---: | :---: |
| 71 | Tibabuyes | 305.907 | 0 | 93,7 | 0,942 | Alto |
| 84 | Bosa Occidental | 199.365 | 1 | 108,6 | 0,842 | Alto |
| 85 | Bosa Central | 237.111 | 3 | 90,0 | 0,799 | Alto |
| 67 | Lucero | 163.588 | 1 | 100,1 | 0,766 | Alto |
| 28 | El Rincón | 295.322 | 4 | 55,2 | 0,739 | Alto |
| 75 | Fontibón | 139.257 | 0 | 92,0 | 0,719 | Alto |
| 86 | El Porvenir | 143.758 | 0 | 90,2 | 0,718 | Alto |
| 58 | Comuneros | 101.345 | 0 | 95,5 | 0,681 | Alto |
| 69 | Ismael Perdomo | 166.602 | 5 | 90,0 | 0,681 | Alto |
| 87 | Tintal Sur | 113.534 | 0 | 90,2 | 0,679 | Alto |

Dos UPZ tienen un componente faltante: San Isidro-Patios no tiene viajes en la encuesta (sin tiempo) y El Mochuelo no existe como zona de la encuesta (sin cobertura).

#### Principales razones de un alto déficit
* **Mucha población y pocas estaciones:** Tibabuyes y El Rincón, en Suba, tienen cerca de 300.000 habitantes cada una y 0 y 4 estaciones a 800 m.
* **Ausencia de infraestructura troncal:** 6 de las 10 UPZ no tienen ninguna estación troncal a distancia caminable, lo que obliga a usar alimentadores, SITP o caminatas largas.
* **Viajes largos hacia el centro:** Bosa Occidental y Lucero suben en el índice por el tiempo: más de 100 minutos de mediana en TransMilenio en la mañana.

#### Limitaciones
* Los pesos (0,4, 0,4 y 0,2) son una decisión del equipo, no un resultado.
* Con la normalización mínimo-máximo, La Sabana (30 estaciones) comprime al resto: tener 0 o 3 estaciones da casi el mismo puntaje.
* El tiempo de algunas UPL sale de pocos viajes, como 26 en la de Tibabuyes y 16 en la de El Rincón.
* El índice no mide la saturación de las estaciones, porque la encuesta no registra en qué estación sube o baja cada persona.

## Conclusiones y recomendaciones

### Conclusiones

1. **Sí es posible estimar el tiempo de viaje entre zonas con la encuesta.** El estimador jerárquico se equivoca 12 minutos en la mitad de los viajes y su intervalo P10-P90 contiene al 80,4 % de los viajes reales en validación cruzada. Rinde igual que una regresión, pero da intervalos más angostos y cada respuesta dice cuántos viajes reales la respaldan. La principal limitación es la escasez de datos: solo el 17 % de los viajes tiene suficientes observaciones para estimarse con su par exacto de UPZ.

2. **Las bases de datos relacional y de grafos se complementan.** PostgreSQL garantiza la integridad de la encuesta con llaves y restricciones; Neo4j permite modelar y consultar la red de forma natural. Los resultados se verificaron por dos caminos independientes: la limpieza en SQL coincide viaje por viaje con la de Python, y las métricas de GDS coinciden con las de NetworkX.

3. **Los puntos frágiles de la red troncal no son las estaciones más usadas, sino las que no tienen alternativa.** La red es casi un árbol: quitar 84 de sus 149 estaciones deja zonas incomunicadas. La NQS concentra los caminos más cortos pero tiene un desvío por la Caracas; la Calle 26, la Autopista Norte y las Américas no lo tienen.

4. **El déficit de acceso se concentra en la periferia occidental y sur.** Tibabuyes, Bosa Occidental, Bosa Central y Lucero combinan mucha población, pocas o ninguna estación cercana y viajes largos. 28 de las 116 zonas no tienen ninguna estación troncal a distancia caminable.

### Recomendaciones

- **Priorizar alternativas en los corredores sin redundancia** (Calle 26, Autopista Norte, Américas), donde un cierre deja zonas sin conexión.
- **Mejorar el acceso en las UPZ con mayor déficit**, empezando por Tibabuyes y Bosa, donde una sola estación o alimentador nuevo beneficia a cientos de miles de habitantes.
- **Para trabajos futuros:** medir distancias sobre los trazados reales y no en línea recta, incluir el SITP zonal y los alimentadores en el grafo, y ponderar los cuellos de botella por la demanda real de viajes entre zonas.
