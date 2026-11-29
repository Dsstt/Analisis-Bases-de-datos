# Calculo del índice del déficit de cobertura

## Modelo

### Criterios de medición 

- **Población:** Se utilizan las proyecciones poblacionales establecidas para el año 2023 en la ciudad de Bogotá para estimar la densidad poblacional tanto por UPZ como por UPL.
- **Cobertura:** Se contabilizan la cantidad de troncales que se encuentran a un radio 1000m (distancia caminable) de cada UPZ, así mismo se utiliza esta informacion para calcular la cantidad de estaciones disponibles para la ciudadanía por cada 10.000 habitantes.
- **Tiempo:** Utiliza la informacion recopilada em el archivo `tiempos_upl_transporte_publico.csv` para estimar el tiempo promedio total de viaje por UPL.
- **Demanda:** Se distribuye la cantidad de viajes por UPL proporcionalmente a la densidad poblacional de cada UPZ.

### Calculo del índice de decifit

Para su calculo se tomaron como indicadores principales el numero potencial de usuarios que pueden requerir el servicio por cada UPZ (demanda), el numero de estaciones en una radio caminable al que pueden acceder las personas y la proporción existente entre este numero y las personas (cobertura), tiempo total que utiliza una persona promedio en desplazarse a su destino (Tiempo), a este ultimo se le otorgo la mitad de relevancia que los otros dos indicadores trabajados, puesto que este puede fluctuar en gran medida por que tan alejada o cercana se encuentra esta zona de medición de localidades y UPZ centrales, resultando en la siguiente formula:  


> **Índice de Déficit** = `0.40 × Demanda` + `0.40 × (1 - Cobertura)` + `0.20 × Tiempo`

### Resultados : Top 10 UPZ con mayor déficit de cobertura 

Al ordenar las 112 UPZ de Bogotá de forma descendente según (`indice_deficit`), se identifican las zonas con mayor criticidad en el acceso al sistema troncal. 

| Puesto | Código UPZ | Nombre | UPL | Población 2023 | Viajes TM UPZ | Estaciones (1.000 m) | Estaciones / 10k hab. | Tiempo total (min) | Índice de déficit | Nivel |
| :---: | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **1** | 85 | BOSA CENTRAL | 17 | 237.111 | 178.232,51 | 1 | 0,04 | 90,0 | **0,9311** | Alto |
| **2** | 82 | PATIO BONITO | 14 | 137.776 | 149.911,97 | 3 | 0,22 | 78,0 | **0,8225** | Alto |
| **3** | 84 | BOSA OCCIDENTAL | 16 | 199.365 | 67.370,85 | 1 | 0,05 | 79,5 | **0,6655** | Alto |
| **4** | 71 | TIBABUYES | 10 | 305.907 | 21.924,10 | 0 | 0,00 | 117,7 | **0,6375** | Alto |
| **5** | 67 | LUCERO | 4 | 163.588 | 53.721,30 | 1 | 0,06 | 73,6 | **0,6254** | Alto |
| **6** | 58 | COMUNEROS | 5 | 101.345 | 23.509,57 | 0 | 0,00 | 102,2 | **0,6163** | Alto |
| **7** | 64 | MONTE BLANCO | 2 | 6.575 | 35.923,10 | 0 | 0,00 | 83,0 | **0,6134** | Alto |
| **8** | 80 | CORABASTOS | 14 | 56.102 | 61.043,73 | 4 | 0,71 | 78,0 | **0,6102** | Alto |
| **9** | 51 | LOS LIBERTADORES | 5 | 78.878 | 18.297,77 | 0 | 0,00 | 102,2 | **0,6046** | Alto |
| **10** | 86 | EL PORVENIR | 15 | 143.758 | 32.487,02 | 0 | 0,00 | 80,0 | **0,6009** | Alto |


Para regenerar la tabla completa :

```bash
python integracion/tabla_deficit_acceso.py
```
