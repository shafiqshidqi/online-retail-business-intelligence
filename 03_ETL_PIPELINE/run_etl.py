"""Main entrypoint for the Online Retail II ETL pipeline."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from config import get_logger
from extract import extract_from_excel
from transform import transform_data
from load import load_outputs

logger = get_logger("etl.main")


def run_etl(use_staging_cache: bool = True) -> None:
    logger.info("Starting ETL Pipeline...")
    df_raw = extract_from_excel(use_staging_cache=use_staging_cache)
    df_clean, cleaning_log = transform_data(df_raw)
    load_outputs(df_clean, cleaning_log)
    logger.info("ETL Pipeline completed successfully.")


if __name__ == "__main__":
    run_etl(use_staging_cache=True)
