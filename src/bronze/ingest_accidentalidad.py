from pyspark.sql import SparkSession
from pyspark.sql import functions as F
import re

def _clean_column_names(df):
    """Normaliza encabezados: minúsculas, sin tildes, sin ñ y sin caracteres especiales."""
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

def ingest_accidentalidad(spark: SparkSession):
    source_path = "/Volumes/accidentalidad_vial/landing/source_files/accidentalidad/*.csv"
    target_table = "accidentalidad_vial.bronze.victimas_raw"

    # 1. Leer el CSV usando coma (,) como separador
    df_raw = (
        spark.read
        .option("header", "true")
        .option("sep", ",")
        .option("inferSchema", "true")
        .option("multiLine", "true")
        .option("escape", "\"")
        .option("encoding", "UTF-8")
        .csv(source_path)
    )

    # 2. Limpiar nombres de columnas para evitar errores de Delta Lake
    df_clean_cols = _clean_column_names(df_raw)

    # 3. Descartar líneas basura del export de MEde: solo comas y ningún dato
    from functools import reduce
    source_cols = [c for c in df_clean_cols.columns if not c.startswith("_")]
    has_any_data = reduce(
        lambda a, b: a | b,
        [(F.trim(F.coalesce(F.col(c).cast("string"), F.lit(""))) != "") for c in source_cols],
    )
    df_clean_cols = df_clean_cols.filter(has_any_data)

    # 4. Agregar metadatos de trazabilidad
    df_bronze = (
        df_clean_cols
        .withColumn("_ingestion_timestamp", F.current_timestamp())
        .withColumn("_source_file", F.col("_metadata.file_path"))
    )

    # 5. Guardar en Bronze sobrescribiendo la tabla anterior por completo
    (
        df_bronze.write
        .format("delta")
        .mode("overwrite")
        .option("overwriteSchema", "true")
        .saveAsTable(target_table)
    )
    print(f"Listo. Se guardaron {df_bronze.count()} registros en {target_table}")