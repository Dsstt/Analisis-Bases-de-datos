# Entorno de trabajo

## Instalación (una vez)

1. Instala **Docker Desktop** y **Git**. En Windows, activa WSL 2 cuando Docker lo pida.
2. Instala **Python 3.11 o 3.12**.
3. Clona el repositorio y, dentro de la carpeta:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
pre-commit install
python tareas.py entorno     # crea .env: cambia ahí las contraseñas
python tareas.py up          # levanta PostgreSQL y Neo4j
python tareas.py grafo       # carga la red de ejemplo para comprobar que todo funciona
```

Si `python tareas.py grafo` termina mostrando los conteos y los "debe ser 0" en 0, el entorno está bien.

## Dónde va cada cosa

- Encuesta: copia la carpeta `EODH` de la publicación SIMUR en `data/crudo_eodh/`.
- Red: el GTFS original en `data/red/crudo/`; los CSV limpios de la Persona 4 en `data/red/limpio/`.
- PostgreSQL: `localhost:5432`, usuario y base del `.env`. Neo4j: navegador en http://localhost:7474, usuario `neo4j`.

## Problemas frecuentes

- **El puerto 5432 está ocupado** (ya tienes PostgreSQL instalado): cambia `PG_PORT` en `.env`, por ejemplo a 5433.
- **Neo4j tarda mucho la primera vez**: descarga el plugin Graph Data Science; necesita internet y unos minutos.
- **Neo4j no arranca**: la contraseña debe tener al menos 8 caracteres y no usar `$` ni comillas. Si la cambias después de crear la base, corre `python tareas.py reset`.
- **Docker se queda sin memoria**: Docker Desktop necesita al menos 6 GB asignados (Settings > Resources).
- **`make` no existe en Windows**: usa `python tareas.py <tarea>`, que hace lo mismo.
- **El commit falla con "No subir archivos de data/"**: es el hook protegiendo los microdatos. Quítalo con `git restore --staged <archivo>`.

## Sin Docker

Instala PostgreSQL 16 con PostGIS y Neo4j Desktop 5 con el plugin Graph Data Science, crea la base con los datos del `.env` y corre los `.sql` y `.cypher` a mano en el mismo orden que `tareas.py`.

## En GitHub Codespaces

1. En GitHub: botón verde **Code** → pestaña **Codespaces** → **Create codespace on main**. La primera vez tarda unos minutos: instala Python, Docker y las dependencias, y crea el `.env`.
2. Abre `.env` y cambia las contraseñas. Después, en la terminal: `python tareas.py up` y `python tareas.py grafo`.
3. La encuesta no está en el repositorio: arrastra el zip de la publicación SIMUR al explorador de VS Code y descomprímelo en `data/crudo_eodh/` (por ejemplo con `unzip`). `data/` sigue ignorado, así que no se sube.
4. Para ver Neo4j Browser, abre el puerto 7474 en la pestaña **Puertos**. Funciona mejor desde VS Code de escritorio conectado al Codespace, porque reenvía también el puerto 7687 a `localhost`.

Detén el Codespace cuando no lo uses (se cobra por hora de uso). Si se borra por inactividad, se pierde `data/`: guarda los originales fuera.
