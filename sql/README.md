# SQL (Persona 1)

Los archivos `NN_nombre.sql` se corren en orden con `python tareas.py db`. Las pruebas van en `sql/tests/`.
Dentro del contenedor, esta carpeta está en `/sql` y `data/` en `/data` (solo lectura), así que un `COPY` lee por ejemplo desde `/data/crudo_eodh/...`.
