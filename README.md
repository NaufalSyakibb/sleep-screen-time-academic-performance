<div align="center">

# EDA Tidur, Screen Time, dan CGPA Mahasiswa

Analisis eksploratif dan inferensial mengenai hubungan pola tidur, screen time, jam belajar, dan performa akademik mahasiswa.

![Python](https://img.shields.io/badge/Python-3.x-3776AB?logo=python&logoColor=white)
![Jupyter](https://img.shields.io/badge/Jupyter-Notebook-F37626?logo=jupyter&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-Data%20Analysis-150458?logo=pandas&logoColor=white)
![Dataset](https://img.shields.io/badge/Dataset-500%20record-2E7D32)
![Sampel](https://img.shields.io/badge/Sampel%20Slovin-223%20record-1565C0)

[Notebook](analisis_tidur_screen_time_cgpa.ipynb) ·
[Dataset Awal](student_sleep_screen_time_academic_performance.csv) ·
[Data Bersih](dataset_hasil_cleansing.csv) ·
[Sampel](sampel_slovin_stratified.csv) ·
[Makalah PDF](docs/makalah-eda-tidur-screen-time-cgpa.pdf) ·
[Makalah Word](docs/makalah-eda-tidur-screen-time-cgpa.docx)

</div>

---

## Ringkasan

Repository ini berisi proses analisis lengkap mulai dari pemeriksaan data, cleansing, uji normalitas, Exploratory Data Analysis (EDA), sampling, statistika deskriptif, visualisasi, uji hipotesis, ANOVA, Chi-Square, korelasi, dan regresi berganda.

| Komponen | Keterangan |
|---|---:|
| Data awal | 500 record × 25 variabel |
| Data setelah cleansing | N = 500 |
| Nilai kosong setelah cleansing | 0 |
| Rumus sampling | Slovin, e = 5% |
| Ukuran sampel | n = 223 |
| Metode sampling | Stratified random sampling berdasarkan chronotype |
| Seed | 20261209 |
| Tingkat signifikansi | α = 0,05 |

## Temuan Utama

- Rata-rata durasi tidur weekday sampel adalah **6,65 jam**, signifikan di bawah 7 jam.
- Sebanyak **60,1%** sampel tidur kurang dari 7 jam pada hari kerja.
- Rata-rata CGPA berbeda signifikan menurut chronotype.
- Chronotype berhubungan signifikan dengan kategori kualitas tidur.
- Durasi tidur dan jam belajar berpengaruh positif signifikan terhadap CGPA.
- Screen time harian tidak signifikan setelah durasi tidur dan jam belajar dikendalikan.
- Model regresi menjelaskan **35,8%** variasi CGPA.

## Visualisasi Utama

### Perbandingan Data Hasil Cleansing dan Sampel

![Perbandingan data hasil cleansing dan sampel Slovin](visualisasi_cleansing_vs_sampel.png)

Distribusi sampel terlihat mirip dengan data hasil cleansing, sehingga sampel cukup representatif terhadap populasi data.

### EDA menurut Chronotype

![EDA menurut chronotype](grafik/07_eda_populasi_chronotype.png)

### Histogram Durasi Tidur dan CGPA

![Histogram durasi tidur dan CGPA](grafik/01_histogram_tidur_cgpa.png)

### Boxplot CGPA menurut Chronotype

![Boxplot CGPA menurut chronotype](grafik/02_boxplot_chronotype.png)

### Scatter Plot terhadap CGPA

![Scatter plot terhadap CGPA](grafik/05_scatter_cgpa.png)

### Heatmap Korelasi

![Heatmap korelasi](grafik/06_heatmap_korelasi.png)

### Uji Rata-Rata dan Proporsi Tidur

![Uji rata-rata dan proporsi tidur](grafik/08_uji_rata_rata_proporsi.png)

Interval kepercayaan 95% rata-rata tidur sampel (6,47–6,84 jam) seluruhnya berada di bawah batas 7 jam, dan 60,1% sampel tidur kurang dari 7 jam.

## Hasil Pengujian

| Rumusan masalah | Metode | Hasil | Kesimpulan |
|---|---|---:|---|
| Apakah rata-rata tidur weekday kurang dari 7 jam? | Uji t satu sampel | t(222) = −3,695; p < 0,001 | Signifikan kurang dari 7 jam |
| Apakah proporsi tidur < 7 jam lebih dari 50%? | Uji z proporsi | z = 3,013; p = 0,001 | Signifikan lebih dari 50% |
| Apakah CGPA berbeda menurut chronotype? | ANOVA satu arah | F(2,220) = 8,640; p < 0,001 | Terdapat perbedaan signifikan |
| Apakah chronotype berhubungan dengan kualitas tidur? | Chi-Square independensi | χ²(4) = 55,888; p < 0,001 | Terdapat hubungan signifikan |
| Bagaimana pengaruh tidur, screen time, dan jam belajar terhadap CGPA? | Regresi berganda | R² = 0,358 | Tidur dan jam belajar signifikan; screen time tidak signifikan |

## Alur Analisis

```mermaid
flowchart LR
    A[Data Awal] --> B[Cleansing]
    B --> C[Uji Normalitas]
    C --> D[EDA]
    D --> E[Sampling Slovin]
    E --> F[Deskriptif dan Visualisasi]
    F --> G[Uji Hipotesis]
    G --> H[ANOVA dan Chi-Square]
    H --> I[Korelasi dan Regresi]
```

## File Data

| File | Isi |
|---|---|
| [`student_sleep_screen_time_academic_performance.csv`](student_sleep_screen_time_academic_performance.csv) | Dataset awal sebelum cleansing |
| [`dataset_hasil_cleansing.csv`](dataset_hasil_cleansing.csv) | Dataset bersih, N = 500 |
| [`sampel_slovin_stratified.csv`](sampel_slovin_stratified.csv) | Sampel stratified, n = 223 |
| [`hasil_analisis.json`](hasil_analisis.json) | Output numerik seluruh analisis |
| [`analisis_tidur_screen_time_cgpa.ipynb`](analisis_tidur_screen_time_cgpa.ipynb) | Notebook analisis interaktif |
| [`analisis.py`](analisis.py) | Script utama analisis |
| [`visualisasi_cleansing_vs_sampel.py`](visualisasi_cleansing_vs_sampel.py) | Script visualisasi perbandingan |
| [`buat_makalah.py`](buat_makalah.py) | Script pembuatan makalah PDF |

## Cara Menjalankan

Instal seluruh library:

```bash
pip install -r requirements.txt
```

Jalankan notebook:

```bash
jupyter notebook analisis_tidur_screen_time_cgpa.ipynb
```

Kemudian pilih **Kernel → Restart & Run All**.

Atau jalankan melalui script Python:

```bash
python analisis.py
python visualisasi_cleansing_vs_sampel.py
python buat_makalah.py
```

## Struktur Repository

```text
.
├── README.md
├── requirements.txt
├── analisis_tidur_screen_time_cgpa.ipynb
├── analisis.py
├── buat_makalah.py
├── visualisasi_cleansing_vs_sampel.py
├── student_sleep_screen_time_academic_performance.csv
├── dataset_hasil_cleansing.csv
├── sampel_slovin_stratified.csv
├── hasil_analisis.json
├── visualisasi_cleansing_vs_sampel.png
├── grafik/
│   ├── 01_histogram_tidur_cgpa.png
│   ├── 02_boxplot_chronotype.png
│   ├── 03_pie_bar_kategorik.png
│   ├── 04_line_graph_tahun_studi.png
│   ├── 05_scatter_cgpa.png
│   ├── 06_heatmap_korelasi.png
│   ├── 07_eda_populasi_chronotype.png
│   └── 08_uji_rata_rata_proporsi.png
└── docs/
    ├── makalah-eda-tidur-screen-time-cgpa.pdf
    └── makalah-eda-tidur-screen-time-cgpa.docx
```

## Catatan Data

Dataset berasal dari Kaggle, [Student Sleep, Screen Time & Academic Performance](https://www.kaggle.com/datasets/aamir28/student-sleep-screen-time-and-academic-performance) oleh Muhammad Aamir, berlisensi CC0 Public Domain. Data bersifat sintetis dan dibangkitkan secara programatis, bukan data mahasiswa nyata, sehingga tidak ada periode pengumpulan lapangan dan hasil analisis tidak untuk digeneralisasikan ke populasi mahasiswa sebenarnya.

Hasil korelasi dan regresi menunjukkan hubungan statistik, bukan bukti sebab-akibat.

## Kontributor

- [NaufalSyakibb](https://github.com/NaufalSyakibb) — analisis utama, notebook, dan makalah
- [fathirsabili-svg](https://github.com/fathirsabili-svg) — EDA deskriptif, uji rata-rata dan proporsi tidur, grafik uji
