# Registro de decisiones

Toda decisión que cambie el plan se anota aquí con fecha, autor y motivo. La tabla de decisiones completa está en el plan de trabajo revisado.

| Fecha | Tema | Decisión | Motivo | Autor |
| --- | --- | --- | --- | --- |
| 2026-11-16 | Alcance de la red | Solo red troncal de TransMilenio en su estado de 2023, a partir del GTFS de 2023. Fuera: SITP zonal, alimentadores, TransMiCable y Bus Dual. | Alcance del plan; no mezclar la oferta actual (Av. 68) con la demanda de 2023. Bus Dual solo recorre la troncal en parte. | Persona 2 |
| 2026-11-16 | Transbordos | Un transbordo es un cambio de servicio del GTFS; `CONECTA` guarda la lista de servicios. | Muchos servicios recorren varias troncales sin que el usuario cambie de bus. | Persona 2 |
| 2026-11-16 | Unidad espacial | La UTAM de la encuesta se usa como UPZ (en Bogotá su código es el número de UPZ). La equivalencia ZAT-UTAM-UPL está en `tablas/equivalencia_zat_utam_upl.csv`. | La encuesta no trae UPZ; cada ZAT cae en una sola UTAM. Falta confirmar con la capa oficial de UPZ (Persona 4). | Equipo |
| 2026-11-16 | Tiempo de espera | Los objetivos 2 y 3 se mantienen: la encuesta trae espera, acceso y egreso por viaje y por etapa. | Ver `docs/zonificacion.md`. | Equipo |
| 2026-11-16 | Modo principal | Se usa el de la encuesta; coincide en 99,7 % con la regla del plan en viajes de varias etapas. | Ver `docs/zonificacion.md`. | Equipo |
| 2026-11-16 | Vista por estación | Se elimina: la encuesta no registra la estación de TransMilenio. | Ver `docs/inventario_encuesta.md`. | Equipo |
| 2026-11-16 | Limpieza | La regla de velocidad usa la distancia mínima entre polígonos de ZAT; quedan 72.339 viajes dentro de Bogotá. | Ver `docs/calidad_datos.md`. | Equipo |
| 2026-11-16 | Estimador | Jerárquico de cinco niveles con mínimo de 30 viajes como principal; regresión como comparación. | 60 % de los viajes se resuelve en los niveles 1 a 3 y ambos modelos empatan (ver `docs/prototipo_estimador.md`). | Equipo |
| 2026-11-16 | Pliegues | `fold` = md5('em2023' + key_hg), primeros 8 hexadecimales, mod 5. | `hashtext` de PostgreSQL no es reproducible desde Python. | Equipo |
| 2026-11-16 | Carpetas | Nombres de carpetas en minúscula (`data/`, `docs/`, `sql/`). | Linux y Docker distinguen mayúsculas; los scripts usan minúsculas. | Persona 2 |
| 2026-12-02 | Índice de déficit | Componentes: población (0,40), estaciones a 800 m (0,40) y tiempo en TransMilenio en pico de la mañana por UPL (0,20), con normalización mínimo-máximo. Reemplaza los tres componentes del plan. | Propuesta de la Persona 4, corregida en revisión. | Persona 4 y 2 |
| 2026-12-02 | UPL en cruces con la encuesta | Se usa la numeración de UPL de la encuesta; la oficial del POT queda solo para mostrar. | Son numeraciones distintas (Bosa = 17 oficial, 23 en la encuesta). | Persona 2 |
