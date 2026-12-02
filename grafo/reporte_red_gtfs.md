# Red troncal 2023 a partir del GTFS

Generada con `python grafo/gtfs_a_csv.py` sobre el GTFS de TransMilenio con corte al 30 de agosto de 2023. La red queda en una sola pieza: **149 estaciones, 165 tramos y 1 transbordo**, repartidos en 11 troncales.

## Qué se tomó del GTFS

| Paso | Resultado |
| --- | --- |
| Agencia 1 (Transmilenio-Troncal) | 101 rutas, 88 servicios |
| Viajes de día hábil (servicios que operan de lunes a viernes) | 30.808 |
| Paradas sin estación madre (descartadas) | 0,16 % |
| Patrones de paradas distintos | 175 |
| Pares de estaciones consecutivas en algún viaje | 446 |
| Atajos de servicios expresos repartidos en tramos físicos | 281 |
| Tramos físicos (conexiones consecutivas) | 165 |
| Asignaciones de expresos a tramos descartadas por no coincidir con su trazado (`shapes.txt`) | 639 |
| Transbordos a pie entre troncales (< 200 m) | 1: AV. Jiménez Calle 13 – AV. Jiménez Caracas, 164 m |
| Zonas (UTAM = UPZ, con UPR) / zonas con estación a 800 m | 116 / 88 |

Una estación del GTFS no aparece porque ningún viaje troncal de día hábil se detiene en ella (150 en `stops.txt`, 149 en la red).

## Servicios por tramo

La lista `servicios` de cada tramo incluye los servicios que paran en sus dos estaciones y los expresos que lo recorren sin parar. Un expreso solo se asigna a un tramo si su trazado en `shapes.txt` pasa a menos de 60 m de las dos estaciones. Así no se le atribuye un corredor paralelo: por ejemplo, entre AV. 39 y Calle 45 pasan 30 servicios, no 39, porque 9 expresos van por la NQS, a 1,3 km.

## Troncales (código de estación)

La troncal sale del código de estación: el primer dígito en los códigos de 4 cifras y los dos primeros en los de 5 cifras que empiezan por 1. Las extensiones con código 900xx toman la troncal de sus vecinas: Av. Suba Calle 116 y Suba Calle 100 quedan en Suba y Portal Usme en Caracas.

| Troncal | Nombre | Estaciones |
| --- | --- | --- |
| T2 | Autopista Norte | 17 |
| T3 | Suba | 14 |
| T4 | Calle 80 | 13 |
| T5 | Américas | 10 |
| T6 | Calle 26 | 14 |
| T7 | NQS | 30 |
| T8 | Tunal | 3 |
| T9 | Caracas | 27 |
| T10 | Carrera 10 | 11 |
| T12 | Calle 13 | 6 |
| T14 | Eje Ambiental | 4 |

`orden` es el recorrido de cada troncal desde un extremo; en troncales con ramales (Caracas hacia Usme y hacia el Tunal) el ramal se lista después.

## Para revisar con la Persona 4

- **Tramos largos sin estaciones intermedias** (servicios que circulan fuera de un corredor troncal): Héroes – Av. Américas-Av. Boyacá (9,2 km), San Martín – Ciudad Universitaria (5,4 km), Portal Usme – Molinos (2,8 km), Guatoque-Veraguas – Fucha (2,4 km), Zona Industrial – AV. El Dorado (2,3 km) y AV. Jiménez Calle 13 – CAD (2,3 km). Se conservan porque hay servicios que los recorren sin parar.
- **Distancias en línea recta:** subestiman los tramos con curvas; si hace falta, se pueden medir sobre `shapes.txt`.
