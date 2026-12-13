# ==============================================================================
# ARCHIVO: src/silver/transform_accidentalidad.py
# PROPÓSITO: Curación de `bronze.victimas_raw` y separación de granos hacia:
#            - `silver.victimas` (1 fila por víctima involucrada, 2019–2021)
#            - `silver.incidentes` (1 fila por siniestro único/`radicado`, 2019–2021)
# REGLAS DE NEGOCIO (EDA):
#   1. Filtrar 2019–2021 (cobertura real hasta 2021-09-30).
#   2. Convertir `latitud` y `longitud` con coma decimal a DOUBLE usando `try_cast`
#      para tolerar valores literales 'Sin Inf' y convertirlos en NULL.
#   3. Normalizar casing y placeholders (`Sin inf` -> `Sin Inf`,
#      `Acompañante de motocicleta` -> `Acompañante de Motocicleta`).
#   4. Imputar nulos residuales en `barrio` como 'Sin Inf' y castear `edad` con `try_cast`.
# ==============================================================================
from pyspark.sql import SparkSession, DataFrame
from pyspark.sql import functions as F
from typing import Tuple


def _limpiar_base_victimas(spark: SparkSession) -> DataFrame:
    df_bronze = spark.table("accidentalidad_vial.bronze.victimas_raw")

    df_limpio = (
        df_bronze
        .withColumn("fecha_incidente", F.to_date(F.col("fecha_incidente")))
        .filter(F.year("fecha_incidente").between(2019, 2021))
        # Conversión segura de coordenadas (coma decimal -> punto decimal -> DOUBLE; 'Sin Inf' -> NULL)
        .withColumn("latitud_str", F.regexp_replace(F.trim(F.col("latitud")), ",", "."))
        .withColumn("longitud_str", F.regexp_replace(F.trim(F.col("longitud")), ",", "."))
        .withColumn("latitud", F.expr("try_cast(latitud_str as double)"))
        .withColumn("longitud", F.expr("try_cast(longitud_str as double)"))
        # Normalización de sexo ('Sin inf' -> 'Sin Inf')
        .withColumn(
            "sexo",
            F.when(F.lower(F.trim(F.col("sexo"))) == "sin inf", "Sin Inf")
             .when(F.col("sexo").isNull() | (F.trim(F.col("sexo")) == ""), "Sin Inf")
             .otherwise(F.trim(F.col("sexo")))
        )
        # Normalización de condición del actor vial (unificar casing de acompañante)
        .withColumn(
            "condicion",
            F.when(F.lower(F.trim(F.col("condicion"))) == "acompañante de motocicleta", "Acompañante de Motocicleta")
             .when(F.lower(F.trim(F.col("condicion"))) == "sin inf", "Sin Inf")
             .when(F.col("condicion").isNull() | (F.trim(F.col("condicion")) == ""), "Sin Inf")
             .otherwise(F.trim(F.col("condicion")))
        )
        # Normalización espacial (comuna y barrio)
        .withColumn(
            "comuna",
            F.when(F.lower(F.trim(F.col("comuna"))) == "sin inf", "Sin Inf")
             .when(F.col("comuna").isNull() | (F.trim(F.col("comuna")) == ""), "Sin Inf")
             .otherwise(F.trim(F.col("comuna")))
        )
        .withColumn(
            "barrio",
            F.when(F.lower(F.trim(F.col("barrio"))) == "sin inf", "Sin Inf")
             .when(F.col("barrio").isNull() | (F.trim(F.col("barrio")) == ""), "Sin Inf")
             .otherwise(F.trim(F.col("barrio")))
        )
        # Normalización demográfica y de incidente (uso de try_cast por seguridad)
        .withColumn("edad", F.expr("try_cast(trim(edad) as int)"))
        .withColumn(
            "grupo_edad",
            F.when(F.lower(F.trim(F.col("grupo_edad"))) == "sin inf", "Sin Inf")
             .when(F.col("grupo_edad").isNull() | (F.trim(F.col("grupo_edad")) == ""), "Sin Inf")
             .otherwise(F.trim(F.col("grupo_edad")))
        )
        .withColumn("gravedad_victima", F.trim(F.col("gravedad_victima")))
        .withColumn("clase_incidente", F.trim(F.col("clase_incidente")))
        .withColumn("direccion_incidente", F.trim(F.col("direccion_incidente")))
        .withColumn("radicado", F.trim(F.col("radicado")))
        .withColumn("hora_num", F.expr("try_cast(trim(hora) as int)"))
        .withColumn("anio", F.year("fecha_incidente"))
        .withColumn("mes_num", F.month("fecha_incidente"))
    )
    return df_limpio


def construir_tablas_accidentalidad(spark: SparkSession) -> Tuple[DataFrame, DataFrame]:
    df_base = _limpiar_base_victimas(spark)

    # 1. Tabla Silver de Víctimas (grano: 1 fila por víctima)
    df_victimas = (
        df_base
        .select(
            "radicado",
            "fecha_incidente",
            "anio",
            "mes_num",
            "hora_incidente",
            "hora_num",
            "gravedad_victima",
            "condicion",
            "sexo",
            "edad",
            "grupo_edad",
            "clase_incidente",
            "direccion_incidente",
            "comuna",
            "barrio",
            "latitud",
            "longitud",
            F.current_timestamp().alias("_silver_processed_at")
        )
    )

    # 2. Tabla Silver de Incidentes (grano: 1 fila por radicado / siniestro único)
    df_incidentes = (
        df_base
        .groupBy("radicado")
        .agg(
            F.first("fecha_incidente", ignorenulls=True).alias("fecha_incidente"),
            F.first("anio", ignorenulls=True).alias("anio"),
            F.first("mes_num", ignorenulls=True).alias("mes_num"),
            F.first("hora_incidente", ignorenulls=True).alias("hora_incidente"),
            F.first("hora_num", ignorenulls=True).alias("hora_num"),
            F.first("clase_incidente", ignorenulls=True).alias("clase_incidente"),
            F.first("direccion_incidente", ignorenulls=True).alias("direccion_incidente"),
            F.first("comuna", ignorenulls=True).alias("comuna"),
            F.first("barrio", ignorenulls=True).alias("barrio"),
            F.first("latitud", ignorenulls=True).alias("latitud"),
            F.first("longitud", ignorenulls=True).alias("longitud"),
            F.count("*").alias("total_victimas"),
            F.sum(F.when(F.col("gravedad_victima") == "Heridos", 1).otherwise(0)).alias("total_heridos"),
            F.sum(F.when(F.col("gravedad_victima") == "Muertos", 1).otherwise(0)).alias("total_fallecidos")
        )
        .withColumn(
            "severidad_incidente",
            F.when(F.col("total_fallecidos") > 0, "Con Fallecidos").otherwise("Solo Heridos")
        )
        .withColumn("_silver_processed_at", F.current_timestamp())
    )

    return df_victimas, df_incidentes


def guardar_accidentalidad_silver(spark: SparkSession) -> Tuple[int, int]:
    df_victimas, df_incidentes = construir_tablas_accidentalidad(spark)

    tabla_victimas = "accidentalidad_vial.silver.victimas"
    tabla_incidentes = "accidentalidad_vial.silver.incidentes"

    (
        df_victimas.write
        .format("delta")
        .mode("overwrite")
        .option("overwriteSchema", "true")
        .saveAsTable(tabla_victimas)
    )

    (
        df_incidentes.write
        .format("delta")
        .mode("overwrite")
        .option("overwriteSchema", "true")
        .saveAsTable(tabla_incidentes)
    )

    return spark.table(tabla_victimas).count(), spark.table(tabla_incidentes).count()