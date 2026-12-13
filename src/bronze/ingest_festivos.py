from pyspark.sql import SparkSession
from pyspark.sql import functions as F

def ingest_festivos(spark: SparkSession):
    source_path = "/Volumes/accidentalidad_vial/landing/source_files/festivos/*.csv"
    target_table = "accidentalidad_vial.bronze.festivos_raw"

    # 1. Leer los CSV especificando que el separador es punto y coma (;)
    df_raw = (
        spark.read
        .option("header", "true")
        .option("sep", ";")
        .option("inferSchema", "true")
        .option("encoding", "UTF-8")
        .csv(source_path)
    )

    # 2. Agregar metadatos de auditoría
    df_bronze = (
        df_raw
        .withColumn("_ingestion_timestamp", F.current_timestamp())
        .withColumn("_source_file", F.col("_metadata.file_path"))
    )

    # 3. Guardar como tabla Delta en Bronze
    (
        df_bronze.write
        .format("delta")
        .mode("overwrite")
        .option("overwriteSchema", "true")
        .saveAsTable(target_table)
    )
    print(f"Listo. Se guardaron {df_bronze.count()} registros en {target_table}")