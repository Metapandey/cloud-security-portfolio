# Databricks notebook source
# Medallion pipeline on synthetic sales data: bronze (raw) -> silver (clean) -> gold (business).
# Run on a cluster that can reach the lake through the Unity Catalog access connector.
# Everything below uses made up data. Replace the paths and schema with your own source.

# COMMAND ----------

dbutils.widgets.text("storage_account", "stcontosodata")
dbutils.widgets.text("source_folder", "sales")
storage = dbutils.widgets.get("storage_account")
source = dbutils.widgets.get("source_folder")

BRONZE = f"abfss://bronze@{storage}.dfs.core.windows.net/{source}"
SILVER = f"abfss://silver@{storage}.dfs.core.windows.net/{source}"
GOLD = f"abfss://gold@{storage}.dfs.core.windows.net/{source}"

# COMMAND ----------
# MAGIC %md
# MAGIC ## Lab only: create a few synthetic raw rows so the pipeline has something to read

# COMMAND ----------

from pyspark.sql import functions as F

raw_rows = [
    ("1001", "2026-01-05", "EMEA", "A-10", "3", "19.99"),
    ("1002", "2026-01-05", "EMEA", "A-11", "1", "49.50"),
    ("1003", "2026-01-06", "APAC", "A-10", "2", "19.99"),
    ("1003", "2026-01-06", "APAC", "A-10", "2", "19.99"),   # duplicate on purpose
    ("1004", "2026-01-06", "AMER", "A-12", "-4", "5.00"),    # bad quantity on purpose
    ("1005", "not-a-date", "AMER", "A-12", "1", "5.00"),     # bad date on purpose
]
(spark.createDataFrame(raw_rows, ["order_id", "order_date", "region", "sku", "quantity", "unit_price"])
    .write.mode("overwrite").option("header", True).csv(f"{BRONZE}/landing"))

# COMMAND ----------
# MAGIC %md
# MAGIC ## Bronze: keep the data as received, add lineage columns

# COMMAND ----------

bronze_df = (
    spark.read.option("header", True).csv(f"{BRONZE}/landing")
    .withColumn("_ingested_at", F.current_timestamp())
    .withColumn("_source_file", F.col("_metadata.file_path"))
)
bronze_df.write.format("delta").mode("append").save(f"{BRONZE}/delta")

# COMMAND ----------
# MAGIC %md
# MAGIC ## Silver: types, de-duplication and quality rules. Rejected rows go to quarantine.

# COMMAND ----------

b = spark.read.format("delta").load(f"{BRONZE}/delta")

typed = (
    b.withColumn("order_date", F.to_date("order_date", "yyyy-MM-dd"))
     .withColumn("quantity", F.col("quantity").cast("int"))
     .withColumn("unit_price", F.col("unit_price").cast("decimal(10,2)"))
)

is_valid = (
    F.col("order_id").isNotNull()
    & F.col("order_date").isNotNull()
    & (F.col("quantity") > 0)
    & (F.col("unit_price") >= 0)
)

valid = typed.filter(is_valid).dropDuplicates(["order_id", "sku"])
rejected = typed.filter(~is_valid).withColumn("_rejected_at", F.current_timestamp())

valid.write.format("delta").mode("overwrite").save(f"{SILVER}/orders")
rejected.write.format("delta").mode("append").save(f"{SILVER}/orders_quarantine")

# COMMAND ----------
# MAGIC %md
# MAGIC ## Gold: aggregate that analysts and Power BI read

# COMMAND ----------

s = spark.read.format("delta").load(f"{SILVER}/orders")

daily_sales = (
    s.withColumn("revenue", F.col("quantity") * F.col("unit_price"))
     .groupBy("order_date", "region")
     .agg(F.sum("revenue").alias("revenue"), F.countDistinct("order_id").alias("orders"))
)
daily_sales.write.format("delta").mode("overwrite").save(f"{GOLD}/daily_sales")

display(daily_sales.orderBy("order_date", "region"))
