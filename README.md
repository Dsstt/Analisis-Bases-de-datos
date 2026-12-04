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

| Carpeta | Contenido | 
| --- | --- | --- |
| `data/` | Datos crudos y limpios. **Nunca se sube** (está en `.gitignore` y lo bloquea el pre-commit). 
| `sql/` | Esquema, carga, limpieza y vistas en PostgreSQL. 
| `grafo/` | Esquema, carga y análisis de la red troncal en Neo4j. 
| `estimacion/` | Estimador, validación y comando de consulta. 
| `integracion/` | Tabla integrada por UPZ e indicador de déficit. 
| `analisis/` | Avance inicial con la encuesta: inventario, limpieza, escasez de datos y prototipo del estimador. 
| `tablas/` | Resultados agregados que sí se suben (sin celdas de menos de 10 viajes). 
| `docs/` | Decisiones, fuentes, entorno, calidad de datos y hallazgos 
| `informe/` | Informe final y figuras generadas por scripts. 

## Importante

1. Los microdatos y el `.env` nunca se suben.
2. El informe se encuentra en la carpeta informe/readme.md

