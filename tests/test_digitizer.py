"""Uji pendigitalisasi Fig. 7 pada gambar sintetis dengan jawaban yang diketahui."""
import numpy as np
import pytest

from validation.tools import digitize_fig7 as d


def _synthetic():
    img = np.full((200, 300, 3), 255, dtype=np.uint8)
    panel = dict(img="ab", label="x", box=(20, 280, 10, 170), x_range=(0.0, 2.0), y_range=(0.0, 100.0), legend=(200, 20, 270, 60))
    xs = np.arange(21, 280)
    t = (xs - 20) / 260 * 2.0
    p = 40.0 * t + 10.0                                   # garis hijau: p = 40 t + 10
    ys = 170 - p / 100.0 * 160
    for x, y in zip(xs, ys):
        img[int(round(y)) - 1:int(round(y)) + 1, x] = (30, 140, 60)
    img[30:34, 210:260] = (30, 70, 170)                   # garis biru di dalam legenda: harus diabaikan
    return img, panel


def test_digitizer_recovers_known_line_within_one_pixel():
    img, panel = _synthetic()
    res = d.digitize_panel(img, panel)
    pts = np.array(res["measured"])
    assert 190 < len(pts) < 259                          # kolom di dalam legenda dikecualikan
    t, p = pts[:, 0], pts[:, 1]
    assert np.abs(p - (40.0 * t + 10.0)).max() < 1.6 * (100.0 / 160.0) + 0.5     # 1 piksel = 0,625 satuan
    assert res["calculated"] == []                       # biru hanya di legenda


def test_px_to_data_corners():
    _, panel = _synthetic()
    assert d.px_to_data(panel, 20, 170) == (pytest.approx(0.0), pytest.approx(0.0))
    assert d.px_to_data(panel, 280, 10) == (pytest.approx(2.0), pytest.approx(100.0))
