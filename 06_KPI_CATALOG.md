# 06 — KPI CATALOG: Retail Sales & Customer Intelligence System

> [!IMPORTANT]
> Seluruh nilai aktual pada katalog ini dihitung langsung dari `04_DATA_WAREHOUSE/retail_dw.db` dan `05_CUSTOMER_INTELLIGENCE/rfm_segment_summary.csv`. Karena dataset historis UCI tidak menyertakan target resmi perusahaan, kolom **Target / Benchmark** menggunakan **Historical Baseline** dari dataset atau diberi label **Proposed Target** (*asumsi perancangan yang memerlukan validasi manajemen*).

---

## Ringkasan KPI Utama

| No | Nama KPI | Nilai Aktual | Tipe Metrik | Sumber Tabel | Frekuensi Pembaruan |
|---:|---|---:|---|---|---|
| 1 | Total Net Revenue | **£19,013,836.27** | Derived Metric | `fact_sales` | Harian / Batch ETL |
| 2 | Total Orders (Valid Sale) | **40,077** invoice | Actual Data | `fact_sales` | Harian / Batch ETL |
| 3 | Total Unique Customers (Identified Sale) | **5,878** pelanggan | Actual Data | `fact_sales`, `dim_customer` | Harian / Batch ETL |
| 4 | Average Order Value (AOV — Gross / Net) | **£510.92** (Gross) / **£474.43** (Net) | Derived Metric | `fact_sales` | Harian / Mingguan |
| 5 | Average Purchase Frequency | **6.29** order/pelanggan | Derived Metric | `fact_sales`, `dim_customer` | Bulanan |
| 6 | Customer Retention Rate (2010 → 2011) | **62.89%** (2,661 / 4,231) | Derived Metric | `fact_sales`, `dim_date`, `dim_customer` | Tahunan / Kuartalan |
| 7 | Revenue Growth Rate (Jan–Nov 2010 vs 2011) | **+1.18%** | Derived Metric | `fact_sales`, `dim_date` | Bulanan / Tahunan |
| 8 | Customer Segment Distribution (RFM) | Champions **21.96%** (69.32% Rev) | Derived Metric | `rfm_segment_summary.csv` | Bulanan |

---

## Spesifikasi Detail per KPI

### 1. Total Net Revenue
- **Definisi Operasional:** Total pendapatan bersih dari seluruh transaksi penjualan valid (`SALE`) dikurangi nilai pembatalan (`CANCELLATION`) dan retur (`RETURN_OR_NEG_QTY`).
- **Rumus Matematis:**
  $$\text{Net Revenue} = \sum \text{gross\_sales} - \sum \text{cancellation\_amount} - \sum \text{return\_amount}$$
- **Sumber Tabel:** `fact_sales`
- **Frekuensi Pembaruan:** Harian (sesuai jadwal batch ETL).
- **Nilai Aktual:** **£19,013,836.27** (Gross Sales: £20,476,260.45; Cancellations: £1,462,424.18).
- **Target Benchmark:** *Historical Baseline* bulanan rata-rata (24 bulan penuh Jan 2010–Nov 2011): **£766,851.83/bulan** (atau **Proposed Target**: pertumbuhan moderat +5% YoY setelah validasi manajemen).
- **Threshold Status:**
  - **Hijau (On Track):** $\ge 100\%$ dari *historical monthly baseline* periode sebanding.
  - **Kuning (Warning):** $90\% - 99.9\%$ dari baseline.
  - **Merah (Critical):** $< 90\%$ dari baseline atau rasio pembatalan $> 10\%$ dari Gross Sales.

### 2. Total Orders (Valid Sale Invoices)
- **Definisi Operasional:** Jumlah nomor invoice unik dengan status `SALE` (`quantity > 0`, `unit_price > 0`, tanpa prefix `'C'`).
- **Rumus Matematis:**
  $$\text{Total Orders} = \text{COUNT}(\text{DISTINCT } \text{invoice} \mid \text{transaction\_status} = \text{'SALE'})$$
