# Laporan Validasi (dibuat otomatis oleh `validation/run_all.py`)

* Versi paket: `3.3.2` | seed Monte Carlo: 42 | N Monte Carlo: 1000
* Python 3.13.18, numpy 2.5.3, scipy 1.18.1, pandas 3.0.5
* Dibuat (UTC): 2026-12-18 17:27
* Data acuan: `validation/data/` (tiap baris menyebut sumber dan halaman). Kriteria: `validation/criteria.json`.

> **Baca ini dulu.** Satu-satunya makalah pengukuran GIS yang dipakai di sini (Gorenc dkk., 2018) memuat energi busur, kenaikan tekanan,
> waktu buka *bursting disc*, dan massa erosi elektroda. Tidak ada pengukuran HF, SO₂, SOF₂ atau konsentrasi ruangan.
> Dari literatur ditambahkan rentang tegangan busur (switchgear MV), rentang yield SOF₂, verifikasi numerik model ruangan, dan satu cek
> kemasukakalan (Sun dkk., 2024). Semua masukan simulasi memakai nilai tipikal literatur, bukan data lokasi GIS 150 kV Kota Pekanbaru.
> Karena itu **0 dari 10 submodel berstatus TERVALIDASI**. Laporan ini mencatat apa yang dapat dan tidak dapat diperiksa,
> termasuk hasil yang gagal. Kalibrasi parameter ke data yang sama tidak boleh disebut validasi.

## 1. Matriks validasi

| Submodel | Data acuan | Hasil | Kriteria | Status |
| --- | --- | --- | --- | --- |
| Energi busur (U_arc 500 V) | Gorenc 2018 Tabel IV (4 uji, 40 kA) | rasio E model/uji 2.51-5.07; U efektif uji 99-199 V (sumber uji ~600 V) | rasio dalam faktor 2 | GAGAL (model konservatif) |
| Kenaikan tekanan (rumus ruang tertutup) | Gorenc 2018 Tabel IV + Fig. 7 | kp tersirat uji 1-2: 0.82, 2.05 vs kp makalah 0.90, 2.35; uji 3-4 hanya batas bawah | selisih kp <= 15 % (uji disc tertutup) | KALIBRASI SAJA (bukan validasi) |
| Kurva tekanan terukur (Fig. 7, digitalisasi) | Gorenc 2018 Fig. 7 a-d (4 uji) | puncak cocok Tabel IV (maks selisih 0.029 MPa); kp jendela antar uji Cu 0.76 dan 0.60 (selisih 23 %); Al 1.57 dan 0.85 (selisih 60 %) | digitalisasi dalam 0,05 MPa dari Tabel IV; selisih kp antar uji sama material <= 30 % | KP KONSISTEN UNTUK SEBAGIAN MATERIAL (kalibrasi, bukan validasi gas) |
| Parameter pelepasan (d, Cd, jeda disc) | Gorenc 2018 (luas disc, Cd 0.7, jeda 0.18-0.65 s) | Peak HF berubah maks 0.1 % pada varian parameter | perubahan Peak HF < 10 % | TIDAK SENSITIF (Peak HF berubah < 10 %) |
| Inventori produk dekomposisi | tidak ada analisis gas di makalah | G*E vs kriteria IEEE hanya ilustratif | - | TIDAK ADA DATA PRODUK (hipotesis ilustratif) |
| Tegangan busur: baseline vs literatur MV | Bjortuft 2005; Dullni 2014 (MV, bukan GIS 150 kV) | U_arc baseline 500 V; rentang MV 250-500 V | baseline di dalam rentang literatur | DALAM RENTANG MV (batas atas, konservatif); DI ATAS U efektif GIS Gorenc |
| Yield dekomposisi G | Chu 1986 dan kutipannya; Baker (EPRI EL-1646) lewat Chu | G 600 nmol/J; SOF2 literatur 90-650 nmol/J | G dalam rentang; cek orde besaran dalam faktor 10 | DALAM RENTANG LITERATUR; di atas median (konservatif); orde besaran cocok uji Baker |
| Model ruangan vs solusi analitik | pencampuran sempurna (FESHM 4240 App. A) | galat kesetimbangan massa 1.7e-16; galat peluruhan maks 7.5e-08 | galat massa <= 1e-4; galat peluruhan <= 1e-3 | TERVERIFIKASI SECARA NUMERIK (bukan validasi) |
| Model ruangan vs Sun dkk. 2024 | sensor lantai uji kipas/pemulihan SF6 (1 uji, dibaca kasar dari gambar) | rasio model/teramati V=250 m3: 2.0-2.1; V=15,8 m3: 5.6e-09-7.3e-07 | rasio dalam faktor 3 pada t = 30 dan 40 menit | PLAUSIBEL HANYA JIKA V = 250 m3 (volume makalah tidak konsisten); bukan validasi |
| Konsentrasi HF/SO2/SOF2 di ruangan | tidak ada data terukur | - | FAC2, bias fraksional, NMSE (bila ada data) | BELUM DIVALIDASI |

