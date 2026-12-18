"""Pemeriksaan ringan notebook: valid, semua sel kode dapat dikompilasi, sel setup ada, dan keluaran tersimpan tanpa galat."""
import ast
import json
from pathlib import Path

import pytest

NB_DIR = Path(__file__).resolve().parents[1] / "notebooks"
NOTEBOOKS = sorted(NB_DIR.glob("0*.ipynb")) + sorted((NB_DIR / "legacy").glob("*.ipynb"))


def _load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_notebooks_exist():
    names = {p.name for p in NOTEBOOKS}
    assert "01_model_utama.ipynb" in names and "02_verifikasi_validasi.ipynb" in names
    assert any("legacy" in str(p) for p in NOTEBOOKS)


@pytest.mark.parametrize("path", NOTEBOOKS, ids=lambda p: p.name)
def test_notebook_structure_and_code_compiles(path):
    nbformat = pytest.importorskip("nbformat")
    nb = nbformat.read(str(path), as_version=4)
    nbformat.validate(nb)
    for i, cell in enumerate(nb.cells):
        if cell.cell_type == "code":
            ast.parse("".join(cell.source), filename=f"{path.name}:cell{i}")


@pytest.mark.parametrize("path", NOTEBOOKS, ids=lambda p: p.name)
def test_notebook_saved_outputs_have_no_errors(path):
    nb = _load(path)
    code = [c for c in nb["cells"] if c["cell_type"] == "code"]
    assert code and all(c.get("outputs") is not None for c in code)
    errors = [o for c in code for o in c["outputs"] if o.get("output_type") == "error"]
    assert not errors, errors[:1]
    assert all(c.get("execution_count") for c in code), "ada sel kode yang belum dieksekusi (output tersimpan wajib)"


@pytest.mark.parametrize("name", ["01_model_utama.ipynb", "02_verifikasi_validasi.ipynb"])
def test_new_notebooks_use_package_and_have_colab_setup(name):
    nb = _load(NB_DIR / name)
    src = "\n".join("".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code")
    assert "git\", \"clone\"" in src and "REPO_URL" in src and "import sf6gis" in src
    assert "def run_deterministic_simulation" not in src      # kode model ada di src/, bukan di notebook
