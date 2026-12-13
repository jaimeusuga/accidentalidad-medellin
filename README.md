# Accidentalidad Vial en Medellín (2019–2021) — Pipeline de Ingeniería y Análisis de Datos

Pipeline construido en **Databricks (Unity Catalog)** bajo arquitectura **Medallion (Landing → Bronze → Silver → Gold)** y metodología **CRISP-DM**, que integra tres fuentes públicas (víctimas de incidentes de tránsito de Medellín, meteorología diaria y calendario festivo de Colombia) para caracterizar la siniestralidad vial del periodo 2019–2021.

**Cifras del periodo:** 61,714 incidentes · 77,279 víctimas · 617 fallecidos · letalidad 0.8% · 1,004 días de cobertura real.

## 📊 Dashboard interactivo

El análisis se explora en un [dashboard AI/BI publicado](https://dbc-fb7bca75-d9c9.cloud.databricks.com/dashboardsv3/01f1f7481b651553a0f50a66fc3737a0/published?o=7474657186074794) con 6 páginas (resumen + una por pregunta de negocio) y filtro global por año. Su definición está versionada en `dashboards/`.

## 🔁 Metodología (CRISP-DM)

| Fase | Alcance | Entregable |
| --- | --- | --- |
| 1 · Comprensión del negocio | objetivo, 5 preguntas, criterios de éxito, regla de alcance 2019–2021 | `docs/business_understanding.md` |
| 2 · Comprensión de los datos | ingesta Bronze + perfilamiento de calidad | notebook 02 + `src/profiling/` |
| 3 · Preparación de datos | 4 tablas Silver limpias y tipadas | `docs/silver_transformation.md` |
| 4 · Modelado | 8 tablas Gold (hechos diaria + 7 resúmenes) | `docs/gold_analysis.md` |
| 5 · Evaluación | verificación independiente Bronze→Gold, criterios y limitaciones | `docs/evaluation.md` |
| 6 · Despliegue | dashboard publicado, README, informe final | `docs/informe_final.md` |

## 🏗️ Arquitectura (`accidentalidad_vial`)

* **Landing** (`/Volumes/accidentalidad_vial/landing/source_files/`): CSV originales preservados tal cual.
* **Bronze** (`accidentalidad_vial.bronze`): `victimas_raw` (235,843), `meteorologia_raw` (2,158), `festivos_raw` (55) — datos fieles al origen + auditoría (`_ingestion_timestamp`, `_source_file`).
* **Silver** (`accidentalidad_vial.silver`): `dim_festivos` (53), `meteorologia_diaria` (1,096), `victimas` (77,279, grano víctima), `incidentes` (61,714, grano radicado) — limpios, tipados y filtrados a 2019–2021.
* **Gold** (`accidentalidad_vial.gold`): `incidentes_dia` (1,004 días de cobertura real) + 7 resúmenes (`temporal`, `dia_semana`, `hora`, `comuna`, `perfil_victimas`, `clima`, `calendario`).

## 📁 Estructura del repositorio

```
├── dashboards/            # definición del dashboard AI/BI (.lvdash.json)
├── docs/                  # documentación por fase + informe final
├── notebooks/             # 01 ingesta · 02 perfilamiento · 03 silver · 04 gold · 05 evaluación
├── sql/ddl/               # creación de catálogo, esquemas y volumen landing
├── src/
│   ├── bronze/            # ingestas (accidentalidad, festivos, meteorologia)
│   ├── profiling/         # auditorías de calidad
│   ├── silver/            # transformaciones de limpieza
│   └── gold/              # agregados analíticos
├── config/ · resources/ · tests/
└── README.md
```

## ▶️ Cómo reproducir

1. **Setup de Unity Catalog:** ejecutar en orden `sql/ddl/01..03` (catálogo `accidentalidad_vial`, esquemas `landing/bronze/silver/gold`, volumen `landing.source_files`) o el notebook `01_ingesta_bronze`, que crea lo necesario.
2. **Cargar los CSV** de las tres fuentes en el volumen landing (principio: preservar originales).
3. Ejecutar los notebooks **en orden: 01 → 02 → 03 → 04 → 05**. Cada uno llama a los módulos de `src/` y valida conteos contra los documentados.
4. El dashboard se reconstruye importando `dashboards/Accidentalidad Vial Medellin 2019-2021.lvdash.json` (lee las tablas Gold y Silver).

## 📈 Hallazgos principales

* **Temporal:** 69.3 incidentes/día (2019) → 51.9 (2020, pandemia) → 63.9 (2021 parcial); mínimo abril 2020 (641); domingo el día más seguro; picos 7:00 y 17:00.
* **Territorio:** La Candelaria concentra el 16% (9,929); 9% sin comuna identificada.
* **Perfil:** motociclistas = 61% de víctimas (77% con acompañantes); hombres = 69% de víctimas y 83% de fallecidos; 20–29 años el rango más golpeado; letalidad 0.8%, atropellos 2.2% vs choques 0.9%.
* **Clima:** la lluvia apenas cambia la siniestralidad (59.6–63.0/día con lluvia vs 59.8 en seco; solo 12 días secos).
* **Festivos:** menos siniestros — 39.2/día con puente (−37%) y 48.6 sin puente (−22%) vs 62.5 ordinario.

## ⚠️ Limitaciones

2021 parcial (ene–sep) · análisis descriptivo no causal · 2020 marcado por pandemia · `Sin Inf` en comuna (9%), sexo (2%) y edad (1%) · solo 12 días secos · festivos oct–dic 2021 fuera de cobertura. Detalle completo en `docs/informe_final.md`.

## 📚 Documentación

Fase 1 → `docs/business_understanding.md` · Fase 3 → `docs/silver_transformation.md` · Fase 4 → `docs/gold_analysis.md` · Fase 5 → `docs/evaluation.md` · Informe final → `docs/informe_final.md` · Arquitectura UC → `docs/architecture/unity_catalog.md`
