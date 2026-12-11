# 05 — Laporan Segmentasi Pelanggan RFM & K-Means

**Tanggal Referensi RFM:** `2011-12-10` (1 hari setelah tanggal transaksi `SALE` terakhir `2011-12-09`)  
**Cakupan Pelanggan:** 5,837 pelanggan teridentifikasi (`customer_id IS NOT NULL`) dengan minimal 1 transaksi `SALE` dan `Net Monetary > £0`.  
*(Catatan: 41 pelanggan dengan `Net Monetary <= £0` akibat pembatalan penuh dikecualikan dari scoring RFM agar tidak mendistorsi kuantil moneter).*

## 1. Metodologi Scoring RFM
- **Recency:** Selisih hari dari transaksi `SALE` terakhir hingga `2011-12-10`. Skor 5 = paling baru, Skor 1 = paling lama.
- **Frequency:** Jumlah invoice `SALE` unik. Skor 5 = paling sering, Skor 1 = paling jarang.
- **Monetary:** Total `Net Revenue` (`gross_sales - cancellation_amount`). Skor 5 = nilai terbesar.
- **Penanganan Nilai Sama (Ties):** Menggunakan `pd.qcut(..., q=5)` setelah `rank(method='first')` sehingga setiap kuintil memiliki jumlah pelanggan yang seimbang meskipun banyak pelanggan memiliki `Frequency = 1` atau `2`.

## 2. Profil Segmen RFM (Data Aktual)
```text
            Segment  Customers  Customer_Share_Pct  Avg_Recency_Days  Avg_Frequency  Avg_Monetary_GBP  Total_Net_Revenue_GBP  Revenue_Share_Pct
          Champions       1282               21.96         20.010920      17.171607       8858.317574            11356363.13              69.32
    Loyal Customers        698               11.96         83.179083       7.869628       2638.500731             1841673.51              11.24
            At Risk        816               13.98        365.530637       5.002451       1699.396066             1386707.19               8.46
Potential Loyalists        707               12.11         26.069307       2.603960        881.030014              622888.22               3.80
        Hibernating       1519               26.02        457.559579       1.260698        406.164417              616963.75               3.77
             Others        649               11.12        108.426810       2.130971        774.422958              502600.50               3.07
   Recent Customers        166                2.84         30.072289       1.000000        333.926024               55431.72               0.34
```

![Distribusi Segmen RFM](rfm_segment_distribution.png)
![Distribusi Variabel RFM](rfm_distributions.png)

## 3. Analisis Pendukung: K-Means Clustering
- **Pra-pemrosesan:** Transformasi `log1p` pada `Recency`, `Frequency`, `Monetary` untuk meredam *skewness*, diikuti standardisasi (`StandardScaler`).
- **Evaluasi Jumlah Cluster (`k = 2..6`):**
```text
 k  silhouette_score  davies_bouldin_index
 2            0.4387                0.8707
 3            0.3482                1.0333
 4            0.3669                0.9291
 5            0.3473                0.9467
 6            0.3350                0.9600
```
- **Cluster Optimal (berdasarkan Silhouette tertinggi):** `k = 2` (Silhouette = `0.4387`).
- **Keterbatasan:** K-Means mengasumsikan cluster berbentuk sferis pada ruang fitur log-standar dan sensitif terhadap skala fitur; oleh karena itu hasil K-Means digunakan sebagai validasi struktur data pendukung, sedangkan label bisnis operasional tetap menggunakan aturan RFM yang transparan.

![Evaluasi K-Means](kmeans_evaluation.png)

## 4. Rekomendasi Strategi Bisnis per Segmen
- **Champions:** Pertahankan dengan program loyalitas eksklusif, akses awal produk musiman, dan *VIP account handling*.
- **Loyal Customers:** Dorong peningkatan *basket size* melalui *cross-selling* dan paket grosir (*volume bundle*).
- **Potential Loyalists & Recent Customers:** Berikan insentif pembelian ulang (*second-order incentive*) dalam 30–60 hari pertama.
- **At Risk:** Lakukan kampanye reaktivasi terarah sebelum pelanggan benar-benar menjadi *Hibernating*.
- **Hibernating:** Evaluasi biaya reaktivasi; fokus pada kampanye berbiaya rendah (*automated email win-back*) atau penawaran musiman Q4.
