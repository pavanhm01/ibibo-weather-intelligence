
import os
import sys
import csv

os.environ["PYSPARK_PYTHON"] = sys.executable
os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable

from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col, trim, to_timestamp, year, month, sum as spark_sum,
    count, lag, concat, lit, lpad
)
from pyspark.sql.window import Window

INPUT_FILE = "data/raw/hourly_data_combined_2010_to_2019.csv"
OUTPUT_FOLDER = "results/requirement_B"

os.makedirs(OUTPUT_FOLDER, exist_ok=True)

spark = (
    SparkSession.builder
    .appName("Team4_Requirement_B")
    .master("local[2]")
    .config("spark.driver.memory", "3g")
    .config("spark.sql.shuffle.partitions", "8")
    .config("spark.sql.adaptive.enabled", "true")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("ERROR")

try:
    print("\n===== REQUIREMENT B: CONSECUTIVE DRY MONTHS =====")

    # 1. Load rainfall dataset
    df = (
        spark.read
        .option("header", True)
        .option("inferSchema", False)
        .csv(INPUT_FILE)
    )

    df = (
        df.withColumn("city_name", trim(col("city_name")))
          .withColumn("datetime", to_timestamp(col("datetime")))
          .withColumn("rain", col("rain").cast("double"))
    )

    # 2. Keep valid rainfall observations
    df = df.filter(
        col("city_name").isNotNull()
        & col("datetime").isNotNull()
        & col("rain").isNotNull()
        & (col("rain") >= 0)
    )

    # 3. Calculate monthly rainfall per city
    monthly_rain = (
        df.groupBy(
            "city_name",
            year("datetime").alias("year"),
            month("datetime").alias("month")
        )
        .agg(
            spark_sum("rain").alias("total_rainfall"),
            count("rain").alias("rain_observations")
        )
    )

    # 4. Create chronological month index
    monthly_rain = monthly_rain.withColumn(
        "month_index",
        col("year") * 12 + col("month")
    )

    # 5. Find previous month's rainfall
    window_spec = (
        Window.partitionBy("city_name")
        .orderBy("month_index")
    )

    monthly_rain = (
        monthly_rain
        .withColumn("previous_month_index", lag("month_index").over(window_spec))
        .withColumn("previous_rainfall", lag("total_rainfall").over(window_spec))
        .withColumn("previous_observations", lag("rain_observations").over(window_spec))
        .withColumn("previous_year", lag("year").over(window_spec))
        .withColumn("previous_month", lag("month").over(window_spec))
    )

    # 6. Identify consecutive months with zero rainfall
    dry_pairs = monthly_rain.filter(
        (col("month_index") == col("previous_month_index") + 1)
        & (col("total_rainfall") == 0)
        & (col("previous_rainfall") == 0)
        & (col("rain_observations") > 0)
        & (col("previous_observations") > 0)
    )

    # 7. Prepare detailed results
    detailed = (
        dry_pairs
        .select(
            "city_name",
            concat(
                lpad(col("previous_month").cast("string"), 2, "0"),
                lit("/"),
                col("previous_year").cast("string")
            ).alias("first_dry_month"),
            concat(
                lpad(col("month").cast("string"), 2, "0"),
                lit("/"),
                col("year").cast("string")
            ).alias("second_dry_month"),
            "previous_rainfall",
            "total_rainfall"
        )
        .orderBy("city_name", "first_dry_month")
    )

    detailed_rows = detailed.collect()

    # 8. Create alphabetical city list
    cities = sorted(set(row["city_name"] for row in detailed_rows))

    # 9. Save detailed dry-month periods
    detailed_path = os.path.join(
        OUTPUT_FOLDER, "consecutive_dry_months_details.csv"
    )

    with open(detailed_path, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow([
            "City",
            "First Dry Month",
            "Second Dry Month",
            "First Month Rainfall",
            "Second Month Rainfall"
        ])

        for row in detailed_rows:
            writer.writerow([
                row["city_name"],
                row["first_dry_month"],
                row["second_dry_month"],
                row["previous_rainfall"],
                row["total_rainfall"]
            ])

    # 10. Save unique city list
    city_path = os.path.join(
        OUTPUT_FOLDER, "cities_with_consecutive_dry_months.csv"
    )

    with open(city_path, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["City"])

        for city in cities:
            writer.writerow([city])

    print("\nTotal cities with consecutive dry months:", len(cities))
    print("Total qualifying two-month periods:", len(detailed_rows))

    print("\nQualifying cities:")
    for city in cities:
        print(city)

    print("\nDetailed results:", detailed_path)
    print("City list:", city_path)
    print("\nREQUIREMENT B COMPLETED!")

finally:
    spark.stop()
