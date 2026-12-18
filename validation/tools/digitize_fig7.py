"""Digitalisasi kurva tekanan P1 (terukur dan hitung) dari Fig. 7 Gorenc dkk. (2018).

Sumber: Gorenc, Kovac, dkk., J. Energy 67(3), 14-19 (hlm. 18, Fig. 7 a-d). Gambar tidak
disimpan di repositori (hak cipta); skrip ini hanya butuh dua tangkapan gambar:
  --img-ab : panel a dan b (uji 1 dan 2)
  --img-cd : panel c dan d (uji 3 dan 4)

Cara kerja: kalibrasi sumbu dari kotak plot (piksel garis tepi <-> nilai ujung sumbu),
lalu untuk tiap kolom piksel diambil titik tengah piksel berwarna hijau (terukur) atau
biru (hitung) di dalam kotak, di luar kotak legenda. Ketelitian dasar = 1 piksel
(lihat gorenc2018_fig7_calibration.json). Tumpang tindih garis menutupi sebagian kurva
biru di beberapa rentang; kolom tanpa piksel dibiarkan kosong, tidak diinterpolasi.

Pemakaian:
  python validation/tools/digitize_fig7.py --img-ab AB.png --img-cd CD.png [--qa qa.png]
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "validation" / "data"

# box = (x_kiri, x_kanan, y_atas, y_bawah) dalam piksel gambar asli;
# x_range = (t di tepi kiri, t di tepi kanan) [s]; y_range = (p di tepi bawah, p di tepi atas) [Pa]
# legend = (x0, y0, x1, y1) piksel yang dikecualikan.
PANELS = {
    1: dict(img="ab", label="a", box=(50, 381, 25, 240), x_range=(0.0, 0.7),
            y_range=(5.5e5, 9.5e5), legend=(244, 70, 359, 121)),
    2: dict(img="ab", label="b", box=(40, 385, 342, 557), x_range=(0.0, 1.2),
            y_range=(0.0, 10.0e5), legend=(264, 350, 386, 412)),
    3: dict(img="cd", label="c", box=(68, 402, 24, 249), x_range=(0.0, 1.2),
            y_range=(2.0e5, 12.0e5), legend=(253, 33, 375, 90)),
    4: dict(img="cd", label="d", box=(62.5, 394.5, 341.5, 572.5), x_range=(0.0, 1.2),
            y_range=(2.0e5, 16.0e5), legend=(241, 367, 366, 433)),
}

SOURCE = "Gorenc et al. 2018 J. Energy 67(3) 14-19"


def masks(rgb: np.ndarray) -> dict[str, np.ndarray]:
    r, g, b = (rgb[..., i].astype(int) for i in range(3))
    green = (g > r + 35) & (g > b + 25) & (g > 90)
    blue = (b > r + 50) & (b > g + 25)
    return {"measured": green, "calculated": blue}


def px_to_data(p: dict, x_px, y_px):
    xl, xr, yt, yb = p["box"]
    t0, t1 = p["x_range"]
    p0, p1 = p["y_range"]
    t = t0 + (np.asarray(x_px) - xl) / (xr - xl) * (t1 - t0)
    pr = p0 + (yb - np.asarray(y_px)) / (yb - yt) * (p1 - p0)
    return t, pr


def digitize_panel(rgb: np.ndarray, p: dict) -> dict[str, list[tuple[float, float, float, float]]]:
    xl, xr, yt, yb = p["box"]
    lx0, ly0, lx1, ly1 = p["legend"]
    out = {}
    for series, m in masks(rgb).items():
        m = m.copy()
        m[:, :int(np.ceil(xl))] = False
        m[:, int(np.floor(xr)) + 1:] = False
        m[:int(np.ceil(yt)) + 1, :] = False
        m[int(np.floor(yb)):, :] = False
        m[ly0:ly1 + 1, lx0:lx1 + 1] = False
        pts = []
        for x in range(int(np.ceil(xl)), int(np.floor(xr)) + 1):
            rows = np.where(m[:, x])[0]
            if rows.size == 0:
                continue
            y = rows.mean()
            t, pr = px_to_data(p, x, y)
            pts.append((float(t), float(pr), float(rows.min()), float(rows.max())))
        out[series] = pts
    return out


def run(img_ab: Path, img_cd: Path, qa: Path | None = None) -> None:
    imgs = {"ab": np.array(Image.open(img_ab).convert("RGB")),
            "cd": np.array(Image.open(img_cd).convert("RGB"))}
    rows, calib, result = [], {}, {}
    for tid, p in PANELS.items():
        res = digitize_panel(imgs[p["img"]], p)
        result[tid] = res
        xl, xr, yt, yb = p["box"]
        dt = (p["x_range"][1] - p["x_range"][0]) / (xr - xl)
        dp = (p["y_range"][1] - p["y_range"][0]) / (yb - yt)
        calib[str(tid)] = dict(panel=p["label"], box_px=list(p["box"]), x_range_s=list(p["x_range"]),
                               y_range_pa=list(p["y_range"]), legend_px=list(p["legend"]),
                               px_size_t_s=round(dt, 5), px_size_p_pa=round(dp, 1))
        for series, pts in res.items():
            for t, pr, _, _ in pts:
                rows.append(dict(test_id=tid, series=series, t_s=round(t, 5), p_pa=round(pr, 1),
                                 source=SOURCE, figure="Fig. 7 " + p["label"], journal_page=18))
    DATA.mkdir(parents=True, exist_ok=True)
    with open(DATA / "gorenc2018_fig7_curves.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    meta = dict(
        note=("Kurva didigitalisasi dari tangkapan gambar Fig. 7 (centroid piksel hijau/biru per kolom). "
              "Ketelitian dasar 1 piksel; kurva biru tertutup kurva hijau di sebagian rentang."),
        source=SOURCE, panels=calib)
    (DATA / "gorenc2018_fig7_calibration.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False),
                                                          encoding="utf-8")
    print(f"{len(rows)} titik ditulis ke {DATA / 'gorenc2018_fig7_curves.csv'}")

    if qa is not None:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, axes = plt.subplots(2, 2, figsize=(11, 8.5))
        for ax, (tid, p) in zip(axes.ravel(), PANELS.items()):
            xl, xr, yt, yb = p["box"]
            ax.imshow(imgs[p["img"]])
            ax.set_xlim(xl - 40, xr + 15)
            ax.set_ylim(yb + 30, yt - 25)
            for series, col in (("measured", "k"), ("calculated", "orange")):
                pts = np.array(result[tid][series])
                if pts.size:
                    xs = xl + (pts[:, 0] - p["x_range"][0]) / (p["x_range"][1] - p["x_range"][0]) * (xr - xl)
                    ys = yb - (pts[:, 1] - p["y_range"][0]) / (p["y_range"][1] - p["y_range"][0]) * (yb - yt)
                    ax.plot(xs, ys, ".", ms=1.6, color=col, label=f"{series} (digitasi)")
            ax.set_title(f"Uji {tid} (Fig. 7{p['label']})", fontsize=10)
            ax.axis("off")
        fig.suptitle("Pemeriksaan digitalisasi: titik hitam/oranye di atas gambar asli", fontsize=11)
        h, lab = axes[0, 0].get_legend_handles_labels()
        fig.legend(h, lab, loc="lower center", ncol=2, fontsize=9, markerscale=6, frameon=False)
        fig.tight_layout(rect=(0, 0.04, 1, 0.97))
        fig.savefig(qa, dpi=140)
        plt.close(fig)
        print(f"QA: {qa}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--img-ab", type=Path, required=True)
    ap.add_argument("--img-cd", type=Path, required=True)
    ap.add_argument("--qa", type=Path, default=None)
    a = ap.parse_args()
    run(a.img_ab, a.img_cd, a.qa)