Catatan kriteria: Kriteria penerimaan ditetapkan di berkas ini SEBELUM skrip validasi dijalankan, tetapi rasio energi (model/uji) sudah terlihat pada eksplorasi awal sebelum berkas ini dibuat. Kriteria kurva Fig. 7 (curve_*) ditambahkan setelah kurva didigitalisasi dan puncaknya dibaca kasar, tetapi sebelum kp per jendela dihitung dengan kode (hanya ada perkiraan kasar dari gambar); curve_kp_spread_max diturunkan dari kp_consistency_rel_tol (dua nilai masing-masing dalam +/-15 % dari rata-ratanya berselisih paling banyak 30 %). Perubahan kriteria harus lewat commit tersendiri. Penambahan v3.3.0 (kasus V6-V9, literatur): kriteria u_arc_*, yield_*, baker_*, room_*, sun_* ditetapkan sebelum kode kasus V6-V9 dijalankan, tetapi angka dasar Sun dkk. (konstanta waktu V/Q = 30 menit; sekitar 1000 ppm pada 40 menit) dan rentang yield Chu sudah dibaca sebelum kriteria ditulis; faktor 3 dan 10 adalah pilihan penulis (orde besaran), bukan turunan statistik.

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

Cara membaca: baseline 500 V adalah asumsi skenario yang konservatif terhadap data ini, bukan nilai yang didukung data. Makalah menyebut sumber
tegangan uji dibatasi sekitar 600 V (celah awal 3-4 mm) dan menyatakan uji tipe dapat mencapai energi hingga sepuluh kali lebih besar,
jadi 99-199 V bukan batas atas fisik busur gangguan nyata. Dampak pilihan U_arc terhadap keluaran dihitung di bagian 6.

## 3. Kenaikan tekanan dan faktor kp (V2)

Rumus ruang tertutup gas ideal, ΔP = (κ−1)·kp·E/V (Gorenc dkk., pers. 2-3), dibalik untuk membaca kp dari ΔP terukur (`src/sf6gis/pressure.py`).
Status: **KALIBRASI SAJA (bukan validasi)**.

| Uji | Elektroda | dP uji (MPa) | P maks abs (MPa) | Disc terbuka setelah busur padam | kp tersirat (rumus tertutup) | kp makalah (Fig. 7) | Selisih relatif | dP rumus dengan kp makalah (MPa) | Dalam toleransi | Catatan |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Cu | 0.35 | 0.95 | ya | 0.82 | 0.90 | -0.09 | 0.38 | ya | puncak mendekati tekanan pecah disc 0.9 MPa: kemungkinan terpotong disc |
| 2 | Al | 0.32 | 0.92 | ya | 2.05 | 2.35 | -0.13 | 0.37 | ya | puncak mendekati tekanan pecah disc 0.9 MPa: kemungkinan terpotong disc |
| 3 | Cu | 0.40 | 1.00 | tidak | 0.51 | 0.90 | -0.43 | 0.70 | tidak | batas bawah: disc terbuka sebelum busur padam |
| 4 | Al | 0.85 | 1.45 | tidak | 0.96 | 2.30 | -0.58 | 2.04 | tidak | batas bawah: disc terbuka sebelum busur padam |

