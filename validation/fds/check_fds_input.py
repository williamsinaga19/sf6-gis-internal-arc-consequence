"""Pengecek statis untuk input FDS, tanpa menjalankan FDS.

Yang diperiksa:
  1. Setiap namelist diawali &NAMA dan diakhiri '/', dan NAMA dikenal FDS 6.9.1.
  2. Setiap nama parameter ada di tabel parameter namelist itu (fds691_parameters.json, dari FDS User Guide 6.9.1, Bab 23).
  3. Rujukan silang: SURF_ID, RAMP_ID (RAMP_MF, RAMP_V), SPEC_ID; ID RAMP naik monoton; ID DEVC unik; CHID valid.
  4. Geometri: semua XB dan XYZ di dalam MESH; VENT pada bidang (satu dimensi nol); luas lubang dan sel dilaporkan.
  5. Diakhiri &TAIL.

Pengecek ini menangkap salah ketik dan rujukan yang hilang. Yang tidak bisa ditangkap: kestabilan numerik atau
perilaku fisis, hanya terlihat bila FDS dijalankan.

Pemakaian:  python validation/fds/check_fds_input.py validation/fds/inputs/sf6_room_low.fds [...]
"""
from __future__ import annotations

import json
import pathlib
import re
import sys

PARAMS = json.loads((pathlib.Path(__file__).with_name("fds691_parameters.json")).read_text(encoding="utf-8"))["namelists"]
KNOWN_GROUPS = set(PARAMS) | {"TAIL", "PRES", "TRNX", "TRNY", "TRNZ", "SLCF", "BNDF", "INIT", "HOLE", "MATL", "PROP", "PART", "REAC"}
PREDEFINED_SURF = {"OPEN", "INERT", "MIRROR", "PERIODIC", "HVAC"}
# Nama species yang dipakai skrip ini dan ada di basis data FDS (Lampiran A, tabel 'SULFUR HEXAFLUORIDE')
DATABASE_SPEC = {"SULFUR HEXAFLUORIDE", "OXYGEN", "NITROGEN", "CARBON DIOXIDE", "WATER VAPOR", "AIR"}


def split_namelists(text: str):
    """Kembalikan daftar (grup, isi, nomor_baris). Teks di luar namelist (komentar) diabaikan, seperti di FDS."""
    out, i, n = [], 0, len(text)
    while i < n:
        j = text.find("&", i)
        if j < 0:
            break
        # '&' di dalam komentar baris ('!' sebelum & pada baris yang sama di luar namelist) tetap dianggap awal bila di awal kata
        k = j + 1
        while k < n and text[k].isalpha():
            k += 1
        group = text[j + 1:k]
        in_str, m = False, k
        while m < n:
            c = text[m]
            if c == "'":
                in_str = not in_str
            elif c == "/" and not in_str:
                break
            m += 1
        line_no = text.count("\n", 0, j) + 1
        out.append((group.upper(), text[k:m] if m < n else None, line_no))
        i = m + 1
    return out


def parse_body(body: str) -> dict:
    """Peta KUNCI -> teks nilai mentah. Indeks seperti (1) atau (:) dipertahankan dalam kunci."""
    masked = re.sub(r"'[^']*'", lambda m: "'" + "x" * (len(m.group(0)) - 2) + "'", body)
    keys = list(re.finditer(r"([A-Z][A-Z0-9_]*)\s*(\([^)]*\))?\s*=", masked))
    res = {}
    for a, b in zip(keys, keys[1:] + [None]):
        end = b.start() if b else len(body)
        val = body[a.end():end].strip().rstrip(",").strip()
        res.setdefault(a.group(1) + (a.group(2) or ""), val)
    return res


def nums(s: str):
    return [float(x) for x in re.findall(r"[-+]?\d*\.?\d+(?:[eEdD][-+]?\d+)?", s.replace("D", "E").replace("d", "e"))]


def strs(s: str):
    return re.findall(r"'([^']*)'", s)


