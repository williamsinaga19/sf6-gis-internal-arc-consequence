"""Membandingkan hasil FDS (gas pasif SF6) dengan model ruangan dua zona.

Masukan : folder berisi sf6_room_low_devc.csv dan/atau sf6_room_high_devc.csv (keluaran FDS), opsional *_mass.csv.
Keluaran: fds_vs_model_<kasus>.csv, fds_vs_model_<kasus>.png, ringkasan di layar dan fds_vs_model_summary.json,
          semuanya di folder hasil (default: validation/fds/results).

Yang dilaporkan:
  * zona bawah FDS (rata-rata N lapisan terbawah, N = f x 20) lawan konsentrasi zona bawah model dengan f_strat = f,
    untuk beberapa nilai f, dengan FB, NMSE, FAC2, dan r (validation/metrics.py; obs = FDS, pred = model);
  * titik orang (z = 1,6 m) lawan zona bawah model: apakah model konservatif untuk orang di ruangan;
  * rata-rata seluruh ruangan lawan f x konsentrasi zona bawah model (konsistensi massa).
Ini perbandingan antar-model (benchmark), bukan validasi terhadap pengukuran.

Pemakaian:  python validation/fds/compare_fds.py <folder_keluaran_fds> [--out folder]
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))
from sf6gis import get_config  # noqa: E402
from sf6gis.engine import GISConfig, run_deterministic_simulation  # noqa: E402
from validation import metrics  # noqa: E402

NZ = 20
F_LIST = (0.10, 0.15, 0.20, 0.25, 0.30, 0.40, 0.50, 1.00)


def read_devc(path: pathlib.Path) -> pd.DataFrame:
    """CSV keluaran FDS: baris 1 satuan, baris 2 nama kolom."""
    df = pd.read_csv(path, header=1, skipinitialspace=True)
    df.columns = [str(c).strip().strip('"') for c in df.columns]
    if "Time" not in df.columns:
        raise ValueError(f"{path.name}: kolom 'Time' tidak ada; kolom: {list(df.columns)[:6]}")
    missing = [f"L{k:02d}" for k in range(1, NZ + 1) if f"L{k:02d}" not in df.columns]
    if missing:
        raise ValueError(f"{path.name}: kolom lapisan hilang: {missing[:3]}...")
    return df


def model_series(t: np.ndarray, f: float, cfg0: GISConfig) -> np.ndarray:
    cfg = GISConfig(**{**cfg0.__dict__, "f_strat": f})
    df, _ = run_deterministic_simulation(cfg)
    return np.interp(t, df["time_s"].to_numpy(), df["SF6_ppm"].to_numpy())


def paired_metrics(obs: np.ndarray, pred: np.ndarray, t: np.ndarray, floor_frac=0.01) -> dict:
    """Metrik pada pasangan waktu di mana FDS di atas 1 % puncaknya (menghindari pembagian dengan nilai nyaris nol)."""
    ok = obs > floor_frac * obs.max()
    o, p = obs[ok], pred[ok]
    if o.size < 3:
        return {"n": int(o.size)}
    return {"n": int(o.size), "FB": metrics.fractional_bias(o, p), "NMSE": metrics.nmse(o, p),
            "FAC2": metrics.fac2(o, p), "r": metrics.pearson_r(o, p)}


def compare_case(case: str, csv: pathlib.Path, outdir: pathlib.Path, cfg0: GISConfig) -> dict:
    d = read_devc(csv)
    t = d["Time"].to_numpy(float)
    layers = np.column_stack([d[f"L{k:02d}"].to_numpy(float) for k in range(1, NZ + 1)]) * 1e6   # ppm
    person = d["PERSON"].to_numpy(float) * 1e6 if "PERSON" in d else None
    allroom = d["ALL"].to_numpy(float) * 1e6 if "ALL" in d else layers.mean(axis=1)

    rows, tab = [], {"time_s": t}
    for f in F_LIST:
        n = int(round(f * NZ))
        fds_zone = layers[:, :n].mean(axis=1)
        mod = model_series(t, f, cfg0)
        m = paired_metrics(fds_zone, mod, t)
        rows.append({"f_strat": f, "lapisan": n, "puncak_FDS_ppm": float(fds_zone.max()), "puncak_model_ppm": float(mod.max()), **m})
        tab[f"FDS_zona_f{f:.2f}"] = fds_zone
        tab[f"model_f{f:.2f}"] = mod
    tab["FDS_seluruh_ruangan"] = allroom
    if person is not None:
        tab["FDS_orang_1.6m"] = person
    pd.DataFrame(tab).to_csv(outdir / f"fds_vs_model_{case}.csv", index=False)

    base = next(r for r in rows if abs(r["f_strat"] - cfg0.f_strat) < 1e-9)
    mod0 = model_series(t, cfg0.f_strat, cfg0)
    out = {"kasus": case, "f_model": cfg0.f_strat, "per_f": rows}
    # seluruh ruangan: model menaruh semua gas di zona bawah, jadi rata-rata ruangan model = f x C_zona
    out["seluruh_ruangan"] = {"puncak_FDS_ppm": float(allroom.max()), "puncak_model_ppm": float((cfg0.f_strat * mod0).max()),
                              **paired_metrics(allroom, cfg0.f_strat * mod0, t)}
    if person is not None:
        dose_fds, dose_mod = float(np.trapezoid(person, t)) if hasattr(np, "trapezoid") else float(np.trapz(person, t)), \
            float(np.trapezoid(mod0, t)) if hasattr(np, "trapezoid") else float(np.trapz(mod0, t))
        out["orang"] = {"puncak_FDS_ppm": float(person.max()), "puncak_model_zona_bawah_ppm": float(mod0.max()),
                        "rasio_puncak_model_per_FDS": float(mod0.max() / person.max()) if person.max() > 0 else None,
                        "rasio_dosis_model_per_FDS": dose_mod / dose_fds if dose_fds > 0 else None,
                        **paired_metrics(person, mod0, t)}
    best = min((r for r in rows if "NMSE" in r and r["f_strat"] < 1.0), key=lambda r: r["NMSE"], default=None)
    out["f_terbaik_menurut_NMSE_zona"] = best["f_strat"] if best else None
    out["catatan"] = [
        "Benchmark antar-model pada gas pasif, bukan validasi terhadap pengukuran.",
        "Zona FDS = rata-rata horizontal N lapisan terbawah (lapisan setebal sama); volume padat GIS tidak dikoreksi.",
    ]

    mass_csv = csv.with_name(csv.name.replace("_devc.csv", "_mass.csv"))
    if mass_csv.exists():
        md = pd.read_csv(mass_csv, header=1, skipinitialspace=True)
        col = next((c for c in md.columns if "SULFUR" in str(c).upper()), None)
        if col is not None:
            out["massa_maks_FDS_kg"] = float(md[col].max())
    plot(case, t, layers, person, allroom, mod0, cfg0, outdir)
    return out


def plot(case, t, layers, person, allroom, mod0, cfg0, outdir):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, (a, b) = plt.subplots(1, 2, figsize=(7.2, 3.2), gridspec_kw={"width_ratios": [1.5, 1]})
    n0 = int(round(cfg0.f_strat * NZ))
    a.plot(t / 60, mod0, color="#B3261E", lw=1.8, label=f"model, zona bawah (f = {cfg0.f_strat:g})")
    a.plot(t / 60, layers[:, :n0].mean(axis=1), color="#2F5D8A", lw=1.8, label=f"FDS, {n0} lapisan terbawah")
    if person is not None:
        a.plot(t / 60, person, color="#2F5D8A", lw=1.2, ls="--", label="FDS, titik orang (1,6 m)")
    a.plot(t / 60, allroom, color="#6B6B6B", lw=1.2, label="FDS, seluruh ruangan")
    a.set_xlabel("waktu (menit)")
    a.set_ylabel("SF₆ (ppmv)")
    a.legend(frameon=False, fontsize=7)
    for s in ("top", "right"):
        a.spines[s].set_visible(False)
        b.spines[s].set_visible(False)
    dz = np.linspace(0, 1, NZ + 1)
    zc = (dz[:-1] + dz[1:]) / 2
    for tt, ls in ((60, "-"), (300, "--"), (900, ":"), (3000, "-.")):
        i = int(np.argmin(np.abs(t - tt)))
        b.plot(layers[i], zc, color="#2F5D8A", lw=1.4, ls=ls, label=f"t = {tt / 60:g} menit")
    b.axhline(cfg0.f_strat, color="#6B6B6B", lw=0.9, ls=(0, (4, 3)))
    b.set_xlabel("SF₆ (ppmv), rata-rata horizontal")
    b.set_ylabel("tinggi / tinggi ruangan")
    b.legend(frameon=False, fontsize=7)
    fig.tight_layout()
    fig.savefig(outdir / f"fds_vs_model_{case}.png", dpi=200, facecolor="white")
    plt.close(fig)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", type=pathlib.Path, help="folder keluaran FDS")
    ap.add_argument("--out", type=pathlib.Path, default=pathlib.Path(__file__).with_name("results"))
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    cfg0 = GISConfig.from_config(get_config())
    summary, found = [], 0
    for case in ("low", "high"):
        csv = a.folder / f"sf6_room_{case}_devc.csv"
        if not csv.exists():
            print(f"[{case}] {csv.name} tidak ditemukan, dilewati")
            continue
        found += 1
        r = compare_case(case, csv, a.out, cfg0)
        summary.append(r)
        print(f"\n=== exhaust {case} ===")
        print(f"{'f':>5} {'lap':>3} {'FDS maks':>10} {'model maks':>11} {'FB':>7} {'NMSE':>7} {'FAC2':>6} {'r':>6}")
        for x in r["per_f"]:
            if "FB" in x:
                print(f"{x['f_strat']:5.2f} {x['lapisan']:3d} {x['puncak_FDS_ppm']:10.0f} {x['puncak_model_ppm']:11.0f} "
                      f"{x['FB']:7.2f} {x['NMSE']:7.2f} {x['FAC2']:6.2f} {x['r']:6.2f}")
        if "orang" in r:
            o = r["orang"]
            print(f"orang (1,6 m): FDS maks {o['puncak_FDS_ppm']:.0f} ppm; model zona bawah maks {o['puncak_model_zona_bawah_ppm']:.0f} ppm; "
                  f"rasio puncak model/FDS {o['rasio_puncak_model_per_FDS']:.2f}; rasio dosis {o['rasio_dosis_model_per_FDS']:.2f}")
        print("f terbaik menurut NMSE (zona bawah):", r["f_terbaik_menurut_NMSE_zona"])
    if not found:
        print("tidak ada berkas *_devc.csv di", a.folder)
        return 1
    (a.out / "fds_vs_model_summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print("\nringkasan:", a.out / "fds_vs_model_summary.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
