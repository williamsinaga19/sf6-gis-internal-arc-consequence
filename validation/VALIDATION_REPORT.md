# Laporan Validasi (dibuat otomatis oleh `validation/run_all.py`)

* Versi paket: `3.4.0` | seed Monte Carlo: 42 | N Monte Carlo: 1000
* Python 3.13.18, numpy 2.5.3, scipy 1.18.1, pandas 3.0.5
* Dibuat (UTC): 2026-12-19 09:55
* Data acuan ada di `validation/data/` (tiap baris menyebut sumber dan halaman). Kriteria ada di `validation/criteria.json`.

> **Baca ini dulu.** Satu-satunya makalah pengukuran GIS yang dipakai di sini (Gorenc dkk., 2018) memuat energi busur, kenaikan tekanan,
> waktu buka *bursting disc*, dan massa erosi elektroda. Tidak ada pengukuran HF, SO₂, SOF₂ atau konsentrasi di ruangan.
> Dari literatur lain ditambahkan rentang tegangan busur (switchgear MV), rentang yield SOF₂, konstanta hidrolisis, verifikasi numerik model ruangan,
> dan satu cek terhadap data tracer (Sun dkk., 2024). Semua masukan simulasi memakai nilai tipikal dari literatur, bukan data GIS 150 kV Kota Pekanbaru.
> Hasilnya: **0 dari 12 submodel berstatus tervalidasi**. Laporan ini mencatat apa yang bisa dan tidak bisa diperiksa,
> termasuk yang tidak lolos. Kalibrasi parameter ke data yang sama tidak dihitung sebagai validasi.

## 1. Matriks validasi

| Submodel | Data acuan | Hasil | Kriteria | Status |
| --- | --- | --- | --- | --- |
| Energi busur (U_arc 500 V) | Gorenc 2018 Tabel IV (4 uji, 40 kA) | rasio E model/uji 2.51-5.07; U efektif uji 99-199 V (sumber uji ~600 V) | rasio dalam faktor 2 | GAGAL (model konservatif) |
| Kenaikan tekanan (rumus ruang tertutup) | Gorenc 2018 Tabel IV + Fig. 7 | kp tersirat uji 1-2: 0.82, 2.05 vs kp makalah 0.90, 2.35; uji 3-4 hanya batas bawah | selisih kp <= 15 % (uji disc tertutup) | Kalibrasi saja, bukan validasi |
| Kurva tekanan terukur (Fig. 7, digitalisasi) | Gorenc 2018 Fig. 7 a-d (4 uji) | puncak cocok Tabel IV (maks selisih 0.029 MPa); kp jendela antar uji Cu 0.76 dan 0.60 (selisih 23 %); Al 1.57 dan 0.85 (selisih 60 %) | digitalisasi dalam 0,05 MPa dari Tabel IV; selisih kp antar uji sama material <= 30 % | kp konsisten untuk sebagian material (kalibrasi, bukan validasi gas) |
| Parameter pelepasan (d, Cd, jeda disc) | Gorenc 2018 (luas disc, Cd 0.7, jeda 0.18-0.65 s) | Peak HF berubah maks 0.1 % pada varian parameter | perubahan Peak HF < 10 % | Tidak sensitif (Peak HF berubah < 10 %) |
| Inventori produk dekomposisi | tidak ada analisis gas di makalah | G*E vs kriteria IEEE hanya ilustratif | - | Belum ada data produk (hanya ilustrasi) |
| Tegangan busur: baseline vs literatur MV | Bjortuft 2005; Dullni (ABB Review, MV, bukan GIS 150 kV) | U_arc baseline 500 V; rentang MV 250-500 V | baseline di dalam rentang literatur | Dalam rentang MV (batas atas, konservatif); di atas U efektif GIS Gorenc |
| Yield dekomposisi G | Chu 1986 dan kutipannya; Baker (EPRI EL-1646) lewat Chu | G 600 nmol/J; SOF2 literatur 90-650 nmol/J | G dalam rentang; cek orde besaran dalam faktor 10 | Dalam rentang literatur; di atas median (konservatif); orde besaran cocok dengan uji Baker |
| Model ruangan vs solusi analitik | pencampuran sempurna (FESHM 4240 App. A) | galat kesetimbangan massa 1.7e-16; galat peluruhan maks 7.5e-08 | galat massa <= 1e-4; galat peluruhan <= 1e-3 | Verifikasi numerik OK (bukan validasi) |
| Model ruangan vs Sun dkk. 2024 | sensor lantai uji kipas/pemulihan SF6 (1 uji, dibaca kasar dari gambar) | rasio model/teramati V=250 m3: 2.0-2.1; V=15,8 m3: 5.6e-09-7.3e-07 | rasio dalam faktor 3 pada t = 30 dan 40 menit | Masuk akal hanya jika V = 250 m3 (volume di makalah tidak konsisten); bukan validasi |
| Konstanta hidrolisis k1, k2 | Sauers (lewat Chu 1986); Van Brunt dan Sauers 1986 | k1 2.0e-19 (t1/2 4.6 s); k2 1.2e-23 (t1/2 21 jam); k2 tinggi 4.0e-20 tanpa sumber; selisih peluruhan numerik maks 1.6e-07 | k1 dalam rentang literatur; k2 dasar dalam rentang terukur; selisih peluruhan <= 1e-3 | k1 dan k2 dasar sesuai literatur; k2 tinggi tanpa sumber (hanya asumsi sensitivitas) |
| Model ruangan vs FDS (gas pasif SF6) | FDS 6.11.1, dua posisi exhaust hipotetis (bukan pengukuran) | puncak zona bawah model/FDS 1.05 dan 1.01; FB -0.71 dan +1.12; NMSE 0.65 dan 2.06; eps setara 2.90 dan 0.14 | |FB| <= 0.25 dan NMSE <= 0.25 (room_data_acceptance) | Tidak cocok untuk laju pembersihan ruangan pada low dan high (FB -0.71 dan +1.12); puncak zona bawah cocok; antar-model, bukan validasi |
| Konsentrasi HF/SO2/SOF2 di ruangan | tidak ada data terukur | - | r >= 0,9; kemiringan 0,75-1,25; NMSE <= 0,25; |FB| <= 0,25 (ASTM D5157), bila ada data | Belum divalidasi |

