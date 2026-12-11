"""Phase 5: RFM Customer Segmentation & Supporting K-Means Analysis."""
import sqlite3
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score, davies_bouldin_score

sns.set_theme(style="whitegrid")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = PROJECT_ROOT / "04_DATA_WAREHOUSE" / "retail_dw.db"
OUT_DIR = Path(__file__).resolve().parent


def assign_rfm_segment(row: pd.Series) -> str:
    r, f, m = row["R_score"], row["F_score"], row["M_score"]
    if r >= 4 and f >= 4 and m >= 4:
        return "Champions"
    if r >= 3 and f >= 4:
        return "Loyal Customers"
    if r >= 4 and f in (2, 3):
        return "Potential Loyalists"
    if r >= 4 and f == 1:
        return "Recent Customers"
    if r <= 2 and f >= 3:
        return "At Risk"
    if r <= 2 and f <= 2:
        return "Hibernating"
    return "Others"


def run_rfm():
    conn = sqlite3.connect(DB_PATH)
    max_date_str = pd.read_sql_query(
        "SELECT MAX(invoice_timestamp) AS max_dt FROM fact_sales WHERE transaction_status = 'SALE'",
        conn
    ).iloc[0, 0]
    max_sale_date = pd.to_datetime(max_date_str).normalize()
    ref_date = max_sale_date + pd.Timedelta(days=1)
    print(f"Max SALE date: {max_sale_date.date()} | RFM Reference Date: {ref_date.date()}")

    query = """
    SELECT
        dc.customer_id,
        MAX(CASE WHEN fs.transaction_status = 'SALE' THEN fs.invoice_timestamp END) AS last_purchase,
        COUNT(DISTINCT CASE WHEN fs.transaction_status = 'SALE' THEN fs.invoice END) AS Frequency,
        ROUND(SUM(fs.gross_sales), 2) AS Gross_Monetary,
        ROUND(SUM(fs.cancellation_amount), 2) AS cancellation_amount
    FROM fact_sales fs
    JOIN dim_customer dc ON fs.customer_key = dc.customer_key
    WHERE dc.customer_id IS NOT NULL
      AND fs.transaction_status IN ('SALE', 'CANCELLATION')
    GROUP BY dc.customer_id
    HAVING Frequency > 0
    """
    rfm = pd.read_sql_query(query, conn)
    conn.close()

    rfm["last_purchase"] = pd.to_datetime(rfm["last_purchase"])
    rfm["Recency"] = (ref_date - rfm["last_purchase"].dt.normalize()).dt.days
    rfm["Monetary"] = (rfm["Gross_Monetary"] - rfm["cancellation_amount"]).round(2)

    # Identify customers with Net Monetary <= 0 (e.g. full cancellations)
    zero_or_neg = rfm[rfm["Monetary"] <= 0].copy()
    rfm_valid = rfm[rfm["Monetary"] > 0].copy().reset_index(drop=True)
    print(f"Customers with SALE & Net Monetary > 0: {len(rfm_valid):,} | Net Monetary <= 0 excluded from scoring: {len(zero_or_neg):,}")

    # Quantile-based scoring (1..5) with rank(method='first') to break ties cleanly
    rfm_valid["R_score"] = pd.qcut(rfm_valid["Recency"].rank(method="first"), q=5, labels=[5, 4, 3, 2, 1]).astype(int)
    rfm_valid["F_score"] = pd.qcut(rfm_valid["Frequency"].rank(method="first"), q=5, labels=[1, 2, 3, 4, 5]).astype(int)
    rfm_valid["M_score"] = pd.qcut(rfm_valid["Monetary"].rank(method="first"), q=5, labels=[1, 2, 3, 4, 5]).astype(int)
    rfm_valid["RFM_Score_Str"] = rfm_valid["R_score"].astype(str) + rfm_valid["F_score"].astype(str) + rfm_valid["M_score"].astype(str)
    rfm_valid["RFM_Total"] = rfm_valid["R_score"] + rfm_valid["F_score"] + rfm_valid["M_score"]
    rfm_valid["Segment"] = rfm_valid.apply(assign_rfm_segment, axis=1)

    # K-Means Supporting Analysis
    X_log = np.log1p(rfm_valid[["Recency", "Frequency", "Monetary"]])
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X_log)

    km_eval = []
    best_k, best_sil = 2, -1.0
    best_labels = None
    for k in range(2, 7):
        km = KMeans(n_clusters=k, random_state=42, n_init=10)
        labels = km.fit_predict(X_scaled)
        sil = silhouette_score(X_scaled, labels)
        dbi = davies_bouldin_score(X_scaled, labels)
        km_eval.append({"k": k, "silhouette_score": round(float(sil), 4), "davies_bouldin_index": round(float(dbi), 4)})
        if sil > best_sil:
            best_sil = sil
            best_k = k
            best_labels = labels

    rfm_valid["KMeans_Cluster"] = best_labels
    km_eval_df = pd.DataFrame(km_eval)
    km_eval_df.to_csv(OUT_DIR / "kmeans_evaluation.csv", index=False)

    # Segment Summary
    seg_summary = rfm_valid.groupby("Segment").agg(
        Customers=("customer_id", "count"),
        Avg_Recency_Days=("Recency", "mean"),
        Median_Recency_Days=("Recency", "median"),
        Avg_Frequency=("Frequency", "mean"),
        Median_Frequency=("Frequency", "median"),
        Avg_Monetary_GBP=("Monetary", "mean"),
        Median_Monetary_GBP=("Monetary", "median"),
        Total_Net_Revenue_GBP=("Monetary", "sum"),
    ).reset_index()
    seg_summary["Customer_Share_Pct"] = (seg_summary["Customers"] / len(rfm_valid) * 100).round(2)
    seg_summary["Revenue_Share_Pct"] = (seg_summary["Total_Net_Revenue_GBP"] / seg_summary["Total_Net_Revenue_GBP"].sum() * 100).round(2)
    seg_summary = seg_summary.sort_values("Total_Net_Revenue_GBP", ascending=False)

    rfm_valid.to_csv(OUT_DIR / "rfm_customer_segments.csv", index=False)
    seg_summary.to_csv(OUT_DIR / "rfm_segment_summary.csv", index=False)

    # Charts
    # 1. Segment distribution (Customers vs Revenue Share)
    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    s_sorted = seg_summary.sort_values("Customers", ascending=True)
    axes[0].barh(s_sorted["Segment"], s_sorted["Customers"], color="#4A6FA5")
    axes[0].set_title("Jumlah Pelanggan per Segmen RFM", fontsize=11, fontweight="bold")
    axes[0].set_xlabel("Jumlah Pelanggan")
    for idx, val in enumerate(s_sorted["Customers"]):
        axes[0].text(val, idx, f" {val:,}", va="center", fontsize=9)

    r_sorted = seg_summary.sort_values("Total_Net_Revenue_GBP", ascending=True)
    axes[1].barh(r_sorted["Segment"], r_sorted["Total_Net_Revenue_GBP"], color="#2E5A88")
    axes[1].set_title("Total Net Revenue (£) per Segmen RFM", fontsize=11, fontweight="bold")
    axes[1].set_xlabel("Total Net Revenue (£)")
    plt.tight_layout()
    fig.savefig(OUT_DIR / "rfm_segment_distribution.png", dpi=150)
    plt.close(fig)

    # 2. RFM Distributions
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.2))
    axes[0].hist(rfm_valid["Recency"], bins=30, color="#4A6FA5", edgecolor="white")
    axes[0].set_title("Distribusi Recency (Hari)", fontsize=11, fontweight="bold")
    axes[1].hist(rfm_valid["Frequency"].clip(upper=30), bins=30, color="#2E5A88", edgecolor="white")
    axes[1].set_title("Distribusi Frequency (Clipped <=30)", fontsize=11, fontweight="bold")
    axes[2].hist(rfm_valid["Monetary"].clip(upper=rfm_valid["Monetary"].quantile(0.95)), bins=30, color="#1B3B6F", edgecolor="white")
    axes[2].set_title("Distribusi Net Monetary (<=P95, £)", fontsize=11, fontweight="bold")
    plt.tight_layout()
    fig.savefig(OUT_DIR / "rfm_distributions.png", dpi=150)
    plt.close(fig)

    # 3. K-Means Evaluation
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    axes[0].plot(km_eval_df["k"], km_eval_df["silhouette_score"], marker="o", color="#2E5A88")
    axes[0].set_title("Silhouette Score vs Jumlah Cluster (k)", fontsize=11, fontweight="bold")
    axes[0].set_xlabel("k")
    axes[0].set_ylabel("Silhouette Score")
    axes[1].plot(km_eval_df["k"], km_eval_df["davies_bouldin_index"], marker="o", color="#D9534F")
    axes[1].set_title("Davies-Bouldin Index vs Jumlah Cluster (k)", fontsize=11, fontweight="bold")
    axes[1].set_xlabel("k")
    axes[1].set_ylabel("Davies-Bouldin Index (lebih rendah lebih baik)")
    plt.tight_layout()
    fig.savefig(OUT_DIR / "kmeans_evaluation.png", dpi=150)
    plt.close(fig)

    # Report Markdown
    seg_md_table = seg_summary[[
        "Segment", "Customers", "Customer_Share_Pct", "Avg_Recency_Days",
        "Avg_Frequency", "Avg_Monetary_GBP", "Total_Net_Revenue_GBP", "Revenue_Share_Pct"
    ]].to_string(index=False)

    km_md_table = km_eval_df.to_string(index=False)

    report = f"""# 05 — Laporan Segmentasi Pelanggan RFM & K-Means

**Tanggal Referensi RFM:** `{ref_date.date()}` (1 hari setelah tanggal transaksi `SALE` terakhir `{max_sale_date.date()}`)  
**Cakupan Pelanggan:** {len(rfm_valid):,} pelanggan teridentifikasi (`customer_id IS NOT NULL`) dengan minimal 1 transaksi `SALE` dan `Net Monetary > £0`.  
*(Catatan: {len(zero_or_neg):,} pelanggan dengan `Net Monetary <= £0` akibat pembatalan penuh dikecualikan dari scoring RFM agar tidak mendistorsi kuantil moneter).*

## 1. Metodologi Scoring RFM
- **Recency:** Selisih hari dari transaksi `SALE` terakhir hingga `{ref_date.date()}`. Skor 5 = paling baru, Skor 1 = paling lama.
- **Frequency:** Jumlah invoice `SALE` unik. Skor 5 = paling sering, Skor 1 = paling jarang.
- **Monetary:** Total `Net Revenue` (`gross_sales - cancellation_amount`). Skor 5 = nilai terbesar.
- **Penanganan Nilai Sama (Ties):** Menggunakan `pd.qcut(..., q=5)` setelah `rank(method='first')` sehingga setiap kuintil memiliki jumlah pelanggan yang seimbang meskipun banyak pelanggan memiliki `Frequency = 1` atau `2`.

## 2. Profil Segmen RFM (Data Aktual)
```text
{seg_md_table}
```

![Distribusi Segmen RFM](rfm_segment_distribution.png)
![Distribusi Variabel RFM](rfm_distributions.png)

## 3. Analisis Pendukung: K-Means Clustering
- **Pra-pemrosesan:** Transformasi `log1p` pada `Recency`, `Frequency`, `Monetary` untuk meredam *skewness*, diikuti standardisasi (`StandardScaler`).
- **Evaluasi Jumlah Cluster (`k = 2..6`):**
```text
{km_md_table}
```
- **Cluster Optimal (berdasarkan Silhouette tertinggi):** `k = {best_k}` (Silhouette = `{best_sil:.4f}`).
- **Keterbatasan:** K-Means mengasumsikan cluster berbentuk sferis pada ruang fitur log-standar dan sensitif terhadap skala fitur; oleh karena itu hasil K-Means digunakan sebagai validasi struktur data pendukung, sedangkan label bisnis operasional tetap menggunakan aturan RFM yang transparan.

![Evaluasi K-Means](kmeans_evaluation.png)

## 4. Rekomendasi Strategi Bisnis per Segmen
- **Champions:** Pertahankan dengan program loyalitas eksklusif, akses awal produk musiman, dan *VIP account handling*.
- **Loyal Customers:** Dorong peningkatan *basket size* melalui *cross-selling* dan paket grosir (*volume bundle*).
- **Potential Loyalists & Recent Customers:** Berikan insentif pembelian ulang (*second-order incentive*) dalam 30–60 hari pertama.
- **At Risk:** Lakukan kampanye reaktivasi terarah sebelum pelanggan benar-benar menjadi *Hibernating*.
- **Hibernating:** Evaluasi biaya reaktivasi; fokus pada kampanye berbiaya rendah (*automated email win-back*) atau penawaran musiman Q4.
"""
    (OUT_DIR / "rfm_analysis_report.md").write_text(report, encoding="utf-8")
    print("RFM analysis & K-Means completed successfully.")


if __name__ == "__main__":
    run_rfm()
