#!/usr/bin/env python3
"""Membangun PDF makalah dari hasil_analisis.json dan grafik analisis.py."""
import json
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (BaseDocTemplate, Frame, Image, KeepTogether,
                                PageBreak, PageTemplate, Paragraph, Spacer,
                                Table, TableStyle)
from reportlab.platypus.tableofcontents import TableOfContents

BASE = Path(__file__).resolve().parent
DATA = json.loads((BASE / "hasil_analisis.json").read_text(encoding="utf-8"))
OUT = BASE / "makalah-eda-tidur-screen-time-cgpa.pdf"
R = DATA["results"]
AUD = DATA["audit"]

styles = getSampleStyleSheet()
S = {
    "title": ParagraphStyle("Title2", parent=styles["Title"], fontName="Helvetica-Bold",
                            fontSize=22, leading=29, textColor=colors.HexColor("#12355B")),
    "subtitle": ParagraphStyle("Subtitle2", parent=styles["Normal"], alignment=TA_CENTER,
                               fontSize=12, leading=17),
    "h1": ParagraphStyle("H1", parent=styles["Heading1"], fontName="Helvetica-Bold",
                         fontSize=15, leading=19, spaceBefore=16, spaceAfter=8,
                         textColor=colors.HexColor("#12355B")),
    "h2": ParagraphStyle("H2", parent=styles["Heading2"], fontName="Helvetica-Bold",
                         fontSize=12.5, leading=16, spaceBefore=12, spaceAfter=6,
                         textColor=colors.HexColor("#175676")),
    "h3": ParagraphStyle("H3", parent=styles["Heading3"], fontName="Helvetica-Bold",
                         fontSize=11, leading=14, spaceBefore=9, spaceAfter=4),
    "body": ParagraphStyle("Body", parent=styles["Normal"], fontName="Times-Roman",
                           fontSize=11, leading=15.5, alignment=TA_JUSTIFY, spaceAfter=7),
    "body_no": ParagraphStyle("BodyNo", parent=styles["Normal"], fontName="Times-Roman",
                              fontSize=11, leading=15.5, alignment=TA_JUSTIFY),
    "bullet": ParagraphStyle("Bullet", parent=styles["Normal"], fontName="Times-Roman",
                             fontSize=11, leading=15, leftIndent=16, bulletIndent=6, spaceAfter=4),
    "caption": ParagraphStyle("Caption", parent=styles["Normal"], fontName="Helvetica-Oblique",
                              fontSize=9, leading=12, alignment=TA_CENTER, spaceBefore=3, spaceAfter=9),
    "table_title": ParagraphStyle("TableTitle", parent=styles["Normal"], fontName="Helvetica-Bold",
                                  fontSize=9.5, leading=12, spaceBefore=9, spaceAfter=4),
    "cell": ParagraphStyle("Cell", parent=styles["Normal"], fontName="Helvetica",
                           fontSize=7.8, leading=9.8),
    "cell_small": ParagraphStyle("CellSmall", parent=styles["Normal"], fontName="Helvetica",
                                 fontSize=6.8, leading=8.4),
    "headcell": ParagraphStyle("HeadCell", parent=styles["Normal"], fontName="Helvetica-Bold",
                               fontSize=7.8, leading=9.8, textColor=colors.white,
                               alignment=TA_CENTER),
    "formula": ParagraphStyle("Formula", parent=styles["Normal"], fontName="Helvetica",
                              fontSize=10.5, leading=15, alignment=TA_CENTER,
                              backColor=colors.HexColor("#EEF4F8"), borderPadding=(7, 7, 7),
                              spaceBefore=6, spaceAfter=8),
    "ref": ParagraphStyle("Ref", parent=styles["Normal"], fontName="Times-Roman",
                          fontSize=10.5, leading=14.5, leftIndent=18, firstLineIndent=-18,
                          spaceAfter=6, alignment=TA_LEFT),
}


class Doc(BaseDocTemplate):
    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph):
            style = flowable.style.name
            if style in ("H1", "H2"):
                level = 0 if style == "H1" else 1
                text = flowable.getPlainText()
                self.notify("TOCEntry", (level, text, self.page))


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#475569"))
    if doc.page > 1:
        canvas.drawString(2 * cm, 1.25 * cm, "EDA Tidur, Screen Time, dan CGPA Mahasiswa")
        canvas.drawRightString(A4[0] - 2 * cm, 1.25 * cm, str(doc.page))
    canvas.restoreState()


def p(text, style="body"):
    return Paragraph(text, S[style])


def h1(text): return p(text, "h1")
def h2(text): return p(text, "h2")
def h3(text): return p(text, "h3")


def bullets(items):
    return [Paragraph(x, S["bullet"], bulletText="•") for x in items]


def make_table(headers, rows, widths=None, small=False, align_center_from=1):
    cell = S["cell_small"] if small else S["cell"]
    data = [[Paragraph(str(x), S["headcell"]) for x in headers]]
    for row in rows:
        data.append([Paragraph(str(x), cell) for x in row])
    table = Table(data, colWidths=widths, repeatRows=1, hAlign="CENTER")
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#175676")),
        ("GRID", (0, 0), (-1, -1), .4, colors.HexColor("#B6C6D3")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F2F7FA")]),
        ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]
    if align_center_from is not None:
        style.append(("ALIGN", (align_center_from, 1), (-1, -1), "CENTER"))
    table.setStyle(TableStyle(style))
    return table


def titled_table(title, headers, rows, widths=None, small=False, align_center_from=1):
    return [p(title, "table_title"),
            make_table(headers, rows, widths, small, align_center_from), Spacer(1, .18 * cm)]


def figure(filename, caption, width=16.5 * cm):
    path = BASE / "grafik" / filename
    from PIL import Image as PILImage
    with PILImage.open(path) as im:
        ratio = im.height / im.width
    return [Image(str(path), width=width, height=width * ratio), p(caption, "caption")]


def fmt(x, digits=3):
    return f"{x:.{digits}f}".replace(".", ",")


def pct(x, digits=1):
    return fmt(x, digits) + "%"


def pval(x):
    if x < .001:
        return "&lt; 0,001"
    return fmt(x, 3)


story = []

# Sampul
story += [Spacer(1, 3.2 * cm), p("MAKALAH STATISTIKA", "subtitle"), Spacer(1, .7 * cm),
          p("Exploratory Data Analysis Pola Tidur, Screen Time, dan Prestasi Akademik Mahasiswa", "title"),
          Spacer(1, .8 * cm),
          p("Cleansing, Uji Normalitas, Sampling Slovin, Statistika Deskriptif,<br/>"
            "Uji Hipotesis, ANOVA, Chi-Square, Korelasi, dan Regresi", "subtitle"),
          Spacer(1, 2.2 * cm),
          p("Disusun oleh:<br/><b>[Nama anggota tim — lengkapi sebelum pengumpulan]</b><br/><br/>"
            "Kelas: [lengkapi]<br/>Program Studi: [lengkapi]<br/>"
            "Institusi: [lengkapi]", "subtitle"),
          Spacer(1, 2.4 * cm), p("9 Desember 2026", "subtitle"), PageBreak()]

# Abstrak
rq1, rq2, rq3, rq4, rq5 = (R["rq1_mean"], R["rq2_proportion"], R["rq3_anova"],
                           R["rq4_chi_square"], R["rq5_regression"])