def check(path: pathlib.Path) -> int:
    text = path.read_text(encoding="utf-8")
    errs, warns = [], []
    groups = split_namelists(text)
    if not groups or groups[-1][0] != "TAIL":
        errs.append("berkas tidak diakhiri &TAIL /")
    if "\t" in text:
        warns.append("ada karakter tab; sebaiknya spasi")
    parsed = []
    for g, body, ln in groups:
        if body is None:
            errs.append(f"baris {ln}: namelist &{g} tidak ditutup dengan '/'")
            continue
        if g not in KNOWN_GROUPS:
            errs.append(f"baris {ln}: namelist &{g} tidak dikenal")
            continue
        d = parse_body(body)
        parsed.append((g, d, ln))
        for key in d:
            base = re.sub(r"\(.*\)", "", key)
            if g in PARAMS and base not in PARAMS[g]:
                errs.append(f"baris {ln}: parameter {base} tidak ada di tabel &{g} FDS 6.9.1")

    by = lambda grp: [(d, ln) for g, d, ln in parsed if g == grp]

    # HEAD, MESH
    head = by("HEAD")
    if len(head) != 1:
        errs.append("harus ada tepat satu &HEAD")
    else:
        chid = strs(head[0][0].get("CHID", ""))
        if not chid or not re.fullmatch(r"[A-Za-z0-9_\-]{1,60}", chid[0]):
            errs.append("CHID hilang atau berisi karakter yang tidak aman (hanya huruf, angka, _ dan -)")
    meshes = by("MESH")
    if not meshes:
        errs.append("tidak ada &MESH")
        return report(path, errs, warns, {})
    mx = nums(meshes[0][0]["XB"])
    ijk = [int(v) for v in nums(meshes[0][0]["IJK"])]
    cell = [(mx[1] - mx[0]) / ijk[0], (mx[3] - mx[2]) / ijk[1], (mx[5] - mx[4]) / ijk[2]]
    if max(cell) / min(cell) > 2.0:
        warns.append(f"sel tidak kubik (rasio {max(cell) / min(cell):.2f}); FDS menyarankan rasio mendekati 1")
    for n in ijk:
        m = n
        for p in (2, 3, 5, 7):
            while m % p == 0:
                m //= p
        if m != 1:
            warns.append(f"IJK={n} punya faktor prima > 7; solver Poisson lebih lambat")

    # SURF / SPEC / RAMP
    surfs = {strs(d.get("ID", ""))[0] for d, _ in by("SURF") if strs(d.get("ID", ""))}
    specs = {strs(d.get("ID", ""))[0] for d, _ in by("SPEC") if strs(d.get("ID", ""))}
    ramps: dict[str, list] = {}
    for d, ln in by("RAMP"):
        rid = strs(d.get("ID", ""))
        if not rid:
            errs.append(f"baris {ln}: &RAMP tanpa ID")
            continue
        ramps.setdefault(rid[0], []).append((nums(d["T"])[0], nums(d["F"])[0], ln))
    for rid, pts in ramps.items():
        ts = [p[0] for p in pts]
        if any(b <= a for a, b in zip(ts, ts[1:])):
            errs.append(f"RAMP '{rid}': T tidak naik monoton")
    for d, ln in by("SURF"):
        for key in d:
            if key.startswith(("RAMP_MF", "RAMP_V")):
                for r in strs(d[key]):
                    if r not in ramps:
                        errs.append(f"baris {ln}: {key} merujuk RAMP '{r}' yang tidak ada")
        for key in d:
            if key.startswith("SPEC_ID"):
                for s in strs(d[key]):
                    if s not in specs:
                        errs.append(f"baris {ln}: SPEC_ID '{s}' belum dideklarasikan lewat &SPEC")
        if "VOLUME_FLOW" in d and "VEL" in d:
            errs.append(f"baris {ln}: VEL dan VOLUME_FLOW tidak boleh bersamaan")
        if any(k.startswith("MASS_FLUX(") for k in d) and ("VEL" in d or "VOLUME_FLOW" in d):
            errs.append(f"baris {ln}: MASS_FLUX(:) tidak boleh bersama VEL atau VOLUME_FLOW")
    for s in specs:
        if s not in DATABASE_SPEC:
            warns.append(f"SPEC '{s}' tidak ada di daftar yang diperiksa; pastikan ada di basis data FDS atau beri MW dan properti")
    for grp in ("OBST", "VENT"):
        for d, ln in by(grp):
            for s in strs(d.get("SURF_ID", "")):
                if s not in surfs and s not in PREDEFINED_SURF:
                    errs.append(f"baris {ln}: &{grp} SURF_ID '{s}' tidak didefinisikan")

    # geometri
    def inside(v, ln, what):
        for a, b, lo, hi in ((0, 1, mx[0], mx[1]), (2, 3, mx[2], mx[3]), (4, 5, mx[4], mx[5])):
            if len(v) >= 6 and not (lo - 1e-6 <= v[a] <= hi + 1e-6 and lo - 1e-6 <= v[b] <= hi + 1e-6):
                errs.append(f"baris {ln}: {what} di luar MESH")
                return

    for grp in ("OBST", "VENT", "DEVC"):
        for d, ln in by(grp):
            if "XB" in d:
                v = nums(d["XB"])
                if len(v) != 6:
                    errs.append(f"baris {ln}: XB harus 6 angka")
                    continue
                inside(v, ln, f"&{grp} XB")
                if any(v[2 * i] > v[2 * i + 1] for i in range(3)):
                    errs.append(f"baris {ln}: XB tidak berurutan (min > max)")
                if grp == "VENT" and "MB" in d:
                    errs.append(f"baris {ln}: &VENT memakai MB dan XB; FDS memakai seluruh dinding mesh dan mengabaikan XB")
                if grp == "VENT":
                    flat = sum(1 for i in range(3) if abs(v[2 * i + 1] - v[2 * i]) < 1e-9)
                    if flat != 1:
                        errs.append(f"baris {ln}: &VENT harus bidang (tepat satu dimensi nol)")
            if "XYZ" in d:
                v = nums(d["XYZ"])
                if len(v) != 3 or not (mx[0] <= v[0] <= mx[1] and mx[2] <= v[1] <= mx[3] and mx[4] <= v[2] <= mx[5]):
                    errs.append(f"baris {ln}: XYZ di luar MESH")
    ids = [strs(d["ID"])[0] for d, _ in by("DEVC") if "ID" in d and strs(d["ID"])]
    dup = {i for i in ids if ids.count(i) > 1}
    if dup:
        errs.append(f"ID DEVC ganda: {sorted(dup)}")
    for d, ln in by("DEVC"):
        if "QUANTITY" not in d:
            errs.append(f"baris {ln}: &DEVC tanpa QUANTITY")
        if "XB" in d and "SPATIAL_STATISTIC" not in d:
            warns.append(f"baris {ln}: &DEVC dengan XB tanpa SPATIAL_STATISTIC (dianggap titik di pusat XB)")
        if "XB" in d and "XYZ" in d:
            errs.append(f"baris {ln}: &DEVC memakai XB dan XYZ bersamaan")
        for s in strs(d.get("SPEC_ID", "")):
            if s not in specs:
                errs.append(f"baris {ln}: &DEVC SPEC_ID '{s}' belum dideklarasikan")

    info = {"mesh": ijk, "cell_m": [round(c, 4) for c in cell], "n_cells": ijk[0] * ijk[1] * ijk[2],
            "n_namelist": len(groups), "n_devc": len(ids), "ramp_points": {k: len(v) for k, v in ramps.items()}}
    return report(path, errs, warns, info)


def report(path, errs, warns, info) -> int:
    print(f"== {path.name}")
    for k, v in info.items():
        print(f"   {k}: {v}")
    for w in warns:
        print("   PERINGATAN:", w)
    for e in errs:
        print("   KESALAHAN :", e)
    print("   hasil:", "LOLOS" if not errs else f"{len(errs)} kesalahan")
    return 1 if errs else 0


if __name__ == "__main__":
    files = [pathlib.Path(a) for a in sys.argv[1:]]
    if not files:
        sys.exit(__doc__)
    sys.exit(max(check(f) for f in files))
