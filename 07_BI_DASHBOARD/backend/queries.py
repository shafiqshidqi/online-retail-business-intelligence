"""Parameterized SQLite Data Warehouse & RFM queries for the BI API."""
import json
import re
from functools import lru_cache
from typing import Any, Dict, List, Optional, Tuple
import pandas as pd

from .database import (
    CLEANING_LOG_PATH,
    KMEANS_EVAL_PATH,
    RFM_CUST_PATH,
    RFM_SUM_PATH,
    get_db_connection,
)

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

ALLOWED_SORT_COLUMNS = {
    "invoice": "f.invoice",
    "invoice_timestamp": "f.invoice_timestamp",
    "stock_code": "p.stock_code",
    "country": "g.country",
    "quantity": "f.quantity",
    "unit_price": "f.unit_price",
    "revenue": "f.revenue",
    "transaction_status": "f.transaction_status",
}


def _validate_date(d: Optional[str]) -> Optional[str]:
    if not d:
        return None
    d = d.strip()
    if not DATE_RE.match(d):
        raise ValueError(f"Invalid date format '{d}'. Expected YYYY-MM-DD.")
    return d


def _build_where(
    start_date: Optional[str],
    end_date: Optional[str],
    countries: Optional[List[str]],
    product_kw: Optional[str],
    exclude_non_product: bool,
) -> Tuple[str, List[Any]]:
    clauses = ["1=1"]
    params: List[Any] = []

    sd = _validate_date(start_date)
    ed = _validate_date(end_date)
    if sd:
        clauses.append("d.full_date >= ?")
        params.append(sd)
    if ed:
        clauses.append("d.full_date <= ?")
        params.append(ed)
    if countries:
        clean_countries = [c.strip() for c in countries if c.strip()]
        if clean_countries:
            placeholders = ",".join(["?"] * len(clean_countries))
            clauses.append(f"g.country IN ({placeholders})")
            params.extend(clean_countries)
    if product_kw and product_kw.strip():
        kw = f"%{product_kw.strip().upper()}%"
        clauses.append("(UPPER(p.stock_code) LIKE ? OR UPPER(COALESCE(p.description, '')) LIKE ?)")
        params.extend([kw, kw])
    if exclude_non_product:
        clauses.append("p.is_non_product_code = 0")

    return " AND ".join(clauses), params


@lru_cache(maxsize=1)
def _load_rfm_frames() -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    rfm_cust = pd.read_csv(RFM_CUST_PATH)
    rfm_sum = pd.read_csv(RFM_SUM_PATH)
    km_eval = pd.read_csv(KMEANS_EVAL_PATH)
    return rfm_cust, rfm_sum, km_eval


def get_health() -> Dict[str, Any]:
    with get_db_connection() as conn:
        cnt = conn.execute("SELECT COUNT(*) FROM fact_sales").fetchone()[0]
    return {"status": "ok", "database_connected": True, "fact_sales_rows": int(cnt)}


def get_metadata() -> Dict[str, Any]:
    with get_db_connection() as conn:
        row = conn.execute("SELECT MIN(full_date), MAX(full_date) FROM dim_date").fetchone()
        min_date, max_date = row[0], row[1]
        total_rows = conn.execute("SELECT COUNT(*) FROM fact_sales").fetchone()[0]
        countries = [r[0] for r in conn.execute("SELECT country FROM dim_geography ORDER BY country").fetchall()]
        years = [int(r[0]) for r in conn.execute("SELECT DISTINCT year FROM dim_date ORDER BY year").fetchall()]
        statuses = [
            r[0]
            for r in conn.execute("SELECT DISTINCT transaction_status FROM fact_sales ORDER BY transaction_status").fetchall()
        ]

    last_refresh = "Unavailable"
    if CLEANING_LOG_PATH.exists():
        log_data = json.loads(CLEANING_LOG_PATH.read_text(encoding="utf-8"))
        last_refresh = log_data.get("etl_run_utc", "Unavailable")

    _, rfm_sum, _ = _load_rfm_frames()
    return {
        "system_name": "Retail Sales & Customer Intelligence System",
        "subtitle": "Integrated Business Intelligence for Sales Performance Monitoring and Customer Segmentation",
        "min_date": min_date,
        "max_date": max_date,
        "last_data_refresh": last_refresh,
        "total_fact_rows": int(total_rows),
        "countries": countries,
        "years": years,
        "rfm_segments": rfm_sum["Segment"].tolist(),
        "transaction_statuses": ["ALL"] + statuses,
    }


