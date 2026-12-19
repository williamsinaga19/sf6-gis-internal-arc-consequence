"""Membuat input FDS untuk membandingkan model ruangan dua zona dengan CFD (gas pasif SF6).

Yang dibandingkan hanya bagian pencampuran dan ventilasi. Kimia (SF4, SOF2, HF, SO2) tidak dimodelkan di FDS,
jadi SF6 diperlakukan sebagai gas pasif. Laju lepas SF6, volume ruangan, dan ventilasi diambil dari model
(config.py), supaya kedua model memakai skenario yang sama.

Dibuat dua kasus dalam satu kali jalan:
  low  : exhaust di dinding dekat lantai
  high : exhaust di langit-langit
Kedua posisi dipilih sebagai dua kasus ekstrem untuk melihat pengaruh letak exhaust. Bukan data ruangan tertentu.

Jalankan dari akar repositori:  python validation/fds/make_fds_input.py
Hasil: validation/fds/inputs/sf6_room_low.fds, sf6_room_high.fds, case_summary.json
Skema, bukan data lokasi tertentu: ukuran ruangan dipilih supaya volumenya sama dengan v_room_m3 di config.py.
"""
from __future__ import annotations

import json
import pathlib
import sys

import numpy as np
from scipy.integrate import solve_ivp

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from sf6gis import get_config  # noqa: E402
from sf6gis.config import M_SF6, R_GAS, Z_SF6  # noqa: E402
from sf6gis.engine import GISConfig, orifice_molar_flow, run_deterministic_simulation  # noqa: E402

OUT = pathlib.Path(__file__).resolve().parent / "inputs"
SPEC = "SULFUR HEXAFLUORIDE"

# ---- geometri: kotak 25 m x 22 m, tinggi dari volume model; sel seragam ---------------------------------------
LX, LY = 25.0, 22.0
NX, NY, NZ = 50, 45, 20          # 2^1 5^2, 3^2 5, 2^2 5: cocok untuk solver Poisson FFT
CFG = GISConfig.from_config(get_config())
HZ = CFG.v_room_m3 / (LX * LY)
DX, DY, DZ = LX / NX, LY / NY, HZ / NZ

# zona bawah model = 25 % tinggi = 5 dari 20 lapisan
assert abs(CFG.f_strat * NZ - round(CFG.f_strat * NZ)) < 1e-9, "f_strat harus kelipatan 1/NZ"

# GIS: balok 6 m x 4.4 m x 12 sel (3.12 m) di tengah dekat dinding barat
GIS_I = (6, 18)                   # x = 3.0 .. 9.0
GIS_J = (18, 27)                  # y = 8.8 .. 13.2
GIS_K = (0, 12)
# lubang pelepasan: dinding timur GIS, 2 sel y x 2 sel z, tinggi 1.04 .. 1.56 m
LEAK_J = (22, 24)
LEAK_K = (4, 6)


def fx(i):
    return f"{i * DX:.6f}"


def fy(j):
    return f"{j * DY:.6f}"


def fz(k):
    return f"{k * DZ:.6f}"


def release_table(cfg: GISConfig, t_end: float):
    """Laju alir massa SF6 (kg/s) dari tangki: ODE yang sama dengan model (isothermal blowdown, orifice gas nyata)."""
    if cfg.t_release_delay_s != 0.0:
        raise SystemExit("t_release_delay_s harus 0 untuk generator ini")
    n0 = cfg.m_sf6_init_kg / M_SF6
    v_gis = Z_SF6 * n0 * R_GAS * cfg.t_gis_k / cfg.p1_init_pa
    area = np.pi * (cfg.d_orifice_m / 2.0) ** 2

    def ndot(n):
        p = Z_SF6 * n * R_GAS * cfg.t_gis_k / v_gis
        return orifice_molar_flow(p, cfg.t_gis_k, area, cfg.cd_orifice)

    t = np.unique(np.concatenate([np.arange(0.0, 60.0, 0.5), np.arange(60.0, 600.0, 5.0), np.arange(600.0, t_end + 1e-9, 30.0)]))
    sol = solve_ivp(lambda _t, y: [-ndot(y[0])], [0.0, t_end], [n0], t_eval=t, method="RK45", rtol=1e-9, atol=1e-9)
    if not sol.success:
        raise RuntimeError(sol.message)
    # model menaruh hanya fraksi SF6 dari gas tangki ke ruangan (sisanya SF4/SOF2), jadi FDS diberi laju yang sama
    _, meta = run_deterministic_simulation(cfg)
    y_sf6 = meta["y_sf6_tank"]
    mdot = np.array([ndot(n) for n in sol.y[0]]) * M_SF6 * y_sf6
    released_exact = (n0 - sol.y[0][-1]) * M_SF6 * y_sf6
    released_table = float(np.trapezoid(mdot, sol.t)) if hasattr(np, "trapezoid") else float(np.trapz(mdot, sol.t))
    return sol.t, mdot, released_exact, released_table


