# ==============================================================================
# ARCHIVO: src/gold/agregados_gold.py
# FASE CRISP-DM: 4 - Modelado (capa Gold)
# PROPÓSITO: Construir la tabla de hechos diaria (incidentes + clima + calendario)
#            y los agregados que responden las 5 preguntas del negocio definidas
#            en docs/business_understanding.md.
# FLUJO:
#   silver.incidentes + silver.meteorologia_diaria + silver.dim_festivos
#        --> gold.incidentes_dia  (1 fila por día 2019-2021)
#        --> 7 agregados (uno por pregunta del negocio)
# ==============================================================================
from pyspark.sql import SparkSession, DataFrame
from pyspark.sql import functions as F

SILVER = "accidentalidad_vial.silver"
GOLD = "accidentalidad_vial.gold"


def construir_incidentes_dia(spark: SparkSession) -> DataFrame:
    """Tabla de hechos diaria: base meteorológica + incidentes + festivos.

    La base se acota a la COBERTURA REAL de la fuente de incidentes
    (2019-01-01 a 2021-09-30, 1,004 días): los días de meteorología posteriores
    al último incidente no son "cero incidentes" sino días sin cobertura, y se
    excluyen para no subestimar los promedios diarios de 2021.
    """
    # Incidentes agregados por día desde Silver
    inc_dia = (
        spark.table(f"{SILVER}.incidentes")
        .groupBy("fecha_incidente")
        .agg(
            F.count("*").alias("incidentes"),
            F.sum("total_victimas").alias("victimas"),
            F.sum("total_heridos").alias("heridos"),
            F.sum("total_fallecidos").alias("fallecidos"),
        )
    )

    # Último día con datos reales de incidentes (fin de la cobertura de la fuente)
    fin_cobertura = (
        spark.table(f"{SILVER}.incidentes")
        .agg(F.max("fecha_incidente").alias("fin"))
        .collect()[0]["fin"]
    )

    meteo = (
        spark.table(f"{SILVER}.meteorologia_diaria")
        .select("fecha", "lluvia_mm", "categoria_lluvia", "es_dia_lluvioso", "temp_max_c", "temp_min_c")
        .filter(F.col("fecha") <= F.lit(fin_cobertura))
    )
    festivos = spark.table(f"{SILVER}.dim_festivos").select("fecha_festivo", "es_puente")

    df = (
        meteo
        .join(inc_dia, meteo["fecha"] == inc_dia["fecha_incidente"], "left")
        .join(festivos, meteo["fecha"] == festivos["fecha_festivo"], "left")
        .select(
            meteo["fecha"].alias("fecha"),
            F.year("fecha").alias("anio"),
            F.month("fecha").alias("mes_num"),
            # Día ISO (1=Lunes ... 7=Domingo), igual que en dim_festivos
            (F.weekday("fecha") + 1).alias("dia_semana_num"),
            F.coalesce(F.col("incidentes"), F.lit(0)).alias("incidentes"),
            F.coalesce(F.col("victimas"), F.lit(0)).alias("victimas"),
            F.coalesce(F.col("heridos"), F.lit(0)).alias("heridos"),
            F.coalesce(F.col("fallecidos"), F.lit(0)).alias("fallecidos"),
            "lluvia_mm",
            "categoria_lluvia",
            "es_dia_lluvioso",
            "temp_max_c",
            "temp_min_c",
            # Festivo: true solo si la fecha aparece en dim_festivos (53 fechas efectivas)
            F.col("fecha_festivo").isNotNull().alias("es_festivo"),
            F.coalesce(F.col("es_puente"), F.lit(False)).alias("es_puente"),
            F.current_timestamp().alias("_gold_processed_at"),
        )
        .orderBy("fecha")
    )
    return df


# ------------------------------------------------------------------------------
# Pregunta 1: distribución temporal
# ------------------------------------------------------------------------------
def construir_resumen_temporal(spark: SparkSession) -> DataFrame:
    """Incidentes y víctimas por año-mes (a partir de la tabla de hechos diaria)."""
    return (
        spark.table(f"{GOLD}.incidentes_dia")
        .groupBy("anio", "mes_num")
        .agg(
            F.count("*").alias("dias"),
            F.sum("incidentes").alias("incidentes"),
            F.sum("victimas").alias("victimas"),
            F.sum("fallecidos").alias("fallecidos"),
        )
        .orderBy("anio", "mes_num")
    )


def construir_resumen_dia_semana(spark: SparkSession) -> DataFrame:
    """Incidentes por día de la semana ISO, con promedio diario (base: días, no incidentes)."""
    return (
        spark.table(f"{GOLD}.incidentes_dia")
        .groupBy("dia_semana_num")
        .agg(
            F.count("*").alias("dias"),
            F.sum("incidentes").alias("incidentes"),
            F.sum("victimas").alias("victimas"),
            F.sum("fallecidos").alias("fallecidos"),
        )
        .withColumn(
            "promedio_incidentes_dia", F.round(F.col("incidentes") / F.col("dias"), 2)
        )
        .withColumn(
            "dia_nombre",
            F.when(F.col("dia_semana_num") == 1, "Lunes")
            .when(F.col("dia_semana_num") == 2, "Martes")
            .when(F.col("dia_semana_num") == 3, "Miércoles")
            .when(F.col("dia_semana_num") == 4, "Jueves")
            .when(F.col("dia_semana_num") == 5, "Viernes")
            .when(F.col("dia_semana_num") == 6, "Sábado")
            .otherwise("Domingo"),
        )
        .select("dia_semana_num", "dia_nombre", "dias", "incidentes", "victimas", "fallecidos", "promedio_incidentes_dia")
        .orderBy("dia_semana_num")
    )


