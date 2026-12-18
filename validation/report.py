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


def build_report(meta: dict, matrix: pd.DataFrame, energy: pd.DataFrame, energy_status: str, kp: pd.DataFrame, kp_status: str,
                 inv: pd.DataFrame, inv_status: str, sens: pd.DataFrame, sens_status: str, mc_cmp: pd.DataFrame,
                 criteria: dict, curves: pd.DataFrame | None = None, curve_mat: pd.DataFrame | None = None,
                 curve_status: str = "", lit: dict | None = None, mc_cmp_g: pd.DataFrame | None = None) -> str:
    u = energy["U efektif uji (V)"]
    r = energy["Rasio E model/uji"]
    n_valid = int((matrix["Status"] == "TERVALIDASI").sum())
    sens_show = sens[["Skenario", "Varian", "tau choked (s)", "Peak HF (ppm)", "Perubahan Peak HF (%)", "Pf 30m BEVI (%)",
                      "Pf 30m CCPS (%)", "Pf 30m AEGL-n2 (%)"]]
    gorenc_mc_block = ""
    if mc_cmp_g is not None:
        gorenc_mc_block = (f"\nSebagai pembanding, rentang berbasis U efektif Gorenc (GIS 145 kV) {meta['u_arc_range_gorenc']} V "
                           f"(modus 200 V = asumsi):\n\n{md_table(mc_cmp_g)}\n")
    lit_section = ""
    if lit is not None:
        lit_section = f"""## 7. Bukti dari literatur (V6-V9)

Masukan memakai nilai tipikal dari literatur, bukan data lokasi. Kriteria ada di `validation/criteria.json` (ditetapkan sebelum kasus dijalankan).

### V6 Tegangan busur

{md_table(lit['u_tbl'])}

Status: **{lit['u_status']}**. Kedua sumber MV dibaca penuh. Tegangan busur GIS 150 kV yang lebih panjang bisa lebih tinggi,
sedangkan U efektif Gorenc lebih rendah dari rentang MV. Baseline 500 V adalah batas atas, jadi konservatif untuk energi busur.

### V7 Yield dekomposisi

{md_table(lit['y_tbl'])}

{md_table(lit['y_sum'])}

Cek orde besaran terhadap satu uji (Baker, 15 kA, 133 ms, SOF₂ sampai 2 % vol di 120 L, dikutip lewat Chu 1986); U busur dan tekanan gas tidak
diketahui sehingga dipakai rentang U literatur dan 1-4 bar absolut (asumsi):

{md_table(lit['baker'])}

Status: **{lit['y_status']}**. Yield bergantung pada elektroda (Al 3-5 kali Cu) dan arus, jadi satu nilai G hanya mewakili elektroda Al.
Yield HF dan SO₂ langsung tidak ada di literatur yang dibaca: keduanya dilaporkan sangat rendah dalam busur dan dianggap produk hidrolisis,
sehingga jalur hidrolisis konsisten secara kualitatif, belum terkuantifikasi.

### V8 Verifikasi model ruangan

{md_table(lit['room_sum'])}

{md_table(lit['room_tbl'])}

Status: **{lit['room_status']}**. Ini membuktikan ODE ruangan menghitung dengan benar solusi pencampuran sempurna (kesetimbangan massa; peluruhan exp(-ach t),
bentuk yang sama dengan Appendix A FESHM 4240). Itu tidak membuktikan bahwa pencampuran sempurna benar untuk ruangan nyata: FESHM sendiri menyatakan stratifikasi tidak boleh dipakai untuk mengurangi risiko.

### V9 Cek kemasukakalan terhadap Sun dkk. (2024)

{md_table(lit['sun_tbl'])}

Status: **{lit['sun_status']}**. Volume ruang di makalah tidak konsisten (250 m³ di bagian 2.1, 15,8 m³ di bagian 3.1). Debit 500 m³/jam adalah
pemulihan SF₆ lewat perangkat, bukan pengenceran udara segar. Nilai teramati dibaca kasar dari gambar (tidak didigitalisasi) dan
sensor lantai lebih rendah dari prediksi pencampuran sempurna (stratifikasi, pengambilan di dekat lantai). Satu uji, satu ruangan: hanya orde besaran.

"""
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

Kurva P1 terukur dan hitung pada Fig. 7 a-d didigitalisasi (`validation/tools/digitize_fig7.py`, data di `validation/data/gorenc2018_fig7_curves.csv`;
pemeriksaan visual di `validation/results/fig7_digitasi_cek.png`). Ketelitian dasar 1 piksel (0,002 s dan 0,002-0,006 MPa). Status: **{curve_status}**.

{md_table(cd)}

