# Zonificación y tiempo de espera

- La encuesta usa **ZAT** (1156 con viajes de origen), **UTAM** y **UPL**; no trae UPZ como variable.
- El shapefile de UTAM tiene 142 unidades, 116 en Bogotá. En Bogotá el código de UTAM coincide con el número de UPZ (UTAM35 = Ciudad Jardín, UTAM100 = Galerías, UTAM101 = Teusaquillo), así que **UTAM se usa como UPZ** sin tabla de solape.
- Cada ZAT pertenece a una sola UTAM (0 ZAT con más de una). UTAM de Bogotá con más de una UPL: 0.
- Pendiente: cruzar el shapefile de UTAM con la capa oficial de UPZ para confirmar las UTAM que agrupan o parten UPZ.

## Tiempo de espera

La encuesta sí registra espera, acceso y egreso. Se reporta por viaje (`t_espera_min`) y por etapa. Los objetivos 2 y 3 quedan confirmados sin reformulación.

| Grupo de modo | Viajes con origen en Bogotá | Con espera | Con acceso |
| --- | --- | --- | --- |
| caminata | 27.690 | 0 % | 0 % |
| bus_zonal_sitp | 13.058 | 100 % | 100 % |
| tm_troncal | 11.696 | 100 % | 100 % |
| automovil | 10.193 | 5 % | 89 % |
| moto | 4.943 | 1 % | 76 % |
| bicicleta | 4.213 | 1 % | 67 % |
| taxi_plataformas | 3.683 | 100 % | 92 % |
| otros | 2.171 | 92 % | 87 % |
| otro_tp | 1.385 | 100 % | 97 % |

## Modo principal

La encuesta ya trae modo principal. En los 9.492 viajes de varias etapas, la regla de jerarquía del plan coincide con el modo de la encuesta en el 99,7 % de los casos, así que se usa el de la encuesta (alternativa prevista en la tabla de decisiones).