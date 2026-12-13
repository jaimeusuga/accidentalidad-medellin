# Fase 4 (CRISP-DM): Modelado — Capa Gold

**Fecha de ejecución:** 13 de diciembre de 2026
**Notebook orquestador:** `notebooks/04_analisis_gold`
**Módulo:** `src/gold/agregados_gold.py`
**Antecedentes:** reglas de negocio documentadas en `docs/business_understanding.md` (Fase 1) y `docs/silver_transformation.md` (Fase 3).

## 1. Objetivo de la etapa

Construir la capa analítica de la arquitectura Medallón: una **tabla de hechos diaria** que une accidentalidad, clima y calendario por fecha, y un agregado por cada una de las **5 preguntas del negocio**.

## 2. Flujo de transformación

```
silver.incidentes + silver.meteorologia_diaria + silver.dim_festivos
      → gold.incidentes_dia (1 fila por día de cobertura)
      → 7 agregados (uno por pregunta del negocio)
```

| Tabla Gold | Registros | Contesta |
| --- | --- | --- |
| `gold.incidentes_dia` | **1,004** | Base de hechos diaria (tabla de hechos) |
| `gold.resumen_temporal` | 33 | P1: por año-mes |
| `gold.resumen_dia_semana` | 7 | P1: por día de la semana ISO |
| `gold.resumen_hora` | 24 | P1: por hora del día |
| `gold.resumen_comuna` | 22 | P2: por comuna |
| `gold.resumen_perfil_victimas` | 27 | P3: sexo, edad, condición, gravedad, clase (formato largo) |
| `gold.resumen_clima` | 4 | P4: por categoría de lluvia |
| `gold.resumen_calendario` | 3 | P5: festivo/puente vs ordinario |

## 3. Decisiones metodológicas de la etapa

| # | Decisión | Justificación |
| --- | --- | --- |
| 1 | La tabla de hechos usa la **meteorología como base del LEFT JOIN** | Los días sin incidentes deben existir como ceros reales para que los promedios diarios (P4, P5) sean correctos |
| 2 | **Cobertura acotada a 2019-01-01 → 2021-09-30 (1,004 días)**, tomada dinámicamente de `MAX(fecha_incidente)` | Los 92 días de meteorología posteriores al último incidente son días **sin cobertura**, no días sin incidentes; incluirlos subestimaba los promedios de 2021 (47.8 vs 63.9 incidentes/día). Corregido en la primera ejecución |
| 3 | Festivos fuera de cobertura excluidos del análisis (48 de 53) | Los 5 festivos de oct-dic 2021 no tienen datos de accidentalidad para comparar |
| 4 | Día de la semana con convención **ISO (1=Lunes)** | Consistencia con `silver.dim_festivos` (misma corrección de la Fase 3) |
| 5 | Promedios diarios calculados **sobre días, no sobre incidentes** | Cada categoría (día, lluvia, festivo) tiene distinto número de días; el promedio diario es la métrica comparable |

## 4. Validaciones ejecutadas (todas pasadas: 5/5)

1. Días en `incidentes_dia` = 1,004 (cobertura real verificada con MIN/MAX de Silver).
2. Suma de incidentes Gold = Silver: **61,714**.
3. Suma de víctimas Gold = Silver: **77,279**.
4. Suma de fallecidos Gold = Silver: **617**.
5. Festivos dentro de la cobertura = **48** (de 53 en `dim_festivos`).

## 5. Hallazgos — respuestas a las 5 preguntas

### P1. Distribución temporal (2019–2021)

| Año | Días | Incidentes | Víctimas | Fallecidos | Promedio diario |
| --- | --- | --- | --- | --- | --- |
| 2019 | 365 | 25,283 | 31,876 | 247 | **69.3** |
| 2020 | 366 | 18,988 | 23,676 | 196 | **51.9** (−25%, pandemia) |
| 2021* | 273 | 17,443 | 21,727 | 174 | **63.9** (recuperación) |

\* Parcial (enero–septiembre).

* Mes más crítico: **abril 2020 = 641 incidentes**, mínimo del periodo (confinamiento estricto).
* **El domingo es el día más seguro: 49.2 incidentes/día** frente a 60.4–65.3 del resto de la semana.
* Horas pico: **7:00 (4,133) y 17:00 (4,048)**; mínimo a las 3:00 (391). Patrón consistente con la entrada y salida laboral.

### P2. Distribución espacial

* **La Candelaria (comuna 10, centro) concentra 9,929 incidentes (16% del total)**; siguen Castilla (5,617) y Laureles Estadio (5,193).
* Limitación: 5,702 incidentes (9%) sin comuna identificada (`Sin Inf`).

### P3. Perfil de las víctimas

* **Motociclistas: 47,119 víctimas (61% del total)**; sumando acompañantes de moto (12,322), las dos ruedas explican el 77% de las víctimas.
* Sexo: **M 53,219 (69%) vs F 22,269 (29%)**; fallecidos M 507 vs F 104.
* Edad: el grupo más afectado es **20–29 años (30,136)**; el riesgo de muerte crece con la edad (80+ = 37 muertos de 392 víctimas).
* Letalidad global: **617 / 77,279 = 0.8%**; atropellos son la clase más letal en proporción (2.2% vs 0.9% de los choques).

### P4. Clima

| Categoría | Días | Incidentes | Promedio diario |
| --- | --- | --- | --- |
| Sin lluvia | 12 | 718 | 59.8 |
| Lluvia ligera | 167 | 10,500 | 62.9 |
| Lluvia moderada | 390 | 24,574 | 63.0 |
| Lluvia fuerte | 435 | 25,922 | 59.6 |

* Hallazgo contraintuitivo pero verificable: **la lluvia apenas cambia la siniestralidad** (59.6–63.0 en días lluviosos vs 59.8 secos).
* Limitación: solo 12 días secos en 1,004; la comparación por intensidad es más robusta y tampoco muestra efecto claro.

### P5. Calendario

| Tipo de día | Días | Incidentes | Promedio diario | Vs. ordinario |
| --- | --- | --- | --- | --- |
| Festivo con puente | 34 | 1,334 | **39.2** | −37% |
| Festivo sin puente | 14 | 680 | **48.6** | −22% |
| Ordinario | 956 | 59,700 | **62.5** | — |

* **Los festivos son marcadamente menos siniestros** que los días ordinarios; el efecto es mayor en festivos con puente.

## 6. Reproducibilidad

Orden de ejecución: `01_ingesta_bronze` → `02_perfilamiento_bronze` → `03_transformacion_silver` → **`04_analisis_gold`**. El módulo es idempotente (`mode("overwrite")`); la celda de materialización regenera las 8 tablas y la celda final re-valida los totales contra Silver.

## 7. Pendiente (Fases 5 y 6)

* **Fase 5 (Evaluación):** contrastar estos hallazgos con los criterios de éxito de `business_understanding.md` y documentar limitaciones.
* **Fase 6 (Despliegue):** README del repositorio e informe final.
