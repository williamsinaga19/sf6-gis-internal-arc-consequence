"""Uji untuk kasus validasi Gorenc: integritas data, perhitungan, dan status yang dilaporkan."""
import json
import math

import pandas as pd
import pytest

from validation.cases import gorenc2018 as g


def test_table4_integrity():
    t = g.load_table4()
    assert list(t["test_id"]) == [1, 2, 3, 4]
    for col in ("source", "table", "journal_page", "pdf_page"):
        assert t[col].notna().all() and (t[col].astype(str).str.len() > 0).all()
    assert (t["i_kA"] == 40).all()
    # pernyataan teks makalah: energi uji 1 adalah 2,7 kali uji 2
    assert t.loc[0, "e_arc_MJ"] / t.loc[1, "e_arc_MJ"] == pytest.approx(2.7, abs=0.05)
    # energi uji harus wajar sebagai U_efektif * I * t dengan U < sumber uji ~600 V
    u_eff = t["e_arc_MJ"] * 1e6 / (t["i_kA"] * 1e3 * t["t_arc_s"])
    assert (u_eff < float(g.load_setup()["voltage_source_limit"])).all()


def test_setup_values_and_disc_area_equivalent_diameter():
    s = g.load_setup()
    assert s["v_test_compartment"] == 0.3 and s["p_fill_test_compartment"] == 0.6
    d_eq = math.sqrt(4 * float(s["a_burst_disc"]) / math.pi)
    assert d_eq == pytest.approx(0.107, abs=0.001)


def test_criteria_file_has_required_keys():
    c = g.load_criteria()
    for k in ("arc_energy_ratio_factor", "kp_consistency_rel_tol", "insensitive_rel_change", "ieee_heavily_arced_pct"):
        assert k in c and isinstance(c[k], (int, float))


def test_energy_case_values_and_status():
    tab, status = g.case_arc_energy()
    assert status == "GAGAL (model konservatif)"
    assert list(tab["Rasio E model/uji"].round(2)) == [5.07, 4.38, 3.23, 2.51]
    assert list(tab["U efektif uji (V)"].round(0)) == [99.0, 114.0, 155.0, 199.0]
    assert not tab["Dalam faktor kriteria"].any()


def test_energy_case_passes_when_model_voltage_matches_tests():
    from sf6gis.config import get_config
    cfg = get_config({"baseline": {"u_arc_v": 150.0}})
    _, status = g.case_arc_energy(cfg)
    assert status == "LULUS"            # 150 V: rasio 0.75-1.52 (semua dalam faktor 2)


def test_kp_case_values_and_honest_status():
    tab, status = g.case_pressure_kp()
    assert status.startswith("Kalibrasi")
    assert list(tab["Disc terbuka setelah busur padam"]) == [True, True, False, False]
    assert tab.loc[0, "kp tersirat (rumus tertutup)"] == pytest.approx(0.82, abs=0.01)
    assert tab.loc[1, "kp tersirat (rumus tertutup)"] == pytest.approx(2.05, abs=0.01)
    assert list(tab["Dalam toleransi"]) == [True, True, False, False]
    # uji 3-4: kp tersirat harus lebih kecil dari kp makalah (batas bawah, gas sudah keluar)
    assert (tab.loc[2:, "kp tersirat (rumus tertutup)"] < tab.loc[2:, "kp makalah (Fig. 7)"]).all()


def test_inventory_case_numbers():
    tab, status = g.case_inventory()
    assert "Belum ada data" in status
    assert tab["N SF6 kompartemen (mol)"].iloc[0] == pytest.approx(76.4, abs=0.1)
    assert list(tab["G*E (mol)"].round(2)) == [0.85, 0.31, 1.56, 1.77]
    assert tab.loc[3, "Al tererosi (mol)"] == pytest.approx(18.73, abs=0.02)
    assert tab.loc[3, "SF6 terpakai oleh Al, fraksi 0.1 (mol)"] == pytest.approx(2.81, abs=0.01)
    assert tab.loc[3, "SF6 terpakai oleh Al, fraksi 1 (mol)"] == pytest.approx(28.10, abs=0.02)
    assert pd.isna(tab.loc[0, "Al tererosi (mol)"])          # elektroda Cu: tidak dihitung


def test_release_sensitivity_status_and_rows():
    tab, status = g.release_sensitivity()
    assert status.startswith("Tidak sensitif")
    assert len(tab) == 14
    assert tab.loc[tab["Varian"].str.startswith("baseline"), "Perubahan Peak HF (%)"].abs().max() == 0.0
    d107 = tab[(tab["Skenario"] == "S4") & tab["Varian"].str.startswith("d 107 mm (")]
    assert d107["tau choked (s)"].iloc[0] == pytest.approx(3.63, abs=0.02)
    # varian dengan jeda disc tidak mengubah tau (jeda hanya menggeser waktu)
    delays = tab[tab["Varian"].str.startswith("jeda disc")]
    assert (delays["tau choked (s)"] - 16.653).abs().max() < 0.01


