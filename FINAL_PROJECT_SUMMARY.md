# FINAL PROJECT SUMMARY — Retail Sales & Customer Intelligence System

**Status Proyek:** Selesai & Terverifikasi  
**Sumber Data:** `online_retail_II.xlsx` (UCI Machine Learning Repository, Dataset ID: 502)

---

## 1. Daftar Deliverables yang Berhasil Dibuat
1. **Data Audit Report:** `01_DATA_AUDIT_REPORT.md` + 6 grafik di `reports/audit_charts/`
2. **EDA Notebook:** `02_EXPLORATORY_DATA_ANALYSIS.ipynb` (tereksekusi penuh dengan output & 4 grafik di `reports/eda_charts/`)
3. **ETL Pipeline & Quality Docs:** `03_ETL_PIPELINE/` (`config.py`, `extract.py`, `transform.py`, `load.py`, `run_etl.py`, `cleaning_log.json`, `data_quality_report.md`, `transformation_docs.md`)
4. **Processed Dataset:** `data/processed/retail_cleaned.csv` (1,033,036 baris)
5. **Data Warehouse & Star Schema:** `04_DATA_WAREHOUSE/` (`schema.sql`, `seed.py`, `retail_dw.db`, `validate_integrity.py`, `erd_star_schema.md`, `data_dictionary.md`)
6. **RFM & Customer Segmentation:** `05_CUSTOMER_INTELLIGENCE/` (`rfm_analysis.py`, `rfm_customer_segments.csv`, `rfm_segment_summary.csv`, `kmeans_evaluation.csv`, `rfm_analysis_report.md`, dan 3 grafik)
7. **KPI Catalog:** `06_KPI_CATALOG.md`
8. **Interactive BI Dashboard:** `07_BI_DASHBOARD/app.py` (Streamlit + Plotly, 3 lapisan Wayne Eckerson) + 3 snapshot visual di `07_BI_DASHBOARD/screenshots/`
9. **Business Insights:** `documentation/08_BUSINESS_INSIGHTS.md`
10. **Data Governance & Security:** `documentation/09_DATA_GOVERNANCE_SECURITY.md`
11. **Roadmap & ROI Framework:** `documentation/10_ROADMAP_AND_ROI.md`
12. **Automated Tests:** `tests/test_dw_and_etl.py`
13. **Project Setup & Runner:** `requirements.txt`, `README.md`, `run_project.py`

---

## 2. Statistik Dataset Aktual
- **Workbook:** 2 worksheet (`Year 2009-2010`: 525,461 baris; `Year 2010-2011`: 541,910 baris), total raw **1,067,371** baris, 8 kolom.
- **Rentang Tanggal:** `2009-12-01 07:45:00` hingga `2011-12-09 12:50:00`.
- **Temuan Kritis:** Terdapat overlap periode **1–9 Desember 2010** di kedua worksheet, menyebabkan total **34,335** baris duplikat identik.
- **Missing Values (Raw):** `Customer ID` kosong 243,007 baris (22.77%); `Description` kosong 4,382 baris (0.41%).
- **Anomali:** `Quantity < 0` sebanyak 22,950 baris (19,493 dengan invoice `'C'`, 3,457 tanpa `'C'` dengan `Price = 0`); `Price = 0` sebanyak 6,202 baris; `Price < 0` sebanyak 5 baris.

---

## 3. Hasil Preprocessing (ETL)
- **Baris Bersih Setelah Deduplikasi:** **1,033,036** baris.
- **Klasifikasi Transaksi:**
  - `SALE`: **1,007,913** baris (97.57%)
  - `CANCELLATION`: **19,104** baris (1.85%)
  - `INVALID_OR_ZERO_PRICE`: **6,019** baris (0.58%)
- **Ringkasan Finansial:**
  - **Gross Sales:** £20,476,260.45
  - **Cancellation Amount:** £1,462,424.18
  - **Net Sales / Net Revenue:** **£19,013,836.27**

