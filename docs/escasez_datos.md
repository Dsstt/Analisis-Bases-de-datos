# Escasez de datos por nivel del estimador

Base: 72.339 viajes dentro de Bogotá que pasan la limpieza, 115 UPZ de origen (UTAM), 33 UPL, 9 grupos de modo, 4 franjas y 7 rangos de distancia.

## Celdas con datos y viajes cubiertos

| Nivel | Definición | Celdas con datos | Celdas ≥ 30 | Viajes en celdas ≥ 20 | ≥ 30 | ≥ 50 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | UPZ-UPZ, modo, franja | 33.052 | 197 | 21 % | 17 % | 13 % |
| 2 | UPL-UPL, modo, franja | 12.694 | 280 | 45 % | 37 % | 29 % |
| 3 | UPL origen, modo, franja, distancia | 5.596 | 538 | 67 % | 57 % | 44 % |
| 4 | modo, franja, distancia | 249 | 198 | 100 % | 99 % | 98 % |
| 5 | modo, distancia | 63 | 59 | 100 % | 100 % | 100 % |

## Nivel con el que se resolvería cada viaje

| Nivel | Mínimo 20 | Mínimo 30 | Mínimo 50 |
| --- | --- | --- | --- |
| 1 | 21 % | 17 % | 13 % |
| 2 | 24 % | 20 % | 16 % |
| 3 | 25 % | 23 % | 18 % |
| 4 | 30 % | 39 % | 50 % |
| 5 | 0 % | 1 % | 2 % |
| sin celda | 0 % | 0 % | 0 % |

## Por modo, con mínimo de 30 viajes

| Modo | Nivel 1 | Nivel 2 | Nivel 3 | Nivel 4 | Nivel 5 | Sin celda |
| --- | --- | --- | --- | --- | --- | --- |
| automovil | 2 % | 27 % | 27 % | 44 % | 0 % | 0 % |
| bicicleta | 0 % | 7 % | 3 % | 89 % | 1 % | 0 % |
| bus_zonal_sitp | 0 % | 15 % | 45 % | 39 % | 0 % | 0 % |
| caminata | 50 % | 32 % | 10 % | 8 % | 0 % | 0 % |
| moto | 0 % | 0 % | 8 % | 91 % | 1 % | 0 % |
| otro_tp | 0 % | 0 % | 0 % | 68 % | 30 % | 2 % |
| otros | 0 % | 3 % | 0 % | 89 % | 8 % | 0 % |
| taxi_plataformas | 0 % | 7 % | 12 % | 79 % | 1 % | 1 % |
| tm_troncal | 0 % | 11 % | 49 % | 39 % | 0 % | 0 % |

## Conclusión

Con mínimo de 30 viajes, el 17,1 % de los viajes se resuelve en el nivel 1 y el 60,0 % en los niveles 1 a 3. Se cumple la condición del plan (al menos la mitad en los niveles 1 a 3): el estimador jerárquico sigue como principal.

El conteo usa todos los viajes; en la validación cruzada cada celda tiene un 20 % menos de datos, así que el reparto real será algo peor.