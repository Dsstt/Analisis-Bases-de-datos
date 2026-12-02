# Revisión general (2 de diciembre de 2026): cómo aplicarla

Este paquete trae la versión final de todo lo revisado hoy: índice de déficit (Persona 4), estimador (Persona 3) y red troncal (Persona 2). Reemplaza a `persona4_deficit_corregido.zip` y `persona3_estimador_corregido.zip`.

## Qué cambia respecto a los zips anteriores

| Archivo | Cambio |
| --- | --- |
| `grafo/gtfs_a_csv.py` | La "troncal 1" mezclaba tres corredores: ahora son T10 Carrera 10, T12 Calle 13 y T14 Eje Ambiental. Av. Suba Calle 116 y Suba Calle 100 pasan de Caracas a Suba. Quedan 11 troncales; estaciones, tramos y servicios no cambian |
| `estimacion/distancias_utam.py` y `estimador.py` | La distancia de un par se calcula con los viajes de ida y de vuelta juntos: antes 336 pares (2,5 %) tenían un rango distinto en cada sentido (UPR2–Danubio daba 24 km de ida y 3 km de vuelta) |
| `estimacion/consulta.py` | Una zona que no existe (UTAM999) da un error claro en vez de "ninguna celda alcanzó el mínimo" |
| `integracion/` | Se corrige la nota sobre la numeración oficial de UPL (la fuente la confirma la Persona 4) |
| `analisis/01_preparar_viajes.py` | Quita un import que no se usaba |

## Pasos

1. Fusiona en GitHub el pull request `p4/deficit-corregido`. Si no aplicaste el zip de la Persona 3, no hace falta: este paquete ya lo incluye.

2. Crea la rama desde `main` actualizado:
   ```bash
   cd /workspaces/Analisis-Bases-de-datos
   git checkout main
   git pull
   git checkout -b p2/revision-general
   ```
   Si ya tenías la rama `p3/estimador-corregido` sin fusionar, cámbiate a ella (`git checkout p3/estimador-corregido`) y aplica el paquete ahí.

3. Arrastra `revision_general.zip` y `red_limpio_2023_v3.zip` a la raíz del repositorio y descomprímelos:
   ```bash
   unzip -o revision_general.zip
   mkdir -p data/red/limpio
   unzip -o red_limpio_2023_v3.zip -d data/red/limpio
   rm revision_general.zip red_limpio_2023_v3.zip
   ```

4. Comprueba que todo corre:
   ```bash
   python -m pytest -q tests
   python grafo/validar_csv.py data/red/limpio
   python integracion/tabla_deficit_acceso.py
   python -m estimacion.consulta UTAM35 UTAM99 tm_troncal pico_manana
   python -m estimacion.consulta UTAM85 UTAM99 todos pico_manana
   ```
   Debe salir: 10 pruebas aprobadas; los CSV de la red válidos; 112 UPZ con Tibabuyes primero en el índice; 60 min (39 viajes, nivel 2) en la primera consulta; y en la segunda, caminata "sin estimación" y moto como recomendación.

5. Recarga el grafo en Neo4j. Hay que borrarlo antes, porque cambiaron las troncales y la carga con `MERGE` dejaría la troncal vieja y tramos duplicados:
   ```bash
   python tareas.py up
   docker compose exec neo4j cypher-shell -u neo4j -p "cambia-esta-clave" "MATCH (n) DETACH DELETE n;"
   python tareas.py grafo red
   ```
   Usa tu contraseña del `.env` si la cambiaste. Al final deben salir 149 estaciones, 11 troncales, 116 UPZ y todos los "debe ser 0" en 0. PostgreSQL no se toca.

6. Agrega a `docs/decisiones.md` (si ya tenías la fila "Troncal de cada estación" del 19 de noviembre, reemplázala por la primera):
   ```
   | 2026-12-02 | Troncal de cada estación | Primer dígito del código (dos primeros en 10xxx, 12xxx y 14xxx: Carrera 10, Calle 13 y Eje Ambiental); las extensiones 900xx toman la troncal de sus vecinas. 11 troncales. | La "troncal 1" mezclaba tres corredores y dos estaciones de Suba quedaban en la Caracas. | Persona 2 |
   | 2026-12-02 | Mínimo del estimador | 30 viajes por celda, con respaldo de 10 marcado como "confianza baja". | Con 10 la cobertura baja a 76 %; con el respaldo solo el 3,2 % de las consultas queda sin respuesta (tablas/sensibilidad_minimo.csv). | Persona 3 y 2 |
   | 2026-12-02 | Distancia de un par de UPZ | Mediana de la distancia de los viajes del par en ambos sentidos; sin viajes, distancia entre centroides (tablas/distancia_utam.csv). | Permite estimar cualquier par y da el mismo rango en los dos sentidos. | Persona 2 |
   ```

7. Sube y abre el pull request con las Personas 3 y 4 como revisoras:
   ```bash
   git add -A
   git status
   git commit -m "Revisión: troncales separadas, distancias simétricas, estimador con respaldo e índice de déficit"
   git push -u origin p2/revision-general
   ```
   En `git status` no debe aparecer nada de `data/`.
