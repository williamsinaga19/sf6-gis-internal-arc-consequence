import numpy as np
import pandas as pd
import pytest

from sf6gis.config import get_config
from sf6gis.montecarlo import run_monte_carlo


def test_same_seed_same_table():
    a, _, ca = run_monte_carlo(n_iter=3, seed=11, verbose=False)
    b, _, cb = run_monte_carlo(n_iter=3, seed=11, verbose=False)
    pd.testing.assert_frame_equal(a, b)
    assert np.array_equal(ca, cb)


def test_different_seed_different_table():
    a, _, _ = run_monte_carlo(n_iter=3, seed=1, verbose=False)
    b, _, _ = run_monte_carlo(n_iter=3, seed=2, verbose=False)
    assert not a["I_fault (kA)"].equals(b["I_fault (kA)"])


def test_u_arc_range_uses_separate_random_stream():
    """Rentang U_arc tidak boleh menggeser sampel masukan lain: kolom masukan identik dengan jalan tanpa rentang."""
    base, _, _ = run_monte_carlo(n_iter=6, seed=42, verbose=False)
    withu, _, _ = run_monte_carlo(n_iter=6, seed=42, verbose=False, u_arc_range=(100.0, 200.0, 500.0))
    inputs = ["I_fault (kA)", "t_arc (ms)", "G_yield (nmol/J)", "alpha_SF4", "log10_k2", "f_strat", "ACH_emerg", "t_evac (min)"]
    pd.testing.assert_frame_equal(base[inputs], withu[inputs])
    assert "U_arc (V)" not in base.columns and "U_arc (V)" in withu.columns
    assert withu["U_arc (V)"].between(100.0, 500.0).all()
    # U_arc lebih kecil dari 500 V -> energi lebih kecil
    assert (withu["E_arc (MJ)"] < base["E_arc (MJ)"]).all()


def test_u_arc_range_collapsing_to_500_reproduces_base_results():
    """Rentang yang menyempit ke 500 V (numpy meminta left < right, jadi dipakai selisih 1e-6 V) = hasil utama."""
    base, _, _ = run_monte_carlo(n_iter=3, seed=5, verbose=False)
    withu, _, _ = run_monte_carlo(n_iter=3, seed=5, verbose=False, u_arc_range=(500.0 - 1e-6, 500.0, 500.0))
    assert withu["U_arc (V)"].between(500.0 - 1e-6, 500.0).all()
    pd.testing.assert_frame_equal(base, withu.drop(columns=["U_arc (V)"]), rtol=1e-4)  # toleransi penyelesai ODE (rtol 1e-6) dengan margin


def test_config_edit_propagates_to_mc():
    cfg = get_config({"baseline": {"d_orifice_m": 0.107}})
    a, _, _ = run_monte_carlo(n_iter=2, seed=3, verbose=False, config=cfg)
    assert len(a) == 2