abstract = (
    "Penelitian ini bertujuan menggambarkan pola tidur dan penggunaan layar mahasiswa serta menguji "
    "kaitannya dengan prestasi akademik yang diukur melalui CGPA. Data sekunder yang dianalisis berasal "
    "dari berkas student_sleep_screen_time_academic_performance.csv dengan 500 record dan 25 variabel; "
    "metadata sumber, lisensi, dan periode pengumpulan belum tercantum pada berkas sehingga harus dilengkapi "
    "sebelum pengumpulan. Setelah cleansing, populasi analisis tetap berjumlah N = 500. Ukuran sampel dihitung "
    "dengan rumus Slovin pada galat 5%, menghasilkan n = 223, kemudian diambil melalui stratified random "
    "sampling proporsional berdasarkan chronotype. Analisis meliputi uji normalitas Shapiro–Wilk, exploratory "
    "data analysis, statistika deskriptif dan visualisasi, uji rataan, uji proporsi, ANOVA satu arah, uji "
    "Chi-Square independensi, korelasi, dan regresi linear berganda. Rata-rata tidur weekday sampel adalah "
    f"{fmt(rq1['mean'],2)} jam dan secara signifikan kurang dari 7 jam; {pct(rq2['phat']*100)} mahasiswa tidur kurang "
    "dari 7 jam. CGPA berbeda menurut chronotype dan chronotype berhubungan dengan kategori kualitas tidur. "
    "Durasi tidur serta jam belajar berhubungan positif dan signifikan dengan CGPA dalam model regresi, "
    "sedangkan screen time harian tidak signifikan setelah kedua variabel tersebut dikendalikan. Temuan ini "
    "mendukung intervensi kebiasaan tidur dan belajar, tetapi tidak membuktikan hubungan sebab-akibat."
)
assert 150 <= len(abstract.split()) <= 250, len(abstract.split())
story += [h1("Abstrak"), p(abstract),
          p("<b>Kata kunci:</b> chronotype; CGPA; exploratory data analysis; kualitas tidur; "
            "regresi; sampling Slovin; screen time", "body_no"), PageBreak()]

# Daftar isi
toc = TableOfContents()
toc.levelStyles = [
    ParagraphStyle("TOC1", fontName="Helvetica-Bold", fontSize=10.5, leading=14.5, leftIndent=0),
    ParagraphStyle("TOC2", fontName="Helvetica", fontSize=9.5, leading=12.5, leftIndent=16),
]
story += [h1("Daftar Isi"), toc, PageBreak()]

# BAB I
story += [h1("BAB I PENDAHULUAN"), h2("1.1 Latar Belakang"),
          p("Tidur, penggunaan perangkat digital, dan waktu belajar merupakan bagian yang saling berkaitan "
            "dalam kehidupan mahasiswa. Jadwal kuliah, tugas, pekerjaan paruh waktu, serta kebiasaan menggunakan "
            "smartphone atau laptop dapat menggeser jam tidur dan mengurangi durasi tidur pada hari kuliah. "
            "Di sisi lain, prestasi akademik tidak hanya dipengaruhi oleh lama belajar, tetapi juga kesiapan "
            "fisik dan kognitif yang berkaitan dengan kualitas istirahat. Karena itu, data mengenai durasi "
            "tidur, chronotype, screen time, dan CGPA relevan untuk dieksplorasi secara sistematis."),
          p("Exploratory Data Analysis (EDA) digunakan untuk memahami struktur, kualitas, distribusi, dan "
            "pola hubungan antarvariabel sebelum penarikan kesimpulan inferensial. EDA berbeda dari analisis "
            "deskriptif: EDA menekankan penemuan pola dan pembentukan pertanyaan, sedangkan analisis deskriptif "
            "meringkas data yang telah dipahami (Atak, 2025; Santos, 2023). Makalah ini mengikuti alur tersebut "
            "mulai dari cleansing, pemeriksaan normalitas, EDA, sampling, deskripsi sampel, visualisasi, hingga "
            "pengujian lima rumusan masalah."),
          h2("1.2 Rumusan Masalah")]
story += bullets([
    "Apakah rata-rata durasi tidur weekday mahasiswa kurang dari 7 jam?",
    "Apakah proporsi mahasiswa yang tidur weekday kurang dari 7 jam lebih dari 50%?",
    "Apakah rata-rata CGPA berbeda antar-chronotype (Early Bird, Intermediate, dan Night Owl)?",
    "Apakah chronotype berhubungan dengan kategori kualitas tidur mahasiswa?",
    "Bagaimana hubungan dan pengaruh durasi tidur weekday, screen time harian, dan jam belajar mingguan terhadap CGPA?",
])
story += [h2("1.3 Tujuan Penelitian"),
          p("Tujuan penelitian adalah membersihkan dan mendeskripsikan data, memeriksa normalitas variabel "
            "numerik, menentukan serta mengambil sampel dengan metode yang sesuai, menggambarkan karakteristik "
            "sampel, dan menjawab kelima rumusan masalah menggunakan uji statistik yang tepat. Hasilnya "
            "diharapkan memberi dasar empiris bagi mahasiswa dan pengelola layanan kemahasiswaan untuk "
            "merancang edukasi tidur, pengelolaan screen time, dan strategi belajar."),
          h2("1.4 Batasan Penelitian"),
          p("Analisis dibatasi pada variabel dalam berkas yang diterima. Populasi statistik didefinisikan "
            "sebagai 500 record setelah cleansing, bukan seluruh mahasiswa pada institusi tertentu, karena "
            "metadata sumber dan kerangka populasi asal belum tersedia. Seluruh analisis inferensial sesudah "
            "sampling menggunakan 223 record sampel. Hubungan yang ditemukan bersifat asosiatif; desain data "
            "yang tersedia tidak cukup untuk menyimpulkan kausalitas.")]

# BAB II
story += [h1("BAB II LANDASAN TEORI"), h2("2.1 Exploratory Data Analysis dan Statistika Deskriptif"),
          p("EDA mencakup peninjauan ukuran data, tipe variabel, nilai hilang, duplikat, nilai ekstrem, "
            "distribusi, dan hubungan antarvariabel. Pemeriksaan kualitas data dilakukan sebelum pemodelan agar "
            "keputusan imputasi atau penghapusan dapat dipertanggungjawabkan (Santos, 2023). Statistika "
            "deskriptif kemudian menyajikan pemusatan, penyebaran, bentuk distribusi, frekuensi, dan grafik "
            "sehingga pola utama mudah dikomunikasikan (Cooksey, 2020)."),
          h2("2.2 Uji Normalitas"),
          p("Uji Shapiro–Wilk menguji hipotesis nol bahwa data berasal dari distribusi normal. Nilai p yang "
            "kecil menunjukkan bukti penyimpangan dari normalitas, tetapi keputusan tidak boleh hanya bergantung "
            "pada p-value, terutama pada sampel besar dan variabel diskret atau terbatas. Skewness, kurtosis, "
            "histogram, dan konteks pengukuran perlu dibaca bersama (Field, 2018; Shapiro &amp; Wilk, 1965)."),
          h2("2.3 Rumus Slovin dan Stratified Random Sampling"),
          p("Ukuran sampel dihitung dengan rumus Slovin n = N / (1 + Ne<sup>2</sup>), dengan N ukuran populasi "
            "dan e toleransi galat. Rumus ini praktis, tetapi tidak menggantikan pertimbangan desain, variansi, "
            "dan tujuan estimasi; penggunaannya perlu dinyatakan secara transparan (Tejada &amp; Punzalan, 2012). "
            "Stratified random sampling membagi populasi menjadi strata yang relatif homogen, lalu mengambil "
            "sampel acak dari setiap strata. Alokasi proporsional menjaga komposisi strata populasi."),
          h2("2.4 Estimasi dan Uji Hipotesis"),
          p("Uji hipotesis membandingkan statistik sampel dengan nilai pada hipotesis nol. Enam tahap yang "
            "digunakan adalah perumusan H<sub>0</sub> dan H<sub>1</sub> beserta arah uji, penetapan α, perhitungan "
            "statistik uji, penentuan nilai kritis atau p-value, keputusan, dan kesimpulan kontekstual. Selang "
            "kepercayaan 95% menunjukkan rentang nilai parameter yang kompatibel dengan data dan digunakan untuk "
            "memeriksa konsistensi keputusan (Montgomery &amp; Runger, 2018)."),
          h2("2.5 ANOVA dan Chi-Square"),
          p("ANOVA satu arah menguji kesamaan rata-rata lebih dari dua kelompok melalui perbandingan variansi "
            "antarkelompok dan dalam kelompok. Asumsi utamanya adalah observasi independen, residual mendekati "
            "normal, dan variansi kelompok homogen. Uji Chi-Square independensi membandingkan frekuensi observasi "
            "dengan frekuensi harapan pada tabel kontingensi; frekuensi harapan yang terlalu kecil dapat membuat "
            "aproksimasi Chi-Square tidak andal (Field, 2018)."),
          h2("2.6 Korelasi dan Regresi Linear Berganda"),
          p("Korelasi Pearson mengukur kekuatan dan arah hubungan linear, sedangkan Spearman mengukur hubungan "
            "monotonik berdasarkan peringkat. Regresi linear berganda mengestimasi hubungan satu variabel respons "
            "dengan beberapa prediktor secara simultan. Koefisien diinterpretasikan dengan mengendalikan prediktor "
            "lain dalam model; R<sup>2</sup> menunjukkan proporsi variansi respons yang dijelaskan model. "
            "Multikolinearitas, normalitas residual, dan heteroskedastisitas perlu diperiksa (Hair et al., 2019).")]

