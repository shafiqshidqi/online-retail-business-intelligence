"""Transform module: standardizes, deduplicates, classifies, and validates Online Retail II data."""
import re
from typing import Dict, Tuple, Any
import numpy as np
import pandas as pd

from config import NON_PRODUCT_STOCKCODES, get_logger

logger = get_logger("etl.transform")


def _clean_whitespace(val: Any) -> Any:
    if pd.isna(val):
        return np.nan
    s = re.sub(r"\s+", " ", str(val).strip())
    return s if s else np.nan


def transform_data(df_raw: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """Apply deterministic, documented transformations to raw Online Retail II data."""
    log: Dict[str, Any] = {"raw_rows": int(len(df_raw))}

    df = df_raw.copy()

    # 1. Standardize column names
    rename_map = {
        "Invoice": "invoice",
        "StockCode": "stock_code",
        "Description": "description",
        "Quantity": "quantity",
        "InvoiceDate": "invoice_date",
        "Price": "unit_price",
        "Customer ID": "customer_id",
        "Country": "country",
    }
    df = df.rename(columns=rename_map)

    # 2. Deduplicate exact identical rows across the combined business columns
    business_cols = [
        "invoice", "stock_code", "description", "quantity",
        "invoice_date", "unit_price", "customer_id", "country"
    ]
    before_dedup = len(df)
    df = df.drop_duplicates(subset=business_cols, keep="first").reset_index(drop=True)
    duplicates_removed = before_dedup - len(df)
    log["duplicates_removed"] = int(duplicates_removed)
    log["rows_after_dedup"] = int(len(df))
    logger.info(f"Deduplication: removed {duplicates_removed:,} exact duplicate rows; {len(df):,} rows remaining.")

    # 3. Type conversions & string normalization
    df["invoice"] = df["invoice"].astype(str).str.strip()
    df["stock_code"] = df["stock_code"].astype(str).str.strip()
    df["description"] = df["description"].map(_clean_whitespace)
    df["country"] = df["country"].astype(str).str.strip()
    df["invoice_date"] = pd.to_datetime(df["invoice_date"], errors="coerce")
    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce").astype("int64")
    df["unit_price"] = pd.to_numeric(df["unit_price"], errors="coerce").astype("float64")
    df["customer_id"] = pd.to_numeric(df["customer_id"], errors="coerce").astype("Int64")

    invalid_dates = int(df["invoice_date"].isna().sum())
    log["invalid_dates"] = invalid_dates

    # 4. Flags & Transaction Classification
    is_cancel_prefix = df["invoice"].str.upper().str.startswith("C")
    df["is_cancellation_invoice"] = is_cancel_prefix
    df["has_customer_id"] = df["customer_id"].notna()
    df["has_description"] = df["description"].notna()
    df["is_non_product_code"] = df["stock_code"].str.upper().isin(NON_PRODUCT_STOCKCODES)

    cond_sale = (~is_cancel_prefix) & (df["quantity"] > 0) & (df["unit_price"] > 0)
    cond_cancel = is_cancel_prefix & (df["quantity"] < 0) & (df["unit_price"] > 0)
    cond_return_neg = (~is_cancel_prefix) & (df["quantity"] < 0) & (df["unit_price"] > 0)

    df["transaction_status"] = np.select(
        [cond_sale, cond_cancel, cond_return_neg],
        ["SALE", "CANCELLATION", "RETURN_OR_NEG_QTY"],
        default="INVALID_OR_ZERO_PRICE"
    )

    # 5. Revenue calculations (explicitly separated)
    df["revenue"] = (df["quantity"] * df["unit_price"]).round(4)
    df["gross_sales"] = np.where(df["transaction_status"] == "SALE", df["revenue"], 0.0)
    df["cancellation_amount"] = np.where(df["transaction_status"] == "CANCELLATION", df["revenue"].abs(), 0.0)
    df["return_amount"] = np.where(df["transaction_status"] == "RETURN_OR_NEG_QTY", df["revenue"].abs(), 0.0)

    status_counts = {str(k): int(v) for k, v in df["transaction_status"].value_counts().items()}
    log["transaction_status_counts"] = status_counts

    # 6. Missingness after dedup
    log["missing_customer_id_rows"] = int((~df["has_customer_id"]).sum())
    log["missing_customer_id_pct"] = round(float((~df["has_customer_id"]).mean() * 100), 4)
    log["missing_description_rows"] = int((~df["has_description"]).sum())
    log["missing_description_pct"] = round(float((~df["has_description"]).mean() * 100), 4)

    # 7. Revenue totals
    gross_total = float(df["gross_sales"].sum())
    cancel_total = float(df["cancellation_amount"].sum())
    return_total = float(df["return_amount"].sum())
    net_total = gross_total - cancel_total - return_total

    log["financial_summary_gbp"] = {
        "gross_sales": round(gross_total, 2),
        "cancellation_amount": round(cancel_total, 2),
        "return_amount": round(return_total, 2),
        "net_sales": round(net_total, 2),
    }

    # 8. Outlier documentation (IQR & 99.9th percentile on SALE rows; NOT removed)
    sales_only = df[df["transaction_status"] == "SALE"]
    q1_qty, q3_qty = sales_only["quantity"].quantile([0.25, 0.75])
    iqr_qty = q3_qty - q1_qty
    upper_iqr_qty = float(q3_qty + 1.5 * iqr_qty)
    p999_qty = float(sales_only["quantity"].quantile(0.999))

    q1_rev, q3_rev = sales_only["revenue"].quantile([0.25, 0.75])
    iqr_rev = q3_rev - q1_rev
    upper_iqr_rev = float(q3_rev + 1.5 * iqr_rev)
    p999_rev = float(sales_only["revenue"].quantile(0.999))

    log["outlier_analysis_sale_rows"] = {
        "quantity_iqr_upper_fence": round(upper_iqr_qty, 2),
        "quantity_above_iqr_count": int((sales_only["quantity"] > upper_iqr_qty).sum()),
        "quantity_p999": round(p999_qty, 2),
        "quantity_max": int(sales_only["quantity"].max()),
        "revenue_iqr_upper_fence": round(upper_iqr_rev, 2),
        "revenue_above_iqr_count": int((sales_only["revenue"] > upper_iqr_rev).sum()),
        "revenue_p999": round(p999_rev, 2),
        "revenue_max": round(float(sales_only["revenue"].max()), 2),
        "policy": "Outliers are documented and retained because wholesale/bulk orders are legitimate in B2B/online retail."
    }

    logger.info(
        f"Transform complete | Gross Sales: £{gross_total:,.2f} | Cancellations: £{cancel_total:,.2f} | Net Sales: £{net_total:,.2f}"
    )
    return df, log