Cara membaca: untuk uji 1-2 kp tersirat berselisih 9 % dan 13 % dari kp
hasil kecocokan makalah, sehingga pembacaan Tabel IV dan rumus konsisten dengan makalah. Namun puncak tekanan uji 1-2 berada di sekitar tekanan pecah disc,
dan pada uji 3-4 disc terbuka sebelum busur padam, sehingga kp tersirat hanyalah batas bawah. kp adalah parameter hasil kecocokan per uji
(Cu 0.9, Al 2.35); model konsekuensi ini tidak memprediksinya.


## 3a. Kurva tekanan terukur Fig. 7 (digitalisasi)

Kurva P1 terukur dan hitung pada Fig. 7 a-d didigitalisasi (`validation/tools/digitize_fig7.py`, data di `validation/data/gorenc2018_fig7_curves.csv`;
pemeriksaan visual di `validation/results/fig7_digitasi_cek.png`). Ketelitian dasar 1 piksel (0,002 s dan 0,002-0,006 MPa). Status: **KP KONSISTEN UNTUK SEBAGIAN MATERIAL (kalibrasi, bukan validasi gas)**.

| Uji | Elektroda | P awal (MPa abs) | dP puncak digitalisasi (MPa) | dP Tabel IV (MPa) | Selisih (MPa) | Digitalisasi cocok Tabel IV | Jendela tertutup (s) | dP di akhir jendela (MPa) | Kenaikan setelah busur padam (MPa) | kp jendela (daya konstan) | kp makalah (Fig. 7) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Cu | 0.58 | 0.36 | 0.35 | 0.00553 | ya | 0.36 | 0.32 | 0.03 | 0.76 | 0.90 |
| 2 | Al | 0.61 | 0.33 | 0.32 | 0.00744 | ya | 0.11 | 0.25 | 0.08 | 1.57 | 2.35 |
| 3 | Cu | 0.61 | 0.43 | 0.40 | 0.03 | ya | 0.38 | 0.42 | - | 0.60 | 0.90 |
| 4 | Al | 0.61 | 0.85 | 0.85 | -0.00152 | ya | 0.18 | 0.36 | - | 0.85 | 2.30 |

* **Digitalisasi:** puncak P1 dikurangi tekanan awal cocok dengan ΔP Tabel IV dalam 0.029 MPa (kriteria 0.05 MPa).
* **Tekanan terus naik setelah busur padam** pada uji dengan *disc* masih tertutup: +0.03 MPa (uji 1) dan
  +0.08 MPa (uji 2). Jadi ΔP di akhir busur lebih kecil dari ΔP puncak Tabel IV, dan rumus ruang tertutup
  yang memakai ΔP puncak memberi kp yang bergantung pada saat tekanan dibaca.
* **kp per jendela tertutup** (dari awal sampai min(t busur, t buka *disc*), daya busur dianggap konstan, asumsi kasar): Cu uji 1 dan 3: 0.76 dan 0.60
  (selisih relatif 23 %, kriteria 30 %, lolos);
  Al uji 2 dan 4: 1.57 dan 0.85 (selisih 60 %, tidak lolos).
  kp makalah: Cu 0.9 dan 0.9; Al 2.35 dan 2.3.
