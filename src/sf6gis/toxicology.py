"""Toksikologi: beban toksik, probit multi-model, konsentrasi letal, rata-rata bergerak, dan screening S2F10.

Aturan satuan: setiap model probit membawa satuan konsentrasinya sendiri (``unit``). Konversi ppm -> mg/m3 hanya dilakukan
bila konstanta A memang diturunkan dalam mg/m3. Aturan pemotongan Bevi (Pf < 1 % dianggap 0) dan faktor 0,1 untuk orang
di dalam bangunan TIDAK diterapkan: angka adalah probabilitas mentah.
"""
from __future__ import annotations

import numpy as np
from scipy.integrate import cumulative_trapezoid
from scipy.stats import norm

from .config import DEFAULT_CONFIG, build_probit_models

DEFAULT_PROBIT_MODELS = build_probit_models(DEFAULT_CONFIG)
DEFAULT_PROBIT_SETS = dict(DEFAULT_CONFIG["probit_sets"])


def to_model_units(conc_ppm, p: dict):
    """Konsentrasi (ppm) -> satuan yang dipakai model probit ``p``."""
    return conc_ppm * p["mgm3_per_ppm"] if p["unit"] == "mg/m3" else conc_ppm


def calc_probit_profile(conc_ppm, time_min, p: dict):
    """Beban toksik (trapesium), probit Y = A + B ln(TL), dan P_f = Phi(Y - 5). C dikonversi sesuai satuan model."""
    c_val = to_model_units(np.asarray(conc_ppm, dtype=float), p)
    tl = cumulative_trapezoid(c_val ** p["n"], time_min, initial=0.0)
    probit_y = np.where(tl > 1e-12, p["A"] + p["B"] * np.log(np.maximum(tl, 1e-12)), -np.inf)
    return tl, probit_y, norm.cdf(probit_y - 5.0)


def evaluate_consequences(df, sets: dict | None = None, models: dict | None = None):
    """Tambah kolom P_f (%) tiap model tunggal (Pf_<model>_pct) dan tiap himpunan gabungan (Pf_Total_<set>_pct)."""
    sets = DEFAULT_PROBIT_SETS if sets is None else sets
    models = DEFAULT_PROBIT_MODELS if models is None else models
    t_min = df["time_min"].to_numpy()
    out = df.copy()
    single = {}
    for hf_name, so2_name in sets.values():
        for name, col in ((hf_name, "HF_ppm"), (so2_name, "SO2_ppm")):
            if name not in single:
                single[name] = calc_probit_profile(df[col].to_numpy(), t_min, models[name])[2]
                out[f"Pf_{name}_pct"] = single[name] * 100.0
    for set_name, (hf_name, so2_name) in sets.items():
        out[f"Pf_Total_{set_name}_pct"] = (1.0 - (1.0 - single[hf_name]) * (1.0 - single[so2_name])) * 100.0
    return out


def max_rolling_twa(time_min, conc_ppm, window_min: float) -> float:
    """Rata-rata bergerak maksimum (ppm) selama window_min; paparan dianggap mulai t = 0."""
    time_min = np.asarray(time_min, dtype=float)
    dose = cumulative_trapezoid(np.asarray(conc_ppm, dtype=float), time_min, initial=0.0)
    dose_before = np.interp(time_min - window_min, time_min, dose, left=0.0)
    return float(np.max((dose - dose_before) / window_min))


def s2f10_ppb(df, meta: dict, yield_nmol_j: float, survival: float):
    """S2F10 tidak bereaksi di ruangan model, jadi ia mengikuti persamaan linear yang sama dengan SF6:
    C_S2F10(t) = (y_S2F10 / y_SF6) * C_SF6(t)  [ppb]. Fraksi tangki: y = survival * yield * E_arc / N_SF6."""
    y_s2 = survival * yield_nmol_j * 1e-9 * meta["E_arc_J"] / meta["N_SF6_mol"]
    return (y_s2 / meta["y_sf6_tank"]) * df["SF6_ppm"].to_numpy() * 1e3


def lc_model_units(models: dict, name: str, t_min: float, pf: float) -> float:
    """Konsentrasi konstan (dalam satuan model) yang memberi probabilitas ``pf`` pada durasi ``t_min``."""
    p = models[name]
    tl = np.exp((5.0 + norm.ppf(pf) - p["A"]) / p["B"])
    return (tl / t_min) ** (1.0 / p["n"])


def lc_ppm(models: dict, name: str, t_min: float, pf: float) -> float:
    """Sama seperti ``lc_model_units`` tetapi dalam ppm."""
    p = models[name]
    c = lc_model_units(models, name, t_min, pf)
    return c / p["mgm3_per_ppm"] if p["unit"] == "mg/m3" else c