def get_monitoring_data(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    countries: Optional[List[str]] = None,
    product_kw: Optional[str] = None,
    exclude_non_product: bool = False,
) -> Dict[str, Any]:
    countries_key = tuple(sorted(c.strip() for c in countries if c.strip())) if countries else None
    kw_key = product_kw.strip() if product_kw and product_kw.strip() else None
    return _get_monitoring_data_cached(start_date, end_date, countries_key, kw_key, exclude_non_product)


@lru_cache(maxsize=64)
def _get_monitoring_data_cached(
    start_date: Optional[str],
    end_date: Optional[str],
    countries: Optional[Tuple[str, ...]],
    product_kw: Optional[str],
    exclude_non_product: bool,
) -> Dict[str, Any]:
    where_sql, params = _build_where(start_date, end_date, countries, product_kw, exclude_non_product)

    with get_db_connection() as conn:
        kpi_sql = f"""
        SELECT
            ROUND(COALESCE(SUM(f.gross_sales), 0), 2) AS gross_sales,
            ROUND(COALESCE(SUM(f.cancellation_amount), 0), 2) AS cancellations,
            ROUND(COALESCE(SUM(f.return_amount), 0), 2) AS returns,
            ROUND(COALESCE(SUM(f.gross_sales) - SUM(f.cancellation_amount) - SUM(f.return_amount), 0), 2) AS net_revenue,
            COUNT(DISTINCT CASE WHEN f.transaction_status = 'SALE' THEN f.invoice END) AS total_orders,
            COUNT(DISTINCT CASE WHEN f.transaction_status = 'SALE' AND f.customer_key != -1 THEN f.customer_key END) AS unique_customers,
            COALESCE(SUM(CASE WHEN f.transaction_status = 'SALE' THEN f.quantity ELSE 0 END), 0) AS units_sold
        FROM fact_sales f
        JOIN dim_date d ON f.date_key = d.date_key
        JOIN dim_product p ON f.product_key = p.product_key
        JOIN dim_geography g ON f.geography_key = g.geography_key
        WHERE {where_sql}
        """
        k = dict(conn.execute(kpi_sql, params).fetchone())
        orders = int(k["total_orders"])
        gross = float(k["gross_sales"])
        net = float(k["net_revenue"])
        cancels = float(k["cancellations"])
        k["net_aov"] = round(net / orders, 2) if orders > 0 else 0.0
        k["gross_aov"] = round(gross / orders, 2) if orders > 0 else 0.0
        k["cancellation_rate_pct"] = round(cancels / gross * 100, 2) if gross > 0 else 0.0

        trend_sql = f"""
        SELECT
            printf('%04d-%02d', d.year, d.month) AS year_month,
            d.year,
            d.month,
            ROUND(SUM(f.gross_sales), 2) AS gross_sales,
            ROUND(SUM(f.cancellation_amount), 2) AS cancellations,
            ROUND(SUM(f.gross_sales) - SUM(f.cancellation_amount) - SUM(f.return_amount), 2) AS net_revenue,
            COUNT(DISTINCT CASE WHEN f.transaction_status = 'SALE' THEN f.invoice END) AS orders
        FROM fact_sales f
        JOIN dim_date d ON f.date_key = d.date_key
        JOIN dim_product p ON f.product_key = p.product_key
        JOIN dim_geography g ON f.geography_key = g.geography_key
        WHERE {where_sql}
        GROUP BY d.year, d.month
        ORDER BY d.year, d.month
        """
        monthly_trend = [dict(r) for r in conn.execute(trend_sql, params).fetchall()]

        top_prod_sql = f"""
        SELECT
            p.stock_code,
            COALESCE(p.description, 'N/A (Missing Description)') AS description,
            ROUND(SUM(f.gross_sales) - SUM(f.cancellation_amount) - SUM(f.return_amount), 2) AS net_revenue,
            ROUND(SUM(f.gross_sales), 2) AS gross_sales,
            SUM(CASE WHEN f.transaction_status = 'SALE' THEN f.quantity ELSE 0 END) AS units_sold,
            COUNT(DISTINCT CASE WHEN f.transaction_status = 'SALE' THEN f.invoice END) AS unique_invoices
        FROM fact_sales f
        JOIN dim_date d ON f.date_key = d.date_key
        JOIN dim_product p ON f.product_key = p.product_key
        JOIN dim_geography g ON f.geography_key = g.geography_key
        WHERE {where_sql} AND f.transaction_status IN ('SALE', 'CANCELLATION')
        GROUP BY p.product_key, p.stock_code, p.description
        ORDER BY net_revenue DESC
        LIMIT 10
        """
        top_products = [dict(r) for r in conn.execute(top_prod_sql, params).fetchall()]

        top_geo_sql = f"""
        SELECT
            g.country,
            ROUND(SUM(f.gross_sales) - SUM(f.cancellation_amount) - SUM(f.return_amount), 2) AS net_revenue,
            COUNT(DISTINCT CASE WHEN f.transaction_status = 'SALE' THEN f.invoice END) AS orders,
            COUNT(DISTINCT CASE WHEN f.transaction_status = 'SALE' AND f.customer_key != -1 THEN f.customer_key END) AS unique_customers
        FROM fact_sales f
        JOIN dim_date d ON f.date_key = d.date_key
        JOIN dim_product p ON f.product_key = p.product_key
        JOIN dim_geography g ON f.geography_key = g.geography_key
        WHERE {where_sql}
        GROUP BY g.country
        ORDER BY net_revenue DESC
        LIMIT 10
        """
        top_countries = [dict(r) for r in conn.execute(top_geo_sql, params).fetchall()]

    return {
        "kpis": k,
        "monthly_trend": monthly_trend,
        "top_products": top_products,
        "top_countries": top_countries,
    }