* **Cara membaca:** kp makalah konsisten antar uji dengan material sama (Cu 0.9 dan 0.9; Al 2.35 dan 2.3), dan pada kecocokan seluruh kurva makalah memakai model pelepasan ke enklosur.
  Dari jendela tertutup dengan daya konstan, kp Cu (0.76 dan 0.60) lolos kriteria transfer tetapi lebih rendah dari kp makalah,
  dan kp Al (1.57 dan 0.85) tidak lolos. Pada uji 4 tekanan masih naik dari 0.36 MPa saat *disc* terbuka (0,18 s)
  sampai 0.85 MPa di akhir busur, jadi daya busur tidak konstan (atau energi masih dilepas ke gas) dan hanya sebagian energi masuk jendela.
  Data ini tidak cukup untuk memindahkan kp antar jenis gangguan untuk Al tanpa profil daya busur terhadap waktu. Ini hanya soal tekanan; model konsekuensi ini tidak memakai kp.

## 4. Inventori produk dekomposisi (V3)

Makalah tidak melaporkan analisis gas. Tabel ini hanya menunjukkan orde besar G·E terhadap isi SF₆ kompartemen uji (0,6 MPa, 0,3 m³; suhu diasumsikan
76.4 mol pada suhu baseline), kriteria IEEE "heavily arced" (1 % mol), dan hipotesis ilustratif bahwa Al yang tererosi
mengonsumsi SF₆ lewat 2 Al + 3 SF₆ → 2 AlF₃ + 3 SF₄ (stoikiometri penyederhanaan; fraksi Al yang bereaksi tidak dilaporkan). Status: **TIDAK ADA DATA PRODUK (hipotesis ilustratif)**.

| Uji | Elektroda | N SF6 kompartemen (mol) | G*E (mol) | G*E / N SF6 (% mol) | Kriteria IEEE heavily arced (% mol) | Al tererosi (mol) | SF6 terpakai oleh Al, fraksi 0.1 (mol) | SF6 terpakai oleh Al, fraksi 1 (mol) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Cu | 76.38 | 0.85 | 1.12 | 1.00 | - | - | - |
| 2 | Al | 76.38 | 0.31 | 0.41 | 1.00 | 1.28 | 0.19 | 1.92 |
| 3 | Cu | 76.38 | 1.56 | 2.04 | 1.00 | - | - | - |
| 4 | Al | 76.38 | 1.77 | 2.32 | 1.00 | 18.74 | 2.81 | 28.10 |

## 5. Parameter pelepasan: diameter lubang, Cd, jeda disc (V4)

Model memakai d = 50 mm dan Cd = 0,61 (asumsi). Makalah memberi luas disc 0,009 m² (d setara sekitar 107 mm), Cd hasil kecocokan 0,7, dan waktu buka disc
0,18-0,65 s. Varian-varian ini dijalankan sebagai sensitivitas pada skenario S2 dan S4 (bukan kalibrasi). Status: **TIDAK SENSITIF (Peak HF berubah < 10 %)**.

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

Cara membaca: waktu pengosongan kompartemen (τ) hanya detik, sedangkan puncak HF di ruangan terbentuk pada skala menit oleh pengenceran dan hidrolisis.
Karena itu asumsi diameter lubang, Cd, dan jeda disc hampir tidak memengaruhi keluaran ruangan. Ini temuan sensitivitas, bukan bukti bahwa nilai-nilai itu benar.

## 6. U_arc sebagai rentang pada Monte Carlo (V5)

Monte Carlo utama memakai U_arc = 500 V (batas atas rentang literatur MV). Di bawah ini U_arc diambil dari distribusi segitiga
[250.0, 350.0, 500.0] V (rentang literatur MV; modus 350 V pilihan penulis), dengan aliran acak terpisah dan sampel masukan lain identik.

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

Sebagai pembanding, rentang berbasis U efektif Gorenc (GIS 145 kV) [100.0, 200.0, 500.0] V (modus 200 V = asumsi):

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

