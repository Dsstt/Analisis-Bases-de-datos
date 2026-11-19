# Sistema de estimación de tiempos de viaje en Bogotá

Estima cuánto dura un viaje entre dos UPZ de Bogotá según el modo y la franja horaria, con un intervalo de confianza,
a partir de la Encuesta de Movilidad 2023. Analiza la red troncal de TransMilenio como grafo para encontrar cuellos de botella
y construye un indicador de déficit de acceso troncal por UPZ.

## Empezar

```bash
pip install -r requirements.txt
pre-commit install
python tareas.py entorno    # crea .env (cambia las contraseñas)
python tareas.py up         # PostgreSQL + PostGIS y Neo4j + GDS en Docker
python tareas.py grafo      # carga la red de ejemplo y verifica
```

En docs/entorno.md se encuentra mas información

## Estructura

| Carpeta | Contenido | Responsable |
| --- | --- | --- |
| `data/` | Datos crudos y limpios. **Nunca se sube** (está en `.gitignore` y lo bloquea el pre-commit). | Todos |
| `sql/` | Esquema, carga, limpieza y vistas en PostgreSQL. | Persona 1 |
| `grafo/` | Esquema, carga y análisis de la red troncal en Neo4j. | Persona 2 |
| `estimacion/` | Estimador, validación y comando de consulta. | Persona 3 |
| `integracion/` | Tabla integrada por UPZ e indicador de déficit. | Persona 4 |
| `analisis/` | Avance inicial con la encuesta: inventario, limpieza, escasez de datos y prototipo del estimador. | Equipo |
| `tablas/` | Resultados agregados que sí se suben (sin celdas de menos de 10 viajes). | Equipo |
| `docs/` | Decisiones, fuentes, entorno, calidad de datos y hallazgos | Equipo |
| `informe/` | Informe final y figuras generadas por scripts. | Persona 4 |

## Importante

1. Los microdatos y el `.env` nunca se suben.
2. Cada cambio al plan se anota en [`docs/decisiones.md`](docs/decisiones.md).