Catatan tentang kriteria: Kriteria penerimaan ditulis di berkas ini sebelum skrip validasi dijalankan. Pengecualian yang perlu diketahui: (1) rasio energi model/uji sudah terlihat pada eksplorasi awal, sebelum berkas ini dibuat. (2) Kriteria kurva Fig. 7 (curve_*) ditambahkan setelah kurva didigitalisasi dan puncaknya dibaca kasar, tetapi sebelum kp per jendela dihitung dengan kode; curve_kp_spread_max diturunkan dari kp_consistency_rel_tol (dua nilai yang masing-masing berada dalam 15 % dari rata-ratanya bisa berselisih sampai 30 %). (3) Kriteria u_arc_*, yield_*, baker_*, room_* dan sun_* (v3.3.0) ditulis sebelum kode V6-V9 dijalankan, tetapi angka dasar Sun dkk. (konstanta waktu V/Q 30 menit, sekitar 1000 ppm pada menit ke-40) dan rentang yield Chu sudah dibaca lebih dulu; faktor 3 dan 10 adalah pilihan penulis, bukan hasil perhitungan statistik. (4) Kriteria hydrolysis_* (v3.4.0) ditulis sebelum kode V10 dijalankan, tetapi nilai k1 dan k2 di model sudah diketahui saat itu. room_data_acceptance mengikuti ASTM D5157 seperti dikutip Arnold dkk. (2017) dan belum dipakai pada data apa pun. (5) V11 (v3.4.0, perbandingan dengan FDS) memakai nmse_max dan abs_fb_max dari room_data_acceptance tanpa perubahan, tetapi hasil FDS sudah dilihat sebelum kode V11 ditulis; dua posisi exhaust di FDS (dekat lantai, di langit-langit) adalah pilihan penulis dan bukan data ruangan. Perubahan kriteria harus lewat commit tersendiri.

## 2. Energi busur dan tegangan busur (V1)

Model memakai E = U·I·t dengan U = 500 V. Untuk arus dan durasi yang sama dengan tiap uji, energi model
**2.51-5.07 kali** energi uji (kriteria: dalam faktor 2). Tegangan efektif uji
E/(I·t) adalah 99-199 V. Status: **GAGAL (model konservatif)**.

| Uji | Elektroda | Jenis | E uji (MJ) | U efektif uji (V) | U_arc model (V) | E model (MJ) | Rasio E model/uji | Dalam faktor kriteria |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Cu | single-phase | 1.42 | 98.61 | 500.00 | 7.20 | 5.07 | tidak |
| 2 | Al | single-phase | 0.52 | 114.04 | 500.00 | 2.28 | 4.38 | tidak |
| 3 | Cu | three-phase | 2.60 | 154.76 | 500.00 | 8.40 | 3.23 | tidak |
| 4 | Al | three-phase | 2.95 | 199.32 | 500.00 | 7.40 | 2.51 | tidak |

Artinya, baseline 500 V adalah asumsi skenario yang konservatif terhadap data ini, bukan nilai yang didukung data. Makalah menyebut sumber
tegangan uji dibatasi sekitar 600 V (celah awal 3-4 mm) dan menyatakan uji tipe bisa mencapai energi hingga sepuluh kali lebih besar,
jadi 99-199 V bukan batas atas fisik untuk busur gangguan nyata. Pengaruh pilihan U_arc terhadap keluaran dihitung di bagian 6.

## 3. Kenaikan tekanan dan faktor kp (V2)

Rumus ruang tertutup untuk gas ideal, ΔP = (κ−1)·kp·E/V (Gorenc dkk., pers. 2-3), dibalik untuk mencari kp dari ΔP terukur (`src/sf6gis/pressure.py`).
Status: **Kalibrasi saja, bukan validasi**.

| Uji | Elektroda | dP uji (MPa) | P maks abs (MPa) | Disc terbuka setelah busur padam | kp tersirat (rumus tertutup) | kp makalah (Fig. 7) | Selisih relatif | dP rumus dengan kp makalah (MPa) | Dalam toleransi | Catatan |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Cu | 0.35 | 0.95 | ya | 0.82 | 0.90 | -0.09 | 0.38 | ya | puncak mendekati tekanan pecah disc 0.9 MPa: kemungkinan terpotong disc |
| 2 | Al | 0.32 | 0.92 | ya | 2.05 | 2.35 | -0.13 | 0.37 | ya | puncak mendekati tekanan pecah disc 0.9 MPa: kemungkinan terpotong disc |
| 3 | Cu | 0.40 | 1.00 | tidak | 0.51 | 0.90 | -0.43 | 0.70 | tidak | batas bawah: disc terbuka sebelum busur padam |
| 4 | Al | 0.85 | 1.45 | tidak | 0.96 | 2.30 | -0.58 | 2.04 | tidak | batas bawah: disc terbuka sebelum busur padam |