- **Sumber Tabel:** `fact_sales`
- **Frekuensi Pembaruan:** Harian.
- **Nilai Aktual:** **40,077** invoice valid.
- **Target Benchmark:** *Historical Baseline* periode Jan–Nov: **18,435** (2010) vs **17,582** (2011). Target resmi: *Belum dapat ditentukan* (memerlukan target kapasitas operasional perusahaan).
- **Threshold Status:** Hijau jika $\ge$ rata-rata bulan yang sama tahun sebelumnya; Kuning jika turun $1\%-10\%$; Merah jika turun $> 10\%$.

### 3. Total Unique Customers (Identified)
- **Definisi Operasional:** Jumlah `customer_id` unik yang tercatat pada transaksi `SALE`. *(243,007 baris raw tanpa `Customer ID` dikecualikan).*
- **Rumus Matematis:**
  $$\text{Unique Customers} = \text{COUNT}(\text{DISTINCT } \text{customer\_key} \mid \text{customer\_key} \neq -1 \land \text{transaction\_status} = \text{'SALE'})$$
- **Sumber Tabel:** `fact_sales`, `dim_customer`
- **Frekuensi Pembaruan:** Mingguan / Bulanan.
- **Nilai Aktual:** **5,878** pelanggan unik (`5,837` pelanggan memiliki `Net Monetary > £0`).
- **Target Benchmark:** *Historical Baseline*: **4,231** pelanggan aktif (2010) dan **4,219** (2011). Target resmi: *Belum dapat ditentukan*.
- **Threshold Status:** Hijau jika basis pelanggan aktif tahunan $\ge 4,200$; Kuning $3,800 - 4,199$; Merah $< 3,800$.

### 4. Average Order Value (AOV)
- **Definisi Operasional:** Rata-rata nilai transaksi per invoice valid (`SALE`). Disajikan dalam dua varian: *Gross AOV* dan *Net Revenue per Sale Order*.
- **Rumus Matematis:**
  $$\text{Gross AOV} = \frac{\sum \text{gross\_sales}}{\text{Total Valid Sale Orders}}, \quad \text{Net AOV} = \frac{\text{Net Revenue}}{\text{Total Valid Sale Orders}}$$
- **Sumber Tabel:** `fact_sales`
- **Frekuensi Pembaruan:** Mingguan / Bulanan.
- **Nilai Aktual:** **£510.92** (Gross AOV) | **£474.43** (Net AOV).
- **Target Benchmark:** *Historical Baseline* = **£474.43** (Net AOV); **Proposed Target** = £500.00 (+5.4% melalui bundling grosir — *memerlukan validasi bisnis*).
- **Threshold Status:** Hijau $\ge £474.43$; Kuning $£425.00 - £474.42$; Merah $< £425.00$.

### 5. Average Purchase Frequency
- **Definisi Operasional:** Rata-rata jumlah invoice valid unik per pelanggan teridentifikasi selama periode dataset.
- **Rumus Matematis:**
  $$\text{Avg Purchase Frequency} = \frac{\sum_{i=1}^{N} \text{Orders}_i}{N_{\text{customers}}}$$
- **Sumber Tabel:** `fact_sales`, `dim_customer`
- **Frekuensi Pembaruan:** Bulanan.
- **Nilai Aktual:** **6.29** order/pelanggan (Median: **3.00** order/pelanggan).
- **Target Benchmark:** *Historical Baseline* = **6.29**; **Proposed Target** untuk segmen *Potential Loyalists* & *Recent Customers* = menaikkan median frekuensi dari 1–3 menjadi $\ge 4$ order (*memerlukan validasi bisnis*).
- **Threshold Status:** Hijau $\ge 6.0$; Kuning $4.5 - 5.99$; Merah $< 4.5$.

### 6. Customer Retention Rate (2010 → 2011)
- **Definisi Operasional:** Persentase pelanggan teridentifikasi yang melakukan pembelian `SALE` pada tahun 2010 dan kembali melakukan pembelian `SALE` pada tahun 2011 (hingga 9 Desember 2011).
- **Rumus Matematis:**
  $$\text{Retention Rate}_{2010 \to 2011} = \frac{|C_{2010} \cap C_{2011}|}{|C_{2010}|} \times 100\%$$
