from pyspark.sql import SparkSession
import os

# ==========================================
# 1. INITIALIZE SPARK
# ==========================================

spark = SparkSession.builder \
    .appName("Team4_Weather_Dataset_Inspection") \
    .master("local[*]") \
    .config("spark.sql.shuffle.partitions", "8") \
    .getOrCreate()

spark.sparkContext.setLogLevel("ERROR")

print("\n" + "=" * 60)
print("       TEAM 4 - WEATHER DATA INSPECTION")
print("=" * 60)


# ==========================================
# 2. DATASET PATHS
# ==========================================

base_path = "data/raw"

files = {
    "Cities": "cities.csv",
    "Hourly Weather": "hourly_data_combined_2010_to_2019.csv",
    "Hourly Units": "hour_units_2010_to_2019.csv"
}


# ==========================================
# 3. INSPECT EACH DATASET
# ==========================================

for dataset_name, filename in files.items():

    file_path = os.path.join(base_path, filename)

    print("\n" + "-" * 60)
    print("DATASET:", dataset_name)
    print("-" * 60)

    if not os.path.exists(file_path):
        print("File not found!")
        continue

    df = spark.read \
        .option("header", "true") \
        .option("inferSchema", "false") \
        .csv(file_path)

    # Display columns
    print("\nCOLUMN NAMES:")
    print(df.columns)

    # Display schema
    print("\nDATA TYPES:")
    df.printSchema()

    # Display sample records
    print("\nFIRST 5 RECORDS:")
    df.show(5, truncate=False)

    # Count records
    print("\nTOTAL RECORDS:")
    print(df.count())


# ==========================================
# 4. INSPECT DAILY DATA DIRECTORY
# ==========================================

daily_path = os.path.join(
    base_path,
    "daily_data_combined_2010_to_2019.csv"
)

print("\n" + "=" * 60)
print("DAILY DATA DIRECTORY INSPECTION")
print("=" * 60)

if os.path.isdir(daily_path):

    for filename in os.listdir(daily_path):
        print("Found:", filename)

else:
    print("Daily data directory not found.")


# ==========================================
# 5. STOP SPARK
# ==========================================

spark.stop()

print("\n" + "=" * 60)
print("DATASET INSPECTION COMPLETED!")
print("=" * 60)