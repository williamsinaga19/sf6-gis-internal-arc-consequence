"""Ukuran kecocokan model dengan data terukur (konsentrasi), untuk dipakai begitu ada data.

Dipakai juga sebagai informasi di V9 (Sun dkk.). Konvensi: obs = terukur, pred = prediksi model.
Fractional bias (FB) positif berarti model menaksir terlalu rendah; negatif berarti terlalu tinggi.
"""
from __future__ import annotations

import numpy as np


def _arr(x):
    return np.asarray(x, dtype=float).ravel()


def fractional_bias(obs, pred) -> float:
    o, p = _arr(obs), _arr(pred)
    return float(2.0 * (o.mean() - p.mean()) / (o.mean() + p.mean()))


def nmse(obs, pred) -> float:
    """Normalized mean square error: mean((o-p)^2) / (mean(o) * mean(p))."""
    o, p = _arr(obs), _arr(pred)
    return float(np.mean((o - p) ** 2) / (o.mean() * p.mean()))


def fac2(obs, pred) -> float:
    """Fraksi pasangan data dengan 0,5 <= pred/obs <= 2."""
    o, p = _arr(obs), _arr(pred)
    ok = o > 0
    ratio = p[ok] / o[ok]
    return float(np.mean((ratio >= 0.5) & (ratio <= 2.0)))


def pearson_r(obs, pred) -> float:
    return float(np.corrcoef(_arr(obs), _arr(pred))[0, 1])


def slope_intercept(obs, pred) -> tuple[float, float]:
    """Regresi linear pred = a + b * obs; mengembalikan (b, a)."""
    b, a = np.polyfit(_arr(obs), _arr(pred), 1)
    return float(b), float(a)


def evaluate(obs, pred, criteria: dict) -> dict:
    """Terapkan kriteria ASTM D5157 (seperti dipakai Arnold dkk. 2017) pada satu pasang deret data.

    criteria: kunci r_min, slope_range, intercept_max_frac_of_mean, nmse_max, abs_fb_max.
    Butuh minimal 3 titik. FAC2 dilaporkan sebagai informasi, tanpa ambang.
    """
    o, p = _arr(obs), _arr(pred)
    if o.size < 3 or o.size != p.size:
        raise ValueError("butuh deret obs dan pred sama panjang, minimal 3 titik")
    r = pearson_r(o, p)
    b, a = slope_intercept(o, p)
    fb, nm = fractional_bias(o, p), nmse(o, p)
    checks = {
        "r": (r, r >= criteria["r_min"]),
        "slope": (b, criteria["slope_range"][0] <= b <= criteria["slope_range"][1]),
        "intercept/mean(obs)": (a / o.mean(), abs(a) <= criteria["intercept_max_frac_of_mean"] * o.mean()),
        "NMSE": (nm, nm <= criteria["nmse_max"]),
        "FB": (fb, abs(fb) <= criteria["abs_fb_max"]),
    }
    return {"nilai": {k: v[0] for k, v in checks.items()}, "lolos": {k: bool(v[1]) for k, v in checks.items()},
            "semua_lolos": all(v[1] for v in checks.values()), "FAC2": fac2(o, p)}
