"""Mesin deterministik: source term internal arc, blowdown orifice gas nyata, dan ruangan terstratifikasi 0-D dengan hidrolisis.

Persamaan (lihat README dan notebook 01):
    E_arc = U_arc * I * t_arc,  N_dec = G * E_arc,  V_GIS = Z N R T / P
    aliran orifice CCPS CPQRA (choked / subsonik) dengan faktor Z
    6 ODE: [N_tank, C_SF6, C_SF4, C_SOF2, C_SO2, C_HF], penyelesai Radau (stiff).
"""
from __future__ import annotations

from dataclasses import dataclass, fields

import numpy as np
import pandas as pd
from scipy.integrate import solve_ivp

from .config import (DEFAULT_CONFIG, GAMMA_SF6, M_SF6, N_AVOGADRO, O2_AMBIENT, P_ATM, R_GAS, Z_SF6)

_B = DEFAULT_CONFIG["baseline"]


@dataclass
class GISConfig:
    """Parameter satu skenario. Nilai awal = ``DEFAULT_CONFIG["baseline"]``."""
    p1_init_pa: float = _B["p1_init_pa"]
    m_sf6_init_kg: float = _B["m_sf6_init_kg"]
    t_gis_k: float = _B["t_gis_k"]
    i_fault_a: float = _B["i_fault_a"]
    u_arc_v: float = _B["u_arc_v"]
    t_arc_s: float = _B["t_arc_s"]
    d_orifice_m: float = _B["d_orifice_m"]
    cd_orifice: float = _B["cd_orifice"]
    g_yield_mol_j: float = _B["g_yield_mol_j"]
    alpha_sf4: float = _B["alpha_sf4"]
    k1_cm3_s: float = _B["k1_cm3_s"]
    k2_cm3_s: float = _B["k2_cm3_s"]
    k_wall_hf_s: float = _B["k_wall_hf_s"]
    v_room_m3: float = _B["v_room_m3"]
    f_strat: float = _B["f_strat"]
    t_room_c: float = _B["t_room_c"]
    rh_frac: float = _B["rh_frac"]
    ach_normal: float = _B["ach_normal"]
    ach_emergency: float = _B["ach_emergency"]
    t_exhaust_on_s: float = _B["t_exhaust_on_s"]
    t_sim_max_s: float = _B["t_sim_max_s"]
    t_release_delay_s: float = _B["t_release_delay_s"]

    @classmethod
    def from_config(cls, config: dict, **overrides) -> "GISConfig":
        """Bangun dari ``config["baseline"]`` (yang boleh sudah diubah pengguna), lalu timpa dengan ``overrides``."""
        names = {f.name for f in fields(cls)}
        values = {k: v for k, v in config["baseline"].items() if k in names}
        values.update(overrides)
        return cls(**values)


def calc_h2o_molar_conc(t_c: float, rh_frac: float) -> float:
    """Konsentrasi molar uap air ruangan (mol/m3) dari persamaan Antoine."""
    p_sat_mmhg = 10 ** (8.07131 - 1730.63 / (233.426 + t_c))
    p_h2o_pa = rh_frac * p_sat_mmhg * 133.322368
    return p_h2o_pa / (R_GAS * (t_c + 273.15))


def orifice_molar_flow(p1_pa, t1_k, area_m2, cd, p2_pa=P_ATM, z_factor=Z_SF6):
    """Laju alir molar (mol/s) melalui orifice: CCPS CPQRA subsonik dan choked, dengan faktor Z."""
    if p1_pa <= p2_pa:
        return 0.0
    p_crit_ratio = (2.0 / (GAMMA_SF6 + 1.0)) ** (GAMMA_SF6 / (GAMMA_SF6 - 1.0))
    p_ratio = p2_pa / p1_pa
    if p_ratio <= p_crit_ratio:
        term = (GAMMA_SF6 * M_SF6 / (z_factor * R_GAS * t1_k)) * \
               ((2.0 / (GAMMA_SF6 + 1.0)) ** ((GAMMA_SF6 + 1.0) / (GAMMA_SF6 - 1.0)))
    else:
        bracket = max(0.0, (p_ratio ** (2.0 / GAMMA_SF6)) - (p_ratio ** ((GAMMA_SF6 + 1.0) / GAMMA_SF6)))
        term = (2.0 * M_SF6 / (z_factor * R_GAS * t1_k)) * (GAMMA_SF6 / (GAMMA_SF6 - 1.0)) * bracket
    return cd * area_m2 * p1_pa * np.sqrt(term) / M_SF6


def arc_energy_j(i_fault_a: float, u_arc_v: float, t_arc_s: float) -> float:
    """Energi busur E = U * I * t (J)."""
    return u_arc_v * i_fault_a * t_arc_s