def test_fig7_curves_file_integrity():
    cur = g.load_curves()
    assert set(cur["test_id"]) == {1, 2, 3, 4} and set(cur["series"]) == {"measured", "calculated"}
    for col in ("source", "figure", "journal_page"):
        assert cur[col].notna().all()
    for (tid, series), grp in cur.groupby(["test_id", "series"]):
        assert len(grp) > 150, (tid, series)
        assert grp["t_s"].is_monotonic_increasing
        assert (grp["p_pa"] > 1e5).all() and (grp["p_pa"] < 2e6).all()
    # rentang waktu sumbu: uji 1 sampai 0,7 s, uji 2-4 sampai 1,2 s
    assert cur[(cur.test_id == 1) & (cur.series == "measured")]["t_s"].max() == pytest.approx(0.7, abs=0.005)
    assert cur[(cur.test_id == 4) & (cur.series == "measured")]["t_s"].max() == pytest.approx(1.2, abs=0.005)
    calib = json.loads((g.DATA_DIR / "gorenc2018_fig7_calibration.json").read_text(encoding="utf-8"))
    assert set(calib["panels"]) == {"1", "2", "3", "4"}


def test_pressure_curve_case_values_and_status():
    out, mat, status = g.case_pressure_curves()
    assert out["Digitalisasi cocok Tabel IV"].all()
    assert out["Selisih (MPa)"].abs().max() < 0.05
    assert list(out["P awal (MPa abs)"].round(2)) == [0.58, 0.61, 0.61, 0.61]
    assert out.loc[0, "dP puncak digitalisasi (MPa)"] == pytest.approx(0.35, abs=0.02)
    assert out.loc[3, "dP puncak digitalisasi (MPa)"] == pytest.approx(0.85, abs=0.03)
    # tekanan masih naik setelah busur padam pada uji dengan disc tertutup (uji 1-2), tidak berlaku uji 3-4
    assert (out.loc[:1, "Kenaikan setelah busur padam (MPa)"] > 0).all()
    assert out.loc[2:, "Kenaikan setelah busur padam (MPa)"].isna().all()
    cu = mat[mat["Elektroda"] == "Cu"].iloc[0]
    al = mat[mat["Elektroda"] == "Al"].iloc[0]
    assert cu["Selisih relatif antar uji"] == pytest.approx(0.23, abs=0.03) and bool(cu["Dalam kriteria transfer"])
    assert al["Selisih relatif antar uji"] == pytest.approx(0.60, abs=0.05) and not bool(al["Dalam kriteria transfer"])
    assert status.startswith("kp konsisten untuk sebagian") and "bukan validasi gas" in status


def test_pressure_curve_status_logic_follows_criteria():
    crit = g.load_criteria()
    _, _, s_loose = g.case_pressure_curves({**crit, "curve_kp_spread_max": 0.9})
    assert s_loose.startswith("kp konsisten antar uji")
    _, _, s_tight = g.case_pressure_curves({**crit, "curve_kp_spread_max": 0.05})
    assert s_tight.startswith("kp tidak konsisten")
    _, _, s_dig = g.case_pressure_curves({**crit, "curve_digitization_peak_tol_mpa": 0.001})
    assert s_dig == "Digitalisasi tidak cocok dengan Tabel IV"


def test_validation_matrix_never_claims_validated():
    en, es = g.case_arc_energy()
    kp, ks = g.case_pressure_kp()
    iv, is_ = g.case_inventory()
    sn, ss = g.release_sensitivity()
    cv, cm, cs = g.case_pressure_curves()
    m = g.validation_matrix(es, ks, is_, ss, en, kp, sn)
    assert len(m) == 5
    m6 = g.validation_matrix(es, ks, is_, ss, en, kp, sn, cs, cv, cm)
    assert len(m6) == 6 and m6["Submodel"].str.startswith("Kurva tekanan").any()
    assert not any(x.lower().startswith("tervalidasi") for x in m6["Status"])
    assert m6.loc[m6["Submodel"].str.startswith("Konsentrasi"), "Status"].iloc[0] == "Belum divalidasi"
    assert not any(x.lower().startswith("tervalidasi") for x in m["Status"])
    assert m.loc[m["Submodel"].str.startswith("Konsentrasi"), "Status"].iloc[0] == "Belum divalidasi"


def test_u_arc_mc_comparison_small():
    cmp_, a, b = g.u_arc_mc_comparison(n_iter=8)
    assert len(a) == len(b) == 8 and len(cmp_) == 8
    assert (b["E_arc (MJ)"] <= a["E_arc (MJ)"] + 1e-12).all()


def test_validation_results_files_are_json_serializable_meta():
    meta = {"u_arc_range": list(g.get_config()["monte_carlo_validation"]["u_arc_v"])}
    assert json.loads(json.dumps(meta))["u_arc_range"] == [250.0, 350.0, 500.0]
