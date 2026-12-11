"""Seed the SQLite Star Schema Data Warehouse from data/processed/retail_cleaned.csv."""
import sqlite3
import logging
from pathlib import Path
import pandas as pd
import numpy as np

DW_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = DW_DIR.parent
SCHEMA_PATH = DW_DIR / "schema.sql"
DB_PATH = DW_DIR / "retail_dw.db"
CLEAN_CSV = PROJECT_ROOT / "data" / "processed" / "retail_cleaned.csv"

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | dw.seed | %(message)s")
logger = logging.getLogger("dw.seed")


def build_warehouse(csv_path: Path = CLEAN_CSV, db_path: Path = DB_PATH) -> None:
    if not csv_path.exists():
        raise FileNotFoundError(f"Processed CSV not found: {csv_path}. Run ETL pipeline first.")

    logger.info(f"Reading cleaned dataset: {csv_path}")
    df = pd.read_csv(csv_path, low_memory=False)
    df["invoice_date"] = pd.to_datetime(df["invoice_date"])

    conn = sqlite3.connect(db_path)
    try:
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA synchronous = NORMAL;")
        conn.execute("PRAGMA foreign_keys = ON;")

        logger.info(f"Executing schema DDL: {SCHEMA_PATH}")
        schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
        conn.executescript(schema_sql)

        # 1. DIM_DATE
        unique_dates = pd.Series(df["invoice_date"].dt.normalize().unique()).sort_values()
        dim_date = pd.DataFrame({
            "date_key": unique_dates.dt.strftime("%Y%m%d").astype(int),
            "full_date": unique_dates.dt.strftime("%Y-%m-%d"),
            "day": unique_dates.dt.day.astype(int),
            "month": unique_dates.dt.month.astype(int),
            "month_name": unique_dates.dt.strftime("%B"),
            "quarter": unique_dates.dt.quarter.astype(int),
            "year": unique_dates.dt.year.astype(int),
            "day_of_week": unique_dates.dt.dayofweek.astype(int),
            "day_name": unique_dates.dt.strftime("%A"),
            "is_weekend": (unique_dates.dt.dayofweek >= 5).astype(int),
        })
        dim_date.to_sql("dim_date", conn, if_exists="append", index=False)
        logger.info(f"Loaded dim_date: {len(dim_date):,} rows.")

        # 2. DIM_PRODUCT
        desc_mode = (
            df.dropna(subset=["description"])
            .groupby(["stock_code", "description"])
            .size()
            .reset_index(name="cnt")
            .sort_values(["stock_code", "cnt"], ascending=[True, False])
            .drop_duplicates("stock_code")
            .set_index("stock_code")["description"]
        )
        prod_codes = (
            df[["stock_code", "is_non_product_code"]]
            .drop_duplicates("stock_code")
            .sort_values("stock_code")
            .reset_index(drop=True)
        )
        prod_codes["description"] = prod_codes["stock_code"].map(desc_mode)
        prod_codes["is_non_product_code"] = prod_codes["is_non_product_code"].astype(int)
        prod_codes["product_key"] = np.arange(1, len(prod_codes) + 1)
        dim_product = prod_codes[["product_key", "stock_code", "description", "is_non_product_code"]]
        dim_product.to_sql("dim_product", conn, if_exists="append", index=False)
        product_map = dict(zip(dim_product["stock_code"], dim_product["product_key"]))
        logger.info(f"Loaded dim_product: {len(dim_product):,} rows.")

        # 3. DIM_CUSTOMER (-1 for unidentified/NULL customer_id)
        unique_custs = np.sort(df["customer_id"].dropna().astype(int).unique())
        dim_cust_rows = [(-1, None)] + [(i + 1, int(cid)) for i, cid in enumerate(unique_custs)]
        dim_customer = pd.DataFrame(dim_cust_rows, columns=["customer_key", "customer_id"])
        dim_customer.to_sql("dim_customer", conn, if_exists="append", index=False)
        cust_map = {int(cid): i + 1 for i, cid in enumerate(unique_custs)}
        logger.info(f"Loaded dim_customer: {len(dim_customer):,} rows (including -1 Unidentified).")

        # 4. DIM_GEOGRAPHY
        unique_countries = sorted(df["country"].unique())
        dim_geography = pd.DataFrame({
            "geography_key": np.arange(1, len(unique_countries) + 1),
            "country": unique_countries,
        })
        dim_geography.to_sql("dim_geography", conn, if_exists="append", index=False)
        geo_map = dict(zip(dim_geography["country"], dim_geography["geography_key"]))
        logger.info(f"Loaded dim_geography: {len(dim_geography):,} rows.")

        # 5. FACT_SALES
        fact_df = pd.DataFrame({
            "date_key": df["invoice_date"].dt.strftime("%Y%m%d").astype(int),
            "product_key": df["stock_code"].map(product_map).astype(int),
            "customer_key": df["customer_id"].map(lambda x: cust_map[int(x)] if pd.notna(x) else -1).astype(int),
            "geography_key": df["country"].map(geo_map).astype(int),
            "invoice": df["invoice"].astype(str),
            "stock_code": df["stock_code"].astype(str),
            "invoice_timestamp": df["invoice_date"].dt.strftime("%Y-%m-%d %H:%M:%S"),
            "quantity": df["quantity"].astype(int),
            "unit_price": df["unit_price"].astype(float),
            "revenue": df["revenue"].astype(float),
            "gross_sales": df["gross_sales"].astype(float),
            "cancellation_amount": df["cancellation_amount"].astype(float),
            "return_amount": df["return_amount"].astype(float),
            "transaction_status": df["transaction_status"].astype(str),
            "is_cancellation_invoice": df["is_cancellation_invoice"].astype(int),
            "source_sheet": df["_source_sheet"].astype(str) if "_source_sheet" in df.columns else None,
        })
        fact_df.to_sql("fact_sales", conn, if_exists="append", index=False, chunksize=50000)
        conn.commit()
        logger.info(f"Loaded fact_sales: {len(fact_df):,} rows.")
    finally:
        conn.close()


if __name__ == "__main__":
    build_warehouse()
