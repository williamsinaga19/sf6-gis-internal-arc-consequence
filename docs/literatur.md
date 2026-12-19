# Catatan Baca Literatur

Catatan kerja per sumber: nilai yang dipakai model, halaman atau tabelnya, dan keterbatasannya. Isinya ringkasan dengan kata-kata sendiri, bukan salinan teks.
PDF jurnal tidak disimpan di repositori (hak cipta); simpan sendiri di luar repositori dan rujuk lewat sitasi di bawah. DOI di bagian "Basis literatur v3.3", "Tambahan v3.4", dan daftar pustaka di README sudah dicek ke Crossref.
Rujukan lain di berkas ini belum dicek satu per satu, jadi cek dulu sebelum dikutip di makalah.

## Toksikologi (probit dan ambang)

| Sumber | Yang dipakai | Catatan |
|---|---|---|
| Bevi Reference Manual v3.1 (2009), Tabel 15 | HF: A = −8,62 (C dalam ppmv) atau −8,4 (mg/m³), B = 1, n = 1,5. SO₂: A = −16,76 (ppmv) atau −19,2 (mg/m³), B = 1, n = 2,4. t dalam menit | Satuan C harus sama dengan satuan saat A diturunkan. Faktor konversi tersirat tabel: 0,864 mg/m³ per ppm HF (volume molar pada 10 °C). Pf < 1 % dianggap 0; orang di dalam bangunan 0,1 × Pf; tanpa kredit evakuasi (tidak diterapkan di model ini). Tidak ada probit SF₆, SOF₂, atau SF₄ |
| RIVM (2018), probit HF *interim* | Pr = −13,2 + 1,83 ln(C^1,09 t), C dalam mg/m³, t dalam menit; 1 ppm = 0,83 mg/m³ | LC0,1 dan LC1 (60 dan 30 menit) = 46/67 dan 86/126 mg/m³ (direproduksi di notebook 01, bagian 3). Titik awal: LC50 60 menit hewan 646 mg/m³, faktor antarspesies 3. Status *interim*. Tikus bernapas lewat hidung mungkin meremehkan toksisitas manusia |
| Perry & Articola (1980) via CCPS; EPA HF Report to Congress, Exh. V-4 | HF: A = −25,87, B = 3,354, n = 1, berbasis ppm | A dikoreksi dari −35,87; 1 % fatalitas pada 30 menit ≈ 165 ppm cocok dengan EPA |
| CCPS (1989) dalam James (2014) | SO₂: A = −15,67, B = 2,1, n = 1 (ppm) | |
| NRC (2004), AEGL HF; NRC (2010), AEGL SO₂ | ambang di `config.py` (`thresholds`); LC50 1 jam mencit 342 ppm dan AEGL-3 44 ppm untuk turunan n = 2 | Turunan probit dengan metode James (2014) adalah pembanding batas atas konservatif |

## Kimia dan *source term*

| Sumber | Yang dipakai | Catatan |
|---|---|---|
| Chu (1986), IEEE Trans. Electr. Insul. EI-21(5) | Yield dekomposisi G ≈ 600 nmol/J (busur, elektroda Al); LDLo SOF₂ tikus/mencit 260 ppm/1 jam (Tabel 12); konsentrasi letal SOF₂ tikus ≈ 100 ppmv/60 menit (hlm. 712, mengutip Boudene) | Angka "2,5 mg/m³" di Tabel 12 adalah nilai generik fluorida anorganik, tidak dipakai. Dekomposisi termal pada suhu operasi diabaikan |
| Sauers (dikutip Chu 1986); Zeng dkk. (2015); Van Brunt & Sauers (1986) | k₁ (SF₄ + H₂O) 1,0–2,6 × 10⁻¹⁹ cm³/s pada 350 K (Sauers via Chu), Zeng mengutip 1,5 × 10⁻¹⁹; dipakai 2,0 × 10⁻¹⁹. k₂ (SOF₂ + H₂O, fasa gas) (1,2 ± 0,3) × 10⁻²³ cm³/s pada 298 K (Van Brunt & Sauers, hanya abstrak) | k₂ "tinggi" 4,0 × 10⁻²⁰ tidak punya sumber: batas atas sensitivitas, sekitar 3000 kali nilai terukur |
| Li dkk. (2016), Comput. Theor. Chem. 1088 | Hidrolisis SOF₂ fasa gas bersifat endotermik dan bukan jalur utama SO₂ | Mendukung k₂ rendah. Tidak melaporkan konstanta laju |
| Yang dkk. (2021), Energies 14, 414 | Pemutus 40,5 kV, ~10 kA, 5 pemutusan: SOF₂ ≫ SO₂ (≈ 50–100 : 1); HF nyaris tak terdeteksi | Ruang uji tertutup dan kecil. Penyebab HF tidak terdeteksi tidak dibuktikan makalah. Tegangan busur dan energi tidak dilaporkan, jadi G tidak bisa dicek. Lihat juga bagian v3.4 |
| Dervos & Vassiliou (2000), JAWMA 50 | S₂F₁₀: TLV ≤ 10 ppb, LC50 tikus 127 ppm·menit; yield percikan 0,04–0,37 nmol/J | Yield busur penuh tidak terukur; yield percikan diekstrapolasi (asumsi). S₂F₁₀ terurai pada suhu tinggi (waktu paruh ≈ 1,5 s pada 250 °C) |
| Cho dkk. (2020), Energies 13, 4655; Zeng dkk. (2015) | Latar rezim peluahan parsial | Bukan rezim busur; hanya latar |
| Zhuang dkk. (2020), Sci. Rep. 10, 15039 | Diagnosis tingkat peluahan dengan pembelajaran mesin | Berguna untuk sisi ML mata kuliah, bukan model konsekuensi. Data busur sangat sedikit (12 sampel latih, 0 uji) |

