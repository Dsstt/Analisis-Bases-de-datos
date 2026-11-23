# Guía de Uso: Comando de Consulta de Tiempos de Viaje

El módulo `estimacion.consulta` proporciona una interfaz de línea de comandos (CLI) para estimar la duración mediana ($P_{50}$) y el intervalo de variabilidad ($P_{10} - P_{90}$) de trayectos dentro de Bogotá, a partir de la Encuesta de Movilidad (EODH 2023).

---

## 1. Sintaxis General

Para ejecutar el comando desde PowerShell o la terminal en la raíz del repositorio:

```powershell
.\.venv\Scripts\python.exe -m estimacion.consulta <origen> <destino> <modo> <franja> [opciones]
```

---

## 2. Parámetros Posicionales

| Parámetro | Descripción | Valores permitidos / Ejemplos |
| :--- | :--- | :--- |
| `origen` | Código UTAM/UPZ o UPR de origen. El sistema tolera variaciones de capitalización y ceros a la izquierda. | `UTAM35`, `utam035`, `UPR1`, `upr001` |
| `destino` | Código UTAM/UPZ o UPR de destino. | `UTAM98`, `UTAM10`, `UPR2` |
| `modo` | Modo principal de transporte consultado, o el comodín `todos` para evaluar todas las alternativas. | `tm_troncal`, `bus_zonal_sitp`, `otro_tp`, `automovil`, `taxi_plataformas`, `moto`, `bicicleta`, `caminata`, `otros`, `todos` |
| `franja` | Período horario en el que se realiza el viaje. | `pico_manana`, `valle`, `pico_tarde`, `noche` |

---

## 3. Opciones y Flags

| Opción / Flag | Parámetro adicional | Valor por defecto | Descripción |
| :--- | :--- | :--- | :--- |
| `--comparar-modos` | Ninguno | `False` | Evalúa todos los modos de transporte disponibles para el origen, destino y franja indicados, despliega una tabla comparativa ordenada por duración y recomienda la alternativa más corta. |
| `--minimo` | `ENTERO` | `30` | Mínimo de observaciones ($n$) requeridas en una celda para considerar válida una estimación en la cascada jerárquica. |
| `--rango-dist` | `TEXTO` | Calculado automáticamente | Fuerza o especifica la banda de distancia del trayecto en kilómetros (`0-1`, `1-2`, `2-4`, `4-7`, `7-12`, `12-20`, `20+`). |
| `--datos` | `RUTA` | `data/limpio/viajes_bogota.csv` | Ruta personalizada hacia el archivo CSV de datos limpios. |
| `--json` | Ninguno | `False` | Retorna los resultados formateados en un objeto JSON estructurado (ideal para integración con scripts externos). |
| `--help` | Ninguno | N/A | Muestra la ayuda interactiva del comando en consola. |

---

## 4. Ejemplos de Uso

### 4.1. Consulta estándar de un trayecto
Estima la duración para un desplazamiento en TransMilenio troncal entre Ciudad Jardín (`UTAM35`) y Chapinero (`UTAM98`) en la hora pico de la mañana:

```powershell
.\.venv\Scripts\python.exe -m estimacion.consulta UTAM35 UTAM98 tm_troncal pico_manana
```

**Salida en consola:**
```text
Consulta: UTAM35 -> UTAM98 | Modo: tm_troncal | Franja: pico_manana
Mediana estimada (P50): 42,5 min
Intervalo (P10 - P90):  31,0 - 58,2 min
Viajes en la celda (n): 142 (mínimo exigido: 30)
Nivel utilizado:        Nivel 1 (UTAM origen, UTAM destino, modo, franja)
```

---

### 4.2. Comparación entre modos de transporte
Evalúa el comportamiento de un viaje en automóvil y lo compara contra todos los demás modos disponibles para esa misma ruta:

```powershell
.\.venv\Scripts\python.exe -m estimacion.consulta UTAM35 UTAM98 automovil pico_manana --comparar-modos
```

**Salida en consola:**
```text
Consulta: UTAM35 -> UTAM98 | Modo: automovil | Franja: pico_manana
Mediana estimada (P50): 38,0 min
Intervalo (P10 - P90):  25,0 - 52,0 min
Viajes en la celda (n): 85 (mínimo exigido: 30)
Nivel utilizado:        Nivel 1 (UTAM origen, UTAM destino, modo, franja)

Comparación entre modos disponibles (ordenados por mediana P50):
Modo                P50 (min)    P10 - P90 (min)   Viajes  Nivel
----------------------------------------------------------------
moto                     26,0        18,0 - 35,0       48      1
automovil *              38,0        25,0 - 52,0       85      1
tm_troncal               42,5        31,0 - 58,2      142      1
bus_zonal_sitp           54,0        40,0 - 72,0      110      1

Recomendación más corta: moto (mediana 26,0 min; intervalo 18,0 - 35,0 min).
Ahorro estimado frente a automovil: 12,0 min.
```

---

### 4.3. Búsqueda directa de la opción más rápida (`todos`)
Si no tienes un modo inicial preferido, usa `todos` como argumento de modo:

```powershell
.\.venv\Scripts\python.exe -m estimacion.consulta UPR1 UTAM35 todos valle --minimo 20
```

---

### 4.4. Exportación del resultado a JSON
Obtén la estructura de datos directamente para consumo programático:

```powershell
.\.venv\Scripts\python.exe -m estimacion.consulta UTAM35 UTAM98 tm_troncal pico_manana --json
```

**Salida JSON:**
```json
{
  "origen": "UTAM35",
  "destino": "UTAM98",
  "modo": "tm_troncal",
  "franja": "pico_manana",
  "minimo": 30,
  "p50": 42.5,
  "p10": 31.0,
  "p90": 58.2,
  "n": 142,
  "nivel": 1
}
```

---

## 5. Estructura Jerárquica del Estimador

Cuando la celda específica no cuenta con el tamaño mínimo de muestra exigido (`--minimo`), el comando desciende progresivamente por 5 niveles de agregación:

1. **Nivel 1 (UTAM):** Celda exacta $UTAM_{origen} \times UTAM_{destino} \times Modo \times Franja$.
2. **Nivel 2 (UPL):** Celda agregada $UPL_{origen} \times UPL_{destino} \times Modo \times Franja$.
3. **Nivel 3 (UPL + Distancia):** $UPL_{origen} \times Modo \times Franja \times RangoDistancia$.
4. **Nivel 4 (Modo + Franja + Distancia):** $Modo \times Franja \times RangoDistancia$.
5. **Nivel 5 (Modo + Distancia):** $Modo \times RangoDistancia$.

---

## 6. Códigos de Salida (Exit Codes)

* **`0`**: Ejecución exitosa y estimación obtenida correctamente.
* **`1`**: Error de entrada, parámetros inválidos o archivo de datos limpios no encontrado.
* **`2`**: Ninguna celda alcanzó la muestra mínima especificada (`--minimo`).