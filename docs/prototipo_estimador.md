# Prototipo del estimador: validación cruzada de 5 pliegues

Base: 72.339 viajes limpios dentro de Bogotá. Pliegues por hogar. Mínimo del jerárquico: 30 viajes.

Modelos: **línea base** (mediana por modo y franja); **jerárquico** (cinco niveles del plan); **regresión** (log de la duración sobre log de la distancia, modo, franja y efectos fijos de UPL de origen y destino, con una pendiente de distancia por modo; el intervalo sale de los percentiles 10 y 90 de los residuos de cada modo).

## Resultado general

| Modelo | Error absoluto medio (min) | Error absoluto mediano (min) | Cobertura P10-P90 | Ancho mediano del intervalo (min) |
| --- | --- | --- | --- | --- |
| jerarquico | 19,2 | 12,0 | 80,3 % | 54,2 |
| linea_base | 22,0 | 15,0 | 82,1 % | 71,0 |
| regresion | 19,2 | 11,9 | 79,9 % | 58,1 |

## Error absoluto mediano por modo (minutos)

| Modo | Línea base | Jerárquico | Regresión | Cobertura jerárquico | Cobertura regresión |
| --- | --- | --- | --- | --- | --- |
| automovil | 20,0 | 15,0 | 13,6 | 79 % | 80 % |
| bicicleta | 15,0 | 10,0 | 10,6 | 83 % | 80 % |
| bus_zonal_sitp | 23,0 | 20,0 | 19,6 | 79 % | 80 % |
| caminata | 8,0 | 7,0 | 7,1 | 82 % | 80 % |
| moto | 20,0 | 14,0 | 13,2 | 82 % | 80 % |
| otro_tp | 20,0 | 18,0 | 17,8 | 77 % | 79 % |
| otros | 17,0 | 15,5 | 16,2 | 81 % | 80 % |
| taxi_plataformas | 15,0 | 11,0 | 12,0 | 80 % | 80 % |
| tm_troncal | 25,0 | 20,0 | 20,7 | 79 % | 80 % |

## Jerárquico por nivel usado

| Nivel | Viajes de prueba | Error absoluto mediano (min) | Cobertura |
| --- | --- | --- | --- |
| 1 | 10.627 | 5,0 | 81,4 % |
| 2 | 12.576 | 10,0 | 80,1 % |
| 3 | 15.419 | 15,0 | 78,9 % |
| 4 | 32.631 | 15,0 | 81,0 % |
| 5 | 1.022 | 20,0 | 77,2 % |

## Lectura

- Jerárquico y regresión empatan en la práctica (error absoluto mediano 12,0 y 11,9 minutos): el jerárquico sigue como principal, como dice el plan, y la regresión queda como comparación.
- Ambos mejoran la línea base en unos 3 minutos de error mediano.
- Cobertura: jerárquico 80,3 %, regresión 79,9 % (meta 80 % ± 10).
- El 75 % de las duraciones declaradas es múltiplo de 5 minutos; ese redondeo pone un piso al error que ningún modelo puede bajar.
- Es un prototipo para decidir rápido: la Persona 3 debe revisarlo, agregar pruebas unitarias y repetirlo con mínimos de 20 y 50.