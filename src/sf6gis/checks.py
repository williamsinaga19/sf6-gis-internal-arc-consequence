"""Verifikasi numerik: membuktikan bahwa persamaan DISELESAIKAN dengan benar (bukan validasi terhadap data eksperimen).

Tiap uji adalah fungsi ``check_*`` yang mengembalikan string rincian dan melempar ``AssertionError`` bila gagal.
Dipakai oleh notebook 01 (``run_self_checks``) dan oleh pytest (``tests/test_verification.py``).
"""
from __future__ import annotations

from dataclasses import replace

import numpy as np
import pandas as pd

from .config import (DEFAULT_CONFIG, GAMMA_SF6, M_SF6, O2_AMBIENT, P_ATM, R_GAS, build_probit_models)
from .engine import GISConfig, orifice_molar_flow, run_deterministic_simulation
from .montecarlo import run_monte_carlo
from .toxicology import calc_probit_profile, evaluate_consequences

MODELS = build_probit_models(DEFAULT_CONFIG)


def check_blowdown_choked_analytic() -> str:
    """Fase choked: P(t) = P0 exp(-t/tau), tau = n0 / n_dot0."""
    cfg = GISConfig()
    df, _ = run_deterministic_simulation(cfg)
    n0 = cfg.m_sf6_init_kg / M_SF6
    area = np.pi * (cfg.d_orifice_m / 2.0) ** 2
    tau = n0 / orifice_molar_flow(cfg.p1_init_pa, cfg.t_gis_k, area, cfg.cd_orifice)
    p_crit = (2.0 / (GAMMA_SF6 + 1.0)) ** (GAMMA_SF6 / (GAMMA_SF6 - 1.0))
    mask = df["P_gis_kPa"] * 1000.0 > 1.02 * P_ATM / p_crit
    p_exact = cfg.p1_init_pa / 1000.0 * np.exp(-df.loc[mask, "time_s"] / tau)
    err = np.max(np.abs(df.loc[mask, "P_gis_kPa"] / p_exact - 1.0))
    assert mask.sum() > 10 and err < 1e-3, f"Blowdown choked menyimpang: {err:.2e}"
    return f"galat maks {err:.1e}, tau = {tau:.2f} s"


def check_final_pressure_atmospheric() -> str:
    """Tekanan akhir kompartemen mendekati atmosfer."""
    df, _ = run_deterministic_simulation(GISConfig())
    p_end = df["P_gis_kPa"].iloc[-1]
    assert np.isclose(p_end, P_ATM / 1000.0, rtol=5e-3), p_end
    return f"{p_end:.2f} kPa"


def check_element_balance() -> str:
    """Neraca elemen S dan F pada ruangan tertutup tanpa wall loss."""
    cfg = GISConfig()
    n0 = cfg.m_sf6_init_kg / M_SF6
    closed = replace(cfg, ach_normal=0.0, ach_emergency=0.0, k_wall_hf_s=0.0)
    d, m = run_deterministic_simulation(closed)
    to_ppm = (R_GAS * (closed.t_room_c + 273.15) / P_ATM) * 1e6
    end = d.iloc[-1]
    n_rel = m["Frac_gas_released_pct"] / 100.0 * n0
    y_dec = m["N_dec_mol"] / n0
    y4, y2, y6 = closed.alpha_sf4 * y_dec, (1 - closed.alpha_sf4) * y_dec, 1 - y_dec
    s_room = m["V_eff_m3"] * (end.SF6_ppm + end.SF4_ppm + end.SOF2_ppm + end.SO2_ppm) / to_ppm
    f_room = m["V_eff_m3"] * (6 * end.SF6_ppm + 4 * end.SF4_ppm + 2 * end.SOF2_ppm + end.HF_ppm) / to_ppm
    assert np.isclose(s_room, n_rel * (y6 + y4 + y2), rtol=1e-4)
    assert np.isclose(f_room, n_rel * (6 * y6 + 4 * y4 + 2 * y2), rtol=1e-4)
    f_dec_room = m["V_eff_m3"] * (4 * end.SF4_ppm + 2 * end.SOF2_ppm + end.HF_ppm) / to_ppm
    assert np.isclose(f_dec_room, n_rel * (4 * y4 + 2 * y2), rtol=1e-3)
    return ""


def check_no_arc_no_products() -> str:
    """t_arc = 0 -> tidak ada produk dekomposisi."""
    d0, _ = run_deterministic_simulation(replace(GISConfig(), t_arc_s=0.0))
    assert d0[["HF_ppm", "SO2_ppm", "SF4_ppm", "SOF2_ppm"]].to_numpy().max() < 1e-6
    return ""


