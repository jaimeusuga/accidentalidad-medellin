# ==============================================================================
# ARCHIVO: src/profiling/eda_bronze.py
# FASE CRISP-DM: 2 - Comprensión de los datos
# PROPÓSITO: Módulo de perfilamiento genérico de la capa Bronze. Las mismas
#            funciones sirven para todas las fuentes: solo cambian los
#            parámetros (nombre de tabla, columna de fecha, columnas de
#            interés).
# ==============================================================================
from pyspark.sql import SparkSession
from pyspark.sql import functions as F

CATALOGO = "accidentalidad_vial.bronze"


def auditar_completitud_tabla(spark: SparkSession, nombre_tabla: str):
    """Perfil de completitud de una tabla Bronze en UNA sola pasada:
    tipo actual, nulos/vacíos, porcentaje y cardinalidad por columna,
    más una muestra de 5 registros.
    """
    ruta = f"{CATALOGO}.{nombre_tabla}"
    df = spark.table(ruta)
    total_filas = df.count()

    print("=" * 95)
    print(f"COMPLETITUD: {ruta} | Registros: {total_filas:,}")
    print("=" * 95)

    # Se auditan solo las columnas de datos; las técnicas empiezan con "_"
    columnas_datos = [c for c in df.columns if not c.startswith("_")]

    # Una sola agregación con todas las métricas (una pasada por la tabla)
    metricas = []
    for c in columnas_datos:
        es_nulo = F.col(c).isNull() | (F.trim(F.col(c).cast("string")) == "")
        metricas.append(F.sum(F.when(es_nulo, 1).otherwise(0)).alias(f"nulos__{c}"))
        metricas.append(F.approx_count_distinct(c).alias(f"distintos__{c}"))
    fila = df.agg(*metricas).collect()[0].asDict()

    resumen = [
        (
            c,
            str(df.schema[c].dataType),
            int(fila[f"nulos__{c}"]),
            round(fila[f"nulos__{c}"] / total_filas * 100, 2) if total_filas else 0.0,
            int(fila[f"distintos__{c}"]),
        )
        for c in columnas_datos
    ]
    display(
        spark.createDataFrame(
            resumen,
            "columna string, tipo_actual string, nulos_o_vacios long, pct_nulos double, valores_distintos long",
        )
    )

    print(f"Muestra de 5 registros de `{nombre_tabla}`:")
    df.select(columnas_datos).show(5, truncate=False)


def auditar_cobertura_temporal(
    spark: SparkSession, nombre_tabla: str, col_fecha: str, formato_fecha: str = None
):
    """Distribución anual de registros y fechas mín/máx para validar el
    horizonte del análisis (2019–2021).
    """
    ruta = f"{CATALOGO}.{nombre_tabla}"
    df = spark.table(ruta)

    if formato_fecha:
        df = df.withColumn("_fecha", F.to_date(F.col(col_fecha), formato_fecha))
    else:
        df = df.withColumn("_fecha", F.to_date(F.col(col_fecha)))

    total = df.count()
    invalidas = df.filter(F.col("_fecha").isNull()).count()

    print("-" * 95)
    print(f"COBERTURA TEMPORAL: {ruta} (columna `{col_fecha}`)")
    print(f"Registros: {total:,} | Fechas nulas o no parseables: {invalidas:,}")
    print("-" * 95)

    display(
        df.withColumn("anio", F.year("_fecha"))
        .groupBy("anio")
        .agg(
            F.count("*").alias("total_registros"),
            F.min("_fecha").alias("fecha_minima"),
            F.max("_fecha").alias("fecha_maxima"),
        )
        .orderBy("anio")
    )


def auditar_frecuencias(
    spark: SparkSession, nombre_tabla: str, columna: str, top_n: int = 10
):
    """Frecuencia de los valores más comunes de una columna categórica,
    para entender qué contiene realmente cada fuente.
    """
    ruta = f"{CATALOGO}.{nombre_tabla}"
    print(f"FRECUENCIAS: {ruta}.{columna} (top {top_n})")
    (
        spark.table(ruta)
        .groupBy(columna)
        .agg(F.count("*").alias("frecuencia"))
        .orderBy(F.desc("frecuencia"))
        .limit(top_n)
        .display()
    )