* **Digitalisasi:** puncak P1 dikurangi tekanan awal cocok dengan ΔP Tabel IV dalam {curves['Selisih (MPa)'].abs().max():.3f} MPa (kriteria {criteria['curve_digitization_peak_tol_mpa']:g} MPa).
* **Tekanan terus naik setelah busur padam** pada uji dengan *disc* masih tertutup: +{after['Kenaikan setelah busur padam (MPa)'].iloc[0]:.2f} MPa (uji {int(after['Uji'].iloc[0])}) dan
  +{after['Kenaikan setelah busur padam (MPa)'].iloc[1]:.2f} MPa (uji {int(after['Uji'].iloc[1])}). Jadi ΔP di akhir busur lebih kecil dari ΔP puncak Tabel IV, dan rumus ruang tertutup
  yang memakai ΔP puncak memberi kp yang bergantung pada saat tekanan dibaca.
* **kp per jendela tertutup** (dari awal sampai min(t busur, t buka *disc*), daya busur dianggap konstan, asumsi kasar): Cu uji {cu['Uji']}: {cu['kp jendela']}
  (selisih relatif {cu['Selisih relatif antar uji'] * 100:.0f} %, kriteria {criteria['curve_kp_spread_max'] * 100:.0f} %, {'lolos' if cu['Dalam kriteria transfer'] else 'tidak lolos'});
  Al uji {al['Uji']}: {al['kp jendela']} (selisih {al['Selisih relatif antar uji'] * 100:.0f} %, {'lolos' if al['Dalam kriteria transfer'] else 'tidak lolos'}).
  kp makalah: Cu {cu['kp makalah']}; Al {al['kp makalah']}.
* **Cara membaca:** kp makalah konsisten antar uji dengan material sama (Cu {cu['kp makalah']}; Al {al['kp makalah']}), dan pada kecocokan seluruh kurva makalah memakai model pelepasan ke enklosur.
  Dari jendela tertutup dengan daya konstan, kp Cu ({cu['kp jendela']}) {'lolos' if cu['Dalam kriteria transfer'] else 'tidak lolos'} kriteria transfer tetapi lebih rendah dari kp makalah,
  dan kp Al ({al['kp jendela']}) {'lolos' if al['Dalam kriteria transfer'] else 'tidak lolos'}. Pada uji 4 tekanan masih naik dari {curves['dP di akhir jendela (MPa)'].iloc[3]:.2f} MPa saat *disc* terbuka (0,18 s)
  sampai {curves['dP puncak digitalisasi (MPa)'].iloc[3]:.2f} MPa di akhir busur, jadi daya busur tidak konstan (atau energi masih dilepas ke gas) dan hanya sebagian energi masuk jendela.
  Data ini tidak cukup untuk memindahkan kp antar jenis gangguan untuk Al tanpa profil daya busur terhadap waktu. Ini hanya soal tekanan; model konsekuensi ini tidak memakai kp.
"""
    return f"""# Laporan Validasi (dibuat otomatis oleh `validation/run_all.py`)

* Versi paket: `{meta['version']}` | seed Monte Carlo: {meta['seed']} | N Monte Carlo: {meta['n_mc']}
* Python {meta['python']}, numpy {meta['numpy']}, scipy {meta['scipy']}, pandas {meta['pandas']}
* Dibuat (UTC): {meta['waktu_utc']}
* Data acuan: `validation/data/` (tiap baris menyebut sumber dan halaman). Kriteria: `validation/criteria.json`.

> **Baca ini dulu.** Satu-satunya makalah pengukuran GIS yang dipakai di sini (Gorenc dkk., 2018) memuat energi busur, kenaikan tekanan,
> waktu buka *bursting disc*, dan massa erosi elektroda. Tidak ada pengukuran HF, SO₂, SOF₂ atau konsentrasi ruangan.
> Dari literatur ditambahkan rentang tegangan busur (switchgear MV), rentang yield SOF₂, verifikasi numerik model ruangan, dan satu cek
> kemasukakalan (Sun dkk., 2024). Semua masukan simulasi memakai nilai tipikal literatur, bukan data lokasi GIS 150 kV Kota Pekanbaru.
> Karena itu **{n_valid} dari {len(matrix)} submodel berstatus TERVALIDASI**. Laporan ini mencatat apa yang dapat dan tidak dapat diperiksa,
> termasuk hasil yang gagal. Kalibrasi parameter ke data yang sama tidak boleh disebut validasi.

## 1. Matriks validasi

{md_table(matrix)}

Catatan kriteria: {criteria['_catatan']}

## 2. Energi busur dan tegangan busur (V1)

Model memakai E = U·I·t dengan U = {energy['U_arc model (V)'].iloc[0]:.0f} V. Untuk arus dan durasi yang sama dengan tiap uji, energi model
**{r.min():.2f}-{r.max():.2f} kali** energi uji (kriteria: dalam faktor {criteria['arc_energy_ratio_factor']:g}). Tegangan efektif uji
E/(I·t) adalah {u.min():.0f}-{u.max():.0f} V. Status: **{energy_status}**.

{md_table(energy)}

