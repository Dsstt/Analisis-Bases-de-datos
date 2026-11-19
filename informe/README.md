# Sistema de análisis y estimación de tiempos de viaje para el transporte urbano de Bogotá

**Integrantes**
* Sara Sofia Rivera Sanabria
* Pedro Jose Ocampo Rodriguez
* Inka Michelle Hernandez Vasquez
* David Santiago Sanchez Torres

---

## Introducción
Bogotá cuenta con diversas fuentes de información relacionadas con la movilidad urbana. Entre ellas se encuentra la Encuesta de Movilidad 2023 de la Secretaría Distrital de Movilidad, que contiene información sobre personas, hogares, vehículos, viajes y etapas de desplazamiento, además de información de zonificación. Esta fuente permite analizar viajes reales realizados por sus habitantes

Este proyecto propone integrar esta información en la construcción de una base de datos relacional con los registros históricos, complementados con un modelo de base de datos gráfica en Neo4j que represente la red de estaciones y rutas como un grafo[cite: 10]. Esta doble representación permite, por un lado, realizar consultas SQL y un análisis estadístico sobre los tiempos de espera, y por otro, aplicar algoritmos de teoría de grafos para identificar estaciones críticas, rutas óptimas y patrones de conectividad

## Pregunta de Investigación
¿Cómo utilizar información histórica de movilidad de Bogotá para estimar el tiempo de viaje entre diferentes zonas de origen y destino, considerando el medio de transporte, las características del viaje y la disponibilidad de rutas?

## Objetivo general
Diseñar e implementar una base de datos relacional y gráfica integrada de movilidad de Bogotá que permita analizar los patrones de desplazamiento y estimar la duración de viajes entre zonas de origen y destino, utilizando información de la Encuesta de Movilidad 2023 y datos abiertos sobre la infraestructura y operación del transporte público.

## Objetivos específicos
* Extraer y depurar la información de viajes y etapas de la Encuesta de Movilidad 2023.
* Analizar los tiempos de espera y la conectividad del sistema Transmilenio entre estaciones, troncales y UPL.
* Aplicar consultas SQL y técnicas de preprocesamiento para limpiar y agregar los datos de tiempos de espera por franja horaria, estación y UPZ.
* Modelar la red de estaciones y rutas del sistema como una base de datos gráfica en Neo4j, representando estaciones como nodos/conexiones y rutas como relaciones, para calcular métricas de centralidad y detectar cuellos de botella.
* Estimar el tiempo esperado de viaje y proporcionar un intervalo o rango de duración basado en viajes observados con características similares.
* El resultado busca aportar una herramienta analítica que evidencie las zonas de la ciudad con mayor déficit de servicio.


## Datos, zonificación y procesamiento SQL

## Modelado de red y análisis de conectividad en grafo

## Estimación estadística de tiempos de viaje

## Integración: Indicador de déficit de accesibilidad por UPZ

## Conclusiones y recomendaciones

---

Cada sección la escribe quien hizo ese frente. Las figuras de `figuras/` se generan con scripts (Persona 1); ninguna cifra se escribe a mano.
