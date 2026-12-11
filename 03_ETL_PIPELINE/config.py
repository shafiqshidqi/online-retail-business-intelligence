"""Configuration for the Online Retail II ETL Pipeline."""
import logging
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_EXCEL_PATH = PROJECT_ROOT / "online_retail_II.xlsx"
STAGING_DIR = PROJECT_ROOT / "data" / "staging"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
ETL_DIR = PROJECT_ROOT / "03_ETL_PIPELINE"
DW_DIR = PROJECT_ROOT / "04_DATA_WAREHOUSE"
DW_DB_PATH = DW_DIR / "retail_dw.db"

STAGING_RAW_CSV = STAGING_DIR / "raw_combined.csv"
PROCESSED_CLEAN_CSV = PROCESSED_DIR / "retail_cleaned.csv"
CLEANING_LOG_JSON = ETL_DIR / "cleaning_log.json"
DATA_QUALITY_REPORT_MD = ETL_DIR / "data_quality_report.md"
TRANSFORMATION_DOCS_MD = ETL_DIR / "transformation_docs.md"

NON_PRODUCT_STOCKCODES = {
    "POST", "DOT", "M", "BANK CHARGES", "AMAZONFEE", "ADJUST", "ADJUST2",
    "C2", "D", "S", "CRUK", "PADS", "B", "TEST001", "TEST002"
}


def get_logger(name: str = "etl_pipeline") -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        logger.setLevel(logging.INFO)
        handler = logging.StreamHandler()
        formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    return logger
