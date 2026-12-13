# Fase 3 (CRISP-DM): Preparación de los Datos — Capa Silver

**Fecha de ejecución:** 13 de diciembre de 2026
**Notebook orquestador:** `notebooks/03_transformacion_silver`
**Módulos:** `src/silver/transform_festivos.py`, `src/silver/transform_meteorologia.py`, `src/silver/transform_accidentalidad.py`
**Antecedente:** reglas definidas en la Fase 2 (perfilamiento en `notebooks/02_perfilamiento_bronze`, celda de hallazgos) y en `docs/business_understanding.md`.

## 1. Objetivo de la etapa

Curar las tres fuentes crudas de Bronze y materializar tablas analíticamente confiables en `accidentalidad_vial.silver`, aplicando todas las reglas de negocio decididas tras el perfilamiento, para dejar los datos listos para la capa Gold (fase de modelado).

## 2. Flujo de transformación

| Fuente (Bronze) | Tabla destino (Silver) | Registros materializados |
| --- | --- | --- |
| `bronze.festivos_raw` (55) | `silver.dim_festivos` | **53** |
| `bronze.meteorologia_raw` (2,158) | `silver.meteorologia_diaria` | **1,096** (un día por fila) |
| `bronze.victimas_raw` (235,843) | `silver.victimas` | **77,279** (un registro por víctima) |
| `bronze.victimas_raw` (235,843) | `silver.incidentes` | **61,714** (un registro por `radicado`) |

Todas las tablas incluyen la columna de auditoría `_silver_processed_at` (timestamp de procesamiento).

## 3. Reglas de negocio aplicadas (trazabilidad de cada decisión)

### 3.1 `dim_festivos`

| # | Regla | Origen de la decisión |
| --- | --- | --- |
| 1 | Filtrar al horizonte 2019–2021 | Regla de alcance del proyecto |
| 2 | Excluir las 2 fechas no oficiales: `2019-04-14` (Domingo de Ramos) y `2019-04-21` (Domingo de Resurrección) | Decisión del usuario (Fase 2): no son festivos oficiales de Colombia |
| 3 | Descartar `nombre` y `dia_semana` originales | Textos truncados/erróneos en 2019 (`San Jos`, `jueve`, `doming0`) |
| 4 | Recalcular día de la semana desde la fecha | Garantiza calidad derivada, no heredada de la fuente |
| 5 | `es_puente` como booleano normalizado (`si` → true) | Tipado limpio para el análisis |

Estructura resultante: `fecha_festivo` (DATE), `anio` (INT), `es_puente` (BOOLEAN), `dia_semana_num` (INT, ISO), `es_festivo` (BOOLEAN).

### 3.2 `meteorologia_diaria`

| # | Regla | Origen de la decisión |
| --- | --- |
| 1 | Filtrar 2019–2021 (1,096 días: 365+366+365) | Regla de alcance; cobertura verificada completa |
| 2 | Tipar variables a DOUBLE (temperaturas, lluvia, viento) | Estandarización de tipos |
| 3 | Clasificar lluvia desde `rain_mm`, no desde `description` | `description` con etiquetas casi duplicadas (hallazgo Fase 2) |
| 4 | Umbrales: 0 = Sin lluvia; ≤5 mm = Lluvia ligera; ≤20 mm = Moderada; >20 = Fuerte | Definición operativa de esta etapa, documentada aquí |

Estructura resultante: `fecha`, `anio`, `temp_max_c`, `temp_min_c`, `lluvia_mm`, `viento_kmh`, `es_dia_lluvioso`, `categoria_lluvia`, `ciudad`.

### 3.3 `victimas` e `incidentes`

| # | Regla | Origen de la decisión |
| --- | --- |
| 1 | Filtrar 2019–2021 (la fuente llega de 2014) | Regla de alcance |
| 2 | Coordenadas de texto con coma decimal (`6,26691466`) → DOUBLE, con `try_cast` | Hallazgo Fase 2; valores no convertibles (`Sin Inf`) → NULL |
| 3 | Unificar placeholders: `Sin inf` → `Sin Inf` (sexo, condición, comuna, barrio, grupo_edad) | Duplicados por casing hallados en Fase 2 |
| 4 | Unificar `Acompañante de motocicleta` → `Acompañante de Motocicleta` | Categoría duplicada por casing (28,902 vs 7,257) |
| 5 | `edad` e `hora` con `try_cast` a numérico | Tipado seguro |
| 6 | Nulos residuales de `barrio` → `Sin Inf` | Consolidación de desconocidos |
| 7 | **Separación de granos:** `victimas` (una fila por víctima) e `incidentes` (una fila por `radicado`, agregando `total_victimas`, `total_heridos`, `total_fallecidos` y `severidad_incidente`) | Grano mixto de la fuente (hallazgo Fase 2) |

## 4. Correcciones realizadas durante la etapa

**Corrección del día de la semana (13 Dic):** la primera implementación usaba `F.dayofweek` de Spark, que devuelve **1=Domingo**, mientras el proyecto define el día como ISO (**1=Lunes**). Se detectó en revisión (un martes aparecía con valor 3, no 2). Al corregir, el patrón `date_format('u')` resultó no soportado por el runtime (`DATETIME_PATTERN_RECOGNITION`), por lo que la solución definitiva fue **`weekday() + 1`** (weekday devuelve 0=Lunes). La tabla se re-materializó y se verificó contra el calendario real: Año Nuevo 2019 (martes) = 2 ✅, Viernes Santo = 5 ✅, Independencia (sábado) = 6 ✅, Navidad (miércoles) = 3 ✅. Coherencia adicional: 30 de 53 festivos caen en lunes, consistente con la “ley Emiliani” colombiana.

## 5. Validaciones ejecutadas (post-transformación)

Ejecutadas en la celda de validación del notebook 03:

1. **Conteos materializados = esperados:** 53 / 1,096 / 77,279 / 61,714 — coinciden exactamente con los conteos verificados en Bronze para 2019–2021.
2. **Fechas excluidas ausentes:** 0 filas para 2019-04-14 y 2019-04-21 en `dim_festivos`.
3. **Distribución de categorías de lluvia** por año: `Sin lluvia` es minoritaria (12 días en 3 años), consistente con el régimen de precipitación de Medellín.
4. **Normalización de categorías** verificada en `victimas` (`condicion`, `sexo`) tras la ejecución de la orquestación.

## 6. Reproducibilidad

Orden de ejecución del proyecto: `01_ingesta_bronze` → `02_perfilamiento_bronze` → **`03_transformacion_silver`** → (siguiente: 04 Gold). Las transformaciones son idempotentes (`mode("overwrite")`), por lo que re-ejecutar la celda de orquestación regenera las 4 tablas Silver con los mismos resultados.

## 7. Pendiente (transición a Fase 4 — Gold)

Construir los agregados que responden las 5 preguntas de `docs/business_understanding.md`, uniendo incidentes con clima y calendario por fecha.