Artinya: untuk uji 1-2, kp yang tersirat berselisih 9 % dan 13 % dari kp
hasil kecocokan makalah, jadi pembacaan Tabel IV dan rumusnya konsisten dengan makalah. Tetapi puncak tekanan uji 1-2 ada di sekitar tekanan pecah *disc*,
dan di uji 3-4 *disc* terbuka sebelum busur padam, sehingga kp tersirat hanya batas bawah. kp adalah parameter hasil kecocokan per uji
(Cu 0.9, Al 2.35); model konsekuensi ini tidak memprediksinya.


## 3a. Kurva tekanan terukur Fig. 7 (digitalisasi)

Kurva P1 terukur dan hasil hitung di Fig. 7 a-d didigitalisasi (`validation/tools/digitize_fig7.py`, data di `validation/data/gorenc2018_fig7_curves.csv`,
pengecekan visual di `validation/results/fig7_digitasi_cek.png`). Ketelitian dasarnya 1 piksel (0,002 s dan 0,002-0,006 MPa). Status: **kp konsisten untuk sebagian material (kalibrasi, bukan validasi gas)**.

| Uji | Elektroda | P awal (MPa abs) | dP puncak digitalisasi (MPa) | dP Tabel IV (MPa) | Selisih (MPa) | Digitalisasi cocok Tabel IV | Jendela tertutup (s) | dP di akhir jendela (MPa) | Kenaikan setelah busur padam (MPa) | kp jendela (daya konstan) | kp makalah (Fig. 7) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Cu | 0.58 | 0.36 | 0.35 | 0.00553 | ya | 0.36 | 0.32 | 0.03 | 0.76 | 0.90 |
| 2 | Al | 0.61 | 0.33 | 0.32 | 0.00744 | ya | 0.11 | 0.25 | 0.08 | 1.57 | 2.35 |
| 3 | Cu | 0.61 | 0.43 | 0.40 | 0.03 | ya | 0.38 | 0.42 | - | 0.60 | 0.90 |
| 4 | Al | 0.61 | 0.85 | 0.85 | -0.00152 | ya | 0.18 | 0.36 | - | 0.85 | 2.30 |

* **Digitalisasi:** puncak P1 dikurangi tekanan awal cocok dengan ΔP di Tabel IV dalam 0.029 MPa (kriteria 0.05 MPa).
* **Tekanan masih naik setelah busur padam** pada uji yang *disc*-nya masih tertutup: +0.03 MPa (uji 1) dan
  +0.08 MPa (uji 2). Jadi ΔP di akhir busur lebih kecil dari ΔP puncak di Tabel IV, dan kp yang dihitung
  dengan rumus ruang tertutup dari ΔP puncak tergantung pada kapan tekanan dibaca.
* **kp per jendela tertutup** (dari awal sampai yang lebih kecil antara durasi busur dan waktu buka *disc*, daya busur dianggap konstan, asumsi kasar): Cu uji 1 dan 3: 0.76 dan 0.60
  (selisih 23 %, kriteria 30 %, lolos);
  Al uji 2 dan 4: 1.57 dan 0.85 (selisih 60 %, tidak lolos).
  kp dari makalah: Cu 0.9 dan 0.9, Al 2.35 dan 2.3.
* **Artinya:** kp dari makalah konsisten antar uji untuk material yang sama (Cu 0.9 dan 0.9; Al 2.35 dan 2.3), dan makalah mencocokkan seluruh kurva dengan model pelepasan ke enklosur.
  Dari jendela tertutup dengan daya konstan, kp Cu (0.76 dan 0.60) lolos kriteria tetapi lebih rendah dari kp makalah,
  dan kp Al (1.57 dan 0.85) tidak lolos. Pada uji 4 tekanan masih naik dari 0.36 MPa saat *disc* terbuka (0,18 s)
  sampai 0.85 MPa di akhir busur, jadi daya busur tidak konstan (atau energi masih masuk ke gas) dan hanya sebagian energi yang masuk ke jendela.
  Data ini tidak cukup untuk memindahkan kp antar jenis gangguan pada Al tanpa profil daya busur terhadap waktu. Ini hanya soal tekanan; model konsekuensi ini tidak memakai kp.

## 4. Inventori produk dekomposisi (V3)

Makalah tidak melaporkan analisis gas. Tabel ini hanya menunjukkan orde besar G·E dibandingkan isi SF₆ kompartemen uji (0,6 MPa, 0,3 m³; sekitar
76.4 mol pada suhu baseline), kriteria IEEE "heavily arced" (1 % mol), dan hipotesis ilustrasi bahwa Al yang tererosi
mengonsumsi SF₆ lewat 2 Al + 3 SF₆ → 2 AlF₃ + 3 SF₄ (stoikiometri disederhanakan; fraksi Al yang bereaksi tidak dilaporkan). Status: **Belum ada data produk (hanya ilustrasi)**.

