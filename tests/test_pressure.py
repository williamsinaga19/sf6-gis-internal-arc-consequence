import numpy as np
import pytest

from sf6gis.pressure import delta_p_closed, implied_kp


def test_roundtrip_dp_kp():
    dp = delta_p_closed(1.42e6, 0.3, 0.9, 1.09)
    assert implied_kp(dp, 1.42e6, 0.3, 1.09) == pytest.approx(0.9)


def test_closed_volume_formula_value():
    # (kappa-1) * kp * E / V = 0.09 * 0.9 * 1.42e6 / 0.3 = 3.834e5 Pa
    assert delta_p_closed(1.42e6, 0.3, 0.9, 1.09) == pytest.approx(3.834e5, rel=1e-3)


def test_linear_in_energy_and_inverse_in_volume():
    a = delta_p_closed(1e6, 1.0, 1.0)
    assert delta_p_closed(2e6, 1.0, 1.0) == pytest.approx(2 * a)
    assert delta_p_closed(1e6, 2.0, 1.0) == pytest.approx(a / 2)
    assert np.isfinite(a)
