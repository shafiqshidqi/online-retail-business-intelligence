# 10 — IMPLEMENTATION ROADMAP & ROI FRAMEWORK

**Proyek:** Retail Sales & Customer Intelligence System  

---

## 1. Roadmap Implementasi 3 Fase

### Phase 1 — Quick Wins & Data Foundation (Minggu 1–4)
- **Fokus:** Audit data sumber, pembangunan pipeline ETL deterministik, implementasi Data Warehouse Star Schema, dan peluncuran Core Sales Dashboard (Layer 1 & 3).
- **Deliverables:** `01_DATA_AUDIT_REPORT.md`, `03_ETL_PIPELINE/`, `04_DATA_WAREHOUSE/retail_dw.db`, Dashboard Monitoring & Detail, serta *automated tests*.

### Phase 2 — Enterprise Scaling & Advanced Analytics (Minggu 5–8)
- **Fokus:** Implementasi segmentasi pelanggan RFM, validasi cluster K-Means pendukung, analitik manajerial Layer 2, serta perancangan integrasi data tambahan (data biaya/HPP, data inventaris, dan data CRM).
- **Deliverables:** `05_CUSTOMER_INTELLIGENCE/`, `06_KPI_CATALOG.md`, Layer 2 Analytics Dashboard, dan spesifikasi integrasi sumber data tambahan.

### Phase 3 — Self-Service & Prescriptive Optimization (Minggu 9–12)
- **Fokus:** Penerapan *Governed Self-Service BI*, pelatihan pengguna bisnis (eksekutif, manajer, staf operasional), operasionalisasi Data Catalog, dan kerangka rekomendasi bisnis berkelanjutan.
- **Deliverables:** `09_DATA_GOVERNANCE_SECURITY.md`, materi pelatihan & SOP BI, Data Catalog terpusat, dan siklus *business review* berbasis KPI.

---

## 2. Gantt Chart & Matriks Ketergantungan

```mermaid
flowchart LR
    P1A["P1: Data Audit & EDA (M1)"] --> P1B["P1: ETL Pipeline (M2)"]
    P1B --> P1C["P1: Star Schema DW & Tests (M3)"]
    P1C --> P1D["P1: Core Dashboard L1 & L3 (M4)"]
    P1C --> P2A["P2: RFM & K-Means (M5-M6)"]
    P2A --> P2B["P2: KPI Catalog & Dashboard L2 (M7)"]
    P1D --> P2C["P2: Desain Integrasi Biaya/CRM (M8)"]
    P2B --> P3A["P3: Governance & RBAC (M9-M10)"]
    P3A --> P3B["P3: Training & Self-Service BI (M11)"]
    P3B --> P3C["P3: Prescriptive Review Framework (M12)"]
```

| Fase | Aktivitas | Durasi | Dependencies | Deliverables Utama | Penanggung Jawab Fungsional |
|---|---|---:|---|---|---|
| **Phase 1** | Data Audit & Workspace Inspection | Minggu 1 | Sumber Excel tersedia | `01_DATA_AUDIT_REPORT.md` | Senior BI Analyst |
| **Phase 1** | Exploratory Data Analysis (EDA) | Minggu 1–2 | Data Audit | `02_EXPLORATORY_DATA_ANALYSIS.ipynb` | Senior BI Analyst |
| **Phase 1** | Pembangunan Pipeline ETL | Minggu 2–3 | Data Audit | `03_ETL_PIPELINE/` & `retail_cleaned.csv` | Data Engineer |
| **Phase 1** | Star Schema DW & Automated Tests | Minggu 3–4 | ETL Pipeline | `04_DATA_WAREHOUSE/` & `tests/` | Data Warehouse Architect |
| **Phase 1** | Core Sales Dashboard (Layer 1 & 3) | Minggu 4 | Star Schema DW | `07_BI_DASHBOARD/app.py` (L1 & L3) | BI Dashboard Developer |
| **Phase 2** | Segmentasi Pelanggan RFM & K-Means | Minggu 5–6 | Star Schema DW | `05_CUSTOMER_INTELLIGENCE/` | Data Scientist |
| **Phase 2** | Formulasi KPI & Layer 2 Dashboard | Minggu 6–7 | RFM & DW | `06_KPI_CATALOG.md`, Dashboard L2 | Senior BI Analyst & BI Dev |
| **Phase 2** | Desain Integrasi Data Tambahan (HPP/CRM) | Minggu 7–8 | Layer 2 Dashboard | Spesifikasi integrasi data eksternal | Data Architect & BA |
| **Phase 3** | Data Governance, Security & RBAC | Minggu 9–10 | Layer 2 & KPI Catalog | `09_DATA_GOVERNANCE_SECURITY.md` | Head of Data / Governance Lead |
| **Phase 3** | Pelatihan Pengguna & Data Catalog | Minggu 10–11 | Governance & RBAC | SOP & Materi Training Self-Service | Business Analyst |
| **Phase 3** | Business Recommendation Framework | Minggu 12 | Seluruh Fase | `08_BUSINESS_INSIGHTS.md` & Review | Head of Commercial & BI Lead |

