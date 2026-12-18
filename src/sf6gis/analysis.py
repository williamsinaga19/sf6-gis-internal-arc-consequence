"""Analisis tingkat-tinggi yang dipakai notebook 01 dan uji regresi: skenario deterministik, konsistensi literatur, screening.

Semua fungsi mengembalikan DataFrame/dict; tidak ada pencetakan atau gambar (gambar dibuat di notebook).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.integrate import cumulative_trapezoid

from .config import P_ATM, R_GAS, build_probit_models, get_config
from .engine import GISConfig, run_deterministic_simulation
from .toxicology import evaluate_consequences, lc_model_units, lc_ppm, max_rolling_twa, s2f10_ppb


def run_scenarios(config: dict | None = None):
    """Empat skenario deterministik. Kembalikan (results {kunci: (df_eval, meta)}, df_summary, label {kunci: teks})."""
    config = get_config() if config is None else config
    models = build_probit_models(config)
    sets = dict(config["probit_sets"])
    labels = {k: v["label"] for k, v in config["scenarios"].items()}
    results, rows = {}, []
    for key, sc in config["scenarios"].items():
        df_sim, meta = run_deterministic_simulation(GISConfig.from_config(config, **sc["overrides"]))
        df_eval = evaluate_consequences(df_sim, sets=sets, models=models)
        results[key] = (df_eval, meta)
        i10 = int(np.argmin(np.abs(df_eval["time_min"] - 10.0)))
        i30 = int(np.argmin(np.abs(df_eval["time_min"] - 30.0)))
        rows.append({
            "Skenario": sc["label"], "E_arc (MJ)": round(meta["E_arc_MJ"], 2),
            "Dec. Gas (%)": round(meta["Dec_pct_in_tank"], 2),
            "Peak HF (ppm)": round(df_eval["HF_ppm"].max(), 1), "Peak SO2 (ppm)": round(df_eval["SO2_ppm"].max(), 1),
            "Peak SOF2 (ppm)": round(df_eval["SOF2_ppm"].max(), 1), "Min O2 (%)": round(df_eval["O2_pct"].min(), 2),
            "Pf 10m BEVI (%)": round(df_eval["Pf_Total_BEVI_pct"].iloc[i10], 2),
            "Pf 30m BEVI (%)": round(df_eval["Pf_Total_BEVI_pct"].iloc[i30], 2),
            "Pf 30m RIVM2018 (%)": round(df_eval["Pf_Total_RIVM2018_pct"].iloc[i30], 2),
            "Pf 30m CCPS (%)": round(df_eval["Pf_Total_CCPS_pct"].iloc[i30], 2),
            "Pf 30m AEGL-n2 (%)": round(df_eval["Pf_Total_AEGL_n2_pct"].iloc[i30], 2),
        })
    return results, pd.DataFrame(rows), labels


def unit_fix_table(results: dict, labels: dict, config: dict | None = None) -> pd.DataFrame:
    """Efek perbaikan satuan probit: perilaku v1 (satuan salah) vs v3, untuk S3 dan S4."""
    config = get_config() if config is None else config
    models = build_probit_models(config)
    sets_cmp = dict(config["probit_sets_compare"])
    rows = []
    for key in ("S3", "S4"):
        cmp = evaluate_consequences(results[key][0], sets=sets_cmp, models=models)
        i30 = int(np.argmin(np.abs(cmp["time_min"] - 30.0)))
        rows.append({
            "Skenario": labels[key],
            "BEVI v1 (satuan salah)": cmp["Pf_Total_V1_BEVI_pct"].iloc[i30],
            "BEVI v3, HF saja diperbaiki": cmp["Pf_Total_BEVI_SO2CCPS_pct"].iloc[i30],
            "BEVI v3 (HF + SO2 Bevi)": results[key][0]["Pf_Total_BEVI_pct"].iloc[i30],
            "CCPS v1 (satuan salah)": cmp["Pf_Total_V1_CCPS_pct"].iloc[i30],
            "CCPS v3": results[key][0]["Pf_Total_CCPS_pct"].iloc[i30],
            "RIVM 2018 v3": results[key][0]["Pf_Total_RIVM2018_pct"].iloc[i30],
        })
    return pd.DataFrame(rows).round(2)


def literature_check(config: dict | None = None):
    """Konsentrasi letal tiap model probit dan reproduksi angka acuan sumber.

    Kembalikan (df_lc_hf, df_lc_so2, df_lit). ``df_lit['Status']`` bernilai OK bila selisih di bawah toleransi.
    """
    config = get_config() if config is None else config
    models = build_probit_models(config)
    rows = []
    for nm in ["HF_BEVI", "HF_RIVM2018", "HF_CCPS", "HF_AEGL_N2", "HF_BEVI_V1", "HF_CCPS_V1"]:
        rows.append({"Model HF": nm, "LC1 30 mnt (ppm)": lc_ppm(models, nm, 30, 0.01),
                     "LC1 60 mnt (ppm)": lc_ppm(models, nm, 60, 0.01), "LC50 60 mnt (ppm)": lc_ppm(models, nm, 60, 0.50)})
    df_lc_hf = pd.DataFrame(rows).round(1)
    rows = []
    for nm in ("SO2_BEVI", "SO2_CCPS"):
        rows.append({"Model SO2": nm, "LC1 60 mnt (ppm)": lc_ppm(models, nm, 60, 0.01),
                     "LC50 60 mnt (ppm)": lc_ppm(models, nm, 60, 0.50)})
    df_lc_so2 = pd.DataFrame(rows).round(1)

    rows = []

    def add(item, model_val, ref_val, source, tol=3.0):
        diff = (model_val / ref_val - 1.0) * 100.0
        rows.append({"Butir": item, "Nilai model": round(model_val, 2), "Nilai acuan": ref_val,
                     "Selisih (%)": round(diff, 2), "Sumber acuan": source, "Status": "OK" if abs(diff) < tol else "CEK"})

    for t_min, lc01, lc1 in ((60, 46.0, 67.0), (30, 86.0, 126.0)):
        add(f"RIVM 2018 LC0,1 {t_min} mnt (mg/m3)", lc_model_units(models, "HF_RIVM2018", t_min, 0.001), lc01, "RIVM (2018), tabel LC-values")
        add(f"RIVM 2018 LC1 {t_min} mnt (mg/m3)", lc_model_units(models, "HF_RIVM2018", t_min, 0.01), lc1, "RIVM (2018), tabel LC-values")
    add("Perry & Articola (CCPS) 1 % fatalitas, 30 mnt (ppm)", lc_ppm(models, "HF_CCPS", 30, 0.01), 165.0,
        "EPA HF Report to Congress, Exh. V-4", tol=1.0)
    add("Bevi HF LC50 60 mnt: kolom ppmv vs kolom mg/m3 (ppm)", lc_ppm(models, "HF_BEVI", 60, 0.5),
        lc_ppm(models, "HF_BEVI_MGM3", 60, 0.5), "Bevi Tabel 15", tol=1.0)
    add("Bevi SO2 LC50 60 mnt: kolom ppmv vs kolom mg/m3 (ppm)", lc_ppm(models, "SO2_BEVI", 60, 0.5),
        lc_ppm(models, "SO2_BEVI_MGM3", 60, 0.5), "Bevi Tabel 15", tol=1.0)
    return df_lc_hf, df_lc_so2, pd.DataFrame(rows)


def screening_tables(results: dict, labels: dict, config: dict | None = None):
    """Screening SOF2 (vs konsentrasi letal tikus) dan sensitivitas S2F10. Kembalikan (df_sof2, df_s2f10)."""
    config = get_config() if config is None else config
    scr = config["screening"]
    rows = []
    for key, (df_ev, _) in results.items():
        t = df_ev["time_min"].to_numpy()
        twa60 = max_rolling_twa(t, df_ev["SOF2_ppm"], 60.0)
        rows.append({"Skenario": labels[key], "Peak SOF2 (ppm)": df_ev["SOF2_ppm"].max(), "Rata-rata 60 mnt (ppm)": twa60,
                     "Peak / 100 ppm": df_ev["SOF2_ppm"].max() / scr["sof2_lethal_ppm_60min"],
                     "Rata-rata 60 mnt / 100 ppm": twa60 / scr["sof2_lethal_ppm_60min"],
                     "Rata-rata 60 mnt / 260 ppm": twa60 / scr["sof2_ldlo_ppm_60min"]})
    df_sof2 = pd.DataFrame(rows).round(3)

    rows = []
    for key in ("S2", "S4"):
        df_ev, meta = results[key]
        t = df_ev["time_min"].to_numpy()
        for y_n in scr["s2f10_yield_nmol_j"]:
            for surv in scr["s2f10_survival"]:
                s2 = s2f10_ppb(df_ev, meta, y_n, surv)
                dose30 = float(np.interp(30.0, t, cumulative_trapezoid(s2 / 1e3, t, initial=0.0)))
                rows.append({"Skenario": key, "Yield (nmol/J)": y_n, "Fraksi selamat": surv, "Peak (ppb)": s2.max(),
                             "Peak / TLV 10 ppb": s2.max() / scr["s2f10_tlv_ppb"],
                             "Dosis 30 mnt (ppm.mnt)": dose30, "Dosis / LC50 tikus (127)": dose30 / scr["s2f10_lc50_ppm_min"]})
    return df_sof2, pd.DataFrame(rows).round(4)


def inventory_and_asphyxia(results: dict, config: dict | None = None) -> dict:
    """Inventori produk dekomposisi vs kriteria IEEE (SO2+SOF2 > 1 % v) dan SF6 maksimum di zona bawah."""
    config = get_config() if config is None else config
    scr = config["screening"]
    base_cfg = GISConfig.from_config(config)
    _, meta0 = run_deterministic_simulation(base_cfg)
    v_gas_m3 = meta0["N_SF6_mol"] * R_GAS * (base_cfg.t_room_c + 273.15) / P_ATM
    return {
        "inv_pct": meta0["Dec_pct_in_tank"], "crit_pct": scr["ieee_heavily_arced_frac"] * 100.0,
        "N_dec_mol": meta0["N_dec_mol"], "N_SF6_mol": meta0["N_SF6_mol"],
        "sf6_peak_lower_pct": max(results[k][0]["SF6_ppm"].max() for k in results) / 1e4,
        "v_gas_m3": v_gas_m3, "frac_room_pct": v_gas_m3 / base_cfg.v_room_m3 * 100.0,
        "asphyxia_limit_pct": scr["ieee_asphyxia_sf6_pct"],
    }


def wilson_ci(k: int, n: int, z: float = 1.959964):
    """Interval kepercayaan Wilson untuk proporsi k/n."""
    p = k / n
    den = 1 + z ** 2 / n
    mid = (p + z ** 2 / (2 * n)) / den
    half = z * np.sqrt(p * (1 - p) / n + z ** 2 / (4 * n ** 2)) / den
    return max(0.0, mid - half), min(1.0, mid + half)
