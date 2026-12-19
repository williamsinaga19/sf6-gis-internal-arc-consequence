"""Jalankan seluruh kasus validasi dan tulis hasilnya ke validation/results/ dan validation/VALIDATION_REPORT.md.

Pemakaian (dari akar repositori):
    python validation/run_all.py              # N Monte Carlo dari CONFIG (1000), sekitar 3 menit
    python validation/run_all.py --n-mc 200   # lebih cepat (laporan mencatat N yang dipakai)
"""
from __future__ import annotations

import argparse
import datetime
import json
import platform
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT)]

import matplotlib  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import scipy  # noqa: E402

import sf6gis  # noqa: E402
from sf6gis.config import get_config  # noqa: E402
from validation.cases import gorenc2018 as g  # noqa: E402
from validation.cases import fds_benchmark as fds  # noqa: E402
from validation.cases import literatur as lit  # noqa: E402
from validation.report import build_report  # noqa: E402

RESULTS = ROOT / "validation" / "results"


def main(n_mc: int | None = None) -> pd.DataFrame:
    RESULTS.mkdir(parents=True, exist_ok=True)
    config = get_config()
    n_mc = config["run"]["n_mc"] if n_mc is None else n_mc
    criteria = g.load_criteria()

    energy, e_status = g.case_arc_energy(config, criteria)
    kp, k_status = g.case_pressure_kp(criteria)
    curves, curve_mat, c_status = g.case_pressure_curves(criteria)
    inv, i_status = g.case_inventory(config, criteria)
    sens, s_status = g.release_sensitivity(config, criteria)
    mc_cmp, df_a, df_b = g.u_arc_mc_comparison(config, n_iter=n_mc, verbose=True)
    mc_cmp_g, _, df_g = g.u_arc_mc_comparison(config, n_iter=n_mc, verbose=True, range_key="u_arc_v_gorenc", df_base=df_a)
    u_tbl, u_status = lit.case_u_arc_literature(config, criteria, energy)
    y_tbl, y_sum, baker, y_status = lit.case_yield_literature(config, criteria)
    room_sum, room_tbl, room_status = lit.case_room_verification(config, criteria)
    sun_tbl, sun_status = lit.case_sun2024(criteria)
    sun_met = lit.sun_metrics(sun_tbl)
    hyd_tbl, hyd_dtbl, hyd_status = lit.case_hydrolysis_parameters(config, criteria)
    lit_rows = lit.literature_rows(u_status, y_status, room_status, sun_status, u_tbl, y_sum, room_sum, sun_tbl, criteria,
                                   hyd_status=hyd_status, hyd_tbl=hyd_tbl, hyd_dtbl=hyd_dtbl)
    fds_tbl, fds_series, fds_status = fds.case_fds_benchmark(config, criteria)
    lit_rows = lit_rows + fds.fds_rows(fds_tbl, fds_status, criteria)
    matrix = g.validation_matrix(e_status, k_status, i_status, s_status, energy, kp, sens, c_status, curves, curve_mat,
                                 extra_rows=lit_rows)

    tables = {"gorenc_energi_busur.csv": energy, "gorenc_kp_tekanan.csv": kp,
              "gorenc_kurva_tekanan.csv": curves, "gorenc_kurva_per_material.csv": curve_mat, "gorenc_inventori.csv": inv,
              "sensitivitas_pelepasan.csv": sens, "mc_u_arc_perbandingan.csv": mc_cmp,
              "mc_u_arc_perbandingan_gorenc.csv": mc_cmp_g, "literatur_u_arc.csv": u_tbl, "literatur_yield.csv": y_tbl,
              "literatur_yield_ringkas.csv": y_sum, "literatur_baker.csv": baker, "verifikasi_ruangan_ringkas.csv": room_sum,
              "verifikasi_ruangan_peluruhan.csv": room_tbl, "sun2024_plausibilitas.csv": sun_tbl, "sun2024_metrik.csv": sun_met,
              "hidrolisis_konstanta.csv": hyd_tbl, "hidrolisis_peluruhan_numerik.csv": hyd_dtbl,
              "fds_benchmark_ringkas.csv": fds_tbl, "fds_benchmark_deret.csv": fds_series, "matriks_validasi.csv": matrix}
    for name, tab in tables.items():
        tab.to_csv(RESULTS / name, index=False)

    meta = {"version": sf6gis.__version__, "seed": config["run"]["seed"], "n_mc": n_mc, "python": platform.python_version(),
            "numpy": np.__version__, "scipy": scipy.__version__, "pandas": pd.__version__, "matplotlib": matplotlib.__version__,
            "waktu_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M"),
            "u_arc_range": list(config["monte_carlo_validation"]["u_arc_v"]),
            "u_arc_range_gorenc": list(config["monte_carlo_validation"]["u_arc_v_gorenc"])}
    (RESULTS / "run_metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    report = build_report(meta, matrix, energy, e_status, kp, k_status, inv, i_status, sens, s_status, mc_cmp, criteria,
                          curves, curve_mat, c_status,
                          lit={"u_tbl": u_tbl, "u_status": u_status, "y_tbl": y_tbl, "y_sum": y_sum, "baker": baker, "y_status": y_status,
                               "room_sum": room_sum, "room_tbl": room_tbl, "room_status": room_status, "sun_tbl": sun_tbl,
                               "sun_status": sun_status, "sun_met": sun_met,
                               "hyd_tbl": hyd_tbl, "hyd_dtbl": hyd_dtbl, "hyd_status": hyd_status,
                               "fds_tbl": fds_tbl, "fds_status": fds_status}, mc_cmp_g=mc_cmp_g)
    (ROOT / "validation" / "VALIDATION_REPORT.md").write_text(report, encoding="utf-8")
    print(matrix[["Submodel", "Status"]].to_string(index=False))
    print(f"\nTersimpan: {RESULTS} dan validation/VALIDATION_REPORT.md")
    return matrix


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-mc", type=int, default=None)
    main(ap.parse_args().n_mc)
