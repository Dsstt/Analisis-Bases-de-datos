# Estimación de tiempos de viaje (Persona 3)

Estima la duración de un viaje entre dos UPZ de Bogotá (mediana P50 e intervalo P10-P90) según el modo y la franja, con la Encuesta de Movilidad 2023. Antes de usarlo hay que tener `data/limpio/viajes_bogota.csv` (`python analisis/01_preparar_viajes.py`).

| Archivo | Qué hace |
| --- | --- |
| `estimador.py` | Estimador jerárquico de 5 niveles: clase `EstimadorJerarquico` y función `estimar()` |
| `regresion.py` | Regresión de comparación (log de la duración) y línea base |
| `validacion.py` | Validación cruzada de 5 pliegues por hogar; escribe `tablas/resultados_validacion.csv`, `error_por_upz.csv` y `validacion_jerarquico_por_nivel.csv` |
| `sensibilidad.py` | Repite la validación con mínimos de 10, 20, 30 y 50 viajes; escribe `tablas/sensibilidad_minimo.csv` |
| `distancias_utam.py` | Rango de distancia de los 13.456 pares de UTAM: mediana de los viajes del par (en ambos sentidos) o, si no hay viajes, distancia entre centroides. Escribe `tablas/distancia_utam.csv` |
| `consulta.py` | Comando de consulta |
| `eda.ipynb` | Análisis exploratorio |

Todos se corren desde la raíz del repositorio como módulos: `python -m estimacion.validacion`, `python -m estimacion.consulta ...`. Las pruebas están en `tests/test_estimador.py` (`python tareas.py test`).

## Comando de consulta

```bash
python -m estimacion.consulta <origen> <destino> <modo> <franja> [opciones]
```

| Parámetro | Valores |
| --- | --- |
| `origen`, `destino` | Código de UTAM (= UPZ) o UPR: `UTAM35`, `utam035`, `UPR1`. Acepta minúsculas y ceros a la izquierda |
| `modo` | `tm_troncal`, `bus_zonal_sitp`, `otro_tp`, `automovil`, `taxi_plataformas`, `moto`, `bicicleta`, `caminata`, `otros`, o `todos` para comparar |
| `franja` | `pico_manana`, `valle`, `pico_tarde`, `noche` |

| Opción | Por defecto | Qué hace |
| --- | --- | --- |
| `--comparar-modos` | No | Compara con los demás modos y muestra el más corto. Deja fuera `otros` (escolar, empresa, camión) y los resultados poco creíbles (por ejemplo, caminar 15 km en 30 min) |
| `--minimo N` | 30 | Mínimo de viajes por celda. 30 es el valor validado (ver abajo). Si ninguna celda llega, se usa la mejor con al menos 10 viajes y se marca "confianza baja" |
| `--rango-dist` | Automático | Fuerza el rango de distancia (`0-1` ... `20+`). Normalmente no hace falta: sale de `tablas/distancia_utam.csv` para cualquier par |
| `--datos RUTA` | `data/limpio/viajes_bogota.csv` | Otro archivo de viajes limpios |
| `--json` | No | Resultado en JSON |

Códigos de salida: `0` con estimación; `1` si falta el archivo de datos o la zona no existe; `2` si ninguna celda llega a 10 viajes o los argumentos no son válidos.

## Ejemplos (salidas reales)

TransMilenio de Ciudad Jardín (UTAM35) a Chapinero (UTAM99) en el pico de la mañana:

```bash
python -m estimacion.consulta UTAM35 UTAM99 tm_troncal pico_manana
```

```text
Consulta: UTAM35 -> UTAM99 | Modo: tm_troncal | Franja: pico_manana
Mediana estimada (P50): 60,0 min
Intervalo (P10 - P90):  32,4 - 90,6 min
Viajes en la celda (n): 39 (mínimo exigido: 30)
Nivel utilizado:        Nivel 2 (UPL origen, UPL destino, modo, franja)
```

El mismo viaje comparado con los otros modos:

```bash
python -m estimacion.consulta UTAM35 UTAM99 tm_troncal pico_manana --comparar-modos
```

```text
Consulta: UTAM35 -> UTAM99 | Modo: tm_troncal | Franja: pico_manana
Mediana estimada (P50): 60,0 min
Intervalo (P10 - P90):  32,4 - 90,6 min
Viajes en la celda (n): 39 (mínimo exigido: 30)
Nivel utilizado:        Nivel 2 (UPL origen, UPL destino, modo, franja)

Comparación entre modos disponibles (por mediana P50; los de confianza baja al final):
Modo                       P50 (min)    P10 - P90 (min)   Viajes  Nivel
-----------------------------------------------------------------------
moto                            35,0        20,0 - 61,6      345      4
bicicleta                       40,0        20,4 - 70,0      285      4
taxi_plataformas                44,0        20,0 - 68,0      229      4
automovil                       45,0        20,0 - 80,0      695      4
otro_tp                         57,0        25,0 - 94,0       56      4
tm_troncal *                    60,0        32,4 - 90,6       39      2
bus_zonal_sitp                  60,0       40,0 - 100,0       31      3
caminata                        60,0       22,8 - 120,3       88      4
Ojo: los modos se estimaron con niveles distintos; un nivel más alto es menos específico del par.

Recomendación más corta: moto (mediana 35,0 min; intervalo 20,0 - 61,6 min).
Ahorro estimado frente a tm_troncal: 25,0 min.
```

