"""Konfigurasi default model SF6 GIS internal arc dan turunan probit.

Seluruh nilai input, konstanta toksikologi, ambang, dan distribusi Monte Carlo ada di ``DEFAULT_CONFIG``.
Pakai ``get_config()`` untuk mendapat salinan yang boleh diubah tanpa memengaruhi nilai default.
Nilai bertanda (asumsi) tidak punya sumber langsung; baca komentar tiap baris.
"""
from __future__ import annotations

import copy

import numpy as np
from scipy.stats import norm

DEFAULT_CONFIG = {
    # ------------------------------------------------------------------ pengaturan eksekusi
    "run": {
        "seed": 42,                 # seed Monte Carlo (tetap -> hasil identik)
        "n_mc": 1000,               # jumlah iterasi Monte Carlo
        "mc_window_min": 30.0,      # jendela simulasi tiap iterasi Monte Carlo (menit)
        "seed_bootstrap": 123,      # seed bootstrap interval korelasi Spearman
        "n_bootstrap": 500,
        "output_dir": "outputs",
        "zip_name": "hasil_model_sf6",
    },

    # ------------------------------------------------------------------ konstanta fisika (jangan diubah)
    "constants": {
        "R_gas": 8.3144626,         # J/(mol.K)
        "N_A": 6.02214076e23,       # 1/mol
        "P_atm": 101325.0,          # Pa
        "M_SF6": 0.14605,           # kg/mol (IEEE Std C37.122.3-2024)
        "gamma_SF6": 1.09,          # Cp/Cv tipikal SF6
        "Z_SF6": 0.935,             # faktor kompresibilitas ~600 kPa, 30 C
        "o2_ambient_pct": 20.95,
    },

    # ------------------------------------------------------------------ skenario baseline (nilai awal GISConfig)
    "baseline": {
        # kompartemen GIS dan internal arc
        "p1_init_pa": 600e3,        # tekanan pengisian nominal (asumsi skenario; manual Trench tidak mencantumkan)
        "m_sf6_init_kg": 59.0,      # massa SF6 satu kompartemen CB 3-fasa (asumsi skenario)
        "t_gis_k": 303.15,
        "i_fault_a": 40e3,          # arus hubung singkat (rating tipikal GIS 150 kV)
        "u_arc_v": 500.0,           # batas atas rentang 250-500 V (Bjortuft dkk. 2005, switchgear MV), jadi skenario konservatif dengan energi busur terbesar
        "t_arc_s": 0.300,           # durasi busur (0.05 s normal; 0.30 s burn-through)
        "d_orifice_m": 0.050,       # diameter lubang/bursting disc (asumsi; tidak ada data produsen)
        "cd_orifice": 0.61,         # koefisien discharge sharp-edged orifice (CCPS)
        # kimia dan kinetika
        "g_yield_mol_j": 600e-9,    # yield SOF2 untuk elektroda Al (Chu, 1986); rentang literatur 90-650 nmol/J, jadi di ujung atas (konservatif)
        "alpha_sf4": 0.50,          # fraksi awal SF4 dalam produk (sisanya SOF2); asumsi, tidak ada ukuran langsung. Yang 2021 menemukan SOF2 dominan di pemutus
        "k1_cm3_s": 2.0e-19,        # SF4 + H2O (literatur 1,0-2,6e-19 cm3/s pada 350 K: Sauers via Chu 1986; Zeng 2015 mengutip 1,5e-19)
        "k2_cm3_s": 1.2e-23,        # SOF2 + H2O fasa gas, (1,2 +/- 0,3)e-23 cm3/s pada 298 K (Van Brunt & Sauers 1986); Li 2016 juga menunjukkan sangat lambat
        "k_wall_hf_s": 0.0,         # serapan HF ke permukaan (0 = diabaikan, konservatif). Uji pemadaman api mencatat HF turun karena terserap permukaan lembap, tetapi lajunya tidak ada
        # ruangan dan ventilasi
        "v_room_m3": 2860.32,
        "f_strat": 0.25,            # fraksi volume zona bawah (asumsi)
        "t_room_c": 30.0,
        "rh_frac": 0.75,
        "ach_normal": 1.0,
        "ach_emergency": 6.0,
        "t_exhaust_on_s": 120.0,
        "t_sim_max_s": 3600.0,
        "t_release_delay_s": 0.0,   # jeda sejak awal busur sampai pelepasan gas dimulai (bursting disc); 0 = perilaku v3
    },

    # ------------------------------------------------------------------ skenario deterministik
    "scenarios": {
        "S1": {"label": "S1: Proteksi Normal (50 ms)",
               "overrides": {"t_arc_s": 0.050}},
        "S2": {"label": "S2: Burn-Through (300 ms, k2 fasa gas)",
               "overrides": {"t_arc_s": 0.300, "k2_cm3_s": 1.2e-23}},
        # k2 = 4.0e-20 tidak punya sumber: batas atas sensitivitas (asumsi), kira-kira 3000 kali nilai terukur
        "S3": {"label": "S3: Burn-Through (300 ms, k2 tinggi*)",
               "overrides": {"t_arc_s": 0.300, "k2_cm3_s": 4.0e-20}},
        "S4": {"label": "S4: Burn-Through (300 ms, k2 tinggi*, exhaust gagal)",
               "overrides": {"t_arc_s": 0.300, "k2_cm3_s": 4.0e-20, "ach_normal": 0.2, "ach_emergency": 0.2}},
    },

    # ------------------------------------------------------------------ konstanta probit: Pr = A + B ln(integral C^n dt), t menit
    # unit = satuan C yang dipakai saat A diturunkan. Untuk unit "mg/m3", mgm3_per_ppm = faktor konversi ppm -> mg/m3.
    "probit_models": {
        # HF
        "HF_BEVI":        {"A": -8.62,  "B": 1.00,  "n": 1.50, "unit": "ppm",   "mgm3_per_ppm": None,
                           "ref": "Bevi Reference Manual v3.1 (2009), Tabel 15, kolom ppmv"},
        "HF_BEVI_MGM3":   {"A": -8.40,  "B": 1.00,  "n": 1.50, "unit": "mg/m3", "mgm3_per_ppm": 0.864,
                           "ref": "Bevi Tabel 15, kolom mg/m3 (faktor 0,864 = konversi tersirat tabel; hanya untuk uji konsistensi)"},
        "HF_RIVM2018":    {"A": -13.2,  "B": 1.83,  "n": 1.09, "unit": "mg/m3", "mgm3_per_ppm": 0.83,
                           "ref": "RIVM (2018) HF interim probit; 1 ppm = 0,83 mg/m3 (20 C) menurut dokumen tsb"},
        "HF_CCPS":        {"A": -25.87, "B": 3.354, "n": 1.00, "unit": "ppm",   "mgm3_per_ppm": None,
                           "ref": "Perry & Articola (1980) via CCPS, A dikoreksi dari -35,87; cocok dengan EPA HF Report to Congress Exh. V-4"},
        # versi v1 "sebagaimana dikodekan" (satuan salah), HANYA untuk membandingkan efek perbaikan
        "HF_BEVI_V1":     {"A": -8.62,  "B": 1.00,  "n": 1.50, "unit": "mg/m3", "mgm3_per_ppm": 0.82,
                           "ref": "v1: Bevi ppm-constant dipasangkan dengan mg/m3 (salah)"},
        "HF_CCPS_V1":     {"A": -25.87, "B": 3.354, "n": 1.00, "unit": "mg/m3", "mgm3_per_ppm": 0.82,
                           "ref": "v1: konstanta ppm dipasangkan dengan mg/m3 (salah)"},
        # SO2
        "SO2_BEVI":       {"A": -16.76, "B": 1.00,  "n": 2.40, "unit": "ppm",   "mgm3_per_ppm": None,
                           "ref": "Bevi v3.1 Tabel 15, kolom ppmv"},
        "SO2_BEVI_MGM3":  {"A": -19.20, "B": 1.00,  "n": 2.40, "unit": "mg/m3", "mgm3_per_ppm": 2.765,
                           "ref": "Bevi Tabel 15, kolom mg/m3 (faktor 2,765 = konversi tersirat tabel; uji konsistensi)"},
        "SO2_CCPS":       {"A": -15.67, "B": 2.10,  "n": 1.00, "unit": "ppm",   "mgm3_per_ppm": None,
                           "ref": "CCPS (1989) dalam James (2014)"},
    },
    # pembanding turunan AEGL (James 2014): n=2 dari LC50 1 jam mencit dan AEGL-3 1 jam (NRC 2004)
    "aegl_n2_derivation": {"lc50_ppm": 342.0, "t_lc50_min": 60.0, "aegl3_ppm": 44.0, "t_aegl3_min": 60.0, "n": 2.0},

    # himpunan model: (probit HF, probit SO2) -> probabilitas fatalitas gabungan
    "probit_sets": {
        "BEVI":     ("HF_BEVI",      "SO2_BEVI"),    # model utama (standar QRA Belanda)
        "RIVM2018": ("HF_RIVM2018",  "SO2_BEVI"),    # HF terbaru, lebih ketat (interim)
        "CCPS":     ("HF_CCPS",      "SO2_CCPS"),
        "AEGL_n2":  ("HF_AEGL_N2",   "SO2_CCPS"),    # batas atas konservatif
    },
    # himpunan khusus perbandingan v1 vs v3 (HF_AEGL_N2 diturunkan saat setup)
    "probit_sets_compare": {
        "V1_BEVI":      ("HF_BEVI_V1", "SO2_CCPS"),  # persis perilaku v1
        "V1_CCPS":      ("HF_CCPS_V1", "SO2_CCPS"),  # persis perilaku v1
        "BEVI_SO2CCPS": ("HF_BEVI",    "SO2_CCPS"),  # hanya satuan HF diperbaiki, SO2 tetap CCPS
    },

    # ------------------------------------------------------------------ ambang bahaya
    "thresholds": {
        "AEGL_HF": {"AEGL-1 (10-60 min)": 1.0, "AEGL-2 (10 min)": 95.0, "AEGL-2 (30 min)": 34.0,
                    "AEGL-3 (10 min)": 170.0, "AEGL-3 (30 min)": 62.0, "IDLH (NIOSH)": 30.0},   # NRC (2004)
        "AEGL_SO2": {"AEGL-1": 0.20, "AEGL-2": 0.75, "AEGL-3": 30.0, "IDLH (NIOSH)": 100.0},   # NRC (2010)
        "o2_asphyxia_pct": 16.0,
    },

    # ------------------------------------------------------------------ distribusi input Monte Carlo
    "monte_carlo": {
        "i_fault_a":      (15e3, 30e3, 40e3),     # triangular (min, mode, max)
        "t_arc_s":        (0.050, 0.300, 0.500),  # triangular
        "g_yield_mol_j":  (100e-9, 600e-9, 650e-9),  # triangular; dalam rentang literatur 90-650 nmol/J (Chu 1986), modus = nilai Al
        "alpha_sf4":      (0.20, 0.80),           # uniform
        "k2_cm3_s":       (1.2e-23, 4.0e-20),     # log-uniform (batas atas = asumsi sensitivitas)
        "f_strat":        (0.20, 0.50),           # uniform
        "p_exhaust_fail": 0.15,
        "ach_fail":       0.2,
        "ach_emergency":  (4.0, 8.0),             # uniform
        "ach_normal":     1.0,
        "t_evac_min":     (2.0, 10.0, 30.0),      # triangular
    },

    # ------------------------------------------------------------------ rentang U_arc, hanya dipakai bila diminta (analisis validasi)
    # Aliran acak terpisah: sampel masukan lain identik dengan Monte Carlo utama (U_arc utama tetap 500 V).
    # Segitiga (min, modus, maks) = (250, 350, 500) V. Rentang 250-500 V: tegangan busur uji busur internal switchgear MV berisolasi gas,
    # bergantung bahan elektroda dan gas (Bjortuft dkk., CIRED 2005, 16 kA); modus 350 V ~ nilai tengah dua pengukuran Dullni dkk.
    # (ABB Review Special Report MV: 300 V ZX2/udara dan 400 V kontainer 8 m3, tegangan fase-ke-tanah). Keduanya switchgear MV, bukan GIS 150 kV: ekstrapolasi ke busur yang lebih panjang
    # tidak terbukti (tegangan bisa lebih tinggi). Modus 350 V adalah pilihan penulis. 500 V = baseline (batas atas).
    "monte_carlo_validation": {
        "u_arc_v": (250.0, 350.0, 500.0),
        "u_arc_v_gorenc": (100.0, 200.0, 500.0),   # alternatif: berbasis U efektif Gorenc (99-199 V, GIS 145 kV); modus 200 V = asumsi
        "u_arc_literatur_v": (250.0, 500.0),   # rentang yang dilaporkan (min, maks), dipakai kasus validasi V6
    },

    # ------------------------------------------------------------------ screening SOF2, S2F10, kriteria IEEE
    "screening": {
        # SOF2: konsentrasi letal tikus ~100 ppmv / 60 menit (Boudene dalam Chu 1986, hlm. 712);
        # LDLo tikus/mencit 260 ppm / 1 jam (Chu 1986, Tabel 12). Angka 2,5 mg/m3 di Tabel 12 adalah nilai generik
        # fluorida anorganik, bukan TLV khusus SOF2, sehingga tidak dipakai.
        "sof2_lethal_ppm_60min": 100.0,
        "sof2_ldlo_ppm_60min": 260.0,
        # S2F10 (Dervos & Vassiliou 2000): TLV <= 10 ppb; LC50 tikus 127 ppm.menit; yield bersih percikan 0,04-0,37 nmol/J.
        # Yield busur penuh tidak diukur: dipakai yield percikan sebagai ekstrapolasi (asumsi). Peluruhan termal di busur panas
        # (waktu paruh ~1,5 s pada 250 C) berarti sebagian S2F10 hancur -> "survival" = fraksi yang selamat (asumsi).
        "s2f10_tlv_ppb": 10.0,
        "s2f10_lc50_ppm_min": 127.0,
        "s2f10_yield_nmol_j": (0.04, 0.37),
        "s2f10_survival": (1.0, 0.1, 0.01),
        "s2f10_upper_bound": {"yield_nmol_j": 0.37, "survival": 1.0},   # dipakai di Monte Carlo
        # IEEE Std C37.122.3-2024 (cl. 4.6): gas "heavily arced" bila SO2+SOF2 > 1 % v; asfiksia bila SF6 > 19 % v di udara
        "ieee_heavily_arced_frac": 0.01,
        "ieee_asphyxia_sf6_pct": 19.0,
        # Yang et al. (2024), Tabel 1: energi busur 1e5 - 1e7 J
        "arc_energy_range_j": (1e5, 1e7),
    },

    # ------------------------------------------------------------------ acuan hasil v1 (README repositori) untuk uji regresi fisika
    "v1_reference": {
        "peak_hf_ppm": {"S1": 17.1, "S2": 102.6, "S3": 294.3, "S4": 308.3},
        "pf30_bevi_v1": {"S3": 0.05, "S4": 2.28},
        "pf30_ccps_v1": {"S3": 0.00, "S4": 13.73},
        "mc": {"peak_hf_mean": 59.889, "peak_hf_p95": 149.716, "p_idlh_pct": 72.5},
    },
}


