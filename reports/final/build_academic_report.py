"""Build the comprehensive Academic BI Report (DOCX) in reports/final/."""
import json
from pathlib import Path
import pandas as pd
from docx import Document
from docx.shared import Cm, Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls

ROOT = Path(__file__).resolve().parent.parent.parent
FINAL_DIR = Path(__file__).resolve().parent
DIAG_DIR = FINAL_DIR / "diagrams"
OUT_DOCX = FINAL_DIR / "LAPORAN_UAS_BUSINESS_INTELLIGENCE_RETAIL_SALES_CUSTOMER_INTELLIGENCE.docx"

# Load actual verified artifacts
CLEAN_LOG = json.loads((ROOT / "03_ETL_PIPELINE" / "cleaning_log.json").read_text(encoding="utf-8"))
AUDIT_LOG = json.loads((ROOT / "reports" / "audit_summary.json").read_text(encoding="utf-8"))
RFM_SUM = pd.read_csv(ROOT / "05_CUSTOMER_INTELLIGENCE" / "rfm_segment_summary.csv")
KM_EVAL = pd.read_csv(ROOT / "05_CUSTOMER_INTELLIGENCE" / "kmeans_evaluation.csv")


def set_cell_shading(cell, hex_color: str):
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def add_page_number_field(run):
    fldChar1 = parse_xml(r'<w:fldChar %s w:fldCharType="begin"/>' % nsdecls("w"))
    instrText = parse_xml(r'<w:instrText %s xml:space="preserve"> PAGE </w:instrText>' % nsdecls("w"))
    fldChar2 = parse_xml(r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls("w"))
    fldChar3 = parse_xml(r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls("w"))
    run._r.append(fldChar1)
    run._r.append(instrText)
    run._r.append(fldChar2)
    run._r.append(fldChar3)


def add_toc_field(doc: Document):
    p = doc.add_paragraph()
    run = p.add_run()
    fldChar1 = parse_xml(r'<w:fldChar %s w:fldCharType="begin"/>' % nsdecls("w"))
    instrText = parse_xml(r'<w:instrText %s xml:space="preserve"> TOC \o "1-3" \h \z \u </w:instrText>' % nsdecls("w"))
    fldChar2 = parse_xml(r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls("w"))
    fldChar3 = parse_xml(r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls("w"))
    run._r.append(fldChar1)
    run._r.append(instrText)
    run._r.append(fldChar2)
    run._r.append(fldChar3)


def configure_styles(doc: Document):
    section = doc.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.5)
    section.bottom_margin = Cm(2.5)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(2.5)
    section.different_first_page_header_footer = True

    # Header & Footer
    hdr = section.header.paragraphs[0]
    hdr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r_h = hdr.add_run("Retail Sales & Customer Intelligence System — Laporan UAS Business Intelligence")
    r_h.font.name = "Calibri"
    r_h.font.size = Pt(9)
    r_h.font.color.rgb = RGBColor(0x69, 0x73, 0x86)

    ftr = section.footer.paragraphs[0]
    ftr.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_f1 = ftr.add_run("Halaman ")
    r_f1.font.name = "Calibri"
    r_f1.font.size = Pt(9)
    r_f2 = ftr.add_run()
    r_f2.font.name = "Calibri"
    r_f2.font.size = Pt(9)
    add_page_number_field(r_f2)

    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(11)
    normal.font.color.rgb = RGBColor(0x20, 0x25, 0x2B)
    normal.paragraph_format.line_spacing = 1.15
    normal.paragraph_format.space_after = Pt(6)

    for level, size, color in [
        ("Heading 1", 15, RGBColor(0x1B, 0x3B, 0x6F)),
        ("Heading 2", 12.5, RGBColor(0x31, 0x5B, 0x78)),
        ("Heading 3", 11.5, RGBColor(0x20, 0x25, 0x2B)),
    ]:
        st = doc.styles[level]
        st.font.name = "Calibri"
        st.font.size = Pt(size)
        st.font.bold = True
        st.font.color.rgb = color
        st.paragraph_format.space_before = Pt(12 if level == "Heading 1" else 8)
        st.paragraph_format.space_after = Pt(4)
        st.paragraph_format.keep_with_next = True


def add_para(doc: Document, text: str, bold_prefix: str = ""):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.bold = True
    p.add_run(text)
    return p


def add_table(doc: Document, caption: str, headers: list[str], rows: list[list[str]]):
    cap = doc.add_paragraph()
    cap.paragraph_format.space_before = Pt(6)
    cap.paragraph_format.space_after = Pt(3)
    cap.paragraph_format.keep_with_next = True
    rc = cap.add_run(caption)
    rc.bold = True
    rc.font.size = Pt(10)
    rc.font.color.rgb = RGBColor(0x1B, 0x3B, 0x6F)

    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.style = "Table Grid"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER

    hdr_cells = tbl.rows[0].cells
    for i, h in enumerate(headers):
        hdr_cells[i].text = h
        set_cell_shading(hdr_cells[i], "1B3B6F")
        for p in hdr_cells[i].paragraphs:
            p.paragraph_format.space_after = Pt(2)
            for r in p.runs:
                r.bold = True
                r.font.size = Pt(9.5)
                r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    for r_idx, row in enumerate(rows):
        tr = tbl.rows[r_idx + 1]
        # Prevent row split across pages
        trPr = tr._tr.get_or_add_trPr()
        trPr.append(OxmlElement("w:cantSplit"))
        for c_idx, val in enumerate(row):
            cell = tr.cells[c_idx]
            cell.text = str(val)
            if r_idx % 2 == 1:
                set_cell_shading(cell, "F7F8FA")
            for p in cell.paragraphs:
                p.paragraph_format.space_after = Pt(2)
                for r in p.runs:
                    r.font.size = Pt(9.5)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def add_figure(doc: Document, img_path: Path, caption: str, width_cm: float = 15.2):
    if not img_path.exists():
        add_para(doc, f"[Gambar tidak tersedia: {img_path.name}]")
        return
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(6)
    p_img.paragraph_format.space_after = Pt(3)
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(str(img_path), width=Cm(width_cm))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_after = Pt(8)
    rc = p_cap.add_run(caption)
    rc.italic = True
    rc.font.size = Pt(9.5)
    rc.font.color.rgb = RGBColor(0x4B, 0x55, 0x63)


