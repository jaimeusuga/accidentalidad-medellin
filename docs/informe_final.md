# Informe Final — Análisis de Accidentalidad Vial en Medellín (2019–2021)

**Metodología:** CRISP-DM · **Arquitectura:** Medallion (Landing → Bronze → Silver → Gold) en Databricks con Unity Catalog · **Autor:** Jaime Usuga · **Fecha:** Diciembre 2026

---

## 1. Resumen ejecutivo

Se construyó de extremo a extremo un pipeline de ingeniería y análisis de datos que integra tres fuentes públicas del registro de siniestralidad vial de Medellín (víctimas de incidentes, meteorología diaria y calendario festivo de Colombia), las depura y modela en capas medallón, y responde cinco preguntas de negocio sobre el periodo 2019–2021. Todo el flujo es reproducible con los notebooks versionados del repositorio, fue verificado con un chequeo independiente Bronze→Gold (coincidencia exacta en los tres años) y sus resultados se publican en un dashboard interactivo de AI/BI.

**Cifras del periodo analizado:** 61,714 incidentes · 77,279 víctimas · 617 fallecidos · letalidad 0.8% · 1,004 días de cobertura real.

---

## 2. Fase 1 — Comprensión del negocio

* **Objetivo:** caracterizar la siniestralidad vial de Medellín (2019–2021) y su relación con clima y calendario festivo, para priorizar intervenciones de seguridad vial.
* **Preguntas de negocio:** (1) evolución y estacionalidad; (2) efecto de festivos y puentes; (3) efecto de la lluvia; (4) vulnerabilidad por actor vial y territorio; (5) perfil de las víctimas.
* **Criterios de éxito definidos desde el inicio:** responder las cinco preguntas con métricas cuantitativas en la capa Gold; pipeline reproducible de punta a punta; decisiones metodológicas documentadas.
* **Regla de alcance (decisión clave):** el análisis se restringe a 2019–2021. Las fuentes contienen años fuera de este horizonte (víctimas desde 2014, meteorología hasta 2024) que se excluyen en Silver.

📄 Detalle: `docs/business_understanding.md`

## 3. Fase 2 — Comprensión de los datos

Tres fuentes, ingeridas al catálogo Bronze preservando los datos tal como llegan (principio Bronze):

| Fuente | Tabla Bronze | Filas | Observaciones de calidad |
| --- | --- | --- | --- |
| Registro de víctimas de incidentes (MEde) | `bronze.victimas_raw` | 235,843 (2014→2021-09) | grano fila = víctima; ~812k líneas basura del export filtradas en ingesta; placeholders `Sin Inf`; coordenadas con coma decimal; gravedad solo Heridos/Muertos |
| Meteorología diaria | `bronze.meteorologia_raw` | 2,158 | diaria; 365/366/365 días por año en horizonte |
| Festivos Colombia | `bronze.festivos_raw` | 55 (2019=19/2020=18/2021=18) | 2019 incluye 2 fechas no oficiales (Domingo de Ramos y de Resurrección); texto irregular → cruce solo por fecha |

Decisiones documentadas: exclusión de las 2 fechas no oficiales (calendario efectivo 53 festivos), tratamiento de placeholders, convención de día ISO.

📄 Detalle: notebook `02_perfilamiento_bronze` + `src/profiling/eda_bronze.py`

## 4. Fase 3 — Preparación de datos (Silver)

Cuatro tablas limpias, tipadas y filtradas al horizonte 2019–2021:

| Tabla | Filas | Reglas principales |
| --- | --- | --- |
| `silver.dim_festivos` | 53 | excluye 2 fechas no oficiales; `dia_semana_num` ISO (1=Lunes) vía `weekday()+1` — `date_format('u')` falla en este runtime |
| `silver.meteorologia_diaria` | 1,096 | `categoria_lluvia` desde mm: sin lluvia / ligera ≤5 / moderada ≤20 / fuerte >20; solo 12 días secos en el periodo |
| `silver.victimas` | 77,279 | 1 fila por víctima; normalización de categorías y placeholders |
| `silver.incidentes` | 61,714 | 1 fila por radicado (grano incidente) con `total_victimas/heridos/fallecidos` y severidad |

📄 Detalle: `docs/silver_transformation.md`

## 5. Fase 4 — Modelado (Gold)

Ocho tablas de agregados: una tabla de hechos diaria y siete resúmenes, uno por pregunta de negocio:

`gold.incidentes_dia` (1,004 días), `resumen_temporal` (33), `resumen_dia_semana` (7), `resumen_hora` (24), `resumen_comuna` (22), `resumen_perfil_victimas` (27), `resumen_clima` (4), `resumen_calendario` (3).

**Decisión metodológica central — cobertura real:** la base de la tabla de hechos es la meteorología (cobertura completa) acotada dinámicamente al máximo `fecha_incidente` (2021-09-30). Los 92 días de oct–dic 2021 son *sin cobertura*, no *cero incidentes*. Antes de esta corrección los promedios de 2021 salían 47.8 en vez de 63.9. Los 5 festivos de oct–dic 2021 quedan fuera del análisis (48 de 53 dentro).

