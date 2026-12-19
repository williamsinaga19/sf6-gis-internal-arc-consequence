# Benchmark FDS untuk model ruangan

Folder ini berisi input FDS yang dibuat langsung dari model (`config.py` dan `engine.py`), pengecek sintaks, dan skrip pembanding hasil. Tujuannya satu: melihat seberapa baik asumsi dua zona (zona bawah = 25 % volume, tercampur sempurna) cocok dengan CFD pada skenario yang sama.

Ini **perbandingan antar-model**, bukan validasi terhadap pengukuran. FDS tidak punya data eksperimen untuk kasus ini, jadi kecocokan dengan FDS tidak membuktikan konsentrasi HF/SO₂/SOF₂ benar. Yang bisa diuji hanya pencampuran dan ventilasi.

## Yang disamakan dan yang tidak

| Hal | Model | Input FDS |
|---|---|---|
| Volume ruangan | 2860,32 m³ | kotak 25 × 22 × 5,2006 m (volume sama persis) |
| Laju lepas SF₆ | ODE tangki (orifice gas nyata, CCPS) × fraksi SF₆ gas tangki | tabel `LEAK RAMP` dari ODE yang sama; massa total dicek terhadap ODE (selisih < 0,5 %) |
| Ventilasi | 1 ACH, lalu 6 ACH setelah 120 s | exhaust dan supply seimbang, 0,795 m³/s lalu 4,767 m³/s (naik 120 → 121 s) |
| Suhu | 30 °C | `TMPA = 30` |
| Zat | SF₆ dan produk | hanya SF₆, sebagai gas pasif |
| Posisi pelepasan | tidak dimodelkan | dinding timur GIS, tinggi 1,04–1,56 m |
| Luas lubang | orifice 50 mm | 0,5085 m² (lubang 50 mm tidak bisa diresolusi sel 0,26–0,5 m) |
| Suhu gas lepas | isotermal | sama dengan udara ruangan (tidak ada jet dingin) |

Kimia (SF₄, SOF₂, HF, SO₂) tidak dihitung di FDS. Karena produk-produk itu diperlakukan sebagai gas pasif di model (hanya hidrolisis dan serapan dinding yang berbeda), pola pencampuran SF₆ dipakai sebagai wakilnya.

Dua kasus dibuat:

* `sf6_room_low`: exhaust di dinding timur dekat lantai.
* `sf6_room_high`: exhaust di langit-langit.

Kedua posisi dipilih sebagai dua kasus ekstrem untuk melihat seberapa besar letak exhaust mengubah hasil. Keduanya bukan data ruangan GIS tertentu, dan model sendiri tidak punya geometri.

## Cara pakai

1. Cek versi FDS: jalankan `fds` tanpa argumen dan lihat baris versinya. Input ditulis untuk FDS 6.9.1 dan dicek terhadap tabel parameter manual 6.9.1. `SPATIAL_STATISTIC` baru ada di FDS 6.7 ke atas; kalau versi Anda lebih lama, kabari dulu.
2. (Opsional) buat ulang input: `python validation/fds/make_fds_input.py`, lalu `python validation/fds/check_fds_input.py validation/fds/inputs/*.fds`. Kedua perintah dijalankan dari akar repositori.
3. Jalankan FDS pada tiap berkas, di folder kerja sendiri:

   ```
   fds sf6_room_low.fds
   fds sf6_room_high.fds
   ```

   Satu mesh (45 000 sel), tanpa MPI. Waktu jalan belum diukur; perkiraan kasar puluhan menit per kasus pada satu inti.
4. Bandingkan: `python validation/fds/compare_fds.py <folder_keluaran_fds>`. Skrip membaca `sf6_room_low_devc.csv` dan `sf6_room_high_devc.csv` dan menulis tabel, gambar, dan ringkasan JSON ke `validation/fds/results/`.

Berkas FDS yang perlu dikirim balik bila ada masalah: `*.out` (log), `*_devc.csv`, `*_mass.csv`.

## Cara membaca hasil

* Zona bawah FDS = rata-rata horizontal dari N lapisan terbawah (N = f × 20, lapisan setebal 0,26 m). Dibandingkan dengan konsentrasi zona bawah model untuk beberapa nilai f.
* FB, NMSE, FAC2, dan r dari `validation/metrics.py`, dengan FDS sebagai acuan (obs) dan model sebagai prediksi. FB > 0 berarti model memprediksi lebih rendah dari FDS.
* `orang`: titik di 1,6 m dibandingkan dengan zona bawah model. Rasio puncak dan dosis di atas 1 berarti model konservatif untuk orang di ruangan.
* `f_terbaik_menurut_NMSE_zona`: f yang paling cocok dengan FDS. Bila jauh dari 0,25 (rentang Monte Carlo 0,20–0,50), asumsi f_strat perlu ditinjau.
* Perbandingan memakai titik waktu di mana nilai FDS di atas 1 % puncaknya.

## Batasan

* Balok GIS di FDS memakan sekitar 5 % luas lantai (3 % volume ruangan), seluruhnya di zona bawah. Model tidak mengurangi volume ini dari zona bawah, dan rata-rata lapisan FDS tidak dikoreksi untuknya.
* Hanya satu geometri dan satu posisi lubang. Ruangan sebenarnya, bukaan, dan aliran udara dari pintu tidak dimodelkan.
* Kecocokan baik di sini tidak berarti model valid untuk ruangan nyata; kecocokan buruk berarti asumsi pencampuran di model perlu dikoreksi.

## Berkas

| Berkas | Isi |
|---|---|
| `make_fds_input.py` | membuat input dari model |
| `check_fds_input.py` | pengecek statis: nama parameter per namelist, rujukan silang, geometri, dan pola salah yang diketahui (MB bersama XB) |
| `fds691_parameters.json` | daftar parameter tiap namelist, diambil dari FDS User Guide 6.9.1, Bab 23 |
| `compare_fds.py` | membaca keluaran FDS dan membandingkan dengan model |
| `inputs/` | input yang sudah dibuat dan `case_summary.json` |
