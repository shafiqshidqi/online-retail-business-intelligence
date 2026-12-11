# Web BI Dashboard Documentation — Retail Sales & Customer Intelligence System

**Versi:** 2.0.0 (Modern Editorial Enterprise BI Web Application)  
**Legacy Archive:** `07_BI_DASHBOARD/app.py` (Streamlit — dipertahankan sebagai pembanding dan arsip)

---

## 1. Arsitektur Aplikasi

Aplikasi web ini memisahkan *presentation layer* dan *data access layer* dengan arsitektur *client-server*:

```text
SQLite Star Schema DW (04_DATA_WAREHOUSE/retail_dw.db)
  + RFM & K-Means Outputs (05_CUSTOMER_INTELLIGENCE/*.csv)
  + ETL Audit Metadata (03_ETL_PIPELINE/cleaning_log.json)
        │
        ▼
Python FastAPI Backend (07_BI_DASHBOARD/backend/)
  - Parameterized SQLite read-only queries
  - Request validation (Pydantic / FastAPI Query)
  - LRU caching untuk agregasi analitik
  - Server-side pagination & sorting
        │
        ▼  JSON over HTTP
HTML5 + CSS3 + Vanilla JS + Plotly.js (07_BI_DASHBOARD/frontend/)
  - 3 Lapisan Wayne Eckerson (Monitoring, Analysis, Management)
  - Visualisasi Stephen Few (Editorial Enterprise BI)
```

---

## 2. Teknologi yang Digunakan

- **Backend:** Python 3.13, FastAPI, Uvicorn, Pydantic, SQLite3 (built-in, mode read-only URI).
- **Frontend:** HTML5, CSS3 (`Inter` typography, CSS Grid & Flexbox, responsive media queries), Vanilla JavaScript (`api.js`, `filters.js`, `charts.js`, `app.js`), Plotly.js (dibundel lokal di `frontend/assets/plotly.min.js` tanpa ketergantungan CDN).
- **Pengujian:** `pytest`, live Uvicorn HTTP tests, dan headless Chrome browser verification.

---

## 3. Dokumentasi Endpoint API

| Method | Endpoint | Deskripsi | Parameter Utama |
|---|---|---|---|
| `GET` | `/api/health` | Memeriksa status API dan koneksi ke `retail_dw.db` | — |
| `GET` | `/api/metadata` | Mengembalikan rentang tanggal (`2009-12-01` s.d. `2011-12-09`), waktu refresh ETL aktual (`etl_run_utc`), jumlah baris fakta, daftar negara, segmen RFM, dan status transaksi | — |
| `GET` | `/api/monitoring` | Layer 1: KPI utama (`net_revenue`, `gross_sales`, `cancellations`, `total_orders`, `unique_customers`, `net_aov`, `gross_aov`), tren bulanan, Top 10 produk, Top 10 negara | `start_date`, `end_date`, `countries`, `product_kw`, `exclude_non_product` |
| `GET` | `/api/analysis` | Layer 2: Agregasi bulanan & tahunan, Top produk (revenue & quantity), performa geografis, distribusi RFM, ringkasan segmen, dan evaluasi K-Means pendukung | Parameter global + `segments` |
| `GET` | `/api/transactions` | Layer 3: Detail baris transaksi dengan *server-side pagination*, pencarian, filter status, dan sorting aman (whitelist kolom) | Parameter global + `status`, `search`, `sort_by`, `sort_dir`, `page`, `page_size` |

---

## 4. Fitur & Tiga Lapisan Dashboard (Wayne Eckerson)

1. **Monitoring (Executive Overview):**
   - KPI strip: Total Net Revenue (**£19,013,836.27**), Total Orders (**40,077**), Unique Customers (**5,878**), Average Order Value (**£474.43** Net / **£510.92** Gross).
   - Tren bulanan Net Revenue vs Cancellations, Top 10 Produk, dan Top 10 Negara.
2. **Analysis (BI Analysis):**
   - *Sales Performance:* Grafik tren YoY per bulan & tabel ringkasan tahunan (2009–2011).
   - *Product Performance:* Top 10 berdasarkan unit terjual & scatter *Units Sold vs Net Revenue*.
   - *Geographic Performance:* Scatter *Orders (Log) vs Net AOV* & tabel Top 12 negara.
   - *Customer Intelligence:* Distribusi kontribusi Net Revenue per segmen RFM, distribusi frekuensi pembelian, tabel ringkasan 7 segmen RFM (5,837 pelanggan), serta tabel evaluasi *Supporting K-Means* (`k=2..6`) yang dipisahkan secara eksplisit dari label operasional RFM.
3. **Management (Transaction Details):**
   - Tabel operasional dengan *server-side pagination* (25/50/100 baris per halaman dari 1,033,036 baris), pencarian real-time (Invoice, StockCode, Description, Customer ID), filter status (`SALE`, `CANCELLATION`, `INVALID_OR_ZERO_PRICE`), sorting kolom, *loading state*, dan *empty state*.

---

## 5. Instalasi & Cara Menjalankan

```bash
# 1. Instal dependensi (dari root proyek atau 07_BI_DASHBOARD)
pip install -r 07_BI_DASHBOARD/requirements.txt

# 2. Jalankan server web FastAPI (dari folder 07_BI_DASHBOARD)
cd 07_BI_DASHBOARD
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Buka browser dan akses: **http://127.0.0.1:8000/**  
Dokumentasi OpenAPI interaktif tersedia di: **http://127.0.0.1:8000/docs**

---

## 6. Hasil Pengujian & Validasi

1. **Automated Web & API Tests (`07_BI_DASHBOARD/tests/test_web_dashboard.py`):** **5/5 PASSED**
   - Serving HTML & `plotly.min.js`.
   - Koneksi SQLite DW & metadata aktual.
   - Rekonsiliasi eksak KPI (`/api/monitoring`) dengan `fact_sales` (`£19,013,836.27`, `40,077` orders, `5,878` customers).
   - Filter negara & analisis RFM/K-Means (`/api/analysis`).
   - Pagination, filter status, proteksi SQL injection, dan validasi format tanggal `422` (`/api/transactions`).
2. **Browser Rendering & Screenshots (`07_BI_DASHBOARD/web_screenshots/`):**
   - Diverifikasi pada Chrome headless ukuran `1440×900` dan `1366×768`: `monitoring.png`, `monitoring_1366x768.png`, `analysis.png`, `customer_intelligence.png`, dan `management.png`.

---

## 7. Keterbatasan Saat Ini

- **Filter Global pada RFM:** Segmentasi RFM (`05_CUSTOMER_INTELLIGENCE/rfm_customer_segments.csv`) dihitung pada tingkat pelanggan untuk keseluruhan periode (`2011-12-10` reference date) sehingga filter tanggal/negara global pada toolbar memengaruhi metrik transaksi SQL (`Sales`, `Product`, `Geography`), sedangkan bagian Customer Intelligence difilter menggunakan pemilih **RFM Segment**.
- **Ekspor CSV Client-Side:** Fitur unduh CSV pada halaman Management belum ditambahkan pada versi web (pada versi Streamlit lama tersedia untuk baris yang ditampilkan) — dapat ditambahkan melalui endpoint streaming `/api/transactions/export` jika dibutuhkan.
