# ==============================================================================
# ARCHIVO: src/silver/transform_meteorologia.py
# PROPÓSITO: Curación de `bronze.meteorologia_raw` hacia `silver.meteorologia_diaria`.
# REGLAS DE NEGOCIO (EDA):
#   1. Filtrar al horizonte 2019-2021 (1,096 días: 365 + 366 + 365).
#   2. Tipar variables meteorológicas (DOUBLE / INT).
#   3. Clasificar la condición de lluvia exclusivamente desde `rain_mm` (numérico)
#      en lugar de usar `description` (etiquetas textuales inconsistentes).
# ==============================================================================
from pyspark.sql import SparkSession, DataFrame
from pyspark.sql import functions as F


def transformar_meteorologia(spark: SparkSession) -> DataFrame:
    df_bronze = spark.table("accidentalidad_vial.bronze.meteorologia_raw")

    df_silver = (
        df_bronze
        .withColumn("fecha", F.to_date(F.col("date_yyyy_mm_dd")))
        .filter(F.year("fecha").between(2019, 2021))
        .dropDuplicates(["fecha"])
        .withColumn("temp_max_c", F.col("max_temperature_c").cast("double"))
        .withColumn("temp_min_c", F.col("min_temperature_c").cast("double"))
        .withColumn("lluvia_mm", F.col("rain_mm").cast("double"))
        .withColumn("viento_kmh", F.col("wind_km_h").cast("double"))
        # Clasificación objetiva basada en precipitación diaria (mm)
        .withColumn("es_dia_lluvioso", F.col("lluvia_mm") > 0.0)
        .withColumn(
            "categoria_lluvia",
            F.when(F.col("lluvia_mm") == 0.0, "Sin lluvia")
             .when(F.col("lluvia_mm") <= 5.0, "Lluvia ligera")
             .when(F.col("lluvia_mm") <= 20.0, "Lluvia moderada")
             .otherwise("Lluvia fuerte")
        )
        .select(
            "fecha",
            F.year("fecha").alias("anio"),
            "temp_max_c",
            "temp_min_c",
            "lluvia_mm",
            "viento_kmh",
            "es_dia_lluvioso",
            "categoria_lluvia",
            F.trim(F.col("city")).alias("ciudad"),
            F.current_timestamp().alias("_silver_processed_at")
        )
        .orderBy("fecha")
    )
    return df_silver


def guardar_meteorologia_silver(spark: SparkSession) -> int:
    df_silver = transformar_meteorologia(spark)
    tabla_destino = "accidentalidad_vial.silver.meteorologia_diaria"
    (
        df_silver.write
        .format("delta")
        .mode("overwrite")
        .option("overwriteSchema", "true")
        .saveAsTable(tabla_destino)
    )
    return spark.table(tabla_destino).count()