def get_analysis_data(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    countries: Optional[List[str]] = None,
    product_kw: Optional[str] = None,
    exclude_non_product: bool = False,
    segments: Optional[List[str]] = None,
) -> Dict[str, Any]:
    countries_key = tuple(sorted(c.strip() for c in countries if c.strip())) if countries else None
    seg_key = tuple(sorted(s.strip() for s in segments if s.strip())) if segments else None
    kw_key = product_kw.strip() if product_kw and product_kw.strip() else None
    return _get_analysis_data_cached(start_date, end_date, countries_key, kw_key, exclude_non_product, seg_key)


@lru_cache(maxsize=64)
def _get_analysis_data_cached(
    start_date: Optional[str],
    end_date: Optional[str],
    countries: Optional[Tuple[str, ...]],
    product_kw: Optional[str],
    exclude_non_product: bool,
    segments: Optional[Tuple[str, ...]],
) -> Dict[str, Any]:
    where_sql, params = _build_where(start_date, end_date, countries, product_kw, exclude_non_product)

    with get_db_connection() as conn:
        # 1. Sales Analysis: By Month & By Year
        monthly_sql = f"""
        SELECT
            printf('%04d-%02d', d.year, d.month) AS year_month,
            d.year,
            d.month,
            ROUND(SUM(f.gross_sales) - SUM(f.cancellation_amount) - SUM(f.return_amount), 2) AS net_revenue,
            ROUND(SUM(f.gross_sales), 2) AS gross_sales,
            COUNT(DISTINCT CASE WHEN f.transaction_status = 'SALE' THEN f.invoice END) AS orders
        FROM fact_sales f
        JOIN dim_date d ON f.date_key = d.date_key
        JOIN dim_product p ON f.product_key = p.product_key
        JOIN dim_geography g ON f.geography_key = g.geography_key
        WHERE {where_sql}
        GROUP BY d.year, d.month
        ORDER BY d.year, d.month
        """
        sales_by_month = [dict(r) for r in conn.execute(monthly_sql, params).fetchall()]
        for row in sales_by_month:
            row["aov"] = round(row["net_revenue"] / row["orders"], 2) if row["orders"] > 0 else 0.0

        yearly_sql = f"""
        SELECT
            d.year,
            ROUND(SUM(f.gross_sales) - SUM(f.cancellation_amount) - SUM(f.return_amount), 2) AS net_revenue,
            ROUND(SUM(f.gross_sales), 2) AS gross_sales,
            ROUND(SUM(f.cancellation_amount), 2) AS cancellations,
            COUNT(DISTINCT CASE WHEN f.transaction_status = 'SALE' THEN f.invoice END) AS orders
        FROM fact_sales f
        JOIN dim_date d ON f.date_key = d.date_key
        JOIN dim_product p ON f.product_key = p.product_key
        JOIN dim_geography g ON f.geography_key = g.geography_key
        WHERE {where_sql}
        GROUP BY d.year
        ORDER BY d.year
        """
        sales_by_year = [dict(r) for r in conn.execute(yearly_sql, params).fetchall()]
        total_net = sum(r["net_revenue"] for r in sales_by_year) or 1.0
        for row in sales_by_year:
            row["aov"] = round(row["net_revenue"] / row["orders"], 2) if row["orders"] > 0 else 0.0
            row["revenue_share_pct"] = round(row["net_revenue"] / total_net * 100, 2)

        # 2. Product Analysis: Top by Revenue, Top by Quantity, Scatter Comparison
        prod_rev_sql = f"""
        SELECT
            p.stock_code,
            COALESCE(p.description, 'N/A (Missing Description)') AS description,
            ROUND(SUM(f.gross_sales) - SUM(f.cancellation_amount) - SUM(f.return_amount), 2) AS net_revenue,
            SUM(CASE WHEN f.transaction_status = 'SALE' THEN f.quantity ELSE 0 END) AS units_sold,
            COUNT(DISTINCT CASE WHEN f.transaction_status = 'SALE' THEN f.invoice END) AS unique_invoices
        FROM fact_sales f
        JOIN dim_date d ON f.date_key = d.date_key
        JOIN dim_product p ON f.product_key = p.product_key
        JOIN dim_geography g ON f.geography_key = g.geography_key
        WHERE {where_sql} AND f.transaction_status IN ('SALE', 'CANCELLATION')
        GROUP BY p.product_key, p.stock_code, p.description
        ORDER BY net_revenue DESC
        LIMIT 15
        """
        top_products_rev = [dict(r) for r in conn.execute(prod_rev_sql, params).fetchall()]

        prod_qty_sql = f"""
        SELECT
            p.stock_code,
            COALESCE(p.description, 'N/A (Missing Description)') AS description,
            ROUND(SUM(f.gross_sales) - SUM(f.cancellation_amount) - SUM(f.return_amount), 2) AS net_revenue,
            SUM(CASE WHEN f.transaction_status = 'SALE' THEN f.quantity ELSE 0 END) AS units_sold,
            COUNT(DISTINCT CASE WHEN f.transaction_status = 'SALE' THEN f.invoice END) AS unique_invoices
        FROM fact_sales f
        JOIN dim_date d ON f.date_key = d.date_key
        JOIN dim_product p ON f.product_key = p.product_key
        JOIN dim_geography g ON f.geography_key = g.geography_key
        WHERE {where_sql} AND f.transaction_status = 'SALE'
        GROUP BY p.product_key, p.stock_code, p.description
        ORDER BY units_sold DESC
        LIMIT 10
        """
        top_products_qty = [dict(r) for r in conn.execute(prod_qty_sql, params).fetchall()]

        # 3. Geographic Analysis
        geo_sql = f"""
        SELECT
            g.country,
            ROUND(SUM(f.gross_sales) - SUM(f.cancellation_amount) - SUM(f.return_amount), 2) AS net_revenue,
            COUNT(DISTINCT CASE WHEN f.transaction_status = 'SALE' THEN f.invoice END) AS orders,
            COUNT(DISTINCT CASE WHEN f.transaction_status = 'SALE' AND f.customer_key != -1 THEN f.customer_key END) AS unique_customers
        FROM fact_sales f
        JOIN dim_date d ON f.date_key = d.date_key
        JOIN dim_product p ON f.product_key = p.product_key
        JOIN dim_geography g ON f.geography_key = g.geography_key
        WHERE {where_sql}
        GROUP BY g.country
        ORDER BY net_revenue DESC
        """
        geo_rows = [dict(r) for r in conn.execute(geo_sql, params).fetchall()]
        geo_total_net = sum(r["net_revenue"] for r in geo_rows) or 1.0
        for r in geo_rows:
            r["aov"] = round(r["net_revenue"] / r["orders"], 2) if r["orders"] > 0 else 0.0
            r["revenue_share_pct"] = round(r["net_revenue"] / geo_total_net * 100, 2)

    # 4. Customer Intelligence (RFM + K-Means supporting)
    rfm_cust, rfm_sum, km_eval = _load_rfm_frames()
    if segments:
        seg_set = {s.strip() for s in segments if s.strip()}
        rfm_cust_filt = rfm_cust[rfm_cust["Segment"].isin(seg_set)]
        rfm_sum_filt = rfm_sum[rfm_sum["Segment"].isin(seg_set)]
    else:
        rfm_cust_filt = rfm_cust
        rfm_sum_filt = rfm_sum

    # Histogram buckets for Recency & Frequency (actual counts)
    freq_clipped = rfm_cust_filt["Frequency"].clip(upper=30)
    freq_counts = freq_clipped.value_counts().sort_index()
    freq_hist = [{"frequency": int(k), "customers": int(v)} for k, v in freq_counts.items()]

    # Recency bins (0-30, 31-90, 91-180, 181-365, 365+)
    rec_bins = pd.cut(
        rfm_cust_filt["Recency"],
        bins=[-1, 30, 90, 180, 365, 10000],
        labels=["0-30d", "31-90d", "91-180d", "181-365d", "365d+"],
    )
    rec_counts = rec_bins.value_counts().reindex(["0-30d", "31-90d", "91-180d", "181-365d", "365d+"], fill_value=0)
    recency_hist = [{"bucket": str(k), "customers": int(v)} for k, v in rec_counts.items()]

    # Customer value scatter sample (top 250 by Monetary within filtered segments for crisp rendering)
    cust_scatter_df = rfm_cust_filt.sort_values("Monetary", ascending=False).head(250)[
        ["customer_id", "Recency", "Frequency", "Monetary", "Segment"]
    ]

    return {
        "sales_by_month": sales_by_month,
        "sales_by_year": sales_by_year,
        "top_products_revenue": top_products_rev,
        "top_products_quantity": top_products_qty,
        "geography": geo_rows,
        "customer_intelligence": {
            "total_scored_customers": int(len(rfm_cust_filt)),
            "rfm_reference_date": "2011-12-10",
            "excluded_zero_net_customers": 41,
            "segment_summary": rfm_sum_filt.to_dict(orient="records"),
            "frequency_distribution": freq_hist,
            "recency_distribution": recency_hist,
            "customer_value_sample": cust_scatter_df.to_dict(orient="records"),
            "kmeans_evaluation": km_eval.to_dict(orient="records"),
        },
    }


