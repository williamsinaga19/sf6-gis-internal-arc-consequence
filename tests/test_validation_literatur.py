"""Tes kasus validasi/verifikasi dari literatur (v3.3.0)."""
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
              "room_decay_rtol", "sun_plausibility_factor", "sun_volume_candidates_m3", "sun_flow_m3_h"):
        assert k in criteria


def test_u_arc_ranges_sourced_and_ordered():
    cfg = get_config()["monte_carlo_validation"]
    lo, mode, hi = cfg["u_arc_v"]
    assert (lo, hi) == tuple(cfg["u_arc_literatur_v"]) and lo < mode < hi
    assert get_config()["baseline"]["u_arc_v"] == hi          # baseline = batas atas literatur (konservatif)


def test_u_arc_baseline_in_literature_range(criteria):
    en, _ = g.case_arc_energy()
    tbl, status = L.case_u_arc_literature(criteria=criteria, energy_tbl=en)
    assert status.startswith("DALAM RENTANG MV")
    assert len(tbl) == 3 and tbl["U min (V)"].iloc[-1] < tbl["U min (V)"].iloc[0]   # Gorenc di bawah rentang MV


def test_u_arc_out_of_range_detected(criteria):
    cfg = get_config()
    cfg["baseline"]["u_arc_v"] = 2000.0
    _, status = L.case_u_arc_literature(config=cfg, criteria=criteria)
    assert status == "DI LUAR RENTANG LITERATUR"


def test_yield_in_range_and_baker_order_of_magnitude(criteria):
    tbl, summ, baker, status = L.case_yield_literature(criteria=criteria)
    s = summ.iloc[0]
    assert s["Rentang SOF2 literatur min (nmol/J)"] == 90.0 and s["Rentang maks (nmol/J)"] == 650.0
    assert s["G model (nmol/J)"] == pytest.approx(600.0)
    assert bool(baker["Dalam faktor kriteria"].iloc[0]) and status.startswith("DALAM RENTANG LITERATUR")
    assert set(tbl.loc[tbl["dipakai_rentang"] == 0, "produk"]) == {"total produk"}


def test_yield_out_of_range_detected(criteria):
    cfg = get_config()
    cfg["baseline"]["g_yield_mol_j"] = 2000e-9
    *_, status = L.case_yield_literature(config=cfg, criteria=criteria)
    assert status.startswith("DI LUAR RENTANG")


def test_room_verification_matches_analytic(criteria):
    summ, tbl, status = L.case_room_verification(criteria=criteria)
    assert status.startswith("TERVERIFIKASI") and "validasi" in status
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
    assert all("TERVALIDASI" not in r[4] for r in rows)
