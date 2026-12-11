"""Generate crisp high-resolution diagrams for the Academic BI Report."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches

OUT_DIR = Path(__file__).resolve().parent / "diagrams"
OUT_DIR.mkdir(parents=True, exist_ok=True)

NAVY = "#1B3B6F"
ACCENT = "#315B78"
LIGHT_BG = "#F7F8FA"
WHITE = "#FFFFFF"
BORDER = "#CBD5E1"
TEXT = "#20252B"
MUTED = "#697386"
GREEN = "#39785B"
AMBER = "#C58A38"


def _box(ax, x, y, w, h, title, subtitle="", fill=WHITE, edge=ACCENT, title_color=TEXT, lw=1.4):
    rect = patches.FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.02",
        facecolor=fill, edgecolor=edge, linewidth=lw
    )
    ax.add_patch(rect)
    if subtitle:
        ax.text(x + w / 2, y + h * 0.63, title, ha="center", va="center", fontsize=9.5, fontweight="bold", color=title_color)
        ax.text(x + w / 2, y + h * 0.30, subtitle, ha="center", va="center", fontsize=7.8, color=MUTED)
    else:
        ax.text(x + w / 2, y + h / 2, title, ha="center", va="center", fontsize=9.5, fontweight="bold", color=title_color)


def _arrow(ax, x1, y1, x2, y2):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle="->", color=ACCENT, lw=1.6))


def make_business_process_diagram():
    fig, ax = plt.subplots(figsize=(11, 3.6))
    ax.set_xlim(0, 11)
    ax.set_ylim(0, 3.6)
    ax.axis("off")
    ax.set_title("Gambar 1.1 Aliran Proses Transaksi Online Retail & Pencatatan Data", fontsize=11, fontweight="bold", color=TEXT, pad=8)

    steps = [
        (0.3, 1.3, 1.8, 1.1, "1. Pelanggan\nOrder Online", "UK & 42 Negara\n(B2C / Grosir B2B)"),
        (2.5, 1.3, 1.8, 1.1, "2. Penerbitan\nInvoice", "Nomor Invoice\n& Timestamp"),
        (4.7, 1.3, 1.8, 1.1, "3. Line Item\nProduk", "StockCode, Qty,\nUnit Price (£)"),
        (6.9, 1.3, 1.8, 1.1, "4. Pembatalan\n(Opsional)", "Invoice Prefix 'C'\n(19,103 baris)"),
        (9.1, 1.3, 1.6, 1.1, "5. Ekspor\nHistoris", "Excel 2 Sheets\n(1,067,371 baris)"),
    ]
    for i, (x, y, w, h, t, s) in enumerate(steps):
        _box(ax, x, y, w, h, t, s, fill=WHITE if i != 3 else "#FDF5F5", edge=ACCENT if i != 3 else "#B94A48")
        if i < len(steps) - 1:
            _arrow(ax, x + w + 0.04, y + h / 2, steps[i + 1][0] - 0.04, y + h / 2)

    ax.text(5.5, 0.45, "Catatan: 22.76% baris (setelah deduplikasi) tidak memiliki Customer ID; tidak tersedia data biaya/HPP maupun stok.",
            ha="center", va="center", fontsize=8.5, style="italic", color=MUTED)
    plt.tight_layout()
    fig.savefig(OUT_DIR / "01_business_process.png", dpi=200)
    plt.close(fig)


def make_bi_architecture_diagram():
    fig, ax = plt.subplots(figsize=(12, 4.4))
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 4.4)
    ax.axis("off")
    ax.set_title("Gambar 2.1 Arsitektur Solusi Business Intelligence Terpadu (Implementasi Aktual vs Rancangan)", fontsize=11, fontweight="bold", color=TEXT, pad=8)

    layers = [
        (0.2, 1.5, 1.45, 1.5, "Data Source", "online_retail_II.xlsx\n(2 Sheets)\n[Aktual]", "#EEF3F7"),
        (1.9, 1.5, 1.45, 1.5, "Staging Area", "raw_combined.csv\n(1,067,371 rows)\n[Aktual]", WHITE),
        (3.6, 1.5, 1.45, 1.5, "ETL Pipeline", "extract / transform\n/ load (.py)\n[Aktual]", WHITE),
        (5.3, 1.5, 1.55, 1.5, "Data Warehouse", "SQLite Star Schema\nretail_dw.db\n[Aktual]", "#EEF3F7"),
        (7.1, 1.5, 1.45, 1.5, "Semantic / Mart", "RFM & K-Means\nSQL Views / CSV\n[Aktual]", WHITE),
        (8.8, 1.5, 1.4, 1.5, "OLAP / API", "FastAPI Queries\nMultidimensi\n[Aktual/API]", WHITE),
        (10.45, 1.5, 1.35, 1.5, "Presentation", "Web BI Dashboard\n(3 Lapis Eckerson)\n[Aktual]", "#EBF5F0"),
    ]
    for i, (x, y, w, h, t, s, fl) in enumerate(layers):
        _box(ax, x, y, w, h, t, s, fill=fl, edge=GREEN if i == 6 else ACCENT)
        if i < len(layers) - 1:
            _arrow(ax, x + w + 0.03, y + h / 2, layers[i + 1][0] - 0.03, y + h / 2)

    _box(ax, 3.6, 0.25, 4.95, 0.75, "Rancangan Pengembangan Masa Depan (Belum Tersedia di Dataset)",
         "Integrasi Sistem OLTP/ERP Real-Time, Data Biaya/HPP, Data Inventaris, & CRM", fill="#FFFBEB", edge=AMBER)
    plt.tight_layout()
    fig.savefig(OUT_DIR / "02_bi_architecture.png", dpi=200)
    plt.close(fig)


def make_etl_flowchart():
    fig, ax = plt.subplots(figsize=(11.5, 4.2))
    ax.set_xlim(0, 11.5)
    ax.set_ylim(0, 4.2)
    ax.axis("off")
    ax.set_title("Gambar 2.2 Flowchart Pipeline ETL & Aturan Klasifikasi Transaksi", fontsize=11, fontweight="bold", color=TEXT, pad=8)

    _box(ax, 0.3, 2.5, 2.1, 1.1, "EXTRACT", "Baca 2 Worksheet Excel\n1,067,371 baris raw", "#EEF3F7")
    _box(ax, 2.8, 2.5, 2.3, 1.1, "DEDUPLIKASI", "Hapus 34,335 duplikat\n(Termasuk 1-9 Des 2010)", WHITE)
    _box(ax, 5.5, 2.5, 2.5, 1.1, "TRANSFORM & FLAG", "Tipe data, trim spasi,\nflag non-produk & null ID", WHITE)
    _box(ax, 8.4, 2.5, 2.8, 1.1, "KLASIFIKASI STATUS", "SALE (1,007,913) | CANCEL (19,103)\nINVALID/ZERO (6,020)", WHITE)

    _arrow(ax, 2.42, 3.05, 2.78, 3.05)
    _arrow(ax, 5.12, 3.05, 5.48, 3.05)
    _arrow(ax, 8.02, 3.05, 8.38, 3.05)

    _box(ax, 0.3, 0.5, 3.3, 1.1, "LOAD: PROCESSED & LOGS", "retail_cleaned.csv (1,033,036)\ncleaning_log.json & DQ Report", WHITE)
    _box(ax, 4.1, 0.5, 3.4, 1.1, "LOAD: STAR SCHEMA DW", "dim_date, dim_product, dim_customer,\ndim_geography, fact_sales", "#EEF3F7")
    _box(ax, 8.0, 0.5, 3.2, 1.1, "VALIDASI INTEGRITAS", "PK unik, 0 FK violation,\nRekonsiliasi £19,013,836.27", "#EBF5F0", edge=GREEN)

    _arrow(ax, 9.8, 2.48, 5.8, 1.62)
    _arrow(ax, 3.62, 1.05, 4.08, 1.05)
    _arrow(ax, 7.52, 1.05, 7.98, 1.05)

    plt.tight_layout()
    fig.savefig(OUT_DIR / "03_etl_flowchart.png", dpi=200)
    plt.close(fig)


def make_erd_diagram():
    fig, ax = plt.subplots(figsize=(11.5, 5.6))
    ax.set_xlim(0, 11.5)
    ax.set_ylim(0, 5.6)
    ax.axis("off")
    ax.set_title("Gambar 2.3 Entity-Relationship Diagram (Star Schema Data Warehouse — retail_dw.db)", fontsize=11, fontweight="bold", color=TEXT, pad=8)

    # Center Fact Table
    _box(ax, 3.85, 1.65, 3.8, 2.4, "FACT_SALES (1,033,036 baris)",
         "PK: sales_key\nFK: date_key, product_key, customer_key, geography_key\nID: invoice, stock_code, invoice_timestamp\nMeasures: quantity, unit_price, revenue,\ngross_sales, cancellation_amount, return_amount\nAttr: transaction_status, is_cancellation_invoice",
         fill="#EEF3F7", edge=NAVY, lw=1.8)

    # Dimensions
    _box(ax, 0.3, 3.7, 3.0, 1.5, "DIM_DATE (604 baris)",
         "PK: date_key (YYYYMMDD)\nfull_date, day, month, month_name,\nquarter, year, day_of_week, is_weekend", WHITE)
    _box(ax, 8.2, 3.7, 3.0, 1.5, "DIM_PRODUCT (5,304 baris)",
         "PK: product_key\nstock_code (UNIQUE), description (NULLable),\nis_non_product_code", WHITE)
    _box(ax, 0.3, 0.4, 3.0, 1.5, "DIM_CUSTOMER (5,943 baris)",
         "PK: customer_key (-1 = Unidentified)\ncustomer_id (UNIQUE, NULLable)", WHITE)
    _box(ax, 8.2, 0.4, 3.0, 1.5, "DIM_GEOGRAPHY (43 baris)",
         "PK: geography_key\ncountry (UNIQUE)", WHITE)

    _arrow(ax, 3.32, 4.2, 3.83, 3.4)
    _arrow(ax, 8.18, 4.2, 7.67, 3.4)
    _arrow(ax, 3.32, 1.3, 3.83, 2.1)
    _arrow(ax, 8.18, 1.3, 7.67, 2.1)

    plt.tight_layout()
    fig.savefig(OUT_DIR / "04_star_schema_erd.png", dpi=200)
    plt.close(fig)


def make_gantt_chart():
    tasks = [
        ("P1: Data Audit & EDA", 1, 2, ACCENT),
        ("P1: Pipeline ETL & DQ", 2, 2, ACCENT),
        ("P1: Star Schema DW & Tests", 3, 2, ACCENT),
        ("P1: Core Dashboard (L1 & L3)", 4, 1, ACCENT),
        ("P2: RFM & K-Means Analytics", 5, 2, GREEN),
        ("P2: KPI Catalog & L2 Analysis", 6, 2, GREEN),
        ("P2: Desain Integrasi Data Baru", 7, 2, GREEN),
        ("P3: Data Governance & RBAC", 9, 2, AMBER),
        ("P3: Training & Self-Service BI", 10, 2, AMBER),
        ("P3: Prescriptive Review Cycle", 11, 2, AMBER),
    ]
    fig, ax = plt.subplots(figsize=(10.5, 4.5))
    for idx, (label, start, dur, col) in enumerate(reversed(tasks)):
        ax.barh(idx, dur, left=start - 1, height=0.58, color=col, edgecolor="white")
        ax.text(start - 1 + dur / 2, idx, f"M{start}" if dur == 1 else f"M{start}-M{start+dur-1}",
                ha="center", va="center", color="white", fontsize=8, fontweight="bold")
    ax.set_yticks(range(len(tasks)))
    ax.set_yticklabels([t[0] for t in reversed(tasks)], fontsize=9)
    ax.set_xticks(range(0, 13))
    ax.set_xticklabels([f"M{i}" for i in range(1, 14)], fontsize=8.5)
    ax.set_xlim(0, 12)
    ax.set_xlabel("Minggu Perencanaan (Estimasi 12 Minggu)", fontsize=9.5)
    ax.set_title("Gambar 4.1 Gantt Chart Roadmap Implementasi 3 Fase (Estimasi Perencanaan)", fontsize=11, fontweight="bold", color=TEXT)
    ax.grid(axis="x", linestyle="--", alpha=0.5)
    plt.tight_layout()
    fig.savefig(OUT_DIR / "05_gantt_roadmap.png", dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    make_business_process_diagram()
    make_bi_architecture_diagram()
    make_etl_flowchart()
    make_erd_diagram()
    make_gantt_chart()
    print("Generated all 5 academic report diagrams successfully.")
