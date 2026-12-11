# 09 — DATA GOVERNANCE & SECURITY FRAMEWORK

**Proyek:** Retail Sales & Customer Intelligence System  
**Cakupan:** Tata kelola data transaksi retail, Data Warehouse (`retail_dw.db`), segmentasi RFM, dan BI Dashboard.

> [!NOTE]
> Kerangka kerja ini merupakan rancangan tata kelola (*governance design*) yang disesuaikan dengan karakteristik dataset Online Retail II. Dokumen ini tidak mengklaim kepatuhan aktual perusahaan pemilik dataset terhadap regulasi tertentu tanpa audit operasional.

---

## 1. Data Ownership
| Domain Data | Data Owner (Peran Fungsional) | Tanggung Jawab Utama |
|---|---|---|
| Sales & Invoice Transactions | Head of Commercial / Sales Operations | Menetapkan definisi *Gross Sales*, *Cancellation*, dan kebijakan pencatatan invoice |
| Product Master (`StockCode`, `Description`) | Merchandising / Catalog Manager | Menjaga konsistensi kode SKU dan memisahkan kode non-produk (`POST`, `DOT`, `M`) |
| Customer & RFM Segments | Head of CRM / Customer Analytics | Menyetujui aturan segmentasi RFM dan penggunaan data pelanggan untuk kampanye |
| Data Warehouse & BI Platform | Head of Data / BI Lead | Menjamin keandalan pipeline ETL, ketersediaan Data Warehouse, dan kontrol akses |

## 2. Data Stewardship
- **Technical Data Steward (Data Engineer):** Memantau eksekusi ETL, deduplikasi lintas sumber, integritas *primary/foreign key*, dan pemeliharaan `cleaning_log.json`.
- **Business Data Steward (Senior BI Analyst):** Memvalidasi keselarasan definisi KPI (`06_KPI_CATALOG.md`) antara Data Warehouse dan dashboard, serta menindaklanjuti anomali transaksi (mis. `Price <= 0` atau `Quantity < 0` tanpa prefix `'C'`).

## 3. Data Dictionary
Dokumentasi skema tabel, tipe data, constraint, dan aturan bisnis tersimpan terpusat pada `04_DATA_WAREHOUSE/data_dictionary.md`. Setiap perubahan skema wajib melalui *schema review* dan pembaruan kamus data sebelum rilis.

## 4. Data Quality Framework (6 Dimensi)
1. **Completeness:** Memantau proporsi nilai kosong (`customer_id` kosong 22.77%, `description` kosong 0.41%) melalui `data_quality_report.md`.
2. **Uniqueness:** Menjalankan deduplikasi deterministik lintas worksheet (menghapus 34,335 baris duplikat pada audit awal).
3. **Validity:** Memastikan `unit_price > 0` dan `quantity > 0` untuk `SALE`, serta memisahkan `CANCELLATION` dan `INVALID_OR_ZERO_PRICE`.
4. **Consistency:** Menjamin rekonsiliasi angka antara `retail_cleaned.csv`, `fact_sales`, dan seluruh KPI dashboard melalui automated tests (`tests/test_dw_and_etl.py`).
5. **Timeliness:** Pipeline ETL batch dirancang untuk eksekusi terjadwal harian (*idempotent load*).
6. **Accuracy / Traceability:** Kolom `_source_sheet` dan `_source_row_id` dipertahankan untuk menelusuri setiap baris hingga ke workbook Excel sumber.

## 5. Metadata Management
- **Technical Metadata:** `04_DATA_WAREHOUSE/schema.sql`, `04_DATA_WAREHOUSE/erd_star_schema.md`.
- **Operational Metadata:** `03_ETL_PIPELINE/cleaning_log.json` (mencatat timestamp eksekusi UTC, jumlah baris masuk/keluar, dan ringkasan finansial).
- **Business Metadata:** `06_KPI_CATALOG.md` dan `03_ETL_PIPELINE/transformation_docs.md`.

## 6. Role-Based Access Control (RBAC)
| Peran | Layer Dashboard | Akses Data | Pembatasan |
|---|---|---|---|
| **Executive / Management** | Layer 1 (Monitoring) | Agregat KPI, tren revenue, top products, negara | Tidak memiliki akses unduh transaksi mentah |
| **Business / Category Manager** | Layer 1 & Layer 2 (Analysis) | Drill-down produk, negara, segmen RFM | Tidak dapat memodifikasi skema DW atau aturan ETL |
| **Operations / Finance Staff** | Layer 3 (Management/Detail) | Detail baris invoice (`Invoice`, `StockCode`, `Status`) | Akses `customer_id` dibatasi sesuai kebutuhan operasional (*need-to-know*) |
| **Data Engineer / Admin** | Full Pipeline & DW | Akses penuh ETL, `retail_dw.db`, dan logs | Perubahan produksi wajib melalui *code review* & *automated tests* |

## 7. Data Privacy & Minimisasi Data
- **Karakteristik Dataset:** Dataset hanya memuat `customer_id` (pengenal numerik pseudonim), **bukan** nama lengkap, alamat, email, nomor telepon, atau detail pembayaran.
- **Prinsip Minimisasi:** Hanya atribut yang diperlukan untuk analisis penjualan dan RFM yang dimuat ke Data Warehouse. Tidak ada pengayaan atribut pribadi fiktif.
- **Referensi Regulasi:** Untuk implementasi produksi di Inggris/Eropa, pemrosesan `customer_id` yang dapat dikaitkan dengan individu tunduk pada prinsip **UK GDPR / Data Protection Act 2018** (Article 5: *data minimisation*, *purpose limitation*, dan *storage limitation*) serta panduan **ICO (Information Commissioner's Office)** terkait pseudonimisasi.

## 8. Data Retention Policy (Rancangan Kebijakan)
- **Raw Staging (`data/staging/`):** Disimpan sementara untuk verifikasi dan audit ulang (rekomendasi retensi: 90 hari di lingkungan produksi, atau diarsipkan terenkripsi).
- **Data Warehouse (`fact_sales` & dimensi):** Disimpan untuk analisis tren historis multi-tahun (rekomendasi retensi: 5–7 tahun sesuai kebutuhan audit finansial dan analitik musiman, *memerlukan validasi legal/bisnis perusahaan*).
- **Logs (`cleaning_log.json`):** Disimpan minimal 1 tahun untuk keperluan audit jejak transformasi.

## 9. Audit Trail
- Setiap proses ETL mencatat waktu eksekusi (`etl_run_utc`), jumlah baris awal, jumlah duplikat yang dihapus, dan total finansial ke `03_ETL_PIPELINE/cleaning_log.json`.
- Setiap baris pada `fact_sales` menyimpan `source_sheet` untuk menelusuri asal worksheet.

## 10. Governed Self-Service BI
- Pengguna bisnis dapat melakukan eksplorasi mandiri melalui filter interaktif pada **Layer 2 Dashboard** (Tahun, Bulan, Negara, Produk, Segmen RFM) menggunakan metrik yang sudah terdefinisi baku di `fact_sales`.
- Pengguna tidak diperbolehkan membuat definisi KPI ad-hoc yang bertentangan dengan `06_KPI_CATALOG.md` tanpa persetujuan Business Data Steward.
