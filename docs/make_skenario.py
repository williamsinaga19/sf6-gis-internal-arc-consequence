"""Menggambar skema skenario yang dimodelkan (docs/skenario.png). Skema, tidak berskala.
Nilai di gambar diambil dari DEFAULT_CONFIG (src/sf6gis/config.py).
Jalankan dari folder repositori: python docs/make_skenario.py
"""
import sys, pathlib
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch, Polygon, Circle, FancyArrowPatch

root = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "src"))
from sf6gis import get_config

b = get_config()["baseline"]
fmt = lambda x, d=0: f"{x:,.{d}f}".replace(",", ".")
V = fmt(b["v_room_m3"])
M = fmt(b["m_sf6_init_kg"])
P = fmt(b["p1_init_pa"] / 1e3)
I = fmt(b["i_fault_a"] / 1e3)
D = fmt(b["d_orifice_m"] * 1e3)
STRAT = fmt(b["f_strat"] * 100)
G = fmt(b["g_yield_mol_j"] * 1e9)
RH = fmt(b["rh_frac"] * 100)
T = fmt(b["t_room_c"])
ACH1 = str(b["ach_normal"]).replace(".", ",")
ACH2 = fmt(b["ach_emergency"])
TEX = fmt(b["t_exhaust_on_s"])

BASE = "#222222"; GREY = "#6B6B6B"
BLUE = "#2F5D8A"; ORANGE = "#D98324"; RED = "#B3261E"

plt.rcParams.update({"font.size": 9, "axes.titlesize": 10, "savefig.dpi": 300})
fig, ax = plt.subplots(figsize=(7.2, 5.4))
ax.set_xlim(0, 100); ax.set_ylim(-25, 58); ax.axis("off")

# ruangan dan zona
room_top, room_bot = 50, 2
low_top = room_bot + (room_top - room_bot) * b["f_strat"]
ax.add_patch(Rectangle((2, room_bot), 96, room_top - room_bot, fc="#F4F4F4", ec=BASE, lw=1.6))
ax.add_patch(Rectangle((2, room_bot), 96, low_top - room_bot, fc=ORANGE, alpha=0.16, ec="none"))
ax.plot([2, 98], [low_top, low_top], ls=(0, (4, 3)), color=GREY, lw=1)
ax.text(5, 47.2, f"Ruang tertutup, {V} m³", ha="left", va="top", color=BASE, fontsize=9)
ax.text(50, low_top + 0.9, f"zona bawah ({STRAT} % volume)", ha="left", va="bottom", color=GREY, fontsize=8, style="italic")

# kompartemen GIS: berdiri dari lantai, lebih tinggi dari zona bawah
ax.add_patch(Rectangle((5, room_bot), 26, 31, fc="#DCE6F1", ec=BLUE, lw=1.8, zorder=3))
ax.text(18, 31.2, "Kompartemen GIS", ha="center", va="top", color=BLUE, fontsize=9, weight="bold", zorder=4)
ax.text(18, 28.0, f"{M} kg SF₆, {P} kPa", ha="center", va="top", color=BASE, fontsize=8, zorder=4)
xs = np.array([9, 11.5, 14, 16.5, 19, 21.5, 24, 26.5, 28]); ys = np.array([21.0, 25.0, 21.0, 25.0, 21.0, 25.0, 21.0, 25.0, 21.0])
ax.plot(xs, ys, color=RED, lw=2.2, solid_joinstyle="miter", zorder=4)
ax.text(18, 19.8, f"internal arc {I} kA", ha="center", va="top", color=RED, fontsize=8, zorder=4)
ax.text(18, 16.9, f"{b['t_arc_s'] * 1000:.0f} ms (burn-through)", ha="center", va="top", color=RED, fontsize=8, zorder=4)

