# Modelo relacional (EODH 2023, módulo de viajes)

El archivo de la encuesta es una sola tabla que mezcla hogar, persona y viaje. El modelo la guarda tal cual en el esquema `crudo` y la separa en tablas con restricciones en el esquema `limpio`. Se crea con `sql/01_crear_esquema.sql`.

## Flujo

```mermaid
flowchart LR
    A[viajes.xlsx / viajes.csv] -->|carga sin cambios| B[crudo.viajes<br/>47 columnas]
    B -->|limpieza y separación| C[limpio.zona]
    B --> D[limpio.hogares]
    B --> E[limpio.personas]
    B --> F[limpio.viajes]
    G[limpio.modo y modo_grupo] --> F
    H[limpio.franja] --> F
```

## Diagrama entidad-relación (esquema `limpio`)

```mermaid
erDiagram
    ZONA ||--o{ HOGARES : "ubica"
    ZONA ||--o{ VIAJES : "origen"
    ZONA ||--o{ VIAJES : "destino"
    HOGARES ||--|{ PERSONAS : "reside"
    PERSONAS ||--|{ VIAJES : "realiza"
    MODO ||--o{ VIAJES : "se usa en"
    MODO_GRUPO ||--|{ MODO : "agrupa"
    FRANJA ||--o{ VIAJES : "clasifica"

    ZONA {
        text zat PK
        text utam
        text upl
        text localidad
        text municipio
    }
    HOGARES {
        int cod_hg PK
        text zat_hg FK
        text estrato
    }
    PERSONAS {
        int cod_pers PK
        int cod_hg FK
        smallint edad
        text sexo
        text nivel_educativo
        text ocupacion_principal
    }
    VIAJES {
        int cod_vj PK
        int cod_pers FK
        smallint orden_vj
        text zat_ori FK
        text zat_des FK
        float hora_inicio_h
        float hora_fin_h
        smallint franja_id FK
        numeric duracion_min
        smallint t_acceso_min
        smallint t_espera_min
        smallint t_egreso_min
        smallint modo_id FK
        text motivo_viaje
        smallint etapas
        numeric fexp_vj
        numeric distancia_km
        text excluido_motivo
    }
    MODO {
        smallint modo_id PK
        text nombre_detalle
        text modo_agrupado_encuesta
        smallint modo_grupo_id FK
    }
    MODO_GRUPO {
        smallint modo_grupo_id PK
        text nombre
        boolean es_transporte_publico
    }
    FRANJA {
        smallint franja_id PK
        text nombre
        smallint hora_desde
        smallint hora_hasta
    }
```

Una persona o un hogar solo aparece si hizo al menos un viaje, porque el módulo contiene únicamente viajes.

## Qué guarda cada tabla

| Tabla | Filas esperadas | Contenido |
| --- | --- | --- |
| `crudo.viajes` | 100.174 | Copia fiel del archivo, sin restricciones |
| `crudo.control_carga` | una por carga | Archivo, fecha, filas esperadas y cargadas, suma de verificación |
| `limpio.zona` | 1.162 | ZAT con su UTAM, UPL, localidad y municipio |
| `limpio.hogares` | 21.508 | Hogar, su ZAT y estrato |
| `limpio.personas` | 48.539 | Persona, su hogar, edad, sexo, nivel educativo y ocupación |
| `limpio.viajes` | 100.174 | Viajes con zonas, hora, franja, duración, tiempos de acceso, espera y egreso, modo, factor de expansión |
| `limpio.modo` | 33 | Los modos detallados de la encuesta, con su grupo |
| `limpio.modo_grupo` | 9 | Grupos de modo del proyecto (TransMilenio, SITP y bus zonal, etc.) |
| `limpio.franja` | 4 | Pico de la mañana 05–08, valle 09–15, pico de la tarde 16–19, noche y madrugada 20–04 |

## Restricciones de `limpio.viajes`

- `duracion_min` es obligatoria y mayor que 0.
- `t_acceso_min`, `t_espera_min` y `t_egreso_min` no pueden ser negativos.
- Las horas están entre 0 y 24 (sin incluir 24), `etapas` es al menos 1 y `fexp_vj` es mayor que 0.
- Cada viaje debe tener una persona, dos zonas, un modo y una franja que existan en sus tablas.
- Una misma persona no puede tener dos viajes con el mismo `orden_vj`.

## Decisiones de diseño

- **Zonas en un catálogo.** En los viajes, cada ZAT determina siempre su UTAM, UPL, localidad y municipio (1.162 zonas, sin excepciones). Se guardan una vez en `zona` y los viajes solo apuntan al ZAT de origen y de destino. Los códigos son texto. El valor `No aplica` de la fuente pasa a `NULL`.
- **UPL del hogar fuera de `limpio`.** `cod_upl_hg` usa una numeración distinta a la de `upl_ori` y `upl_des` (para un mismo ZAT casi nunca coinciden). El hogar se ubica por su ZAT y la UPL se toma siempre de `zona`.
- **Columnas que se omiten en `limpio`.** Género, orientación sexual, identidad étnica y madre cabeza de familia (el proyecto no los usa), las llaves `key_*` (equivalen 1 a 1 a `cod_*`) y otras variables que el proyecto no necesita. Siguen disponibles en `crudo`.
- **Modos.** Cada uno de los 33 modos detallados pertenece a un solo grupo de la encuesta, por eso es un catálogo. El grupo del proyecto se define en `modo.modo_grupo_id`: para mover un modo de grupo basta con editar esa columna.
- **Franja calculada, no escrita a mano.** `limpio.franja_de_hora(hora)` lee la tabla de franjas, así la definición vive en un solo lugar.
- **Exclusiones sin borrar.** `excluido_motivo` vacío significa que el viaje se usa en el estimador. Los viajes dudosos se marcan, no se eliminan.

## Para el script de limpieza (siguiente tarea)

Hallazgos al probar el esquema con los 100.174 viajes reales:

1. **`orden_vj` incorrecto en 2 viajes** (`cod_vj` 465 y 93549): la persona queda con dos viajes de orden 1. El orden correcto está en la llave (`journey[2]`). Al limpiar, se toma `orden_vj` de `key_viaje`.
2. **Etiquetas con espacios.** Casi todos los modos y varios motivos traen un espacio al inicio. Hay que aplicar `trim()` antes de buscar en el catálogo de modos.
3. **Decimales sucios.** `duracion_min` trae valores como 79,99999999999993. Al pasar a `numeric(6,2)` se redondean solos. Dos duraciones sí tienen fracción real (57,47 y 62,12).
4. **Por decidir:** 2.807 viajes tienen acceso + espera + egreso mayor que la duración total, y 27 duran más de 240 minutos. Las reglas de exclusión de la tabla de decisiones del plan se aplican en el script de limpieza.
