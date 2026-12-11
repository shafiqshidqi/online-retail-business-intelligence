# 08 — BUSINESS INSIGHTS & DECISION SUPPORT

**Proyek:** Retail Sales & Customer Intelligence System  
**Basis Data:** `04_DATA_WAREHOUSE/retail_dw.db` dan `05_CUSTOMER_INTELLIGENCE/rfm_segment_summary.csv`

> [!IMPORTANT]
> Seluruh temuan di bawah ini bersumber dari data historis aktual (Desember 2009 – 9 Desember 2011). Hubungan yang ditemukan bersifat **deskriptif**, bukan klaim kausalitas. Dataset tidak memuat data biaya/HPP, margin profit, maupun stok inventaris.

---

## 1. Sales Strategy (Strategi Penjualan)

### 1.1 Pola Musiman Kuat & Konsistensi Pertumbuhan YoY
- **Temuan Aktual:** Total Gross Sales mencapai **£20,476,260.45**, namun terdapat pembatalan (`C`) sebesar **£1,462,424.18** (7.14% dari Gross Sales), menghasilkan **Net Revenue £19,013,836.27**. Pada periode pembanding yang sebanding (Januari–November), Net Revenue tumbuh **+1.18%** dari **£8,469,038.69** (2010) menjadi **£8,568,706.40** (2011). Puncak penjualan konsisten terjadi pada Q4 (Oktober–November).
- **Interpretasi:** Bisnis memiliki ketergantungan musiman yang tinggi menjelang akhir tahun dan mengalami tekanan nilai pembatalan yang cukup besar (~£1.46M).
- **Dampak Bisnis:** Keterlambatan kesiapan kapasitas atau lonjakan pembatalan pada Q4 berdampak langsung pada realisasi pendapatan bersih.
- **Rekomendasi:**
  1. Gunakan **Net Revenue** (bukan Gross Sales) sebagai metrik utama evaluasi komersial di Layer 1 Dashboard.
  2. Lakukan audit operasional terhadap penyebab pembatalan invoice ber-prefix `'C'` (khususnya order bernilai besar) menjelang puncak Q4 (September–November).

### 1.2 Pengaruh Transaksi Tanpa Identitas Pelanggan
- **Temuan Aktual:** Sebanyak **243,007** baris raw (22.77% dari dataset mentah) tidak memiliki `Customer ID`, dan menyumbang sekitar **15.15%** dari Gross Sales (`£3.10M` dari `£20.48M`).
- **Interpretasi:** Terdapat porsi transaksi bernilai signifikan yang belum terhubung ke profil pelanggan.
- **Dampak Bisnis:** Peluang analisis retensi dan *cross-selling* pada segmen transaksi tersebut tidak dapat dioptimalkan.
- **Rekomendasi:** Evaluasi alur pencatatan `Customer ID` pada kanal transaksi (*guest checkout* vs *B2B account*) agar kelengkapan identitas pelanggan meningkat di sistem operasional.

---

## 2. Product Strategy (Strategi Produk)

### 2.1 Dominasi SKU Tertentu & Pengaruh Kode Non-Produk
- **Temuan Aktual:** Pada analisis Gross Sales, kode non-produk seperti `M` (Manual: **£339,226.24**), `DOT` (DOTCOM POSTAGE: **£309,854.11**), dan `POST` (POSTAGE: **£125,682.42**) masuk dalam 10 besar berdasarkan revenue. Di sisi produk fisik, `22423` (*REGENCY CAKESTAND 3 TIER*: **£330,590.32**), `85123A` (*WHITE HANGING HEART T-LIGHT HOLDER*: **£257,724.71**), dan `85099B` (*JUMBO BAG RED RETROSPOT*: **£180,569.34**) menjadi kontributor utama. Sementara `23843` (*PAPER CRAFT , LITTLE BIRDIE*, 80,995 unit, £168,469.60) tercatat 1 invoice yang kemudian dibatalkan.
- **Interpretasi:** Pencampuran kode ongkos kirim/manual (`POST`, `DOT`, `M`) dengan produk fisik dapat mengaburkan peringkat performa SKU barang dagangan (*merchandise*). Selain itu, transaksi grosir tunggal berisiko tinggi mendistorsi metrik jika tidak disandingkan dengan pembatalannya.
- **Dampak Bisnis:** Keputusan *merchandising* bisa keliru jika kode non-produk tidak dipisahkan dari katalog produk fisik.
- **Rekomendasi:**
  1. Manfaatkan toggle filter **`Kecualikan Kode Non-Produk`** pada Layer 2 Dashboard saat melakukan evaluasi kinerja *merchandising*.
  2. Pantau produk dengan tingkat pengulangan invoice tinggi (`85123A` dengan 5,365 invoice unik, `85099B` dengan 3,989 invoice unik) sebagai produk jangkar (*anchor products*) dalam paket bundling.