# bursting disc, plume di zona bawah (posisi pelepasan tidak dimodelkan)
ax.add_patch(Rectangle((30.6, 19), 1.4, 6, fc=BASE, ec=BASE))
ax.add_patch(Polygon([[32.5, 11.6], [72, 12.8], [72, 3.0]], closed=True, fc=ORANGE, alpha=0.45, ec=ORANGE, lw=1))
ax.add_patch(FancyArrowPatch((32.4, 21.5), (38, 12.2), connectionstyle="arc3,rad=-0.25", arrowstyle="-|>",
                             mutation_scale=9, color=GREY, lw=1.1, ls=(0, (3, 2))))
ax.annotate(f"Gas lepas lewat lubang Ø {D} mm (bursting disc).\nModel tidak membedakan tinggi dan posisi\npelepasan: semua gas dianggap masuk\nke zona bawah.",
            xy=(31.8, 25.4), xytext=(36, 40), ha="left", va="top", fontsize=8, color=BASE,
            arrowprops=dict(arrowstyle="-", color=GREY, lw=0.9, shrinkA=2, shrinkB=1, relpos=(0.0, 0.0)))

# orang
px = 85
ax.add_patch(Circle((px, 9.6), 1.35, fc=BASE, ec=BASE))
ax.plot([px, px], [8.3, 4.6], color=BASE, lw=2)
ax.plot([px - 1.9, px, px + 1.9], [6.6, 7.7, 6.6], color=BASE, lw=2)
ax.plot([px, px - 1.4], [4.6, 2.6], color=BASE, lw=2); ax.plot([px, px + 1.4], [4.6, 2.6], color=BASE, lw=2)
ax.text(px, 17.6, "Orang di ruangan\n(asumsi: di zona bawah)", ha="center", va="bottom", fontsize=8, color=BASE)

# ventilasi buang
fx = 88
ax.add_patch(Circle((fx, room_top), 1.9, fc="white", ec=BASE, lw=1.4))
ax.plot([fx - 1.2, fx + 1.2], [room_top - 1.2, room_top + 1.2], color=BASE, lw=1.1)
ax.plot([fx - 1.2, fx + 1.2], [room_top + 1.2, room_top - 1.2], color=BASE, lw=1.1)
ax.add_patch(FancyArrowPatch((fx, room_top + 2.2), (fx, room_top + 6), arrowstyle="-|>", mutation_scale=10, color=BASE, lw=1.2))
ax.text(fx - 3.2, room_top - 1.2, f"Ventilasi buang: {ACH1} ACH,\nnaik ke {ACH2} ACH setelah {TEX} s", ha="right", va="top", fontsize=8, color=BASE)

# keterangan kimia
ax.add_patch(FancyBboxPatch((2, -17.5), 96, 14, boxstyle="round,pad=0.2,rounding_size=1", fc="white", ec=GREY, lw=0.9))
lines = [
    (f"Di dalam kompartemen: busur memecah SF₆ menjadi SF₄ dan SOF₂ (yield {G} nmol/J).", BASE),
    (f"Di ruangan ({T} °C, RH {RH} %):  SF₄ + H₂O → SOF₂ + 2 HF (dalam detik);", BASE),
    ("SOF₂ + H₂O → SO₂ + 2 HF (sangat lambat di fasa gas).", BASE),
    ("Yang dihitung: HF dan SO₂ terhadap waktu di zona bawah, lalu probabilitas fatalitas (probit).", BLUE),
]
for k, (t, c) in enumerate(lines):
    ax.text(4, -5.1 - 3.2 * k, t, ha="left", va="center", fontsize=8, color=c)
ax.text(2, -20.0, f"Skema, tidak berskala. Tinggi zona bawah ({STRAT} % volume) adalah asumsi. Posisi kompartemen tidak dimodelkan.\n"
        "Semua nilai adalah input tipikal dari literatur (config.py), bukan data lokasi tertentu.",
        ha="left", va="top", fontsize=8, color=GREY, linespacing=1.5)
ax.text(2, 55.5, "Skenario yang dimodelkan: internal arc di dalam ruang GIS tertutup", ha="left", va="center", fontsize=10, color=BASE)

out = root / "docs" / "skenario.png"
fig.savefig(out, dpi=300, bbox_inches="tight", facecolor="white")
print("tersimpan:", out)