📄 Detalle: `docs/gold_analysis.md`

## 6. Fase 5 — Evaluación

* **Verificación independiente Bronze→Gold** (saltando Silver, recalculando desde `bronze.victimas_raw` con COUNT DISTINCT radicado, COUNT(*) y gravedad='Muertos'): coincidencia exacta 3/3 años en incidentes (25,283 / 18,988 / 17,443), víctimas (31,876 / 23,676 / 21,727) y fallecidos (247 / 196 / 174).
* **Criterios de éxito de la Fase 1:** 3/3 cumplidos.
* **Revisión del proceso:** 5 lecciones (convención de día ISO, cobertura ≠ cero incidentes, preservación de originales en Bronze, normalizar en Silver y no en el análisis, coordenadas con try_cast).

📄 Detalle: `docs/evaluation.md`

## 7. Resultados por pregunta de negocio

**P1 — Evolución y estacionalidad.** Promedio diario de incidentes: 69.3 (2019) → 51.9 (2020, −25%, efecto pandemia) → 63.9 (2021, parcial hasta septiembre). Abril 2020 es el mes mínimo del periodo (641 incidentes). El domingo es el día más seguro (49.2 incidentes/día vs 60.4–65.3 de los demás). Las horas pico son 7:00 (4,133) y 17:00 (4,048), acordes con la movilidad laboral; el mínimo es 3:00 (391).

**P2 — Territorio.** La Candelaria (comuna 10, centro) concentra 9,929 incidentes (16% del total), seguida de Castilla (5,617) y Laureles-Estadio (5,193). El 9% de los incidentes (5,702) no tiene comuna identificada en la fuente (`Sin Inf`).

**P3 — Perfil de víctimas.** Los motociclistas son el 61% de las víctimas (47,119; 77% sumando acompañantes de motocicleta) y, junto con los peatones (9,762; 254 fallecidos), concentran las muertes. Los hombres son el 69% de las víctimas (53,219) y el 83% de los fallecidos (507 de 617). El rango 20–29 años es el más afectado (30,136). La letalidad global es 0.8%, con atropellos (2.2%) casi tres veces más letales que los choques (0.9%).

**P4 — Clima.** Hallazgo contraintuitivo pero verificable: la lluvia apenas cambia la siniestralidad (59.6–63.0 incidentes/día con lluvia vs 59.8 en seco). Limitación: solo 12 días secos en 1,004, por lo que la comparación seco/lluvioso es indicativa; la comparación por intensidad (ligera/moderada/fuerte) es la más robusta y tampoco muestra efecto claro.

**P5 — Calendario festivo.** Los festivos son marcadamente menos siniestros: 39.2 incidentes/día con puente (−37% vs ordinario) y 48.6 sin puente (−22%), frente a 62.5 en días ordinarios. La interpretación es menor movilidad en festivo, no causalidad.

## 8. Fase 6 — Despliegue

* **Dashboard AI/BI publicado** (modo "ejecutar como propietario"): 6 páginas (Resumen + una por pregunta) con filtro global por año, contadores, series mensuales, rankings por comuna, perfil de víctimas y notas metodológicas a la vista. Definición versionada en `dashboards/`.
* **README del repositorio:** descripción, arquitectura, estructura, guía de reproducción y hallazgos.
* **Informe final:** este documento.
* **Repositorio Git:** un commit por fase, una rama por entregable, PRs a `main` en orden (Bronze → Silver → Gold → Evaluación → Dashboard → Despliegue).

## 9. Limitaciones

1. 2021 es año parcial (enero–septiembre): las comparaciones anuales usan promedios diarios sobre días con cobertura.
2. Análisis descriptivo, no causal: las asociaciones (clima, festivos) no prueban causalidad.
3. 2020 está marcado por la pandemia: la caída refleja confinamiento, no mejoras de seguridad vial.
4. `Sin Inf`: 9% de incidentes sin comuna, 2% de víctimas sin sexo, 1% sin edad.
5. Solo 12 días secos en el periodo: la comparación seco/lluvioso es indicativa.
6. Los festivos de oct–dic 2021 quedan fuera del análisis (la fuente de incidentes termina el 2021-09-30).

## 10. Conclusiones y trabajo futuro

El pipeline demuestra un ciclo completo de CRISP-DM sobre datos abiertos reales, con calidad verificada y decisiones documentadas. Los resultados apuntan a dos focos claros de intervención: **protección de motociclistas y peatones** (77% de las víctimas y la mayoría de las muertes) y **gestión de los picos de movilidad laboral** (7:00 y 17:00), en especial en el centro (La Candelaria).

Trabajo futuro sugerido: georreferenciar los incidentes con coordenadas (pendiente de validación de calidad), incorporar años 2022+ cuando la fuente los publique completos, y modelar la relación clima–siniestro con controles por exposición (tráfico) en vez de solo por días.