- **Sumber Tabel:** `fact_sales`, `dim_date`, `dim_customer`
- **Frekuensi Pembaruan:** Tahunan / Kuartalan.
- **Nilai Aktual:** **62.89%** (`2,661` dari `4,231` pelanggan tahun 2010 bertransaksi kembali di 2011).
- **Catatan Keterbatasan:** Pelanggan yang tidak muncul pada 2011 tidak otomatis terbukti *churn* permanen karena data 2011 berhenti pada 9 Desember 2011 dan tidak tersedia status akun CRM.
- **Target Benchmark:** *Historical Baseline* = **62.89%**; **Proposed Target** = **65.00%** (*memerlukan validasi bisnis*).
- **Threshold Status:** Hijau $\ge 62.89\%$; Kuning $55.0\% - 62.88\%$; Merah $< 55.0\%$.

### 7. Revenue Growth Rate (Periode Sebanding: Jan–Nov 2010 vs Jan–Nov 2011)
- **Definisi Operasional:** Persentase perubahan Net Revenue antara periode Januari–November 2010 dan Januari–November 2011. Desember dikecualikan agar perbandingan adil karena data Desember 2011 hanya tersedia hingga tanggal 9.
- **Rumus Matematis:**
  $$\text{Growth Rate} = \frac{\text{Net Revenue}_{\text{Jan-Nov 2011}} - \text{Net Revenue}_{\text{Jan-Nov 2010}}}{\text{Net Revenue}_{\text{Jan-Nov 2010}}} \times 100\%$$
- **Sumber Tabel:** `fact_sales`, `dim_date`
- **Frekuensi Pembaruan:** Bulanan (YoY) / Tahunan.
- **Nilai Aktual:** **+1.18%** (`£8,568,706.40` vs `£8,469,038.69`).
- **Target Benchmark:** *Historical Baseline* = **+1.18% YoY**; Target resmi: *Belum dapat ditentukan*.
- **Threshold Status:** Hijau $> 0\%$; Kuning $-5\% - 0\%$; Merah $< -5\%$.

### 8. Customer Segment Distribution (RFM)
- **Definisi Operasional:** Proporsi jumlah pelanggan dan kontribusi Net Revenue dari masing-masing segmen RFM (dari 5,837 pelanggan dengan `Net Monetary > £0`).
- **Rumus Matematis:**
  $$\text{Segment Share}_s = \frac{\text{Customers}_s}{\sum \text{Customers}} \times 100\%, \quad \text{Revenue Share}_s = \frac{\text{Net Revenue}_s}{\sum \text{Net Revenue}} \times 100\%$$
- **Sumber Tabel:** `05_CUSTOMER_INTELLIGENCE/rfm_segment_summary.csv`
- **Frekuensi Pembaruan:** Bulanan.
- **Nilai Aktual:**
  - `Champions`: 21.96% pelanggan | 69.32% Net Revenue
  - `Loyal Customers`: 11.96% pelanggan | 11.24% Net Revenue
  - `At Risk`: 13.98% pelanggan | 8.46% Net Revenue
  - `Potential Loyalists`: 12.11% pelanggan | 3.80% Net Revenue
  - `Hibernating`: 26.02% pelanggan | 3.77% Net Revenue
  - `Others`: 11.12% pelanggan | 3.07% Net Revenue
  - `Recent Customers`: 2.84% pelanggan | 0.34% Net Revenue
- **Target Benchmark:** *Historical Baseline* (`Champions + Loyal` = 33.92% pelanggan, 80.56% Net Revenue; `At Risk + Hibernating` = 40.00% pelanggan). **Proposed Target**: Menurunkan proporsi `At Risk` di bawah 10% (*memerlukan validasi bisnis*).
- **Threshold Status:** Hijau jika porsi `Champions + Loyal` $\ge 33\%$; Kuning $25\% - 32.9\%$; Merah $< 25\%$ atau `At Risk` $> 15\%$.
