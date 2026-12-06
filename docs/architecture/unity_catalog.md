# Diseño de Unity Catalog

## 1. Propósito

Definir la organización lógica y las convenciones de administración de los datos del proyecto de análisis de accidentalidad vial en Medellín, utilizando Unity Catalog como mecanismo de gobierno y organización de los recursos de datos en Databricks.

## 2. Catálogo del proyecto

| Propiedad | Definición |
|---|---|
| Nombre | `accidentalidad_medellin` |
| Tipo | Unity Catalog Catalog |
| Propósito | Centralizar los recursos de datos del proyecto |
| Plataforma | Databricks |
| Dominio | Accidentalidad vial de Medellín |

## 3. Organización lógica

El catálogo será el contenedor principal de los esquemas y objetos asociados al proyecto.

La organización prevista contempla:

- Esquemas para separar los datos según su etapa de procesamiento.
- Volúmenes para almacenar archivos originales de las fuentes.
- Tablas Delta para conservar y consultar los datos procesados.

## 4. Convenciones de nomenclatura

Se utilizará nomenclatura en minúsculas, sin espacios ni caracteres especiales, empleando guion bajo (`_`) como separador de palabras.

## 5. Principios de diseño

- Separación lógica de los recursos del proyecto.
- Trazabilidad de las modificaciones de infraestructura.
- Conservación de los archivos originales.
- Organización de los datos según la arquitectura Medallón.
- Administración de permisos mediante Unity Catalog.
- Definiciones SQL versionadas en el repositorio Git.

## 6. Estado de implementación

El catálogo `accidentalidad_medellin` está definido como recurso previsto. Su creación y configuración se realizarán mediante scripts SQL versionados en `sql/ddl/`.