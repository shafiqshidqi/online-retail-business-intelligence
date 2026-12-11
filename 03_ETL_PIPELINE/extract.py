"""Extract module: reads all worksheets of online_retail_II.xlsx consistently."""
import gc
from pathlib import Path
import openpyxl
import pandas as pd

from config import RAW_EXCEL_PATH, STAGING_DIR, STAGING_RAW_CSV, get_logger

logger = get_logger("etl.extract")


def extract_from_excel(excel_path: Path = RAW_EXCEL_PATH, use_staging_cache: bool = True) -> pd.DataFrame:
    """Extract all worksheets from the Excel workbook, preserving sheet & row provenance."""
    STAGING_DIR.mkdir(parents=True, exist_ok=True)

    if use_staging_cache and STAGING_RAW_CSV.exists():
        logger.info(f"Loading cached raw staging CSV: {STAGING_RAW_CSV}")
        df = pd.read_csv(STAGING_RAW_CSV, low_memory=False)
        if "_source_row_id" not in df.columns:
            df["_source_row_id"] = df.groupby("_source_sheet").cumcount() + 2
        logger.info(f"Extracted {len(df):,} rows from staging cache.")
        return df

    if not excel_path.exists():
        raise FileNotFoundError(f"Source Excel file not found: {excel_path}")

    logger.info(f"Streaming Excel workbook: {excel_path}")
    wb = openpyxl.load_workbook(excel_path, read_only=True, data_only=True)
    dfs = []
    try:
        for sheet_name in wb.sheetnames:
            logger.info(f"Extracting worksheet: {sheet_name}")
            ws = wb[sheet_name]
            rows_iter = ws.iter_rows(values_only=True)
            header = list(next(rows_iter))
            data = list(rows_iter)
            df_sheet = pd.DataFrame(data, columns=header)
            df_sheet["_source_sheet"] = sheet_name
            df_sheet["_source_row_id"] = range(2, len(df_sheet) + 2)
            dfs.append(df_sheet)
            logger.info(f"Worksheet '{sheet_name}': {len(df_sheet):,} rows extracted.")
    finally:
        wb.close()

    df = pd.concat(dfs, ignore_index=True)
    del dfs
    gc.collect()

    df.to_csv(STAGING_RAW_CSV, index=False)
    logger.info(f"Saved combined staging CSV ({len(df):,} rows) to {STAGING_RAW_CSV}")
    return df