---

## 3. Kerangka Perhitungan ROI (Berbasis Variabel)

> [!WARNING]
> Dataset Online Retail II **tidak menyediakan** data biaya operasional, struktur gaji karyawan, biaya infrastruktur IT, maupun margin profit. Oleh karena itu, model ROI disusun sebagai **kerangka rumus berbasis variabel** dan **tidak mengklaim angka biaya/penghematan aktual**.

### 3.1 Rumus Utama ROI
$$\text{ROI (\%)} = \frac{\text{Estimated Benefits} - \text{Implementation Cost}}{\text{Implementation Cost}} \times 100\%$$

Dengan komponen:
$$\text{Estimated Benefits} = B_{\text{retensi}} + B_{\text{efisiensi}} + B_{\text{cancel\_reduction}}$$
$$\text{Implementation Cost} = C_{\text{infra}} + C_{\text{development}} + C_{\text{training}} + C_{\text{maintenance}}$$

### 3.2 Tabel Variabel ROI & Status Validasi

| Variabel | Definisi | Nilai / Sumber Saat Ini | Status |
|---|---|---|---|
| $R_{\text{at\_risk}}$ | Total Net Revenue historis segmen *At Risk* | **£1,386,707.19** (Actual Data RFM) | Terverifikasi dari Dataset |
| $R_{\text{cancel}}$ | Total nilai pembatalan historis | **£1,462,424.18** (Actual Data DW) | Terverifikasi dari Dataset |
| $m_{\text{margin}}$ | Rata-rata *gross/net profit margin* perusahaan (%) | Tidak tersedia di dataset | `Requires Business Validation` |
| $\alpha_{\text{react}}$ | Tingkat keberhasilan reaktivasi segmen *At Risk* (%) | Tidak tersedia di dataset | `Requires Business Validation` |
| $\beta_{\text{cancel}}$ | Persentase penurunan pembatalan yang dapat dicapai (%) | Tidak tersedia di dataset | `Requires Business Validation` |
| $B_{\text{efisiensi}}$ | Penghematan jam kerja pelaporan manual (£/tahun) | Tidak tersedia di dataset | `Requires Business Validation` |
| $C_{\text{infra}}, C_{\text{dev}}, C_{\text{train}}, C_{\text{maint}}$ | Biaya lisensi, pengembangan, pelatihan, pemeliharaan (£) | Tidak tersedia di dataset | `Requires Business Validation` |

Sehingga:
- $B_{\text{retensi}} = R_{\text{at\_risk}} \times \alpha_{\text{react}} \times m_{\text{margin}}$
- $B_{\text{cancel\_reduction}} = R_{\text{cancel}} \times \beta_{\text{cancel}} \times m_{\text{margin}}$

### 3.3 Contoh Skenario Ilustratif (SIMULASI / ASUMSI — BUKAN HASIL AKTUAL)

> [!CAUTION]
> Angka di bawah ini murni **SIMULASI/ASUMSI** untuk menunjukkan cara kerja rumus menggunakan basis historis aktual $R_{\text{at\_risk}} = £1,386,707.19$ dan $R_{\text{cancel}} = £1,462,424.18$. Seluruh parameter persentase dan biaya wajib diganti dengan angka resmi perusahaan sebelum pengambilan keputusan investasi.

- **Parameter Asumsi:** $m_{\text{margin}} = 25\%$, $\alpha_{\text{react}} = 10\%$, $\beta_{\text{cancel}} = 5\%$, $B_{\text{efisiensi}} = £0$ (konservatif), Total $\text{Implementation Cost} = £25,000$.
- **Perhitungan Simulasi:**
  - $B_{\text{retensi}} = £1,386,707.19 \times 10\% \times 25\% = £34,667.68$
  - $B_{\text{cancel\_reduction}} = £1,462,424.18 \times 5\% \times 25\% = £18,280.30$
  - $\text{Estimated Benefits (Simulasi)} = £52,947.98$
  - $\text{ROI (Simulasi)} = \frac{£52,947.98 - £25,000}{£25,000} \times 100\% = 111.79\%$
