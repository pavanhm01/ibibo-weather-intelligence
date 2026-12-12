
from pyspark.sql import SparkSession
from pyspark.sql.functions import col

# ==========================================
# 1. SPARK INITIALIZATION
# ==========================================

spark = SparkSession.builder \
    .appName("Team4_Data_Model") \
    .master("local[*]") \
    .getOrCreate()

spark.sparkContext.setLogLevel("ERROR")

print("\n========== DATA MODEL CREATION ==========")

# ==========================================
# 2. LOAD DATASETS
# ==========================================

cities_path = "data/raw/cities.csv"
weather_path = "data/raw/hourly_data_combined_2010_to_2019.csv"

cities = spark.read \
    .option("header", True) \
    .csv(cities_path)

weather = spark.read \
    .option("header", True) \
    .csv(weather_path)

# ==========================================
# 3. CONVERT DATA TYPES
# ==========================================

cities = cities.withColumn(
    "latitude", col("latitude").cast("double")
).withColumn(
    "longitude", col("longitude").cast("double")
)

weather = weather.withColumn(
    "datetime", col("datetime").cast("timestamp")
).withColumn(
    "temperature_2m", col("temperature_2m").cast("double")
).withColumn(
    "relative_humidity_2m",
    col("relative_humidity_2m").cast("double")
).withColumn(
    "rain", col("rain").cast("double")
).withColumn(
    "precipitation", col("precipitation").cast("double")
)

# ==========================================
# 4. CREATE RELATIONSHIP
# ==========================================

joined_data = weather.join(
    cities,
    on="city_name",
    how="inner"
)

# ==========================================
# 5. DISPLAY DATA MODEL
# ==========================================

print("\nCITIES TABLE")
cities.printSchema()

print("\nHOURLY WEATHER TABLE")
weather.printSchema()

print("\nRELATIONSHIP: CITY + WEATHER")

print("Cities Records:", cities.count())

print("Weather Records:", weather.count())

print("Joined Records:", joined_data.count())

# ==========================================
# 6. CHECK UNMATCHED CITIES
# ==========================================

unmatched = weather.join(
    cities.select("city_name"),
    on="city_name",
    how="left_anti"
)

print("\nUnmatched Weather Records:", unmatched.count())

print("\nDATA MODEL COMPLETED!")

spark.stop()
