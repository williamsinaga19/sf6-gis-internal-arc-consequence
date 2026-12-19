# Pemodelan Konsekuensi Pelepasan Gas Beracun (HF, SO₂, SOF₂) dan Risiko Asfiksia Akibat *Internal Arc* pada GIS SF₆ 150 kV

**Jalankan di Google Colab** (klik badge, lalu *Runtime → Run all*):

| Notebook | Isi | Buka |
| --- | --- | --- |
| `01_model_utama` | Model utama: skenario, Monte Carlo, hasil risiko HF dan SO₂ (sekitar 1-3 menit) | [![Open In Colab: model utama](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/williamsinaga19/sf6-gis-internal-arc-consequence/blob/main/notebooks/01_model_utama.ipynb) |
| `02_verifikasi_validasi` | Pemeriksaan model: verifikasi numerik, perbandingan dengan data uji dan literatur (sekitar 2-3 menit) | [![Open In Colab: verifikasi dan validasi](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/williamsinaga19/sf6-gis-internal-arc-consequence/blob/main/notebooks/02_verifikasi_validasi.ipynb) |

* **Penulis:** William Ishak Sinaga (NPM: 2506564323)
* **Program Studi:** Magister Teknik Kimia, Konsentrasi Manajemen Keselamatan Proses, Universitas Indonesia
* **Mata Kuliah:** Analisis Data Keselamatan Proses (Tugas Akhir / UAS)
* **Versi:** 3.4.0 (lihat [CHANGELOG](CHANGELOG.md))

---

Model *first-principles* (termodinamika, kinetika hidrolisis, neraca massa dinamis, toksikologi *probit*) yang digabung dengan simulasi Monte Carlo
untuk memperkirakan konsekuensi *internal arc* dan *burn-through* pada GIS SF₆ 150 kV di dalam ruangan. Bisa dijalankan di **Google Colab** hanya dengan
`numpy`, `scipy`, `pandas`, dan `matplotlib`, tanpa data eksternal.

![Skema skenario yang dimodelkan](docs/skenario.png)

*Skema skenario: internal arc di kompartemen GIS, gas lepas lewat bursting disc ke zona bawah ruangan tertutup, dan HF serta SO₂ dihitung terhadap waktu di zona bawah.
Gambar dibuat oleh `docs/make_skenario.py` dari nilai di `config.py`. Tidak berskala, dan semua nilainya input tipikal dari literatur, bukan data lokasi tertentu.
Tinggi zona bawah (25 % volume) adalah asumsi, dan posisi atau tinggi pelepasan di kompartemen tidak dimodelkan: semua gas dianggap masuk ke zona bawah, tempat orang berada.*

> **Status model.** Persamaannya sudah diverifikasi (solusi analitik, neraca elemen, uji batas; 9 cek bawaan dan 71 tes `pytest` di `tests/`), dan konstanta *probit* cocok dengan sumbernya.
> Konsentrasi gas di ruangan belum divalidasi terhadap pengukuran, karena data *internal arc* dengan pengukuran gas tidak ditemukan di literatur. Perbandingan sebagian dengan uji Gorenc dkk. (2018)
> dan literatur lain ada di bagian 5. Hasilnya adalah estimasi untuk membandingkan skenario, bukan prediksi angka yang pasti.

## 1. Cara Menjalankan

**Google Colab (disarankan).** Klik badge di atas, lalu pilih *Runtime → Run all*. Sel pertama meng-*clone* repositori ini (harus publik) dan menambahkan `src/` ke jalur impor.
Notebook 01 butuh sekitar 1-3 menit (Monte Carlo 1.000 iterasi, *seed* 42) dan notebook 02 sekitar 2-3 menit. Cabang atau tag yang di-*clone* diatur oleh `REPO_REF` di sel pertama
(pakai tag `v3.4.0` kalau mau mengulang hasil yang dibekukan). Versi 3.3.2 sudah dijalankan di Colab dan angkanya sama dengan hasil lokal. Versi 3.4.0 diuji lokal
(Python 3.13.18, numpy 2.5.3, scipy 1.18.1, pandas 3.0.5).

**Lokal.**

```bash
pip install -r requirements-dev.txt
pytest -q                       # semua tes (sekitar 1 menit); tambahkan -m "not slow" untuk melewati Monte Carlo N=1000
python validation/run_all.py    # menjalankan kasus validasi, menulis validation/results/ dan VALIDATION_REPORT.md
```

Input skenario ada di `src/sf6gis/config.py` (`DEFAULT_CONFIG`, dengan komentar sumber di tiap nilai). Di notebook, cukup ubah salinan `CONFIG`.

## 2. Struktur Repositori

| Jalur | Isi |
| --- | --- |
| `src/sf6gis/` | kode model: `config.py` (input), `engine.py` (blowdown + 6 ODE), `toxicology.py` (probit), `montecarlo.py`, `analysis.py`, `checks.py` (verifikasi), `pressure.py` (rumus tekanan, hanya untuk validasi) |
| `notebooks/01_model_utama.ipynb` | analisis lengkap: skenario, Monte Carlo, sensitivitas, ringkasan verifikasi dan validasi |
| `notebooks/02_verifikasi_validasi.ipynb` | verifikasi, perbandingan dengan data uji Gorenc dkk. (2018), dan pemeriksaan terhadap literatur |
| `notebooks/legacy/` | notebook mandiri v3.0 yang tidak diubah (cadangan kalau `git clone` tidak bisa dipakai) |
| `tests/` | `pytest`: verifikasi numerik, regresi terhadap v1 dan v3, Monte Carlo, kasus validasi, struktur notebook |
| `validation/` | `data/` (CSV dengan kolom sumber dan halaman), `criteria.json`, `metrics.py`, `cases/`, `run_all.py`, `results/`, `VALIDATION_REPORT.md`, `fds/` (input dan skrip benchmark FDS), `data/fds/` (keluaran FDS yang dipakai V11) |
| `docs/skenario.png` | skema skenario yang dimodelkan (dibuat oleh `docs/make_skenario.py`) |
| `docs/literatur.md` | catatan per sumber (nilai, halaman, dan seberapa dalam sumber dibaca) |
| `results/` | hasil acuan v3.4.0 (CSV ringkas dan gambar) |

## 3. Perubahan Penting

1. **Perbaikan satuan *probit* HF (v3).** Tabel 15 Bevi memberi `A = −8,62` untuk C dalam ppmv dan `A = −8,4` untuk mg/m³, sedangkan v1 memakai −8,62 dengan mg/m³.
   Konstanta CCPS `A = −25,87` juga berbasis ppm. Fisika (ODE, blowdown, Monte Carlo) tidak berubah, hanya bagian toksikologi.
2. **Pembanding *probit*:** RIVM (2018, *interim*) dan turunan AEGL (n = 2). SO₂ memakai *probit* Bevi.
3. ***Screening*** SOF₂ dan S₂F₁₀, serta jumlah produk dekomposisi terhadap kriteria IEEE C37.122.3-2024.
4. **v3.1-3.2:** struktur paket, tes otomatis, kasus validasi Gorenc dkk., dan kurva tekanan Fig. 7 yang didigitalisasi. Hasil model utama tidak berubah.
5. **v3.3:** dasar literatur untuk input tipikal (rentang U_arc switchgear MV, yield SOF₂, verifikasi model ruangan, perbandingan dengan Sun dkk. 2024). Hasil model utama tidak berubah.
6. **v3.4:** pemeriksaan konstanta hidrolisis (V10), metrik untuk data ruangan di masa depan (`validation/metrics.py`), pencarian literatur untuk data konsentrasi ruangan, perbandingan model ruangan dengan CFD (V11, FDS), dan seluruh teks ditulis ulang. Hasil model utama tidak berubah.

## 4. Hasil Utama (tidak berubah sejak v3.0)

Konsentrasi letal HF menurut tiap model *probit* (ppm):

| Model HF | LC1 30 mnt (ppm) | LC1 60 mnt (ppm) | LC50 60 mnt (ppm) |
| --- | --- | --- | --- |
| HF_BEVI | 192,80 | 121,50 | 572,70 |
| HF_RIVM2018 | 152,00 | 80,50 | 258,30 |
| HF_CCPS | 165,50 | 82,80 | 165,60 |
| HF_AEGL_N2 | 62,20 | 44,00 | 342,00 |
| HF_BEVI_V1 | 235,10 | 148,10 | 698,50 |
| HF_CCPS_V1 | 201,90 | 100,90 | 202,00 |

Baris `*_V1` memakai konstanta yang sama dengan satuan yang salah, dan hanya untuk perbandingan. Pilihan model *probit* menggeser LC50 sampai beberapa kali lipat.

Skenario deterministik:

| Skenario | E_arc (MJ) | Peak HF (ppm) | Peak SO2 (ppm) | Peak SOF2 (ppm) | Pf 30m BEVI (%) | Pf 30m RIVM2018 (%) | Pf 30m CCPS (%) | Pf 30m AEGL-n2 (%) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S1: Proteksi Normal (50 ms) | 1,00 | 17,10 | 0 | 17,10 | 0 | 0 | 0 | 0 |
| S2: Burn-Through (300 ms, k2 fasa gas) | 6,00 | 102,60 | 0,20 | 102,60 | 0 | 0 | 0 | 0,43 |
| S3: Burn-Through (300 ms, k2 tinggi*) | 6,00 | 294,30 | 96,70 | 59,40 | 0,14 | 0,16 | 0,01 | 7,61 |
| S4: Burn-Through (300 ms, k2 tinggi*, exhaust gagal) | 6,00 | 308,30 | 102,70 | 59,60 | 4,44 | 15,25 | 33,48 | 28,48 |

\* k₂ tinggi = 4,0×10⁻²⁰ cm³/s adalah asumsi sensitivitas tanpa sumber. Nilai terukur di fasa gas sekitar 1,2×10⁻²³ cm³/s (Van Brunt dan Sauers 1986), jadi di skenario dasar HF hampir seluruhnya berasal dari hidrolisis SF₄. S3 dan S4 dibaca sebagai "kalau hidrolisis di permukaan cepat".

Monte Carlo (N = 1000, *seed* 42): Peak HF mencapai IDLH NIOSH (30 ppm) pada **72,5 %** iterasi, AEGL-2 10 menit (95 ppm) pada **16,2 %**, dan AEGL-3 10 menit (170 ppm) pada **2,9 %**.
Probabilitas fatalitas ≥ 1 % saat evakuasi: Bevi **0,2 %**, RIVM 2018 **0,2 %**, CCPS **0,1 %**, turunan AEGL n=2 **7,6 %**.
Angka ini memakai U_arc = 500 V (batas atas rentang literatur), jadi kecenderungannya ke sisi aman. Hasil dengan U_arc 250-500 V ada di bagian 5.

| Kejadian | Jumlah | P (%) | CI95 bawah (%) | CI95 atas (%) |
| --- | --- | --- | --- | --- |
| Peak HF >= IDLH | 725 | 72,50 | 69,65 | 75,18 |
| TWA10 HF >= AEGL-2 10m | 107 | 10,70 | 8,93 | 12,77 |
| Pf evakuasi Bevi >= 1% | 2 | 0,20 | 0,06 | 0,73 |
| Pf evakuasi RIVM 2018 >= 1% | 2 | 0,20 | 0,06 | 0,73 |
| Pf evakuasi CCPS >= 1% | 1 | 0,10 | 0,02 | 0,56 |
| Pf evakuasi AEGL n=2 >= 1% | 76 | 7,60 | 6,12 | 9,41 |

## 5. Verifikasi dan Validasi

Data uji utamanya adalah empat uji 40 kA pada kompartemen 0,3 m³ (Tabel IV Gorenc dkk., 2018). Makalah itu tidak memuat pengukuran HF, SO₂, SOF₂, atau konsentrasi di ruangan,
jadi hanya energi busur, tekanan, dan parameter pelepasan yang bisa diperiksa. Input lain (tegangan busur, yield, konstanta hidrolisis) dicek ke literatur.
Rincian, tabel, dan batasannya ada di [`validation/VALIDATION_REPORT.md`](validation/VALIDATION_REPORT.md).

| Submodel | Hasil | Status |
| --- | --- | --- |
| Energi busur (U_arc 500 V) | rasio E model/uji 2.51-5.07; U efektif uji 99-199 V (sumber uji ~600 V) | GAGAL (model konservatif) |
| Kenaikan tekanan (rumus ruang tertutup) | kp tersirat uji 1-2: 0.82, 2.05 vs kp makalah 0.90, 2.35; uji 3-4 hanya batas bawah | Kalibrasi saja, bukan validasi |
| Kurva tekanan terukur (Fig. 7, digitalisasi) | puncak cocok Tabel IV (maks selisih 0.029 MPa); kp jendela antar uji Cu 0.76 dan 0.60 (selisih 23 %); Al 1.57 dan 0.85 (selisih 60 %) | kp konsisten untuk sebagian material (kalibrasi, bukan validasi gas) |
| Parameter pelepasan (d, Cd, jeda disc) | Peak HF berubah maks 0.1 % pada varian parameter | Tidak sensitif (Peak HF berubah < 10 %) |
| Inventori produk dekomposisi | G*E vs kriteria IEEE hanya ilustratif | Belum ada data produk (hanya ilustrasi) |
| Tegangan busur: baseline vs literatur MV | U_arc baseline 500 V; rentang MV 250-500 V | Dalam rentang MV (batas atas, konservatif); di atas U efektif GIS Gorenc |
| Yield dekomposisi G | G 600 nmol/J; SOF2 literatur 90-650 nmol/J | Dalam rentang literatur; di atas median (konservatif); orde besaran cocok dengan uji Baker |
| Model ruangan vs solusi analitik | galat kesetimbangan massa 1.7e-16; galat peluruhan maks 7.5e-08 | Verifikasi numerik OK (bukan validasi) |
| Model ruangan vs Sun dkk. 2024 | rasio model/teramati V=250 m3: 2.0-2.1; V=15,8 m3: 5.6e-09-7.3e-07 | Masuk akal hanya jika V = 250 m3 (volume di makalah tidak konsisten); bukan validasi |
| Konstanta hidrolisis k1, k2 | k1 2.0e-19 (t1/2 4.6 s); k2 1.2e-23 (t1/2 21 jam); k2 tinggi 4.0e-20 tanpa sumber; selisih peluruhan numerik maks 1.6e-07 | k1 dan k2 dasar sesuai literatur; k2 tinggi tanpa sumber (hanya asumsi sensitivitas) |
| Model ruangan vs FDS (gas pasif SF6) | puncak zona bawah model/FDS 1.05 dan 1.01; FB -0.71 dan +1.12; NMSE 0.65 dan 2.06; eps setara 2.90 dan 0.14 | Tidak cocok untuk laju pembersihan ruangan pada low dan high (FB -0.71 dan +1.12); puncak zona bawah cocok; antar-model, bukan validasi |
| Konsentrasi HF/SO2/SOF2 di ruangan | - | Belum divalidasi |

* **Energi busur dan U_arc:** dengan U = 500 V, energi model 2,5-5,1 kali energi uji pada arus dan durasi yang sama, sedangkan tegangan efektif uji 99-199 V (sumber uji sekitar 600 V). Status GAGAL karena di atas faktor 2.
  Tapi 500 V adalah batas atas rentang 250-500 V dari uji switchgear MV (Bjørtuft dkk. 2005; Dullni dkk., ABB Review Special Report MV), jadi baseline dipertahankan sebagai skenario konservatif, dan rentang 250-500 V dilaporkan sebagai analisis sensitivitas.
  Tidak ada sumber GIS 150 kV yang menetapkan nilai pastinya.
* **Yield G:** G = 600 nmol/J ada di dalam rentang SOF₂ literatur 90-650 nmol/J (Chu 1986 dan kutipannya) dan di atas mediannya. Satu uji Baker (hanya abstrak) cocok dalam orde besar.
* **Hidrolisis (V10):** k₁ dan k₂ dasar sesuai literatur. Dengan nilai itu, waktu paruh SF₄ di ruangan sekitar 5 detik dan SOF₂ di fasa gas sekitar 21 jam, sehingga HF di skenario dasar hampir seluruhnya dari SF₄.
  k₂ tinggi yang dipakai di S3, S4, dan ekor atas Monte Carlo tidak punya sumber. Pembagian awal SF₄ dan SOF₂ (`alpha_sf4` = 0,5) juga asumsi.
* **Model ruangan:** ODE cocok dengan solusi *well-mixed* (verifikasi numerik). Terhadap Sun dkk. (2024), hasilnya masuk akal hanya bila volume ruang 250 m³ (makalah itu juga menyebut 15,8 m³). Ini cek orde besar, bukan validasi.
  Pencarian literatur tidak menemukan deret waktu HF, SO₂, atau SOF₂ terukur di ruangan setelah *internal arc* SF₆. Bukti pendukung yang ada (Yang dkk. 2021 di bejana tertutup, validasi model *well-mixed* oleh Arnold dkk. 2017 dan Taylor dkk. 2004) tidak langsung dan dibahas di laporan validasi.
* **Model ruangan vs FDS (V11):** pada simulasi CFD gas pasif SF₆ di ruangan yang sama, puncak zona bawah cocok (selisih 5 % dan 1 %), tetapi laju pembersihannya tidak: FB −0,71 dengan exhaust dekat lantai dan +1,12 dengan exhaust di langit-langit. Faktor efektivitas ventilasi yang cocok dengan FDS berbeda sekitar 20 kali (≈ 2,9 dan ≈ 0,14).
  Dua posisi exhaust itu dipilih sebagai dua kasus ekstrem, bukan data ruangan tertentu. Ini perbandingan antar-model pada dua konfigurasi hipotetis, bukan validasi; model tidak diubah. Artinya konsentrasi ruangan sebaiknya dibaca bersama asumsi ventilasinya.
* **Pengaruh pilihan U_arc:** dengan U_arc segitiga (250, 350, 500) V, probabilitas Peak HF ≥ 30 ppm turun dari 72,5 % menjadi 56,8 %,
  dan probabilitas fatalitas ≥ 1 % (turunan AEGL n=2) dari 7,6 % menjadi 3,4 %. U_arc termasuk asumsi paling berpengaruh dan harus disebut di setiap hasil.
* **Kurva tekanan Fig. 7 (didigitalisasi, `validation/tools/digitize_fig7.py`):** puncaknya cocok dengan ΔP Tabel IV dalam 0.029 MPa. Pada uji dengan *disc* tertutup, tekanan masih naik
  0.03 dan 0.08 MPa setelah busur padam. kp dari jendela tertutup (daya busur dianggap konstan) berbeda 23 % antar uji Cu
  (0.76 dan 0.60) dan 60 % antar uji Al (1.57 dan 0.85), jadi untuk Al kp tidak bisa dipindahkan antar jenis gangguan tanpa profil daya busur. Ini hanya soal tekanan.
* **Parameter pelepasan:** diameter lubang, Cd, dan jeda *disc* mengubah Peak HF paling banyak 0,1 %. Pengosongan kompartemen berlangsung dalam detik, sedangkan puncak HF di ruangan dalam menit.

| Kejadian | U_arc 500 V (utama) | U_arc segitiga (250, 350, 500) V |
| --- | --- | --- |
| Peak HF >= IDLH 30 ppm | 72,50 | 56,80 |
| Peak HF >= AEGL-2 10 mnt 95 ppm | 16,20 | 7,40 |
| Peak HF >= AEGL-3 10 mnt 170 ppm | 2,90 | 1,10 |
| Pf evakuasi Bevi >= 1 % | 0,20 | 0 |
| Pf evakuasi CCPS >= 1 % | 0,10 | 0 |
| Pf evakuasi AEGL n=2 >= 1 % | 7,60 | 3,40 |
| Peak HF rata-rata (ppm) | 59,89 | 43,71 |
| Peak HF P95 (ppm) | 149,72 | 109,75 |

Tidak ada submodel yang berstatus tervalidasi. Kalibrasi parameter ke data yang sama tidak dihitung sebagai validasi.

## 6. Batasan Model

Daftar lengkap ada di bagian 11 notebook 01. Yang terpenting: (1) belum ada validasi terhadap pengukuran gas di ruangan; (2) massa SF₆, tekanan, diameter lubang, dan yield G adalah asumsi skenario,
dan U_arc = 500 V di atas energi uji; (3) k₂ tinggi adalah batas atas sensitivitas tanpa sumber; (4) HF tanpa kehilangan ke permukaan, jadi cenderung ditaksir tinggi;
(5) perbedaan model *probit* HF mengubah probabilitas fatalitas beberapa kali lipat; (6) SOF₂ dan S₂F₁₀ hanya *screening*.

## 7. Pustaka

Tanda † berarti sumber hanya dibaca lewat abstrak, ringkasan, atau cuplikan, bukan teks lengkapnya. Rinciannya ada di [`docs/literatur.md`](docs/literatur.md).

* **Arnold, S. F., Shao, Y., & Ramachandran, G. (2017).** Evaluating well-mixed room and near-field-far-field model performance under highly controlled conditions. *J. Occup. Environ. Hyg.*, 14, 427-437. https://doi.org/10.1080/15459624.2017.1285492 †
* **Baker dkk.** *Study of arc by-products in gas-insulated equipment. Final report.* EPRI EL-1646 (OSTI 6706742; tahun tidak tertera di catatan OSTI). †
* **Bevi (2009).** *Reference Manual Bevi Risk Assessments*, versi 3.1. RIVM, Belanda. (Tabel 15: konstanta *probit* HF dan SO₂.)
* **Bjørtuft, T. R., Granhaug, O., Hagen, S. T. dkk. (2005).** Internal arc fault testing of gas insulated metal enclosed MV switchgear. *CIRED 2005, 18th Int. Conf. on Electricity Distribution.* https://doi.org/10.1049/cp:20050947
* **CCPS (2000).** *Guidelines for Chemical Process Quantitative Risk Analysis*, 2nd ed. AIChE. (Konstanta *probit* SO₂ dari CCPS 1989 diambil lewat James, 2014.)
* **Chamway, Grieg, & Spring.** Halon replacement decomposition product studies. *Halon Options Technical Working Conference (HOTWC.96)*, hlm. 307-318. †
* **Cho, Y. S., Hong, T. Y., Youn, Y. W. dkk. (2020).** Study on the correlation between partial discharge energy and SF₆ decomposition gas generation. *Energies*, 13(18), 4655. https://doi.org/10.3390/en13184655
* **Chu, F. Y. (1986).** SF₆ decomposition in gas-insulated equipment. *IEEE Trans. Electr. Insul.*, EI-21(5), 693-725. https://doi.org/10.1109/tei.1986.348921 (Data Boudene, Hirooka, Kulseta, dan Sauers dikutip lewat makalah ini.)
* **CIBSE Journal.** Artikel majalah dagang tentang faktor pencampuran ventilasi (judul tidak dicatat; bukan makalah *peer-reviewed*). †
* **Dervos, C. T., & Vassiliou, P. (2000).** Sulfur hexafluoride (SF₆): global environmental effects and toxic byproduct formation. *J. Air & Waste Manage. Assoc.*, 50(1), 137-141. https://doi.org/10.1080/10473289.2000.10463996
* **Dullni, Wojcik, & Bleszynski.** Feeling the pressure. *ABB Review Special Report: Medium-voltage products*, hlm. 17-21 (tanpa DOI; tahun tidak tercetak di halaman yang dibaca).
* **EPA.** *Hydrogen Fluoride Study: Report to Congress*, Sec. 112(n)(6) Clean Air Act, laporan akhir (Exhibit V-4: perbandingan *probit* HF, termasuk Perry & Articola, 1980).
* **Fermilab.** *FESHM Chapter 4240: Oxygen Deficiency Hazards (ODH)*, 2018, Appendix A.
* **Gorenc, D., Flegar, K., Lončar, I., & Plavec, E. (2018).** Simulation and measurement of pressure rise in GIS 145 kV due to internal arcing. *Journal of Energy*, 67(3), 14-19. https://doi.org/10.37798/201867369
* **IEEE Std C37.122.3-2024.** *IEEE Guide for Sulfur Hexafluoride (SF₆) Gas Handling for High-Voltage (over 1000 Vac) Equipment*.
* **James, M. (2014).** Simplified methods of using probit analysis in consequence analysis. *Process Safety Progress*, 34(1), 58-63. https://doi.org/10.1002/prs.11686
* **Li, Z., Chen, S., Gong, S., Feng, B., & Zhou, Z. (2016).** Theoretical study on gas decomposition mechanism of SF₆ by quantum chemical calculation. *Comput. Theor. Chem.*, 1088, 24-31. https://doi.org/10.1016/j.comptc.2016.04.026
* **NRC (2004).** *AEGLs for Selected Airborne Chemicals, Vol. 4: Hydrogen Fluoride*. National Academies Press.
* **NRC (2010).** *AEGLs for Selected Airborne Chemicals, Vol. 8: Sulfur Dioxide*. National Academies Press.
* **Perry, W. W., & Articola, W. P. (1980).** Konstanta *probit* HF; dikutip lewat laporan EPA dan CCPS, sumber aslinya tidak dibaca. †
* **RIVM (2018).** *Hydrogen fluoride: interim probit function for QRA* (dokumen 20180719).
* **Sun dkk. (2024).** Study on the fan layout method of SF₆ leakage in confined space. *Lecture Notes in Electrical Engineering*, 1102, 377-384. https://doi.org/10.1007/978-981-99-7405-4_39
* **Taylor, J. R., O'Shaughnessy, P. T., & Reynolds, S. J. (2004).** Estimating personal exposures based on mass balance material usage rates: validation of a ventilation model in a spray paint booth. *J. Occup. Environ. Hyg.*, 1(4), 213-221. https://doi.org/10.1080/15459620490432132 †
* **Trench.** Manual trafo tegangan GIS (bursting disc dan titik respons; judul tidak dicatat).
* **Van Brunt, R. J. (1985).** Production rates for oxyfluorides SOF₂, SO₂F₂, and SOF₄ in SF₆ corona discharges. *J. Res. Natl. Bur. Stand.*, 90, 229. https://doi.org/10.6028/jres.090.012 †
* **Van Brunt, R. J., & Sauers, I. (1986).** Gas-phase hydrolysis of SOF₂ and SOF₄. *J. Chem. Phys.*, 85(8), 4377-4380. https://doi.org/10.1063/1.451809 †
* **Yang dkk. (2021).** Decomposition characteristics of SF₆ under arc discharge and the effects of trace H₂O, O₂, and PTFE vapour on its by-products. *Energies*, 14(2), 414. https://doi.org/10.3390/en14020414 †
* **Yang dkk. (2024).** Monitoring and leak diagnostics of sulfur hexafluoride and decomposition gases from power equipment. *Appl. Sci.*, 14, 3844. https://doi.org/10.3390/app14093844
* **Zeng, F., Tang, J., Xie, Y., Zhou, Q., & Zhang, C. (2015).** Experience study of trace water and oxygen impact on SF₆ decomposition characteristics under partial discharge. *J. Electr. Eng. Technol.*, 10(4), 1786-1795. https://doi.org/10.5370/jeet.2015.10.4.1786
* **Zhuang, Y., Hu, X., Tang, B. dkk. (2020).** Effects of SF₆ decomposition components and concentrations on the discharge faults and insulation defects in GIS equipment. *Sci. Rep.*, 10, 15039. https://doi.org/10.1038/s41598-020-72187-0
Catatan per sumber (nilai, halaman, dan seberapa dalam sumber dibaca) ada di [`docs/literatur.md`](docs/literatur.md). Daftar yang sama ada di bagian 12 notebook 01.
Kutip repositori ini dengan [`CITATION.cff`](CITATION.cff).
