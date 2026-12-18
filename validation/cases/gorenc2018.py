"""Kasus validasi: Gorenc, Flegar, Lončar, Plavec (2018), "Simulation and Measurement of Pressure Rise in GIS 145 kV due to
Internal Arcing", Journal of Energy 67(3), 14-19. Data: ``validation/data/gorenc2018_table4.csv`` dan ``gorenc2018_setup.csv``.

Cakupan jujur: makalah ini hanya memuat energi busur, kenaikan tekanan, waktu buka bursting disc, dan massa erosi elektroda.
TIDAK ada pengukuran HF, SO2, SOF2 atau konsentrasi ruangan, sehingga makalah ini TIDAK dapat memvalidasi hidrolisis,
ventilasi, probit, maupun konsentrasi ruangan. Ia hanya dapat memeriksa (a) tegangan busur, (b) parameter pelepasan.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from sf6gis.config import GAMMA_SF6, M_SF6, P_ATM, R_GAS, Z_SF6, build_probit_models, get_config
from sf6gis.engine import GISConfig, arc_energy_j, orifice_molar_flow, run_deterministic_simulation
from sf6gis.montecarlo import run_monte_carlo
from sf6gis.pressure import delta_p_closed, implied_kp
from sf6gis.toxicology import evaluate_consequences, max_rolling_twa

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
M_AL = 26.9815e-3      # kg/mol
AL_SF6_PER_AL = 1.5    # 2 Al + 3 SF6 -> 2 AlF3 + 3 SF4 (stoikiometri penyederhanaan, asumsi)


def load_criteria() -> dict:
    return json.loads((ROOT / "criteria.json").read_text(encoding="utf-8"))


def load_table4() -> pd.DataFrame:
    return pd.read_csv(DATA_DIR / "gorenc2018_table4.csv")


def load_curves() -> pd.DataFrame:
    """Kurva P1 Fig. 7 hasil digitalisasi (kolom: test_id, series, t_s, p_pa); lihat validation/tools/digitize_fig7.py."""
    return pd.read_csv(DATA_DIR / "gorenc2018_fig7_curves.csv")


def load_setup() -> dict:
    df = pd.read_csv(DATA_DIR / "gorenc2018_setup.csv")
    return dict(zip(df["parameter"], df["value"]))


# ------------------------------------------------------------------------------------------------ V1: energi busur
def case_arc_energy(config: dict | None = None, criteria: dict | None = None):
    """Bandingkan energi busur model (U_arc baseline) dengan energi uji pada arus dan durasi yang sama.

    Kembalikan (tabel, status). Tegangan efektif uji = E_uji / (I t). Kriteria: rasio model/uji dalam [1/f, f].
    """
    config = get_config() if config is None else config
    criteria = load_criteria() if criteria is None else criteria
    f = criteria["arc_energy_ratio_factor"]
    tbl = load_table4()
    u_model = config["baseline"]["u_arc_v"]
    rows = []
    for _, r in tbl.iterrows():
        i_a, t_s, e_test = r["i_kA"] * 1e3, r["t_arc_s"], r["e_arc_MJ"] * 1e6
        e_model = arc_energy_j(i_a, u_model, t_s)
        rows.append({"Uji": int(r["test_id"]), "Elektroda": r["electrode"], "Jenis": r["arc_type"],
                     "E uji (MJ)": r["e_arc_MJ"], "U efektif uji (V)": e_test / (i_a * t_s),
                     "U_arc model (V)": u_model, "E model (MJ)": e_model / 1e6,
                     "Rasio E model/uji": e_model / e_test,
                     "Dalam faktor kriteria": bool(1.0 / f <= e_model / e_test <= f)})
    out = pd.DataFrame(rows)
    if out["Dalam faktor kriteria"].all():
        status = "LULUS"
    elif (out["Rasio E model/uji"] > f).all():
        status = "GAGAL (model konservatif)"
    else:
        status = "CAMPURAN"
    return out, status


# ------------------------------------------------------------------------------------------------ V2: kenaikan tekanan
def case_pressure_kp(criteria: dict | None = None, kappa: float = GAMMA_SF6):
    """kp tersirat dari rumus ruang tertutup (pressure.py) dibandingkan dengan kp hasil kecocokan makalah (Fig. 7).

    Puncak tekanan uji 1 dan 2 (0.92-0.95 MPa abs) berada di sekitar tekanan pecah disc 0.9 MPa +/-5 %, dan pada uji 3-4 disc
    terbuka sebelum busur padam, jadi kp tersirat adalah BATAS BAWAH (gas sudah keluar). Ini pemeriksaan pembacaan data dan
    konsistensi rumus, BUKAN validasi model konsekuensi.
    """
    criteria = load_criteria() if criteria is None else criteria
    tol = criteria["kp_consistency_rel_tol"]
    tbl, setup = load_table4(), load_setup()
    v = float(setup["v_test_compartment"])
    rows = []
    for _, r in tbl.iterrows():
        e_j = r["e_arc_MJ"] * 1e6
        dp_pa = r["dp_test_compartment_MPa"] * 1e6
        kp_i = implied_kp(dp_pa, e_j, v, kappa)
        kp_p = float(setup[f"kp_fitted_test{int(r['test_id'])}"])
        p_max_abs = float(setup["p_fill_test_compartment"]) + r["dp_test_compartment_MPa"]
        disc_closed = r["t_disc_open_s"] > r["t_arc_s"]            # disc masih tertutup saat busur berlangsung
        rel = kp_i / kp_p - 1.0
        rows.append({"Uji": int(r["test_id"]), "Elektroda": r["electrode"], "dP uji (MPa)": r["dp_test_compartment_MPa"],
                     "P maks abs (MPa)": p_max_abs, "Disc terbuka setelah busur padam": bool(disc_closed),
                     "kp tersirat (rumus tertutup)": kp_i, "kp makalah (Fig. 7)": kp_p, "Selisih relatif": rel,
                     "dP rumus dengan kp makalah (MPa)": delta_p_closed(e_j, v, kp_p, kappa) / 1e6,
                     "Dalam toleransi": bool(abs(rel) <= tol),
                     "Catatan": "batas bawah: disc terbuka sebelum busur padam" if not disc_closed
                     else "puncak mendekati tekanan pecah disc 0.9 MPa: kemungkinan terpotong disc"})
    out = pd.DataFrame(rows)
    closed = out[out["Disc terbuka setelah busur padam"]]
    status = "Kalibrasi saja, bukan validasi" if len(closed) else "Tidak ada data"
    return out, status



# ------------------------------------------------------------------------------------------------ V2b: kurva tekanan terukur
def case_pressure_curves(criteria: dict | None = None, kappa: float = GAMMA_SF6):
    """Kurva tekanan terukur P1(t) (Fig. 7, hasil digitalisasi) dibandingkan dengan Tabel IV dan rumus ruang tertutup.

    Tiga pemeriksaan:
    1. Digitalisasi: puncak P1 terukur dikurangi tekanan awal harus cocok dengan dP Tabel IV (toleransi dari criteria.json).
    2. kp per jendela tertutup: dari tekanan awal sampai min(t_busur, t_disc_buka), dengan asumsi DAYA BUSUR KONSTAN
       (E_jendela = E * t_jendela / t_busur). Asumsi ini kasar: kurva terukur cembung, artinya daya naik selama busur.
    3. Transfer kp antar uji dengan elektroda sama (Cu: uji 1 dan 3; Al: uji 2 dan 4): selisih kp relatif terhadap rata-rata
       harus <= criteria['curve_kp_spread_max'] agar kp dapat dipindahkan antar jenis gangguan.
    Pemeriksaan ini hanya menyangkut tekanan; tidak ada hubungannya dengan HF, SO2, atau SOF2.
    Kembalikan (tabel per uji, tabel per material, status).
    """
    criteria = load_criteria() if criteria is None else criteria
    tol_dp = criteria["curve_digitization_peak_tol_mpa"]
    spread_max = criteria["curve_kp_spread_max"]
    tbl, setup, cur = load_table4(), load_setup(), load_curves()
    v = float(setup["v_test_compartment"])
    rows = []
    for _, r in tbl.iterrows():
        tid = int(r["test_id"])
        m = cur[(cur["test_id"] == tid) & (cur["series"] == "measured")].sort_values("t_s")
        t, p = m["t_s"].to_numpy(), m["p_pa"].to_numpy()
        p0 = float(p[:5].mean())
        i_pk = int(np.argmax(p))
        dp_pk = float(p[i_pk] - p0)
        t_arc, t_disc = float(r["t_arc_s"]), float(r["t_disc_open_s"])
        e_j = r["e_arc_MJ"] * 1e6
        t_win = min(t_arc, t_disc)
        dp_win = float(np.interp(t_win, t, p) - p0)
        kp_win = implied_kp(dp_win, e_j * t_win / t_arc, v, kappa)
        disc_after_arc = t_disc > t_arc
        rise_after = float(p[i_pk] - np.interp(t_arc, t, p)) if disc_after_arc else float("nan")
        diff = (dp_pk - r["dp_test_compartment_MPa"] * 1e6) / 1e6
        rows.append({"Uji": tid, "Elektroda": r["electrode"], "Jenis": r["arc_type"], "P awal (MPa abs)": p0 / 1e6,
                     "dP puncak digitalisasi (MPa)": dp_pk / 1e6, "dP Tabel IV (MPa)": r["dp_test_compartment_MPa"],
                     "Selisih (MPa)": diff, "Digitalisasi cocok Tabel IV": bool(abs(diff) <= tol_dp),
                     "t puncak (s)": float(t[i_pk]), "t busur (s)": t_arc, "t disc buka (s)": t_disc,
                     "Jendela tertutup (s)": t_win, "dP di akhir jendela (MPa)": dp_win / 1e6,
                     "Kenaikan setelah busur padam (MPa)": rise_after / 1e6 if disc_after_arc else float("nan"),
                     "kp jendela (daya konstan)": kp_win, "kp makalah (Fig. 7)": float(setup[f"kp_fitted_test{tid}"])})
    out = pd.DataFrame(rows)
    mats = []
    for el, grp in out.groupby("Elektroda", sort=False):
        k = grp["kp jendela (daya konstan)"].to_numpy()
        spread = float((k.max() - k.min()) / k.mean())
        mats.append({"Elektroda": el, "Uji": " dan ".join(str(int(x)) for x in grp["Uji"]),
                     "kp jendela": " dan ".join(f"{x:.2f}" for x in k),
                     "kp makalah": " dan ".join(f"{x:g}" for x in grp["kp makalah (Fig. 7)"]),
                     "Selisih relatif antar uji": spread, "Dalam kriteria transfer": bool(spread <= spread_max)})
    mat = pd.DataFrame(mats)
    if not out["Digitalisasi cocok Tabel IV"].all():
        status = "Digitalisasi tidak cocok dengan Tabel IV"
    elif mat["Dalam kriteria transfer"].all():
        status = "kp konsisten antar uji (kalibrasi, bukan validasi gas)"
    elif mat["Dalam kriteria transfer"].any():
        status = "kp konsisten untuk sebagian material (kalibrasi, bukan validasi gas)"
    else:
        status = "kp tidak konsisten antar uji (kalibrasi, bukan validasi gas)"
    return out, mat, status

# ------------------------------------------------------------------------------------------------ V3: inventori produk
def case_inventory(config: dict | None = None, criteria: dict | None = None, al_fractions=(0.1, 1.0)):
    """Inventori produk dekomposisi G*E di kompartemen uji dibandingkan dengan kriteria IEEE, dan hipotesis erosi Al.

    Makalah TIDAK melaporkan analisis gas (HF, SO2, SOF2, AlF3), jadi tidak ada angka terukur untuk dibandingkan.
    Hipotesis Al: 2 Al + 3 SF6 -> 2 AlF3 + 3 SF4 (stoikiometri penyederhanaan; fraksi Al yang bereaksi tidak dilaporkan,
    dipakai 10 % dan 100 % hanya sebagai ilustrasi batas).
    """
    config = get_config() if config is None else config
    criteria = load_criteria() if criteria is None else criteria
    tbl, setup = load_table4(), load_setup()
    g = config["baseline"]["g_yield_mol_j"]
    t_k = config["baseline"]["t_gis_k"]
    n_sf6 = float(setup["p_fill_test_compartment"]) * 1e6 * float(setup["v_test_compartment"]) / (Z_SF6 * R_GAS * t_k)
    rows = []
    for _, r in tbl.iterrows():
        e_j = r["e_arc_MJ"] * 1e6
        n_dec = g * e_j
        row = {"Uji": int(r["test_id"]), "Elektroda": r["electrode"], "N SF6 kompartemen (mol)": n_sf6,
               "G*E (mol)": n_dec, "G*E / N SF6 (% mol)": n_dec / n_sf6 * 100.0,
               "Kriteria IEEE heavily arced (% mol)": criteria["ieee_heavily_arced_pct"]}
        if r["electrode"] == "Al":
            n_al = r["erosion_g"] * 1e-3 / M_AL
            row["Al tererosi (mol)"] = n_al
            for fr in al_fractions:
                row[f"SF6 terpakai oleh Al, fraksi {fr:g} (mol)"] = fr * n_al * AL_SF6_PER_AL
        rows.append(row)
    return pd.DataFrame(rows), "Belum ada data produk (hanya ilustrasi)"


# ------------------------------------------------------------------------------------------------ V4: parameter pelepasan
def release_variants(setup: dict | None = None) -> list:
    """Varian parameter pelepasan memakai nilai makalah Gorenc dkk. (sebagai sensitivitas, bukan kalibrasi)."""
    setup = load_setup() if setup is None else setup
    a = float(setup["a_burst_disc"])
    d_eq = float(np.sqrt(4.0 * a / np.pi))
    cd = float(setup["discharge_coeff_fitted"])
    tbl = load_table4()
    t_lo, t_hi = float(tbl["t_disc_open_s"].min()), float(tbl["t_disc_open_s"].max())
    return [
        ("baseline (d 50 mm, Cd 0.61, tanpa jeda)", {}),
        (f"Cd {cd:g} (makalah)", {"cd_orifice": cd}),
        (f"d {d_eq * 1e3:.0f} mm (luas disc makalah 0.009 m2)", {"d_orifice_m": d_eq}),
        (f"d {d_eq * 1e3:.0f} mm + Cd {cd:g}", {"d_orifice_m": d_eq, "cd_orifice": cd}),
        (f"jeda disc {t_lo:g} s (uji tercepat)", {"t_release_delay_s": t_lo}),
        (f"jeda disc {t_hi:g} s (uji terlambat)", {"t_release_delay_s": t_hi}),
        (f"d {d_eq * 1e3:.0f} mm + Cd {cd:g} + jeda {t_hi:g} s", {"d_orifice_m": d_eq, "cd_orifice": cd, "t_release_delay_s": t_hi}),
    ]


def release_sensitivity(config: dict | None = None, criteria: dict | None = None, scenario_keys=("S2", "S4")):
    """Sensitivitas keluaran konsekuensi terhadap d_orifice, Cd, dan jeda pembukaan disc. Kembalikan (tabel, status)."""
    config = get_config() if config is None else config
    criteria = load_criteria() if criteria is None else criteria
    models = build_probit_models(config)
    sets = dict(config["probit_sets"])
    tol = criteria["insensitive_rel_change"]
    rows = []
    for key in scenario_keys:
        sc = config["scenarios"][key]
        base_peak = None
        for label, ov in release_variants():
            cfg = GISConfig.from_config(config, **{**sc["overrides"], **ov})
            df_sim, meta = run_deterministic_simulation(cfg)
            ev = evaluate_consequences(df_sim, sets=sets, models=models)
            area = np.pi * (cfg.d_orifice_m / 2.0) ** 2
            tau = meta["N_SF6_mol"] / orifice_molar_flow(cfg.p1_init_pa, cfg.t_gis_k, area, cfg.cd_orifice)
            i30 = int(np.argmin(np.abs(ev["time_min"] - 30.0)))
            peak = float(ev["HF_ppm"].max())
            base_peak = peak if base_peak is None else base_peak
            rows.append({"Skenario": key, "Varian": label, "tau choked (s)": tau, "Peak HF (ppm)": peak,
                         "Perubahan Peak HF (%)": (peak / base_peak - 1.0) * 100.0,
                         "TWA10 HF (ppm)": max_rolling_twa(ev["time_min"], ev["HF_ppm"], 10.0),
                         "Pf 30m BEVI (%)": float(ev["Pf_Total_BEVI_pct"].iloc[i30]),
                         "Pf 30m CCPS (%)": float(ev["Pf_Total_CCPS_pct"].iloc[i30]),
                         "Pf 30m AEGL-n2 (%)": float(ev["Pf_Total_AEGL_n2_pct"].iloc[i30])})
    out = pd.DataFrame(rows)
    worst = float(out["Perubahan Peak HF (%)"].abs().max())
    status = ("Tidak sensitif (Peak HF berubah < %.0f %%)" % (tol * 100) if worst < tol * 100
              else "Sensitif (Peak HF berubah hingga %.1f %%)" % worst)
    return out, status


# ------------------------------------------------------------------------------------------------ V5: U_arc sebagai rentang
EXCEEDANCE = [("Peak HF >= IDLH 30 ppm", "Peak_HF (ppm)", 30.0), ("Peak HF >= AEGL-2 10 mnt 95 ppm", "Peak_HF (ppm)", 95.0),
              ("Peak HF >= AEGL-3 10 mnt 170 ppm", "Peak_HF (ppm)", 170.0),
              ("Pf evakuasi Bevi >= 1 %", "Pf_evac_BEVI (%)", 1.0), ("Pf evakuasi CCPS >= 1 %", "Pf_evac_CCPS (%)", 1.0),
              ("Pf evakuasi AEGL n=2 >= 1 %", "Pf_evac_AEGL_n2 (%)", 1.0)]


def u_arc_mc_comparison(config: dict | None = None, n_iter: int | None = None, verbose: bool = False,
                        range_key: str = "u_arc_v", df_base: pd.DataFrame | None = None):
    """Monte Carlo dengan U_arc tetap 500 V (utama) vs U_arc segitiga (rentang validasi); sampel masukan lain identik.

    ``range_key``: kunci rentang di ``config["monte_carlo_validation"]`` (``u_arc_v`` = rentang literatur MV,
    ``u_arc_v_gorenc`` = rentang berbasis U efektif Gorenc). ``df_base``: hasil Monte Carlo utama yang sudah ada (dipakai ulang).
    """
    config = get_config() if config is None else config
    rng_u = config["monte_carlo_validation"][range_key]
    df_a = df_base if df_base is not None else run_monte_carlo(n_iter=n_iter, config=config, verbose=verbose)[0]
    df_b, _, _ = run_monte_carlo(n_iter=n_iter, config=config, verbose=verbose, u_arc_range=rng_u)
    rows = []
    for label, col, thr in EXCEEDANCE:
        rows.append({"Kejadian": label, "P, U_arc 500 V (%)": (df_a[col] >= thr).mean() * 100.0,
                     f"P, U_arc segitiga {rng_u} (%)": (df_b[col] >= thr).mean() * 100.0})
    for label, col in (("Peak HF rata-rata (ppm)", "Peak_HF (ppm)"), ("Peak HF P95 (ppm)", "Peak_HF (ppm)")):
        fn = (lambda s: s.mean()) if "rata" in label else (lambda s: s.quantile(0.95))
        rows.append({"Kejadian": label, "P, U_arc 500 V (%)": fn(df_a[col]),
                     f"P, U_arc segitiga {rng_u} (%)": fn(df_b[col])})
    return pd.DataFrame(rows), df_a, df_b


# ------------------------------------------------------------------------------------------------ matriks validasi
def validation_matrix(energy_status, kp_status, inv_status, sens_status, energy_tbl, kp_tbl, sens_tbl,
                      curve_status=None, curve_tbl=None, curve_mat=None, extra_rows=None) -> pd.DataFrame:
    """Matriks validasi akhir (angka diambil dari tabel hasil, tidak diketik tangan).

    Bila ``curve_*`` diberikan, ditambahkan baris untuk kurva tekanan terukur Fig. 7 (setelah baris tekanan).
    """
    r = energy_tbl["Rasio E model/uji"]
    u = energy_tbl["U efektif uji (V)"]
    closed = kp_tbl[kp_tbl["Disc terbuka setelah busur padam"]]
    rows = [
        ("Energi busur (U_arc 500 V)", "Gorenc 2018 Tabel IV (4 uji, 40 kA)",
         f"rasio E model/uji {r.min():.2f}-{r.max():.2f}; U efektif uji {u.min():.0f}-{u.max():.0f} V (sumber uji ~600 V)",
         "rasio dalam faktor 2", energy_status),
        ("Kenaikan tekanan (rumus ruang tertutup)", "Gorenc 2018 Tabel IV + Fig. 7",
         "kp tersirat uji 1-2: " + ", ".join(f"{x:.2f}" for x in closed["kp tersirat (rumus tertutup)"])
         + " vs kp makalah " + ", ".join(f"{x:.2f}" for x in closed["kp makalah (Fig. 7)"])
         + "; uji 3-4 hanya batas bawah",
         "selisih kp <= 15 % (uji disc tertutup)", kp_status),
        *([("Kurva tekanan terukur (Fig. 7, digitalisasi)", "Gorenc 2018 Fig. 7 a-d (4 uji)",
            f"puncak cocok Tabel IV (maks selisih {curve_tbl['Selisih (MPa)'].abs().max():.3f} MPa); kp jendela antar uji "
            + "; ".join(f"{m['Elektroda']} {m['kp jendela']} (selisih {m['Selisih relatif antar uji'] * 100:.0f} %)"
                         for _, m in curve_mat.iterrows()),
            "digitalisasi dalam 0,05 MPa dari Tabel IV; selisih kp antar uji sama material <= 30 %", curve_status)]
          if curve_tbl is not None and curve_mat is not None and curve_status is not None else []),
        ("Parameter pelepasan (d, Cd, jeda disc)", "Gorenc 2018 (luas disc, Cd 0.7, jeda 0.18-0.65 s)",
         f"Peak HF berubah maks {sens_tbl['Perubahan Peak HF (%)'].abs().max():.1f} % pada varian parameter",
         "perubahan Peak HF < 10 %", sens_status),
        ("Inventori produk dekomposisi", "tidak ada analisis gas di makalah", "G*E vs kriteria IEEE hanya ilustratif",
         "-", inv_status),
        *(extra_rows or []),
        ("Konsentrasi HF/SO2/SOF2 di ruangan", "tidak ada data terukur", "-", "r >= 0,9; kemiringan 0,75-1,25; NMSE <= 0,25; |FB| <= 0,25 (ASTM D5157), bila ada data",
         "Belum divalidasi"),
    ]
    return pd.DataFrame(rows, columns=["Submodel", "Data acuan", "Hasil", "Kriteria", "Status"])
