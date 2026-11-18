# Calidad de datos: viajes con origen y destino en Bogotá

Viajes dentro de Bogotá: 76.170 de 100.174. Incluidos en el estimador: 72.339 (95,0 %).

Reglas: duración entre 1 y 240 minutos, y velocidad menor a 8 km/h a pie, 35 km/h en bicicleta y 90 km/h en el resto. La velocidad se calcula con la distancia mínima entre los polígonos de las dos ZAT, una cota inferior de la distancia real: con la distancia entre centroides se marcaba el 19 % de las caminatas, casi todas entre ZAT vecinas.

La variable `distancia_km` del modelo sí usa la distancia entre centroides; en viajes dentro de una misma ZAT, 0,905 veces el radio equivalente (la distancia media entre dos puntos al azar de un círculo).

| Modo | Viajes | duracion_mayor_240 | sin_hora | velocidad_implausible |
| --- | --- | --- | --- | --- |
| automovil | 9.649 | 0,0 % | 0,0 % | 0,5 % |
| bicicleta | 4.070 | 0,0 % | 0,0 % | 2,5 % |
| bus_zonal_sitp | 12.921 | 0,0 % | 0,0 % | 0,4 % |
| caminata | 27.542 | 0,0 % | 0,0 % | 12,7 % |
| moto | 4.569 | 0,0 % | 0,0 % | 0,8 % |
| otro_tp | 845 | 0,0 % | 0,1 % | 0,4 % |
| otros | 2.040 | 0,0 % | 0,0 % | 0,4 % |
| taxi_plataformas | 3.642 | 0,0 % | 0,0 % | 0,3 % |
| tm_troncal | 10.892 | 0,0 % | 0,0 % | 0,6 % |

Modos con más del 5 % excluido: caminata.

Revisión de la caminata (la regla del plan pide revisar si se excluye más del 5 %): como la regla usa la distancia mínima entre polígonos, no es un efecto del umbral. Son viajes cuyo par de ZAT es incompatible con la duración declarada en el mejor caso (por ejemplo, 9 km en 7 minutos), así que se excluyen y se declara como limitación de la encuesta.