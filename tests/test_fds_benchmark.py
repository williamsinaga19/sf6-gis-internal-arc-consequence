"""Tes untuk perangkat benchmark FDS (tanpa menjalankan FDS)."""
import importlib.util
import pathlib
import sys

import numpy as np
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
FDS_DIR = ROOT / "validation" / "fds"


def _load(name):
    spec = importlib.util.spec_from_file_location(name, FDS_DIR / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def gen():
    return _load("make_fds_input")


@pytest.fixture(scope="module")
def lint():
    return _load("check_fds_input")


def test_ramp_mass_matches_ode(gen):
    t, mdot, exact, table = gen.release_table(gen.CFG, gen.CFG.t_sim_max_s)
    assert abs(table - exact) / exact < 0.005
    assert np.all(mdot >= 0)


@pytest.mark.parametrize("case", ["low", "high"])
def test_generated_input_passes_lint(gen, lint, case, tmp_path):
    t, mdot, *_ = gen.release_table(gen.CFG, gen.CFG.t_sim_max_s)
    f = tmp_path / f"sf6_room_{case}.fds"
    f.write_text(gen.build(case, t, mdot), encoding="utf-8")
    assert lint.check(f) == 0


def test_cells_align_with_zones(gen):
    assert abs(gen.HZ * gen.LX * gen.LY - gen.CFG.v_room_m3) < 1e-6
    assert round(gen.CFG.f_strat * gen.NZ) == 5


@pytest.mark.parametrize("bad", [
    lambda s: s.replace("MASS_FLUX(1)", "MASS_FLUXX(1)"),
    lambda s: s.replace("RAMP_MF(1)='LEAK RAMP'", "RAMP_MF(1)='NO RAMP'"),
    lambda s: s.replace("&TAIL /", ""),
    lambda s: s.replace("&VENT XB=25.000000", "&VENT MB='XMAX', XB=25.000000"),
])
def test_lint_catches_mistakes(gen, lint, bad, tmp_path):
    t, mdot, *_ = gen.release_table(gen.CFG, gen.CFG.t_sim_max_s)
    f = tmp_path / "bad.fds"
    f.write_text(bad(gen.build("low", t, mdot)), encoding="utf-8")
    assert lint.check(f) == 1
