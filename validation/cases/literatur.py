"""Kasus validasi dan verifikasi dari literatur: tegangan busur, yield dekomposisi, model ruangan, konstanta hidrolisis.

Masukan memakai nilai tipikal dari literatur, bukan data lokasi (GIS 150 kV Kota Pekanbaru), supaya mudah dibuktikan.

Isi tiap kasus, apa adanya:
* V6, tegangan busur: baseline dibandingkan dengan rentang yang dilaporkan untuk switchgear MV berisolasi gas. Bukan GIS 150 kV.
* V7, yield dekomposisi: G dibandingkan dengan yield SOF2 yang dilaporkan (Chu 1986 dan kutipannya), plus cek orde besaran
  terhadap satu uji (Baker, EPRI EL-1646) yang U busur dan tekanannya tidak diketahui.
* V8, verifikasi ruangan: model ODE dibandingkan dengan solusi analitik pencampuran sempurna (kesetimbangan massa dan
  peluruhan exp(-Q t/V), bentuk yang sama dengan Appendix A FESHM 4240). Ini verifikasi numerik, bukan validasi.
* V9, cek terhadap Sun dkk. (2024): pencampuran sempurna dibandingkan dengan sensor lantai. Volume ruang di makalah
  tidak konsisten (250 vs 15,8 m3), jadi hasilnya hanya cek orde besaran.
* V10, konstanta hidrolisis: k1 dan k2 di model dibandingkan dengan nilai literatur, ditambah cek numerik bahwa ODE
  menghasilkan peluruhan orde satu yang benar.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from sf6gis.config import N_AVOGADRO, P_ATM, R_GAS, get_config
from sf6gis.engine import GISConfig, arc_energy_j, calc_h2o_molar_conc, run_deterministic_simulation

from .. import metrics
from .gorenc2018 import DATA_DIR, load_criteria


# ------------------------------------------------------------------------------------------------ V6 tegangan busur
def u_arc_sources(energy_tbl: pd.DataFrame | None = None) -> pd.DataFrame:
    rows = [
        ("Bjortuft dkk., CIRED 2005", "switchgear MV berisolasi gas, 16 kA, 1 s, elektroda Cu/Al/Fe",
         250.0, 500.0, "satu rentang untuk semua bahan dan gas; tegangan per bahan tidak dirinci (energi hanya ditampilkan relatif)"),
        ("Dullni dkk., Feeling the pressure, ABB Review Special Report MV, hlm. 17-21",
         "uji MV: ZX2 berisi udara, 39 kA, 1 s (300 V); kontainer 8 m3, 20 kA (400 V)",
         300.0, 400.0, "tegangan fase ke tanah dari uji; menurut penulisnya belum tentu sama dengan tegangan busur, dan perlu uji pada switchgear serupa"),
    ]
    if energy_tbl is not None:
        u = energy_tbl["U efektif uji (V)"]
        rows.append(("Gorenc dkk. 2018 (U efektif = E/(I t), Tabel IV)", "GIS 145 kV, 40 kA, 4 uji", float(u.min()), float(u.max()),
                     "tegangan sumber uji sekitar 600 V; U efektif adalah rata-rata, bukan tegangan busur yang diukur"))
    return pd.DataFrame(rows, columns=["Sumber", "Kondisi", "U min (V)", "U maks (V)", "Catatan"])


def case_u_arc_literature(config: dict | None = None, criteria: dict | None = None, energy_tbl: pd.DataFrame | None = None):
    config = get_config() if config is None else config
    criteria = load_criteria() if criteria is None else criteria
    tbl = u_arc_sources(energy_tbl)
    lo, hi = config["monte_carlo_validation"]["u_arc_literatur_v"]
    u0 = config["baseline"]["u_arc_v"]
    inside = lo <= u0 <= hi
    must = criteria["u_arc_baseline_must_be_within_literature_range"]
    gorenc_max = float(tbl["U maks (V)"].iloc[-1]) if energy_tbl is not None else None
    if inside or not must:
        status = "Dalam rentang MV (batas atas, konservatif)" if u0 >= hi else "Dalam rentang MV"
        if gorenc_max is not None and u0 > gorenc_max:
            status += "; di atas U efektif GIS Gorenc"
    else:
        status = "Di luar rentang literatur"
    return tbl, status


# ------------------------------------------------------------------------------------------------ V7 yield dekomposisi
def load_yields() -> pd.DataFrame:
    return pd.read_csv(DATA_DIR / "literatur_yield_sof2.csv")


def baker_check(config: dict, criteria: dict, g_yield: float | None = None) -> pd.DataFrame:
    """Cek orde besaran: 15 kA, 133 ms, SOF2 sampai 2 % vol di 120 L (Baker, EPRI EL-1646, lewat Chu 1986).

    U busur dan tekanan gas tidak diketahui, jadi dipakai rentang U literatur dan 1-4 bar absolut (asumsi). N_dec model
    (semua produk) dibandingkan dengan mol SOF2 yang teramati.
    """
    g_yield = config["baseline"]["g_yield_mol_j"] if g_yield is None else g_yield
    u_lo, u_hi = config["monte_carlo_validation"]["u_arc_literatur_v"]
    p_lo, p_hi = criteria["baker_p_abs_bar_assumed"]
    e_lo, e_hi = arc_energy_j(15e3, u_lo, 0.133), arc_energy_j(15e3, u_hi, 0.133)
    n_dec_lo, n_dec_hi = g_yield * e_lo, g_yield * e_hi
    v_m3, t_k = 0.120, 293.15
    n_obs_lo = 0.02 * p_lo * 1e5 * v_m3 / (R_GAS * t_k)
    n_obs_hi = 0.02 * p_hi * 1e5 * v_m3 / (R_GAS * t_k)
    ratios = (n_dec_lo / n_obs_hi, n_dec_hi / n_obs_lo)
    factor = criteria["baker_order_of_magnitude_factor"]
    return pd.DataFrame([{"E busur (MJ)": f"{e_lo / 1e6:.2f}-{e_hi / 1e6:.2f}", "N dekomposisi model (mol)": f"{n_dec_lo:.2f}-{n_dec_hi:.2f}",
                          "SOF2 teramati, 2 % vol (mol)": f"{n_obs_lo:.2f}-{n_obs_hi:.2f}",
                          "Rasio model/teramati min": ratios[0], "Rasio model/teramati maks": ratios[1],
                          "Dalam faktor kriteria": bool(ratios[0] >= 1.0 / factor and ratios[1] <= factor)}])


def case_yield_literature(config: dict | None = None, criteria: dict | None = None):
    config = get_config() if config is None else config
    criteria = load_criteria() if criteria is None else criteria
    tbl = load_yields()
    used = tbl[tbl["dipakai_rentang"] == 1]
    lo, hi = float(used["yield_min_nmol_j"].min()), float(used["yield_max_nmol_j"].max())
    mid = ((used["yield_min_nmol_j"] + used["yield_max_nmol_j"]) / 2.0).median()
    g_nmol = config["baseline"]["g_yield_mol_j"] * 1e9
    baker = baker_check(config, criteria)
    inside = lo <= g_nmol <= hi
    if inside and bool(baker["Dalam faktor kriteria"].iloc[0]):
        status = "Dalam rentang literatur" + ("; di atas median (konservatif)" if g_nmol > mid else "")
        status += "; orde besaran cocok dengan uji Baker"
    elif inside:
        status = "Dalam rentang literatur; orde besaran tidak cocok dengan uji Baker"
    else:
        status = "Di luar rentang literatur"
    summary = pd.DataFrame([{"G model (nmol/J)": g_nmol, "Rentang SOF2 literatur min (nmol/J)": lo,
                             "Rentang maks (nmol/J)": hi, "Median titik tengah (nmol/J)": mid}])
    return tbl, summary, baker, status


# ------------------------------------------------------------------------------------------------ V8 verifikasi ruangan
def case_room_verification(config: dict | None = None, criteria: dict | None = None, ach: float = 2.0, t_e_s: float = 900.0):
    """Verifikasi numerik model ruangan terhadap solusi analitik pencampuran sempurna (tanpa reaksi)."""
    config = get_config() if config is None else config
    criteria = load_criteria() if criteria is None else criteria
    # (a) kesetimbangan massa tanpa ventilasi dan tanpa reaksi: mol zat di zona sama dengan mol gas yang dilepas
    cfg = GISConfig.from_config(config, ach_normal=0.0, ach_emergency=0.0, k1_cm3_s=0.0, k2_cm3_s=0.0, k_wall_hf_s=0.0)
    df, meta = run_deterministic_simulation(cfg)
    k = (cfg.t_room_c + 273.15) * R_GAS / P_ATM * 1e6
    last = df.iloc[-1]
    n_room = (last["SF6_ppm"] + last["SF4_ppm"] + last["SOF2_ppm"] + last["SO2_ppm"]) / k * meta["V_eff_m3"]
    n_rel = meta["Frac_gas_released_pct"] / 100.0 * meta["N_SF6_mol"]
    err_mass = abs(n_room - n_rel) / n_rel
    # (b) peluruhan setelah pelepasan selesai: C(t)/C(t_e) = exp(-ach (t-t_e)/3600), bentuk Case D FESHM 4240 Appendix A
    cfg = GISConfig.from_config(config, ach_normal=ach, ach_emergency=ach, k1_cm3_s=0.0, k2_cm3_s=0.0, k_wall_hf_s=0.0)
    df2, _ = run_deterministic_simulation(cfg)
    ref = df2.iloc[(df2["time_s"] - t_e_s).abs().argmin()]
    rows = []
    for t in (1200.0, 1800.0, 2700.0, 3600.0):
        r = df2.iloc[(df2["time_s"] - t).abs().argmin()]
        pred = np.exp(-ach * (r["time_s"] - ref["time_s"]) / 3600.0)
        got = r["SF6_ppm"] / ref["SF6_ppm"]
        rows.append({"t (s)": r["time_s"], "C/C(t_e) model": got, "exp(-ach dt) analitik": pred, "Selisih relatif": abs(got - pred) / pred})
    tbl = pd.DataFrame(rows)
    ok = (err_mass <= criteria["room_mass_balance_rtol"]) and bool((tbl["Selisih relatif"] <= criteria["room_decay_rtol"]).all())
    summary = pd.DataFrame([{"Galat relatif kesetimbangan massa": err_mass, "Maks galat relatif peluruhan": tbl["Selisih relatif"].max(),
                             "ach (1/jam)": ach, "t_e (s)": float(ref["time_s"])}])
    return summary, tbl, ("Verifikasi numerik OK (bukan validasi)" if ok else "Verifikasi gagal")


# ------------------------------------------------------------------------------------------------ V9 Sun dkk. 2024
def load_sun() -> pd.DataFrame:
    return pd.read_csv(DATA_DIR / "sun2024_fig6_baca_kasar.csv")


def case_sun2024(criteria: dict | None = None):
    """Pencampuran sempurna C = C0 exp(-Q t/V) dibandingkan dengan sensor lantai Sun dkk. (2024), untuk dua kandidat volume."""
    criteria = load_criteria() if criteria is None else criteria
    obs = load_sun()
    q = criteria["sun_flow_m3_h"]
    c0 = float(obs.loc[obs["t_menit"] == 0, "c_lantai_ppm"].iloc[0])
    factor = criteria["sun_plausibility_factor"]
    rows, ok_by_v = [], {}
    for v in criteria["sun_volume_candidates_m3"]:
        tau_min = v / q * 60.0
        ok = True
        for _, r in obs[obs["t_menit"].isin((30, 40))].iterrows():
            pred = c0 * np.exp(-r["t_menit"] / tau_min)
            ratio = pred / r["c_lantai_ppm"]
            inside = (1.0 / factor) <= ratio <= factor
            ok &= bool(inside)
            rows.append({"Volume (m3)": v, "tau = V/Q (menit)": tau_min, "t (menit)": r["t_menit"], "C teramati lantai (ppm)": r["c_lantai_ppm"],
                         "C pencampuran sempurna (ppm)": pred, "Rasio model/teramati": ratio, "Dalam faktor kriteria": inside})
        ok_by_v[v] = ok
    tbl = pd.DataFrame(rows)
    v_ok = [v for v, ok in ok_by_v.items() if ok]
    if v_ok == [criteria["sun_volume_candidates_m3"][0]]:
        status = "Masuk akal hanya jika V = 250 m3 (volume di makalah tidak konsisten); bukan validasi"
    elif v_ok:
        status = "Masuk akal untuk V = " + ", ".join(f"{v:g}" for v in v_ok) + " m3; bukan validasi"
    else:
        status = "Tidak masuk akal untuk kedua volume"
    return tbl, status


def sun_metrics(sun_tbl: pd.DataFrame) -> pd.DataFrame:
    """FB dan FAC2 untuk tiap kandidat volume. Hanya dua titik (30 dan 40 menit), jadi angkanya sekadar informasi."""
    rows = []
    for v, g in sun_tbl.groupby("Volume (m3)", sort=False):
        o, p = g["C teramati lantai (ppm)"].to_numpy(), g["C pencampuran sempurna (ppm)"].to_numpy()
        rows.append({"Volume (m3)": v, "FB": metrics.fractional_bias(o, p), "FAC2": metrics.fac2(o, p), "Jumlah titik": len(o)})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------------ V10 konstanta hidrolisis
def _n_h2o_cm3(cfg_dict: dict) -> float:
    """Kerapatan molekul H2O di udara ruangan (molekul/cm3) pada suhu dan RH baseline."""
    b = cfg_dict["baseline"]
    return calc_h2o_molar_conc(b["t_room_c"], b["rh_frac"]) * N_AVOGADRO * 1e-6


def case_hydrolysis_parameters(config: dict | None = None, criteria: dict | None = None):
    """Bandingkan k1 (SF4 + H2O) dan k2 (SOF2 + H2O) di model dengan literatur, dan cek peluruhan orde satu di ODE.

    Mengembalikan (tabel parameter, tabel peluruhan, status). Rentang literatur diambil dari criteria.json.
    Suhu ukur berbeda dari suhu ruangan (k1 diukur pada 350 K, k2 pada 298 K); ketergantungan suhu tidak dikoreksi.
    """
    config = get_config() if config is None else config
    criteria = load_criteria() if criteria is None else criteria
    b = config["baseline"]
    n_h2o = _n_h2o_cm3(config)
    k1, k2 = b["k1_cm3_s"], b["k2_cm3_s"]
    k2_hi = config["monte_carlo"]["k2_cm3_s"][1]
    k1_lo, k1_hi = criteria["hydrolysis_k1_literature_cm3_s"]
    k2_lo, k2_hi_meas = criteria["hydrolysis_k2_measured_cm3_s"]
    k2_mid = 0.5 * (k2_lo + k2_hi_meas)

    def t_half(k):
        return np.log(2.0) / (k * n_h2o)

    ok_k1 = k1_lo <= k1 <= k1_hi
    ok_k2 = k2_lo <= k2 <= k2_hi_meas
    rows = [
        ("k1, SF4 + H2O (model dasar)", k1, f"{k1_lo:.1e}-{k1_hi:.1e} (350 K)", "Sauers, dikutip Chu (1986)", t_half(k1),
         "dalam rentang literatur" if ok_k1 else "di luar rentang literatur"),
        ("k2, SOF2 + H2O (model dasar)", k2, f"({k2_mid * 1e23:.1f} +/- 0.3)e-23 (298 K)", "Van Brunt dan Sauers (1986)", t_half(k2),
         "sesuai nilai terukur" if ok_k2 else "tidak sesuai nilai terukur"),
        ("k2 tinggi (S3, S4, batas atas Monte Carlo)", k2_hi, "tidak ada; sekitar %.0e kali nilai terukur" % (k2_hi / k2_mid), "-", t_half(k2_hi),
         "asumsi sensitivitas, tanpa sumber"),
    ]
    tbl = pd.DataFrame(rows, columns=["Konstanta", "Nilai (cm3/s)", "Literatur", "Sumber", "Waktu paruh di ruangan (s)", "Penilaian"])

    # cek numerik: setelah pelepasan selesai, SF4 harus meluruh sebagai exp(-k1 n_H2O dt) bila tidak ada ventilasi dan k2 = 0
    k1_test = 1.0e-21
    cfg = GISConfig.from_config(config, ach_normal=0.0, ach_emergency=0.0, k1_cm3_s=k1_test, k2_cm3_s=0.0, k_wall_hf_s=0.0)
    df, _ = run_deterministic_simulation(cfg)
    t_ref = 600.0
    ref = df.iloc[(df["time_s"] - t_ref).abs().argmin()]
    drows = []
    for t in (900.0, 1800.0, 2700.0, 3600.0):
        r = df.iloc[(df["time_s"] - t).abs().argmin()]
        pred = np.exp(-k1_test * n_h2o * (r["time_s"] - ref["time_s"]))
        got = r["SF4_ppm"] / ref["SF4_ppm"]
        drows.append({"t (s)": r["time_s"], "SF4(t)/SF4(t_ref) model": got, "exp(-k1 n dt) analitik": pred, "Selisih relatif": abs(got - pred) / pred})
    dtbl = pd.DataFrame(drows)
    ok_num = bool((dtbl["Selisih relatif"] <= criteria["hydrolysis_decay_rtol"]).all())

    if ok_k1 and ok_k2 and ok_num:
        status = "k1 dan k2 dasar sesuai literatur; k2 tinggi tanpa sumber (hanya asumsi sensitivitas)"
    elif not ok_num:
        status = "Cek numerik peluruhan gagal"
    else:
        status = "Ada konstanta dasar di luar literatur"
    return tbl, dtbl, status


def literature_rows(u_status, y_status, room_status, sun_status, u_tbl, y_summary, room_sum, sun_tbl, criteria,
                    hyd_status=None, hyd_tbl=None, hyd_dtbl=None) -> list:
    """Baris tambahan matriks validasi (angka diambil dari tabel hasil)."""
    s = y_summary.iloc[0]
    v250 = sun_tbl[sun_tbl["Volume (m3)"] == criteria["sun_volume_candidates_m3"][0]]["Rasio model/teramati"]
    v158 = sun_tbl[sun_tbl["Volume (m3)"] == criteria["sun_volume_candidates_m3"][1]]["Rasio model/teramati"]
    rows = [
        ("Tegangan busur: baseline vs literatur MV", "Bjortuft 2005; Dullni (ABB Review, MV, bukan GIS 150 kV)",
         f"U_arc baseline 500 V; rentang MV {u_tbl['U min (V)'].iloc[0]:.0f}-{u_tbl['U maks (V)'].iloc[0]:.0f} V",
         "baseline di dalam rentang literatur", u_status),
        ("Yield dekomposisi G", "Chu 1986 dan kutipannya; Baker (EPRI EL-1646) lewat Chu",
         f"G {s['G model (nmol/J)']:.0f} nmol/J; SOF2 literatur {s['Rentang SOF2 literatur min (nmol/J)']:.0f}-{s['Rentang maks (nmol/J)']:.0f} nmol/J",
         "G dalam rentang; cek orde besaran dalam faktor 10", y_status),
        ("Model ruangan vs solusi analitik", "pencampuran sempurna (FESHM 4240 App. A)",
         f"galat kesetimbangan massa {room_sum['Galat relatif kesetimbangan massa'].iloc[0]:.1e}; galat peluruhan maks {room_sum['Maks galat relatif peluruhan'].iloc[0]:.1e}",
         "galat massa <= 1e-4; galat peluruhan <= 1e-3", room_status),
        ("Model ruangan vs Sun dkk. 2024", "sensor lantai uji kipas/pemulihan SF6 (1 uji, dibaca kasar dari gambar)",
         f"rasio model/teramati V=250 m3: {v250.min():.1f}-{v250.max():.1f}; V=15,8 m3: {v158.min():.1e}-{v158.max():.1e}",
         "rasio dalam faktor 3 pada t = 30 dan 40 menit", sun_status),
    ]
    if hyd_status is not None and hyd_tbl is not None and hyd_dtbl is not None:
        t = hyd_tbl
        rows.append(("Konstanta hidrolisis k1, k2", "Sauers (lewat Chu 1986); Van Brunt dan Sauers 1986",
                     f"k1 {t['Nilai (cm3/s)'].iloc[0]:.1e} (t1/2 {t['Waktu paruh di ruangan (s)'].iloc[0]:.1f} s); "
                     f"k2 {t['Nilai (cm3/s)'].iloc[1]:.1e} (t1/2 {t['Waktu paruh di ruangan (s)'].iloc[1] / 3600:.0f} jam); "
                     f"k2 tinggi {t['Nilai (cm3/s)'].iloc[2]:.1e} tanpa sumber; selisih peluruhan numerik maks {hyd_dtbl['Selisih relatif'].max():.1e}",
                     "k1 dalam rentang literatur; k2 dasar dalam rentang terukur; selisih peluruhan <= 1e-3", hyd_status))
    return rows