## Standar dan peralatan

| Sumber | Yang dipakai | Catatan |
|---|---|---|
| IEEE Std C37.122.3-2024 | Kategori gas, cl. 4.6: *heavily arced* bila SO₂ + SOF₂ > 1 % v; asfiksia bila SF₆ > 19 % v; densitas SF₆ 6,1 g/L (20 °C); massa molar 146,05 | Tidak memberi energi busur atau volume kompartemen, jadi hanya pemeriksaan orde besar |
| Yang dkk. (2024), Appl. Sci. 14, 3844 | Energi busur 10⁵–10⁷ J, puluhan–ratusan ms (Tabel 1); kelembapan peralatan < 800 ppmv | Dipakai untuk memeriksa rentang energi Monte Carlo |
| Manual Trench (trafo tegangan GIS) | Bursting disc melepas tekanan saat internal arc; titik respons disesuaikan dengan tekanan isi | Massa SF₆, tekanan, volume, dan diameter lubang **tidak** tercantum: diasumsikan |

## Data uji untuk validasi

| Sumber | Yang dipakai | Lokasi data |
|---|---|---|
| Gorenc, Flegar, Lončar, Plavec (2018), *Journal of Energy* 67(3), 14–19 | Tabel IV (hlm. 17): energi busur, kenaikan tekanan, waktu buka disc, erosi elektroda; $k_p$ dan Cd hasil kecocokan (Fig. 7, hlm. 18); kompartemen uji 0,3 m³ pada 0,6 MPa, selungkup 2,4 m³, disc 0,9 MPa ±5 %, luas 0,009 m² | `validation/data/gorenc2018_table4.csv`, `gorenc2018_setup.csv`, `gorenc2018_fig7_curves.csv` |

Keterbatasan data Gorenc dkk.: empat uji saja; tidak ada pengukuran gas produk; sumber tegangan uji ~600 V; faktor $k_p$ dan Cd dicocokkan per uji; kurva tekanan Fig. 7 didigitalisasi dari tangkapan gambar (ketelitian dasar 1 piksel, kurva biru sebagian tertutup kurva hijau).
Tabel IV dibaca dari gambar halaman karena lapisan teks PDF-nya rusak, dan diperiksa ulang baris demi baris terhadap tangkapan gambar tabel (sama).

## Basis literatur v3.3 (masukan tipikal, bukan data lokasi)

"Teks lengkap" berarti makalahnya dibaca langsung. Sumber yang hanya abstrak atau ringkasan ditandai di kolom sumber.

