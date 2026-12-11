# 01 — DATA AUDIT REPORT: Online Retail II

**Proyek:** Retail Sales & Customer Intelligence System  
**Sumber Data:** `online_retail_II.xlsx` (UCI Machine Learning Repository — Dataset ID: 502)  
**Ukuran File:** 45,622,278 bytes (~43.51 MB)  
**Tanggal Audit:** 2026-12-11  

> [!IMPORTANT]
> Seluruh angka dan temuan dalam laporan ini dihasilkan langsung dari pemrosesan file `online_retail_II.xlsx` (kedua worksheet) tanpa data sintetis atau estimasi.

---

## 1. Struktur Workbook & Worksheet

Workbook `online_retail_II.xlsx` terdiri dari **2 worksheet** dengan struktur kolom yang identik (8 kolom):

| No | Worksheet Name | Jumlah Baris | Jumlah Kolom | Rentang Tanggal | Duplikat Internal Sheet | Pelanggan Unik | StockCode Unik | Negara Unik |
|---:|---|---:|---:|---|---:|---:|---:|---:|
| 1 | `Year 2009-2010` | 525,461 | 8 | `2009-12-01 07:45:00` – `2010-12-09 20:01:00` | 6,865 | 4,383 | 4,631 | 40 |
| 2 | `Year 2010-2011` | 541,910 | 8 | `2010-12-01 08:26:00` – `2011-12-09 12:50:00` | 5,268 | 4,372 | 4,070 | 38 |
| **Total** | **Gabungan (Raw)** | **1,067,371** | **8** | **`2009-12-01 07:45:00` – `2011-12-09 12:50:00`** | **34,335 (total gabungan)** | **5,942** | **5,304** | **43** |

### Temuan Kritis: Overlap Antar-Worksheet
Worksheet `Year 2009-2010` berakhir pada `2010-12-09 20:01:00`, sedangkan worksheet `Year 2010-2011` dimulai pada `2010-12-01 08:26:00`. Terdapat **irisan periode 1–9 Desember 2010** di kedua worksheet. Hal ini menyebabkan jumlah baris duplikat identik pada gabungan data melonjak menjadi **34,335 baris** (dibandingkan 6,865 + 5,268 = 12,133 duplikat internal masing-masing sheet). Deduplikasi lintas worksheet wajib dilakukan pada tahap ETL.

---

## 2. Skema Kolom, Tipe Data & Missing Values

| Kolom | Tipe Data (Raw) | Missing Values (Baris) | Persentase Missing | Keterangan |
|---|---|---:|---:|---|
| `Invoice` | `object` (string/int) | 0 | 0.00% | 53,628 invoice unik; 19,494 baris diawali `'C'` |
| `StockCode` | `object` | 0 | 0.00% | 5,304 kode unik (termasuk kode non-produk seperti `POST`, `DOT`, `M`, `BANK CHARGES`, `ADJUST`) |
| `Description` | `object` | 4,382 | 0.4105% | 2,928 di sheet 1; 1,454 di sheet 2; 5,655 deskripsi unik (trimmed) |
| `Quantity` | `int64` | 0 | 0.00% | Rentang: -80,995 hingga 80,995 |
| `InvoiceDate` | `datetime64[ns]` | 0 | 0.00% | Rentang: `2009-12-01 07:45:00` hingga `2011-12-09 12:50:00` |
| `Price` | `float64` | 0 | 0.00% | Rentang: £-53,594.36 hingga £38,970.00 |
| `Customer ID` | `float64` | 243,007 | 22.7669% | 107,927 di sheet 1; 135,080 di sheet 2; 5,942 pelanggan unik |
| `Country` | `object` | 0 | 0.00% | 43 negara unik (didominasi United Kingdom: 981,330 baris) |

---

## 3. Analisis Anomali: Quantity, Price, dan Invoice Pembatalan

