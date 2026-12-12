
import os
import csv

from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col, to_timestamp, month, year, avg,
    sum as spark_sum, count, when,
    greatest, least, lit,
    round as spark_round, abs as spark_abs,
    row_number
)
from pyspark.sql.window import Window


# ==================================================
# 1. PROJECT PATHS
# ==================================================

BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

INPUT_FILE = os.path.join(
    BASE_DIR,
    "data",
    "raw",
    "hourly_data_combined_2010_to_2019.csv"
)

OUTPUT_DIR = os.path.join(
    BASE_DIR,
    "results",
    "advanced_insights"
)

os.makedirs(OUTPUT_DIR, exist_ok=True)


# ==================================================
# 2. START SPARK
# ==================================================

spark = (
    SparkSession.builder
    .appName("Ibibo_Advanced_Weather_Insights")
    .master("local[2]")
    .config("spark.driver.memory", "3g")
    .config("spark.sql.shuffle.partitions", "8")
    .config("spark.sql.adaptive.enabled", "true")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("ERROR")

print("\n" + "=" * 60)
print("IBIBO ADVANCED WEATHER INTELLIGENCE")
print("=" * 60)


try:

    # ==================================================
    # 3. READ REQUIRED DATA
    # ==================================================

    print("\n1. Reading weather dataset...")

    df = (
        spark.read
        .option("header", True)
        .option("inferSchema", True)
        .csv(INPUT_FILE)
    )

    required_columns = [
        "city_name",
        "datetime",
        "temperature_2m",
        "rain",
        "relative_humidity_2m",
        "wind_speed_10m"
    ]

    missing_columns = [
        name for name in required_columns
        if name not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required dataset columns: {missing_columns}"
        )

    df = df.select(*required_columns)

    print("Required columns selected successfully.")

    # ==================================================
    # 4. DATA CLEANING
    # ==================================================

    print("\n2. Cleaning required fields...")

    df = (
        df.withColumn(
            "datetime",
            to_timestamp("datetime")
        )
        .withColumn(
            "temperature_2m",
            col("temperature_2m").cast("double")
        )
        .withColumn(
            "rain",
            col("rain").cast("double")
        )
        .withColumn(
            "relative_humidity_2m",
            col("relative_humidity_2m").cast("double")
        )
        .withColumn(
            "wind_speed_10m",
            col("wind_speed_10m").cast("double")
        )
        .filter(
            col("city_name").isNotNull()
            & col("datetime").isNotNull()
            & col("temperature_2m").isNotNull()
            & col("rain").isNotNull()
            & col("relative_humidity_2m").isNotNull()
            & col("wind_speed_10m").isNotNull()
        )
    )

    # ==================================================
    # 5. MONTHLY WEATHER AGGREGATION
    # ==================================================

    print("\n3. Calculating monthly weather statistics...")

    monthly = (
        df
        .withColumn("year", year("datetime"))
        .withColumn("month", month("datetime"))
        .groupBy("city_name", "year", "month")
        .agg(
            avg("temperature_2m").alias("avg_temperature"),
            spark_sum("rain").alias("monthly_rainfall"),
            avg("relative_humidity_2m").alias("avg_humidity"),
            avg("wind_speed_10m").alias("avg_wind_speed"),
            count("*").alias("observations")
        )
    )

    # Average the yearly monthly statistics.
    # Each year contributes one monthly aggregate.

    climate = (
        monthly
        .groupBy("city_name", "month")
        .agg(
            avg("avg_temperature").alias("temperature"),
            avg("monthly_rainfall").alias("rainfall"),
            avg("avg_humidity").alias("humidity"),
            avg("avg_wind_speed").alias("wind_speed"),
            count("*").alias("years_available")
        )
    )

    print("Monthly aggregation completed.")

    # ==================================================
    # 6. FEATURE 1: TRAVEL RISK ALERT SYSTEM
    # ==================================================

    print("\n4. Creating travel risk alerts...")

    risk = (
        climate
        .withColumn(
            "risk_points",
            when(col("rainfall") >= 150, 2).otherwise(0)
            + when(col("temperature") >= 35, 2).otherwise(0)
            + when(col("temperature") <= 5, 2).otherwise(0)
            + when(col("humidity") >= 85, 1).otherwise(0)
            + when(col("wind_speed") >= 40, 2).otherwise(0)
        )
        .withColumn(
            "risk_level",
            when(col("risk_points") >= 4, "High")
            .when(col("risk_points") >= 2, "Moderate")
            .otherwise("Low")
        )
        .withColumn(
            "alert_reason",
            when(
                col("rainfall") >= 150,
                "High average monthly rainfall"
            )
            .when(
                col("temperature") >= 35,
                "High average temperature"
            )
            .when(
                col("temperature") <= 5,
                "Low average temperature"
            )
            .when(
                col("humidity") >= 85,
                "High average humidity"
            )
            .when(
                col("wind_speed") >= 40,
                "High average wind speed"
            )
            .otherwise("No major threshold triggered")
        )
        .select(
            "city_name",
            "month",
            "temperature",
            "rainfall",
            "humidity",
            "wind_speed",
            "risk_points",
            "risk_level",
            "alert_reason",
            "years_available"
        )
        .orderBy(
            col("risk_points").desc(),
            col("city_name"),
            col("month")
        )
    )

    # ==================================================
    # 7. FEATURE 2: WEATHER COMFORT SCORE
    # ==================================================

    print("\n5. Calculating weather comfort scores...")

    comfort = (
        climate

        # Temperature score: ideal temperature is 24°C
        .withColumn(
            "temperature_score",
            greatest(
                lit(0.0),
                lit(100.0)
                - spark_abs(col("temperature") - 24) * 8
            )
        )

        # Rainfall score
        .withColumn(
            "rainfall_score",
            greatest(
                lit(0.0),
                lit(100.0) - col("rainfall") * 0.5
            )
        )

        # Humidity score: preferred humidity is 55%
        .withColumn(
            "humidity_score",
            greatest(
                lit(0.0),
                lit(100.0)
                - spark_abs(col("humidity") - 55) * 2
            )
        )

        # Wind score
        .withColumn(
            "wind_score",
            greatest(
                lit(0.0),
                lit(100.0)
                - greatest(
                    lit(0.0),
                    col("wind_speed") - 15
                ) * 3
            )
        )

        # Weighted overall score
        .withColumn(
            "comfort_score",
            spark_round(
                col("temperature_score") * 0.40
                + col("rainfall_score") * 0.30
                + col("humidity_score") * 0.20
                + col("wind_score") * 0.10,
                2
            )
        )

        .withColumn(
            "comfort_category",
            when(col("comfort_score") >= 80, "Excellent")
            .when(col("comfort_score") >= 65, "Good")
            .when(col("comfort_score") >= 50, "Moderate")
            .otherwise("Less Comfortable")
        )

        .select(
            "city_name",
            "month",
            "temperature",
            "rainfall",
            "humidity",
            "wind_speed",
            "temperature_score",
            "rainfall_score",
            "humidity_score",
            "wind_score",
            "comfort_score",
            "comfort_category",
            "years_available"
        )

        .orderBy(
            col("comfort_score").desc()
        )
    )

    # ==================================================
    # 8. BEST COMFORT MONTH FOR EACH CITY
    # ==================================================

    print("\n6. Finding the best comfort month for each city...")

    window = (
        Window
        .partitionBy("city_name")
        .orderBy(
            col("comfort_score").desc(),
            col("month").asc()
        )
    )

    best_month = (
        comfort
        .withColumn("rank", row_number().over(window))
        .filter(col("rank") == 1)
        .drop("rank")
        .orderBy("city_name")
    )

    # ==================================================
    # 9. SAVE AGGREGATED RESULTS USING PYTHON CSV
    # ==================================================

    def save_csv(dataframe, filename):

        rows = dataframe.collect()

        if not rows:
            print(f"No records found: {filename}")
            return 0

        output_path = os.path.join(
            OUTPUT_DIR,
            filename
        )

        with open(
            output_path,
            "w",
            newline="",
            encoding="utf-8"
        ) as file:

            writer = csv.writer(file)

            writer.writerow(rows[0].asDict().keys())

            for row in rows:
                writer.writerow(row)

        print(f"Saved: {filename}")
        print(f"Records: {len(rows)}")

        return len(rows)

    # ==================================================
    # 10. EXPORT BOTH FEATURES
    # ==================================================

    print("\n7. Exporting results...")

    risk_count = save_csv(
        risk,
        "travel_risk_alerts.csv"
    )

    comfort_count = save_csv(
        comfort,
        "weather_comfort_scores.csv"
    )

    best_count = save_csv(
        best_month,
        "best_comfort_month_by_city.csv"
    )

    # ==================================================
    # 11. FINAL SUMMARY
    # ==================================================

    print("\n" + "=" * 60)
    print("ADVANCED WEATHER ANALYSIS SUMMARY")
    print("=" * 60)

    print(f"Travel risk records: {risk_count}")
    print(f"Comfort score records: {comfort_count}")
    print(f"Best comfort month records: {best_count}")

    print("\nGenerated files:")
    print("1. travel_risk_alerts.csv")
    print("2. weather_comfort_scores.csv")
    print("3. best_comfort_month_by_city.csv")

    print("\nOutput folder:")
    print(OUTPUT_DIR)

    print("\nBOTH ADVANCED FEATURES COMPLETED SUCCESSFULLY!")

    print("=" * 60)

finally:
    spark.stop()
