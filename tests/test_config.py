import numpy as np

from sf6gis.config import DEFAULT_CONFIG, build_probit_models, derive_probit_constants, get_config
from sf6gis.engine import GISConfig


def test_get_config_returns_independent_copy():
    cfg = get_config()
    cfg["baseline"]["t_arc_s"] = 123.0
    cfg["monte_carlo"]["t_arc_s"] = (1, 2, 3)
    assert DEFAULT_CONFIG["baseline"]["t_arc_s"] == 0.300
    assert DEFAULT_CONFIG["monte_carlo"]["t_arc_s"] == (0.050, 0.300, 0.500)


def test_get_config_nested_overrides():
    cfg = get_config({"baseline": {"i_fault_a": 31.5e3}})
    assert cfg["baseline"]["i_fault_a"] == 31.5e3
    assert cfg["baseline"]["u_arc_v"] == 500.0          # bagian lain tidak hilang


def test_gisconfig_defaults_equal_baseline_and_from_config_respects_edits():
    base = DEFAULT_CONFIG["baseline"]
    c = GISConfig()
    for k, v in base.items():
        assert getattr(c, k) == v, k
    edited = get_config({"baseline": {"t_arc_s": 0.1}})
    assert GISConfig.from_config(edited).t_arc_s == 0.1
    assert GISConfig.from_config(edited, t_arc_s=0.2).t_arc_s == 0.2


def test_baseline_u_arc_and_delay_defaults_preserve_v3():
    assert DEFAULT_CONFIG["baseline"]["u_arc_v"] == 500.0
    assert DEFAULT_CONFIG["baseline"]["t_release_delay_s"] == 0.0


def test_probit_models_include_derived_aegl_and_v1_variants():
    m = build_probit_models()
    for name in ("HF_BEVI", "HF_RIVM2018", "HF_CCPS", "HF_AEGL_N2", "HF_BEVI_V1", "HF_CCPS_V1", "SO2_BEVI", "SO2_CCPS"):
        assert name in m
    assert m["HF_AEGL_N2"]["unit"] == "ppm" and m["HF_AEGL_N2"]["n"] == 2.0


def test_derive_probit_constants_hits_its_two_anchor_points():
    from scipy.stats import norm
    p = derive_probit_constants(342.0, 60.0, 44.0, 60.0, 2.0)
    for conc, target in ((342.0, 0.5), (44.0, 0.01)):
        pr = p["A"] + p["B"] * np.log(conc ** p["n"] * 60.0)
        assert np.isclose(norm.cdf(pr - 5.0), target, rtol=1e-6)