# BAB III
story += [h1("BAB III DATA DAN METODOLOGI"), h2("3.1 Deskripsi Data")]
meta_rows = [
    ["Jenis data", "Data sekunder/open data yang diterima dalam bentuk berkas CSV"],
    ["Nama berkas", "student_sleep_screen_time_academic_performance.csv"],
    ["Sumber", "Berkas diperoleh dari pengguna/tim; nama penyedia asal belum tercantum"],
    ["Tautan sumber", "Belum tercantum pada berkas — wajib dilengkapi sebelum pengumpulan"],
    ["Lisensi", "Belum tercantum — wajib diverifikasi sebelum publikasi/pengumpulan"],
    ["Periode data", "Belum tercantum pada berkas"],
    ["Tanggal akses/analisis", "9 Desember 2026"],
    ["Unit observasi", "Satu mahasiswa pada satu record"],
    ["Jumlah awal", "500 record, 25 kolom"],
    ["Jumlah setelah cleansing", "500 record (N), 25 kolom"],
]
story += titled_table("Tabel 3.1 Metadata dan ringkasan data", ["Aspek", "Keterangan"], meta_rows,
                      [4.2 * cm, 12.3 * cm], align_center_from=None)
story += [p("Keterbatasan metadata di atas dinyatakan apa adanya dan tidak diisi dengan dugaan. Sebelum "
            "makalah dikumpulkan, tim perlu menambahkan tautan sumber, lisensi, periode pengumpulan, dan "
            "definisi operasional resmi dari penyedia data.")]

preview_cols = ["student_id", "age", "gender", "chronotype", "avg_sleep_hours_weekday",
                "daily_screen_time_hours", "sleep_quality_score", "weekly_study_hours", "cgpa"]
preview_rows = [[("—" if row[c] is None else row[c]) for c in preview_cols] for row in AUD["head5"]]
story += titled_table("Tabel 3.2 Preview lima baris pertama (kolom terpilih)", preview_cols, preview_rows,
                      [1.9*cm, 1.1*cm, 1.7*cm, 2.5*cm, 2.5*cm, 2.4*cm, 2.2*cm, 2.3*cm, 1.4*cm], small=True)
story += [p("Preview lengkap seluruh 25 kolom dapat dilihat langsung pada berkas CSV. Tanda — menunjukkan "
            "sel kosong pada data mentah apabila ada.")]

dictionary = [
    ["student_id", "Identitas unik mahasiswa", "Kategorik nominal", "—"],
    ["age", "Usia mahasiswa", "Numerik diskret", "tahun"],
    ["gender", "Gender mahasiswa", "Kategorik nominal", "—"],
    ["year_of_study", "Tahun studi", "Numerik ordinal", "tahun ke-"],
    ["major_category", "Kategori bidang/jurusan", "Kategorik nominal", "—"],
    ["residence_type", "Jenis tempat tinggal", "Kategorik nominal", "—"],
    ["chronotype", "Kecenderungan waktu aktivitas/tidur", "Kategorik nominal", "—"],
    ["avg_bedtime_hour", "Rata-rata jam mulai tidur", "Numerik", "jam (format 0–24)"],
    ["avg_sleep_hours_weekday", "Rata-rata durasi tidur hari kuliah", "Numerik kontinu", "jam/hari"],
    ["weekend_sleep_delta_hours", "Selisih durasi tidur akhir pekan", "Numerik kontinu", "jam"],
    ["pre_sleep_screen_time_min", "Screen time sebelum tidur", "Numerik", "menit"],
    ["daily_screen_time_hours", "Total screen time harian", "Numerik kontinu", "jam/hari"],
    ["primary_device", "Perangkat utama", "Kategorik nominal", "—"],
    ["device_free_before_bed", "Tidak menggunakan perangkat sebelum tidur", "Kategorik biner", "—"],
    ["caffeine_drinks_per_day", "Jumlah minuman berkafein", "Numerik diskret", "gelas/hari"],
    ["naps_per_week", "Frekuensi tidur siang", "Numerik diskret", "kali/minggu"],
    ["sleep_quality_score", "Skor kualitas tidur", "Numerik ordinal", "skor 1–10"],
    ["exercise_days_per_week", "Frekuensi olahraga", "Numerik diskret", "hari/minggu"],
    ["energy_level", "Level energi", "Numerik ordinal", "skor 1–10"],
    ["concentration_difficulty", "Tingkat kesulitan konsentrasi", "Numerik ordinal", "skor 1–10"],
    ["weekly_study_hours", "Durasi belajar mingguan", "Numerik kontinu", "jam/minggu"],
    ["class_attendance_percent", "Persentase kehadiran kelas", "Numerik kontinu", "%"],
    ["has_part_time_job", "Memiliki pekerjaan paruh waktu", "Kategorik biner", "—"],
    ["semester_type", "Jenis semester", "Kategorik nominal", "—"],
    ["cgpa", "Cumulative grade point average", "Numerik kontinu", "skala CGPA"],
]
story += titled_table("Tabel 3.3 Kamus data", ["Variabel", "Deskripsi", "Tipe", "Satuan"], dictionary,
                      [4.3*cm, 6.2*cm, 3.5*cm, 2.5*cm], small=True, align_center_from=None)

story += [h2("3.2 Proses Cleansing"),
          p("Pemeriksaan awal menunjukkan 500 baris dan 25 kolom. Tidak ditemukan baris duplikat persis maupun "
            "student_id ganda. Tidak ada kolom yang seluruhnya kosong, sehingga tidak ada kolom yang di-drop. "
            "Nilai kosong ditemukan pada lima kolom. Sesuai instruksi, nilai kosong numerik diimputasi dengan "
            "mean kolom dan nilai kosong kategorik diisi modus. Angka 0 dipertahankan sebagai nilai valid, "
            "misalnya tidak ada tidur siang, tidak mengonsumsi kafein, atau tidak berolahraga."),
          p("Label gender distandardisasi karena kategori yang sama ditulis dalam beberapa bentuk: M/male "
            "menjadi Male dan F/female menjadi Female. Setelah standardisasi terdapat Female 242, Male 233, "
            "Non-binary 13, dan Prefer not to say 12. Nilai ekstrem tidak dihapus karena tidak ada bukti bahwa "
            "nilai tersebut merupakan kesalahan input; pengaruhnya dibahas melalui skewness, boxplot, dan "
            "korelasi Spearman sebagai pembanding.")]

