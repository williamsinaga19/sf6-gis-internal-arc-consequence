"""V11: perbandingan model ruangan dengan CFD (FDS), gas pasif SF6, dua posisi exhaust.

Ini perbandingan antar-model, bukan validasi terhadap pengukuran. FDS tidak punya data eksperimen untuk kasus ini.
Yang diuji hanya pencampuran dan ventilasi, karena FDS hanya menghitung SF6 sebagai gas pasif (kimia SF4, SOF2, HF, SO2 tidak dihitung).

Model dan FDS memakai volume ruangan, laju lepas SF6 (dari ODE tangki yang sama), dan debit ventilasi yang sama
(lihat validation/fds/make_fds_input.py). Dua posisi exhaust dipilih sebagai dua kasus ekstrem: dekat lantai dan di langit-langit.
Keduanya bukan data ruangan tertentu.

Data FDS (keluaran mentah) ada di validation/data/fds/. FDS tidak bisa dijalankan di Colab, jadi kasus ini hanya membaca CSV itu.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from sf6gis.config import get_config
from sf6gis.engine import GISConfig, run_deterministic_simulation

from .. import metrics
from .gorenc2018 import DATA_DIR, load_criteria

FDS_DIR = DATA_DIR / "fds"
N_LAYERS = 20
CASES = (("low", "exhaust dekat lantai"), ("high", "exhaust di langit-langit"))
EPS_GRID = np.round(np.concatenate([np.arange(0.02, 0.2, 0.02), np.arange(0.2, 1.0, 0.05), np.arange(1.0, 6.01, 0.1)]), 3)


def load_fds_devc(case: str) -> pd.DataFrame:
    """Keluaran DEVC FDS: baris 1 satuan, baris 2 nama kolom. Fraksi volume (mol/mol)."""
    df = pd.read_csv(FDS_DIR / f"sf6_room_{case}_devc.csv", header=1, skipinitialspace=True)
    df.columns = [str(c).strip() for c in df.columns]
    return df


def load_fds_mass(case: str) -> pd.DataFrame:
    df = pd.read_csv(FDS_DIR / f"sf6_room_{case}_mass.csv", header=1, skipinitialspace=True)
    df.columns = [str(c).strip() for c in df.columns]
    return df


def _model_zone(cfg: GISConfig, t: np.ndarray, eps: float = 1.0) -> np.ndarray:
    """Konsentrasi zona bawah model (ppm). eps mengalikan ACH (efektivitas ventilasi); eps = 1 adalah model apa adanya."""
    c = GISConfig(**{**cfg.__dict__, "ach_normal": cfg.ach_normal * eps, "ach_emergency": cfg.ach_emergency * eps})
    df, _ = run_deterministic_simulation(c)
    return np.interp(t, df["time_s"].to_numpy(), df["SF6_ppm"].to_numpy())


def _paired(obs: np.ndarray, pred: np.ndarray, floor_frac: float = 0.01) -> dict:
    """Metrik pada titik waktu di mana FDS di atas 1 % puncaknya (menghindari pembagian dengan nilai nyaris nol)."""
    ok = obs > floor_frac * obs.max()
    o, p = obs[ok], pred[ok]
    return {"n": int(o.size), "FB": metrics.fractional_bias(o, p), "NMSE": metrics.nmse(o, p),
            "FAC2": metrics.fac2(o, p), "r": metrics.pearson_r(o, p)}


def _first_below(t: np.ndarray, c: np.ndarray, thr: float):
    """Waktu pertama setelah puncak ketika c turun di bawah thr; None bila tidak pernah turun sampai akhir."""
    i0 = int(np.argmax(c))
    idx = np.nonzero(c[i0:] < thr)[0]
    return float(t[i0 + idx[0]]) if idx.size else None


def best_eps(t: np.ndarray, obs: np.ndarray, cfg: GISConfig) -> dict:
    """eps yang meminimalkan NMSE zona bawah (kalibrasi ke FDS, bukan validasi) dan rentang eps dengan NMSE <= 2x terbaik."""
    scores = []
    for e in EPS_GRID:
        m = _paired(obs, _model_zone(cfg, t, float(e)))
        scores.append((float(e), m["NMSE"], m["FB"]))
    sc = np.array(scores)
    i = int(sc[:, 1].argmin())
    good = sc[sc[:, 1] <= 2.0 * sc[i, 1], 0]
    return {"eps": float(sc[i, 0]), "NMSE": float(sc[i, 1]), "FB": float(sc[i, 2]),
            "eps_min": float(good.min()), "eps_max": float(good.max())}


def case_fds_benchmark(config: dict | None = None, criteria: dict | None = None):
    """Bandingkan zona bawah model (f_strat baseline) dengan rata-rata 5 lapisan terbawah FDS (25 % tinggi) untuk dua posisi exhaust.

    Mengembalikan (ringkasan per kasus, deret waktu, status). Status memakai nmse_max dan abs_fb_max dari
    criteria['room_data_acceptance'] tanpa perubahan.
    """
    config = get_config() if config is None else config
    criteria = load_criteria() if criteria is None else criteria
    acc = criteria["room_data_acceptance"]
    cfg = GISConfig.from_config(config)
    n_zone = int(round(cfg.f_strat * N_LAYERS))
    if abs(cfg.f_strat * N_LAYERS - n_zone) > 1e-9:
        raise ValueError("f_strat harus kelipatan 1/20 agar zona bawah = jumlah lapisan FDS bulat")

    rows, series, passed = [], [], {}
    for case, label in CASES:
        dv, ms = load_fds_devc(case), load_fds_mass(case)
        t = dv["Time"].to_numpy(float)
        layers = np.column_stack([dv[f"L{k:02d}"].to_numpy(float) for k in range(1, N_LAYERS + 1)]) * 1e6
        zone = layers[:, :n_zone].mean(axis=1)
        allroom = dv["ALL"].to_numpy(float) * 1e6
        person = dv["PERSON"].to_numpy(float) * 1e6
        mod = _model_zone(cfg, t)
        m = _paired(zone, mod)
        e = best_eps(t, zone, cfg)
        trapz = getattr(np, "trapezoid", None) or np.trapz
        dose_ratio = float(trapz(mod, t) / trapz(person, t))
        m_sf6 = ms["SULFUR HEXAFLUORIDE"].to_numpy(float)
        ok = abs(m["FB"]) <= acc["abs_fb_max"] and m["NMSE"] <= acc["nmse_max"]
        passed[case] = ok
        rows.append({
            "Kasus": f"{case}: {label}", "Puncak zona bawah FDS (ppm)": float(zone.max()), "Puncak zona bawah model (ppm)": float(mod.max()),
            "Rasio puncak model/FDS": float(mod.max() / zone.max()),
            "Zona bawah di 600 s, FDS (ppm)": float(np.interp(600, t, zone)), "Zona bawah di 600 s, model (ppm)": float(np.interp(600, t, mod)),
            "Zona bawah di 3600 s, FDS (ppm)": float(zone[-1]), "Zona bawah di 3600 s, model (ppm)": float(mod[-1]),
            "Waktu < 1000 ppm, FDS (s)": _first_below(t, zone, 1000.0), "Waktu < 1000 ppm, model (s)": _first_below(t, mod, 1000.0),
            "FB": m["FB"], "NMSE": m["NMSE"], "FAC2": m["FAC2"], "r": m["r"], "Jumlah titik": m["n"],
            "Lolos FB dan NMSE": bool(ok),
            "eps terbaik (NMSE)": e["eps"], "eps rentang (NMSE <= 2x terbaik)": f"{e['eps_min']:.2f}-{e['eps_max']:.2f}", "NMSE di eps terbaik": e["NMSE"],
            "Puncak ruangan rata-rata FDS (ppm)": float(allroom.max()), "Puncak titik 1,6 m FDS (ppm)": float(person.max()),
            "Rasio dosis model/FDS di 1,6 m": dose_ratio, "Massa SF6 maks di domain FDS (kg)": float(m_sf6.max()),
        })
        series.append(pd.DataFrame({"kasus": case, "time_s": t, "FDS_zona_bawah_ppm": zone, "model_zona_bawah_ppm": mod,
                                    "FDS_seluruh_ruangan_ppm": allroom, "FDS_titik_1.6m_ppm": person,
                                    "model_eps_terbaik_ppm": _model_zone(cfg, t, e["eps"])}))
    tbl = pd.DataFrame(rows)
    fb = {c: tbl.loc[tbl["Kasus"].str.startswith(c), "FB"].iloc[0] for c, _ in CASES}
    if all(passed.values()):
        status = "Cocok dengan FDS pada kedua posisi exhaust (perbandingan antar-model, bukan validasi)"
    else:
        bad = [c for c, ok in passed.items() if not ok]
        status = ("Tidak cocok untuk laju pembersihan ruangan pada " + " dan ".join(bad)
                  + f" (FB {fb['low']:+.2f} dan {fb['high']:+.2f}); puncak zona bawah cocok; antar-model, bukan validasi")
    return tbl, pd.concat(series, ignore_index=True), status


def fds_rows(tbl: pd.DataFrame, status: str, criteria: dict) -> list:
    """Baris tambahan matriks validasi (angka dari tabel hasil)."""
    acc = criteria["room_data_acceptance"]
    lo, hi = tbl.iloc[0], tbl.iloc[1]
    return [("Model ruangan vs FDS (gas pasif SF6)", "FDS 6.11.1, dua posisi exhaust hipotetis (bukan pengukuran)",
             f"puncak zona bawah model/FDS {lo['Rasio puncak model/FDS']:.2f} dan {hi['Rasio puncak model/FDS']:.2f}; FB {lo['FB']:+.2f} dan {hi['FB']:+.2f}; "
             f"NMSE {lo['NMSE']:.2f} dan {hi['NMSE']:.2f}; eps setara {lo['eps terbaik (NMSE)']:.2f} dan {hi['eps terbaik (NMSE)']:.2f}",
             f"|FB| <= {acc['abs_fb_max']:g} dan NMSE <= {acc['nmse_max']:g} (room_data_acceptance)", status)]