Cara membaca: baseline 500 V adalah asumsi skenario yang konservatif terhadap data ini, bukan nilai yang didukung data. Makalah menyebut sumber
tegangan uji dibatasi sekitar 600 V (celah awal 3-4 mm) dan menyatakan uji tipe dapat mencapai energi hingga sepuluh kali lebih besar,
jadi 99-199 V bukan batas atas fisik busur gangguan nyata. Dampak pilihan U_arc terhadap keluaran dihitung di bagian 6.

## 3. Kenaikan tekanan dan faktor kp (V2)

Rumus ruang tertutup gas ideal, ΔP = (κ−1)·kp·E/V (Gorenc dkk., pers. 2-3), dibalik untuk membaca kp dari ΔP terukur (`src/sf6gis/pressure.py`).
Status: **{kp_status}**.

{md_table(kp)}

Cara membaca: untuk uji 1-2 kp tersirat berselisih {abs(kp['Selisih relatif'].iloc[0]) * 100:.0f} % dan {abs(kp['Selisih relatif'].iloc[1]) * 100:.0f} % dari kp
hasil kecocokan makalah, sehingga pembacaan Tabel IV dan rumus konsisten dengan makalah. Namun puncak tekanan uji 1-2 berada di sekitar tekanan pecah disc,
dan pada uji 3-4 disc terbuka sebelum busur padam, sehingga kp tersirat hanyalah batas bawah. kp adalah parameter hasil kecocokan per uji
(Cu {kp['kp makalah (Fig. 7)'].iloc[0]:g}, Al {kp['kp makalah (Fig. 7)'].iloc[1]:g}); model konsekuensi ini tidak memprediksinya.

{curve_section}
## 4. Inventori produk dekomposisi (V3)

Makalah tidak melaporkan analisis gas. Tabel ini hanya menunjukkan orde besar G·E terhadap isi SF₆ kompartemen uji (0,6 MPa, 0,3 m³; suhu diasumsikan
{inv['N SF6 kompartemen (mol)'].iloc[0]:.1f} mol pada suhu baseline), kriteria IEEE "heavily arced" (1 % mol), dan hipotesis ilustratif bahwa Al yang tererosi
mengonsumsi SF₆ lewat 2 Al + 3 SF₆ → 2 AlF₃ + 3 SF₄ (stoikiometri penyederhanaan; fraksi Al yang bereaksi tidak dilaporkan). Status: **{inv_status}**.

{md_table(inv)}

## 5. Parameter pelepasan: diameter lubang, Cd, jeda disc (V4)

Model memakai d = 50 mm dan Cd = 0,61 (asumsi). Makalah memberi luas disc 0,009 m² (d setara sekitar 107 mm), Cd hasil kecocokan 0,7, dan waktu buka disc
0,18-0,65 s. Varian-varian ini dijalankan sebagai sensitivitas pada skenario S2 dan S4 (bukan kalibrasi). Status: **{sens_status}**.

{md_table(sens_show)}

Cara membaca: waktu pengosongan kompartemen (τ) hanya detik, sedangkan puncak HF di ruangan terbentuk pada skala menit oleh pengenceran dan hidrolisis.
Karena itu asumsi diameter lubang, Cd, dan jeda disc hampir tidak memengaruhi keluaran ruangan. Ini temuan sensitivitas, bukan bukti bahwa nilai-nilai itu benar.

## 6. U_arc sebagai rentang pada Monte Carlo (V5)

Monte Carlo utama memakai U_arc = 500 V (batas atas rentang literatur MV). Di bawah ini U_arc diambil dari distribusi segitiga
{meta['u_arc_range']} V (rentang literatur MV; modus 350 V pilihan penulis), dengan aliran acak terpisah dan sampel masukan lain identik.

{md_table(mc_cmp)}
{gorenc_mc_block}
Cara membaca: kolom kiri adalah Monte Carlo utama. Selisih kedua kolom menunjukkan seberapa besar pilihan U_arc menggeser probabilitas pelampauan.
Rentang MV adalah data switchgear MV, bukan pengukuran gangguan GIS 150 kV.
{lit_section}## 8. Yang belum dapat divalidasi

* Konsentrasi HF, SO₂, SOF₂ di ruangan, hidrolisis SF₄ dan SOF₂, dan efek ventilasi: tidak ada data terukur *internal arc* yang ditemukan.
  Data yang dibutuhkan: gas ruangan (ppm terhadap waktu) dari uji arc atau kejadian nyata. Untuk submodel ruangan saja, satu percobaan
  tracer/kebocoran dengan volume, debit, dan sensor yang terdokumentasi lengkap (Sun dkk. 2024 belum memenuhi syarat itu).
* Probit: konsistensi dengan sumbernya diperiksa di notebook 01 (bagian 6), bukan terhadap kejadian nyata.
* Volume, massa SF₆, tekanan, dan geometri lubang GIS 150 kV Kota Pekanbaru: asumsi skenario.
"""
