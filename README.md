# Accidentalidad Vial en Medellín (2019–2021) — Data Engineering Pipeline

Pipeline de ingeniería de datos construido en **Databricks (Unity Catalog)** bajo arquitectura **Medallion (Landing → Bronze → Silver → Gold)** para integrar, depurar y modelar los siniestros viales en Medellín entre **2019 y 2021**, correlacionándolos con las condiciones meteorológicas diarias y el calendario oficial de días festivos de Colombia.

## Preguntas de Negocio (Alcance Analítico)
1. **Evolución y estacionalidad:** ¿Cómo varió la siniestralidad vial (heridos vs. fallecidos) entre pre-pandemia (2019), cuarentenas (2020) y reactivación (2021), y qué meses, días de la semana o franjas horarias concentran mayor riesgo?
2. **Impacto del calendario festivo:** ¿Aumenta o disminuye la tasa diaria y la severidad de los incidentes durante los días festivos y puentes festivos frente a los días hábiles?
3. **Efecto meteorológico:** ¿Existe correlación entre los días con precipitación (`Rain > 0 mm` o lluvias fuertes) y el incremento de siniestros o el tipo de accidente (choque, atropello, volcamiento)?
4. **Vulnerabilidad y territorio:** ¿Qué actores viales (motociclistas, peatones, ciclistas, conductores) y qué comunas o barrios presentan mayor tasa de letalidad y concentración de víctimas?

## Arquitectura de Datos (`accidentalidad_vial`)
* **Landing (`/Volumes/accidentalidad_vial/landing/source_files/`):** Archivos CSV originales (`festivos`, `accidentalidad`, `meteorologia`).
* **Bronze (`accidentalidad_vial.bronze`):** Tablas Delta con datos fieles al origen (`festivos_raw`, `victimas_raw`, `meteorologia_raw`) y columnas de auditoría (`_ingestion_timestamp`, `_source_file`).
* **Silver (`accidentalidad_vial.silver`):** Datos limpios, tipados, deduplicados y filtrados al rango `2019-01-01` – `2021-12-31`.
* **Gold (`accidentalidad_vial.gold`):** Modelo dimensional en estrella (`fact_victimas_incidentes`, `dim_tiempo`, `dim_clima`, `dim_ubicacion`, `dim_victima`).