| Uji | Elektroda | N SF6 kompartemen (mol) | G*E (mol) | G*E / N SF6 (% mol) | Kriteria IEEE heavily arced (% mol) | Al tererosi (mol) | SF6 terpakai oleh Al, fraksi 0.1 (mol) | SF6 terpakai oleh Al, fraksi 1 (mol) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Cu | 76.38 | 0.85 | 1.12 | 1.00 | - | - | - |
| 2 | Al | 76.38 | 0.31 | 0.41 | 1.00 | 1.28 | 0.19 | 1.92 |
| 3 | Cu | 76.38 | 1.56 | 2.04 | 1.00 | - | - | - |
| 4 | Al | 76.38 | 1.77 | 2.32 | 1.00 | 18.74 | 2.81 | 28.10 |

## 5. Parameter pelepasan: diameter lubang, Cd, jeda disc (V4)

Model memakai d = 50 mm dan Cd = 0,61 (asumsi). Makalah memberi luas *disc* 0,009 m² (d setara sekitar 107 mm), Cd hasil kecocokan 0,7, dan waktu buka *disc*
0,18-0,65 s. Varian-varian ini dijalankan sebagai sensitivitas pada skenario S2 dan S4 (bukan kalibrasi). Status: **Tidak sensitif (Peak HF berubah < 10 %)**.

| Skenario | Varian | tau choked (s) | Peak HF (ppm) | Perubahan Peak HF (%) | Pf 30m BEVI (%) | Pf 30m CCPS (%) | Pf 30m AEGL-n2 (%) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| S2 | baseline (d 50 mm, Cd 0.61, tanpa jeda) | 16.65 | 102.63 | 0 | 0.000237 | 1.7e-11 | 0.43 |
| S2 | Cd 0.7 (makalah) | 14.51 | 102.66 | 0.03 | 0.00024 | 1.77e-11 | 0.43 |
| S2 | d 107 mm (luas disc makalah 0.009 m2) | 3.63 | 102.77 | 0.14 | 0.000257 | 2.2e-11 | 0.45 |
| S2 | d 107 mm + Cd 0.7 | 3.17 | 102.77 | 0.14 | 0.000258 | 2.22e-11 | 0.45 |
| S2 | jeda disc 0.18 s (uji tercepat) | 16.65 | 102.63 | -0.000197 | 0.000237 | 1.69e-11 | 0.43 |
| S2 | jeda disc 0.65 s (uji terlambat) | 16.65 | 102.63 | 7.82e-06 | 0.000236 | 1.66e-11 | 0.43 |
| S2 | d 107 mm + Cd 0.7 + jeda 0.65 s | 3.17 | 102.77 | 0.14 | 0.000256 | 2.18e-11 | 0.45 |
| S4 | baseline (d 50 mm, Cd 0.61, tanpa jeda) | 16.65 | 308.25 | 0 | 4.44 | 33.48 | 28.48 |
| S4 | Cd 0.7 (makalah) | 14.51 | 308.26 | 0.00142 | 4.45 | 33.57 | 28.49 |
| S4 | d 107 mm (luas disc makalah 0.009 m2) | 3.63 | 308.27 | 0.0055 | 4.49 | 34.03 | 28.57 |
| S4 | d 107 mm + Cd 0.7 | 3.17 | 308.27 | 0.00556 | 4.49 | 34.04 | 28.58 |
| S4 | jeda disc 0.18 s (uji tercepat) | 16.65 | 308.25 | 1.57e-06 | 4.44 | 33.46 | 28.48 |
| S4 | jeda disc 0.65 s (uji terlambat) | 16.65 | 308.25 | 1.47e-05 | 4.44 | 33.43 | 28.47 |
| S4 | d 107 mm + Cd 0.7 + jeda 0.65 s | 3.17 | 308.27 | 0.00554 | 4.48 | 34.00 | 28.57 |

Artinya: kompartemen kosong dalam hitungan detik (τ), sedangkan puncak HF di ruangan terbentuk dalam hitungan menit lewat pengenceran dan hidrolisis.
Karena itu diameter lubang, Cd, dan jeda *disc* hampir tidak memengaruhi keluaran ruangan. Ini temuan sensitivitas, bukan bukti bahwa nilai-nilainya benar.

## 6. U_arc sebagai rentang di Monte Carlo (V5)

Monte Carlo utama memakai U_arc = 500 V (batas atas rentang literatur MV). Di bawah ini U_arc diambil dari distribusi segitiga
[250.0, 350.0, 500.0] V (rentang literatur MV; modus 350 V adalah pilihan penulis), dengan aliran acak terpisah dan sampel masukan lain yang identik.

| Kejadian | P, U_arc 500 V (%) | P, U_arc segitiga (250.0, 350.0, 500.0) (%) |
| --- | --- | --- |
| Peak HF >= IDLH 30 ppm | 72.50 | 56.80 |
| Peak HF >= AEGL-2 10 mnt 95 ppm | 16.20 | 7.40 |
| Peak HF >= AEGL-3 10 mnt 170 ppm | 2.90 | 1.10 |
| Pf evakuasi Bevi >= 1 % | 0.20 | 0 |
| Pf evakuasi CCPS >= 1 % | 0.10 | 0 |
| Pf evakuasi AEGL n=2 >= 1 % | 7.60 | 3.40 |
| Peak HF rata-rata (ppm) | 59.89 | 43.71 |
| Peak HF P95 (ppm) | 149.72 | 109.75 |

