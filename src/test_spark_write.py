
import os
import sys

os.environ["PYSPARK_PYTHON"] = sys.executable
os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable

from pyspark.sql import SparkSession

spark = (
    SparkSession.builder
    .appName("Spark_Write_Test")
    .master("local[2]")
    .config("spark.driver.memory", "3g")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("ERROR")

try:
    test_df = spark.range(10)

    test_df.write.mode("overwrite").csv(
        "C:/hadoop/spark_write_test",
        header=True
    )

    print("SUCCESS: Spark CSV writing works!")

except Exception as error:
    print("FAILED:", str(error))

finally:
    spark.stop()
