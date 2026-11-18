# Resumen del avance con la Encuesta de Movilidad 2023

Las cuatro dudas que bloqueaban el inicio quedan resueltas con los datos: hay tiempo de espera, la UTAM sirve como UPZ, el estimador jerárquico tiene datos suficientes y el prototipo ya cumple la meta de cobertura.

## Hallazgos que cambian el plan

| Tema | Hallazgo | Decisión propuesta para `docs/decisiones.md` |
| --- | --- | --- |
| Tiempo de espera | La encuesta trae `t_espera_min`, `t_acceso_min` y `t_egreso_min` por viaje y por etapa; el 100 % de los viajes en TransMilenio y SITP tiene espera. | Los objetivos 2 y 3 se mantienen sin reformular. |
| Zonificación | La encuesta usa ZAT (1.156 con viajes), UTAM y UPL; no trae UPZ. En Bogotá el código de UTAM es el número de UPZ (UTAM35 = Ciudad Jardín) y cada ZAT cae en una sola UTAM. Dentro de Bogotá también hay unidades rurales (UPR). | La UTAM se usa como UPZ. La equivalencia ZAT-UTAM-UPL ya está en `tablas/equivalencia_zat_utam_upl.csv`; a la Persona 4 solo le queda confirmar con la capa oficial de UPZ las UTAM que no coincidan. |
| Tipo de día | El diccionario indica que todos los viajes son del día hábil anterior. | No hace falta filtrar por tipo de día. |
| Modo principal | La encuesta trae modo principal; en los 9.492 viajes de varias etapas coincide en el 99,7 % con la regla de jerarquía del plan. | Se usa el modo de la encuesta. El catálogo está en `tablas/catalogo_modos.csv`; Bus Dual quedó con TransMilenio troncal. |
| Estación de TransMilenio | Las etapas registran el modo pero no la estación ni el portal. | Se elimina la vista por estación de la Persona 1; el cruce con la red se hace solo por UPZ. |
| Limpieza | Quedan 72.339 de 76.170 viajes dentro de Bogotá (95 %). El 12,7 % de las caminatas declara una duración imposible para su par de ZAT, incluso con la distancia mínima entre polígonos. | La regla de velocidad usa la distancia mínima entre polígonos; esas caminatas se excluyen y se declaran como limitación. |
| Escasez de datos | Con mínimo de 30 viajes, el 17 % de los viajes se resuelve en el nivel 1 y el 60 % en los niveles 1 a 3. En TransMilenio y SITP el nivel 1 casi nunca alcanza. | Se mantiene la jerarquía de cinco niveles y el mínimo de 30. |
| Prototipo | Error absoluto mediano: 12,0 min (jerárquico), 11,9 (regresión), 15,0 (línea base). Cobertura P10-P90: 80,3 % y 79,9 %. | El jerárquico sigue como principal; no hace falta recalibrar el intervalo. |
| Pliegues | `hashtext` de PostgreSQL no es reproducible desde Python. | `fold` = md5('em2023' + key_hg), primeros 8 dígitos hexadecimales, mod 5. La fórmula SQL equivalente está en `analisis/comun.py`. |

## Qué le toca ahora a cada persona

- **Persona 1:** pasar la limpieza y las variables de `01_preparar_viajes.py` a SQL (`crudo` → `limpio`), comprobando que los conteos coincidan con `docs/calidad_datos.md`.
- **Persona 2:** el paquete no incluye datos de la red troncal; sigue pendiente la descarga del GTFS o de las capas de TransMilenio con la Persona 4.
- **Persona 3:** revisar `03_prototipo_estimador.py`, convertirlo en la función `estimar()` con pruebas unitarias y correr la sensibilidad con mínimos de 20 y 50.
- **Persona 4:** confirmar la equivalencia UTAM-UPZ con la capa oficial y usar `tablas/tiempos_upl_transporte_publico.csv` como primer insumo del componente (b) del indicador.
