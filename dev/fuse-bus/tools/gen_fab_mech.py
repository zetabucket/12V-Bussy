#!/usr/bin/env python3
"""Mechanical fab package: one STEP (plus the cut file) for each made part, and an assembly STEP.

Run after gen_plate.py and gen_cover.py (from dev/fuse-bus: python3 tools/gen_fab_mech.py).

  fab_mech/heatsink_plate/  heatsink_plate.step, heatsink_plate.dxf   3/16" 5052-H32, laser + csk
  fab_mech/tim_pad/         tim_pad.step (0.76 mm free height), tim_pad.dxf
  fab_mech/top_cover/       top_cover.step, top_cover.stl            clear PETG or PC
  fab_mech/assembly/        pcba.step (KiCad export, coloured), snbussy_assembly.step

Every part file has its base face on z = 0, with x/y in board coordinates (origin at the PCB's
bottom-left corner), so the parts line up when placed in a CAD tool. The assembly STEP puts
them in the stack: board bottom z = 0, 0.5 mm shims/TIM, plate under it, cover on the plate.
Bought hardware (McMaster-Carr) is listed in fab_mech/README.md, not modelled here.
"""
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_plate as G  # noqa: E402
import gen_cover as C  # noqa: E402
from shapely.geometry import Point, box  # noqa: E402

DEV = G.DEV
MECH = G.OUT
OUT = os.path.join(DEV, "fab_mech")
TIM_FREE = 0.03 * G.IN          # 0.76 mm pad as supplied, 0.5 mm once compressed to the shims
SHIM_T = C.SHIM_T


def face_solid(g, z0, t):
    import cadquery as cq
    out = []
    for p in G.polys(g):
        f = G.poly_face(p, z0)
        out.append(cq.Solid.extrudeLinear(f, cq.Vector(0, 0, t)))
    return out[0] if len(out) == 1 else cq.Compound.makeCompound(out)


def main():
    import cadquery as cq
    for src in ("heatsink_plate.step", "top_cover.step"):
        if not os.path.exists(os.path.join(MECH, src)):
            sys.exit(f"mech/{src} missing: run gen_plate.py and gen_cover.py first")
    dirs = {d: os.path.join(OUT, d) for d in ("heatsink_plate", "tim_pad", "top_cover", "assembly")}
    for d in dirs.values():
        os.makedirs(d, exist_ok=True)

    # heatsink plate: already z = 0..PLATE_T in board x/y
    for f in ("heatsink_plate.step", "heatsink_plate.dxf"):
        shutil.copy2(os.path.join(MECH, f), dirs["heatsink_plate"])
    plate = cq.importers.importStep(os.path.join(MECH, "heatsink_plate.step")).val()

    # TIM pad at its free height
    w, h, screws, _, pads = G.board_data()
    tim2d = box(G.TIM_EDGE, G.TIM_EDGE, w - G.TIM_EDGE, h - G.TIM_EDGE).difference(G.windows(pads, G.TIM_WIN_EXTRA))
    for _, x, y in screws:
        tim2d = tim2d.difference(Point(x, y).buffer(G.TIM_HOLE / 2, 32))
    tim = face_solid(tim2d, 0, TIM_FREE)
    cq.exporters.export(cq.Workplane().add(tim), os.path.join(dirs["tim_pad"], "tim_pad.step"))
    shutil.copy2(os.path.join(MECH, "tim_pad.dxf"), dirs["tim_pad"])

    # top cover: gen_cover builds it with z = 0 at the board top; move its plate face to z = 0
    cover = cq.importers.importStep(os.path.join(MECH, "top_cover.step")).val().translate((0, 0, -C.PLATE_TOP))
    cq.exporters.export(cq.Workplane().add(cover), os.path.join(dirs["top_cover"], "top_cover.step"))
    cq.exporters.export(cq.Workplane().add(cover), os.path.join(dirs["top_cover"], "top_cover.stl"),
                        tolerance=0.05, angularTolerance=0.2)

    # assembly: KiCad's PCBA STEP (board bottom at z = 0) plus the made parts in the stack
    pcba = os.path.join(dirs["assembly"], "pcba.step")
    subprocess.run(["kicad-cli", "pcb", "export", "step", "--drill-origin", "--subst-models", "-f",
                    "-o", pcba, G.PCB], check=True, capture_output=True)
    board = cq.importers.importStep(pcba).val()
    a = cq.Assembly(name="SNBussy")
    a.add(board, name="pcba", color=cq.Color(0.15, 0.45, 0.25))
    a.add(face_solid(tim2d, -SHIM_T, SHIM_T), name="tim_pad_compressed", color=cq.Color(0.85, 0.45, 0.55))
    a.add(plate.translate(cq.Vector(0, 0, -SHIM_T - G.PLATE_T)), name="heatsink_plate",
          color=cq.Color(0.72, 0.75, 0.78))
    a.add(cover.translate(cq.Vector(0, 0, C.PLATE_TOP + C.BOARD_T)), name="top_cover",
          color=cq.Color(0.80, 0.90, 0.97, 0.55))
    a.save(os.path.join(dirs["assembly"], "snbussy_assembly.step"))

    for d in dirs.values():
        for f in sorted(os.listdir(d)):
            print(f"fab_mech/{os.path.basename(d)}/{f}  {os.path.getsize(os.path.join(d, f)) / 1e3:.0f} kB")


if __name__ == "__main__":
    main()
