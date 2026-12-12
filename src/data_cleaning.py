
import os
import sys
import csv

os.environ["PYSPARK_PYTHON"] = sys.executable
os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable

from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col, trim, to_timestamp, year, month, hour
)

INPUT_FILE = "data/raw/hourly_data_combined_2010_to_2019.csv"
REPORT_FOLDER = "results/data_cleaning"

os.makedirs(REPORT_FOLDER, exist_ok=True)

spark = (
    SparkSession.builder
    .appName("Team4_Data_Cleaning")
    .master("local[2]")
    .config("spark.driver.memory", "3g")
    .config("spark.sql.shuffle.partitions", "8")
    .config("spark.sql.adaptive.enabled", "true")
    .config("spark.pyspark.python", sys.executable)
    .getOrCreate()
)

spark.sparkContext.setLogLevel("ERROR")

try:
    print("\n========== TEAM 4 DATA CLEANING ==========")

    # 1. Load dataset
    print("\n1. Loading raw dataset...")

    raw_df = (
        spark.read
        .option("header", True)
        .option("inferSchema", False)
        .csv(INPUT_FILE)
    )

    raw_count = raw_df.count()

    print("Original records:", raw_count)
    print("Total columns:", len(raw_df.columns))

    # 2. Convert data types
    print("\n2. Converting data types...")

    df = raw_df.withColumn(
        "city_name", trim(col("city_name"))
    )

    df = df.withColumn(
        "datetime",
        to_timestamp(trim(col("datetime")))
    )

    for column_name in df.columns:
        if column_name not in ["city_name", "datetime"]:
            df = df.withColumn(
                column_name,
                col(column_name).cast("double")
            )

    # 3. Validate records
    print("\n3. Validating records...")

    df = df.filter(
        col("city_name").isNotNull()
        & (col("city_name") != "")
        & col("datetime").isNotNull()
        & col("temperature_2m").isNotNull()
        & col("relative_humidity_2m").isNotNull()
        & col("rain").isNotNull()
        & col("precipitation").isNotNull()
    )

    df = df.filter(
        col("relative_humidity_2m").between(0, 100)
        & (col("rain") >= 0)
        & (col("precipitation") >= 0)
    )

    valid_count = df.count()

    print("Valid records:", valid_count)
    print("Invalid records:", raw_count - valid_count)

    # 4. Remove duplicate records
    print("\n4. Removing duplicate records...")

    df = df.dropDuplicates(["city_name", "datetime"])

    cleaned_count = df.count()

    duplicate_count = valid_count - cleaned_count

    print("Duplicate records:", duplicate_count)
    print("Cleaned records:", cleaned_count)

    # 5. Create time features
    print("\n5. Creating time features...")

    df = (
        df.withColumn("year", year(col("datetime")))
          .withColumn("month", month(col("datetime")))
          .withColumn("hour", hour(col("datetime")))
    )

    # 6. Calculate data cleanliness
    print("\n6. Calculating data cleanliness...")

    cleanliness = (
        cleaned_count / raw_count * 100
        if raw_count else 0
    )

    removed_count = raw_count - cleaned_count

    # 7. Save cleaning report using Python
    print("\n7. Saving cleaning report...")

    report = [
        ["Metric", "Value"],
        ["Original Records", raw_count],
        ["Total Columns", len(raw_df.columns)],
        ["Valid Records", valid_count],
        ["Invalid Records Removed", raw_count - valid_count],
        ["Duplicate Records Removed", duplicate_count],
        ["Total Records Removed", removed_count],
        ["Final Cleaned Records", cleaned_count],
        ["Data Cleanliness Percentage", round(cleanliness, 2)]
    ]

    report_path = os.path.join(
        REPORT_FOLDER,
        "data_cleaning_report.csv"
    )

    with open(
        report_path, "w", newline="", encoding="utf-8"
    ) as file:
        writer = csv.writer(file)
        writer.writerows(report)

    print("\n========== CLEANING SUMMARY ==========")
    print("Original records:", raw_count)
    print("Valid records:", valid_count)
    print("Invalid records:", raw_count - valid_count)
    print("Duplicates removed:", duplicate_count)
    print("Final cleaned records:", cleaned_count)
    print(f"Data cleanliness: {cleanliness:.2f}%")

    print("\nCleaning report saved:", report_path)
    print("Time features created: year, month, hour")
    print("\nDATA CLEANING AND VALIDATION COMPLETED!")

    print("\nNote: Cleaned DataFrame was processed in Spark memory.")
    print("Full Parquet export is temporarily skipped.")

finally:
    spark.stop()
