
import os
import sys
import csv
import time

os.environ["PYSPARK_PYTHON"] = sys.executable
os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable

from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col, trim, to_timestamp, month, avg,
    sum as spark_sum
)

INPUT_FILE = "data/raw/hourly_data_combined_2010_to_2019.csv"
OUTPUT_FOLDER = "results/optimization"

os.makedirs(OUTPUT_FOLDER, exist_ok=True)

spark = (
    SparkSession.builder
    .appName("Team4_Optimization")
    .master("local[2]")
    .config("spark.driver.memory", "3g")
    .config("spark.sql.shuffle.partitions", "8")
    .config("spark.sql.adaptive.enabled", "true")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("ERROR")

try:
    print("\n===== SPARK OPTIMIZATION ANALYSIS =====")

    start_time = time.time()

    # 1. Read only required columns
    df = (
        spark.read
        .option("header", True)
        .option("inferSchema", False)
        .csv(INPUT_FILE)
        .select(
            "city_name",
            "datetime",
            "temperature_2m",
            "rain"
        )
    )

    print("Selected columns:", len(df.columns))

    # 2. Convert only required data types
    df = (
        df.withColumn("city_name", trim(col("city_name")))
          .withColumn("datetime", to_timestamp(col("datetime")))
          .withColumn("temperature_2m", col("temperature_2m").cast("double"))
          .withColumn("rain", col("rain").cast("double"))
    )

    # 3. Filter invalid records
    df = df.filter(
        col("city_name").isNotNull()
        & col("datetime").isNotNull()
        & col("temperature_2m").isNotNull()
        & col("rain").isNotNull()
        & (col("rain") >= 0)
    )

    # 4. Perform aggregation before collecting data
    optimized_result = (
        df.groupBy(
            "city_name",
            month("datetime").alias("month")
        )
        .agg(
            avg("temperature_2m").alias("average_temperature"),
            spark_sum("rain").alias("total_rainfall")
        )
    )

    result_count = optimized_result.count()

    execution_time = round(time.time() - start_time, 2)

    # 5. Display optimized execution plan
    print("\nOptimized execution plan:")
    optimized_result.explain(mode="formatted")

    # 6. Save optimization report
    report = [
        ["Optimization Metric", "Result"],
        ["Original Dataset Columns", 44],
        ["Selected Columns", len(df.columns)],
        ["Column Reduction", "40 columns avoided"],
        ["Total Input Records", 8764800],
        ["Aggregated Output Rows", result_count],
        ["Shuffle Partitions", 8],
        ["Adaptive Query Execution", "Enabled"],
        ["Execution Time (seconds)", execution_time],
        ["Processing Strategy", "Column pruning and early aggregation"],
        ["Data Collection Strategy", "Aggregated results only"]
    ]

    report_path = os.path.join(
        OUTPUT_FOLDER,
        "optimization_report.csv"
    )

    with open(
        report_path, "w", newline="", encoding="utf-8"
    ) as file:
        writer = csv.writer(file)
        writer.writerows(report)

    print("\nSelected columns:", len(df.columns))
    print("Aggregated rows:", result_count)
    print("Execution time:", execution_time, "seconds")
    print("\nOptimization report:", report_path)
    print("\nOPTIMIZATION COMPLETED!")

finally:
    spark.stop()
