
import os
import sys
import csv

os.environ["PYSPARK_PYTHON"] = sys.executable
os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable

from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col, trim, to_timestamp, year, month, avg, sum as spark_sum,
    countDistinct, when, abs as spark_abs, lit, row_number
)
from pyspark.sql.window import Window

INPUT_FILE = "data/raw/hourly_data_combined_2010_to_2019.csv"
OUTPUT_FOLDER = "results/industry_analysis"

os.makedirs(OUTPUT_FOLDER, exist_ok=True)

MONTH_NAMES = {
    1: "January", 2: "February", 3: "March",
    4: "April", 5: "May", 6: "June",
    7: "July", 8: "August", 9: "September",
    10: "October", 11: "November", 12: "December"
}

spark = (
    SparkSession.builder
    .appName("Team4_Travel_Weather_Analysis")
    .master("local[2]")
    .config("spark.driver.memory", "3g")
    .config("spark.sql.shuffle.partitions", "8")
    .config("spark.sql.adaptive.enabled", "true")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("ERROR")

try:
    print("\n===== IBIBO TRAVEL WEATHER RECOMMENDATION =====")

    # 1. Load required weather columns
    df = (
        spark.read
        .option("header", True)
        .option("inferSchema", False)
        .csv(INPUT_FILE)
        .select(
            "city_name", "datetime",
            "temperature_2m", "rain"
        )
    )

    # 2. Convert data types
    df = (
        df.withColumn("city_name", trim(col("city_name")))
          .withColumn("datetime", to_timestamp(col("datetime")))
          .withColumn("temperature_2m", col("temperature_2m").cast("double"))
          .withColumn("rain", col("rain").cast("double"))
    )

    # 3. Remove invalid observations
    df = df.filter(
        col("city_name").isNotNull()
        & col("datetime").isNotNull()
        & col("temperature_2m").isNotNull()
        & col("rain").isNotNull()
        & (col("rain") >= 0)
    )

    # 4. Calculate monthly statistics for every year
    yearly_monthly = (
        df.groupBy(
            "city_name",
            year("datetime").alias("year"),
            month("datetime").alias("month")
        )
        .agg(
            avg("temperature_2m").alias("yearly_avg_temperature"),
            spark_sum("rain").alias("yearly_total_rainfall")
        )
    )

    # 5. Average monthly conditions across all years
    monthly_summary = (
        yearly_monthly
        .groupBy("city_name", "month")
        .agg(
            avg("yearly_avg_temperature").alias("average_temperature"),
            avg("yearly_total_rainfall").alias("average_monthly_rainfall"),
            countDistinct("year").alias("years_available")
        )
    )

    # 6. Identify months in the preferred temperature range
    monthly_summary = (
        monthly_summary
        .withColumn(
            "temperature_suitable",
            when(
                col("average_temperature").between(18, 30), 1
            ).otherwise(0)
        )
        .withColumn(
            "temperature_distance",
            when(col("average_temperature") < 18,
                 18 - col("average_temperature"))
            .when(col("average_temperature") > 30,
                  col("average_temperature") - 30)
            .otherwise(0)
        )
    )

    # 7. Rank months for each city
    window_spec = (
        Window.partitionBy("city_name")
        .orderBy(
            col("temperature_suitable").desc(),
            when(
                col("temperature_suitable") == 1,
                col("average_monthly_rainfall")
            ).otherwise(col("temperature_distance")).asc(),
            col("average_monthly_rainfall").asc(),
            col("month").asc()
        )
    )

    ranked = (
        monthly_summary
        .withColumn("rank", row_number().over(window_spec))
    )

    # 8. Get best month for each city
    recommendations = (
        ranked
        .filter(col("rank") == 1)
        .select(
            "city_name",
            "month",
            "average_temperature",
            "average_monthly_rainfall",
            "years_available",
            "temperature_suitable"
        )
        .orderBy("city_name")
    )

    # 9. Collect small result tables
    recommendation_rows = recommendations.collect()
    monthly_rows = (
        monthly_summary.orderBy("city_name", "month").collect()
    )

    # 10. Save recommendations
    recommendation_path = os.path.join(
        OUTPUT_FOLDER, "best_travel_month_by_city.csv"
    )

    with open(
        recommendation_path, "w",
        newline="", encoding="utf-8"
    ) as file:
        writer = csv.writer(file)
        writer.writerow([
            "City", "Recommended Month",
            "Average Temperature (C)",
            "Average Monthly Rainfall (mm)",
            "Years Available", "Recommendation Basis"
        ])

        for row in recommendation_rows:
            writer.writerow([
                row["city_name"],
                MONTH_NAMES[row["month"]],
                round(row["average_temperature"], 2),
                round(row["average_monthly_rainfall"], 2),
                row["years_available"],
                "Comfortable temperature"
                if row["temperature_suitable"] == 1
                else "Closest available temperature to preferred range"
            ])

    # 11. Save monthly comparison
    monthly_path = os.path.join(
        OUTPUT_FOLDER, "monthly_city_weather_analysis.csv"
    )

    with open(
        monthly_path, "w",
        newline="", encoding="utf-8"
    ) as file:
        writer = csv.writer(file)
        writer.writerow([
            "City", "Month",
            "Average Temperature (C)",
            "Average Monthly Rainfall (mm)",
            "Years Available"
        ])

        for row in monthly_rows:
            writer.writerow([
                row["city_name"],
                MONTH_NAMES[row["month"]],
                round(row["average_temperature"], 2),
                round(row["average_monthly_rainfall"], 2),
                row["years_available"]
            ])

    print("\nCities analyzed:", len(recommendation_rows))

    print("\nSample travel recommendations:")
    for row in recommendation_rows[:10]:
        print(
            row["city_name"],
            MONTH_NAMES[row["month"]],
            round(row["average_temperature"], 2), "C",
            round(row["average_monthly_rainfall"], 2), "mm"
        )

    print("\nRecommendation file:", recommendation_path)
    print("Monthly analysis file:", monthly_path)
    print("\nINDUSTRY ANALYSIS COMPLETED!")

finally:
    spark.stop()
