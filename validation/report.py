"""Pembuat VALIDATION_REPORT.md dari tabel hasil (angka tidak diketik tangan)."""
from __future__ import annotations

import pandas as pd


def _fmt(v) -> str:
    if isinstance(v, (bool,)):
        return "ya" if v else "tidak"
    if isinstance(v, float):
        if v != v:
            return "-"
        if v == 0:
            return "0"
        return f"{v:.3g}" if abs(v) < 0.01 else f"{v:,.2f}".replace(",", "")
    return str(v)


def md_table(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    lines = ["| " + " | ".join(str(c) for c in cols) + " |", "| " + " | ".join(["---"] * len(cols)) + " |"]
    for _, r in df.iterrows():
        lines.append("| " + " | ".join(_fmt(r[c]) for c in cols) + " |")
    return "\n".join(lines)


def _fds_block(lit: dict, criteria: dict) -> str:
    t, acc = lit["fds_tbl"], criteria["room_data_acceptance"]
    lo, hi = t.iloc[0], t.iloc[1]
    cols = ["Kasus", "Puncak zona bawah FDS (ppm)", "Puncak zona bawah model (ppm)", "Zona bawah di 600 s, FDS (ppm)",
            "Zona bawah di 600 s, model (ppm)", "Zona bawah di 3600 s, FDS (ppm)", "Zona bawah di 3600 s, model (ppm)",
            "Waktu < 1000 ppm, FDS (s)", "Waktu < 1000 ppm, model (s)"]
    met = ["Kasus", "FB", "NMSE", "FAC2", "r", "Jumlah titik", "Lolos FB dan NMSE"]
    eps = ["Kasus", "eps terbaik (NMSE)", "eps rentang (NMSE <= 2x terbaik)", "NMSE di eps terbaik"]
    return f"""### V11 Model ruangan dibandingkan dengan FDS (gas pasif SF₆)

Perbandingan antar-model, bukan validasi. FDS 6.11.1 (CFD) menghitung SF₆ sebagai gas pasif di ruangan yang sama (volume {2860.32:g} m³, 50 x 45 x 20 sel)
dengan laju lepas SF₆ dari ODE tangki yang sama dan ventilasi seimbang yang sama (0,79 m³/s lalu 4,77 m³/s setelah 120 s). Kimia SF₄, SOF₂, HF dan SO₂ tidak dihitung di FDS,
jadi yang diperiksa hanya pencampuran dan ventilasi. Hanya posisi exhaust yang berbeda: dekat lantai (`low`) dan di langit-langit (`high`).
Dua posisi itu dipilih sebagai dua kasus ekstrem, bukan data ruangan tertentu. Keluaran FDS ada di `validation/data/fds/`; input dan skripnya di `validation/fds/`.
Model dibandingkan pada zona bawah (f_strat = 0,25, sama dengan lima lapisan terbawah FDS dari dua puluh). Tiap run FDS hanya satu kali, tanpa uji kepekaan grid.

{md_table(t[cols].round(1))}

Metrik (pada titik waktu ketika FDS di atas 1 % puncaknya; FB positif berarti model lebih rendah dari FDS, negatif berarti lebih tinggi):

{md_table(t[met].round(2))}

Kriteria: |FB| <= {acc['abs_fb_max']:g} dan NMSE <= {acc['nmse_max']:g} (`room_data_acceptance`, tidak diubah). Kedua kasus tidak lolos.

Status: **{lit['fds_status']}**.

Yang terlihat:

* **Puncak zona bawah cocok** (rasio model/FDS {lo['Rasio puncak model/FDS']:.2f} dan {hi['Rasio puncak model/FDS']:.2f}). Itu wajar: puncak ditentukan oleh massa yang dilepas dan tinggi zona, belum oleh ventilasi.
* **Laju pembersihan tidak cocok, dan arahnya berlawanan.** Dengan exhaust dekat lantai FDS membersihkan zona bawah jauh lebih cepat daripada model (di bawah 1000 ppm pada {lo['Waktu < 1000 ppm, FDS (s)']:.0f} s di FDS dan {lo['Waktu < 1000 ppm, model (s)']:.0f} s di model).
  Dengan exhaust di langit-langit, zona bawah di FDS hampir tidak terbersihkan ({hi['Zona bawah di 3600 s, FDS (ppm)']:.0f} ppm di 3600 s, model {hi['Zona bawah di 3600 s, model (ppm)']:.0f} ppm).
* Model memakai satu ACH untuk seluruh ruangan, sehingga hanya sebagian aliran exhaust yang efektif menguras zona bawah. Itu tidak bergantung pada letak exhaust, sedangkan pada FDS sangat bergantung.
  Bila ACH dikalikan faktor efektivitas ε dan dicari ε yang meminimalkan NMSE zona bawah, hasilnya ε ≈ {lo['eps terbaik (NMSE)']:.1f} untuk exhaust dekat lantai dan ε ≈ {hi['eps terbaik (NMSE)']:.2f} untuk exhaust di langit-langit (selisih sekitar {lo['eps terbaik (NMSE)'] / hi['eps terbaik (NMSE)']:.0f} kali):

{md_table(t[eps].round(3))}

  ε di sini adalah **kalibrasi ke FDS pada dua konfigurasi hipotetis**, hanya untuk menunjukkan besarnya ketergantungan pada letak exhaust. Nilainya tidak dipakai di model.
  Model dasar, skenario S1-S4 dan Monte Carlo tidak diubah.
* **Titik 1,6 m (tinggi orang).** Titik ini di atas zona bawah (1,3 m), deret FDS-nya berisik, dan rasio dosisnya ({lo['Rasio dosis model/FDS di 1,6 m']:.0f} untuk `low` dan {hi['Rasio dosis model/FDS di 1,6 m']:.2f} untuk `high`)
  sangat bergantung pada konfigurasi. Angka itu tidak dipakai sebagai kesimpulan.

Batasan: konsentrasi di ruangan hanya dibandingkan dengan FDS pada dua konfigurasi hipotetis, belum dengan pengukuran. FDS sendiri belum divalidasi untuk ruangan ini, hanya satu grid, satu run per kasus.
Kesimpulan yang bisa ditarik: laju pembersihan konsentrasi ruangan di model peka terhadap letak exhaust dan tidak dapat diandalkan sebagai angka tunggal.

"""


def build_report(meta: dict, matrix: pd.DataFrame, energy: pd.DataFrame, energy_status: str, kp: pd.DataFrame, kp_status: str,
                 inv: pd.DataFrame, inv_status: str, sens: pd.DataFrame, sens_status: str, mc_cmp: pd.DataFrame,
                 criteria: dict, curves: pd.DataFrame | None = None, curve_mat: pd.DataFrame | None = None,
                 curve_status: str = "", lit: dict | None = None, mc_cmp_g: pd.DataFrame | None = None) -> str:
    u = energy["U efektif uji (V)"]
    r = energy["Rasio E model/uji"]
    n_valid = int(matrix["Status"].str.lower().str.startswith("tervalidasi").sum())
    sens_show = sens[["Skenario", "Varian", "tau choked (s)", "Peak HF (ppm)", "Perubahan Peak HF (%)", "Pf 30m BEVI (%)",
                      "Pf 30m CCPS (%)", "Pf 30m AEGL-n2 (%)"]]
    gorenc_mc_block = ""
    if mc_cmp_g is not None:
        gorenc_mc_block = (f"\nSebagai pembanding, rentang yang diturunkan dari U efektif Gorenc (GIS 145 kV), {meta['u_arc_range_gorenc']} V "
                           f"(modus 200 V adalah asumsi):\n\n{md_table(mc_cmp_g)}\n")
    lit_section = ""
    if lit is not None:
        fds_block = _fds_block(lit, criteria) if "fds_tbl" in lit else ""
        h = lit["hyd_tbl"]
        sun_met = lit["sun_met"]
        m250 = sun_met.iloc[0]
        acc = criteria["room_data_acceptance"]
        lit_section = f"""## 7. Bukti dari literatur dan perbandingan dengan CFD (V6 sampai V11)

Masukan memakai nilai tipikal dari literatur, bukan data lokasi. Kriteria ada di `validation/criteria.json` dan ditulis sebelum kasusnya dijalankan.

### V6 Tegangan busur

{md_table(lit['u_tbl'])}

Status: **{lit['u_status']}**. Kedua sumber MV di atas adalah uji switchgear MV. Busur di GIS 150 kV lebih panjang dan bisa bertegangan lebih tinggi,
sedangkan U efektif Gorenc justru lebih rendah dari rentang MV. Baseline 500 V ada di batas atas, jadi energi busurnya konservatif.

### V7 Yield dekomposisi

{md_table(lit['y_tbl'])}

{md_table(lit['y_sum'])}

Sebagai cek orde besaran dipakai satu uji (Baker, 15 kA, 133 ms, SOF₂ sampai 2 % vol di bejana 120 L, dikutip lewat Chu 1986). U busur dan tekanan gas
di uji itu tidak diketahui, jadi dipakai rentang U literatur dan 1-4 bar absolut (asumsi):

{md_table(lit['baker'])}

Status: **{lit['y_status']}**. Yield bergantung pada elektroda (Al sekitar 3-5 kali Cu) dan arus, jadi satu nilai G hanya mewakili elektroda Al.
Yield HF dan SO₂ yang diukur langsung tidak ditemukan. Di dalam busur keduanya hanya berupa jejak dan dianggap hasil hidrolisis, jadi jalur
hidrolisis cocok secara kualitatif tetapi belum ada angkanya. Hasil uji Baker sendiri baru diketahui dari abstrak dan kutipan Chu.

### V8 Verifikasi model ruangan

{md_table(lit['room_sum'])}

{md_table(lit['room_tbl'])}

Status: **{lit['room_status']}**. Ini menunjukkan ODE ruangan menghitung solusi pencampuran sempurna dengan benar (kesetimbangan massa, dan peluruhan exp(-ach·t)
seperti di Appendix A FESHM 4240). Ini tidak menunjukkan bahwa pencampuran sempurna cocok untuk ruangan nyata. FESHM sendiri mengingatkan agar stratifikasi tidak dipakai untuk mengurangi risiko.

### V9 Cek terhadap Sun dkk. (2024)

{md_table(lit['sun_tbl'])}

Status: **{lit['sun_status']}**. Volume ruang di makalah tidak konsisten (250 m³ di bagian 2.1, 15,8 m³ di bagian 3.1). Debit 500 m³/jam adalah
pemulihan SF₆ lewat perangkat, bukan pengenceran dengan udara segar. Nilai teramati dibaca kasar dari gambar (tidak didigitalisasi).
Hanya satu uji di satu ruangan, jadi ini sekadar cek orde besaran.

Ukuran standar untuk dua titik itu (30 dan 40 menit), hanya sebagai informasi karena terlalu sedikit titik untuk dinilai dengan kriteria ASTM:

{md_table(sun_met)}

Untuk V = 250 m³, FB = {m250['FB']:.2f} (negatif berarti model lebih tinggi dari pengukuran) dan FAC2 = {m250['FAC2']:.1f}. Kriteria pass/fail V9 tetap faktor 3
seperti yang ditulis di `criteria.json`.

### V10 Konstanta hidrolisis

{md_table(h)}

Cek numerik: dengan ventilasi nol dan k2 = 0, SF₄ harus meluruh sebagai exp(-k1·n_H2O·t) setelah pelepasan selesai.

{md_table(lit['hyd_dtbl'])}

Status: **{lit['hyd_status']}**.

Artinya, di ruangan 30 °C dan RH 75 %, SF₄ terhidrolisis dalam hitungan detik (waktu paruh {h['Waktu paruh di ruangan (s)'].iloc[0]:.1f} s),
sedangkan SOF₂ di fasa gas hampir tidak bereaksi (waktu paruh {h['Waktu paruh di ruangan (s)'].iloc[1] / 3600:.0f} jam). Jadi pada skenario dasar,
HF di ruangan hampir seluruhnya berasal dari SF₄, dan SOF₂ tetap SOF₂ selama kejadian. Nilai k2 tinggi ({h['Nilai (cm3/s)'].iloc[2]:.0e} cm³/s) yang dipakai di S3, S4
dan ujung atas Monte Carlo tidak punya sumber terukur. Nilai itu mewakili kemungkinan hidrolisis di permukaan lembap atau di aerosol, yang belum ada angkanya.
Karena itu S3, S4 dan ekor atas Monte Carlo sebaiknya dibaca sebagai "kalau hidrolisis di permukaan cepat", bukan sebagai prediksi.
Pembagian awal SF₄ dan SOF₂ (alpha_sf4 = 0,5, rentang 0,2-0,8 di Monte Carlo) juga asumsi, dan langsung menentukan besar HF.
Konstanta k1 diukur pada 350 K dan k2 pada 298 K; ketergantungan suhu tidak dikoreksi.

{fds_block}"""
    curve_section = ""
    if curves is not None and curve_mat is not None:
        cd = curves[["Uji", "Elektroda", "P awal (MPa abs)", "dP puncak digitalisasi (MPa)", "dP Tabel IV (MPa)", "Selisih (MPa)",
                     "Digitalisasi cocok Tabel IV", "Jendela tertutup (s)", "dP di akhir jendela (MPa)",
                     "Kenaikan setelah busur padam (MPa)", "kp jendela (daya konstan)", "kp makalah (Fig. 7)"]]
        after = curves.dropna(subset=["Kenaikan setelah busur padam (MPa)"])
        cu = curve_mat[curve_mat["Elektroda"] == "Cu"].iloc[0]
        al = curve_mat[curve_mat["Elektroda"] == "Al"].iloc[0]
        curve_section = f"""
## 3a. Kurva tekanan terukur Fig. 7 (digitalisasi)

Kurva P1 terukur dan hasil hitung di Fig. 7 a-d didigitalisasi (`validation/tools/digitize_fig7.py`, data di `validation/data/gorenc2018_fig7_curves.csv`,
pengecekan visual di `validation/results/fig7_digitasi_cek.png`). Ketelitian dasarnya 1 piksel (0,002 s dan 0,002-0,006 MPa). Status: **{curve_status}**.

{md_table(cd)}

* **Digitalisasi:** puncak P1 dikurangi tekanan awal cocok dengan ΔP di Tabel IV dalam {curves['Selisih (MPa)'].abs().max():.3f} MPa (kriteria {criteria['curve_digitization_peak_tol_mpa']:g} MPa).
* **Tekanan masih naik setelah busur padam** pada uji yang *disc*-nya masih tertutup: +{after['Kenaikan setelah busur padam (MPa)'].iloc[0]:.2f} MPa (uji {int(after['Uji'].iloc[0])}) dan
  +{after['Kenaikan setelah busur padam (MPa)'].iloc[1]:.2f} MPa (uji {int(after['Uji'].iloc[1])}). Jadi ΔP di akhir busur lebih kecil dari ΔP puncak di Tabel IV, dan kp yang dihitung
  dengan rumus ruang tertutup dari ΔP puncak tergantung pada kapan tekanan dibaca.
* **kp per jendela tertutup** (dari awal sampai yang lebih kecil antara durasi busur dan waktu buka *disc*, daya busur dianggap konstan, asumsi kasar): Cu uji {cu['Uji']}: {cu['kp jendela']}
  (selisih {cu['Selisih relatif antar uji'] * 100:.0f} %, kriteria {criteria['curve_kp_spread_max'] * 100:.0f} %, {'lolos' if cu['Dalam kriteria transfer'] else 'tidak lolos'});
  Al uji {al['Uji']}: {al['kp jendela']} (selisih {al['Selisih relatif antar uji'] * 100:.0f} %, {'lolos' if al['Dalam kriteria transfer'] else 'tidak lolos'}).
  kp dari makalah: Cu {cu['kp makalah']}, Al {al['kp makalah']}.
* **Artinya:** kp dari makalah konsisten antar uji untuk material yang sama (Cu {cu['kp makalah']}; Al {al['kp makalah']}), dan makalah mencocokkan seluruh kurva dengan model pelepasan ke enklosur.
  Dari jendela tertutup dengan daya konstan, kp Cu ({cu['kp jendela']}) {'lolos' if cu['Dalam kriteria transfer'] else 'tidak lolos'} kriteria tetapi lebih rendah dari kp makalah,
  dan kp Al ({al['kp jendela']}) {'lolos' if al['Dalam kriteria transfer'] else 'tidak lolos'}. Pada uji 4 tekanan masih naik dari {curves['dP di akhir jendela (MPa)'].iloc[3]:.2f} MPa saat *disc* terbuka (0,18 s)
  sampai {curves['dP puncak digitalisasi (MPa)'].iloc[3]:.2f} MPa di akhir busur, jadi daya busur tidak konstan (atau energi masih masuk ke gas) dan hanya sebagian energi yang masuk ke jendela.
  Data ini tidak cukup untuk memindahkan kp antar jenis gangguan pada Al tanpa profil daya busur terhadap waktu. Ini hanya soal tekanan; model konsekuensi ini tidak memakai kp.
"""
    return f"""# Laporan Validasi (dibuat otomatis oleh `validation/run_all.py`)

* Versi paket: `{meta['version']}` | seed Monte Carlo: {meta['seed']} | N Monte Carlo: {meta['n_mc']}
* Python {meta['python']}, numpy {meta['numpy']}, scipy {meta['scipy']}, pandas {meta['pandas']}
* Dibuat (UTC): {meta['waktu_utc']}
* Data acuan ada di `validation/data/` (tiap baris menyebut sumber dan halaman). Kriteria ada di `validation/criteria.json`.

> **Baca ini dulu.** Satu-satunya makalah pengukuran GIS yang dipakai di sini (Gorenc dkk., 2018) memuat energi busur, kenaikan tekanan,
> waktu buka *bursting disc*, dan massa erosi elektroda. Tidak ada pengukuran HF, SO₂, SOF₂ atau konsentrasi di ruangan.
> Dari literatur lain ditambahkan rentang tegangan busur (switchgear MV), rentang yield SOF₂, konstanta hidrolisis, verifikasi numerik model ruangan,
> dan satu cek terhadap data tracer (Sun dkk., 2024). Semua masukan simulasi memakai nilai tipikal dari literatur, bukan data GIS 150 kV Kota Pekanbaru.
> Hasilnya: **{n_valid} dari {len(matrix)} submodel berstatus tervalidasi**. Laporan ini mencatat apa yang bisa dan tidak bisa diperiksa,
> termasuk yang tidak lolos. Kalibrasi parameter ke data yang sama tidak dihitung sebagai validasi.

## 1. Matriks validasi

{md_table(matrix)}

Catatan tentang kriteria: {criteria['_catatan']}

## 2. Energi busur dan tegangan busur (V1)

Model memakai E = U·I·t dengan U = {energy['U_arc model (V)'].iloc[0]:.0f} V. Untuk arus dan durasi yang sama dengan tiap uji, energi model
**{r.min():.2f}-{r.max():.2f} kali** energi uji (kriteria: dalam faktor {criteria['arc_energy_ratio_factor']:g}). Tegangan efektif uji
E/(I·t) adalah {u.min():.0f}-{u.max():.0f} V. Status: **{energy_status}**.

{md_table(energy)}

Artinya, baseline 500 V adalah asumsi skenario yang konservatif terhadap data ini, bukan nilai yang didukung data. Makalah menyebut sumber
tegangan uji dibatasi sekitar 600 V (celah awal 3-4 mm) dan menyatakan uji tipe bisa mencapai energi hingga sepuluh kali lebih besar,
jadi 99-199 V bukan batas atas fisik untuk busur gangguan nyata. Pengaruh pilihan U_arc terhadap keluaran dihitung di bagian 6.

## 3. Kenaikan tekanan dan faktor kp (V2)

Rumus ruang tertutup untuk gas ideal, ΔP = (κ−1)·kp·E/V (Gorenc dkk., pers. 2-3), dibalik untuk mencari kp dari ΔP terukur (`src/sf6gis/pressure.py`).
Status: **{kp_status}**.

{md_table(kp)}

Artinya: untuk uji 1-2, kp yang tersirat berselisih {abs(kp['Selisih relatif'].iloc[0]) * 100:.0f} % dan {abs(kp['Selisih relatif'].iloc[1]) * 100:.0f} % dari kp
hasil kecocokan makalah, jadi pembacaan Tabel IV dan rumusnya konsisten dengan makalah. Tetapi puncak tekanan uji 1-2 ada di sekitar tekanan pecah *disc*,
dan di uji 3-4 *disc* terbuka sebelum busur padam, sehingga kp tersirat hanya batas bawah. kp adalah parameter hasil kecocokan per uji
(Cu {kp['kp makalah (Fig. 7)'].iloc[0]:g}, Al {kp['kp makalah (Fig. 7)'].iloc[1]:g}); model konsekuensi ini tidak memprediksinya.

{curve_section}
## 4. Inventori produk dekomposisi (V3)

Makalah tidak melaporkan analisis gas. Tabel ini hanya menunjukkan orde besar G·E dibandingkan isi SF₆ kompartemen uji (0,6 MPa, 0,3 m³; sekitar
{inv['N SF6 kompartemen (mol)'].iloc[0]:.1f} mol pada suhu baseline), kriteria IEEE "heavily arced" (1 % mol), dan hipotesis ilustrasi bahwa Al yang tererosi
mengonsumsi SF₆ lewat 2 Al + 3 SF₆ → 2 AlF₃ + 3 SF₄ (stoikiometri disederhanakan; fraksi Al yang bereaksi tidak dilaporkan). Status: **{inv_status}**.

{md_table(inv)}

## 5. Parameter pelepasan: diameter lubang, Cd, jeda disc (V4)

Model memakai d = 50 mm dan Cd = 0,61 (asumsi). Makalah memberi luas *disc* 0,009 m² (d setara sekitar 107 mm), Cd hasil kecocokan 0,7, dan waktu buka *disc*
0,18-0,65 s. Varian-varian ini dijalankan sebagai sensitivitas pada skenario S2 dan S4 (bukan kalibrasi). Status: **{sens_status}**.

{md_table(sens_show)}

Artinya: kompartemen kosong dalam hitungan detik (τ), sedangkan puncak HF di ruangan terbentuk dalam hitungan menit lewat pengenceran dan hidrolisis.
Karena itu diameter lubang, Cd, dan jeda *disc* hampir tidak memengaruhi keluaran ruangan. Ini temuan sensitivitas, bukan bukti bahwa nilai-nilainya benar.

## 6. U_arc sebagai rentang di Monte Carlo (V5)

Monte Carlo utama memakai U_arc = 500 V (batas atas rentang literatur MV). Di bawah ini U_arc diambil dari distribusi segitiga
{meta['u_arc_range']} V (rentang literatur MV; modus 350 V adalah pilihan penulis), dengan aliran acak terpisah dan sampel masukan lain yang identik.

{md_table(mc_cmp)}
{gorenc_mc_block}
Kolom kiri adalah Monte Carlo utama. Selisih antar kolom menunjukkan seberapa jauh pilihan U_arc menggeser probabilitas pelampauan.
Rentang MV berasal dari uji switchgear MV, bukan dari pengukuran gangguan GIS 150 kV. Keputusan untuk model ini: baseline tetap 500 V sebagai skenario konservatif,
dan rentang 250-500 V dilaporkan sebagai analisis sensitivitas.
{lit_section}## 8. Yang belum bisa divalidasi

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
`room_data_acceptance` di `criteria.json`: r >= {criteria['room_data_acceptance']['r_min']}, kemiringan {criteria['room_data_acceptance']['slope_range'][0]}-{criteria['room_data_acceptance']['slope_range'][1]},
NMSE <= {criteria['room_data_acceptance']['nmse_max']}, |FB| <= {criteria['room_data_acceptance']['abs_fb_max']}.

Hal lain yang masih asumsi: probit (konsistensi dengan sumbernya diperiksa di notebook 01, bagian 3, bukan terhadap kejadian nyata), serta volume, massa SF₆, tekanan, dan geometri lubang
untuk GIS 150 kV Kota Pekanbaru.
"""
