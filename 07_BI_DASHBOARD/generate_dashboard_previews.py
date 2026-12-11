"""Generate high-resolution visual snapshots of the 3 Dashboard Layers from actual DW & RFM data."""
import sqlite3
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

sns.set_theme(style="whitegrid")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = PROJECT_ROOT / "04_DATA_WAREHOUSE" / "retail_dw.db"
RFM_SUM_PATH = PROJECT_ROOT / "05_CUSTOMER_INTELLIGENCE" / "rfm_segment_summary.csv"
SHOT_DIR = Path(__file__).resolve().parent / "screenshots"
SHOT_DIR.mkdir(parents=True, exist_ok=True)


def generate_previews():
    conn = sqlite3.connect(DB_PATH)
    trend = pd.read_sql_query("""
        SELECT printf('%04d-%02d', d.year, d.month) AS ym, d.year, d.month,
               ROUND(SUM(f.gross_sales) - SUM(f.cancellation_amount) - SUM(f.return_amount), 2) AS net_rev,
               ROUND(SUM(f.cancellation_amount), 2) AS cancels
        FROM fact_sales f JOIN dim_date d ON f.date_key = d.date_key
        GROUP BY d.year, d.month ORDER BY d.year, d.month
    """, conn)

    top_p = pd.read_sql_query("""
        SELECT p.stock_code || ' | ' || SUBSTR(COALESCE(p.description, 'N/A'), 1, 24) AS label,
               ROUND(SUM(f.gross_sales) - SUM(f.cancellation_amount) - SUM(f.return_amount), 2) AS net_rev
        FROM fact_sales f JOIN dim_product p ON f.product_key = p.product_key
        GROUP BY p.product_key ORDER BY net_rev DESC LIMIT 10
    """, conn)

    top_g = pd.read_sql_query("""
        SELECT g.country,
               ROUND(SUM(f.gross_sales) - SUM(f.cancellation_amount) - SUM(f.return_amount), 2) AS net_rev
        FROM fact_sales f JOIN dim_geography g ON f.geography_key = g.geography_key
        GROUP BY g.country ORDER BY net_rev DESC LIMIT 10
    """, conn)

    detail = pd.read_sql_query("""
        SELECT f.invoice AS Invoice, f.invoice_timestamp AS Date, p.stock_code AS StockCode,
               SUBSTR(COALESCE(p.description, 'N/A'), 1, 25) AS Description,
               COALESCE(CAST(c.customer_id AS TEXT), 'Unidentified') AS CustomerID,
               g.country AS Country, f.quantity AS Qty, ROUND(f.unit_price, 2) AS Price,
               ROUND(f.revenue, 2) AS Revenue, f.transaction_status AS Status
        FROM fact_sales f
        JOIN dim_product p ON f.product_key = p.product_key
        JOIN dim_customer c ON f.customer_key = c.customer_key
        JOIN dim_geography g ON f.geography_key = g.geography_key
        ORDER BY f.invoice_timestamp DESC LIMIT 12
    """, conn)
    conn.close()

    rfm_sum = pd.read_csv(RFM_SUM_PATH)

    # Layer 1 Snapshot
    fig = plt.figure(figsize=(14, 8.5))
    fig.suptitle("BI Dashboard — Layer 1: Executive Monitoring (Net Revenue: £19.01M | Orders: 40,077 | Customers: 5,878)", fontsize=13, fontweight="bold", y=0.98)
    gs = fig.add_gridspec(2, 2, height_ratios=[1, 1.1], hspace=0.4, wspace=0.35)

    ax1 = fig.add_subplot(gs[0, :])
    ax1.plot(trend["ym"], trend["net_rev"] / 1e6, marker="o", color="#1B3B6F", label="Net Revenue (£M)")
    ax1.plot(trend["ym"], trend["cancels"] / 1e6, marker="x", linestyle="--", color="#D9534F", label="Cancellations (£M)")
    ax1.set_title("Tren Net Revenue & Pembatalan Bulanan (£ Juta)", fontweight="bold")
    ax1.tick_params(axis="x", rotation=45, labelsize=8)
    ax1.legend()

    ax2 = fig.add_subplot(gs[1, 0])
    tp = top_p.iloc[::-1]
    ax2.barh(tp["label"], tp["net_rev"] / 1e3, color="#2E5A88")
    ax2.set_title("Top 10 Produk — Net Revenue (£ Ribu)", fontweight="bold")
    ax2.tick_params(axis="y", labelsize=8)

    ax3 = fig.add_subplot(gs[1, 1])
    tg = top_g.iloc[::-1]
    ax3.barh(tg["country"], tg["net_rev"] / 1e6, color="#4A6FA5")
    ax3.set_title("Top 10 Negara — Net Revenue (£ Juta)", fontweight="bold")
    ax3.tick_params(axis="y", labelsize=8)

    fig.savefig(SHOT_DIR / "layer1_monitoring.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    # Layer 2 Snapshot
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    fig.suptitle("BI Dashboard — Layer 2: Managerial Analysis & RFM Segmentation", fontsize=13, fontweight="bold")
    piv = trend.pivot(index="year", columns="month", values="net_rev").fillna(0) / 1e3
    sns.heatmap(piv, annot=True, fmt=".0f", cmap="Blues", ax=axes[0], cbar_kws={"label": "£ Ribu"})
    axes[0].set_title("Heatmap Net Revenue (£ Ribu): Tahun vs Bulan", fontweight="bold")

    rs = rfm_sum.sort_values("Total_Net_Revenue_GBP", ascending=True)
    axes[1].barh(rs["Segment"], rs["Total_Net_Revenue_GBP"] / 1e6, color="#2E5A88")
    axes[1].set_title("Kontribusi Net Revenue per Segmen RFM (£ Juta)", fontweight="bold")
    axes[1].set_xlabel("Net Revenue (£ Juta)")
    plt.tight_layout()
    fig.savefig(SHOT_DIR / "layer2_analysis_rfm.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    # Layer 3 Snapshot (Operational Table)
    fig, ax = plt.subplots(figsize=(14, 4.5))
    ax.axis("off")
    ax.set_title("BI Dashboard — Layer 3: Operational Transaction Detail (Sample 12 Latest Rows from DW)", fontsize=12, fontweight="bold", pad=12)
    tbl = ax.table(cellText=detail.values, colLabels=detail.columns, loc="center", cellLoc="left")
    tbl.auto_set_font_size(False)
    tbl.set_fontsize(8)
    tbl.scale(1, 1.35)
    fig.savefig(SHOT_DIR / "layer3_operational_detail.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    print(f"Saved 3 dashboard layer snapshots to {SHOT_DIR}")


if __name__ == "__main__":
    generate_previews()
