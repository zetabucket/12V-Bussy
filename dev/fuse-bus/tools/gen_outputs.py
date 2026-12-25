"""Fab outputs: Gerbers + drill, BOM, pick-and-place, PDF/PNG previews.

Usage: python3 gen_outputs.py   (after gen_pcb.py and gen_sch.py)
"""
import csv
import os
import shutil
import subprocess
import sys
from collections import OrderedDict

sys.path.insert(0, os.path.dirname(__file__))
import netlist as N  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
DEV = os.path.normpath(os.path.join(HERE, ".."))
PCB = os.path.join(DEV, "kicad", "fuse_bus.kicad_pcb")
SCH = os.path.join(DEV, "kicad", "fuse_bus.kicad_sch")
FAB = os.path.join(DEV, "fab")
DOCS = os.path.join(DEV, "docs")


def run(*args, soft=False):
    r = subprocess.run(args, capture_output=True, text=True)
    if r.returncode:
        print(r.stdout, r.stderr)
        if soft:
            return False
        raise SystemExit(r.returncode)
    return True


def bom():
    groups = OrderedDict()
    for c in N.components():
        key = (c["mpn"], c["footprint"].split(":")[1])
        groups.setdefault(key, []).append(c)
    path = os.path.join(FAB, "fuse_bus_BOM.csv")
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Qty", "References", "MPN / description", "Footprint", "Notes"])
        notes = {
            "XFCN TM86260206-2000": "12-24 V input, M8 stud solder terminal (ring lug), 300 A terminal rating, board limited to 100 A. M8 torque 3.0 N*m",
            "Kefa KF207RB-10.16-4P": "MAXI outputs, 4 poles, up to 16 mm2 / AWG 6, UL 58 A per pole",
            "Dorabo DB252-5.0-10P-BK": "ATM outputs, 10 poles, up to 1.5 mm2 / AWG 16, UL 10 A",
            "XFCN XF-507P-A": "Through-hole MAXI holder, 50 A maker rating (not UL); MAXI fuse held to 40 A",
            "XFCN XF-508PVS-B-B-R": "SMT mini/ATM holder, 30 A maker rating",
            "XINGLIGHT XL-1005UBC": "0402 blue, 240 mcd @ 20 mA, Vf 3.3 V; ~0.6 mA at 12 V, ~1.7 mA at 29 V",
            "15k 1% 0603": "0.1 W part; 0.045 W at 29 V (45%), 0.056 W at 32 V",
            "-": "M3 hardware; H5/H6/H7 (in the +12 V bus): washer <= 10 mm OD (12 mm copper-free ring)",
        }
        for (mpn, fp), cs in groups.items():
            refs = sorted((c["ref"] for c in cs), key=lambda r: (r[0], int(r[1:])))
            w.writerow([len(cs), " ".join(refs), mpn, fp, notes.get(mpn, "")])
    print("bom ->", path)


def jlc():
    """JLCPCB assembly files: BOM (Comment, Designator, Footprint, LCSC Part #) and CPL."""
    kdir = os.path.join(DEV, "kicad")
    groups = OrderedDict()
    for c in N.components():
        if c["ref"].startswith("H"):
            continue
        comment = {"Device:R": N.R_VALUE, "Device:LED": "LED blue 0402"}.get(c["symbol"], c["mpn"])
        key = (comment, c["footprint"].split(":")[1], c["mpn"])
        groups.setdefault(key, []).append(c["ref"])
    with open(os.path.join(kdir, "fuse_bus_BOM_JLCPCB.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #", "Manufacturer Part"])
        for (comment, fp, mpn), refs in groups.items():
            refs.sort(key=lambda r: (r[0], int(r[1:])))
            w.writerow([comment, ",".join(refs), fp, N.LCSC.get(mpn, ""), N.JLC_MPN.get(mpn, mpn)])
    # CPL straight from the board: JLC places each part by its body centre, so use the centre
    # of the pads rather than the footprint anchor (the terminal blocks are anchored on pin 1,
    # which would put them 17-23 mm off). Coordinates are relative to the aux (drill/place)
    # origin at the board's bottom-left corner, Y up, the same frame as the gerbers.
    import pcbnew
    b = pcbnew.LoadBoard(PCB)
    org = b.GetDesignSettings().GetAuxOrigin()
    rows = []
    for fp in b.GetFootprints():
        ref = fp.GetReference()
        if ref.startswith("H"):
            continue
        xs = [p.GetPosition().x for p in fp.Pads()]
        ys = [p.GetPosition().y for p in fp.Pads()]
        cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        x = pcbnew.ToMM(cx - org.x)
        y = pcbnew.ToMM(org.y - cy)
        rot = round(fp.GetOrientationDegrees()) % 360
        rows.append((ref, x, y, rot))
    rows.sort(key=lambda r: (r[0][0], int(r[0][1:])))
    with open(os.path.join(kdir, "fuse_bus_CPL_JLCPCB.csv"), "w", newline="") as fo:
        w = csv.writer(fo)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for ref, x, y, rot in rows:
            w.writerow([ref, f"{x:.4f}mm", f"{y:.4f}mm", "Top", rot])
    print("jlc ->", kdir)


