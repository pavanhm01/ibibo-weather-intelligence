import os
import sys
import csv

# ==========================================
# 1. CONFIGURE PYTHON FOR SPARK
# ==========================================

os.environ["PYSPARK_PYTHON"] = sys.executable
os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable

from pyspark.sql import SparkSession
from pyspark.sql.functions import col, when, trim, count, sum as spark_sum

# ==========================================
# 2. INITIALIZE SPARK
# ==========================================

spark = SparkSession.builder \
    .appName("Team4_Fill_Rate_Analysis") \
    .master("local[*]") \
    .config("spark.pyspark.python", sys.executable) \
    .config("spark.sql.shuffle.partitions", "8") \
    .getOrCreate()

spark.sparkContext.setLogLevel("ERROR")

print("\n========== TEAM 4 FILL RATE ANALYSIS ==========")

# ==========================================
# 3. LOAD DATASET
# ==========================================

file_path = "data/raw/hourly_data_combined_2010_to_2019.csv"

df = spark.read \
    .option("header", True) \
    .option("inferSchema", False) \
    .csv(file_path)

print("Dataset Loaded Successfully!")

# ==========================================
# 4. CALCULATE ALL STATISTICS IN ONE SCAN
# ==========================================

print("\nCalculating Fill Rates...")

expressions = [
    count("*").alias("total_records")
]

for index, column_name in enumerate(df.columns):

    expressions.append(
        spark_sum(
            when(
                col(column_name).isNotNull() &
                (trim(col(column_name)) != ""),
                1
            ).otherwise(0)
        ).alias(f"valid_{index}")
    )

stats = df.agg(*expressions).first()

total_records = stats["total_records"]
total_columns = len(df.columns)

print("\nTotal Records:", total_records)
print("Total Columns:", total_columns)

# ==========================================
# 5. GENERATE FILL RATE RESULTS
# ==========================================

results = []

for index, column_name in enumerate(df.columns):

    valid = int(stats[f"valid_{index}"] or 0)

    missing = total_records - valid

    fill_rate = round(
        (valid / total_records) * 100, 2
    ) if total_records else 0

    results.append([
        column_name,
        total_records,
        valid,
        missing,
        fill_rate
    ])

# ==========================================
# 6. DISPLAY RESULTS
# ==========================================

print("\n========== FILL RATE REPORT ==========")

print(
    f"{'COLUMN':<40}"
    f"{'VALID':>12}"
    f"{'MISSING':>12}"
    f"{'FILL RATE':>14}"
)

print("-" * 78)

for row in results:

    print(
        f"{row[0]:<40}"
        f"{row[2]:>12}"
        f"{row[3]:>12}"
        f"{row[4]:>13}%"
    )

# ==========================================
# 7. SAVE CSV REPORT
# ==========================================

output_dir = "results/fill_rate"

os.makedirs(output_dir, exist_ok=True)

output_file = os.path.join(
    output_dir,
    "fill_rate_report.csv"
)

with open(output_file, "w", newline="", encoding="utf-8") as file:

    writer = csv.writer(file)

    writer.writerow([
        "Column_Name",
        "Total_Records",
        "Valid_Records",
        "Missing_Records",
        "Fill_Rate_Percentage"
    ])

    writer.writerows(results)

# ==========================================
# 8. FINAL SUMMARY
# ==========================================

print("\n========== ANALYSIS SUMMARY ==========")

print("Total Records:", total_records)
print("Total Columns:", total_columns)
print("Columns Analyzed:", len(results))
print("Report:", output_file)

print("\nFILL RATE ANALYSIS COMPLETED SUCCESSFULLY!")

# ==========================================
# 9. STOP SPARK
# ==========================================

spark.stop()