Sebagai pembanding, rentang yang diturunkan dari U efektif Gorenc (GIS 145 kV), [100.0, 200.0, 500.0] V (modus 200 V adalah asumsi):

| Kejadian | P, U_arc 500 V (%) | P, U_arc segitiga (100.0, 200.0, 500.0) (%) |
| --- | --- | --- |
| Peak HF >= IDLH 30 ppm | 72.50 | 37.00 |
| Peak HF >= AEGL-2 10 mnt 95 ppm | 16.20 | 3.10 |
| Peak HF >= AEGL-3 10 mnt 170 ppm | 2.90 | 0.30 |
| Pf evakuasi Bevi >= 1 % | 0.20 | 0 |
| Pf evakuasi CCPS >= 1 % | 0.10 | 0 |
| Pf evakuasi AEGL n=2 >= 1 % | 7.60 | 1.10 |
| Peak HF rata-rata (ppm) | 59.89 | 31.55 |
| Peak HF P95 (ppm) | 149.72 | 82.19 |

Kolom kiri adalah Monte Carlo utama. Selisih antar kolom menunjukkan seberapa jauh pilihan U_arc menggeser probabilitas pelampauan.
Rentang MV berasal dari uji switchgear MV, bukan dari pengukuran gangguan GIS 150 kV. Keputusan untuk model ini: baseline tetap 500 V sebagai skenario konservatif,
dan rentang 250-500 V dilaporkan sebagai analisis sensitivitas.
## 7. Bukti dari literatur dan perbandingan dengan CFD (V6 sampai V11)

Masukan memakai nilai tipikal dari literatur, bukan data lokasi. Kriteria ada di `validation/criteria.json` dan ditulis sebelum kasusnya dijalankan.

### V6 Tegangan busur

| Sumber | Kondisi | U min (V) | U maks (V) | Catatan |
| --- | --- | --- | --- | --- |
| Bjortuft dkk., CIRED 2005 | switchgear MV berisolasi gas, 16 kA, 1 s, elektroda Cu/Al/Fe | 250.00 | 500.00 | satu rentang untuk semua bahan dan gas; tegangan per bahan tidak dirinci (energi hanya ditampilkan relatif) |
| Dullni dkk., Feeling the pressure, ABB Review Special Report MV, hlm. 17-21 | uji MV: ZX2 berisi udara, 39 kA, 1 s (300 V); kontainer 8 m3, 20 kA (400 V) | 300.00 | 400.00 | tegangan fase ke tanah dari uji; menurut penulisnya belum tentu sama dengan tegangan busur, dan perlu uji pada switchgear serupa |
| Gorenc dkk. 2018 (U efektif = E/(I t), Tabel IV) | GIS 145 kV, 40 kA, 4 uji | 98.61 | 199.32 | tegangan sumber uji sekitar 600 V; U efektif adalah rata-rata, bukan tegangan busur yang diukur |

Status: **Dalam rentang MV (batas atas, konservatif); di atas U efektif GIS Gorenc**. Kedua sumber MV di atas adalah uji switchgear MV. Busur di GIS 150 kV lebih panjang dan bisa bertegangan lebih tinggi,
sedangkan U efektif Gorenc justru lebih rendah dari rentang MV. Baseline 500 V ada di batas atas, jadi energi busurnya konservatif.

### V7 Yield dekomposisi

| sumber | kondisi | elektroda | produk | yield_min_nmol_j | yield_max_nmol_j | dipakai_rentang | cara_baca |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Boudene dkk. (dikutip Chu 1986 Tabel 3) | 500 A; 60 V; 40-80 ms | Cu-W | SOF2 | 90 | 90 | 1 | sekunder via Chu 1986 (teks lengkap dibaca) |
| Chu 1986 (eksperimen sendiri) | 8-25 kA; GC/MS | Al | SOF2 | 600 | 600 | 1 | primer di Chu 1986 (teks lengkap dibaca) |
| Hirooka dkk. (dikutip Chu 1986 Tabel 3) | 30 kA; NMR | Al | SOF2 | 650 | 650 | 1 | sekunder via Chu 1986 (teks lengkap dibaca) |
| Kulseta (dikutip Chu 1986 Tabel 3) | 3.7-38 kA | Al/Cu | SOF2 | 100 | 500 | 1 | sekunder via Chu 1986; teks Chu: Al 3-5x Cu dan bergantung arus |
| Chu 1986 (busur gangguan GIS) | busur gangguan | Al/Cu | SOF2 | 300 | 450 | 1 | primer di Chu 1986 (teks lengkap dibaca) |
| Tominaga dkk. (dikutip Chu 1986 Tabel 3) | 30 kA | Al | total produk | 630 | 630 | 0 | total semua produk; tidak dipakai untuk rentang SOF2 |
| Tokuyama dkk. (dikutip Chu 1986 Tabel 3) | - | Cu-W | total produk | 40 | 130 | 0 | OCR tabel tidak jelas; tidak dipakai |

| G model (nmol/J) | Rentang SOF2 literatur min (nmol/J) | Rentang maks (nmol/J) | Median titik tengah (nmol/J) |
| --- | --- | --- | --- |
| 600.00 | 90.00 | 650.00 | 375.00 |

Sebagai cek orde besaran dipakai satu uji (Baker, 15 kA, 133 ms, SOF₂ sampai 2 % vol di bejana 120 L, dikutip lewat Chu 1986). U busur dan tekanan gas
di uji itu tidak diketahui, jadi dipakai rentang U literatur dan 1-4 bar absolut (asumsi):

