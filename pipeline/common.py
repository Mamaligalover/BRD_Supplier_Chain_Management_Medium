from pathlib import Path

from dotenv import load_dotenv
from pyspark.sql import SparkSession

ROOT = Path(__file__).resolve().parents[1]

load_dotenv(ROOT / ".env")

DATA = ROOT / "data"
RAW = DATA / "raw"
BRONZE = DATA / "bronze"
SILVER = DATA / "silver"
GOLD = DATA / "gold"
QUARANTINE = DATA / "quarantine"

AS_OF = "2026-11-30"
MODEL_VERSION = "risk-v1" 

def get_spark(app_name : str)-> SparkSession:
    spark = (SparkSession.builder
             .appName(app_name)
             .master("local[*]")
             .config("spark.sql.session.timeZone", "UTC")
             .getOrCreate())
    spark.sparkContext.setLogLevel("ERROR")
    return spark