def main():
    if os.path.isdir(FAB):
        shutil.rmtree(FAB)
    os.makedirs(os.path.join(FAB, "gerbers"))
    os.makedirs(DOCS, exist_ok=True)
    g = os.path.join(FAB, "gerbers")
    layers = "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts"
    run("kicad-cli", "pcb", "export", "gerbers", "--layers", layers, "--subtract-soldermask",
        "--use-drill-file-origin", "-o", g + "/", PCB)
    run("kicad-cli", "pcb", "export", "drill", "--format", "excellon", "--excellon-separate-th",
        "--generate-map", "--map-format", "pdf", "-o", g + "/", PCB)
    shutil.make_archive(os.path.join(FAB, "fuse_bus_gerbers"), "zip", g)
    run("kicad-cli", "pcb", "export", "pos", "--side", "front", "--format", "csv", "--units", "mm",
        "--smd-only", "-o", os.path.join(FAB, "fuse_bus_pos_top.csv"), PCB)
    bom()
    jlc()

    # previews
    views = {
        "top": "F.Cu,F.Silkscreen,F.Fab,Edge.Cuts",
        "inner1": "In1.Cu,Edge.Cuts",
        "inner2": "In2.Cu,Edge.Cuts",
        "bottom": "B.Cu,B.Silkscreen,Edge.Cuts",
    }
    for name, ls in views.items():
        svg = os.path.join("/tmp", f"fb_{name}.svg")
        extra = ["--mirror"] if name == "bottom" else []
        run("kicad-cli", "pcb", "export", "svg", "--layers", ls, "--exclude-drawing-sheet",
            "--page-size-mode", "2", *extra, "-o", svg, PCB)
        run("rsvg-convert", "-w", "1800", "-b", "white", svg, "-o", os.path.join(DOCS, f"pcb_{name}.png"))
    # the schematic may have been saved by a newer KiCad than this kicad-cli reads
    if run("kicad-cli", "sch", "export", "pdf", "-o", os.path.join(DOCS, "fuse_bus_schematic.pdf"), SCH, soft=True):
        run("kicad-cli", "sch", "export", "svg", "-o", "/tmp/fb_sch", SCH)
        run("rsvg-convert", "-w", "2400", "-b", "white", "/tmp/fb_sch/fuse_bus.svg", "-o",
            os.path.join(DOCS, "schematic.png"))
    else:
        print("schematic export skipped (newer file format than this kicad-cli)")
    run("kicad-cli", "pcb", "export", "pdf", "--layers", "F.Cu,F.Silkscreen,F.Fab,Edge.Cuts",
        "-o", os.path.join(DOCS, "pcb_top_assembly.pdf"), PCB)
    # one folder holding exactly the three files JLCPCB's order page wants, so the KiCad-format
    # BOM / pos files in fab/ cannot be picked by mistake
    up = os.path.join(FAB, "JLCPCB_upload")
    os.makedirs(up, exist_ok=True)
    for src in (os.path.join(FAB, "fuse_bus_gerbers.zip"),
                os.path.join(DEV, "kicad", "fuse_bus_BOM_JLCPCB.csv"),
                os.path.join(DEV, "kicad", "fuse_bus_CPL_JLCPCB.csv")):
        shutil.copy2(src, up)
    print("outputs done")


if __name__ == "__main__":
    main()
