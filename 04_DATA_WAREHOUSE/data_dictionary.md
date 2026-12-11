# Data Dictionary — Star Schema Data Warehouse

## 1. `fact_sales` (Fact Table — 1,033,036 baris)
| Kolom | Tipe | Constraint | Deskripsi |
|---|---|---|---|
| `sales_key` | INTEGER | PK, AUTOINCREMENT | Surrogate primary key untuk setiap line item |
| `date_key` | INTEGER | FK → `dim_date.date_key`, NOT NULL | Kunci tanggal transaksi (`YYYYMMDD`) |
| `product_key` | INTEGER | FK → `dim_product.product_key`, NOT NULL | Surrogate key produk |
| `customer_key` | INTEGER | FK → `dim_customer.customer_key`, NOT NULL | Surrogate key pelanggan (`-1` jika `customer_id` kosong) |
| `geography_key` | INTEGER | FK → `dim_geography.geography_key`, NOT NULL | Surrogate key negara pelanggan |
| `invoice` | TEXT | NOT NULL | Nomor invoice bisnis (prefix `'C'` menandakan pembatalan) |
| `stock_code` | TEXT | NOT NULL | Kode produk bisnis |
| `invoice_timestamp` | TEXT | NOT NULL | Timestamp transaksi (`YYYY-MM-DD HH:MM:SS`) |
| `quantity` | INTEGER | NOT NULL | Jumlah unit (negatif untuk pembatalan/retur) |
| `unit_price` | REAL | NOT NULL | Harga satuan dalam GBP (£) |
| `revenue` | REAL | NOT NULL | `quantity * unit_price` |
| `gross_sales` | REAL | NOT NULL | `revenue` jika `transaction_status = 'SALE'`, selain itu `0.0` |
| `cancellation_amount` | REAL | NOT NULL | `abs(revenue)` jika `transaction_status = 'CANCELLATION'`, selain itu `0.0` |
| `return_amount` | REAL | NOT NULL | `abs(revenue)` jika `transaction_status = 'RETURN_OR_NEG_QTY'`, selain itu `0.0` |
| `transaction_status` | TEXT | NOT NULL | `SALE`, `CANCELLATION`, `RETURN_OR_NEG_QTY`, `INVALID_OR_ZERO_PRICE` |
| `is_cancellation_invoice` | INTEGER | NOT NULL | `1` jika invoice diawali `'C'`, `0` jika tidak |
| `source_sheet` | TEXT | NULL | Worksheet asal (`Year 2009-2010` / `Year 2010-2011`) |

## 2. `dim_date` (Dimension Table — 604 baris)
| Kolom | Tipe | Constraint | Deskripsi |
|---|---|---|---|
| `date_key` | INTEGER | PK | Format `YYYYMMDD` |
| `full_date` | TEXT | UNIQUE, NOT NULL | Format ISO `YYYY-MM-DD` |
| `day` | INTEGER | NOT NULL | Hari dalam bulan (1–31) |
| `month` | INTEGER | NOT NULL | Bulan (1–12) |
| `month_name` | TEXT | NOT NULL | Nama bulan (January–December) |
| `quarter` | INTEGER | NOT NULL | Kuartal (1–4) |
| `year` | INTEGER | NOT NULL | Tahun (2009, 2010, 2011) |
| `day_of_week` | INTEGER | NOT NULL | 0 = Senin .. 6 = Minggu |
| `day_name` | TEXT | NOT NULL | Nama hari |
| `is_weekend` | INTEGER | NOT NULL | `1` jika Sabtu/Minggu, `0` jika hari kerja |

## 3. `dim_product` (Dimension Table — 5,304 baris)
| Kolom | Tipe | Constraint | Deskripsi |
|---|---|---|---|
| `product_key` | INTEGER | PK | Surrogate key produk |
| `stock_code` | TEXT | UNIQUE, NOT NULL | Kode identifikasi produk |
| `description` | TEXT | NULL | Deskripsi tersering yang tidak kosong untuk `stock_code` terkait (`NULL` jika tidak pernah tersedia) |
| `is_non_product_code` | INTEGER | NOT NULL | `1` jika kode non-barang (`POST`, `DOT`, `M`, `BANK CHARGES`, dll.), `0` jika produk reguler |

## 4. `dim_customer` (Dimension Table — 5,943 baris)
| Kolom | Tipe | Constraint | Deskripsi |
|---|---|---|---|
| `customer_key` | INTEGER | PK | Surrogate key pelanggan (`-1` untuk pelanggan tanpa `Customer ID`) |
| `customer_id` | INTEGER | UNIQUE, NULL | ID pelanggan asli dari dataset (`NULL` hanya untuk `customer_key = -1`) |

## 5. `dim_geography` (Dimension Table — 43 baris)
| Kolom | Tipe | Constraint | Deskripsi |
|---|---|---|---|
| `geography_key` | INTEGER | PK | Surrogate key negara |
| `country` | TEXT | UNIQUE, NOT NULL | Nama negara pelanggan |
