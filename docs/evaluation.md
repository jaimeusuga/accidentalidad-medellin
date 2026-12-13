# Fase 5 (CRISP-DM): Evaluación

**Fecha de ejecución:** 13 de diciembre de 2026
**Notebook:** `notebooks/05_evaluacion`
**Entradas:** `docs/business_understanding.md` (criterios de éxito), `docs/gold_analysis.md` (resultados)

## 1. Objetivo de la etapa

Contrastar los resultados de la capa Gold contra los criterios de éxito definidos en la Fase 1, verificar la integridad de toda la cadena de transformación y documentar limitaciones y lecciones del proceso.

## 2. Verificación de integridad (Bronze → Gold, ruta independiente)

Los agregados de Gold se recalcularon **directamente desde la tabla cruda** `bronze.victimas_raw`, saltando Silver y todos los módulos de transformación. Coincidencia exacta en los 3 años y las 3 métricas:

| Año | Incidentes Bronze/Gold | Víctimas Bronze/Gold | Muertos Bronze/Gold | Veredicto |
| --- | --- | --- | --- | --- |
| 2019 | 25,283 / 25,283 | 31,876 / 31,876 | 247 / 247 | ✅ |
| 2020 | 18,988 / 18,988 | 23,676 / 23,676 | 196 / 196 | ✅ |
| 2021 | 17,443 / 17,443 | 21,727 / 21,727 | 174 / 174 | ✅ |

**Conclusión:** la cadena ingesta → perfilamiento → Silver → Gold no perdió ni duplicó registros. Adicionalmente, en la Fase 4 se validó Gold vs Silver (5/5 checks) y Silver vs Bronze en la Fase 3 (conteos exactos 53 / 1,096 / 77,279 / 61,714).

## 3. Criterios de éxito vs resultado

| Criterio (Fase 1) | Resultado |
| --- | --- |
| Cada pregunta de análisis tiene respuesta cuantitativa respaldada por tablas Gold | **Cumplido** — 5/5 preguntas respondidas con agregados Gold (`docs/gold_analysis.md`) |
| Todos los números son reproducibles ejecutando 01 → 02 → 03 → 04 | **Cumplido** — módulos idempotentes (`mode overwrite`); la verificación de esta fase es re-ejecutable y confirma el resultado |
| Toda decisión sobre el estado de las fuentes queda documentada | **Cumplido** — Fase 1: `business_understanding.md`; Fase 2: celda de hallazgos del notebook 02; Fase 3: `silver_transformation.md`; Fase 4: `gold_analysis.md`; Fase 5: este documento |

## 4. Revisión del proceso (correcciones y lecciones)

| # | Hecho | Lección |
| --- | --- | --- |
| 1 | Día de la semana con convención errónea (1=Domingo) en Silver; corregido a ISO 1=Lunes (`weekday()+1`) | Definir la convención ANTES de derivar columnas; verificar contra calendario real (Año Nuevo, Navidad) |
| 2 | Promedios 2021 subestimados: días oct–dic de meteorología tratados como "cero incidentes" | Distinguir "sin datos" (sin cobertura) de "cero incidentes" (dato real); la base de la tabla de hechos se acota a la cobertura de la fuente |
| 3 | Festivos 2019 con texto irregular y 2 fechas no oficiales | La fuente cruda se preserva en Bronze; las correcciones y exclusiones son decisiones documentadas de Silver |
| 4 | Categorías duplicadas por casing (`Sin inf`/`Sin Inf`, `Acompañante de motocicleta`) | El perfilamiento (Fase 2) detectó esto ANTES de calcular; normalizar en Silver, nunca en el análisis |
| 5 | Coordenadas como texto con coma decimal | Tipado con `try_cast` en Silver; valores no convertibles → NULL |

## 5. Limitaciones del análisis (deben acompañar cualquier conclusión)

1. **2021 es año parcial** (enero–septiembre): toda cifra anual de 2021 y su promedio diario (63.9) reflejan 273 días, no 365.
2. **Sin variable de exposición** (tráfico, km recorridos): el análisis es **descriptivo**, no de causalidad. Que los festivos tengan menos incidentes no significa que "ser festivo" reduzca accidentes — hay menos movilidad.
3. **2020 incluye pandemia**: la caída del 25% respecto a 2019 refleja restricciones de movilidad, no necesariamente mejoras de seguridad vial.
4. **Desconocidos en la fuente:** 5,702 incidentes (9%) sin comuna; 1,791 víctimas (2%) sin sexo; 738 (1%) sin grupo de edad. Se reportan como `Sin Inf`, separados de los valores válidos.
5. **Clima con base desbalanceada:** solo 12 días secos en 1,004; la comparación seco/lluvioso es indicativa, y la de intensidad (ligera/moderada/fuerte) es la más robusta — ninguna muestra efecto claro sobre la siniestralidad.
6. **Festivos de oct–dic 2021 fuera del análisis** (48 de 53): sin datos de incidentes para compararlos.

## 6. Veredicto de la evaluación

La fase de modelado cumple los criterios de éxito. El proyecto pasa a la **Fase 6 (Despliegue)**: README del repositorio con la arquitectura y el flujo reproducible, e informe final con los hallazgos.