def get_transactions(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    countries: Optional[List[str]] = None,
    product_kw: Optional[str] = None,
    exclude_non_product: bool = False,
    status: str = "ALL",
    search: Optional[str] = None,
    sort_by: str = "invoice_timestamp",
    sort_dir: str = "desc",
    page: int = 1,
    page_size: int = 25,
) -> Dict[str, Any]:
    where_sql, params = _build_where(start_date, end_date, countries, product_kw, exclude_non_product)
    clauses = [where_sql]

    if status and status != "ALL":
        clauses.append("f.transaction_status = ?")
        params.append(status.strip())

    if search and search.strip():
        s = f"%{search.strip().upper()}%"
        clauses.append(
            "(UPPER(f.invoice) LIKE ? OR UPPER(p.stock_code) LIKE ? OR UPPER(COALESCE(p.description, '')) LIKE ? OR CAST(c.customer_id AS TEXT) LIKE ?)"
        )
        params.extend([s, s, s, s])

    full_where = " AND ".join(clauses)
    sort_col = ALLOWED_SORT_COLUMNS.get(sort_by, "f.invoice_timestamp")
    sort_direction = "ASC" if sort_dir.lower() == "asc" else "DESC"
    offset = (page - 1) * page_size

    with get_db_connection() as conn:
        count_sql = f"""
        SELECT COUNT(*)
        FROM fact_sales f
        JOIN dim_date d ON f.date_key = d.date_key
        JOIN dim_product p ON f.product_key = p.product_key
        JOIN dim_customer c ON f.customer_key = c.customer_key
        JOIN dim_geography g ON f.geography_key = g.geography_key
        WHERE {full_where}
        """
        total_count = int(conn.execute(count_sql, params).fetchone()[0])

        data_sql = f"""
        SELECT
            f.invoice,
            f.invoice_timestamp,
            p.stock_code,
            COALESCE(p.description, 'N/A (Missing Description)') AS description,
            c.customer_id,
            g.country,
            f.quantity,
            ROUND(f.unit_price, 2) AS unit_price,
            ROUND(f.revenue, 2) AS revenue,
            f.transaction_status
        FROM fact_sales f
        JOIN dim_date d ON f.date_key = d.date_key
        JOIN dim_product p ON f.product_key = p.product_key
        JOIN dim_customer c ON f.customer_key = c.customer_key
        JOIN dim_geography g ON f.geography_key = g.geography_key
        WHERE {full_where}
        ORDER BY {sort_col} {sort_direction}
        LIMIT ? OFFSET ?
        """
        rows = [dict(r) for r in conn.execute(data_sql, params + [page_size, offset]).fetchall()]

    total_pages = max(1, (total_count + page_size - 1) // page_size)
    return {
        "total_count": total_count,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
        "rows": rows,
    }