Sin modo preferido, de Bosa Central (UTAM85) a Chapinero. La caminata queda fuera porque su celda daría 30 minutos para 12-20 km:

```bash
python -m estimacion.consulta UTAM85 UTAM99 todos pico_manana
```

```text
Consulta: UTAM85 -> UTAM99 | Modo: todos | Franja: pico_manana

Comparación entre modos disponibles (por mediana P50; los de confianza baja al final):
Modo                       P50 (min)    P10 - P90 (min)   Viajes  Nivel
-----------------------------------------------------------------------
moto                            60,0       35,0 - 105,0      290      4
bicicleta                       60,0       30,0 - 120,0       74      4
otro_tp                         63,0       22,4 - 128,0       63      5
automovil                       65,0       35,0 - 120,0      288      4
taxi_plataformas                65,0       30,0 - 122,8       64      4
tm_troncal                      90,0       60,0 - 120,0       33      3
bus_zonal_sitp                  90,0       54,7 - 150,0      638      4
Modos sin estimación (menos de 10 viajes o resultado poco creíble): caminata
Ojo: los modos se estimaron con niveles distintos; un nivel más alto es menos específico del par.

Recomendación más corta: moto (mediana 60,0 min; intervalo 35,0 - 105,0 min).
```

Cuando ninguna celda llega a 30 viajes, responde con la mejor que tenga al menos 10 y lo avisa (Bosa Central a la UPR Zona Norte en taxi, de noche):

```bash
python -m estimacion.consulta UTAM85 UPR1 taxi_plataformas noche
```

```text
Consulta: UTAM85 -> UPR1 | Modo: taxi_plataformas | Franja: noche
Mediana estimada (P50): 90,0 min
Intervalo (P10 - P90):  48,0 - 123,0 min
Viajes en la celda (n): 25 (mínimo exigido: 30)
Nivel utilizado:        Nivel 5 (Modo, rango de distancia)
Confianza baja: ninguna celda llegó a 30 viajes; se usó una de 25.
```

En JSON (incluye el campo `confianza`):

```json
{
  "origen": "UTAM35",
  "destino": "UTAM99",
  "modo": "tm_troncal",
  "franja": "pico_manana",
  "minimo": 30,
  "p50": 60.0,
  "p10": 32.4,
  "p90": 90.60000000000001,
  "n": 39,
  "nivel": 2,
  "confianza": "normal"
}
```

## Cómo funciona

El estimador usa el primer nivel cuya celda tenga al menos `--minimo` viajes:

1. UTAM de origen, UTAM de destino, modo y franja.
2. UPL de origen, UPL de destino, modo y franja.
3. UPL de origen, modo, franja y rango de distancia.
4. Modo, franja y rango de distancia.
5. Modo y rango de distancia.

## Por qué el mínimo es 30

Validación cruzada de 5 pliegues por hogar (`python -m estimacion.sensibilidad`):

| Mínimo | Error absoluto mediano (min) | Cobertura P10-P90 | Viajes resueltos en niveles 1-3 |
| --- | --- | --- | --- |
| 10 | 12,0 | 76,2 % | 78,3 % |
| 20 | 12,0 | 79,2 % | 63,4 % |
| 30 (por defecto) | 12,0 | 80,4 % | 53,4 % |
| 50 | 12,0 | 81,4 % | 41,0 % |

Bajar el mínimo usa más detalle espacial pero no reduce el error mediano, y la cobertura se aleja de la meta de 80 %. Con 30 se cumple la regla del plan (al menos la mitad de los viajes en los niveles 1 a 3).

Para no quedarse sin respuesta cuando hay pocos viajes, el estimador tiene un **respaldo**: si ningún nivel llega a 30, usa el primero con al menos 10 viajes y marca la estimación con confianza baja. En una muestra de 3.000 consultas al azar (pares de UPZ, modos y franjas), así quedan sin respuesta el 3,2 % (casi todas de más de 20 km en bicicleta, taxi o a pie) y el 4,0 % sale con confianza baja. Antes de las correcciones quedaba sin respuesta entre el 27 % (mínimo 10) y el 29 % (mínimo 30): la causa no era el mínimo, sino que no se conocía el rango de distancia de los pares que la encuesta no observó.
