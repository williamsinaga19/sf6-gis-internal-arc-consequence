"""Monte Carlo: urutan pengambilan sampel acak SAMA dengan v1-v3, sehingga dengan seed 42 sampel masukan identik.

Variabel tambahan (SOF2, S2F10, model probit lain) dihitung dari kurva yang sama tanpa menambah pengambilan acak.
``u_arc_range`` (opsional, untuk analisis validasi) mengambil U_arc dari aliran acak TERPISAH, sehingga semua kolom
masukan lain tetap identik dengan jalannya tanpa rentang U_arc.
"""
from __future__ import annotations

import time

import numpy as np
import pandas as pd
from scipy.integrate import cumulative_trapezoid

from .config import build_probit_models, get_config
from .engine import GISConfig, run_deterministic_simulation
from .toxicology import evaluate_consequences, s2f10_ppb


def run_monte_carlo(n_iter=None, seed=None, verbose=True, config=None, u_arc_range=None):
    """Kembalikan (tabel sampel+hasil, grid waktu menit, kurva HF [n_iter x n_grid])."""
    config = get_config() if config is None else config
    mc_dist = config["monte_carlo"]
    scr = config["screening"]
    models = build_probit_models(config)
    sets = dict(config["probit_sets"])

    n_iter = config["run"]["n_mc"] if n_iter is None else n_iter
    seed = config["run"]["seed"] if seed is None else seed
    window_min = config["run"]["mc_window_min"]
    rng = np.random.default_rng(seed)
    rng_u = np.random.default_rng([seed, 7]) if u_arc_range is not None else None   # aliran terpisah untuk U_arc
    t0 = time.time()
    t_grid_min = np.linspace(0, window_min, 181)
    hf_curves = np.zeros((n_iter, len(t_grid_min)))
    records = []
    ub = scr["s2f10_upper_bound"]
    if verbose:
        print(f"Monte Carlo: {n_iter} iterasi, seed {seed}" + (f", U_arc segitiga {u_arc_range}" if u_arc_range else ""))
    for i in range(n_iter):
        i_fault = rng.triangular(*mc_dist["i_fault_a"])
        t_arc = rng.triangular(*mc_dist["t_arc_s"])
        g_yield = rng.triangular(*mc_dist["g_yield_mol_j"])
        alpha_sf4 = rng.uniform(*mc_dist["alpha_sf4"])
        k2_val = 10 ** rng.uniform(*np.log10(mc_dist["k2_cm3_s"]))
        f_strat = rng.uniform(*mc_dist["f_strat"])
        exhaust_fail = rng.random() < mc_dist["p_exhaust_fail"]
        ach_emerg = mc_dist["ach_fail"] if exhaust_fail else rng.uniform(*mc_dist["ach_emergency"])
        ach_norm = mc_dist["ach_fail"] if exhaust_fail else mc_dist["ach_normal"]
        t_evac_min = rng.triangular(*mc_dist["t_evac_min"])

        overrides = dict(i_fault_a=i_fault, t_arc_s=t_arc, g_yield_mol_j=g_yield, alpha_sf4=alpha_sf4,
                         k2_cm3_s=k2_val, f_strat=f_strat, ach_normal=ach_norm, ach_emergency=ach_emerg,
                         t_sim_max_s=window_min * 60.0)
        u_arc = None
        if rng_u is not None:
            u_arc = rng_u.triangular(*u_arc_range)
            overrides["u_arc_v"] = u_arc
        cfg = GISConfig.from_config(config, **overrides)
        df_sim, meta = run_deterministic_simulation(cfg)
        df_eval = evaluate_consequences(df_sim, sets=sets, models=models)
        t = df_eval["time_min"].to_numpy()
        hf_curves[i, :] = np.interp(t_grid_min, t, df_eval["HF_ppm"])

        at_evac = lambda col: float(np.interp(t_evac_min, t, df_eval[col]))
        sof2_dose = cumulative_trapezoid(df_eval["SOF2_ppm"].to_numpy(), t, initial=0.0)          # ppm.menit
        s2 = s2f10_ppb(df_sim, meta, ub["yield_nmol_j"], ub["survival"])
        s2_dose = cumulative_trapezoid(s2 / 1e3, t, initial=0.0)                                   # ppm.menit

        rec = {
            "I_fault (kA)": i_fault / 1e3, "t_arc (ms)": t_arc * 1e3, "G_yield (nmol/J)": g_yield * 1e9,
            "alpha_SF4": alpha_sf4, "log10_k2": np.log10(k2_val), "f_strat": f_strat,
            "ACH_emerg": ach_emerg, "t_evac (min)": t_evac_min,
            "E_arc (MJ)": meta["E_arc_MJ"], "Dec_pct_in_tank": meta["Dec_pct_in_tank"],
            "Peak_HF (ppm)": df_eval["HF_ppm"].max(), "Peak_SO2 (ppm)": df_eval["SO2_ppm"].max(),
            "Peak_SOF2 (ppm)": df_eval["SOF2_ppm"].max(), "Min_O2 (%)": df_eval["O2_pct"].min(),
            "Pf_10m_BEVI (%)": float(np.interp(10.0, t, df_eval["Pf_Total_BEVI_pct"])),
            "Pf_evac_BEVI (%)": at_evac("Pf_Total_BEVI_pct"),
            "Pf_evac_RIVM (%)": at_evac("Pf_Total_RIVM2018_pct"),
            "Pf_evac_CCPS (%)": at_evac("Pf_Total_CCPS_pct"),
            "Pf_evac_AEGL_n2 (%)": at_evac("Pf_Total_AEGL_n2_pct"),
            "SOF2_dose_ratio_evac": float(np.interp(t_evac_min, t, sof2_dose)) / (scr["sof2_lethal_ppm_60min"] * 60.0),
            "Peak_S2F10_ub (ppb)": float(np.max(s2)),
            "S2F10_dose_ratio_evac": float(np.interp(t_evac_min, t, s2_dose)) / scr["s2f10_lc50_ppm_min"],
        }
        if u_arc is not None:
            rec["U_arc (V)"] = u_arc
        records.append(rec)
        if verbose and (i + 1) % 200 == 0:
            print(f"  {i + 1}/{n_iter} ({time.time() - t0:.1f} dtk)")
    if verbose:
        print(f"Selesai dalam {time.time() - t0:.1f} dtk.")
    return pd.DataFrame(records), t_grid_min, hf_curves
