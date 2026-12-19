# Changelog

Format mengikuti [Keep a Changelog](https://keepachangelog.com/id/1.1.0/). Versi diberi tag git (`v3.4.0`), bukan nama berkas.

## [3.4.0] - 2026-12-19

Validasi diperluas dan seluruh teks ditulis ulang. **Angka model utama (S1-S4 dan Monte Carlo) tidak berubah.**

### Ditambahkan
- V10: pemeriksaan konstanta hidrolisis. k₁ dan k₂ dasar dibandingkan dengan literatur (Sauers via Chu 1986; Van Brunt dan Sauers 1986, hanya abstrak), dan peluruhan SF₄ di ODE dicek terhadap solusi analitik orde satu.
  Temuan: dengan k₂ terukur, waktu paruh SOF₂ di fasa gas sekitar satu hari, jadi HF di skenario dasar hampir seluruhnya berasal dari SF₄. k₂ tinggi (S3, S4, batas atas Monte Carlo) tidak punya sumber.
- `validation/metrics.py`: FB, NMSE, FAC2, korelasi, dan kemiringan dengan kriteria penerimaan bergaya ASTM D5157, siap dipakai bila ada data konsentrasi ruangan. Kriterianya ditulis di `validation/criteria.json` sebelum ada data.
- V9: FB dan FAC2 terhadap Sun dkk. (2024) sebagai informasi (hanya dua titik per volume, tidak dipakai untuk menilai).
- Bagian "Tambahan v3.4" di `docs/literatur.md`: hasil pencarian literatur untuk data konsentrasi ruangan (tidak ada yang terukur), plus bukti pendukung tidak langsung (Yang 2021; Arnold 2017; Taylor 2004; Chamway dkk.). Sumber yang hanya abstrak atau ringkasan ditandai.
- Tes baru untuk V10, metrik, dan label status.
- README: tabel Colab dengan isi tiap notebook, skema skenario (`docs/skenario.png`, dibuat oleh `docs/make_skenario.py`), dan daftar pustaka lengkap di bagian 7 (DOI dicek ke Crossref; tanda † untuk sumber yang hanya dibaca lewat abstrak atau ringkasan). Daftar yang sama ada di bagian 12 notebook 01.
- `validation/fds/`: perangkat benchmark FDS (gas pasif SF₆ dengan laju lepas dan ventilasi dari model): pembuat input, pengecek sintaks statis terhadap tabel parameter FDS 6.9.1, skrip pembanding (FB, NMSE, FAC2), dan README. 
- V11: perbandingan model ruangan dengan FDS 6.11.1 (gas pasif SF₆, ruangan dan laju lepas yang sama, dua posisi exhaust: dekat lantai dan di langit-langit). Keluaran FDS disimpan di `validation/data/fds/` (FDS tidak bisa dijalankan di Colab), dibaca oleh `validation/cases/fds_benchmark.py`, dan masuk ke `run_all.py`, matriks validasi, laporan, dan notebook 02 (bagian 13).
  Model **tidak diubah**. Temuan sebagai batasan: puncak zona bawah cocok (5 % dan 1 %), tetapi laju pembersihan tidak (FB −0,71 dan +1,12; NMSE 0,65 dan 2,06; kriteria tidak diubah), dan faktor efektivitas ventilasi yang cocok dengan FDS berbeda sekitar 20 kali (≈ 2,9 dan ≈ 0,14).
  Posisi exhaust adalah dua kasus ekstrem, bukan data ruangan tertentu; satu run dan satu grid per kasus; bukan validasi terhadap pengukuran. Status di matriks: "Tidak cocok untuk laju pembersihan ruangan ...; antar-model, bukan validasi".

### Diubah
- Seluruh teks (README, kedua notebook, laporan validasi, komentar `config.py`, `docs/`) ditulis ulang dengan bahasa yang lebih wajar. Istilah teknis yang lazim tetap dalam bahasa Inggris. Label status tidak lagi huruf kapital semua, kecuali GAGAL dan LULUS.
- Keputusan U_arc: baseline tetap 500 V sebagai skenario konservatif; rentang 250-500 V dilaporkan sebagai analisis sensitivitas.
- Tahun Sun dkk. disamakan menjadi 2024 (volume LNEE 1102; terbit daring 2023).
- Komentar `k_wall_hf_s` dan rentang k₁ di `config.py` diperbaiki (rentang literatur 1,0-2,6e-19; serapan HF ke permukaan tercatat di uji pemadaman api, tetapi lajunya tidak ada).

## [3.3.2] - 2026-12-19

Catatan sumber saja. **Hasil model tidak berubah.**

### Diubah
- Dullni dkk. ("Feeling the pressure", ABB Review Special Report MV) sekarang dibaca dari teks lengkapnya: 300 V (ZX2, udara, fase-ke-tanah) dan 400 V (kontainer 8 m³) dikonfirmasi, dengan catatan penulis bahwa tegangan terukur belum tentu tegangan busur.
  Ditambahkan di `docs/literatur.md`: kp 0,5 dan 0,75, kp bergantung kerapatan, dan ketelitian ±20 % pada tekanan puncak.
- Kedua sumber rentang U_arc (250-500 V dan 300-400 V) kini dibaca dari teks lengkapnya; keduanya switchgear MV, bukan GIS 150 kV.

## [3.3.1] - 2026-12-19

Catatan sumber saja. **Hasil model tidak berubah.**

### Diubah
- Bjortuft dkk. (CIRED 2005) sekarang dibaca dari teks lengkapnya (bukan hanya ringkasan): rentang 250-500 V dikonfirmasi, tetapi hanya sebagai satu rentang untuk semua bahan dan gas; tidak ada tegangan per bahan.
  Tambahan di `docs/literatur.md`: faktor C 0,6 (Al) vs 0,3 (Cu/baja) dan busur Al yang padam lalu menyala lagi.
- Rujukan Dullni (ABB Review 2014, 300 V dan 400 V) masih belum dibaca dari teks lengkapnya; makalah Dullni yang diunggah (interrupter vakum, ISDEIV) tidak relevan untuk busur di SF6.

## [3.3.0] - 2026-12-18

Basis literatur untuk masukan tipikal. Masukan simulasi tetap nilai tipikal literatur, bukan data lokasi GIS 150 kV Kota Pekanbaru. **Hasil skenario S1-S4 dan Monte Carlo utama tidak berubah**
(baseline $U_{arc}$ 500 V dan G 600 nmol/J tetap; hanya komentar sumbernya yang berubah).

### Ditambahkan
- `validation/cases/literatur.py`: V6 tegangan busur vs rentang literatur MV 250-500 V; V7 yield G vs yield SOF2 yang dilaporkan (90-650 nmol/J) dan cek orde besaran uji Baker; V8 verifikasi numerik
  model ruangan vs solusi pencampuran sempurna (kesetimbangan massa, peluruhan exp(-ach t)); V9 perbandingan dengan Sun dkk. (2024).
- Data: `validation/data/literatur_yield_sof2.csv`, `sun2024_fig6_baca_kasar.csv` (nilai dibaca kasar dari gambar, tidak didigitalisasi).
- `validation/criteria.json`: kriteria V6-V9. Kriteria ditulis sebelum kode V6-V9 dijalankan, tetapi angka dasar Sun dkk. dan rentang yield sudah dibaca sebelumnya (dicatat di `_catatan`).
- Matriks validasi: empat baris baru. Tetap tidak ada submodel berstatus tervalidasi; model ruangan hanya terverifikasi secara numerik dan masuk akal terhadap satu uji dengan volume ambigu.
- 9 tes baru (65 total) di `tests/test_validation_literatur.py`.
- Notebook 02: bagian 8-11 (V6-V9) dan dua gambar baru (`v7_yield_literatur.png`, `v9_sun2024.png`).

### Diubah
- Rentang $U_{arc}$ Monte Carlo validasi: (250, 350, 500) V, bersumber dari uji switchgear MV; rentang lama (100, 200, 500) V dipertahankan sebagai pembanding (`u_arc_v_gorenc`).
- Komentar `config.py`: baseline 500 V = batas atas rentang literatur; G = 600 nmol/J berada di ujung atas rentang yield.
- Tidak dikerjakan (keputusan penulis): kopling tekanan-pelepasan dan penggunaan data lokasi Pekanbaru.

## [3.2.0] - 2026-12-18

Penambahan data validasi. **Model konsekuensi tidak berubah** (hasil skenario dan Monte Carlo identik dengan 3.1.0).

### Ditambahkan
- Kurva tekanan P1 terukur dan hitung Fig. 7 a-d (Gorenc dkk., 2018) hasil digitalisasi: `validation/data/gorenc2018_fig7_curves.csv`, `gorenc2018_fig7_calibration.json`,
  skrip `validation/tools/digitize_fig7.py` (gambar sumber tidak disimpan di repositori) dan gambar pemeriksaan `validation/results/fig7_digitasi_cek.png`.
- Tekanan awal per uji (`p_initial_test1..4`) di `gorenc2018_setup.csv`.
- Kasus validasi `case_pressure_curves` (V2b): puncak digitalisasi cocok Tabel IV (maks selisih 0,03 MPa), tekanan terus naik setelah busur padam pada uji dengan *disc* tertutup,
  dan kp yang dibaca dari jendela tertutup (daya konstan) konsisten antar uji untuk Cu (selisih 23 %) tetapi tidak untuk Al (60 %). Kriteria baru di `criteria.json`
  (`curve_digitization_peak_tol_mpa`, `curve_kp_spread_max`); status matriks: kalibrasi, bukan validasi gas.
- Total 56 uji `pytest` (5 baru). Bagian 4b di `notebooks/02_verifikasi_validasi.ipynb`, bagian 3a di `VALIDATION_REPORT.md`, dan `tests/test_digitizer.py` (gambar sintetis dengan jawaban diketahui).

### Dikoreksi (catatan)
- Pembacaan kp tersirat dari rumus ruang tertutup pada uji 1-2 berselisih 9-13 % dari kp makalah; kurva makalah dengan kp 0,9 pada uji 1 berhenti di sekitar 0,34 MPa, sedangkan rumus sederhana memberi 0,38 MPa.
  Jadi rumus (κ−1)·kp·E/V hanya aproksimasi model makalah, bukan reproduksinya.

## [3.1.0] - 2026-12-18

Perubahan struktur repositori. **Hasil model utama identik dengan v3.0** (diuji oleh `tests/test_regression_v1.py`).

### Ditambahkan
- Paket `src/sf6gis/` (config, engine, toxicology, montecarlo, analysis, checks, pressure) menggantikan kode di dalam sel notebook.
- `tests/`: 51 uji `pytest` (verifikasi numerik, regresi terhadap v1/v3, Monte Carlo, kasus validasi).
- `validation/`: kasus validasi Gorenc dkk. (2018) dengan data bersumber, kriteria penerimaan, skrip `run_all.py`, dan `VALIDATION_REPORT.md` yang dibuat otomatis.
- `notebooks/02_verifikasi_validasi.ipynb`.
- Parameter baru `t_release_delay_s` (jeda pelepasan gas; default 0 = perilaku v3) dan `u_arc_range` pada Monte Carlo (aliran acak terpisah; default tidak dipakai).
- `docs/literatur.md`, `CITATION.cff`, `.gitignore`, alur kerja GitHub Actions.

### Diubah
- `notebooks/01_model_utama.ipynb` memakai paket `src/` (sel pertama meng-*clone* repositori bila dijalankan di Colab).
- Notebook mandiri v3.0 dipindah ke `notebooks/legacy/` dan dibekukan.

### Temuan validasi (lihat `validation/VALIDATION_REPORT.md`)
- Energi busur model (U = 500 V) 2,5–5,1 kali energi uji Gorenc dkk. pada arus dan durasi sama: status GAGAL (konservatif).
- Keluaran ruangan hampir tidak sensitif terhadap diameter lubang, Cd, dan jeda disc.
- Tidak ada submodel yang berstatus tervalidasi; konsentrasi gas di ruangan belum punya data pembanding.

## [3.0.0] - 2026-12-04

Notebook mandiri (satu berkas) dengan satu sel `CONFIG`, persamaan, asumsi, batasan, delapan uji verifikasi, uji konsistensi literatur, versi pustaka tercatat,
*seed* tetap, dan *export* hasil.

### Diperbaiki
- Pasangan satuan konstanta probit HF: konstanta Bevi `A = −8,62` dan CCPS `A = −25,87` berbasis ppm, tetapi v1 memasangkannya dengan mg/m³.
  Efek gabungan dengan penggantian probit SO₂ pada fatalitas S4 (30 menit): Bevi 2,28 % → 4,44 %; CCPS 13,73 % → 33,48 %.

### Ditambahkan
- Probit HF RIVM (2018, *interim*) dan turunan AEGL (n = 2) sebagai pembanding; probit SO₂ Bevi.
- Screening SOF₂ dan S₂F₁₀, inventori terhadap kriteria IEEE C37.122.3-2024, pemeriksaan asfiksia.

## [1.0.0]

Model awal (notebook tunggal). Fisika (blowdown, hidrolisis, Monte Carlo) tidak berubah sampai v3.
