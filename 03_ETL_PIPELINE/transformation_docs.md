# Dokumentasi Transformasi Data (ETL)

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