| Sumber | Yang dipakai | Catatan |
|---|---|---|
| [Chu (1986)](https://doi.org/10.1109/tei.1986.348921), IEEE Trans. Electr. Insul. EI-21(5) (teks lengkap) | Energi busur E = ∫U·I dt; tegangan penyangga busur "beberapa ratus V"; yield SOF₂ Tabel 3: Boudene (Cu-W) 90, Chu (Al) 600, Hirooka 650, Kulseta 100-500 (Al 3-5× Cu), busur gangguan GIS 300-450 nmol/J; SO₂ dianggap produk hidrolisis, HF dan SO₂ hanya jejak di busur; Baker (EPRI EL-1646): 15 kA, 133 ms, SOF₂ sampai 2 % vol di 120 L | Teks tabel hasil OCR sebagian kabur (Tokuyama, Tominaga); yield yang bukan SOF₂ tidak dipakai untuk rentang. Yield bergantung pada elektroda dan arus |
| [Bjørtuft dkk. (2005)](https://doi.org/10.1049/cp:20050947), CIRED, switchgear MV berisolasi gas (teks lengkap) | Tegangan busur "sekitar 250 V sampai 500 V" tergantung bahan elektroda (Cu, Al, Fe) dan gas (SF₆, udara); 16 kA rms, 1 s, 140 kPa. kp 0,25-0,6 (γ ≈ 1,1 SF₆, 1,4 udara). Faktor C kenaikan tekanan 0,6 untuk Al dan 0,3 untuk Cu/baja (reaksi eksotermik Al + SF₆ → AlF₃); busur Al sempat padam sekitar satu periode lalu menyala lagi setelah sekitar dua periode; bursting disc terbuka 30-90 ms | Satu rentang untuk semua uji: tegangan per bahan tidak disebut di teks, dan energi serta tekanan disajikan relatif (nilai 1 = uji Cu di SF₆). Switchgear MV, bukan GIS 150 kV. Rasio C Al/Cu sekitar 2 searah dengan rasio kp Al/Cu di Gorenc dkk., tetapi definisi dan satuannya tidak identik |
| Dullni, Wojcik, Bleszynski, "Feeling the pressure", ABB Review Special Report: Medium-voltage products (tanpa DOI; tahun tidak tercetak di halaman yang dibaca), hlm. 17-21 (teks lengkap) | Uji ZX2 (MV berisolasi gas, diisi udara), 39 kA, 1 s, disc 0,049 m² buka pada 220 kPa: kp 0,5 dan tegangan 300 V (fase-ke-tanah, dari uji). Kontainer tertutup 8 m³, 20 kA: kp 0,75, tegangan 400 V; tekanan terukur 154 kPa, hitung 114 kPa, 345 kPa bila pemanasan seragam. kp dibuat bergantung kerapatan: kp(t) = kp·c0·(ρ/ρ0)^0,5 untuk ρ < ρc (ρc = 1 % kerapatan normal untuk udara, 20 % untuk SF₆). Galat puncak tekanan di kompartemen busur sekitar ±20 %, penurunan setelah disc buka meleset sampai faktor 2 | Tegangan terukur belum tentu tegangan busur (busur bisa ke selungkup); penulis menyatakan tegangan busur yang andal harus berasal dari uji pada switchgear serupa. Tegangan untuk uji SF₆ tidak disebut di teks. Switchgear MV, bukan GIS 150 kV. Kerapatan-bergantung kp tidak ada di model ini: kp kita konstan per jendela uji |
| Baker dkk., EPRI EL-1646 (hanya abstrak catatan OSTI dan kutipan Chu; laporan lengkapnya belum dibaca) | 15-50 kA; SOF₂ dan CF₄ produk utama, naik dengan energi busur | Tidak ada yield numerik di abstrak; U busur dan tekanan gas tidak diketahui, jadi hanya cek orde besaran (V7) |
| [Sun dkk. (2024)](https://doi.org/10.1007/978-981-99-7405-4_39), LNEE 1102, hlm. 377-384 (teks lengkap; terbit daring 2023, volume bertahun 2024) | Uji kipas dan pemulihan SF₆: 4 kipas 100 m³/jam, perangkat pemulihan 500 m³/jam, 7 sensor; sensor lantai turun dari sekitar 7000-9200 ppm ke sekitar 1000 ppm dalam sekitar 40 menit | Volume ruang tidak konsisten (250 m³ di bagian 2.1, 15,8 m³ di bagian 3.1); debit adalah pemulihan SF₆, bukan udara segar; angka dibaca kasar dari Fig. 6 |
| Fermilab FESHM 4240 (2018), Appendix A (teks lengkap, tanpa DOI) | Persamaan pencampuran sempurna (Case A-D), dipakai sebagai solusi analitik di V8; stratifikasi tidak boleh dipakai untuk mengurangi risiko | Dokumen kebijakan oksigen-defisiensi, bukan model gas beracun |
| [Gorenc dkk. (2018)](https://doi.org/10.37798/201867369), Journal of Energy 67(3) | Lihat bagian validasi Gorenc di atas | Tahun di Crossref tercatat 2022 (tahun rekam), volume 67(3) terbit 2018 |

## Tambahan v3.4 (hidrolisis dan bukti untuk model ruangan)

Pencarian literatur untuk data konsentrasi HF, SO₂, dan SOF₂ di ruangan setelah *internal arc* (Desember 2026) tidak menemukan deret waktu terukur. Yang ditemukan hanya bukti pendukung tidak langsung.
Kolom "Cara dibaca" menunjukkan seberapa dalam sumber dibaca: *teks lengkap*, *ringkasan* (isi halaman lewat alat pengambil halaman, bukan teksnya langsung), atau *abstrak saja*.

| Sumber | Yang dipakai | Cara dibaca | Catatan |
|---|---|---|---|
| [Van Brunt & Sauers (1986)](https://doi.org/10.1063/1.451809), J. Chem. Phys. 85, 4377 | Hidrolisis SOF₂ fasa gas, k = (1,2 ± 0,3) × 10⁻²³ cm³/s pada 298 K dalam penyangga SF₆; tiga orde lebih rendah dari nilai Ruegsegger | abstrak saja (artikel berbayar) | Dasar k₂ dasar di model. Perlu PDF untuk memeriksa kondisi pengukuran |
| [Van Brunt (1985)](https://doi.org/10.6028/jres.090.012), J. Res. NBS 90 | Laju pembentukan oksifluorida pada korona; hidrolisis SOF₂ fasa gas tidak penting | cuplikan hasil pencarian | Hanya sebagai pendukung kualitatif |
| [Yang dkk. (2021)](https://doi.org/10.3390/en14020414), Energies 14(2) 414 | Pemutus 40,5 kV, 30 L, ~10 kA, 5 pemutusan: SOF₂ 761-1253 ppm; SO₂ 3,1-9,7 ppm; SO₂F₂ 0,4-9,8 ppm; HF nyaris tak terdeteksi; H₂O 106-1131 ppm | ringkasan | Bejana tertutup, tanpa energi busur. Ada ketidakkonsistenan internal di makalah. Mendukung SOF₂ ≫ SO₂, tidak menguji HF di ruangan |
| [Arnold, Shao, Ramachandran (2017)](https://doi.org/10.1080/15459624.2017.1285492), J. Occup. Environ. Hyg. | Model *well-mixed room* di ruang uji ±11,8 m³ dengan kipas pengaduk, 0,3/1,3/3 ACH, tiga pelarut: FB rata-rata 0,02-0,13, NMSE 0,01-0,03, 88-97 % pasangan data lolos kriteria bergaya ASTM D5157 | ringkasan | Kriteria penerimaan di `validation/criteria.json` (`room_data_acceptance`) mengikuti ini. Makalah menyebut D5153 dan D5157 dan jumlah pasangan datanya tidak konsisten |
| [Taylor, O'Shaughnessy, Reynolds (2004)](https://doi.org/10.1080/15459620490432132), J. Occup. Environ. Hyg. 1(4) 213-221 | Model kotak di ruang cat 161 m³ (13,4 m³/s, k = 0,87): prediksi di dalam interval 95 % sampel area untuk 14 dari 16; paparan personal lebih tinggi dari prediksi hampir di semua sampel; korelasi dengan prediksi 0,92 (exhaust), 0,83 (personal), 0,76 (area) | ringkasan | Menunjukkan konsentrasi dekat sumber bisa lebih tinggi dari rata-rata ruangan (batasan model 0-D) |
| Chamway, Grieg, Spring, "Halon Replacement Decomposition Product Studies", HOTWC.96, hlm. 307-318 (tanpa DOI) | Uji pemadaman api, bejana 200 L: HF naik sampai sekitar saat api padam lalu turun karena terserap uap air yang mengembun di permukaan | ringkasan | Hanya kualitatif, tanpa laju. Dasar pernyataan bahwa k_wall_hf = 0 itu konservatif |
| Baker dkk., EPRI EL-1646 (OSTI 6706742) | 15-50 kA; sensitivitas GC-MS sekitar 100 ppm; SOF₂ sampai sekitar 2 % vol setelah 15 kA / 133 ms di 120 L; produk utama SOF₂ dan CF₄ | abstrak saja | Laporan lengkap bisa diunduh gratis dari OSTI. Belum dibaca |
| CIBSE Journal (majalah dagang) | Faktor pencampuran K kemungkinan 2-5 | cuplikan hasil pencarian | Sejalan dengan rentang `f_strat` 0,2-0,5 di Monte Carlo, tapi bukan makalah *peer-reviewed* |

Tidak ditemukan: deret waktu HF, SO₂, atau SOF₂ terukur di ruangan setelah *internal arc* SF₆. Pencarian lewat Scopus tidak memberi hasil dan kebanyakan hasil web berupa makalah deteksi gas di dalam peralatan.