def build(case: str, t, mdot) -> str:
    q_norm = CFG.v_room_m3 * CFG.ach_normal / 3600.0
    ratio = CFG.ach_normal / CFG.ach_emergency
    q_max = CFG.v_room_m3 * CFG.ach_emergency / 3600.0
    area_leak = (LEAK_J[1] - LEAK_J[0]) * DY * (LEAK_K[1] - LEAK_K[0]) * DZ
    L = []
    add = L.append
    add(f"&HEAD CHID='sf6_room_{case}', TITLE='Benchmark ruangan SF6 (gas pasif), exhaust {case}' /")
    add(f"&MESH IJK={NX},{NY},{NZ}, XB=0.0,{LX:.6f},0.0,{LY:.6f},0.0,{HZ:.6f} /")
    add(f"&TIME T_END={CFG.t_sim_max_s:.1f} /")
    add(f"&MISC TMPA={CFG.t_room_c:.1f} /")
    add("&RADI RADIATION=.FALSE. /")
    add("&DUMP DT_DEVC=5.0, DT_SLCF=30.0, MASS_FILE=.TRUE. /")
    add("")
    add(f"&SPEC ID='{SPEC}' /")
    add("")
    add("! GIS (balok pejal) dan lubang pelepasan di dinding timurnya")
    add(f"&OBST XB={fx(GIS_I[0])},{fx(GIS_I[1])},{fy(GIS_J[0])},{fy(GIS_J[1])},{fz(GIS_K[0])},{fz(GIS_K[1])}, COLOR='GRAY' /")
    add(f"&SURF ID='SF6 LEAK', SPEC_ID(1)='{SPEC}', MASS_FLUX(1)=1.0, RAMP_MF(1)='LEAK RAMP', COLOR='ORANGE' /")
    add(f"&VENT XB={fx(GIS_I[1])},{fx(GIS_I[1])},{fy(LEAK_J[0])},{fy(LEAK_J[1])},{fz(LEAK_K[0])},{fz(LEAK_K[1])}, SURF_ID='SF6 LEAK' /")
    add(f"! Luas lubang {area_leak:.6f} m2; F pada LEAK RAMP = laju massa SF6 model (kg/s) / luas = fluks massa (kg/m2/s)")
    for ti, mi in zip(t, mdot):
        add(f"&RAMP ID='LEAK RAMP', T={ti:.1f}, F={mi / area_leak:.6e} /")
    add("")
    add(f"! Ventilasi seimbang: {CFG.ach_normal:g} ACH ({q_norm:.5f} m3/s), naik ke {CFG.ach_emergency:g} ACH ({q_max:.5f} m3/s) pada t = {CFG.t_exhaust_on_s:g} s")
    add(f"&SURF ID='EXHAUST', VOLUME_FLOW={q_max:.5f}, RAMP_V='VENT RAMP', COLOR='BLUE' /")
    add(f"&SURF ID='SUPPLY', VOLUME_FLOW=-{q_max:.5f}, RAMP_V='VENT RAMP', COLOR='GREEN' /")
    add(f"&RAMP ID='VENT RAMP', T=0.0, F={ratio:.6f} /")
    add(f"&RAMP ID='VENT RAMP', T={CFG.t_exhaust_on_s:.1f}, F={ratio:.6f} /")
    add(f"&RAMP ID='VENT RAMP', T={CFG.t_exhaust_on_s + 1.0:.1f}, F=1.0 /")
    add(f"&RAMP ID='VENT RAMP', T={CFG.t_sim_max_s:.1f}, F=1.0 /")
    if case == "low":
        # exhaust: dinding timur dekat lantai (y 10 sel x z 3 sel); supply: langit-langit sisi barat
        add(f"&VENT XB={LX:.6f},{LX:.6f},{fy(18)},{fy(28)},{fz(0)},{fz(3)}, SURF_ID='EXHAUST' /")
    else:
        add(f"&VENT XB={fx(44)},{fx(50)},{fy(18)},{fy(28)},{HZ:.6f},{HZ:.6f}, SURF_ID='EXHAUST' /")
    add(f"&VENT XB={fx(0)},{fx(6)},{fy(18)},{fy(28)},{HZ:.6f},{HZ:.6f}, SURF_ID='SUPPLY' /")
    add("! Lubang pelepasan tekanan kecil di langit-langit (volume SF6 yang masuk menggeser udara)")
    add(f"&VENT XB={fx(23)},{fx(27)},{fy(20)},{fy(24)},{HZ:.6f},{HZ:.6f}, SURF_ID='OPEN' /")
    add("")
    add("! Fraksi volume SF6 rata-rata per lapisan horizontal (20 lapisan setebal DZ), seluruh ruangan, dan dua titik")
    for k in range(NZ):
        add(f"&DEVC ID='L{k + 1:02d}', XB=0.0,{LX:.6f},0.0,{LY:.6f},{fz(k)},{fz(k + 1)}, QUANTITY='VOLUME FRACTION', "
            f"SPEC_ID='{SPEC}', SPATIAL_STATISTIC='VOLUME MEAN' /")
    add(f"&DEVC ID='ALL', XB=0.0,{LX:.6f},0.0,{LY:.6f},0.0,{HZ:.6f}, QUANTITY='VOLUME FRACTION', "
        f"SPEC_ID='{SPEC}', SPATIAL_STATISTIC='VOLUME MEAN' /")
    add(f"&DEVC ID='PERSON', XYZ=20.0,11.0,1.6, QUANTITY='VOLUME FRACTION', SPEC_ID='{SPEC}' /")
    add(f"&DEVC ID='NEAR', XYZ=11.0,11.0,1.3, QUANTITY='VOLUME FRACTION', SPEC_ID='{SPEC}' /")
    add(f"&SLCF PBY=11.0, QUANTITY='VOLUME FRACTION', SPEC_ID='{SPEC}' /")
    add("")
    add("&TAIL /")
    return "\n".join(L) + "\n"


