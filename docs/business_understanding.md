# Fase 1 (CRISP-DM): Comprensión del Negocio — Accidentalidad Vial Medellín

## 1. Objetivo del análisis

Analizar la siniestralidad vial de Medellín durante el periodo **2019–2021** a partir del registro de víctimas de incidentes viales publicado por MEde (Movilidad Medellín), y estudiar su relación con variables contextuales: el clima diario (precipitación, temperatura, viento) y el calendario de días festivos y puentes de Colombia.

## 2. Preguntas de análisis

1. **Distribución temporal:** ¿Cómo se distribuyen los incidentes y sus víctimas por año, mes, día de la semana y franja horaria en 2019–2021?
2. **Distribución espacial:** ¿Qué comunas y barrios de Medellín concentran más incidentes, víctimas y fallecidos?
3. **Perfil de las víctimas:** ¿Cuál es el perfil por sexo, grupo de edad y condición vial (motociclista, peatón, ciclista, etc.), y cómo varía la severidad (heridos/fallecidos) según la clase de incidente?
4. **Clima:** ¿Se observan diferencias en la siniestralidad entre días con lluvia y días secos?
5. **Calendario:** ¿Difieren los incidentes entre días festivos/puentes y días ordinarios?

## 3. Métricas y definiciones operativas

| Métrica | Definición operativa |
| --- | --- |
| Incidentes | Número de `radicado` distintos (el grano de la fuente es una fila por víctima; varias víctimas comparten incidente) |
| Víctimas | Número de registros de víctima |
| Fallecidos / Heridos | Víctimas según `gravedad_victima` (la fuente solo trae estos dos valores) |
| Letalidad | Fallecidos / total de víctimas |
| Día con lluvia | `rain_mm > 0` de la meteorología diaria (decisión: usar `rain_mm`, no `description`) |
| Día festivo/puente | Cruce por fecha con `festivos_raw` (incluye flag `puente`) |

## 4. Unidad de análisis

* **Incidente** (clave: `radicado`) — para conteos de siniestralidad.
* **Víctima** (fila de la fuente) — para el perfil de personas.
* **Día** — para el cruce con clima y calendario.

## 5. Alcance temporal (decisión documentada)

* Horizonte del análisis: **2019-01-01 a 2021-12-31** (los tres años completos). Si las fuentes contienen otros años, **no se tienen en cuenta**.
* Limitación de la fuente: `victimas_raw` llega hasta el **2021-09-30**.
* Decisión: toda cifra de 2021 se reporta como **año parcial (enero–septiembre)** y debe señalarlo.
* Salvedad: 2020 incluye el periodo de pandemia (restricciones de movilidad); las variaciones 2019–2020–2021 se interpretan con esa salvedad.

## 6. Criterios de éxito

* Cada pregunta de la sección 2 tiene respuesta cuantitativa respaldada por las tablas de la capa Gold.
* Todos los números son reproducibles ejecutando los notebooks en orden (01 → 02 → 03 → 04).
* Toda decisión sobre el estado de las fuentes (exclusiones, normalizaciones, umbrales) queda documentada en este proyecto.

## 7. Supuestos y limitaciones

* No existe variable de exposición (tráfico vehicular, km recorridos): el análisis es **descriptivo**, no de causalidad.
* Los valores `Sin Inf` / `Sin inf` en sexo y comuna se tratan como *desconocido*, separados de los valores válidos.
* Las coordenadas de las víctimas llegan como texto con coma decimal y deben normalizarse en la capa Silver.
* El calendario festivo de 2019 trae 19 fechas (18 en los demás años). **Decisión documentada (Fase 2, 13 Dic):** se excluyen del análisis las 2 fechas no oficiales (`Domingo de Ramos` 2019-04-14 y `Domingo de Resurrección` 2019-04-21); el calendario efectivo de festivos en Silver queda con 17 fechas en 2019. Bronze conserva la fuente tal cual llegó.