def build_report():
    doc = Document()
    configure_styles(doc)

    # ==================== COVER PAGE ====================
    for _ in range(3):
        doc.add_paragraph()
    p_kicker = doc.add_paragraph()
    p_kicker.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rk = p_kicker.add_run("LAPORAN TUGAS BESAR PENGGANTI UAS\nMATA KULIAH BUSINESS INTELLIGENCE, ANALYTICS, AND DATA SCIENCE")
    rk.bold = True
    rk.font.size = Pt(12)
    rk.font.color.rgb = RGBColor(0x31, 0x5B, 0x78)

    doc.add_paragraph()
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rt = p_title.add_run("RETAIL SALES & CUSTOMER INTELLIGENCE SYSTEM")
    rt.bold = True
    rt.font.size = Pt(22)
    rt.font.color.rgb = RGBColor(0x1B, 0x3B, 0x6F)

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rs = p_sub.add_run("Integrated Business Intelligence for Sales Performance Monitoring and Customer Segmentation\n(Studi Kasus Data Historis Online Retail II)")
    rs.italic = True
    rs.font.size = Pt(13)
    rs.font.color.rgb = RGBColor(0x4B, 0x55, 0x63)

    for _ in range(3):
        doc.add_paragraph()

    p_meta = doc.add_paragraph()
    p_meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_meta.add_run("Dosen Pengampu:\n").bold = True
    p_meta.add_run("Eka Indarto, M.Eng.\n\n")
    p_meta.add_run("Disusun oleh Tim Proyek:\n").bold = True
    p_meta.add_run("[Nama Anggota 1] — [NIM 1]\n[Nama Anggota 2] — [NIM 2]\n[Nama Anggota 3] — [NIM 3]\n\n")
    p_meta.add_run("Program Studi / Fakultas: [Isi Program Studi & Universitas]\nTahun Akademik 2026")
    doc.add_page_break()

    # ==================== TEAM CONTRIBUTION & TOC ====================
    doc.add_heading("Lembar Kontribusi Tim Proyek", level=1)
    add_para(
        doc,
        "Tabel berikut mendokumentasikan pembagian peran dan kontribusi penyusunan sistem serta laporan akademik. "
        "Kolom identitas anggota dan persentase kontribusi bersifat placeholder yang wajib diisi serta dikonfirmasi oleh seluruh anggota tim sebelum pengumpulan akhir.",
    )
    add_table(
        doc,
        "Tabel 0.1 Lembar Kontribusi Tim (Membutuhkan Konfirmasi Tim)",
        ["No", "Nama dan NIM", "Peran", "Kontribusi Utama", "Persentase"],
        [
            ["1", "[Nama 1] / [NIM 1]", "Project Lead & Business Analyst", "Bab I, Bab IV, Bab V, integrasi laporan", "[Isi %]"],
            ["2", "[Nama 2] / [NIM 2]", "Data Architect & ETL Specialist", "Bab II, audit data, ETL, Star Schema DW", "[Isi %]"],
            ["3", "[Nama 3] / [NIM 3]", "Visual Analytics & Dashboard Specialist", "Bab III, RFM, KPI catalog, Web BI Dashboard", "[Isi %]"],
        ],
    )

    doc.add_heading("Daftar Isi", level=1)
    add_para(doc, "Daftar isi di bawah ini dihasilkan secara otomatis dari struktur heading dokumen (perbarui field di Microsoft Word apabila dilakukan penyuntingan tambahan).")
    add_toc_field(doc)
    doc.add_page_break()

    # ==================== BAB I ====================
    doc.add_heading("BAB I — PROFIL ORGANISASI & IDENTIFIKASI PERMASALAHAN BISNIS", level=1)

    doc.add_heading("1.1 Profil Objek dan Model Operasional", level=2)
    add_para(
        doc,
        "Objek studi kasus pada proyek ini adalah perusahaan online retail non-store yang berbasis dan terdaftar di Inggris Raya (United Kingdom), sebagaimana dideskripsikan dalam dokumentasi resmi dataset Online Retail II pada UCI Machine Learning Repository (Chen, 2012). "
        "Sesuai prinsip integritas akademik, laporan ini menggunakan istilah 'perusahaan studi kasus' karena identitas resmi perusahaan—termasuk nama badan hukum, alamat fisik, jumlah karyawan, struktur organisasi, serta sistem ERP atau CRM internal—tidak dipublikasikan dalam dokumentasi sumber. "
        "Seluruh arsitektur Business Intelligence (BI) yang dibangun dalam proyek ini merupakan rancangan solusi yang diusulkan berbasis data historis transaksi selama periode 01 Desember 2009 hingga 09 Desember 2011.",
        bold_prefix="[Fakta Sumber & Batasan Organisasi] ",
    )
    add_para(
        doc,
        "Berdasarkan karakteristik deskripsi produk (Description) dalam dataset, perusahaan menjual beragam barang hadiah untuk berbagai kesempatan (all-occasion giftware), perlengkapan dekorasi rumah, peralatan pesta, aksesori musiman seperti ornamen Natal, serta suvenir. "
        "Pelanggan perusahaan terdiri atas pembeli ritel individu maupun pelanggan grosir (wholesaler) yang melakukan pemesanan dalam volume besar, baik di pasar domestik Inggris maupun di 42 negara atau wilayah lain di Eropa, Asia-Pasifik, Timur Tengah, dan Amerika. "
        "Aliran informasi transaksi yang terekam dimulai ketika pelanggan melakukan pemesanan daring yang menghasilkan nomor invoice unik (Invoice), diikuti pencatatan baris item produk (StockCode, Description, Quantity, Price dalam Pound Sterling £), tanggal dan waktu transaksi (InvoiceDate), pengenal pelanggan (Customer ID) apabila tersedia, serta negara tujuan (Country). "
        "Apabila terjadi pembatalan pesanan, sistem pencatatan menerbitkan invoice baru dengan awalan huruf 'C' dan nilai kuantitas negatif.",
        bold_prefix="[Hasil Aktual & Aliran Transaksi] ",
    )
    add_figure(doc, DIAG_DIR / "01_business_process.png", "Gambar 1.1 Aliran Proses Transaksi Online Retail dan Pencatatan Data Historis")

    doc.add_heading("1.2 Identifikasi Masalah dan Pain Points", level=2)
    add_para(
        doc,
        "Pemeriksaan langsung terhadap file sumber online_retail_II.xlsx memperlihatkan sejumlah tantangan teknis dan manajerial yang menghambat pengambilan keputusan apabila data hanya diolah secara manual melalui spreadsheet. "
        "Secara empiris (diamati dari dataset), data transaksi tersebar ke dalam dua worksheet terpisah ('Year 2009-2010' sebanyak 525.461 baris dan 'Year 2010-2011' sebanyak 541.910 baris) dengan irisan periode 1–9 Desember 2010 yang menimbulkan 34.335 baris duplikat identik saat digabungkan. "
        "Selain itu, terdapat 19.103 baris pembatalan ber-prefix 'C' senilai £1.462.424,18, sebanyak 235.151 baris (22,76% setelah deduplikasi) tanpa Customer ID, serta kode non-produk seperti POST, DOT, dan M yang bercampur dengan SKU barang dagangan.",
        bold_prefix="[Permasalahan yang Diamati dari Dataset] ",
    )
    add_para(
        doc,
        "Dari kondisi data tersebut, dapat diinferensikan tantangan manajerial (bukan klaim historis bahwa perusahaan mengalami keterlambatan laporan operasional): manajemen kesulitan membedakan Gross Sales (£20.476.260,45) dari Net Revenue (£19.013.836,27), mengidentifikasi SKU penyumbang pendapatan riil di luar biaya pengiriman, mengevaluasi konsentrasi pasar Inggris (85,03% Gross Sales) versus pasar internasional ber-AOV tinggi, serta memantau pergeseran loyalitas pelanggan. "
        "Oleh karena itu, sistem BI dirancang untuk menggantikan analisis spreadsheet ad-hoc dengan satu sumber kebenaran (single source of truth) yang terstruktur dan terverifikasi (Sharda, Delen, & Turban, 2017).",
        bold_prefix="[Tantangan Manajerial & Dasar Rancangan BI] ",
    )
    add_table(
        doc,
        "Tabel 1.1 Pemetaan Permasalahan Data dan Implikasi Manajerial",
        ["No", "Kategori Masalah", "Temuan Aktual pada Dataset", "Dampak Bisnis / Manajerial"],
        [
            ["1", "Konsolidasi & Duplikasi", "2 worksheet dengan overlap 1–9 Des 2010 (34.335 duplikat)", "Risiko penghitungan ganda pendapatan jika digabung manual"],
            ["2", "Transaksi Pembatalan", "19.103 baris prefix 'C' senilai £1.462.424,18 (7,14% Gross)", "Distorsi metrik penjualan apabila Gross Sales dianggap Net Sales"],
            ["3", "Identitas Pelanggan Kosong", "235.151 baris bersih (22,76%) tanpa Customer ID", "Tidak dapat diikutsertakan dalam RFM dan analisis retensi"],
            ["4", "Kode Non-Produk", "Kode POST, DOT, M, BANK CHARGES masuk peringkat atas", "Mengaburkan peringkat performa produk fisik (merchandise)"],
            ["5", "Visibilitas Segmen", "5.837 pelanggan valid tersebar dari 1x beli hingga 398x beli", "Tanpa segmentasi RFM, strategi retensi tidak terarah"],
        ],
    )

    doc.add_heading("1.3 Analisis Kebutuhan Stakeholder", level=2)
    add_para(
        doc,
        "Perancangan sistem BI mengacu pada tiga tingkatan pengambilan keputusan organisasi—strategis, taktis, dan operasional—sebagaimana kerangka kerja dashboard Eckerson (2006). "
        "Jabatan yang tercantum pada Tabel 1.2 merupakan peran konseptual yang diusulkan untuk konteks organisasi retail daring, bukan klaim bahwa struktur jabatan tersebut telah diverifikasi pada perusahaan pemilik dataset.",
        bold_prefix="[Rancangan Sistem & Asumsi Peran] ",
    )
    add_table(
        doc,
        "Tabel 1.2 Matriks Analisis Kebutuhan Stakeholder pada Tiga Level",
        ["Level Keputusan", "Peran Konseptual", "Kebutuhan Informasi Utama", "Pemenuhan pada Web BI Dashboard"],
        [
            ["Strategic Level", "Executive Management", "Total Net Revenue, tren pertumbuhan, kontribusi pasar negara, pelanggan bernilai tinggi", "Layer 1 (Monitoring): KPI Strip, Revenue Trend, Top 10 Products & Countries"],
            ["Tactical Level", "Sales, Marketing & CRM Manager", "Performa SKU (volume vs nilai), perbandingan YoY, distribusi RFM, strategi retensi", "Layer 2 (Analysis): YoY Chart, Product & Geo Scatter, RFM & K-Means"],
            ["Operational Level", "Sales Analyst & Operations Staff", "Detail invoice, tanggal transaksi, StockCode, Customer ID, status SALE/CANCELLATION", "Layer 3 (Management): Tabel transaksi server-side pagination, search, sort"],
        ],
    )

    doc.add_heading("1.4 Justifikasi Bisnis dan Expected Value", level=2)
    add_para(
        doc,
        "Implementasi Retail Sales & Customer Intelligence System memberikan nilai tambah kualitatif yang terukur secara fungsional: (1) peningkatan visibilitas penjualan bersih dengan pemisahan otomatis pembatalan dan biaya pengiriman; (2) kemampuan mengidentifikasi segmen Champions (21,96% pelanggan penyumbang 69,32% Net Revenue pelanggan) dan segmen At Risk (816 pelanggan dengan histori £1.386.707,19) untuk intervensi retensi; (3) standardisasi definisi KPI di seluruh fungsi bisnis; serta (4) pengurangan ketergantungan pada pengolahan manual file Excel berukuran besar. "
        "Karena data biaya investasi, gaji staf, dan margin keuntungan tidak tersedia dalam dataset, valuasi finansial disajikan dalam bentuk kerangka metrik yang perlu dikumpulkan pasca-implementasi (dibahas pada Bab V).",
        bold_prefix="[Rancangan Sistem & Expected Value] ",
    )

    # ==================== BAB II ====================
    doc.add_heading("BAB II — ARSITEKTUR DATA, PROVISIONING, & PEMODELAN DIMENSIONAL", level=1)

    doc.add_heading("2.1 Arsitektur Solusi BI Terpadu", level=2)
    add_para(
        doc,
        "Arsitektur sistem BI yang diimplementasikan pada proyek ini mengikuti alur berurutan mulai dari ekstraksi sumber data Excel, penyimpanan sementara di staging area, transformasi dan pembersihan melalui pipeline ETL Python, pemuatan ke Data Warehouse Star Schema berbasis SQLite (04_DATA_WAREHOUSE/retail_dw.db), pemrosesan analitik segmentasi RFM dan K-Means, penyediaan API multidimensi melalui FastAPI, hingga lapisan presentasi web dashboard interaktif (HTML5, CSS3, Vanilla JS, dan Plotly.js). "
        "Perlu ditegaskan bahwa sistem tidak membangun server mesin OLAP terpisah (seperti Mondrian atau SSAS), melainkan menyediakan kapabilitas analisis multidimensi (slicing, dicing, filtering berdasarkan waktu, negara, produk, dan status transaksi) melalui query SQL terindeks pada lapisan API FastAPI (Grossmann & Rinderle-Ma, 2015).",
        bold_prefix="[Rancangan Sistem & Implementasi Aktual] ",
    )
    add_figure(doc, DIAG_DIR / "02_bi_architecture.png", "Gambar 2.1 Arsitektur Solusi Business Intelligence Terpadu")

    doc.add_heading("2.2 Identifikasi dan Karakterisasi Sumber Data", level=2)
    add_para(
        doc,
        "Proyek ini menggunakan satu sumber data utama, yaitu file Microsoft Excel historis online_retail_II.xlsx (berukuran 45.622.278 bytes) yang diperoleh dari UCI Machine Learning Repository (Chen, 2012). "
        "Sumber data ini merupakan ekspor historis statis dan bukan integrasi real-time dari sistem transaksi OLTP perusahaan. "
        "Rencana integrasi dengan sistem lain seperti modul biaya/HPP, sistem inventaris gudang, dan platform CRM dicatat sebagai rancangan pengembangan masa depan pada Fase 2 Roadmap.",
        bold_prefix="[Fakta Sumber & Hasil Audit] ",
    )
    add_table(
        doc,
        "Tabel 2.1 Karakterisasi Sumber Data Aktual (Hasil Audit Workbook)",
        ["Atribut Karakterisasi", "Nilai / Keterangan Aktual"],
        [
            ["Nama Sumber & Format", "online_retail_II.xlsx (Microsoft Excel Open XML, 43,51 MB)"],
            ["Jumlah Worksheet", "2 worksheet: 'Year 2009-2010' (525.461 baris) & 'Year 2010-2011' (541.910 baris)"],
            ["Total Observasi Raw", "1.067.371 baris; 8 kolom (Invoice, StockCode, Description, Quantity, InvoiceDate, Price, Customer ID, Country)"],
            ["Granularitas", "1 baris merepresentasikan 1 line item produk dalam satu invoice transaksi"],
            ["Rentang Periode", "2009-12-01 07:45:00 s.d. 2011-12-09 12:50:00 (24 bulan penuh + 9 hari Des 2011)"],
            ["Missing Values (Raw)", "Customer ID: 243.007 baris (22,77%); Description: 4.382 baris (0,41%); kolom lain: 0%"],
            ["Entitas Unik (Raw)", "53.628 invoice unik; 5.942 Customer ID unik; 5.304 StockCode unik; 43 negara unik"],
        ],
    )

    doc.add_heading("2.3 Strategi ETL dan Data Cleansing", level=2)
    add_para(
        doc,
        "Pipeline ETL diimplementasikan secara modular pada direktori 03_ETL_PIPELINE/ melalui skrip extract.py, transform.py, load.py, dan run_etl.py. "
        "Pada tahap Extract, kedua worksheet dibaca secara streaming menggunakan openpyxl (read_only=True) sambil mempertahankan kolom provenance _source_sheet dan _source_row_id ke staging (data/staging/raw_combined.csv). "
        "Pada tahap Transform, seluruh nama kolom distandardisasi menjadi snake_case, spasi berlebih pada Description dinormalisasi tanpa mengisi nilai kosong secara fiktif, serta dilakukan deduplikasi deterministik pada 8 kolom bisnis yang menghapus 34.335 baris duplikat (termasuk irisan 1–9 Desember 2010), menyisakan 1.033.036 baris bersih.",
        bold_prefix="[Implementasi ETL Aktual] ",
    )
    add_para(
        doc,
        "Perhitungan pendapatan menggunakan rumus Revenue = Quantity × Unit Price. Agar tidak terjadi pencampuran antara penjualan valid dan pembatalan, setiap baris diklasifikasikan ke dalam status eksplisit: SALE (invoice non-'C', Quantity > 0, Price > 0) menghasilkan Gross Sales sebesar £20.476.260,45; CANCELLATION (invoice ber-prefix 'C', Quantity < 0, Price > 0) menghasilkan Cancellation Amount sebesar £1.462.424,18; RETURN_OR_NEG_QTY (Quantity < 0 non-'C' dengan Price > 0) berjumlah 0 baris karena seluruh Quantity negatif non-'C' ternyata memiliki Price = 0; serta INVALID_OR_ZERO_PRICE sebanyak 6.020 baris. "
        "Dengan demikian, Net Sales dihitung sebagai Gross Sales - Cancellation Amount - Return Amount = £19.013.836,27. Outlier transaksi grosir (maksimum 80.995 unit atau £168.469,60) didokumentasikan menggunakan metode IQR dan persentil ke-99,9 tetapi tidak dihapus karena merupakan transaksi grosir yang sah.",
        bold_prefix="[Hasil Turunan & Kebijakan Data] ",
    )
    add_figure(doc, DIAG_DIR / "03_etl_flowchart.png", "Gambar 2.2 Flowchart Pipeline ETL dan Aturan Klasifikasi Transaksi")
    add_table(
        doc,
        "Tabel 2.2 Penilaian Kualitas Data Aktual dan Kebijakan Penanganan (cleaning_log.json)",
        ["Permasalahan Data", "Jumlah Aktual (Baris)", "Kebijakan Penanganan", "Alasan & Dampak Analisis"],
        [
            ["Duplikat Lintas Sheet", "34.335 (dari 1.067.371 raw)", "Dihapus (keep='first')", "Mencegah double counting periode 1–9 Des 2010"],
            ["Customer ID Kosong", "235.151 (22,76% pasca-dedup)", "Dipertahankan dgn customer_key = -1", "Menjaga akurasi omzet makro, dikecualikan dari RFM"],
            ["Description Kosong", "4.275 (0,41% pasca-dedup)", "Dibiarkan NULL, identifikasi via StockCode", "Menghindari fabrikasi nama produk"],
            ["Invoice Pembatalan ('C')", "19.103 baris (£1.462.424,18)", "Status CANCELLATION (nilai terpisah)", "Membedakan Gross Sales vs Net Revenue secara akurat"],
            ["Price <= 0 / Anomali", "6.020 baris (0,58%)", "Status INVALID_OR_ZERO_PRICE", "Tidak memengaruhi agregasi Gross/Net Sales"],
        ],
    )

    doc.add_heading("2.4 Pemodelan Data Dimensional", level=2)
    add_para(
        doc,
        "Data Warehouse diimplementasikan menggunakan Star Schema pada SQLite 3 (04_DATA_WAREHOUSE/retail_dw.db) karena PostgreSQL dan MySQL tidak tersedia di environment lokal; DDL standar SQL (schema.sql) tetap dirancang agar portabel. "
        "Grain dari tabel fakta fact_sales adalah satu baris line item produk pada satu invoice transaksi (1.033.036 baris). Seluruh tabel dimensi menggunakan surrogate integer primary key untuk menjamin integritas referensial, termasuk customer_key = -1 pada dim_customer untuk merepresentasikan transaksi tanpa Customer ID sehingga tidak ada foreign key bernilai NULL.",
        bold_prefix="[Implementasi Aktual Star Schema] ",
    )
    add_figure(doc, DIAG_DIR / "04_star_schema_erd.png", "Gambar 2.3 Entity-Relationship Diagram (Star Schema Data Warehouse)")
    add_table(
        doc,
        "Tabel 2.3 Data Dictionary Ringkas Star Schema Data Warehouse (retail_dw.db)",
        ["Tabel (Jumlah Baris)", "Kolom Utama", "Tipe & Key", "Deskripsi & Sumber"],
        [
            ["fact_sales (1.033.036)", "sales_key; date_key, product_key, customer_key, geography_key", "INTEGER (PK & 4 FK)", "Grain: 1 line item invoice; ukuran: quantity, unit_price, revenue, gross_sales, cancellation_amount, return_amount (additive)"],
            ["dim_date (604)", "date_key, full_date, day, month, month_name, quarter, year, day_of_week, is_weekend", "INTEGER PK (YYYYMMDD)", "Atribut kalender diturunkan dari InvoiceDate (2009-12-01 s.d. 2011-12-09)"],
            ["dim_product (5.304)", "product_key, stock_code, description, is_non_product_code", "INTEGER PK, TEXT UNIQUE", "Deskripsi modus non-null per StockCode (NULL jika tidak ada); flag kode non-produk"],
            ["dim_customer (5.943)", "customer_key, customer_id", "INTEGER PK, UNIQUE NULL", "5.942 pelanggan teridentifikasi + 1 baris (-1) untuk Unidentified Customer"],
            ["dim_geography (43)", "geography_key, country", "INTEGER PK, TEXT UNIQUE", "43 negara/wilayah pelanggan dari kolom Country"],
        ],
    )

    # ==================== BAB III ====================
    doc.add_heading("BAB III — PERANCANGAN METRIK (KPI) & VISUAL ANALYTICS DASHBOARD", level=1)

    doc.add_heading("3.1 Formulasi Key Performance Indicators (KPI)", level=2)
    add_para(
        doc,
        "Delapan KPI utama dirumuskan pada 06_KPI_CATALOG.md dan diverifikasi langsung terhadap tabel fact_sales serta hasil segmentasi RFM. "
        "Karena dataset historis UCI tidak menyediakan target resmi perusahaan, seluruh kolom target pada Tabel 3.1 menggunakan Historical Baseline dari dataset atau diberi label Proposed Target (asumsi perancangan yang membutuhkan validasi manajemen). "
        "Untuk Revenue Growth Rate, perbandingan dilakukan pada periode yang sebanding (Januari–November 2010 vs Januari–November 2011) karena data Desember 2011 hanya tersedia hingga tanggal 9.",
        bold_prefix="[Hasil Turunan & Kebijakan Target] ",
    )
    add_table(
        doc,
        "Tabel 3.1 Katalog KPI Utama dan Nilai Aktual Terverifikasi",
        ["KPI Name", "Formula Matematis", "Data Source", "Actual Value", "Target / Baseline & Threshold"],
        [
            ["Total Net Revenue", "SUM(gross_sales) - SUM(cancellation) - SUM(return)", "fact_sales", "£19.013.836,27", "Baseline bulanan: £766.851,83; Hijau >=100% baseline"],
            ["Total Orders", "COUNT(DISTINCT invoice | status='SALE')", "fact_sales", "40.077 invoice", "Baseline Jan–Nov: 18.435 (2010) vs 17.582 (2011)"],
            ["Unique Customers", "COUNT(DISTINCT customer_key != -1 | SALE)", "fact_sales, dim_customer", "5.878 pelanggan", "Baseline tahunan: 4.231 (2010), 4.219 (2011)"],
            ["Average Order Value", "Net Revenue / Total Orders (Net AOV)", "fact_sales", "£474,43 (Gross £510,92)", "Proposed Target: £500,00 (validasi bisnis); Merah <£425"],
            ["Avg Purchase Frequency", "Total Orders Identified / 5.878 Customers", "fact_sales, dim_customer", "6,29 order/pelanggan", "Baseline: 6,29 (Median 3,00); Hijau >=6,0"],
            ["Customer Retention Rate", "|C_2010 ∩ C_2011| / |C_2010| × 100%", "fact_sales, dim_date", "62,89% (2.661/4.231)", "Proposed Target: 65,00% (catatan: non-repeat != proven churn)"],
            ["Revenue Growth Rate", "(NetRev_JanNov11 - JanNov10) / JanNov10", "fact_sales, dim_date", "+1,18% (£8,57M vs £8,47M)", "Baseline: +1,18% YoY; Merah < -5%"],
            ["Segment Distribution", "Customers_s / Total & NetRev_s / Total", "rfm_segment_summary.csv", "Champions 21,96% (69,32% Rev)", "Proposed Target: At Risk <10% pelanggan (saat ini 13,98%)"],
        ],
    )

    add_para(
        doc,
        "Analisis segmentasi pelanggan menggunakan metode RFM (Recency, Frequency, Monetary) dengan tanggal referensi 2011-12-10 (satu hari setelah transaksi SALE terakhir 2011-12-09). "
        "Dari 5.878 pelanggan teridentifikasi yang memiliki transaksi SALE, sebanyak 41 pelanggan memiliki Net Monetary <= £0 akibat pembatalan penuh sehingga dikecualikan dari scoring kuantil, menyisakan 5.837 pelanggan yang diskor menggunakan pd.qcut setelah rank(method='first'). "
        "Sebagai validasi struktur data pendukung, dilakukan K-Means clustering pada fitur RFM tertransformasi log1p dan terstandardisasi; nilai Silhouette tertinggi diperoleh pada k = 2 (0,4387; Davies-Bouldin 0,8707) dan k = 4 (0,3669; Davies-Bouldin 0,9291). Label operasional tetap menggunakan aturan RFM yang transparan.",
        bold_prefix="[Hasil Analisis RFM & K-Means Pendukung] ",
    )
    rfm_rows = []
    for _, r in RFM_SUM.iterrows():
        rfm_rows.append([
            r["Segment"],
            f"{int(r['Customers']):,} ({r['Customer_Share_Pct']:.2f}%)",
            f"{r['Avg_Recency_Days']:.1f} hari",
            f"{r['Avg_Frequency']:.2f}x",
            f"£{r['Avg_Monetary_GBP']:,.2f}",
            f"£{r['Total_Net_Revenue_GBP']:,.2f} ({r['Revenue_Share_Pct']:.2f}%)",
        ])
    add_table(
        doc,
        "Tabel 3.2 Ringkasan Profil 7 Segmen Pelanggan RFM (5.837 Pelanggan Valid)",
        ["Segmen RFM", "Pelanggan (%)", "Avg Recency", "Avg Freq", "Avg Monetary", "Total Net Revenue (%)"],
        rfm_rows,
    )
    add_figure(doc, ROOT / "reports" / "eda_charts" / "eda_chart_01.png", "Gambar 3.1 Tren Gross Revenue Bulanan Periode Desember 2009 – Desember 2011")
    add_figure(doc, ROOT / "05_CUSTOMER_INTELLIGENCE" / "rfm_segment_distribution.png", "Gambar 3.2 Distribusi Pelanggan dan Kontribusi Net Revenue per Segmen RFM")

    doc.add_heading("3.2 Prinsip Visualisasi dan Dashboard Best Practices", level=2)
    add_para(
        doc,
        "Desain visualisasi dashboard menerapkan prinsip Stephen Few (2005) dengan pendekatan Modern Editorial Enterprise BI: mengutamakan rasio data-ink yang tinggi, meniadakan grafik 3D, gauge, maupun pie chart berkategori banyak, serta menggunakan palet warna netral terkendali (#F7F8FA latar belakang, #FFFFFF permukaan, #315B78 aksen utama). "
        "Line chart dipilih untuk tren waktu bulanan dan perbandingan YoY; horizontal bar chart digunakan untuk peringkat Top 10 produk, negara, dan segmen RFM agar label teks terbaca utuh tanpa bertumpuk; scatter plot digunakan untuk hubungan volume vs nilai serta order vs AOV antarnegara; dan tabel terformat tabular-nums digunakan untuk detail operasional. "
        "Warna merah (#B94A48) dan amber (#C58A38) dibatasi khusus untuk menandai pembatalan (Cancellations) dan segmen pelanggan berisiko (At Risk / Hibernating).",
        bold_prefix="[Rancangan Visualisasi] ",
    )

    doc.add_heading("3.3 Implementasi Tiga Lapisan Dashboard Menurut Eckerson", level=2)
    add_para(
        doc,
        "Mengikuti kerangka arsitektur tiga lapisan Wayne Eckerson (2006), aplikasi web BI (07_BI_DASHBOARD/) yang dimigrasikan dari arsip Streamlit ke FastAPI + HTML5/CSS3/Vanilla JS/Plotly.js membagi informasi ke dalam tiga halaman terstruktur: "
        "(1) Monitoring Layer untuk eksekutif, menyajikan 4 KPI utama, tren Net Revenue vs Cancellations, Top 10 Produk, dan Top 10 Negara; "
        "(2) Analysis Layer untuk manajer, menyediakan analisis tren YoY, tabel performa tahunan, perbandingan unit terjual vs revenue, scatter geografis, serta bagian Customer Intelligence (RFM & evaluasi K-Means); dan "
        "(3) Management Layer untuk staf operasional, menampilkan tabel baris transaksi terperinci dengan server-side pagination (25/50/100 baris per halaman dari 1.033.036 baris), pencarian real-time, filter status transaksi, serta sorting kolom.",
        bold_prefix="[Implementasi Aktual 3 Lapisan] ",
    )
    add_para(
        doc,
        "Skenario interaksi nyata pada dashboard berjalan sebagai berikut: seorang manajer penjualan memantau KPI pada Monitoring Layer dan melihat lonjakan pembatalan pada Desember 2011 pada grafik tren. "
        "Manajer kemudian membuka Analysis Layer untuk mengidentifikasi negara atau produk dengan kontribusi terbesar serta memeriksa apakah pelanggan bernilai tinggi terdampak pada bagian RFM. "
        "Selanjutnya, untuk menindaklanjuti anomali tersebut, staf operasional membuka Management Layer, memilih filter status 'CANCELLATION' dan rentang tanggal terkait, lalu mengurutkan kolom Revenue secara menaik untuk menemukan invoice pembatalan bernilai besar guna verifikasi operasional.",
        bold_prefix="[Skenario Interaksi Pengguna] ",
    )

    doc.add_heading("3.4 Tampilan Aktual Implementasi Web Dashboard", level=2)
    add_para(
        doc,
        "Gambar 3.3 hingga Gambar 3.5 merupakan tangkapan layar aktual dari aplikasi web BI yang dijalankan pada server FastAPI lokal (Uvicorn) dan dirender menggunakan Google Chrome headless pada resolusi desktop 1440×900 (serta telah diuji responsivitasnya pada 1366×768).",
    )
    add_figure(doc, ROOT / "07_BI_DASHBOARD" / "web_screenshots" / "monitoring.png", "Gambar 3.3 Tampilan Layer 1 — Executive Monitoring pada Web BI Dashboard (1440×900)")
    add_figure(doc, ROOT / "07_BI_DASHBOARD" / "web_screenshots" / "customer_intelligence.png", "Gambar 3.4 Tampilan Layer 2 — Business Intelligence Analysis & RFM Customer Intelligence")
    add_figure(doc, ROOT / "07_BI_DASHBOARD" / "web_screenshots" / "management.png", "Gambar 3.5 Tampilan Layer 3 — Management Transaction Details dengan Server-Side Pagination")

    # ==================== BAB IV ====================
    doc.add_heading("BAB IV — TATA KELOLA DATA, PRIVASI, & ROADMAP PENERAPAN", level=1)

    doc.add_heading("4.1 Data Governance dan Kualitas Data", level=2)
    add_para(
        doc,
        "Kerangka tata kelola data dirancang pada documentation/09_DATA_GOVERNANCE_SECURITY.md untuk menjaga keandalan sistem BI secara berkelanjutan. "
        "Terdapat pemisahan tegas antara hasil kualitas data yang sudah diuji secara otomatis melalui 12 pengujian pytest (0 pelanggaran foreign key, keunikan primary key, dan rekonsiliasi angka ETL–DW–Dashboard) dengan kebijakan governance organisasi yang masih bersifat rancangan konseptual (usulan peran Data Owner dan Data Steward).",
        bold_prefix="[Hasil Teruji vs Kebijakan Usulan] ",
    )
    add_table(
        doc,
        "Tabel 4.1 Matriks Tata Kelola Data (Usulan Peran Konseptual)",
        ["Domain Data", "Data Owner (Usulan)", "Data Steward", "Artefak Tata Kelola Terkait"],
        [
            ["Sales & Invoices", "Head of Commercial", "Senior BI Analyst", "06_KPI_CATALOG.md, cleaning_log.json"],
            ["Product Catalog", "Merchandising Manager", "Data Engineer", "dim_product, flag is_non_product_code"],
            ["Customer & RFM", "Head of CRM", "Data Scientist", "05_CUSTOMER_INTELLIGENCE/, dim_customer"],
            ["Data Warehouse & BI", "Head of Data / BI Lead", "Data Warehouse Architect", "schema.sql, data_dictionary.md, tests/"],
        ],
    )

    doc.add_heading("4.2 Keamanan Informasi dan Kepatuhan Privasi", level=2)
    add_para(
        doc,
        "Meskipun dataset Online Retail II hanya memuat pengenal numerik pseudonim (Customer ID) tanpa nama lengkap, alamat, email, maupun informasi pembayaran, penerapan pada lingkungan produksi di Inggris Raya perlu mengacu pada prinsip UK GDPR / Data Protection Act 2018 (Article 5: data minimisation, purpose limitation, dan storage limitation) sesuai panduan Information Commissioner's Office (ICO). "
        "Laporan ini tidak mengklaim bahwa sistem saat ini telah memenuhi sertifikasi kepatuhan regulasi karena belum dilakukan audit keamanan operasional maupun integrasi sistem autentikasi (SSO/OAuth2) pada prototipe lokal.",
        bold_prefix="[Asumsi Perancangan & Referensi Regulasi] ",
    )
    add_table(
        doc,
        "Tabel 4.2 Rancangan Role-Based Access Control (RBAC)",
        ["Peran Pengguna", "Akses Layer Dashboard", "Hak Akses Data & Pembatasan"],
        [
            ["Executive Management", "Layer 1 (Monitoring)", "Akses agregat KPI dan tren; tidak memiliki akses unduh transaksi mentah"],
            ["Business / CRM Manager", "Layer 1 & Layer 2 (Analysis)", "Eksplorasi multidimensi & segmen RFM; tidak dapat mengubah skema DW"],
            ["Sales Analyst / Ops Staff", "Layer 3 (Management)", "Pemeriksaan detail invoice & status; akses Customer ID dibatasi need-to-know"],
            ["Data Engineer / Admin", "Full Pipeline & DW", "Pengelolaan ETL, skema SQLite/SQL, dan audit log; perubahan melalui code review"],
        ],
    )

    doc.add_heading("4.3 Strategi Adopsi Pengguna dan Governed Self-Service BI", level=2)
    add_para(
        doc,
        "Transisi dari analisis spreadsheet manual menuju Governed Self-Service BI membutuhkan kombinasi dokumentasi standar, pelatihan berbasis peran, dan mekanisme umpan balik. "
        "Aktivitas yang telah selesai dilaksanakan dalam proyek ini mencakup penyusunan katalog KPI (06_KPI_CATALOG.md), kamus data (data_dictionary.md), dan dokumentasi web dashboard (WEB_DASHBOARD_DOCUMENTATION.md). "
        "Sementara itu, program onboarding pengguna, sesi pelatihan membaca metrik Net vs Gross Revenue, serta siklus evaluasi pemanfaatan dashboard merupakan rencana adopsi pada Fase 3 implementasi.",
        bold_prefix="[Rencana Adopsi & Artefak Tersedia] ",
    )

    doc.add_heading("4.4 Roadmap Implementasi Bertahap", level=2)
    add_para(
        doc,
        "Roadmap implementasi disusun ke dalam tiga fase selama estimasi perencanaan 12 minggu (Gambar 4.1). "
        "Timeline ini diberi label sebagai estimasi perencanaan proyek dan bukan klaim jadwal operasional yang telah dijalankan di perusahaan studi kasus.",
        bold_prefix="[Asumsi Perencanaan Timeline] ",
    )
    add_figure(doc, DIAG_DIR / "05_gantt_roadmap.png", "Gambar 4.1 Gantt Chart Roadmap Implementasi 3 Fase (Estimasi Perencanaan 12 Minggu)")
    add_table(
        doc,
        "Tabel 4.3 Ringkasan Roadmap Implementasi Tiga Fase (Estimasi Perencanaan)",
        ["Fase", "Durasi Estimasi", "Fokus & Aktivitas Utama", "Deliverables & Penanggung Jawab"],
        [
            ["Phase 1: Quick Wins & Data Foundation", "Minggu 1–4", "Data audit, EDA, ETL deterministik, Star Schema DW, Core Dashboard L1 & L3", "Audit Report, ETL, retail_dw.db, Core Web BI (Data Engineer & BI Dev)"],
            ["Phase 2: Enterprise Scaling & Advanced Analytics", "Minggu 5–8", "RFM segmentation, K-Means pendukung, Layer 2 Analysis, desain integrasi HPP/CRM", "RFM Report, KPI Catalog, Spesifikasi Integrasi (Data Scientist & Architect)"],
            ["Phase 3: Self-Service & Prescriptive Optimization", "Minggu 9–12", "Governance & RBAC, pelatihan pengguna, Data Catalog, siklus rekomendasi bisnis", "Governance Docs, Materi Training, Business Insights (BI Lead & Analyst)"],
        ],
    )

    # ==================== BAB V ====================
    doc.add_heading("BAB V — KESIMPULAN DAN ANALISIS DAMPAK BISNIS", level=1)

    doc.add_heading("5.1 Kesimpulan Solusi", level=2)
    add_para(
        doc,
        "Proyek Retail Sales & Customer Intelligence System berhasil merancang dan mengimplementasikan solusi Business Intelligence end-to-end berbasis data transaksi aktual Online Retail II (1.067.371 baris raw). "
        "Melalui pipeline ETL yang terdokumentasi, penghapusan 34.335 baris duplikat lintas worksheet dan pemisahan 19.103 baris pembatalan menghasilkan 1.033.036 baris bersih yang dimuat ke Data Warehouse Star Schema (retail_dw.db) dengan 0 pelanggaran foreign key. "
        "Hasil perhitungan terverifikasi menunjukkan Gross Sales sebesar £20.476.260,45, pembatalan sebesar £1.462.424,18, dan Total Net Revenue sebesar £19.013.836,27 dari 40.077 invoice SALE valid dan 5.878 pelanggan teridentifikasi, dengan pertumbuhan +1,18% pada periode sebanding Januari–November 2010–2011 dan Customer Retention Rate 2010→2011 sebesar 62,89%.",
        bold_prefix="[Sintesis Hasil Aktual] ",
    )
    add_para(
        doc,
        "Analisis segmentasi RFM terhadap 5.837 pelanggan valid mengungkap konsentrasi pendapatan yang sangat tinggi pada segmen Champions (21,96% pelanggan menyumbang 69,32% Net Revenue atau £11.356.363,13) dan Loyal Customers (11,96% menyumbang 11,24%), sedangkan 816 pelanggan pada segmen At Risk menyimpan histori nilai £1.386.707,19 yang menjadi prioritas strategi reaktivasi. "
        "Seluruh hasil tersebut telah diintegrasikan ke dalam aplikasi web BI tiga lapisan (FastAPI + HTML/CSS/JS + Plotly.js) dan divalidasi melalui 12 pengujian otomatis pytest yang seluruhnya lulus.",
        bold_prefix="[Dampak Analitik & Validasi] ",
    )

    doc.add_heading("5.2 Evaluasi Kelayakan dan Analisis ROI", level=2)
    add_para(
        doc,
        "Dari sisi kelayakan teknis dan operasional, sistem terbukti dapat dijalankan secara lokal menggunakan arsitektur ringan (SQLite + FastAPI + browser standar) dengan waktu respons API di bawah 1 detik untuk query ter-cache dan server-side pagination untuk 1 juta lebih baris transaksi. "
        "Dari sisi kelayakan bisnis dan perhitungan Return on Investment (ROI), rumus evaluasi ditetapkan sebagai ROI = ((Total Benefits - Total Investment Cost) / Total Investment Cost) × 100%. "
        "Namun, karena dataset tidak menyediakan data biaya pengembangan, gaji karyawan, biaya infrastruktur, biaya pemasaran, maupun margin profit, proyek ini tidak menyajikan angka ROI aktual dan menandai seluruh variabel biaya serta efektivitas kampanye sebagai Requires Business Validation.",
        bold_prefix="[Kelayakan & Keterbatasan ROI] ",
    )
    add_table(
        doc,
        "Tabel 5.1 Kerangka Variabel ROI dan Kebutuhan Data Validasi Bisnis",
        ["Variabel ROI", "Definisi & Rumus Komponen", "Nilai / Sumber Saat Ini", "Status Validasi"],
        [
            ["R_at_risk", "Total Net Revenue historis segmen At Risk", "£1.386.707,19 (RFM Aktual)", "Terverifikasi dari Dataset"],
            ["R_cancel", "Total nilai pembatalan historis (prefix 'C')", "£1.462.424,18 (DW Aktual)", "Terverifikasi dari Dataset"],
            ["m_margin", "Rata-rata gross/net profit margin (%)", "Tidak tersedia di dataset", "Requires Business Validation"],
            ["alpha_react, beta_cancel", "Target rasio reaktivasi At Risk & penurunan cancel (%)", "Tidak tersedia di dataset", "Requires Business Validation"],
            ["B_efisiensi", "Penghematan jam kerja pelaporan manual (£/tahun)", "Tidak tersedia di dataset", "Requires Business Validation"],
            ["Total Investment Cost", "C_infra + C_development + C_training + C_maintenance", "Tidak tersedia di dataset", "Requires Business Validation"],
        ],
    )
    add_para(
        doc,
        "Sebagai ilustrasi cara kerja kerangka tersebut (SIMULASI/ASUMSI — BUKAN HASIL AKTUAL): apabila manajemen memvalidasi asumsi margin keuntungan m = 25%, keberhasilan reaktivasi segmen At Risk alpha = 10% (menghasilkan manfaat £34.667,68), penurunan pembatalan beta = 5% (manfaat £18.280,30), efisiensi pelaporan konservatif £0, dan total biaya investasi £25.000, maka simulasi estimasi manfaat mencapai £52.947,98 dengan simulasi ROI sebesar 111,79%. "
        "Setelah implementasi operasional berjalan, evaluasi ROI aktual wajib dilakukan dengan membandingkan metrik baseline sebelum dan sesudah penerapan sistem selama minimal 2 kuartal.",
        bold_prefix="[SIMULASI/ASUMSI Perhitungan ROI] ",
    )

    # ==================== DAFTAR PUSTAKA ====================
    doc.add_heading("DAFTAR PUSTAKA", level=1)
    refs = [
        "Chen, D. (2012). Online Retail II [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5CG6D",
        "Eckerson, W. W. (2006). Performance Dashboards: Measuring, Monitoring, and Managing Your Business. John Wiley & Sons.",
        "Few, S. (2005). Dashboard Design: Beyond Meters, Gauges, and Traffic Lights. Business Intelligence Journal, 10(1), 18–24.",
        "Grossmann, W., & Rinderle-Ma, S. (2015). Fundamentals of Business Intelligence. Springer-Verlag Berlin Heidelberg. https://doi.org/10.1007/978-3-662-46531-8",
        "Information Commissioner's Office (ICO). (2021). Guide to the UK General Data Protection Regulation (UK GDPR) — Principles. https://ico.org.uk/",
        "Sharda, R., Delen, D., & Turban, E. (2017). Business Intelligence, Analytics, and Data Science: A Managerial Perspective (4th ed.). Pearson Education.",
    ]
    for ref in refs:
        p = doc.add_paragraph(ref)
        p.paragraph_format.left_indent = Cm(1.0)
        p.paragraph_format.first_line_indent = Cm(-1.0)
        p.paragraph_format.space_after = Pt(4)

    doc.save(OUT_DOCX)
    print(f"Saved DOCX report to {OUT_DOCX}")


if __name__ == "__main__":
    build_report()
