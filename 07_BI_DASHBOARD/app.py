"""Retail Sales & Customer Intelligence System — 3-Layer Interactive BI Dashboard.
Architecture: Wayne Eckerson (Monitoring -> Analysis -> Management/Detail)
Visual Design: Stephen Few (clean neutral palette, red/orange accents for anomalies, no chart junk)
Data Source: 04_DATA_WAREHOUSE/retail_dw.db & 05_CUSTOMER_INTELLIGENCE/rfm_customer_segments.csv
"""
import sqlite3
from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = PROJECT_ROOT / "04_DATA_WAREHOUSE" / "retail_dw.db"
RFM_CUST_PATH = PROJECT_ROOT / "05_CUSTOMER_INTELLIGENCE" / "rfm_customer_segments.csv"
RFM_SUM_PATH = PROJECT_ROOT / "05_CUSTOMER_INTELLIGENCE" / "rfm_segment_summary.csv"

st.set_page_config(
    page_title="Retail Sales & Customer Intelligence System",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

PRIMARY_BLUE = "#2E5A88"
DARK_NAVY = "#1B3B6F"
SLATE_BLUE = "#4A6FA5"
NEUTRAL_GRAY = "#6C757D"
ALERT_RED = "#D9534F"
ALERT_AMBER = "#F0AD4E"


def get_conn() -> sqlite3.Connection:
    return sqlite3.connect(DB_PATH, check_same_thread=False)


@st.cache_data(ttl=3600)
def load_filter_options():
    conn = get_conn()
    years = pd.read_sql_query("SELECT DISTINCT year FROM dim_date ORDER BY year", conn)["year"].tolist()
    months = pd.read_sql_query("SELECT DISTINCT month, month_name FROM dim_date ORDER BY month", conn)
    countries = pd.read_sql_query("SELECT country FROM dim_geography ORDER BY country", conn)["country"].tolist()
    conn.close()
    return years, months, countries


@st.cache_data(ttl=3600)
def load_rfm_data():
    rfm_cust = pd.read_csv(RFM_CUST_PATH)
    rfm_sum = pd.read_csv(RFM_SUM_PATH)
    return rfm_cust, rfm_sum


@st.cache_data(ttl=3600)
def query_kpis(years, months, countries, exclude_non_product: bool):
    conn = get_conn()
    where_clauses = ["1=1"]
    params = []
    if years:
        where_clauses.append(f"d.year IN ({','.join(['?']*len(years))})")
        params.extend(years)
    if months:
        where_clauses.append(f"d.month IN ({','.join(['?']*len(months))})")
        params.extend(months)
    if countries:
        where_clauses.append(f"g.country IN ({','.join(['?']*len(countries))})")
        params.extend(countries)
    if exclude_non_product:
        where_clauses.append("p.is_non_product_code = 0")

    where_sql = " AND ".join(where_clauses)
    sql = f"""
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
    df = pd.read_sql_query(sql, conn, params=params)
    conn.close()
    return df.iloc[0]


@st.cache_data(ttl=3600)
def query_monthly_trend(years, months, countries, exclude_non_product: bool):
    conn = get_conn()
    where_clauses = ["1=1"]
    params = []
    if years:
        where_clauses.append(f"d.year IN ({','.join(['?']*len(years))})")
        params.extend(years)
    if months:
        where_clauses.append(f"d.month IN ({','.join(['?']*len(months))})")
        params.extend(months)
    if countries:
        where_clauses.append(f"g.country IN ({','.join(['?']*len(countries))})")
        params.extend(countries)
    if exclude_non_product:
        where_clauses.append("p.is_non_product_code = 0")

    where_sql = " AND ".join(where_clauses)
    sql = f"""
    SELECT
        d.year,
        d.month,
        printf('%04d-%02d', d.year, d.month) AS year_month,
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
    df = pd.read_sql_query(sql, conn, params=params)
    conn.close()
    return df


@st.cache_data(ttl=3600)
def query_top_products(years, months, countries, exclude_non_product: bool, product_search: str, limit: int = 10):
    conn = get_conn()
    where_clauses = ["f.transaction_status IN ('SALE', 'CANCELLATION')"]
    params = []
    if years:
        where_clauses.append(f"d.year IN ({','.join(['?']*len(years))})")
        params.extend(years)
    if months:
        where_clauses.append(f"d.month IN ({','.join(['?']*len(months))})")
        params.extend(months)
    if countries:
        where_clauses.append(f"g.country IN ({','.join(['?']*len(countries))})")
        params.extend(countries)
    if exclude_non_product:
        where_clauses.append("p.is_non_product_code = 0")
    if product_search.strip():
        where_clauses.append("(UPPER(p.stock_code) LIKE ? OR UPPER(COALESCE(p.description, '')) LIKE ?)")
        kw = f"%{product_search.strip().upper()}%"
        params.extend([kw, kw])

    where_sql = " AND ".join(where_clauses)
    sql = f"""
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
    WHERE {where_sql}
    GROUP BY p.product_key, p.stock_code, p.description
    ORDER BY net_revenue DESC
    LIMIT ?
    """
    params.append(limit)
    df = pd.read_sql_query(sql, conn, params=params)
    conn.close()
    return df


@st.cache_data(ttl=3600)
def query_country_perf(years, months, countries, exclude_non_product: bool):
    conn = get_conn()
    where_clauses = ["1=1"]
    params = []
    if years:
        where_clauses.append(f"d.year IN ({','.join(['?']*len(years))})")
        params.extend(years)
    if months:
        where_clauses.append(f"d.month IN ({','.join(['?']*len(months))})")
        params.extend(months)
    if countries:
        where_clauses.append(f"g.country IN ({','.join(['?']*len(countries))})")
        params.extend(countries)
    if exclude_non_product:
        where_clauses.append("p.is_non_product_code = 0")

    where_sql = " AND ".join(where_clauses)
    sql = f"""
    SELECT
        g.country,
        ROUND(SUM(f.gross_sales) - SUM(f.cancellation_amount) - SUM(f.return_amount), 2) AS net_revenue,
        COUNT(DISTINCT CASE WHEN f.transaction_status = 'SALE' THEN f.invoice END) AS orders,
        COUNT(DISTINCT CASE WHEN f.transaction_status = 'SALE' AND c.customer_key != -1 THEN c.customer_key END) AS unique_customers
    FROM fact_sales f
    JOIN dim_date d ON f.date_key = d.date_key
    JOIN dim_product p ON f.product_key = p.product_key
    JOIN dim_customer c ON f.customer_key = c.customer_key
    JOIN dim_geography g ON f.geography_key = g.geography_key
    WHERE {where_sql}
    GROUP BY g.country
    ORDER BY net_revenue DESC
    """
    df = pd.read_sql_query(sql, conn, params=params)
    conn.close()
    df["aov"] = (df["net_revenue"] / df["orders"].replace(0, pd.NA)).fillna(0).round(2)
    return df


@st.cache_data(ttl=3600)
def query_detail_rows(years, months, countries, exclude_non_product: bool, product_search: str, tx_status: str, limit: int = 500):
    conn = get_conn()
    where_clauses = ["1=1"]
    params = []
    if years:
        where_clauses.append(f"d.year IN ({','.join(['?']*len(years))})")
        params.extend(years)
    if months:
        where_clauses.append(f"d.month IN ({','.join(['?']*len(months))})")
        params.extend(months)
    if countries:
        where_clauses.append(f"g.country IN ({','.join(['?']*len(countries))})")
        params.extend(countries)
    if exclude_non_product:
        where_clauses.append("p.is_non_product_code = 0")
    if product_search.strip():
        where_clauses.append("(UPPER(p.stock_code) LIKE ? OR UPPER(COALESCE(p.description, '')) LIKE ?)")
        kw = f"%{product_search.strip().upper()}%"
        params.extend([kw, kw])
    if tx_status != "ALL":
        where_clauses.append("f.transaction_status = ?")
        params.append(tx_status)

    where_sql = " AND ".join(where_clauses)
    sql = f"""
    SELECT
        f.invoice AS Invoice,
        f.invoice_timestamp AS Invoice_Date,
        p.stock_code AS StockCode,
        COALESCE(p.description, 'N/A') AS Description,
        c.customer_id AS Customer_ID,
        g.country AS Country,
        f.quantity AS Quantity,
        ROUND(f.unit_price, 2) AS Price_GBP,
        ROUND(f.revenue, 2) AS Revenue_GBP,
        f.transaction_status AS Transaction_Status
    FROM fact_sales f
    JOIN dim_date d ON f.date_key = d.date_key
    JOIN dim_product p ON f.product_key = p.product_key
    JOIN dim_customer c ON f.customer_key = c.customer_key
    JOIN dim_geography g ON f.geography_key = g.geography_key
    WHERE {where_sql}
    ORDER BY f.invoice_timestamp DESC
    LIMIT ?
    """
    params.append(limit)
    df = pd.read_sql_query(sql, conn, params=params)
    conn.close()
    return df


# --- SIDEBAR FILTERS ---
st.sidebar.title("Filter Analisis")
years_all, months_df, countries_all = load_filter_options()

sel_years = st.sidebar.multiselect("Tahun", options=years_all, default=years_all)
month_map = dict(zip(months_df["month_name"], months_df["month"]))
sel_month_names = st.sidebar.multiselect("Bulan", options=months_df["month_name"].tolist(), default=[])
sel_months = [month_map[m] for m in sel_month_names] if sel_month_names else []
sel_countries = st.sidebar.multiselect("Negara", options=countries_all, default=[])
product_kw = st.sidebar.text_input("Cari Produk (StockCode / Description)", value="")
exclude_non_prod = st.sidebar.checkbox("Kecualikan Kode Non-Produk (POST, DOT, M, dll.)", value=False)

rfm_cust_df, rfm_sum_df = load_rfm_data()
sel_segments = st.sidebar.multiselect(
    "Segmen RFM (Layer 2)",
    options=rfm_sum_df["Segment"].tolist(),
    default=rfm_sum_df["Segment"].tolist()
)

st.title("Retail Sales & Customer Intelligence System")
st.caption("Integrated Business Intelligence for Sales Performance Monitoring and Customer Segmentation | Online Retail II (GBP £)")

with st.expander("Definisi KPI & Aturan Data", expanded=False):
    st.markdown("""
    - **Net Revenue (£):** `Gross Sales (SALE) - Cancellation Amount (Invoice 'C') - Return Amount`.
    - **Total Orders:** Jumlah invoice unik berstatus `SALE`.
    - **Total Unique Customers:** Jumlah `customer_id` unik teridentifikasi pada transaksi `SALE` (transaksi tanpa `Customer ID` tetap dihitung pada penjualan agregat, namun dikecualikan dari metrik pelanggan).
    - **Average Order Value (AOV):** `Net Revenue / Total Orders` (atau `Gross Sales / Total Orders` untuk Gross AOV).
    """)

kpi_row = query_kpis(sel_years, sel_months, sel_countries, exclude_non_prod)

tab1, tab2, tab3 = st.tabs([
    "Layer 1 — Monitoring (Executive)",
    "Layer 2 — Analysis (Manager)",
    "Layer 3 — Management / Detail (Operational)"
])

# ==================== LAYER 1: MONITORING ====================
with tab1:
    st.subheader("Executive Performance Overview")
    if kpi_row["total_orders"] == 0 and kpi_row["cancellations"] == 0:
        st.info("Tidak ada data transaksi yang sesuai dengan kombinasi filter saat ini.")
    else:
        net_rev = float(kpi_row["net_revenue"])
        gross_sales = float(kpi_row["gross_sales"])
        cancels = float(kpi_row["cancellations"])
        orders = int(kpi_row["total_orders"])
        custs = int(kpi_row["unique_customers"])
        aov_net = net_rev / orders if orders > 0 else 0.0
        aov_gross = gross_sales / orders if orders > 0 else 0.0
        cancel_rate = (cancels / gross_sales * 100) if gross_sales > 0 else 0.0

        c1, c2, c3, c4, c5 = st.columns(5)
        c1.metric("Total Net Revenue", f"£{net_rev:,.2f}", help=f"Gross Sales: £{gross_sales:,.2f}")
        c2.metric("Total Orders (SALE)", f"{orders:,}")
        c3.metric("Unique Customers", f"{custs:,}")
        c4.metric("Net AOV (Gross AOV)", f"£{aov_net:,.2f}", delta=f"Gross: £{aov_gross:,.2f}", delta_color="off")
        c5.metric("Cancellations", f"£{cancels:,.2f}", delta=f"{cancel_rate:.2f}% of Gross", delta_color="inverse")

        trend_df = query_monthly_trend(sel_years, sel_months, sel_countries, exclude_non_prod)
        if not trend_df.empty:
            fig_trend = go.Figure()
            fig_trend.add_trace(go.Scatter(
                x=trend_df["year_month"], y=trend_df["net_revenue"],
                mode="lines+markers", name="Net Revenue (£)",
                line=dict(color=DARK_NAVY, width=2.5)
            ))
            fig_trend.add_trace(go.Scatter(
                x=trend_df["year_month"], y=trend_df["cancellations"],
                mode="lines+markers", name="Cancellations (£)",
                line=dict(color=ALERT_RED, width=1.8, dash="dot")
            ))
            fig_trend.update_layout(
                title="Tren Net Revenue & Pembatalan Bulanan (£)",
                xaxis_title="Bulan", yaxis_title="Nilai (£)",
                template="plotly_white", height=380, legend=dict(orientation="h", y=1.08)
            )
            st.plotly_chart(fig_trend, width="stretch")

        col_l, col_r = st.columns(2)
        with col_l:
            top_p = query_top_products(sel_years, sel_months, sel_countries, exclude_non_prod, product_kw, limit=10)
            if not top_p.empty:
                top_p["label"] = top_p["stock_code"] + " | " + top_p["description"].str.slice(0, 26)
                fig_p = px.bar(
                    top_p.iloc[::-1], x="net_revenue", y="label", orientation="h",
                    title="Top 10 Produk Berdasarkan Net Revenue (£)",
                    labels={"net_revenue": "Net Revenue (£)", "label": "Produk"},
                    color_discrete_sequence=[PRIMARY_BLUE], template="plotly_white"
                )
                fig_p.update_layout(height=400, margin=dict(l=10, r=10, t=40, b=20))
                st.plotly_chart(fig_p, width="stretch")
            else:
                st.info("Tidak ada produk untuk filter ini.")

        with col_r:
            geo_df = query_country_perf(sel_years, sel_months, sel_countries, exclude_non_prod).head(10)
            if not geo_df.empty:
                fig_g = px.bar(
                    geo_df.iloc[::-1], x="net_revenue", y="country", orientation="h",
                    title="Top 10 Negara Berdasarkan Net Revenue (£)",
                    labels={"net_revenue": "Net Revenue (£)", "country": "Negara"},
                    color_discrete_sequence=[SLATE_BLUE], template="plotly_white"
                )
                fig_g.update_layout(height=400, margin=dict(l=10, r=10, t=40, b=20))
                st.plotly_chart(fig_g, width="stretch")

# ==================== LAYER 2: ANALYSIS ====================
with tab2:
    st.subheader("Managerial & Customer Analytics")
    trend_df = query_monthly_trend(sel_years, sel_months, sel_countries, exclude_non_prod)
    geo_all = query_country_perf(sel_years, sel_months, sel_countries, exclude_non_prod)
    top_p20 = query_top_products(sel_years, sel_months, sel_countries, exclude_non_prod, product_kw, limit=20)

    if trend_df.empty:
        st.info("Tidak ada data untuk kombinasi filter pada Layer 2.")
    else:
        col_a1, col_a2 = st.columns(2)
        with col_a1:
            # Heatmap Tahun x Bulan Net Revenue
            piv = trend_df.pivot(index="year", columns="month", values="net_revenue").fillna(0)
            fig_hm = px.imshow(
                piv, text_auto=".2s", aspect="auto",
                color_continuous_scale="Blues",
                title="Heatmap Net Revenue (£): Tahun vs Bulan",
                labels=dict(x="Bulan", y="Tahun", color="Net Revenue (£)")
            )
            fig_hm.update_layout(height=360)
            st.plotly_chart(fig_hm, width="stretch")

        with col_a2:
            # YoY Monthly Comparison
            fig_yoy = px.line(
                trend_df, x="month", y="net_revenue", color="year", markers=True,
                title="Perbandingan Performa Bulanan Antar-Tahun (£)",
                labels={"month": "Bulan", "net_revenue": "Net Revenue (£)", "year": "Tahun"},
                template="plotly_white"
            )
            fig_yoy.update_layout(height=360)
            st.plotly_chart(fig_yoy, width="stretch")

    col_b1, col_b2 = st.columns(2)
    with col_b1:
        if not geo_all.empty:
            geo_sc_df = geo_all[(geo_all["orders"] > 0) & (geo_all["net_revenue"] > 0)]
            fig_geo_sc = px.scatter(
                geo_sc_df, x="orders", y="aov", size="net_revenue",
                hover_name="country", log_x=True,
                title="Negara: Jumlah Order (Log) vs AOV (£)",
                labels={"orders": "Total Orders (Log)", "aov": "Average Order Value (£)"},
                color_discrete_sequence=[PRIMARY_BLUE], template="plotly_white"
            )
            fig_geo_sc.update_layout(height=380)
            st.plotly_chart(fig_geo_sc, width="stretch")

    with col_b2:
        if not top_p20.empty:
            fig_prod_sc = px.scatter(
                top_p20, x="units_sold", y="net_revenue", size="unique_invoices",
                hover_name="stock_code", hover_data=["description"],
                title="Top 20 Produk: Volume Terjual vs Net Revenue (£)",
                labels={"units_sold": "Total Units Sold", "net_revenue": "Net Revenue (£)"},
                color_discrete_sequence=[DARK_NAVY], template="plotly_white"
            )
            fig_prod_sc.update_layout(height=380)
            st.plotly_chart(fig_prod_sc, width="stretch")

    st.divider()
    st.subheader("Customer Segmentation (RFM) — Data Aktual (5,837 Pelanggan)")
    rfm_filt = rfm_cust_df[rfm_cust_df["Segment"].isin(sel_segments)]
    sum_filt = rfm_sum_df[rfm_sum_df["Segment"].isin(sel_segments)]

    if rfm_filt.empty:
        st.info("Pilih minimal satu segmen RFM di sidebar untuk menampilkan analitik pelanggan.")
    else:
        col_r1, col_r2 = st.columns(2)
        with col_r1:
            seg_colors = {
                "Champions": DARK_NAVY,
                "Loyal Customers": PRIMARY_BLUE,
                "Potential Loyalists": SLATE_BLUE,
                "Recent Customers": "#7A99AC",
                "Others": NEUTRAL_GRAY,
                "At Risk": ALERT_AMBER,
                "Hibernating": ALERT_RED,
            }
            fig_seg = px.bar(
                sum_filt.sort_values("Total_Net_Revenue_GBP", ascending=True),
                x="Total_Net_Revenue_GBP", y="Segment", orientation="h",
                color="Segment", color_discrete_map=seg_colors,
                title="Kontribusi Net Revenue (£) per Segmen RFM",
                labels={"Total_Net_Revenue_GBP": "Total Net Revenue (£)", "Segment": "Segmen"},
                template="plotly_white"
            )
            fig_seg.update_layout(showlegend=False, height=380)
            st.plotly_chart(fig_seg, width="stretch")

        with col_r2:
            fig_freq = px.histogram(
                rfm_filt[rfm_filt["Frequency"] <= 30], x="Frequency", nbins=30,
                title="Distribusi Frekuensi Pembelian Pelanggan (<=30 Orders)",
                labels={"Frequency": "Jumlah Invoice Valid", "count": "Jumlah Pelanggan"},
                color_discrete_sequence=[PRIMARY_BLUE], template="plotly_white"
            )
            fig_freq.update_layout(height=380)
            st.plotly_chart(fig_freq, width="stretch")

        st.dataframe(sum_filt, width="stretch", hide_index=True)

# ==================== LAYER 3: MANAGEMENT / DETAIL ====================
with tab3:
    st.subheader("Operational Transaction Detail")
    col_d1, col_d2 = st.columns([1, 1])
    with col_d1:
        tx_filter = st.selectbox(
            "Filter Status Transaksi",
            options=["ALL", "SALE", "CANCELLATION", "RETURN_OR_NEG_QTY", "INVALID_OR_ZERO_PRICE"],
            index=0
        )
    with col_d2:
        row_limit = st.slider("Maksimum Baris Ditampilkan", min_value=50, max_value=2000, value=250, step=50)

    detail_df = query_detail_rows(sel_years, sel_months, sel_countries, exclude_non_prod, product_kw, tx_filter, limit=row_limit)
    if detail_df.empty:
        st.info("Tidak ada baris transaksi detail untuk filter yang dipilih.")
    else:
        st.dataframe(detail_df, width="stretch", hide_index=True)
        csv_bytes = detail_df.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="Unduh Detail Transaksi (CSV)",
            data=csv_bytes,
            file_name="retail_dw_filtered_detail.csv",
            mime="text/csv"
        )
