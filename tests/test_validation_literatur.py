"""Tes kasus validasi dan verifikasi dari literatur (V6 sampai V10) dan modul ukuran kecocokan."""
import json

import pytest

from validation.cases import gorenc2018 as g
from validation.cases import literatur as L
from sf6gis.config import get_config


@pytest.fixture(scope="module")
def criteria():
    return g.load_criteria()


def test_criteria_literature_keys_present(criteria):
    for k in ("u_arc_baseline_must_be_within_literature_range", "baker_order_of_magnitude_factor", "room_mass_balance_rtol",
              "room_decay_rtol", "sun_plausibility_factor", "sun_volume_candidates_m3", "sun_flow_m3_h",
              "hydrolysis_k1_literature_cm3_s", "hydrolysis_k2_measured_cm3_s", "hydrolysis_decay_rtol", "room_data_acceptance"):
        assert k in criteria


def test_u_arc_ranges_sourced_and_ordered():
    cfg = get_config()["monte_carlo_validation"]
    lo, mode, hi = cfg["u_arc_v"]
    assert (lo, hi) == tuple(cfg["u_arc_literatur_v"]) and lo < mode < hi
    assert get_config()["baseline"]["u_arc_v"] == hi          # baseline = batas atas literatur (konservatif)


def test_u_arc_baseline_in_literature_range(criteria):
    en, _ = g.case_arc_energy()
    tbl, status = L.case_u_arc_literature(criteria=criteria, energy_tbl=en)
    assert status.startswith("Dalam rentang MV")
    assert len(tbl) == 3 and tbl["U min (V)"].iloc[-1] < tbl["U min (V)"].iloc[0]   # Gorenc di bawah rentang MV


def test_u_arc_out_of_range_detected(criteria):
    cfg = get_config()
    cfg["baseline"]["u_arc_v"] = 2000.0
    _, status = L.case_u_arc_literature(config=cfg, criteria=criteria)
    assert status == "Di luar rentang literatur"


def test_yield_in_range_and_baker_order_of_magnitude(criteria):
    tbl, summ, baker, status = L.case_yield_literature(criteria=criteria)
    s = summ.iloc[0]
    assert s["Rentang SOF2 literatur min (nmol/J)"] == 90.0 and s["Rentang maks (nmol/J)"] == 650.0
    assert s["G model (nmol/J)"] == pytest.approx(600.0)
    assert bool(baker["Dalam faktor kriteria"].iloc[0]) and status.startswith("Dalam rentang literatur")
    assert set(tbl.loc[tbl["dipakai_rentang"] == 0, "produk"]) == {"total produk"}


def test_yield_out_of_range_detected(criteria):
    cfg = get_config()
    cfg["baseline"]["g_yield_mol_j"] = 2000e-9
    *_, status = L.case_yield_literature(config=cfg, criteria=criteria)
    assert status.startswith("Di luar rentang")


def test_room_verification_matches_analytic(criteria):
    summ, tbl, status = L.case_room_verification(criteria=criteria)
    assert status.startswith("Verifikasi numerik OK") and "bukan validasi" in status
    assert summ["Galat relatif kesetimbangan massa"].iloc[0] <= criteria["room_mass_balance_rtol"]
    assert (tbl["Selisih relatif"] <= criteria["room_decay_rtol"]).all()


def test_sun_plausible_only_for_250_m3(criteria):
    tbl, status = L.case_sun2024(criteria)
    ok = tbl.groupby("Volume (m3)")["Dalam faktor kriteria"].all()
    assert bool(ok[250.0]) and not bool(ok[15.8])
    assert "V = 250" in status and "bukan validasi" in status


def test_literature_rows_never_claim_validated(criteria):
    en, _ = g.case_arc_energy()
    u_tbl, u_s = L.case_u_arc_literature(criteria=criteria, energy_tbl=en)
    _, y_sum, _, y_s = L.case_yield_literature(criteria=criteria)
    r_sum, _, r_s = L.case_room_verification(criteria=criteria)
    s_tbl, s_s = L.case_sun2024(criteria)
    rows = L.literature_rows(u_s, y_s, r_s, s_s, u_tbl, y_sum, r_sum, s_tbl, criteria)
    assert len(rows) == 4 and all(len(r) == 5 for r in rows)
    assert not any(r[4].lower().startswith("tervalidasi") for r in rows)