def check_aegl_probit_consistency() -> str:
    """Probit turunan AEGL: LC50 -> 50 %, AEGL-3 -> 1 %."""
    t = np.array([0.0, 60.0])
    for conc, target in [(342.0, 0.50), (44.0, 0.01)]:
        pf = calc_probit_profile(np.array([conc, conc]), t, MODELS["HF_AEGL_N2"])[2]
        assert np.isclose(pf[-1], target, rtol=1e-6), (conc, pf[-1])
    return ""


def check_physical_bounds() -> str:
    """Probabilitas dalam [0, 100] %, tidak menurun terhadap waktu; O2 <= ambien."""
    df, _ = run_deterministic_simulation(GISConfig())
    ev = evaluate_consequences(df)
    pf_cols = [c for c in ev.columns if c.startswith("Pf_")]
    assert ((ev[pf_cols] >= 0) & (ev[pf_cols] <= 100)).all().all()
    assert (np.diff(ev[pf_cols].to_numpy(), axis=0) >= -1e-9).all()
    assert (ev["O2_pct"] <= O2_AMBIENT + 1e-9).all()
    return ""


def check_bevi_unit_equivalence() -> str:
    """Kolom ppmv dan kolom mg/m3 Tabel 15 Bevi harus ekuivalen (selisih probit < 0,02)."""
    conc, t = np.array([50.0, 50.0]), np.array([0.0, 60.0])
    for ppm_name, mg_name in (("HF_BEVI", "HF_BEVI_MGM3"), ("SO2_BEVI", "SO2_BEVI_MGM3")):
        y_ppm = calc_probit_profile(conc, t, MODELS[ppm_name])[1][-1]
        y_mg = calc_probit_profile(conc, t, MODELS[mg_name])[1][-1]
        assert abs(y_ppm - y_mg) < 0.02, (ppm_name, y_ppm, y_mg)
    return ""


def check_monte_carlo_reproducible() -> str:
    """Seed tetap -> Monte Carlo identik."""
    seed = DEFAULT_CONFIG["run"]["seed"]
    a, _, _ = run_monte_carlo(n_iter=4, seed=seed, verbose=False)
    b, _, _ = run_monte_carlo(n_iter=4, seed=seed, verbose=False)
    pd.testing.assert_frame_equal(a, b)
    return ""


def check_release_delay_is_pure_shift() -> str:
    """Jeda pelepasan 0 identik dengan v3; jeda > 0 hanya menunda keadaan awal (baris sebelum jeda = keadaan awal)."""
    base, _ = run_deterministic_simulation(GISConfig())
    zero, _ = run_deterministic_simulation(GISConfig(t_release_delay_s=0.0))
    pd.testing.assert_frame_equal(base, zero)
    d = 5.0
    late, _ = run_deterministic_simulation(GISConfig(t_release_delay_s=d))
    pre = late[late["time_s"] < d]
    assert len(pre) > 0
    assert (pre["HF_ppm"] == 0).all() and (pre["SOF2_ppm"] == 0).all()
    assert np.allclose(pre["P_gis_kPa"], GISConfig().p1_init_pa / 1000.0)
    return f"{len(pre)} baris sebelum t = {d:g} s berada pada keadaan awal"


# (nama untuk laporan, fungsi). Urutan = urutan di notebook.
CHECKS = [
    ("Blowdown choked = solusi analitik", check_blowdown_choked_analytic),
    ("Tekanan akhir kompartemen = atmosfer", check_final_pressure_atmospheric),
    ("Neraca elemen S dan F tertutup", check_element_balance),
    ("t_arc = 0 -> produk dekomposisi nol", check_no_arc_no_products),
    ("Konstanta probit turunan AEGL konsisten", check_aegl_probit_consistency),
    ("Probabilitas dalam [0, 100] %, tidak menurun terhadap waktu; O2 <= ambien", check_physical_bounds),
    ("Kolom ppmv dan mg/m3 Tabel 15 Bevi ekuivalen (selisih probit < 0,02)", check_bevi_unit_equivalence),
    ("Monte Carlo reproducible (seed sama -> tabel sama)", check_monte_carlo_reproducible),
    ("Jeda pelepasan: 0 identik dengan v3, > 0 hanya menggeser waktu", check_release_delay_is_pure_shift),
]


def run_self_checks(verbose: bool = True) -> list:
    """Jalankan semua uji; lempar AssertionError pada uji pertama yang gagal. Kembalikan log (nama, status, rincian)."""
    log = []
    for name, fn in CHECKS:
        detail = fn()
        log.append((name, "LULUS", detail))
        if verbose:
            print(f"[OK] {name}" + (f" - {detail}" if detail else ""))
    if verbose:
        print(f"\nSeluruh {len(log)} uji verifikasi lulus.")
    return log