### 3.1 Distribusi Quantity
- **Positif (`> 0`):** 1,044,421 baris (97.85%)
- **Negatif (`< 0`):** 22,950 baris (2.15%)
- **Nol (`= 0`):** 0 baris (0.00%)
- **Statistik Deskriptif:** Min = `-80,995`, Max = `80,995`, Mean = `9.9389`, Median = `3.0`.

### 3.2 Distribusi Price (Unit Price dalam £)
- **Positif (`> 0`):** 1,061,164 baris (99.42%)
- **Nol (`= 0`):** 6,202 baris (0.58%) — perlu diperiksa sebagai barang gratis/koreksi/missing price.
- **Negatif (`< 0`):** 5 baris (0.0005%) — anomali penyesuaian utang (*Adjust bad debt*).
- **Statistik Deskriptif:** Min = `£-53,594.36`, Max = `£38,970.00`, Mean = `£4.6494`, Median = `£2.10`.

### 3.3 Invoice Pembatalan (`C`) vs Quantity Negatif Tanpa `C`
- **Invoice diawali huruf `'C'`:** 19,494 baris (8,292 invoice unik).
  - 19,493 baris memiliki `Quantity < 0`.
  - 1 baris memiliki `Quantity > 0` dengan prefix `'C'` (anomali yang perlu ditangani pada ETL).
- **Quantity Negatif TANPA prefix `'C'`:** 3,457 baris. Baris-baris ini tidak diawali `'C'`, sehingga pada tahap ETL harus dipisahkan/diperiksa sebagai potensi retur, penyesuaian stok, atau transaksi tidak valid — bukan disamakan begitu saja dengan pembatalan invoice `'C'`.

### 3.4 Kode StockCode Non-Standar (Non-Digit Prefix)
Ditemukan beberapa `StockCode` yang bukan produk fisik reguler, antara lain: `POST` (2,122 baris), `DOT` (1,446), `M` (1,421), `C2` (282), `D` (177), `S` (104), `BANK CHARGES` (102), `ADJUST` (67), `AMAZONFEE` (43), dan kode voucher hadiah (`gift_0001_20`, `gift_0001_30`).

---

## 4. Visualisasi Audit Awal

### 4.1 Distribusi Transaksi Berdasarkan Tahun
- 2009 (Desember saja): **45,228** baris
- 2010: **522,714** baris
- 2011 (hingga 9 Desember): **499,429** baris

![Distribusi Transaksi Berdasarkan Tahun](reports/audit_charts/01_transactions_by_year.png)

### 4.2 Distribusi Missing Values
![Distribusi Missing Values](reports/audit_charts/02_missing_values.png)

### 4.3 Distribusi Quantity
![Distribusi Quantity](reports/audit_charts/03_quantity_distribution.png)

### 4.4 Distribusi Price
![Distribusi Price](reports/audit_charts/04_price_distribution.png)

### 4.5 Distribusi Transaksi Pembatalan
![Distribusi Transaksi Pembatalan](reports/audit_charts/05_cancellation_distribution.png)

### 4.6 Jumlah Transaksi per Bulan
![Jumlah Transaksi per Bulan](reports/audit_charts/06_monthly_transactions.png)

---

## 5. Implikasi untuk Tahap Selanjutnya (EDA & ETL)

1. **Deduplikasi Lintas Worksheet:** Wajib menghapus 34,335 baris duplikat identik (termasuk irisan 1–9 Desember 2010) sebelum agregasi penjualan agar tidak terjadi *double counting*.
2. **Klasifikasi Transaksi:** Memisahkan secara eksplisit antara *Valid Sales*, *Cancellation (`C`)*, *Non-C Negative Quantity / Adjustments*, dan *Invalid (`Price <= 0`)* sesuai aturan integritas data.
3. **Penanganan `Customer ID` Kosong:** 243,007 baris (22.77%) tanpa `Customer ID` tetap dipertahankan untuk analisis penjualan makro (jika valid), namun dikecualikan dari analisis RFM & segmentasi pelanggan.
4. **Penanganan `Description` Kosong:** 4,382 baris tanpa deskripsi tidak boleh diisi dengan nama fiktif; identifikasi tetap menggunakan `StockCode`.
