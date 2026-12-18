"""Verifikasi numerik: setiap uji di sf6gis.checks dijalankan sebagai kasus pytest tersendiri."""
import pytest

from sf6gis.checks import CHECKS, run_self_checks


@pytest.mark.parametrize("name,fn", CHECKS, ids=[c[0][:60] for c in CHECKS])
def test_check(name, fn):
    fn()


def test_run_self_checks_returns_full_log():
    log = run_self_checks(verbose=False)
    assert len(log) == len(CHECKS)
    assert all(status == "LULUS" for _, status, _ in log)
