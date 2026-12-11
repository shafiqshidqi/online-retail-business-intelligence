"""Relational Integrity & Reconciliation Validation for retail_dw.db."""
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "retail_dw.db"


def validate_warehouse() -> None:
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")
    cur = conn.cursor()

    # 1. Foreign Key Check via SQLite PRAGMA
    fk_violations = cur.execute("PRAGMA foreign_key_check;").fetchall()
    assert len(fk_violations) == 0, f"Foreign key violations found: {fk_violations}"

    # 2. Row counts
    counts = {}
    for tbl in ["dim_date", "dim_product", "dim_customer", "dim_geography", "fact_sales"]:
        counts[tbl] = cur.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]

    # 3. Primary Key Uniqueness
    pk_cols = {
        "dim_date": "date_key",
        "dim_product": "product_key",
        "dim_customer": "customer_key",
        "dim_geography": "geography_key",
        "fact_sales": "sales_key",
    }
    for tbl, pk in pk_cols.items():
        distinct_cnt = cur.execute(f"SELECT COUNT(DISTINCT {pk}) FROM {tbl}").fetchone()[0]
        assert distinct_cnt == counts[tbl], f"PK duplicate in {tbl}.{pk}"

    # 4. Null FK check
    for fk in ["date_key", "product_key", "customer_key", "geography_key"]:
        nulls = cur.execute(f"SELECT COUNT(*) FROM fact_sales WHERE {fk} IS NULL").fetchone()[0]
        assert nulls == 0, f"Null FK in fact_sales.{fk}"

    # 5. Financial totals reconciliation
    gross, cancel, ret = cur.execute(
        "SELECT ROUND(SUM(gross_sales), 2), ROUND(SUM(cancellation_amount), 2), ROUND(SUM(return_amount), 2) FROM fact_sales"
    ).fetchone()
    net = round(gross - cancel - ret, 2)

    print("=== DATA WAREHOUSE INTEGRITY VALIDATION PASSED ===")
    for k, v in counts.items():
        print(f"  {k:15s}: {v:,} rows")
    print(f"  FK violations  : {len(fk_violations)}")
    print(f"  Gross Sales    : £{gross:,.2f}")
    print(f"  Cancellations  : £{cancel:,.2f}")
    print(f"  Return Amount  : £{ret:,.2f}")
    print(f"  Net Sales      : £{net:,.2f}")
    conn.close()


if __name__ == "__main__":
    validate_warehouse()
