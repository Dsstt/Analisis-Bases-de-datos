# SQL (Persona 1)

Carga la Encuesta de Movilidad 2023 en PostgreSQL + PostGIS y la limpia con las mismas reglas que `analisis/01_preparar_viajes.py`.

## Cómo correrlo

```bash
python tareas.py up        # levanta PostgreSQL
python tareas.py db        # prepara las ZAT y corre 01, 02 y 03 en orden
python tareas.py dbtest    # comprueba los conteos (debe decir OK)
```

Necesita la carpeta `EODH` de la encuesta en `data/crudo_eodh/`. Dentro del contenedor, `data/` está en `/data` (solo lectura) y esta carpeta en `/sql`.

## Archivos

| Archivo | Qué hace |
| --- | --- |
| `preparar_zat.py` | Convierte el shapefile de ZAT en `data/limpio/zat_geom.csv` (WKT en EPSG:3116). Lo corre `tareas.py db` |
| `01_crear_esquema.sql` | Crea los esquemas `crudo` (todo texto) y `limpio` (catálogos, hogares, personas, viajes) |
| `02_cargar_crudo.sql` | Copia el CSV de viajes y la geometría de las ZAT a `crudo`, y registra la carga |
| `03_limpieza.sql` | Llena `limpio`: zonas con geometría, hogares, personas y viajes con `franja`, `distancia_km`, `rango_dist`, `fold` y `excluido_motivo` |
| `tests/01_conteos.sql` | 100.174 viajes, 76.170 en Bogotá, 72.339 incluidos, cinco pliegues |
| `00_inventario_viajes.py` | Inventario del Excel `Data/Crudo/viajes.xlsx` (se corre a mano) |

El resultado coincide viaje por viaje con `data/limpio/viajes_bogota.csv` de `analisis/`: mismo pliegue, grupo de modo, franja, rango de distancia, zona y motivo de exclusión.