missing_rows = []
for col, count in AUD["missing_before"].items():
    if count:
        imp = AUD["imputation"][col]
        value = fmt(imp["value"], 4) if isinstance(imp["value"], float) else imp["value"]
        missing_rows.append([col, count, pct(count / 5, 1), imp["method"], value])
story += titled_table("Tabel 3.4 Nilai kosong dan imputasi", ["Kolom", "Kosong", "Persentase", "Metode", "Nilai imputasi"],
                      missing_rows, [5.2*cm, 2*cm, 2.5*cm, 2.5*cm, 4.3*cm])

clean_rows = [
    ["Pemeriksaan dimensi", "500 baris × 25 kolom"],
    ["Preview dan tipe data", "5 baris pertama, dtype, dan ringkasan statistik diperiksa"],
    ["Duplikat persis", "0; tidak ada baris yang dihapus"],
    ["Duplikat student_id", "0"],
    ["Kolom seluruhnya kosong", "0; tidak ada kolom yang di-drop"],
    ["Standardisasi teks", "Spasi tepi dihapus; label gender diseragamkan"],
    ["Imputasi numerik", "42 sel pada 4 kolom diisi mean kolom"],
    ["Imputasi kategorik", "9 sel device_free_before_bed diisi modus No"],
    ["Nilai 0", "Dipertahankan sebagai nilai valid"],
    ["Hasil akhir", "500 baris × 25 kolom; 0 nilai kosong"],
]
story += titled_table("Tabel 3.5 Ringkasan cleansing", ["Tahap", "Hasil/keputusan"], clean_rows,
                      [5*cm, 11.5*cm], align_center_from=None)

retention = []
reason_map = {
    "student_id": "Dipertahankan sebagai identifier dan pemeriksa duplikat; tidak dianalisis sebagai prediktor.",
    "chronotype": "Dipertahankan; strata sampling dan variabel utama ANOVA/Chi-Square.",
    "avg_sleep_hours_weekday": "Dipertahankan; variabel utama uji rataan, proporsi, dan regresi.",
    "daily_screen_time_hours": "Dipertahankan; prediktor regresi dan fokus EDA.",
    "sleep_quality_score": "Dipertahankan; dibentuk kategori untuk Chi-Square.",
    "weekly_study_hours": "Dipertahankan; prediktor regresi.",
    "cgpa": "Dipertahankan; variabel respons akademik.",
}
for row in dictionary:
    var = row[0]
    reason = reason_map.get(var, "Dipertahankan; tidak seluruhnya kosong dan relevan untuk deskripsi/EDA konteks mahasiswa.")
    retention.append([var, "Dipertahankan", reason])
story += titled_table("Tabel 3.6 Keputusan per kolom", ["Kolom", "Keputusan", "Alasan"], retention,
                      [4.3*cm, 2.7*cm, 9.5*cm], small=True, align_center_from=None)

story += [h2("3.3 Alur Analisis dan Software"),
          p("Alur analisis adalah: (1) audit dan cleansing data; (2) uji normalitas variabel numerik pada "
            "populasi bersih; (3) EDA untuk memotivasi rumusan masalah; (4) perhitungan Slovin dan stratified "
            "random sampling; (5) statistika deskriptif serta visualisasi sampel; (6) dua uji hipotesis; "
            "(7) ANOVA dan Chi-Square; dan (8) korelasi serta regresi. Taraf signifikansi yang digunakan "
            "adalah α = 0,05."),
          p("Analisis dilakukan dengan Python menggunakan pandas untuk manipulasi data, NumPy dan SciPy untuk "
            "perhitungan statistik, statsmodels untuk regresi dan uji lanjutan, serta Matplotlib untuk grafik. "
            "Seed sampling yang dicatat adalah 20261209 agar sampel dapat direproduksi.")]

# BAB IV
story += [h1("BAB IV HASIL DAN PEMBAHASAN"), h2("4.1 Uji Normalitas Variabel Numerik"),
          p("Uji Shapiro–Wilk dilakukan pada 16 variabel numerik populasi bersih (N = 500). Hipotesis nol "
            "adalah data berdistribusi normal. Hasilnya menunjukkan hanya weekend_sleep_delta_hours yang tidak "
            "menolak H<sub>0</sub> pada α = 0,05. Variabel lain menolak H<sub>0</sub>, tetapi interpretasi perlu "
            "memperhatikan bahwa banyak variabel bersifat diskret, terbatas pada skor 1–10, atau merupakan "
            "hitungan. avg_bedtime_hour juga bersifat siklik: nilai sekitar tengah malam tersebar pada ujung "
            "0 dan 24 sehingga rata-rata serta uji normalitasnya tidak bermakna seperti variabel linear biasa.")]
norm_rows = [[r["label"], fmt(r["mean"], 3), fmt(r["sd"], 3), fmt(r["skewness"], 3),
              fmt(r["kurtosis_excess"], 3), fmt(r["shapiro_w"], 4), pval(r["p_value"]),
              "Normal" if r["normal_at_5pct"] else "Tidak normal"]
             for r in DATA["normality_population"]]
story += titled_table("Tabel 4.1 Hasil uji normalitas Shapiro–Wilk populasi bersih",
                      ["Variabel", "Mean", "SD", "Skewness", "Kurtosis", "W", "p-value", "Keputusan"],
                      norm_rows, [4.6*cm, 1.8*cm, 1.8*cm, 1.8*cm, 1.8*cm, 1.6*cm, 1.8*cm, 2.3*cm], small=True)
story += [p("Durasi tidur weekday memiliki skewness −0,284 dan kurtosis −0,089, sehingga bentuknya relatif "
            "mendekati simetris walaupun Shapiro–Wilk signifikan pada populasi. Pada sampel, Shapiro–Wilk untuk "
            f"variabel ini menghasilkan p = {fmt(rq1['shapiro_p'],3)}, sehingga uji t satu sampel layak digunakan. "
            "CGPA juga hanya sedikit menyimpang dari normal (skewness 0,088). Sebaliknya, screen time sebelum "
            "tidur dan jam belajar mingguan memiliki ekor kanan panjang; karena itu korelasi Spearman dilaporkan "
            "sebagai pembanding Pearson.")]

story += [h2("4.2 Sampling, EDA, Statistika Deskriptif, dan Visualisasi"),
          h3("4.2.1 Bukti EDA dan Dasar Rumusan Masalah"),
          p(f"EDA populasi bersih menunjukkan rata-rata tidur weekday {fmt(DATA['population_key_means']['avg_sleep_hours_weekday'],2)} "
            f"jam, dengan {DATA['population_sleep_below_7']['count']} dari 500 mahasiswa "
            f"({pct(DATA['population_sleep_below_7']['percent'])}) tidur kurang dari 7 jam. Pola menurut chronotype "
            "juga jelas: Early Bird tidur paling lama dan memiliki rata-rata CGPA tertinggi, sedangkan Night Owl "
            "tidur paling singkat, kualitas tidurnya paling rendah, dan rata-rata CGPA-nya paling rendah. Temuan "
            "eksploratif ini memotivasi uji rataan, uji proporsi, ANOVA, dan Chi-Square. Hubungan awal tidur, "
            "screen time, jam belajar, dan CGPA kemudian diuji lebih formal melalui korelasi dan regresi pada sampel.")]