Cara membaca: kolom kiri adalah Monte Carlo utama. Selisih kedua kolom menunjukkan seberapa besar pilihan U_arc menggeser probabilitas pelampauan.
Rentang MV adalah data switchgear MV, bukan pengukuran gangguan GIS 150 kV.
## 7. Bukti dari literatur (V6-V9)

Masukan memakai nilai tipikal dari literatur, bukan data lokasi. Kriteria ada di `validation/criteria.json` (ditetapkan sebelum kasus dijalankan).

### V6 Tegangan busur

| Sumber | Kondisi | U min (V) | U maks (V) | Catatan |
| --- | --- | --- | --- | --- |
| Bjortuft dkk., CIRED 2005 (dibaca penuh) | switchgear MV berisolasi gas, 16 kA, 1 s, elektroda Cu/Al/Fe | 250.00 | 500.00 | satu rentang untuk semua bahan dan gas; tegangan per bahan tidak dirinci (energi disajikan relatif) |
| Dullni dkk., Feeling the pressure, ABB Review Special Report MV (dibaca penuh, hlm. 17-21) | uji MV: ZX2 berisi udara, 39 kA, 1 s (300 V); kontainer 8 m3, 20 kA (400 V) | 300.00 | 400.00 | tegangan fase-ke-tanah dari uji; penulis: belum tentu sama dengan tegangan busur, dan perlu uji pada switchgear serupa |
| Gorenc dkk. 2018 (U efektif = E/(I t), Tabel IV) | GIS 145 kV, 40 kA, 4 uji | 98.61 | 199.32 | tegangan sumber uji ~600 V; U efektif adalah rata-rata, bukan tegangan busur terukur |

Status: **DALAM RENTANG MV (batas atas, konservatif); DI ATAS U efektif GIS Gorenc**. Kedua sumber MV dibaca penuh. Tegangan busur GIS 150 kV yang lebih panjang bisa lebih tinggi,
sedangkan U efektif Gorenc lebih rendah dari rentang MV. Baseline 500 V adalah batas atas, jadi konservatif untuk energi busur.

### V7 Yield dekomposisi

| sumber | kondisi | elektroda | produk | yield_min_nmol_j | yield_max_nmol_j | dipakai_rentang | cara_baca |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Boudene dkk. (dikutip Chu 1986 Tabel 3) | 500 A; 60 V; 40-80 ms | Cu-W | SOF2 | 90 | 90 | 1 | sekunder via Chu 1986 (dibaca penuh) |
| Chu 1986 (eksperimen sendiri) | 8-25 kA; GC/MS | Al | SOF2 | 600 | 600 | 1 | primer di Chu 1986 (dibaca penuh) |
| Hirooka dkk. (dikutip Chu 1986 Tabel 3) | 30 kA; NMR | Al | SOF2 | 650 | 650 | 1 | sekunder via Chu 1986 (dibaca penuh) |
| Kulseta (dikutip Chu 1986 Tabel 3) | 3.7-38 kA | Al/Cu | SOF2 | 100 | 500 | 1 | sekunder via Chu 1986; teks Chu: Al 3-5x Cu dan bergantung arus |
| Chu 1986 (busur gangguan GIS) | busur gangguan | Al/Cu | SOF2 | 300 | 450 | 1 | primer di Chu 1986 (dibaca penuh) |
| Tominaga dkk. (dikutip Chu 1986 Tabel 3) | 30 kA | Al | total produk | 630 | 630 | 0 | total semua produk; tidak dipakai untuk rentang SOF2 |
| Tokuyama dkk. (dikutip Chu 1986 Tabel 3) | - | Cu-W | total produk | 40 | 130 | 0 | OCR tabel tidak jelas; tidak dipakai |

| G model (nmol/J) | Rentang SOF2 literatur min (nmol/J) | Rentang maks (nmol/J) | Median titik tengah (nmol/J) |
| --- | --- | --- | --- |
| 600.00 | 90.00 | 650.00 | 375.00 |