| E busur (MJ) | N dekomposisi model (mol) | SOF2 teramati, 2 % vol (mol) | Rasio model/teramati min | Rasio model/teramati maks | Dalam faktor kriteria |
| --- | --- | --- | --- | --- | --- |
| 0.50-1.00 | 0.30-0.60 | 0.10-0.39 | 0.76 | 6.08 | ya |

Status: **Dalam rentang literatur; di atas median (konservatif); orde besaran cocok dengan uji Baker**. Yield bergantung pada elektroda (Al sekitar 3-5 kali Cu) dan arus, jadi satu nilai G hanya mewakili elektroda Al.
Yield HF dan SO₂ yang diukur langsung tidak ditemukan. Di dalam busur keduanya hanya berupa jejak dan dianggap hasil hidrolisis, jadi jalur
hidrolisis cocok secara kualitatif tetapi belum ada angkanya. Hasil uji Baker sendiri baru diketahui dari abstrak dan kutipan Chu.

### V8 Verifikasi model ruangan

| Galat relatif kesetimbangan massa | Maks galat relatif peluruhan | ach (1/jam) | t_e (s) |
| --- | --- | --- | --- |
| 1.69e-16 | 7.52e-08 | 2.00 | 901.82 |

| t (s) | C/C(t_e) model | exp(-ach dt) analitik | Selisih relatif |
| --- | --- | --- | --- |
| 1202.74 | 0.85 | 0.85 | 3.58e-08 |
| 1804.56 | 0.61 | 0.61 | 6.59e-08 |
| 2697.26 | 0.37 | 0.37 | 7.52e-08 |
| 3600.00 | 0.22 | 0.22 | 3.31e-08 |

Status: **Verifikasi numerik OK (bukan validasi)**. Ini menunjukkan ODE ruangan menghitung solusi pencampuran sempurna dengan benar (kesetimbangan massa, dan peluruhan exp(-ach·t)
seperti di Appendix A FESHM 4240). Ini tidak menunjukkan bahwa pencampuran sempurna cocok untuk ruangan nyata. FESHM sendiri mengingatkan agar stratifikasi tidak dipakai untuk mengurangi risiko.

### V9 Cek terhadap Sun dkk. (2024)

| Volume (m3) | tau = V/Q (menit) | t (menit) | C teramati lantai (ppm) | C pencampuran sempurna (ppm) | Rasio model/teramati | Dalam faktor kriteria |
| --- | --- | --- | --- | --- | --- | --- |
| 250.00 | 30.00 | 30 | 1500 | 2979.82 | 1.99 | ya |
| 250.00 | 30.00 | 40 | 1000 | 2135.14 | 2.14 | ya |
| 15.80 | 1.90 | 30 | 1500 | 0.00109 | 7.26e-07 | tidak |
| 15.80 | 1.90 | 40 | 1000 | 5.57e-06 | 5.57e-09 | tidak |

Status: **Masuk akal hanya jika V = 250 m3 (volume di makalah tidak konsisten); bukan validasi**. Volume ruang di makalah tidak konsisten (250 m³ di bagian 2.1, 15,8 m³ di bagian 3.1). Debit 500 m³/jam adalah
pemulihan SF₆ lewat perangkat, bukan pengenceran dengan udara segar. Nilai teramati dibaca kasar dari gambar (tidak didigitalisasi).
Hanya satu uji di satu ruangan, jadi ini sekadar cek orde besaran.

Ukuran standar untuk dua titik itu (30 dan 40 menit), hanya sebagai informasi karena terlalu sedikit titik untuk dinilai dengan kriteria ASTM:

| Volume (m3) | FB | FAC2 | Jumlah titik |
| --- | --- | --- | --- |
| 250.00 | -0.69 | 0.50 | 2.00 |
| 15.80 | 2.00 | 0 | 2.00 |

Untuk V = 250 m³, FB = -0.69 (negatif berarti model lebih tinggi dari pengukuran) dan FAC2 = 0.5. Kriteria pass/fail V9 tetap faktor 3
seperti yang ditulis di `criteria.json`.

### V10 Konstanta hidrolisis

| Konstanta | Nilai (cm3/s) | Literatur | Sumber | Waktu paruh di ruangan (s) | Penilaian |
| --- | --- | --- | --- | --- | --- |
| k1, SF4 + H2O (model dasar) | 2e-19 | 1.0e-19-2.6e-19 (350 K) | Sauers, dikutip Chu (1986) | 4.57 | dalam rentang literatur |
| k2, SOF2 + H2O (model dasar) | 1.2e-23 | (1.2 +/- 0.3)e-23 (298 K) | Van Brunt dan Sauers (1986) | 76174.84 | sesuai nilai terukur |
| k2 tinggi (S3, S4, batas atas Monte Carlo) | 4e-20 | tidak ada; sekitar 3e+03 kali nilai terukur | - | 22.85 | asumsi sensitivitas, tanpa sumber |

Cek numerik: dengan ventilasi nol dan k2 = 0, SF₄ harus meluruh sebagai exp(-k1·n_H2O·t) setelah pelepasan selesai.