def construir_resumen_hora(spark: SparkSession) -> DataFrame:
    """Incidentes por hora del día (desde silver.incidentes; horas 'Sin Inf' quedan como NULL)."""
    return (
        spark.table(f"{SILVER}.incidentes")
        .groupBy("hora_num")
        .agg(
            F.count("*").alias("incidentes"),
            F.sum("total_victimas").alias("victimas"),
            F.sum("total_fallecidos").alias("fallecidos"),
        )
        .withColumn(
            "hora",
            F.coalesce(F.col("hora_num").cast("string"), F.lit("Sin Inf")),
        )
        .select("hora", "hora_num", "incidentes", "victimas", "fallecidos")
        .orderBy(F.col("hora_num"))
    )


# ------------------------------------------------------------------------------
# Pregunta 2: distribución espacial
# ------------------------------------------------------------------------------
def construir_resumen_comuna(spark: SparkSession) -> DataFrame:
    """Incidentes, víctimas y fallecidos por comuna (desde silver.incidentes)."""
    return (
        spark.table(f"{SILVER}.incidentes")
        .groupBy("comuna")
        .agg(
            F.count("*").alias("incidentes"),
            F.sum("total_victimas").alias("victimas"),
            F.sum("total_fallecidos").alias("fallecidos"),
        )
        .orderBy(F.desc("incidentes"))
    )


# ------------------------------------------------------------------------------
# Pregunta 3: perfil de las víctimas (formato largo: dimension / valor)
# ------------------------------------------------------------------------------
def construir_resumen_perfil_victimas(spark: SparkSession) -> DataFrame:
    """Una fila por (dimensión, valor): sexo, grupo de edad, condición, gravedad, clase."""
    df_v = spark.table(f"{SILVER}.victimas")
    partes = []
    for dim in ["sexo", "grupo_edad", "condicion", "gravedad_victima", "clase_incidente"]:
        partes.append(
            df_v.groupBy(dim)
            .agg(
                F.count("*").alias("victimas"),
                F.sum(F.when(F.col("gravedad_victima") == "Heridos", 1).otherwise(0)).alias("heridos"),
                F.sum(F.when(F.col("gravedad_victima") == "Muertos", 1).otherwise(0)).alias("muertos"),
            )
            .select(
                F.lit(dim).alias("dimension"),
                F.col(dim).alias("valor"),
                "victimas",
                "heridos",
                "muertos",
            )
        )
    df = partes[0]
    for p in partes[1:]:
        df = df.unionByName(p)
    return df.orderBy("dimension", F.desc("victimas"))


# ------------------------------------------------------------------------------
# Preguntas 4 y 5: clima y calendario (requieren la tabla de hechos diaria)
# ------------------------------------------------------------------------------
def construir_resumen_clima(spark: SparkSession) -> DataFrame:
    """Días, incidentes y promedio diario por categoría de lluvia."""
    return (
        spark.table(f"{GOLD}.incidentes_dia")
        .groupBy("categoria_lluvia", "es_dia_lluvioso")
        .agg(
            F.count("*").alias("dias"),
            F.sum("incidentes").alias("incidentes"),
            F.sum("victimas").alias("victimas"),
            F.sum("fallecidos").alias("fallecidos"),
        )
        .withColumn("promedio_incidentes_dia", F.round(F.col("incidentes") / F.col("dias"), 2))
        .orderBy("es_dia_lluvioso", "categoria_lluvia")
    )


def construir_resumen_calendario(spark: SparkSession) -> DataFrame:
    """Días, incidentes y promedio diario según festivo/puente."""
    return (
        spark.table(f"{GOLD}.incidentes_dia")
        .groupBy("es_festivo", "es_puente")
        .agg(
            F.count("*").alias("dias"),
            F.sum("incidentes").alias("incidentes"),
            F.sum("victimas").alias("victimas"),
            F.sum("fallecidos").alias("fallecidos"),
        )
        .withColumn("promedio_incidentes_dia", F.round(F.col("incidentes") / F.col("dias"), 2))
        .orderBy(F.desc("es_festivo"), F.desc("es_puente"))
    )


# ------------------------------------------------------------------------------
# Materialización (orden: primero la tabla de hechos, luego los agregados)
# ------------------------------------------------------------------------------
def guardar_gold(spark: SparkSession) -> dict:
    """Materializa las 8 tablas Gold y devuelve un dict {tabla: registros}."""
    conteos = {}

    def _guardar(nombre: str, df: DataFrame):
        destino = f"{GOLD}.{nombre}"
        (
            df.write.format("delta")
            .mode("overwrite")
            .option("overwriteSchema", "true")
            .saveAsTable(destino)
        )
        conteos[nombre] = spark.table(destino).count()

    # 1. Tabla de hechos diaria (los agregados de clima/calendario/temporal la leen)
    _guardar("incidentes_dia", construir_incidentes_dia(spark))

    # 2. Agregados por pregunta del negocio
    agregados = {
        "resumen_temporal": construir_resumen_temporal,
        "resumen_dia_semana": construir_resumen_dia_semana,
        "resumen_hora": construir_resumen_hora,
        "resumen_comuna": construir_resumen_comuna,
        "resumen_perfil_victimas": construir_resumen_perfil_victimas,
        "resumen_clima": construir_resumen_clima,
        "resumen_calendario": construir_resumen_calendario,
    }
    for nombre, constructor in agregados.items():
        _guardar(nombre, constructor(spark))

    return conteos
