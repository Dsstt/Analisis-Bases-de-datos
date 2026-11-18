# Atajos para quien tenga make (macOS/Linux). En Windows usa directamente: python tareas.py <tarea>
PY ?= python
.PHONY: entorno up down reset db grafo grafo-red avance test
entorno: ; $(PY) tareas.py entorno
up: ; $(PY) tareas.py up
down: ; $(PY) tareas.py down
reset: ; $(PY) tareas.py reset
db: ; $(PY) tareas.py db
grafo: ; $(PY) tareas.py grafo
grafo-red: ; $(PY) tareas.py grafo red
avance: ; $(PY) tareas.py avance
test: ; $(PY) tareas.py test