eda_rows = [[r["chronotype"], r["n"], fmt(r["sleep"], 2), fmt(r["quality"], 2),
             fmt(r["screen"], 2), fmt(r["cgpa"], 3)] for r in DATA["eda_population_chronotype"]]
story += titled_table("Tabel 4.2 EDA populasi bersih menurut chronotype",
                      ["Chronotype", "n", "Tidur weekday (jam)", "Kualitas tidur", "Screen time (jam)", "CGPA"],
                      eda_rows, [3.4*cm, 1.5*cm, 3.4*cm, 3*cm, 3*cm, 2.2*cm])
story += figure("07_eda_populasi_chronotype.png",
                "Gambar 4.1 EDA populasi: rata-rata tidur weekday dan CGPA menurut chronotype. "
                "Night Owl berada di bawah garis 7 jam dan memiliki CGPA rata-rata terendah.")
story += [p("Gambar 4.1 memperlihatkan gradasi yang konsisten dari Early Bird ke Night Owl. Namun, EDA "
            "populasi ini hanya digunakan sebagai bukti awal dan dasar perumusan masalah. Keputusan inferensial "
            "pada subbab berikutnya tetap menggunakan sampel hasil Slovin agar alur metodologi sesuai instruksi.")]

story += [h3("4.2.2 Perhitungan Slovin dan Metode Sampling"),
          p("Dengan N = 500 dan e = 0,05, ukuran sampel Slovin adalah:"),
          p("n = 500 / [1 + 500(0,05)<sup>2</sup>] = 500 / 2,25 = 222,222 → <b>223 record</b>", "formula"),
          p("Metode yang dipilih adalah stratified random sampling proporsional berdasarkan chronotype. "
            "Populasi heterogen menurut pola tidur, dan chronotype berkaitan langsung dengan durasi tidur, "
            "kualitas tidur, serta CGPA. Stratifikasi memastikan Early Bird, Intermediate, dan Night Owl terwakili "
            "sesuai proporsi populasi, sedangkan pemilihan di dalam setiap strata dilakukan secara acak. "
            "Alokasi dihitung proporsional dan dibulatkan dengan metode sisa terbesar agar total tepat 223.")]
alloc = DATA["sampling"]["allocation"]
pop_counts = DATA["sampling"]["population_counts"]
exact_alloc = DATA["sampling"]["exact_allocation"]
alloc_rows = [[k, pop_counts[k], pct(pop_counts[k] / 5), fmt(exact_alloc[k], 3), alloc[k]]
              for k in ["Early Bird", "Intermediate", "Night Owl"]]
alloc_rows.append(["Total", 500, "100,0%", "223,000", 223])
story += titled_table("Tabel 4.3 Alokasi stratified random sampling",
                      ["Strata chronotype", "Populasi", "Proporsi", "Alokasi eksak", "Sampel diambil"],
                      alloc_rows, [4.5*cm, 2.5*cm, 2.8*cm, 3.4*cm, 3.3*cm])
story += [p("Sampel disimpan terpisah sebagai sampel_slovin_stratified.csv dan digunakan untuk seluruh "
            "deskripsi serta pengujian berikutnya.")]

story += [h3("4.2.3 Statistika Deskriptif Numerik Sampel")]
desc_rows = []
for r in DATA["descriptive_numeric_sample"]:
    desc_rows.append([r["label"], fmt(r["mean"],2), fmt(r["median"],2), fmt(r["mode"],2),
                      fmt(r["sd"],2), fmt(r["variance"],2), fmt(r["min"],2), fmt(r["q1"],2),
                      fmt(r["q3"],2), fmt(r["max"],2), fmt(r["skewness"],2), fmt(r["kurtosis_excess"],2)])
story += titled_table("Tabel 4.4 Statistika deskriptif variabel numerik sampel (n = 223)",
                      ["Variabel", "Mean", "Median", "Modus", "SD", "Variansi", "Min", "Q1", "Q3", "Maks", "Skew", "Kurt"],
                      desc_rows,
                      [3.3*cm,1.25*cm,1.35*cm,1.25*cm,1.15*cm,1.45*cm,1.1*cm,1.1*cm,1.1*cm,1.2*cm,1.15*cm,1.15*cm],
                      small=True)
story += [p("Rata-rata tidur weekday sampel 6,65 jam dengan median 6,60 jam menunjukkan pemusatan di bawah "
            "ambang 7 jam. Screen time harian rata-rata 5,80 jam, tetapi maksimum 19,50 jam dan skewness 1,00 "
            "menunjukkan adanya ekor kanan. Screen time sebelum tidur lebih mencolok: median 34 menit, maksimum "
            "240 menit, skewness 2,83, dan kurtosis 20,87. Jam belajar mingguan rata-rata 16,43 jam dengan median "
            "16,50 jam, relatif simetris pada sampel. CGPA rata-rata 2,84, median 2,85, dan SD 0,31. Variabel "
            "skor seperti kualitas tidur, energi, dan kesulitan konsentrasi bersifat ordinal terbatas sehingga "
            "mean dan SD dibaca sebagai ringkasan praktis, bukan bukti skala interval sempurna.")]

story += [h3("4.2.4 Statistika Deskriptif Kategorik Sampel")]
cat_rows = []
labels_cat = {"gender":"Gender", "major_category":"Kategori jurusan", "residence_type":"Tempat tinggal",
              "chronotype":"Chronotype", "primary_device":"Perangkat utama",
              "device_free_before_bed":"Bebas perangkat sebelum tidur",
              "has_part_time_job":"Pekerjaan paruh waktu", "semester_type":"Jenis semester"}
for var, rows in DATA["descriptive_categorical_sample"].items():
    for i, r in enumerate(rows):
        cat_rows.append([labels_cat[var] if i == 0 else "", r["category"], r["frequency"], pct(r["percent"])])
story += titled_table("Tabel 4.5 Frekuensi dan persentase variabel kategorik sampel",
                      ["Variabel", "Kategori", "Frekuensi", "Persentase"], cat_rows,
                      [5*cm, 6*cm, 2.7*cm, 2.8*cm], small=True)
story += [p("Sampel relatif seimbang menurut gender dan chronotype sesuai desain stratifikasi. Kelompok "
            "terbesar adalah mahasiswa STEM (35,9%), tinggal di dormitory (36,3%), dan menggunakan smartphone "
            "sebagai perangkat utama (56,5%). Sebanyak 78,0% tidak bebas perangkat sebelum tidur, yang relevan "
            "dengan persona mahasiswa yang mengakhiri hari dengan ponsel atau laptop. Sekitar sepertiga sampel "
            "memiliki pekerjaan paruh waktu.")]

story += [h3("4.2.5 Visualisasi dan Interpretasi")]
story += figure("01_histogram_tidur_cgpa.png",
                "Gambar 4.2 Histogram durasi tidur weekday dan CGPA sampel.")
story += [p("Histogram tidur menunjukkan massa distribusi berada di sekitar 5,5–8 jam dengan rata-rata di "
            "bawah 7 jam. Histogram CGPA relatif menyerupai lonceng dengan pusat sekitar 2,84 dan ekor kanan "
            "menuju nilai di atas 3,5.")]
story += figure("02_boxplot_chronotype.png",
                "Gambar 4.3 Boxplot durasi tidur weekday dan CGPA menurut chronotype.")
story += [p("Boxplot memperlihatkan median tidur Early Bird tertinggi dan Night Owl terendah. Pola yang sama "
            "tampak pada CGPA, meskipun rentang antarkelompok masih tumpang tindih. Titik ekstrem CGPA terutama "
            "terlihat pada sisi atas Early Bird dan Intermediate.")]
