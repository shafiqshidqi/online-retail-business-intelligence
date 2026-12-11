"""Phase 1: Comprehensive Data Audit for Online Retail II Excel dataset (streaming read_only)."""
import gc
import json
from pathlib import Path
import openpyxl
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

BASE_DIR = Path(__file__).resolve().parent.parent
EXCEL_PATH = BASE_DIR / "online_retail_II.xlsx"
CHART_DIR = BASE_DIR / "reports" / "audit_charts"
CHART_DIR.mkdir(parents=True, exist_ok=True)
STAGING_DIR = BASE_DIR / "data" / "staging"
STAGING_DIR.mkdir(parents=True, exist_ok=True)
AUDIT_JSON = BASE_DIR / "reports" / "audit_summary.json"

sns.set_theme(style="whitegrid")


def load_sheet_streaming(wb, sheet_name: str) -> pd.DataFrame:
    ws = wb[sheet_name]
    rows_iter = ws.iter_rows(values_only=True)
    header = list(next(rows_iter))
    data = list(rows_iter)
    df = pd.DataFrame(data, columns=header)
    df["_source_sheet"] = sheet_name
    return df


def audit_excel():
    print(f"Streaming Excel workbook: {EXCEL_PATH}")
    wb = openpyxl.load_workbook(EXCEL_PATH, read_only=True, data_only=True)
    sheet_names = wb.sheetnames
    print(f"Worksheets found ({len(sheet_names)}): {sheet_names}")

    sheet_stats = {}
    dfs = []
    for sheet in sheet_names:
        print(f"Loading sheet '{sheet}'...")
        df_s = load_sheet_streaming(wb, sheet)
        dfs.append(df_s)

        data_cols = [c for c in df_s.columns if c != "_source_sheet"]
        null_counts = df_s[data_cols].isna().sum().to_dict()
        dtypes = {col: str(dt) for col, dt in df_s[data_cols].dtypes.items()}
        dup_within = int(df_s[data_cols].duplicated().sum())
        inv_str = df_s["Invoice"].astype(str).str.strip()
        c_inv = int(inv_str.str.startswith("C").sum())
        dt_series = pd.to_datetime(df_s["InvoiceDate"])

        sheet_stats[sheet] = {
            "rows": int(len(df_s)),
            "cols": int(len(data_cols)),
            "columns": data_cols,
            "dtypes": dtypes,
            "null_counts": {k: int(v) for k, v in null_counts.items()},
            "duplicate_rows_within_sheet": dup_within,
            "quantity_negative": int((df_s["Quantity"] < 0).sum()),
            "quantity_zero": int((df_s["Quantity"] == 0).sum()),
            "quantity_positive": int((df_s["Quantity"] > 0).sum()),
            "price_negative": int((df_s["Price"] < 0).sum()),
            "price_zero": int((df_s["Price"] == 0).sum()),
            "price_positive": int((df_s["Price"] > 0).sum()),
            "invoice_starts_with_C": c_inv,
            "date_min": str(dt_series.min()),
            "date_max": str(dt_series.max()),
            "unique_customers": int(df_s["Customer ID"].nunique(dropna=True)),
            "unique_stockcodes": int(df_s["StockCode"].astype(str).str.strip().nunique()),
            "unique_countries": int(df_s["Country"].nunique(dropna=True)),
        }
        del inv_str, dt_series
        gc.collect()

    wb.close()

    df = pd.concat(dfs, ignore_index=True)
    del dfs
    gc.collect()

    data_cols = [c for c in df.columns if c != "_source_sheet"]
    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])

    # Cache raw combined dataframe in staging (CSV) for fast downstream access if needed
    raw_csv_path = STAGING_DIR / "raw_combined.csv"
    df.to_csv(raw_csv_path, index=False)
    print(f"Cached raw combined data to {raw_csv_path}")

    inv_str = df["Invoice"].astype(str).str.strip()
    is_cancel = inv_str.str.startswith("C")

    total_dups = int(df[data_cols].duplicated().sum())
    exact_dup_rows_with_first = int(df[data_cols].duplicated(keep=False).sum())

    qty = df["Quantity"]
    price = df["Price"]

    neg_qty_with_c = int(((qty < 0) & is_cancel).sum())
    neg_qty_no_c = int(((qty < 0) & (~is_cancel)).sum())
    pos_qty_with_c = int(((qty > 0) & is_cancel).sum())

    year_series = df["InvoiceDate"].dt.year
    ym_series = df["InvoiceDate"].dt.to_period("M").astype(str)
    year_counts = {str(k): int(v) for k, v in year_series.value_counts().sort_index().items()}
    month_counts = {str(k): int(v) for k, v in ym_series.value_counts().sort_index().items()}

    country_counts = {str(k): int(v) for k, v in df["Country"].value_counts().head(10).items()}

    sc_str = df["StockCode"].astype(str).str.strip()
    non_digit_sc = sc_str[~sc_str.str[0].str.isdigit()].value_counts().head(15).to_dict()
    non_digit_sc = {str(k): int(v) for k, v in non_digit_sc.items()}

    combined = {
        "file_name": EXCEL_PATH.name,
        "file_size_bytes": EXCEL_PATH.stat().st_size,
        "sheet_count": len(sheet_names),
        "sheet_names": sheet_names,
        "total_rows": int(len(df)),
        "total_cols": len(data_cols),
        "columns": data_cols,
        "null_counts": {k: int(v) for k, v in df[data_cols].isna().sum().items()},
        "null_pct": {k: round(float(v) / len(df) * 100, 4) for k, v in df[data_cols].isna().sum().items()},
        "total_duplicate_rows": total_dups,
        "total_rows_in_duplicate_groups": exact_dup_rows_with_first,
        "quantity_stats": {
            "min": float(qty.min()),
            "max": float(qty.max()),
            "mean": round(float(qty.mean()), 4),
            "median": float(qty.median()),
            "negative_count": int((qty < 0).sum()),
            "zero_count": int((qty == 0).sum()),
            "positive_count": int((qty > 0).sum()),
        },
        "price_stats": {
            "min": float(price.min()),
            "max": float(price.max()),
            "mean": round(float(price.mean()), 4),
            "median": float(price.median()),
            "negative_count": int((price < 0).sum()),
            "zero_count": int((price == 0).sum()),
            "positive_count": int((price > 0).sum()),
        },
        "invoice_stats": {
            "unique_invoices": int(inv_str.nunique()),
            "starts_with_C_rows": int(is_cancel.sum()),
            "starts_with_C_unique_invoices": int(inv_str[is_cancel].nunique()),
            "neg_qty_with_C": neg_qty_with_c,
            "neg_qty_without_C": neg_qty_no_c,
            "pos_qty_with_C": pos_qty_with_c,
        },
        "date_min": str(df["InvoiceDate"].min()),
        "date_max": str(df["InvoiceDate"].max()),
        "unique_customers": int(df["Customer ID"].nunique(dropna=True)),
        "unique_stockcodes": int(sc_str.nunique()),
        "unique_descriptions": int(df["Description"].dropna().astype(str).str.strip().nunique()),
        "unique_countries": int(df["Country"].nunique(dropna=True)),
        "year_counts": year_counts,
        "month_counts": month_counts,
        "top_10_countries_by_rows": country_counts,
        "top_non_digit_stockcodes": non_digit_sc,
        "sheets": sheet_stats,
    }

    with open(AUDIT_JSON, "w", encoding="utf-8") as f:
        json.dump(combined, f, indent=2)
    print(f"Saved audit JSON to {AUDIT_JSON}")

    # Generate 6 Audit Visualizations
    # 1. Distribusi transaksi berdasarkan tahun
    fig, ax = plt.subplots(figsize=(7, 4.5))
    years = list(year_counts.keys())
    vals = list(year_counts.values())
    bars = ax.bar(years, vals, color=["#4A6FA5", "#2E5A88", "#1B3B6F"])
    ax.set_title("Distribusi Baris Transaksi Berdasarkan Tahun", fontsize=12, fontweight="bold")
    ax.set_xlabel("Tahun")
    ax.set_ylabel("Jumlah Baris Transaksi")
    for b in bars:
        ax.text(b.get_x() + b.get_width() / 2, b.get_height(), f"{int(b.get_height()):,}", ha="center", va="bottom", fontsize=9)
    plt.tight_layout()
    fig.savefig(CHART_DIR / "01_transactions_by_year.png", dpi=150)
    plt.close(fig)

    # 2. Missing value distribution
    null_series = df[data_cols].isna().sum()
    null_series = null_series[null_series > 0].sort_values(ascending=True)
    fig, ax = plt.subplots(figsize=(7, 4))
    bars = ax.barh(null_series.index, null_series.values, color="#D9534F")
    ax.set_title("Distribusi Missing Values per Kolom", fontsize=12, fontweight="bold")
    ax.set_xlabel("Jumlah Missing Values")
    for b in bars:
        pct = b.get_width() / len(df) * 100
        ax.text(b.get_width(), b.get_y() + b.get_height() / 2, f" {int(b.get_width()):,} ({pct:.2f}%)", va="center", fontsize=9)
    ax.set_xlim(0, null_series.max() * 1.28)
    plt.tight_layout()
    fig.savefig(CHART_DIR / "02_missing_values.png", dpi=150)
    plt.close(fig)

    # 3. Distribusi Quantity
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    qty_cats = ["Positif (>0)", "Negatif (<0)", "Nol (=0)"]
    qty_cat_vals = [combined["quantity_stats"]["positive_count"], combined["quantity_stats"]["negative_count"], combined["quantity_stats"]["zero_count"]]
    b1 = axes[0].bar(qty_cats, qty_cat_vals, color=["#4A6FA5", "#D9534F", "#999999"])
    axes[0].set_title("Kategori Nilai Quantity", fontsize=11, fontweight="bold")
    axes[0].set_ylabel("Jumlah Baris")
    for b in b1:
        axes[0].text(b.get_x() + b.get_width() / 2, b.get_height(), f"{int(b.get_height()):,}", ha="center", va="bottom", fontsize=9)
    qty_clip = qty[(qty > 0) & (qty <= 50)]
    axes[1].hist(qty_clip, bins=25, color="#4A6FA5", edgecolor="white")
    axes[1].set_title("Distribusi Quantity Positif (1–50 unit)", fontsize=11, fontweight="bold")
    axes[1].set_xlabel("Quantity")
    axes[1].set_ylabel("Frekuensi")
    plt.tight_layout()
    fig.savefig(CHART_DIR / "03_quantity_distribution.png", dpi=150)
    plt.close(fig)

    # 4. Distribusi Price
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    pr_cats = ["Positif (>0)", "Nol (=0)", "Negatif (<0)"]
    pr_cat_vals = [combined["price_stats"]["positive_count"], combined["price_stats"]["zero_count"], combined["price_stats"]["negative_count"]]
    b2 = axes[0].bar(pr_cats, pr_cat_vals, color=["#4A6FA5", "#F0AD4E", "#D9534F"])
    axes[0].set_title("Kategori Nilai Unit Price (£)", fontsize=11, fontweight="bold")
    axes[0].set_ylabel("Jumlah Baris")
    for b in b2:
        axes[0].text(b.get_x() + b.get_width() / 2, b.get_height(), f"{int(b.get_height()):,}", ha="center", va="bottom", fontsize=9)
    pr_clip = price[(price > 0) & (price <= 25)]
    axes[1].hist(pr_clip, bins=25, color="#2E5A88", edgecolor="white")
    axes[1].set_title("Distribusi Price Positif (£0.01–£25)", fontsize=11, fontweight="bold")
    axes[1].set_xlabel("Unit Price (£)")
    axes[1].set_ylabel("Frekuensi")
    plt.tight_layout()
    fig.savefig(CHART_DIR / "04_price_distribution.png", dpi=150)
    plt.close(fig)

    # 5. Distribusi transaksi pembatalan
    fig, ax = plt.subplots(figsize=(7, 4.5))
    c_labels = ["Normal Invoice\n(Non-C)", "Cancellation Invoice\n(Prefix 'C')"]
    c_vals = [int((~is_cancel).sum()), int(is_cancel.sum())]
    b3 = ax.bar(c_labels, c_vals, color=["#4A6FA5", "#D9534F"])
    ax.set_title("Proporsi Invoice Normal vs Pembatalan (Prefix 'C')", fontsize=12, fontweight="bold")
    ax.set_ylabel("Jumlah Baris")
    for b in b3:
        pct = b.get_height() / len(df) * 100
        ax.text(b.get_x() + b.get_width() / 2, b.get_height(), f"{int(b.get_height()):,} ({pct:.2f}%)", ha="center", va="bottom", fontsize=9)
    plt.tight_layout()
    fig.savefig(CHART_DIR / "05_cancellation_distribution.png", dpi=150)
    plt.close(fig)

    # 6. Jumlah transaksi per bulan
    fig, ax = plt.subplots(figsize=(12, 4.5))
    months = list(month_counts.keys())
    m_vals = list(month_counts.values())
    ax.plot(months, m_vals, marker="o", color="#2E5A88", linewidth=2)
    ax.set_title("Jumlah Baris Transaksi per Bulan (Des 2009 – Des 2011)", fontsize=12, fontweight="bold")
    ax.set_xlabel("Bulan")
    ax.set_ylabel("Jumlah Baris")
    plt.xticks(rotation=45, ha="right", fontsize=8)
    plt.tight_layout()
    fig.savefig(CHART_DIR / "06_monthly_transactions.png", dpi=150)
    plt.close(fig)

    print("Generated all 6 audit charts successfully.")


if __name__ == "__main__":
    audit_excel()
