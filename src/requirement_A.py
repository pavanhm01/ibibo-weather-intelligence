
import os
import sys
import csv

os.environ["PYSPARK_PYTHON"] = sys.executable
os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable

from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col, trim, to_timestamp, month, hour, avg,
    row_number, format_string
)
from pyspark.sql.window import Window

INPUT_FILE = "data/raw/hourly_data_combined_2010_to_2019.csv"
OUTPUT_FOLDER = "results/requirement_A"

os.makedirs(OUTPUT_FOLDER, exist_ok=True)

# Select the required month (1 to 12)
selected_month = int(input("Enter month number (1-12): "))

if selected_month < 1 or selected_month > 12:
    raise ValueError("Month must be between 1 and 12.")

spark = (
    SparkSession.builder
    .appName("Team4_Requirement_A")
    .master("local[2]")
    .config("spark.driver.memory", "3g")
    .config("spark.sql.shuffle.partitions", "8")
    .config("spark.sql.adaptive.enabled", "true")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("ERROR")

try:
    print("\n===== REQUIREMENT A: COOLEST TIMESLOT =====")

    df = (
        spark.read
        .option("header", True)
        .option("inferSchema", False)
        .csv(INPUT_FILE)
    )

    df = (
        df.withColumn("city_name", trim(col("city_name")))
          .withColumn("datetime", to_timestamp(col("datetime")))
          .withColumn("temperature_2m", col("temperature_2m").cast("double"))
    )

    # Filter selected month across all years
    monthly_df = df.filter(
        (month(col("datetime")) == selected_month)
        & col("temperature_2m").isNotNull()
        & col("city_name").isNotNull()
    )

    # Calculate average temperature for each city and hour
    hourly_avg = (
        monthly_df
        .withColumn("hour", hour(col("datetime")))
        .groupBy("city_name", "hour")
        .agg(avg("temperature_2m").alias("average_temperature"))
    )

    # Select the coolest hour for each city
    window_spec = Window.partitionBy("city_name").orderBy(
        col("average_temperature").asc(),
        col("hour").asc()
    )

    result = (
        hourly_avg
        .withColumn("rank", row_number().over(window_spec))
        .filter(col("rank") == 1)
        .select(
            "city_name",
            format_string(
                "%02d:00-%02d:00",
                col("hour"),
                (col("hour") + 1) % 24
            ).alias("recommended_timeslot"),
            col("average_temperature")
        )
        .orderBy("city_name")
    )

    rows = result.collect()

    output_path = os.path.join(
        OUTPUT_FOLDER,
        "coolest_timeslot_by_city.csv"
    )

    with open(output_path, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow([
            "City",
            "Recommended Timeslot",
            "Average Temperature"
        ])

        for row in rows:
            writer.writerow([
                row["city_name"],
                row["recommended_timeslot"],
                round(row["average_temperature"], 2)
            ])

    print("\nSelected month:", selected_month)
    print("Cities analyzed:", len(rows))

    print("\nSample recommendations:")
    for row in rows[:10]:
        print(
            row["city_name"],
            row["recommended_timeslot"],
            round(row["average_temperature"], 2)
        )

    print("\nResults saved:", output_path)
    print("\nREQUIREMENT A COMPLETED!")

finally:
    spark.stop()
