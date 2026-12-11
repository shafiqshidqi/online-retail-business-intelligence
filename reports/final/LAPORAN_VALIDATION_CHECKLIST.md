# Laporan Validation Checklist — Quality Control

Pemeriksaan kualitas akhir terhadap `reports/final/LAPORAN_UAS_BUSINESS_INTELLIGENCE_RETAIL_SALES_CUSTOMER_INTELLIGENCE.docx` beserta artefak pendukungnya.

## A. Data Validation
| Item Pemeriksaan | Nilai / Bukti Terverifikasi | Status |
|---|---|---|
| Total baris raw (`online_retail_II.xlsx`) | 1.067.371 baris (2 sheets) | `Verified` |
| Duplikat lintas sheet dihapus | 34.335 baris → 1.033.036 baris bersih (`cleaning_log.json`) | `Verified` |
| Klasifikasi status ETL | `SALE`: 1.007.913; `CANCELLATION`: 19.103; `INVALID_OR_ZERO_PRICE`: 6.020 | `Verified` |
| Finansial (GBP) | Gross: £20.476.260,45; Cancel: £1.462.424,18; Net: £19.013.836,27 | `Verified` |
| Penanganan `Customer ID` kosong | 235.151 baris bersih → `customer_key = -1`, dikecualikan dari RFM | `Verified` |

## B. Technical & Dashboard Validation
| Item Pemeriksaan | Bukti | Status |
|---|---|---|
| Star Schema (`retail_dw.db`) | `fact_sales` + 4 dimensi, 0 pelanggaran FK | `Verified` |
| Automated Tests (`pytest`) | 12/12 PASSED (`test_dw_and_etl.py` + `test_web_dashboard.py`) | `Verified` |
| Web BI Dashboard & Screenshots | 5 screenshot aktual di `07_BI_DASHBOARD/web_screenshots/` | `Verified` |
| Ekspor PDF via Word COM | Word COM menggantung pada sesi background non-interaktif; perlu dibuka manual di Microsoft Word → Save As PDF | `Not Available` |

## C. Academic & Integrity Validation
| Item Pemeriksaan | Bukti / Catatan | Status |
|---|---|---|
| Kelengkapan 5 Bab (Bab I–V) | Seluruh bab, 12 tabel, 10 gambar, Daftar Pustaka APA 7 tersedia (4.143 kata; ~18–22 halaman A4) | `Verified` |
| Pembaharuan Daftar Isi (TOC) otomatis | Field TOC disematkan; klik kanan → *Update Field* di Microsoft Word sebelum cetak/PDF | `Requires Human Confirmation` |
| Identitas Tim & Persentase Kontribusi | Menggunakan placeholder `[Nama 1] / [NIM 1]` pada Tabel 0.1 | `Requires Human Confirmation` |
| Target KPI (`Proposed Target`), RBAC, Governance, & Timeline 12 Minggu | Diberi label eksplisit sebagai rancangan/asumsi perencanaan | `Proposed Design` |
| Parameter Biaya & Margin ROI (`m_margin`, `alpha_react`, `beta_cancel`, biaya) | Ditandai `Requires Business Validation`; simulasi diberi label `SIMULASI/ASUMSI` | `Requires Human Confirmation` |
