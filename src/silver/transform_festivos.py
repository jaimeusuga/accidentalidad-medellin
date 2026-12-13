# ==============================================================================
# ARCHIVO: src/silver/transform_festivos.py
# PROPÓSITO: Curación de `bronze.festivos_raw` hacia `silver.dim_festivos`.
# REGLAS DE NEGOCIO (EDA):
#   1. Acotar al horizonte de estudio (2019-01-01 a 2021-12-31).
#   2. Excluir las 2 fechas no oficiales de Colombia en 2019:
#      - 2019-04-14 (Domingo de Ramos)
#      - 2019-04-21 (Domingo de Resurrección)
#   3. Descartar `nombre` y `dia_semana` originales (textos truncados en 2019)
#      y recalcular el día de la semana directamente desde la fecha.
# ==============================================================================
from pyspark.sql import SparkSession, DataFrame
from pyspark.sql import functions as F


def transformar_festivos(spark: SparkSession) -> DataFrame:
    df_bronze = spark.table("accidentalidad_vial.bronze.festivos_raw")

    fechas_no_oficiales = ["2019-04-14", "2019-04-21"]

    df_silver = (
        df_bronze
        .withColumn("fecha", F.to_date(F.col("fecha")))
        # Filtrar horizonte 2019-2021 y excluir domingos no oficiales
        .filter((F.year("fecha").between(2019, 2021)) & (~F.col("fecha").cast("string").isin(fechas_no_oficiales)))
        .dropDuplicates(["fecha"])
        .select(
            F.col("fecha").alias("fecha_festivo"),
            F.year("fecha").alias("anio"),
            # Indicador booleano limpio para puente festivo
            (F.lower(F.trim(F.col("puente"))) == "si").alias("es_puente"),
            # Día de la semana ISO (1=Lunes ... 7=Domingo) calculado desde la fecha.
            # weekday() devuelve 0=Lunes...6=Domingo, entonces +1 da el ISO-8601.
            # NO usar F.dayofweek (devuelve 1=Domingo) ni date_format('u') (no soportado aquí).
            (F.weekday("fecha") + 1).alias("dia_semana_num"),
            F.lit(True).alias("es_festivo"),
            F.current_timestamp().alias("_silver_processed_at")
        )
        .orderBy("fecha_festivo")
    )
    return df_silver


def guardar_festivos_silver(spark: SparkSession) -> int:
    df_silver = transformar_festivos(spark)
    tabla_destino = "accidentalidad_vial.silver.dim_festivos"
    (
        df_silver.write
        .format("delta")
        .mode("overwrite")
        .option("overwriteSchema", "true")
        .saveAsTable(tabla_destino)
    )
    return spark.table(tabla_destino).count()