| t (s) | SF4(t)/SF4(t_ref) model | exp(-k1 n dt) analitik | Selisih relatif |
| --- | --- | --- | --- |
| 901.82 | 0.80 | 0.80 | 1.56e-07 |
| 1804.56 | 0.40 | 0.40 | 6.73e-08 |
| 2697.26 | 0.20 | 0.20 | 8.49e-08 |
| 3600.00 | 0.10 | 0.10 | 7.29e-08 |

Status: **k1 dan k2 dasar sesuai literatur; k2 tinggi tanpa sumber (hanya asumsi sensitivitas)**.

Artinya, di ruangan 30 °C dan RH 75 %, SF₄ terhidrolisis dalam hitungan detik (waktu paruh 4.6 s),
sedangkan SOF₂ di fasa gas hampir tidak bereaksi (waktu paruh 21 jam). Jadi pada skenario dasar,
HF di ruangan hampir seluruhnya berasal dari SF₄, dan SOF₂ tetap SOF₂ selama kejadian. Nilai k2 tinggi (4e-20 cm³/s) yang dipakai di S3, S4
dan ujung atas Monte Carlo tidak punya sumber terukur. Nilai itu mewakili kemungkinan hidrolisis di permukaan lembap atau di aerosol, yang belum ada angkanya.
Karena itu S3, S4 dan ekor atas Monte Carlo sebaiknya dibaca sebagai "kalau hidrolisis di permukaan cepat", bukan sebagai prediksi.
Pembagian awal SF₄ dan SOF₂ (alpha_sf4 = 0,5, rentang 0,2-0,8 di Monte Carlo) juga asumsi, dan langsung menentukan besar HF.
Konstanta k1 diukur pada 350 K dan k2 pada 298 K; ketergantungan suhu tidak dikoreksi.

### V11 Model ruangan dibandingkan dengan FDS (gas pasif SF₆)

Perbandingan antar-model, bukan validasi. FDS 6.11.1 (CFD) menghitung SF₆ sebagai gas pasif di ruangan yang sama (volume 2860.32 m³, 50 x 45 x 20 sel)
dengan laju lepas SF₆ dari ODE tangki yang sama dan ventilasi seimbang yang sama (0,79 m³/s lalu 4,77 m³/s setelah 120 s). Kimia SF₄, SOF₂, HF dan SO₂ tidak dihitung di FDS,
jadi yang diperiksa hanya pencampuran dan ventilasi. Hanya posisi exhaust yang berbeda: dekat lantai (`low`) dan di langit-langit (`high`).
Dua posisi itu dipilih sebagai dua kasus ekstrem, bukan data ruangan tertentu. Keluaran FDS ada di `validation/data/fds/`; input dan skripnya di `validation/fds/`.
Model dibandingkan pada zona bawah (f_strat = 0,25, sama dengan lima lapisan terbawah FDS dari dua puluh). Tiap run FDS hanya satu kali, tanpa uji kepekaan grid.

| Kasus | Puncak zona bawah FDS (ppm) | Puncak zona bawah model (ppm) | Zona bawah di 600 s, FDS (ppm) | Zona bawah di 600 s, model (ppm) | Zona bawah di 3600 s, FDS (ppm) | Zona bawah di 3600 s, model (ppm) | Waktu < 1000 ppm, FDS (s) | Waktu < 1000 ppm, model (s) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| low: exhaust dekat lantai | 10921.00 | 11497.50 | 1280.90 | 5045.80 | 0.10 | 34.00 | 675.10 | 1575.20 |
| high: exhaust di langit-langit | 11372.10 | 11497.50 | 9198.20 | 5045.80 | 6013.20 | 34.00 | - | 1575.20 |

Metrik (pada titik waktu ketika FDS di atas 1 % puncaknya; FB positif berarti model lebih rendah dari FDS, negatif berarti lebih tinggi):

| Kasus | FB | NMSE | FAC2 | r | Jumlah titik | Lolos FB dan NMSE |
| --- | --- | --- | --- | --- | --- | --- |
| low: exhaust dekat lantai | -0.71 | 0.65 | 0.24 | 0.95 | 254 | tidak |
| high: exhaust di langit-langit | 1.12 | 2.06 | 0.18 | 0.89 | 720 | tidak |

Kriteria: |FB| <= 0.25 dan NMSE <= 0.25 (`room_data_acceptance`, tidak diubah). Kedua kasus tidak lolos.

Status: **Tidak cocok untuk laju pembersihan ruangan pada low dan high (FB -0.71 dan +1.12); puncak zona bawah cocok; antar-model, bukan validasi**.

Yang terlihat:

* **Puncak zona bawah cocok** (rasio model/FDS 1.05 dan 1.01). Itu wajar: puncak ditentukan oleh massa yang dilepas dan tinggi zona, belum oleh ventilasi.
* **Laju pembersihan tidak cocok, dan arahnya berlawanan.** Dengan exhaust dekat lantai FDS membersihkan zona bawah jauh lebih cepat daripada model (di bawah 1000 ppm pada 675 s di FDS dan 1575 s di model).
  Dengan exhaust di langit-langit, zona bawah di FDS hampir tidak terbersihkan (6013 ppm di 3600 s, model 34 ppm).
* Model memakai satu ACH untuk seluruh ruangan, sehingga hanya sebagian aliran exhaust yang efektif menguras zona bawah. Itu tidak bergantung pada letak exhaust, sedangkan pada FDS sangat bergantung.
  Bila ACH dikalikan faktor efektivitas ε dan dicari ε yang meminimalkan NMSE zona bawah, hasilnya ε ≈ 2.9 untuk exhaust dekat lantai dan ε ≈ 0.14 untuk exhaust di langit-langit (selisih sekitar 21 kali):

