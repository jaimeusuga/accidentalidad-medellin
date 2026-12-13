from pyspark.sql import SparkSession
from pyspark.sql import functions as F
import re

def _clean_column_names(df):
    new_columns = []
    for col_name in df.columns:
        clean_name = col_name.strip().lower()
        clean_name = re.sub(r'[áàäâ]', 'a', clean_name)
        clean_name = re.sub(r'[éèëê]', 'e', clean_name)
        clean_name = re.sub(r'[íìïî]', 'i', clean_name)
        clean_name = re.sub(r'[óòöô]', 'o', clean_name)
        clean_name = re.sub(r'[úùüû]', 'u', clean_name)
        clean_name = clean_name.replace('ñ', 'n')
        clean_name = re.sub(r'[^a-z0-9_]', '_', clean_name)
        clean_name = re.sub(r'_+', '_', clean_name).strip('_')
        new_columns.append(clean_name)
    return df.toDF(*new_columns)

def ingest_meteorologia(spark: SparkSession):
    source_path = "/Volumes/accidentalidad_vial/landing/source_files/meteorologia/*.csv"
    target_table = "accidentalidad_vial.bronze.meteorologia_raw"

    df_raw = (
        spark.read
        .option("header", "true")
        .option("sep", ",")
        .option("inferSchema", "true")
        .option("encoding", "UTF-8")
        .csv(source_path)
    )

    df_bronze = (
        _clean_column_names(df_raw)
        .withColumn("_ingestion_timestamp", F.current_timestamp())
        .withColumn("_source_file", F.col("_metadata.file_path"))
    )

    (
        df_bronze.write
        .format("delta")
        .mode("overwrite")
        .option("overwriteSchema", "true")
        .saveAsTable(target_table)
    )
    print(f"Listo. Se guardaron {df_bronze.count()} registros en {target_table}")