---

## 3. Customer Strategy (Strategi Pelanggan — Berbasis RFM)

### 3.1 Konsentrasi Pendapatan pada Segmen Champions & Loyal Customers
- **Temuan Aktual:** Dari **5,837** pelanggan teridentifikasi (`Net Monetary > £0`), segmen **Champions** (1,282 pelanggan, **21.96%**) menghasilkan **£11,356,363.13** (**69.32%** dari Net Revenue pelanggan ter-skor) dengan rata-rata frekuensi **17.17** order dan rata-rata nilai belanja **£8,858.32**. Jika digabung dengan **Loyal Customers** (698 pelanggan, **11.96%**), **33.92%** pelanggan menyumbang **80.56%** Net Revenue.
- **Interpretasi:** Pola Pareto sangat kuat: sepertiga basis pelanggan menopang lebih dari empat perlima pendapatan bersih pelanggan teridentifikasi.
- **Dampak Bisnis:** Kehilangan sebagian kecil pelanggan di segmen *Champions* akan berdampak jauh lebih besar terhadap pendapatan dibandingkan hilangnya ratusan pelanggan *Hibernating*.
- **Rekomendasi:**
  1. **Champions & Loyal:** Terapkan program retensi prioritas (layanan akun khusus untuk grosir/B2B, akses awal stok musiman Q4, dan *volume tiering*).
  2. **At Risk (816 pelanggan | 13.98% | £1,386,707.19 | rata-rata Recency 365.5 hari):** Segera jalankan kampanye reaktivasi terpersonalisasi (*win-back offer*) karena kelompok ini memiliki histori frekuensi tinggi (rata-rata 5.00 order) dan nilai historis £1.39M.
  3. **Potential Loyalists (707 pelanggan | rata-rata Recency 26.1 hari) & Recent Customers (166 pelanggan):** Berikan insentif pembelian ulang (*second/third order trigger*) dalam 30–60 hari agar naik menjadi *Loyal Customers*.
  4. **Hibernating (1,519 pelanggan | 26.02% | £616,963.75):** Gunakan kanal otomasi berbiaya rendah saat musim puncak Q4 daripada kampanye berbiaya tinggi.

---

## 4. Geographic Strategy (Strategi Geografis)

### 4.1 Ketergantungan Pasar Domestik (UK) vs Peluang Ekspansi AOV Tinggi
- **Temuan Aktual:** **United Kingdom** mendominasi dengan **85.03%** Gross Sales (£17.41M; 36,535 order; AOV £476.53). Di pasar internasional, negara dengan kontribusi tertinggi adalah **EIRE** (£658.8K; AOV £1,052.34; hanya 5 pelanggan unik!), **Netherlands** (£554.0K; AOV £2,429.99; 22 pelanggan), **Germany** (£425.0K; 107 pelanggan), **France** (£350.5K; 95 pelanggan), dan **Australia** (£169.3K; AOV £1,781.93; 15 pelanggan).
- **Interpretasi:** Pasar non-UK (khususnya Netherlands, Australia, EIRE) menunjukkan karakteristik pembelian grosir/B2B dengan AOV 2× hingga 5× lebih tinggi dari UK, meskipun jumlah pelanggannya masih sangat terkonsentrasi.
- **Dampak Bisnis:** Ketergantungan 85% pada satu negara menimbulkan risiko konsentrasi pasar, sementara negara AOV tinggi rentan jika 1–2 pelanggan utama berhenti bertransaksi (mis. EIRE dengan 5 pelanggan).
- **Rekomendasi:**
  1. Pertahankan penetrasi di **Germany** (107 pelanggan) dan **France** (95 pelanggan) yang memiliki basis pelanggan internasional terluas untuk ekspansi organik Eropa.
  2. Lindungi hubungan akun utama di **EIRE**, **Netherlands**, dan **Australia** melalui pemantauan khusus pada Layer 2 Dashboard (filter per negara).
