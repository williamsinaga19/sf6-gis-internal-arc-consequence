"""Regresi terhadap v1/v3: bagian fisika tidak boleh berubah; perilaku v1 (satuan probit salah) harus dapat direkonstruksi."""
import numpy as np
import pytest

from sf6gis.analysis import literature_check, run_scenarios, unit_fix_table, wilson_ci
from sf6gis.config import DEFAULT_CONFIG, get_config
from sf6gis.montecarlo import run_monte_carlo

REF = DEFAULT_CONFIG["v1_reference"]


@pytest.fixture(scope="module")
def scen():
    return run_scenarios(get_config())


def test_peak_hf_identical_to_v1(scen):
    results, _, _ = scen
    for key, v1_val in REF["peak_hf_ppm"].items():
        assert abs(results[key][0]["HF_ppm"].max() - v1_val) < 0.06, key


def test_v1_probit_behaviour_reconstructed(scen):
    results, _, labels = scen
    tab = unit_fix_table(results, labels).set_index("Skenario")
    for key, v in REF["pf30_bevi_v1"].items():
        assert abs(tab.loc[labels[key], "BEVI v1 (satuan salah)"] - v) < 0.006, key
    for key, v in REF["pf30_ccps_v1"].items():
        assert abs(tab.loc[labels[key], "CCPS v1 (satuan salah)"] - v) < 0.006, key


def test_v3_probit_values_of_record(scen):
    """Angka v3 yang dilaporkan ke pengguna (S3, S4, Pf 30 menit)."""
    _, summ, _ = scen
    s = summ.set_index("Skenario")
    s4 = s.loc[[i for i in s.index if i.startswith("S4")][0]]
    s3 = s.loc[[i for i in s.index if i.startswith("S3")][0]]
    assert s4["Pf 30m BEVI (%)"] == pytest.approx(4.44, abs=0.006)
    assert s4["Pf 30m RIVM2018 (%)"] == pytest.approx(15.25, abs=0.006)
    assert s4["Pf 30m CCPS (%)"] == pytest.approx(33.48, abs=0.006)
    assert s4["Pf 30m AEGL-n2 (%)"] == pytest.approx(28.48, abs=0.006)
    assert s3["Pf 30m BEVI (%)"] == pytest.approx(0.14, abs=0.006)
    assert s3["Pf 30m AEGL-n2 (%)"] == pytest.approx(7.61, abs=0.006)


def test_literature_numbers_reproduced():
    _, _, df_lit = literature_check()
    assert len(df_lit) == 7
    assert (df_lit["Status"] == "OK").all(), df_lit[df_lit["Status"] != "OK"]


def test_hf_lc50_60min_values():
    df_hf, _, _ = literature_check()
    lc50 = df_hf.set_index("Model HF")["LC50 60 mnt (ppm)"]
    assert lc50["HF_CCPS"] == pytest.approx(166, abs=1)
    assert lc50["HF_RIVM2018"] == pytest.approx(258, abs=1)
    assert lc50["HF_AEGL_N2"] == pytest.approx(342, abs=1)
    assert lc50["HF_BEVI"] == pytest.approx(573, abs=1)


def test_wilson_ci_basic():
    lo, hi = wilson_ci(50, 100)
    assert lo < 0.5 < hi and 0.39 < lo < 0.41 and 0.59 < hi < 0.61
    lo0, hi0 = wilson_ci(0, 100)
    assert lo0 == 0.0 and hi0 < 0.05


@pytest.mark.slow
def test_monte_carlo_n1000_identical_to_v1():
    df, _, _ = run_monte_carlo(verbose=False)
    assert len(df) == 1000
    assert abs(df["Peak_HF (ppm)"].mean() - REF["mc"]["peak_hf_mean"]) < 5e-4
    assert abs(df["Peak_HF (ppm)"].quantile(0.95) - REF["mc"]["peak_hf_p95"]) < 5e-4
    assert abs((df["Peak_HF (ppm)"] >= 30.0).mean() * 100 - REF["mc"]["p_idlh_pct"]) < 0.05
    e = df["E_arc (MJ)"] * 1e6
    assert ((e >= 1e5) & (e <= 1e7)).all()
