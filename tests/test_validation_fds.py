"""V11: perbandingan model ruangan dengan keluaran FDS yang disimpan di validation/data/fds/."""
import pytest

from validation.cases import fds_benchmark as F
from validation.cases import gorenc2018 as g


@pytest.fixture(scope="module")
def result():
    return F.case_fds_benchmark()


def test_data_files_present():
    for case, _ in F.CASES:
        assert (F.FDS_DIR / f"sf6_room_{case}_devc.csv").exists() and (F.FDS_DIR / f"sf6_room_{case}_mass.csv").exists()
    dv = F.load_fds_devc("low")
    assert {"Time", "ALL", "PERSON", "NEAR", "L01", "L20"} <= set(dv.columns)
    assert dv["Time"].iloc[-1] == pytest.approx(3600.0, abs=1.0)


def test_fds_mass_close_to_released_mass(result):
    tbl, _, _ = result
    # massa SF6 di domain FDS tidak boleh melebihi massa yang dilepas model (48,6 kg), dan harus mendekatinya
    for m in tbl["Massa SF6 maks di domain FDS (kg)"]:
        assert 0.9 * 48.6 < m <= 48.7


def test_peak_matches_but_clearing_rate_does_not(result):
    tbl, series, status = result
    assert tbl["Rasio puncak model/FDS"].between(0.95, 1.10).all()
    acc = g.load_criteria()["room_data_acceptance"]
    assert not tbl["Lolos FB dan NMSE"].any()
    assert tbl["FB"].iloc[0] < -acc["abs_fb_max"] and tbl["FB"].iloc[1] > acc["abs_fb_max"]   # arahnya berlawanan
    assert len(series) == 2 * len(F.load_fds_devc("low"))


def test_effective_eps_depends_on_exhaust_position(result):
    tbl, _, _ = result
    lo, hi = tbl["eps terbaik (NMSE)"]
    assert lo > 1.0 > hi
    assert lo / hi > 10                    # selisih sekitar 20 kali
    assert (tbl["NMSE di eps terbaik"] < 0.1).all()


def test_status_and_matrix_row_not_validated(result):
    tbl, _, status = result
    assert not status.lower().startswith("tervalidasi") and "bukan validasi" in status and "antar-model" in status
    rows = F.fds_rows(tbl, status, g.load_criteria())
    assert len(rows) == 1 and rows[0][0].startswith("Model ruangan vs FDS") and rows[0][4] == status


def test_model_baseline_unchanged_by_benchmark(result):
    """Benchmark tidak boleh mengubah konfigurasi: eps hanya dipakai di salinan GISConfig."""
    from sf6gis import GISConfig, get_config
    cfg = GISConfig.from_config(get_config())
    F._model_zone(cfg, [0.0, 600.0], eps=3.0)
    assert cfg.ach_normal == 1.0 and cfg.ach_emergency == 6.0