story += figure("03_pie_bar_kategorik.png",
                "Gambar 4.4 Pie chart chronotype dan bar chart perangkat utama sampel.")
story += [p("Pie chart menegaskan komposisi strata sampel: Intermediate 40,4%, Early Bird 30,5%, dan Night Owl "
            "29,1%. Bar chart menunjukkan smartphone merupakan perangkat utama mayoritas mahasiswa, diikuti laptop; "
            "tablet jauh lebih sedikit.")]
story += figure("04_line_graph_tahun_studi.png",
                "Gambar 4.5 Line graph rata-rata tidur, screen time, dan CGPA menurut tahun studi.")
story += [p("Line graph bersifat deskriptif karena tahun studi bukan deret waktu observasi berulang. Grafik "
            "membantu melihat perbedaan rata-rata antarkelompok tahun studi, tetapi tidak boleh ditafsirkan "
            "sebagai perubahan longitudinal pada mahasiswa yang sama.")]
story += figure("05_scatter_cgpa.png",
                "Gambar 4.6 Scatter plot durasi tidur, screen time, dan jam belajar terhadap CGPA.")
story += [p("Scatter plot menunjukkan kecenderungan positif yang cukup jelas untuk durasi tidur dan jam belajar "
            "terhadap CGPA. Hubungan screen time harian dengan CGPA tampak negatif lemah dan lebih menyebar, "
            "sehingga perlu diuji sambil mengendalikan variabel lain.")]
story += figure("06_heatmap_korelasi.png",
                "Gambar 4.7 Heatmap korelasi Pearson variabel terpilih pada sampel.", width=15.5*cm)
story += [p("Heatmap menunjukkan korelasi positif terkuat dengan CGPA berasal dari durasi tidur dan jam belajar. "
            "Kualitas tidur juga berkaitan positif dengan durasi tidur. Screen time sebelum tidur berkaitan negatif "
            "dengan kualitas tidur. Warna dan angka pada heatmap adalah korelasi bivariat, bukan pengaruh parsial.")]

# 4.3
story += [h2("4.3 Uji Hipotesis"),
          h3("4.3.1 Rumusan Masalah 1: Uji Rataan Durasi Tidur Weekday"),
          p("<b>Tahap 1 — Hipotesis dan arah uji.</b> H<sub>0</sub>: μ = 7 jam; H<sub>1</sub>: μ &lt; 7 jam. "
            "Uji bersifat satu arah ekor kiri karena pertanyaan menanyakan apakah rata-rata kurang dari 7 jam."),
          p("<b>Tahap 2 — Taraf signifikansi.</b> α = 0,05."),
          p("<b>Tahap 3 — Statistik uji.</b> Perhitungan manual menggunakan uji t satu sampel:"),
          p(f"t = (x̄ − μ<sub>0</sub>) / (s/√n) = ({fmt(rq1['mean'],4)} − 7) / "
            f"({fmt(rq1['sd'],4)}/√223) = <b>{fmt(rq1['t'],4)}</b>", "formula"),
          p(f"<b>Tahap 4 — Nilai kritis dan p-value.</b> Dengan df = 222, nilai kritis ekor kiri adalah "
            f"{fmt(rq1['critical'],4)} dan p-value Python adalah {pval(rq1['p_value'])}. "
            f"Selang kepercayaan 95% dua sisi untuk μ adalah [{fmt(rq1['ci95'][0],3)}; {fmt(rq1['ci95'][1],3)}] jam; "
            f"batas atas kepercayaan satu sisi 95% adalah {fmt(rq1['upper_bound_95'],3)} jam."),
          p("<b>Tahap 5 — Keputusan.</b> Karena t hitung lebih kecil daripada nilai kritis dan p &lt; 0,05, "
            "H<sub>0</sub> ditolak."),
          p(f"<b>Tahap 6 — Kesimpulan kontekstual.</b> Rata-rata durasi tidur weekday mahasiswa secara signifikan "
            f"kurang dari 7 jam. Estimasi sampel {fmt(rq1['mean'],2)} jam dan seluruh selang kepercayaan berada di "
            "bawah 7 jam, konsisten dengan keputusan uji. Bagi persona mahasiswa dengan jadwal kuliah pagi dan "
            "kebiasaan perangkat pada malam hari, kekurangan rata-rata sekitar 21 menit dari ambang 7 jam "
            "menunjukkan kebutuhan intervensi rutinitas tidur yang realistis, bukan sekadar imbauan umum.")]

story += [h3("4.3.2 Rumusan Masalah 2: Uji Proporsi Tidur Kurang dari 7 Jam"),
          p("<b>Tahap 1 — Hipotesis dan arah uji.</b> H<sub>0</sub>: p = 0,50; H<sub>1</sub>: p &gt; 0,50. "
            "Uji bersifat satu arah ekor kanan."),
          p("<b>Tahap 2 — Taraf signifikansi.</b> α = 0,05."),
          p(f"<b>Tahap 3 — Statistik uji.</b> Sebanyak {rq2['success']} dari 223 mahasiswa tidur kurang dari 7 jam, "
            f"sehingga p̂ = {rq2['success']}/223 = {fmt(rq2['phat'],4)}. Perhitungan manual:"),
          p(f"z = (p̂ − p<sub>0</sub>) / √[p<sub>0</sub>(1−p<sub>0</sub>)/n] = "
            f"({fmt(rq2['phat'],4)} − 0,50) / √(0,25/223) = <b>{fmt(rq2['z'],4)}</b>", "formula"),
          p(f"<b>Tahap 4 — Nilai kritis dan p-value.</b> Nilai kritis z adalah {fmt(rq2['critical'],4)} dan "
            f"p-value pendekatan normal adalah {pval(rq2['p_value'])}. Uji binomial eksak sebagai konfirmasi "
            f"menghasilkan p = {pval(rq2['binomial_exact_p'])}. Selang kepercayaan Wilson 95% untuk p adalah "
            f"[{fmt(rq2['ci95_wilson'][0],3)}; {fmt(rq2['ci95_wilson'][1],3)}]."),
          p("<b>Tahap 5 — Keputusan.</b> Karena z hitung melebihi nilai kritis dan p &lt; 0,05, H<sub>0</sub> ditolak."),
          p(f"<b>Tahap 6 — Kesimpulan kontekstual.</b> Proporsi mahasiswa yang tidur weekday kurang dari 7 jam "
            f"secara signifikan lebih dari 50%, dengan estimasi {pct(rq2['phat']*100)}. Seluruh selang Wilson berada "
            "di atas 0,50 sehingga konsisten dengan keputusan. Artinya, tidur kurang dari 7 jam adalah pola "
            "mayoritas pada persona mahasiswa dalam data, bukan hanya dialami kelompok kecil.")]

# 4.4
story += [h2("4.4 ANOVA dan Chi-Square"),
          h3("4.4.1 Rumusan Masalah 3: ANOVA CGPA menurut Chronotype"),
          p("H<sub>0</sub>: rata-rata CGPA Early Bird, Intermediate, dan Night Owl sama. "
            "H<sub>1</sub>: sekurang-kurangnya satu rata-rata berbeda. Uji Levene menghasilkan "
            f"p = {fmt(rq3['levene_p'],3)}, sehingga tidak ada bukti kuat pelanggaran homogenitas variansi. "
            "Shapiro–Wilk pada masing-masing kelompok juga tidak menolak normalitas pada α = 0,05.")]
group_rows = [[k, v["n"], fmt(v["mean"],3), fmt(v["sd"],3), fmt(v["median"],3),
               fmt(v["min"],2), fmt(v["max"],2), fmt(v["shapiro_p"],3)]
              for k, v in rq3["groups"].items()]