def run_deterministic_simulation(cfg: GISConfig):
    """Sistem 6 ODE terkopel; state y = [N_tank, C_SF6, C_SF4, C_SOF2, C_SO2, C_HF].

    ``cfg.t_release_delay_s`` > 0 menunda pelepasan (mis. bursting disc belum terbuka): selama jeda semua keadaan tetap pada
    nilai awal, lalu ODE diintegrasikan dari t = jeda. Jam ventilasi (``t_exhaust_on_s``) tetap dihitung sejak awal busur.
    Dengan jeda = 0 hasilnya identik dengan v3.
    """
    e_arc_j = arc_energy_j(cfg.i_fault_a, cfg.u_arc_v, cfg.t_arc_s)
    n_dec_total = cfg.g_yield_mol_j * e_arc_j
    n_sf6_init = cfg.m_sf6_init_kg / M_SF6
    v_gis_m3 = (Z_SF6 * n_sf6_init * R_GAS * cfg.t_gis_k) / cfg.p1_init_pa

    y_sf4_tank = (cfg.alpha_sf4 * n_dec_total) / n_sf6_init
    y_sof2_tank = ((1.0 - cfg.alpha_sf4) * n_dec_total) / n_sf6_init
    y_sf6_tank = max(0.0, 1.0 - y_sf4_tank - y_sof2_tank)

    v_eff = cfg.v_room_m3 * cfg.f_strat
    area_orifice = np.pi * (cfg.d_orifice_m / 2.0) ** 2
    c_h2o = calc_h2o_molar_conc(cfg.t_room_c, cfg.rh_frac)
    k1_si = cfg.k1_cm3_s * N_AVOGADRO * 1e-6
    k2_si = cfg.k2_cm3_s * N_AVOGADRO * 1e-6

    def ode_system(t, y):
        n_tank, c_sf6, c_sf4, c_sof2, c_so2, c_hf = y
        p1_curr = (Z_SF6 * n_tank * R_GAS * cfg.t_gis_k) / v_gis_m3
        n_dot_out = orifice_molar_flow(p1_curr, cfg.t_gis_k, area_orifice, cfg.cd_orifice)
        lam_vent = (cfg.ach_emergency if t >= cfg.t_exhaust_on_s else cfg.ach_normal) / 3600.0
        r1 = k1_si * max(0.0, c_sf4) * c_h2o
        r2 = k2_si * max(0.0, c_sof2) * c_h2o
        return [-n_dot_out,
                (y_sf6_tank * n_dot_out) / v_eff - lam_vent * c_sf6,
                (y_sf4_tank * n_dot_out) / v_eff - r1 - lam_vent * c_sf4,
                (y_sof2_tank * n_dot_out) / v_eff + r1 - r2 - lam_vent * c_sof2,
                r2 - lam_vent * c_so2,
                2.0 * r1 + 2.0 * r2 - (lam_vent + cfg.k_wall_hf_s) * c_hf]

    t_eval = np.unique(np.concatenate([np.linspace(0, 30, 300), np.linspace(30, 300, 270),
                                       np.linspace(300, cfg.t_sim_max_s, 330)]))
    t_eval = t_eval[t_eval <= cfg.t_sim_max_s]
    y0 = [n_sf6_init, 0.0, 0.0, 0.0, 0.0, 0.0]
    t_start = max(0.0, float(cfg.t_release_delay_s))
    if t_start >= cfg.t_sim_max_s:
        raise ValueError("t_release_delay_s harus lebih kecil dari t_sim_max_s")

    t_ode = t_eval[t_eval >= t_start]
    sol = solve_ivp(ode_system, [t_start, cfg.t_sim_max_s], y0,
                    method="Radau", t_eval=t_ode, rtol=1e-6, atol=1e-10)
    if not sol.success:
        raise RuntimeError(f"ODE Solver gagal: {sol.message}")

    t_all, y_all = sol.t, sol.y
    if t_start > 0.0:
        t_pre = t_eval[t_eval < t_start]
        t_all = np.concatenate([t_pre, sol.t])
        y_all = np.concatenate([np.tile(np.asarray(y0).reshape(-1, 1), (1, len(t_pre))), sol.y], axis=1)

    n_tank, c_sf6, c_sf4, c_sof2, c_so2, c_hf = y_all
    molar_to_ppm = (R_GAS * (cfg.t_room_c + 273.15) / P_ATM) * 1e6
    df = pd.DataFrame({
        "time_s": t_all, "time_min": t_all / 60.0,
        "P_gis_kPa": ((Z_SF6 * n_tank * R_GAS * cfg.t_gis_k) / v_gis_m3) / 1000.0,
        "SF6_ppm": np.maximum(0.0, c_sf6) * molar_to_ppm,
        "SF4_ppm": np.maximum(0.0, c_sf4) * molar_to_ppm,
        "SOF2_ppm": np.maximum(0.0, c_sof2) * molar_to_ppm,
        "SO2_ppm": np.maximum(0.0, c_so2) * molar_to_ppm,
        "HF_ppm": np.maximum(0.0, c_hf) * molar_to_ppm,
    })
    df["O2_pct"] = O2_AMBIENT * (1.0 - df["SF6_ppm"] / 1e6)
    meta = {
        "E_arc_J": e_arc_j, "E_arc_MJ": e_arc_j / 1e6, "N_dec_mol": n_dec_total, "N_SF6_mol": n_sf6_init,
        "Dec_pct_in_tank": (n_dec_total / n_sf6_init) * 100.0,
        "y_sf6_tank": y_sf6_tank, "y_sf4_tank": y_sf4_tank, "y_sof2_tank": y_sof2_tank,
        "V_gis_m3": v_gis_m3, "V_eff_m3": v_eff,
        "Frac_gas_released_pct": ((n_sf6_init - n_tank[-1]) / n_sf6_init) * 100.0,
    }
    return df, meta
