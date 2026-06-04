# Optimización Lineal: Asignación Logística de Flotas

Proyecto desarrollado en pareja para la asignatura de Heurística y Optimización (3º curso del Grado en Ingeniería Informática en la UC3M).

El objetivo de este proyecto es resolver un problema complejo de logística para una compañía nacional de autobuses. Ante incidencias o averías al inicio del servicio, el sistema debe asignar de forma óptima los autobuses a los talleres disponibles cumpliendo estrictas restricciones de capacidad y disponibilidad.

## Modelado Matemático
El problema se ha modelado utilizando el lenguaje de modelado algebraico **GNU MathProg** y se resuelve mediante el solver **GLPK**. Se han desarrollado dos modelos de complejidad incremental:

1. **Minimización de Impacto Operativo (`parte-2-1.mod`):** Modelo de optimización que minimiza la distancia total recorrida por los autobuses hacia los talleres, ponderando el coste por kilómetro vacío y maximizando el beneficio por pasajero. Se aplican restricciones binarias para asegurar que ningún taller reciba más de un autobús por franja horaria.
2. **Maximización de Satisfacción de Pasajeros (`parte-2-2.mod`):** Un modelo avanzado que introduce la variable de coincidencia. Su función objetivo minimiza la pérdida de clientes comunes (pasajeros que viajan juntos) asegurando que los autobuses que comparten rutas sean asignados a la misma franja horaria en talleres distintos.

## Arquitectura y Automatización
Para integrar el solver matemático en un flujo de trabajo de software estándar, se han desarrollado *scripts* envolventes (wrappers) en **Python** (`gen-1.py`, `gen-2.py`). 

Estos scripts se encargan de:
* Parsear dinámicamente los archivos de entrada (topología de red, distancias, capacidades).
* Generar automáticamente los ficheros de datos (`.dat`) en el formato requerido por GLPK.
* Invocar al solver matemático en un subproceso seguro aislando el entorno de ejecución.
* Procesar la salida estándar del solver mediante expresiones regulares (Regex) para extraer el valor de la función objetivo y las variables de decisión, devolviendo resultados limpios al usuario.

## Despliegue y Ejecución
Para ejecutar el sistema de optimización, es necesario tener instalado Python 3 y el solver GLPK en el sistema.

Ejecución de la automatización desde terminal:
```bash
python3 gen-1.py <fichero-entrada.in> <fichero-salida.dat>
python3 gen-2.py <fichero-entrada.in> <fichero-salida.dat>
```

## Documentación Técnica
Para profundizar en el modelado algebraico lineal, la justificación de las restricciones y el análisis detallado de la complejidad y verificación de las soluciones de optimización, puedes consultar la [Memoria Técnica de la Práctica 1](./memoria.pdf).