story += titled_table("Tabel 4.6 Statistik CGPA menurut chronotype",
                      ["Chronotype", "n", "Mean", "SD", "Median", "Min", "Maks", "p Shapiro"],
                      group_rows, [3.5*cm,1.4*cm,2*cm,2*cm,2*cm,1.8*cm,1.8*cm,2*cm])
anova_rows = [
    ["Antar-chronotype", fmt(rq3["ss_between"],4), rq3["df_between"], fmt(rq3["ms_between"],4),
     fmt(rq3["f"],4), pval(rq3["p_value"])],
    ["Dalam kelompok", fmt(rq3["ss_within"],4), rq3["df_within"], fmt(rq3["ms_within"],4), "—", "—"],
    ["Total", fmt(rq3["ss_total"],4), 222, "—", "—", "—"],
]
story += titled_table("Tabel 4.7 Ringkasan ANOVA satu arah",
                      ["Sumber variasi", "SS", "df", "MS", "F", "p-value"], anova_rows,
                      [4*cm,2.7*cm,1.6*cm,2.7*cm,2.5*cm,3*cm])
story += [p(f"Karena F(2, 220) = {fmt(rq3['f'],3)} dan p {pval(rq3['p_value'])}, H<sub>0</sub> ditolak. "
            f"Eta squared sebesar {fmt(rq3['eta_squared'],3)} menunjukkan sekitar {pct(rq3['eta_squared']*100)} "
            "variansi CGPA sampel berkaitan dengan perbedaan chronotype. Uji lanjut Tukey menunjukkan perbedaan "
            "signifikan terutama antara Early Bird dan Night Owl: rata-rata Night Owl lebih rendah sekitar "
            "0,214 poin CGPA. Perbedaan Early Bird–Intermediate dan Intermediate–Night Owl tidak signifikan "
            "setelah penyesuaian Tukey. Hasil ini tidak berarti chronotype secara langsung menyebabkan CGPA; "
            "durasi dan kualitas tidur dapat menjadi jalur penghubung.")]

story += [h3("4.4.2 Rumusan Masalah 4: Chi-Square Chronotype dan Kualitas Tidur"),
          p("Skor kualitas tidur dikategorikan menjadi Rendah (≤5), Sedang (6–7), dan Tinggi (≥8). "
            "H<sub>0</sub>: chronotype dan kategori kualitas tidur independen. H<sub>1</sub>: keduanya berhubungan. "
            f"Frekuensi harapan minimum adalah {fmt(rq4['min_expected'],2)} dan tidak ada sel dengan harapan "
            "kurang dari 5, sehingga asumsi frekuensi harapan terpenuhi.")]
cont = rq4["contingency"]; exp = rq4["expected"]
chi_rows = []
for group in ["Early Bird", "Intermediate", "Night Owl"]:
    chi_rows.append([group] + [f"{cont[group][cat]} ({fmt(exp[group][cat],1)})"
                               for cat in ["Rendah (<=5)", "Sedang (6-7)", "Tinggi (>=8)"]])
story += titled_table("Tabel 4.8 Tabel kontingensi observasi (harapan)",
                      ["Chronotype", "Rendah (≤5)", "Sedang (6–7)", "Tinggi (≥8)"], chi_rows,
                      [4*cm,4.2*cm,4.2*cm,4.1*cm])
story += [p(f"Statistik Chi-Square adalah χ<sup>2</sup>(4) = {fmt(rq4['chi2'],3)}, melebihi nilai kritis "
            f"{fmt(rq4['critical'],3)}, dengan p {pval(rq4['p_value'])}. H<sub>0</sub> ditolak. Cramér’s V sebesar "
            f"{fmt(rq4['cramers_v'],3)} menunjukkan hubungan berkekuatan sedang. Early Bird paling banyak berada "
            "pada kualitas tidur tinggi (52 dari 68), sedangkan Night Owl paling banyak berada pada kualitas "
            "rendah atau sedang dan hanya 15 dari 65 berada pada kualitas tinggi. Dengan demikian, chronotype "
            "berhubungan nyata dengan kategori kualitas tidur.")]

# 4.5
story += [h2("4.5 Korelasi dan Regresi"),
          h3("4.5.1 Korelasi Bivariat")]
corr = rq5["correlations"]
corr_labels = {"avg_sleep_hours_weekday":"Durasi tidur weekday",
               "daily_screen_time_hours":"Screen time harian",
               "weekly_study_hours":"Jam belajar mingguan"}
corr_rows = [[corr_labels[k], fmt(v["pearson_r"],3), pval(v["pearson_p"]),
              fmt(v["spearman_rho"],3), pval(v["spearman_p"])] for k, v in corr.items()]
story += titled_table("Tabel 4.9 Korelasi prediktor dengan CGPA",
                      ["Prediktor", "Pearson r", "p Pearson", "Spearman ρ", "p Spearman"], corr_rows,
                      [5*cm,2.8*cm,2.8*cm,2.8*cm,3.1*cm])
story += [p("Durasi tidur memiliki korelasi positif sedang dengan CGPA (r = 0,474), jam belajar berkorelasi "
            "positif lemah hingga sedang (r = 0,337), dan screen time harian berkorelasi negatif lemah "
            "(r = −0,137). Korelasi Spearman screen time tidak signifikan, menunjukkan hubungan bivariatnya "
            "tidak konsisten secara monotonik dan mungkin dipengaruhi nilai ekstrem.")]

story += [h3("4.5.2 Regresi Linear Berganda")]
coef_labels = {"const":"Konstanta", "avg_sleep_hours_weekday":"Durasi tidur weekday",
               "daily_screen_time_hours":"Screen time harian", "weekly_study_hours":"Jam belajar mingguan"}
coef_rows = [[coef_labels[r["term"]], fmt(r["coef"],4), fmt(r["se"],4), fmt(r["t"],3),
              pval(r["p_value"]), f"[{fmt(r['ci_lower'],4)}; {fmt(r['ci_upper'],4)}]"]
             for r in rq5["coefficients"]]
story += titled_table("Tabel 4.10 Koefisien regresi CGPA",
                      ["Term", "Koefisien", "SE", "t", "p-value", "CI 95%"], coef_rows,
                      [4.5*cm,2.5*cm,2.2*cm,2*cm,2.3*cm,4*cm])
coefs = {r["term"]: r["coef"] for r in rq5["coefficients"]}
story += [p("Model yang diperoleh adalah:", "body_no"),
          p(f"CGPA = {fmt(coefs['const'],4)} + {fmt(coefs['avg_sleep_hours_weekday'],4)}(Tidur) "
            f"− {fmt(abs(coefs['daily_screen_time_hours']),4)}(Screen Time) + "
            f"{fmt(coefs['weekly_study_hours'],4)}(Jam Belajar)", "formula"),
          p(f"Model signifikan secara simultan, F(3, 219) = {fmt(rq5['f'],3)}, p {pval(rq5['f_p_value'])}. "
            f"R<sup>2</sup> = {fmt(rq5['r_squared'],3)} dan adjusted R<sup>2</sup> = {fmt(rq5['adj_r_squared'],3)}, "
            "sehingga sekitar 35,8% variansi CGPA sampel dijelaskan oleh ketiga prediktor. Setiap tambahan "
            "1 jam tidur weekday berkaitan dengan kenaikan CGPA 0,108 poin setelah screen time dan jam belajar "
            "dikendalikan. Setiap tambahan 1 jam belajar mingguan berkaitan dengan kenaikan CGPA 0,017 poin. "
            "Koefisien screen time negatif kecil tetapi tidak signifikan (p = 0,404), sehingga data sampel tidak "
            "memberi bukti cukup adanya pengaruh parsial screen time harian terhadap CGPA dalam model ini."),
          p(f"VIF ketiga prediktor berada di sekitar 1,00–1,07 sehingga tidak ada indikasi multikolinearitas "
            f"serius. Residual tidak menolak normalitas Shapiro–Wilk (p = {fmt(rq5['residual_shapiro_p'],3)}) dan "
            f"uji Breusch–Pagan tidak menunjukkan heteroskedastisitas (p = {fmt(rq5['breusch_pagan_p'],3)}). "
            "Walaupun demikian, koefisien regresi tetap merupakan asosiasi observasional, bukan efek kausal.")]