Cek orde besaran terhadap satu uji (Baker, 15 kA, 133 ms, SOF₂ sampai 2 % vol di 120 L, dikutip lewat Chu 1986); U busur dan tekanan gas tidak
diketahui sehingga dipakai rentang U literatur dan 1-4 bar absolut (asumsi):

| E busur (MJ) | N dekomposisi model (mol) | SOF2 teramati, 2 % vol (mol) | Rasio model/teramati min | Rasio model/teramati maks | Dalam faktor kriteria |
| --- | --- | --- | --- | --- | --- |
| 0.50-1.00 | 0.30-0.60 | 0.10-0.39 | 0.76 | 6.08 | ya |

Status: **DALAM RENTANG LITERATUR; di atas median (konservatif); orde besaran cocok uji Baker**. Yield bergantung pada elektroda (Al 3-5 kali Cu) dan arus, jadi satu nilai G hanya mewakili elektroda Al.
Yield HF dan SO₂ langsung tidak ada di literatur yang dibaca: keduanya dilaporkan sangat rendah dalam busur dan dianggap produk hidrolisis,
sehingga jalur hidrolisis konsisten secara kualitatif, belum terkuantifikasi.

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

Status: **TERVERIFIKASI SECARA NUMERIK (bukan validasi)**. Ini membuktikan ODE ruangan menghitung dengan benar solusi pencampuran sempurna (kesetimbangan massa; peluruhan exp(-ach t),
bentuk yang sama dengan Appendix A FESHM 4240). Itu tidak membuktikan bahwa pencampuran sempurna benar untuk ruangan nyata: FESHM sendiri menyatakan stratifikasi tidak boleh dipakai untuk mengurangi risiko.

### V9 Cek kemasukakalan terhadap Sun dkk. (2024)

| Volume (m3) | tau = V/Q (menit) | t (menit) | C teramati lantai (ppm) | C pencampuran sempurna (ppm) | Rasio model/teramati | Dalam faktor kriteria |
| --- | --- | --- | --- | --- | --- | --- |
| 250.00 | 30.00 | 30 | 1500 | 2979.82 | 1.99 | ya |
| 250.00 | 30.00 | 40 | 1000 | 2135.14 | 2.14 | ya |
| 15.80 | 1.90 | 30 | 1500 | 0.00109 | 7.26e-07 | tidak |
| 15.80 | 1.90 | 40 | 1000 | 5.57e-06 | 5.57e-09 | tidak |

Status: **PLAUSIBEL HANYA JIKA V = 250 m3 (volume makalah tidak konsisten); bukan validasi**. Volume ruang di makalah tidak konsisten (250 m³ di bagian 2.1, 15,8 m³ di bagian 3.1). Debit 500 m³/jam adalah
pemulihan SF₆ lewat perangkat, bukan pengenceran udara segar. Nilai teramati dibaca kasar dari gambar (tidak didigitalisasi) dan
sensor lantai lebih rendah dari prediksi pencampuran sempurna (stratifikasi, pengambilan di dekat lantai). Satu uji, satu ruangan: hanya orde besaran.

## 8. Yang belum dapat divalidasi

* Konsentrasi HF, SO₂, SOF₂ di ruangan, hidrolisis SF₄ dan SOF₂, dan efek ventilasi: tidak ada data terukur *internal arc* yang ditemukan.
  Data yang dibutuhkan: gas ruangan (ppm terhadap waktu) dari uji arc atau kejadian nyata. Untuk submodel ruangan saja, satu percobaan
  tracer/kebocoran dengan volume, debit, dan sensor yang terdokumentasi lengkap (Sun dkk. 2024 belum memenuhi syarat itu).
* Probit: konsistensi dengan sumbernya diperiksa di notebook 01 (bagian 6), bukan terhadap kejadian nyata.
* Volume, massa SF₆, tekanan, dan geometri lubang GIS 150 kV Kota Pekanbaru: asumsi skenario.