# ------------------------------------------------------------------------------------------------ V10 dan metrik
def test_hydrolysis_constants_match_literature(criteria):
    tbl, dtbl, status = L.case_hydrolysis_parameters(criteria=criteria)
    assert status.startswith("k1 dan k2 dasar sesuai literatur") and "tanpa sumber" in status
    k1, k2, k2h = tbl["Nilai (cm3/s)"]
    lo, hi = criteria["hydrolysis_k1_literature_cm3_s"]
    assert lo <= k1 <= hi
    assert criteria["hydrolysis_k2_measured_cm3_s"][0] <= k2 <= criteria["hydrolysis_k2_measured_cm3_s"][1]
    t1, t2, t3 = tbl["Waktu paruh di ruangan (s)"]
    assert t1 < 20 and t2 > 3600 * 10 and t3 < 120          # SF4 cepat, SOF2 fasa gas lambat, k2 tinggi cepat
    assert (dtbl["Selisih relatif"] <= criteria["hydrolysis_decay_rtol"]).all()


def test_hydrolysis_flags_k2_outside_measured_range(criteria):
    cfg = get_config()
    cfg["baseline"]["k2_cm3_s"] = 1.0e-21
    _, _, status = L.case_hydrolysis_parameters(config=cfg, criteria=criteria)
    assert status == "Ada konstanta dasar di luar literatur"


def test_hydrolysis_row_in_literature_rows(criteria):
    en, _ = g.case_arc_energy()
    u_tbl, u_s = L.case_u_arc_literature(criteria=criteria, energy_tbl=en)
    _, y_sum, _, y_s = L.case_yield_literature(criteria=criteria)
    r_sum, _, r_s = L.case_room_verification(criteria=criteria)
    s_tbl, s_s = L.case_sun2024(criteria)
    h_tbl, h_d, h_s = L.case_hydrolysis_parameters(criteria=criteria)
    rows = L.literature_rows(u_s, y_s, r_s, s_s, u_tbl, y_sum, r_sum, s_tbl, criteria, hyd_status=h_s, hyd_tbl=h_tbl, hyd_dtbl=h_d)
    assert len(rows) == 5 and rows[-1][0].startswith("Konstanta hidrolisis")
    assert not any(r[4].lower().startswith("tervalidasi") for r in rows)


def test_metrics_perfect_and_biased():
    import numpy as np
    from validation import metrics as M
    obs = np.array([1.0, 2.0, 4.0, 8.0, 16.0])
    acc = g.load_criteria()["room_data_acceptance"]
    perfect = M.evaluate(obs, obs, acc)
    assert perfect["semua_lolos"] and perfect["FAC2"] == 1.0
    assert M.fractional_bias(obs, obs) == pytest.approx(0.0) and M.nmse(obs, obs) == pytest.approx(0.0)
    low = M.evaluate(obs, 0.5 * obs, acc)               # model menaksir terlalu rendah dua kali
    assert M.fractional_bias(obs, 0.5 * obs) == pytest.approx(2 * (1 - 0.5) / 1.5)
    assert low["lolos"]["r"] and not low["lolos"]["slope"] and not low["lolos"]["FB"] and not low["semua_lolos"]
    assert M.fac2(obs, 3.0 * obs) == 0.0 and M.fac2(obs, 1.9 * obs) == 1.0


def test_metrics_need_three_points():
    from validation import metrics as M
    with pytest.raises(ValueError):
        M.evaluate([1.0, 2.0], [1.0, 2.0], g.load_criteria()["room_data_acceptance"])


def test_sun_metrics_flag_overprediction(criteria):
    tbl, _ = L.case_sun2024(criteria)
    m = L.sun_metrics(tbl).set_index("Volume (m3)")
    assert m.loc[250.0, "FB"] < 0 and m.loc[250.0, "Jumlah titik"] == 2     # model di atas pengukuran
    assert m.loc[15.8, "FAC2"] == 0.0