---

## 4. Hasil Segmentasi RFM & K-Means (5,837 Pelanggan)
*(Tanggal referensi: `2011-12-10`; 41 pelanggan dengan `Net Monetary <= £0` dikecualikan dari scoring).*
- **Champions:** 1,282 pelanggan (21.96%) | Net Revenue **£11,356,363.13** (**69.32%**)
- **Loyal Customers:** 698 pelanggan (11.96%) | Net Revenue **£1,841,673.51** (**11.24%**)
- **At Risk:** 816 pelanggan (13.98%) | Net Revenue **£1,386,707.19** (**8.46%**)
- **Potential Loyalists:** 707 pelanggan (12.11%) | Net Revenue **£622,888.22** (**3.80%**)
- **Hibernating:** 1,519 pelanggan (26.02%) | Net Revenue **£616,963.75** (**3.77%**)
- **Others:** 649 pelanggan (11.12%) | Net Revenue **£502,600.50** (**3.07%**)
- **Recent Customers:** 166 pelanggan (2.84%) | Net Revenue **£55,431.72** (**0.34%**)
- **K-Means Pendukung:** Silhouette tertinggi pada `k = 2` (`0.4387`), `k = 4` (`0.3669`).

---

## 5. KPI Aktual Utama
- **Total Net Revenue:** £19,013,836.27
- **Total Orders (`SALE`):** 40,077 invoice
- **Total Unique Customers (Identified `SALE`):** 5,878 pelanggan
- **Average Order Value (AOV):** £510.92 (Gross) | £474.43 (Net)
- **Average Purchase Frequency:** 6.29 order/pelanggan
- **Customer Retention Rate (2010 → 2011):** 62.89% (2,661 dari 4,231 pelanggan)
- **Revenue Growth Rate (Jan–Nov 2010 vs Jan–Nov 2011):** +1.18%

---

## 6. Status Implementasi Data Warehouse, Dashboard & Automated Tests
- **Data Warehouse (`04_DATA_WAREHOUSE/retail_dw.db`):** Aktif (SQLite 3, karena PostgreSQL/MySQL tidak tersedia di environment). Terdiri dari `fact_sales` (1,033,036 baris), `dim_date` (604), `dim_product` (5,304), `dim_customer` (5,943), `dim_geography` (43). `PRAGMA foreign_key_check` = **0 pelanggaran**.
- **BI Dashboard (`07_BI_DASHBOARD/app.py`):** Terverifikasi berjalan tanpa error melalui `streamlit.testing.v1.AppTest`, menerapkan 3 lapisan Wayne Eckerson dan prinsip visual Stephen Few.
- **Automated Tests (`tests/test_dw_and_etl.py`):** **7/7 PASSED** (`pytest`) — memvalidasi PK, FK, kalkulasi revenue, tipe data, kebijakan missing values, konsistensi agregasi ETL-DW, output RFM, dan konsistensi KPI dashboard dengan Data Warehouse.

---

## 7. Keterbatasan Dataset & Bagian yang Membutuhkan Validasi Manusia
1. **Tidak Ada Data Biaya/HPP & Margin:** Profitabilitas bersih tidak dapat dihitung.
2. **Tidak Ada Data Stok/Inventaris:** Analisis ketersediaan barang tidak dapat dilakukan.
3. **22.77% Transaksi Tanpa `Customer ID`:** Tidak dapat dimasukkan ke RFM dan retensi.
4. **Periode Desember 2011 Parsial (s.d. 9 Des 2011):** Perbandingan YoY wajib mengecualikan Desember.
5. **Variabel Memerlukan Validasi Bisnis (`Requires Business Validation`):** Target KPI resmi (*Proposed Targets*), parameter margin & biaya implementasi pada model ROI, serta penetapan resmi *Data Owner* dan kebijakan retensi data produksi.