def _deep_update(base: dict, upd: dict) -> dict:
    for key, val in upd.items():
        if isinstance(val, dict) and isinstance(base.get(key), dict):
            _deep_update(base[key], val)
        else:
            base[key] = copy.deepcopy(val)
    return base


def get_config(overrides: dict | None = None) -> dict:
    """Salinan dalam (deep copy) DEFAULT_CONFIG, opsional dengan penimpaan bersarang."""
    cfg = copy.deepcopy(DEFAULT_CONFIG)
    if overrides:
        _deep_update(cfg, overrides)
    return cfg


# Konstanta fisika: tetap (bagian dari model, bukan parameter skenario)
_C = DEFAULT_CONFIG["constants"]
R_GAS = _C["R_gas"]
N_AVOGADRO = _C["N_A"]
P_ATM = _C["P_atm"]
M_SF6 = _C["M_SF6"]
GAMMA_SF6 = _C["gamma_SF6"]
Z_SF6 = _C["Z_SF6"]
O2_AMBIENT = _C["o2_ambient_pct"]


def derive_probit_constants(lc50_ppm, t_lc50_min, aegl3_ppm, t_aegl3_min, n):
    """Konstanta probit (A, B) dari LC50 (50 %) dan AEGL-3 (~1 %) dengan metode James (2014), C dalam ppm."""
    dose_50 = (lc50_ppm ** n) * t_lc50_min
    dose_01 = (aegl3_ppm ** n) * t_aegl3_min
    z_50, z_01 = norm.ppf(0.50), norm.ppf(0.01)
    b = (z_50 - z_01) / (np.log(dose_50) - np.log(dose_01))
    a = z_50 - b * np.log(dose_50) + 5.0
    return {"A": a, "B": b, "n": n, "unit": "ppm", "mgm3_per_ppm": None,
            "ref": "Turunan NRC AEGL (2004) dengan metode James (2014)"}


def build_probit_models(config: dict | None = None) -> dict:
    """Seluruh model probit dari ``config``, ditambah HF_AEGL_N2 yang diturunkan dari AEGL."""
    config = DEFAULT_CONFIG if config is None else config
    models = {k: dict(v) for k, v in config["probit_models"].items()}
    d = config["aegl_n2_derivation"]
    models["HF_AEGL_N2"] = derive_probit_constants(d["lc50_ppm"], d["t_lc50_min"], d["aegl3_ppm"], d["t_aegl3_min"], d["n"])
    return models
