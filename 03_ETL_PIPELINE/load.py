"""Load module: persists processed dataset, cleaning log, and data quality documentation."""
import json
from datetime import datetime, timezone
from typing import Dict, Any
import pandas as pd

from config import (
    PROCESSED_DIR,
    PROCESSED_CLEAN_CSV,
    CLEANING_LOG_JSON,
    DATA_QUALITY_REPORT_MD,
    TRANSFORMATION_DOCS_MD,
    get_logger,
)

logger = get_logger("etl.load")


def load_outputs(df: pd.DataFrame, log: Dict[str, Any]) -> None:
    """Write cleaned dataset and ETL documentation idempotently."""
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    # Save processed dataset
    df.to_csv(PROCESSED_CLEAN_CSV, index=False)
    logger.info(f"Saved processed dataset ({len(df):,} rows) to {PROCESSED_CLEAN_CSV}")

    # Enrich log with timestamp
    log["etl_run_utc"] = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    with open(CLEANING_LOG_JSON, "w", encoding="utf-8") as f:
        json.dump(log, f, indent=2)
    logger.info(f"Saved cleaning log to {CLEANING_LOG_JSON}")

    fin = log["financial_summary_gbp"]
    tx = log["transaction_status_counts"]
    out = log["outlier_analysis_sale_rows"]

    dq_md = f"""# Data Quality Report — Online Retail II ETL

**Waktu Eksekusi ETL:** {log['etl_run_utc']}  
**Output Dataset:** `data/processed/retail_cleaned.csv`  

## 1. Ringkasan Volume Data
| Tahap | Jumlah Baris | Keterangan |
|---|---:|---|
| Raw Combined (2 Worksheets) | {log['raw_rows']:,} | Gabungan `Year 2009-2010` + `Year 2010-2011` |
| Duplikat Identik Dihapus | -{log['duplicates_removed']:,} | Termasuk overlap tanggal 1–9 Desember 2010 |
| **Total Baris Setelah Deduplikasi** | **{log['rows_after_dedup']:,}** | **Disimpan ke `retail_cleaned.csv`** |

## 2. Klasifikasi Transaksi
| Status Transaksi | Jumlah Baris | Persentase |
|---|---:|---:|
| `SALE` | {tx.get('SALE', 0):,} | {tx.get('SALE', 0) / log['rows_after_dedup'] * 100:.2f}% |
| `CANCELLATION` | {tx.get('CANCELLATION', 0):,} | {tx.get('CANCELLATION', 0) / log['rows_after_dedup'] * 100:.2f}% |
| `RETURN_OR_NEG_QTY` | {tx.get('RETURN_OR_NEG_QTY', 0):,} | {tx.get('RETURN_OR_NEG_QTY', 0) / log['rows_after_dedup'] * 100:.2f}% |
| `INVALID_OR_ZERO_PRICE` | {tx.get('INVALID_OR_ZERO_PRICE', 0):,} | {tx.get('INVALID_OR_ZERO_PRICE', 0) / log['rows_after_dedup'] * 100:.2f}% |

## 3. Penanganan Missing Values (Setelah Deduplikasi)
- **`customer_id` kosong:** {log['missing_customer_id_rows']:,} baris ({log['missing_customer_id_pct']:.2f}%).  
  *Kebijakan:* Tetap dipertahankan untuk analisis penjualan agregat apabila berstatus `SALE`/`CANCELLATION`, namun **dikecualikan** dari analisis RFM & segmentasi pelanggan. Tidak ada imputasi identitas fiktif.
- **`description` kosong:** {log['missing_description_rows']:,} baris ({log['missing_description_pct']:.2f}%).  
  *Kebijakan:* Tidak diisi dengan nama produk buatan; identifikasi tetap menggunakan `stock_code`.
- **`invoice_date` invalid:** {log['invalid_dates']:,} baris.

## 4. Ringkasan Nilai Finansial (GBP)
| Metrik | Nilai (£) |
|---|---:|
| Gross Sales (`SALE`) | £{fin['gross_sales']:,.2f} |
| Cancellation Amount (`CANCELLATION`) | £{fin['cancellation_amount']:,.2f} |
| Return / Non-C Negative Amount | £{fin['return_amount']:,.2f} |
| **Net Sales** (`Gross - Cancellation - Return`) | **£{fin['net_sales']:,.2f}** |

## 5. Dokumentasi Outlier (Baris `SALE`, Tidak Dihapus)
- **Quantity:** Batas atas IQR = {out['quantity_iqr_upper_fence']:,} unit ({out['quantity_above_iqr_count']:,} baris di atas IQR); Persentil ke-99.9 = {out['quantity_p999']:,}; Maksimum = {out['quantity_max']:,}.
- **Revenue:** Batas atas IQR = £{out['revenue_iqr_upper_fence']:,.2f} ({out['revenue_above_iqr_count']:,} baris di atas IQR); Persentil ke-99.9 = £{out['revenue_p999']:,.2f}; Maksimum = £{out['revenue_max']:,.2f}.
- **Kebijakan:** {out['policy']}
"""
    DATA_QUALITY_REPORT_MD.write_text(dq_md, encoding="utf-8")
    logger.info(f"Saved data quality report to {DATA_QUALITY_REPORT_MD}")

    trans_md = """# Dokumentasi Transformasi Data (ETL)

1. **Extract (`extract.py`)**: Membaca kedua worksheet (`Year 2009-2010` dan `Year 2010-2011`) secara konsisten dengan menambahkan kolom asal `_source_sheet` dan `_source_row_id` untuk keterlacakan penuh (*data lineage*).
2. **Standardisasi Skema (`transform.py`)**: Mengubah nama kolom menjadi *snake_case* (`invoice`, `stock_code`, `description`, `quantity`, `invoice_date`, `unit_price`, `customer_id`, `country`).
3. **Deduplikasi Lintas Worksheet**: Menghapus baris duplikat identik pada 8 kolom bisnis (`keep='first'`), menghilangkan overlap periode 1–9 Desember 2010 dan duplikat internal sheet.
4. **Konversi Tipe & Normalisasi Teks**:
   - `invoice_date` → `datetime64[ns]`.
   - `quantity` → `int64`, `unit_price` → `float64`, `customer_id` → nullable `Int64`.
   - `description` → pembersihan spasi berlebih (*whitespace trimming*) tanpa mengubah makna atau mengisi nilai kosong.
5. **Klasifikasi Transaksi**:
   - `SALE`: `invoice` tidak diawali `'C'`, `quantity > 0`, `unit_price > 0`.
   - `CANCELLATION`: `invoice` diawali `'C'`, `quantity < 0`, `unit_price > 0`.
   - `RETURN_OR_NEG_QTY`: `invoice` tidak diawali `'C'`, `quantity < 0`, `unit_price > 0`.
   - `INVALID_OR_ZERO_PRICE`: `unit_price <= 0` atau anomali lainnya.
6. **Perhitungan Revenue**:
   - `revenue = quantity * unit_price`
   - `gross_sales`: `revenue` untuk `SALE`, selain itu `0.0`.
   - `cancellation_amount`: `abs(revenue)` untuk `CANCELLATION`, selain itu `0.0`.
   - `return_amount`: `abs(revenue)` untuk `RETURN_OR_NEG_QTY`, selain itu `0.0`.
7. **Idempotency (`load.py`)**: Eksekusi ulang pipeline menimpa output staging/processed dan tabel Data Warehouse secara bersih tanpa menggandakan data.
"""
    TRANSFORMATION_DOCS_MD.write_text(trans_md, encoding="utf-8")
    logger.info(f"Saved transformation docs to {TRANSFORMATION_DOCS_MD}")
