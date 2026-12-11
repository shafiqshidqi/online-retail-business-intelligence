"""Automated test suite for ETL, Star Schema Data Warehouse, RFM, and BI Dashboard KPIs."""
import json
import sqlite3
from pathlib import Path
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = PROJECT_ROOT / "04_DATA_WAREHOUSE" / "retail_dw.db"
CLEAN_CSV = PROJECT_ROOT / "data" / "processed" / "retail_cleaned.csv"
CLEANING_LOG = PROJECT_ROOT / "03_ETL_PIPELINE" / "cleaning_log.json"
RFM_CUST = PROJECT_ROOT / "05_CUSTOMER_INTELLIGENCE" / "rfm_customer_segments.csv"
DASHBOARD_APP = PROJECT_ROOT / "07_BI_DASHBOARD" / "app.py"


@pytest.fixture(scope="module")
def dw_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")
    yield conn
    conn.close()


def test_primary_keys_unique(dw_conn):
    pk_map = {
        "dim_date": "date_key",
        "dim_product": "product_key",
        "dim_customer": "customer_key",
        "dim_geography": "geography_key",
        "fact_sales": "sales_key",
    }
    cur = dw_conn.cursor()
    for tbl, pk in pk_map.items():
        total = cur.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
        distinct = cur.execute(f"SELECT COUNT(DISTINCT {pk}) FROM {tbl}").fetchone()[0]
        assert total > 0, f"{tbl} should not be empty"
        assert total == distinct, f"Duplicate PK detected in {tbl}.{pk}"


def test_foreign_key_integrity(dw_conn):
    cur = dw_conn.cursor()
    violations = cur.execute("PRAGMA foreign_key_check;").fetchall()
    assert len(violations) == 0, f"Foreign key violations: {violations}"
    for fk in ["date_key", "product_key", "customer_key", "geography_key"]:
        nulls = cur.execute(f"SELECT COUNT(*) FROM fact_sales WHERE {fk} IS NULL").fetchone()[0]
        assert nulls == 0, f"NULL values found in fact_sales.{fk}"


def test_revenue_calculation_and_sign_rules(dw_conn):
    cur = dw_conn.cursor()
    mismatch = cur.execute(
        "SELECT COUNT(*) FROM fact_sales WHERE ABS(revenue - (quantity * unit_price)) > 0.01"
    ).fetchone()[0]
    assert mismatch == 0, f"Found {mismatch} rows where revenue != quantity * unit_price"

    neg_gross = cur.execute("SELECT COUNT(*) FROM fact_sales WHERE gross_sales < 0").fetchone()[0]
    neg_cancel = cur.execute("SELECT COUNT(*) FROM fact_sales WHERE cancellation_amount < 0").fetchone()[0]
    assert neg_gross == 0 and neg_cancel == 0


def test_data_types_and_missing_values_policy(dw_conn):
    cur = dw_conn.cursor()
    for col in ["invoice", "stock_code", "invoice_timestamp", "quantity", "unit_price", "transaction_status"]:
        nulls = cur.execute(f"SELECT COUNT(*) FROM fact_sales WHERE {col} IS NULL").fetchone()[0]
        assert nulls == 0, f"Unexpected NULLs in fact_sales.{col}"

    # Unidentified customer_key = -1 must have customer_id IS NULL
    unid = cur.execute("SELECT customer_id FROM dim_customer WHERE customer_key = -1").fetchone()
    assert unid is not None and unid[0] is None


def test_etl_and_dw_aggregation_consistency(dw_conn):
    log = json.loads(CLEANING_LOG.read_text(encoding="utf-8"))
    cur = dw_conn.cursor()
    dw_rows, dw_gross, dw_cancel, dw_ret = cur.execute(
        """
        SELECT
            COUNT(*),
            ROUND(SUM(gross_sales), 2),
            ROUND(SUM(cancellation_amount), 2),
            ROUND(SUM(return_amount), 2)
        FROM fact_sales
        """
    ).fetchone()

    assert dw_rows == log["rows_after_dedup"]
    assert abs(dw_gross - log["financial_summary_gbp"]["gross_sales"]) < 0.05
    assert abs(dw_cancel - log["financial_summary_gbp"]["cancellation_amount"]) < 0.05
    assert abs(dw_ret - log["financial_summary_gbp"]["return_amount"]) < 0.05


def test_rfm_outputs_valid():
    rfm = pd.read_csv(RFM_CUST)
    assert len(rfm) > 0
    assert rfm["customer_id"].isna().sum() == 0
    assert (rfm["Monetary"] > 0).all()
    assert (rfm["Frequency"] >= 1).all()
    assert rfm["R_score"].between(1, 5).all()
    assert rfm["F_score"].between(1, 5).all()
    assert rfm["M_score"].between(1, 5).all()


def test_dashboard_kpi_consistency_with_dw(dw_conn):
    cur = dw_conn.cursor()
    dw_gross, dw_cancel, dw_ret, dw_orders, dw_custs = cur.execute(
        """
        SELECT
            ROUND(SUM(gross_sales), 2),
            ROUND(SUM(cancellation_amount), 2),
            ROUND(SUM(return_amount), 2),
            COUNT(DISTINCT CASE WHEN transaction_status = 'SALE' THEN invoice END),
            COUNT(DISTINCT CASE WHEN transaction_status = 'SALE' AND customer_key != -1 THEN customer_key END)
        FROM fact_sales
        """
    ).fetchone()
    dw_net = round(dw_gross - dw_cancel - dw_ret, 2)

    at = AppTest.from_file(str(DASHBOARD_APP), default_timeout=60)
    at.run()
    assert not at.exception, f"Dashboard raised exception: {at.exception}"

    metrics = {m.label: m.value for m in at.metric}
    assert metrics["Total Net Revenue"] == f"£{dw_net:,.2f}"
    assert metrics["Total Orders (SALE)"] == f"{dw_orders:,}"
    assert metrics["Unique Customers"] == f"{dw_custs:,}"
    assert metrics["Cancellations"] == f"£{dw_cancel:,.2f}"
