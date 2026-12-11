# Data Quality Report — Online Retail II ETL

**Waktu Eksekusi ETL:** 2026-12-10 18:03:56 UTC  
**Output Dataset:** `data/processed/retail_cleaned.csv`  

## 1. Ringkasan Volume Data
| Tahap | Jumlah Baris | Keterangan |
|---|---:|---|
| Raw Combined (2 Worksheets) | 1,067,371 | Gabungan `Year 2009-2010` + `Year 2010-2011` |
| Duplikat Identik Dihapus | -34,335 | Termasuk overlap tanggal 1–9 Desember 2010 |
| **Total Baris Setelah Deduplikasi** | **1,033,036** | **Disimpan ke `retail_cleaned.csv`** |

## 2. Klasifikasi Transaksi
| Status Transaksi | Jumlah Baris | Persentase |
|---|---:|---:|
| `SALE` | 1,007,913 | 97.57% |
| `CANCELLATION` | 19,103 | 1.85% |
| `RETURN_OR_NEG_QTY` | 0 | 0.00% |
| `INVALID_OR_ZERO_PRICE` | 6,020 | 0.58% |

## 3. Penanganan Missing Values (Setelah Deduplikasi)
- **`customer_id` kosong:** 235,151 baris (22.76%).  
  *Kebijakan:* Tetap dipertahankan untuk analisis penjualan agregat apabila berstatus `SALE`/`CANCELLATION`, namun **dikecualikan** dari analisis RFM & segmentasi pelanggan. Tidak ada imputasi identitas fiktif.
- **`description` kosong:** 4,275 baris (0.41%).  
  *Kebijakan:* Tidak diisi dengan nama produk buatan; identifikasi tetap menggunakan `stock_code`.
- **`invoice_date` invalid:** 0 baris.

## 4. Ringkasan Nilai Finansial (GBP)
| Metrik | Nilai (£) |
|---|---:|
| Gross Sales (`SALE`) | £20,476,260.45 |
| Cancellation Amount (`CANCELLATION`) | £1,462,424.18 |
| Return / Non-C Negative Amount | £0.00 |
| **Net Sales** (`Gross - Cancellation - Return`) | **£19,013,836.27** |

## 5. Dokumentasi Outlier (Baris `SALE`, Tidak Dihapus)
- **Quantity:** Batas atas IQR = 28.5 unit (53,061 baris di atas IQR); Persentil ke-99.9 = 500.0; Maksimum = 80,995.
- **Revenue:** Batas atas IQR = £38.05 (84,954 baris di atas IQR); Persentil ke-99.9 = £841.51; Maksimum = £168,469.60.
- **Kebijakan:** Outliers are documented and retained because wholesale/bulk orders are legitimate in B2B/online retail.
