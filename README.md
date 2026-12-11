# Retail Sales & Customer Intelligence System

**Subjudul:** Integrated Business Intelligence for Sales Performance Monitoring and Customer Segmentation  
**Domain:** Commercial Sector — Online Retail / E-Commerce (Dataset: UCI Online Retail II)

## Struktur Proyek
- `online_retail_II.xlsx` — Dataset sumber asli (2 worksheet, 1,067,371 baris).
- `01_DATA_AUDIT_REPORT.md` — Laporan audit data awal & 6 grafik audit (`reports/audit_charts/`).
- `02_EXPLORATORY_DATA_ANALYSIS.ipynb` — Notebook EDA lengkap dengan output & visualisasi aktual.
- `03_ETL_PIPELINE/` — Pipeline ETL modular (`extract.py`, `transform.py`, `load.py`, `run_etl.py`) beserta `cleaning_log.json`, `data_quality_report.md`, dan `transformation_docs.md`.
- `data/staging/` & `data/processed/` — Staging cache dan dataset bersih (`retail_cleaned.csv`).
- `04_DATA_WAREHOUSE/` — Star Schema SQLite (`retail_dw.db`), `schema.sql`, `seed.py`, `validate_integrity.py`, `erd_star_schema.md`, dan `data_dictionary.md`.
- `05_CUSTOMER_INTELLIGENCE/` — Segmentasi RFM & evaluasi K-Means (`rfm_analysis.py`, `rfm_customer_segments.csv`, `rfm_segment_summary.csv`, `rfm_analysis_report.md`, dan grafik).
- `06_KPI_CATALOG.md` — Katalog 8 KPI utama dengan definisi operasional, rumus, nilai aktual, dan threshold.
- `07_BI_DASHBOARD/` — Aplikasi web BI utama berbasis **FastAPI + HTML/CSS/JS + Plotly.js** (`backend/`, `frontend/`, `web_screenshots/`, `WEB_DASHBOARD_DOCUMENTATION.md`) serta arsip versi Streamlit (`app.py`).
- `documentation/` — `08_BUSINESS_INSIGHTS.md`, `09_DATA_GOVERNANCE_SECURITY.md`, dan `10_ROADMAP_AND_ROI.md`.
- `tests/test_dw_and_etl.py` — Automated test suite (7 pengujian integritas ETL, DW, RFM, dan KPI dashboard).
- `run_project.py` — Orkestrator pipeline end-to-end.

## Cara Menjalankan

1. **Instalasi dependensi:**
   ```bash
   pip install -r requirements.txt
   ```
2. **Menjalankan seluruh pipeline (ETL → Data Warehouse → Validasi → RFM → Pengujian):**
   ```bash
   python run_project.py
   ```
3. **Menjalankan BI Web Dashboard Utama (FastAPI + HTML/CSS/JS):**
   ```bash
   cd 07_BI_DASHBOARD
   python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
   ```
   Buka `http://127.0.0.1:8000/` di browser. *(Versi arsip Streamlit tetap tersedia via `streamlit run 07_BI_DASHBOARD/app.py`)*.
4. **Menjalankan Automated Tests:**
   ```bash
   python -m pytest tests/test_dw_and_etl.py 07_BI_DASHBOARD/tests/test_web_dashboard.py -v
   ```