| Kasus | eps terbaik (NMSE) | eps rentang (NMSE <= 2x terbaik) | NMSE di eps terbaik |
| --- | --- | --- | --- |
| low: exhaust dekat lantai | 2.90 | 2.50-3.50 | 0.03 |
| high: exhaust di langit-langit | 0.14 | 0.10-0.16 | 0.008 |

  ε di sini adalah **kalibrasi ke FDS pada dua konfigurasi hipotetis**, hanya untuk menunjukkan besarnya ketergantungan pada letak exhaust. Nilainya tidak dipakai di model.
  Model dasar, skenario S1-S4 dan Monte Carlo tidak diubah.
* **Titik 1,6 m (tinggi orang).** Titik ini di atas zona bawah (1,3 m), deret FDS-nya berisik, dan rasio dosisnya (34 untuk `low` dan 0.82 untuk `high`)
  sangat bergantung pada konfigurasi. Angka itu tidak dipakai sebagai kesimpulan.

Batasan: konsentrasi di ruangan hanya dibandingkan dengan FDS pada dua konfigurasi hipotetis, belum dengan pengukuran. FDS sendiri belum divalidasi untuk ruangan ini, hanya satu grid, satu run per kasus.
Kesimpulan yang bisa ditarik: laju pembersihan konsentrasi ruangan di model peka terhadap letak exhaust dan tidak dapat diandalkan sebagai angka tunggal.

## 8. Yang belum bisa divalidasi

Konsentrasi HF, SO₂, dan SOF₂ di ruangan adalah keluaran utama model ini, dan belum ada data terukur untuk membandingkannya.
Perbandingan dengan FDS (V11) memeriksa pencampuran dan ventilasi pada dua konfigurasi exhaust hipotetis. Itu bukan pengukuran dan tidak menyentuh kimia. Hasilnya menunjukkan bahwa laju pembersihan ruangan bergantung pada letak exhaust (selisih ε sekitar 20 kali), dan ini tidak bisa diperiksa tanpa data ruangan nyata.
Pencarian literatur (Desember 2026) tidak menemukan deret waktu konsentrasi HF, SO₂, atau SOF₂ di ruangan setelah internal arc pada peralatan SF₆.
Yang ada adalah bukti pendukung yang tidak sama dengan validasi:

* **Analisis gas di bejana tertutup** (Yang dkk. 2021, breaker 40,5 kV, 30 L, sekitar 10 kA, lima kali pemutusan): SOF₂ sekitar 760-1250 ppm,
  SO₂ di bawah 20 ppm, HF hampir tidak terdeteksi, dengan uap air ratusan sampai seribu ppm. Ini sejalan dengan SOF₂ yang bertahan dan k2 dasar yang kecil, tetapi tidak membuktikannya (sumber HF dan penyebab HF tidak terdeteksi tidak diteliti di makalah).
  Datanya dari bejana, bukan ruangan, dan energi busurnya tidak dilaporkan, jadi tidak bisa dipakai untuk memeriksa G.
* **Uji tracer dan kebocoran SF₆** (Sun dkk. 2024): V9 di atas.
* **Evaluasi model well-mixed pada chamber penuh** (Arnold dkk. 2017, chamber sekitar 12 m³ dengan kipas pencampur, tiga pelarut organik): fractional bias rata-rata 0,02-0,13 dan
  NMSE 0,01-0,03; 88-97 % pasangan data memenuhi semua kriteria ASTM D5157. Ini mendukung asumsi pencampuran sempurna untuk ruangan yang diaduk, bukan untuk ruangan sebesar 2860 m³ yang tidak diaduk.
* **Box model di ruang industri** (Taylor dkk. 2004, ruang cat 161 m³): prediksi berada di dalam interval kepercayaan 95 % pengukuran area pada 14 dari 16 sampel,
  tetapi konsentrasi di dekat pekerja lebih tinggi dari prediksi pada hampir semua sampel. Ini sejalan dengan alasan model ini memakai zona bawah (f_strat) dan bukan satu kotak.
* **HF di uji pemadaman api dengan agen terfluorinasi** (Chamway dkk., 1996): HF turun setelah puncak karena terserap pada permukaan yang berembun.
  Model ini tidak memasukkan serapan itu (k_wall_hf = 0), jadi HF di ruangan cenderung ditaksir lebih tinggi dari kenyataan. Laju serapannya tidak ada di sumber yang bisa dibaca.

Data yang dibutuhkan untuk validasi sebenarnya: konsentrasi gas ruangan (ppm terhadap waktu) dari uji internal arc atau kejadian nyata, atau percobaan tracer dengan volume, debit,
dan lokasi sensor yang terdokumentasi lengkap. Setelah data ada, kecocokan dinilai dengan `validation/metrics.py` memakai kriteria
`room_data_acceptance` di `criteria.json`: r >= 0.9, kemiringan 0.75-1.25,
NMSE <= 0.25, |FB| <= 0.25.

Hal lain yang masih asumsi: probit (konsistensi dengan sumbernya diperiksa di notebook 01, bagian 3, bukan terhadap kejadian nyata), serta volume, massa SF₆, tekanan, dan geometri lubang
untuk GIS 150 kV Kota Pekanbaru.