CFG_META = run_deterministic_simulation(CFG)[1]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    t, mdot, rel_exact, rel_table = release_table(CFG, CFG.t_sim_max_s)
    err = abs(rel_table - rel_exact) / rel_exact
    print(f"massa SF6 dilepas (ODE): {rel_exact:.3f} kg; dari tabel ramp: {rel_table:.3f} kg; selisih {err * 100:.3f} %")
    if err > 0.005:
        raise SystemExit("tabel ramp menyimpang >0,5 % dari ODE; perapat grid waktu")
    for case in ("low", "high"):
        path = OUT / f"sf6_room_{case}.fds"
        path.write_text(build(case, t, mdot), encoding="utf-8")
        print("tersimpan:", path.relative_to(ROOT))
    summary = {
        "v_room_m3": CFG.v_room_m3, "lx_m": LX, "ly_m": LY, "hz_m": HZ, "ijk": [NX, NY, NZ],
        "dx_dy_dz_m": [DX, DY, DZ], "f_strat_model": CFG.f_strat, "lapisan_zona_bawah_model": int(round(CFG.f_strat * NZ)),
        "m_sf6_dilepas_kg": rel_exact, "y_sf6_tank": float(CFG_META["y_sf6_tank"]), "mdot_awal_kg_s": float(mdot[0]), "t_end_s": CFG.t_sim_max_s,
        "ach_normal": CFG.ach_normal, "ach_emergency": CFG.ach_emergency, "t_exhaust_on_s": CFG.t_exhaust_on_s,
        "fds_versi_target": "6.9.1",
    }
    (OUT / "case_summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