# BAB V
story += [h1("BAB V KESIMPULAN DAN SARAN"), h2("5.1 Kesimpulan")]
story += bullets([
    f"Rata-rata tidur weekday sampel adalah {fmt(rq1['mean'],2)} jam dan secara signifikan kurang dari 7 jam.",
    f"Sebanyak {pct(rq2['phat']*100)} sampel tidur kurang dari 7 jam; proporsi tersebut secara signifikan lebih dari 50%.",
    "Rata-rata CGPA berbeda menurut chronotype, dengan perbedaan paling jelas antara Early Bird dan Night Owl.",
    "Chronotype berhubungan dengan kategori kualitas tidur dengan kekuatan hubungan sedang (Cramér’s V = 0,354).",
    "Durasi tidur dan jam belajar berhubungan positif serta signifikan dengan CGPA dalam regresi; screen time harian tidak signifikan setelah kedua variabel tersebut dikendalikan.",
    "Model regresi menjelaskan 35,8% variansi CGPA sampel, sehingga faktor lain di luar model masih berperan besar.",
])
story += [h2("5.2 Keterbatasan"),
          p("Metadata sumber, lisensi, periode, dan kerangka populasi dataset belum tersedia. Imputasi mean dan "
            "modus mempertahankan ukuran data tetapi dapat mengurangi variansi dan tidak memodelkan ketidakpastian "
            "nilai hilang. Beberapa variabel bersifat ordinal atau diskret, jam tidur bersifat siklik, dan terdapat "
            "nilai ekstrem pada screen time. Sampling dilakukan dari 500 record yang tersedia; generalisasi ke "
            "populasi mahasiswa yang lebih luas bergantung pada asal data yang belum diketahui. Desain observasional "
            "juga tidak memungkinkan kesimpulan sebab-akibat."),
          h2("5.3 Saran"),
          p("Tim perlu melengkapi metadata sumber dan lisensi sebelum pengumpulan. Penelitian berikutnya dapat "
            "menggunakan pengukuran tidur yang lebih objektif, mencatat waktu penggunaan perangkat sebelum tidur "
            "secara lebih rinci, serta mempertimbangkan variabel perancu seperti beban SKS, pekerjaan, kesehatan, "
            "dan jadwal kuliah. Intervensi praktis yang dapat diuji adalah konsistensi jam tidur, pengurangan "
            "screen time menjelang tidur, dan perencanaan belajar mingguan, terutama bagi mahasiswa Night Owl "
            "dengan kuliah pagi.")]

# Daftar pustaka
refs = [
    "Atak, S. (2025, February 26). <i>Exploratory data analysis (EDA) vs descriptive analysis</i>. Medium. https://medium.com/@89ataksinem/exploratory-data-analysis-eda-vs-descriptive-analysis-049b92f3f993",
    "Cooksey, R. W. (2020). Descriptive statistics for summarising data. In <i>Illustrating statistical procedures: Finding meaning in quantitative data</i>. Springer. https://pmc.ncbi.nlm.nih.gov/articles/PMC7221239/",
    "Field, A. (2018). <i>Discovering statistics using IBM SPSS Statistics</i> (5th ed.). Sage.",
    "Hair, J. F., Jr., Black, W. C., Babin, B. J., &amp; Anderson, R. E. (2019). <i>Multivariate data analysis</i> (8th ed.). Cengage.",
    "<i>Intro to descriptive statistics and exploratory data analysis (EDA) using Python</i> [Video]. (n.d.). YouTube. https://www.youtube.com/watch?v=dTSE0Y5cPEk",
    "Montgomery, D. C., &amp; Runger, G. C. (2018). <i>Applied statistics and probability for engineers</i> (7th ed.). Wiley.",
    "Santos, M. (2023, May 30). <i>A data scientist’s essential guide to exploratory data analysis</i>. Towards Data Science. https://medium.com/data-science/a-data-scientists-essential-guide-to-exploratory-data-analysis-25637eee0cf6",
    "Shapiro, S. S., &amp; Wilk, M. B. (1965). An analysis of variance test for normality (complete samples). <i>Biometrika, 52</i>(3/4), 591–611. https://doi.org/10.2307/2333709",
    "Tejada, J. J., &amp; Punzalan, J. R. B. (2012). On the misuse of Slovin’s formula. <i>The Philippine Statistician, 61</i>(1), 129–136.",
]
story += [h1("DAFTAR PUSTAKA")] + [p(r, "ref") for r in refs]
story += [p("Catatan sumber data: berkas student_sleep_screen_time_academic_performance.csv diterima dari "
            "pengguna/tim pada 9 Desember 2026. Tautan penyedia, lisensi, dan periode data belum tercantum "
            "sehingga entri sumber data final harus ditambahkan setelah metadata tersebut diverifikasi.")]

# Lampiran
story += [h1("LAMPIRAN"), h2("Lampiran A. Script dan Berkas Reproduksi"),
          p("Paket analisis menyertakan analisis.py untuk cleansing, normalitas, sampling, statistik, pengujian, "
            "dan pembuatan grafik; buat_makalah.py untuk membangun PDF dari hasil_analisis.json; "
            "dataset_hasil_cleansing.csv; sampel_slovin_stratified.csv; folder grafik; dan README.md. "
            "Seed sampling adalah 20261209."),
          h2("Lampiran B. Dataset Hasil Cleansing dan Sampel"),
          p("Dataset hasil cleansing berisi 500 record dan 25 kolom tanpa nilai kosong. Sampel berisi tepat "
            "223 record: Early Bird 68, Intermediate 90, dan Night Owl 65. Kedua berkas disertakan sebagai CSV "
            "terpisah dalam paket ZIP agar dapat diperiksa dan dianalisis ulang."),
          h2("Lampiran C. Tautan Medium dan Repository Git"),
          p("Tautan Medium: [ISI TAUTAN MEDIUM TIM DI SINI]<br/>"
            "Tautan repository Git: [ISI TAUTAN REPOSITORY GIT TIM DI SINI]<br/>"
            "Kedua placeholder tersebut harus diganti dengan tautan aktif sebelum pengumpulan."),
          h2("Lampiran D. Deklarasi Penggunaan AI"),
          p("Penulis menyatakan bahwa kecerdasan buatan digunakan untuk membantu penyusunan kode analisis, "
            "perhitungan statistik, pembuatan grafik, dan perumusan draf makalah. Keputusan mengenai rumusan "
            "masalah, metode sampling, interpretasi hasil, kelengkapan metadata sumber, serta isi akhir makalah "
            "tetap menjadi tanggung jawab penulis/tim dan harus diperiksa sebelum pengumpulan.")]

doc = Doc(str(OUT), pagesize=A4, leftMargin=2*cm, rightMargin=2*cm,
          topMargin=2*cm, bottomMargin=1.8*cm,
          title="EDA Tidur, Screen Time, dan CGPA Mahasiswa",
          author="Tim penulis")
frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="normal")
doc.addPageTemplates([PageTemplate(id="all", frames=[frame], onPage=footer)])
doc.multiBuild(story)
print(f"PDF: {OUT}")
print(f"Abstract words: {len(abstract.split())}")
