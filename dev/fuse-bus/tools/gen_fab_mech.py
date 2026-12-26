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
The assembly also carries the bought hardware (McMaster-Carr studs, washers, nuts and cover
screws), modelled to catalogue dimensions without threads.
"""
import math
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


def kicad_parts(path):  # noqa: C901
    """KiCad's PCBA STEP as [(instance name, [(shape, colour), ...]), ...], each part located in place
    and its pieces merged by colour. cq.Assembly.importStep
    refuses it because KiCad repeats part names (every 0603 resistor is R_0603_1608Metric)."""
    import cadquery as cq
    from OCP.STEPCAFControl import STEPCAFControl_Reader
    from OCP.TDocStd import TDocStd_Document
    from OCP.TCollection import TCollection_ExtendedString
    from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ColorType, XCAFDoc_ColorTool
    from OCP.TDF import TDF_LabelSequence, TDF_Label
    from OCP.TDataStd import TDataStd_Name
    from OCP.Quantity import Quantity_ColorRGBA
    from OCP.TopLoc import TopLoc_Location
    doc = TDocStd_Document(TCollection_ExtendedString("doc"))
    r = STEPCAFControl_Reader()
    r.SetColorMode(True)
    r.SetNameMode(True)
    r.ReadFile(path)
    r.Transfer(doc)
    st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    ct = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())

    def name(lab):
        n = TDataStd_Name()
        return n.Get().ToExtString() if lab.FindAttribute(TDataStd_Name.GetID_s(), n) else "part"

    def colour(lab, shape):
        c = Quantity_ColorRGBA()
        for t in (XCAFDoc_ColorType.XCAFDoc_ColorSurf, XCAFDoc_ColorType.XCAFDoc_ColorGen):
            if XCAFDoc_ColorTool.GetColor_s(lab, t, c) or ct.GetColor(shape, t, c):
                rgb = c.GetRGB()
                return cq.Color(rgb.Red(), rgb.Green(), rgb.Blue(), c.Alpha())
        return None

    out = []

    def leaf(lab, loc):
        shp = st.GetShape_s(lab)
        sub = TDF_LabelSequence()
        st.GetSubShapes_s(lab, sub)
        pieces = [(st.GetShape_s(sub.Value(i)), colour(sub.Value(i), st.GetShape_s(sub.Value(i))))
                  for i in range(1, sub.Length() + 1)]
        pieces = [(sh, c) for sh, c in pieces if c is not None] or [(shp, colour(lab, shp))]
        by = {}
        for sh, c in pieces:       # KiCad colours body and pins as separate sub-shapes
            key = c.toTuple() if c else None
            by.setdefault(key, (c, []))[1].append(cq.Shape.cast(sh.Moved(loc)))
        return [(cq.Compound.makeCompound(v) if len(v) > 1 else v[0], c) for c, v in by.values()]

    def walk(lab, loc, inst):
        if st.IsAssembly_s(lab):
            comps = TDF_LabelSequence()
            st.GetComponents_s(lab, comps)
            for i in range(1, comps.Length() + 1):
                c = comps.Value(i)
                ref = TDF_Label()
                st.GetReferredShape_s(c, ref)
                walk(ref, loc.Multiplied(st.GetLocation_s(c)), name(c) if inst is None or st.IsAssembly_s(ref) else inst)
        else:
            out.append((inst or name(lab), leaf(lab, loc)))

    free = TDF_LabelSequence()
    st.GetFreeShapes(free)
    for i in range(1, free.Length() + 1):
        walk(free.Value(i), TopLoc_Location(), None)
    return out


def add_hardware(a, screws, cover_screws, z_plate):
    """Bought parts, modelled to McMaster-Carr catalogue dimensions (simplified: no threads)."""
    import cadquery as cq
    steel, nylon, black = cq.Color(0.80, 0.80, 0.82), cq.Color(0.92, 0.90, 0.82), cq.Color(0.15, 0.15, 0.17)
    bt = C.BOARD_T
    for ref, x, y in screws:
        # 93580A698 PEM FHS-M3-12: flush head pressed into the plate's heatsink face, 12 mm long
        stud = (cq.Workplane().circle(2.1).extrude(0.9).faces(">Z").workplane().circle(1.5).extrude(12 - 0.9)
                .translate((x, y, z_plate)))
        a.add(stud, name=f"pem_stud_FHS-M3-12_{ref}", color=steel)
        # 95610A704 nylon washer 3.2 x 6.0 x 0.5: TIM compression stop and isolator
        shim = cq.Workplane().circle(G.SHIM_OD / 2).circle(1.6).extrude(SHIM_T).translate((x, y, -SHIM_T))
        a.add(shim, name=f"nylon_washer_M3_{ref}", color=nylon)
        # 93033A107 M3 flange nut: 5.5 AF, 4.0 tall, flange 8.0 x 1.0, on the board top
        nut = (cq.Workplane().circle(4.0).extrude(1.0).faces(">Z").workplane()
               .polygon(6, 5.5 / math.cos(math.radians(30))).extrude(3.0)
               .faces(">Z").workplane().hole(3.0).translate((x, y, bt)))
        a.add(nut, name=f"flange_nut_M3_{ref}", color=steel)
    for ref, x, y in cover_screws:
        # 95893A192 M3 x 12 90 deg flat-head thread-forming screw, head in the plate countersink,
        # 0.4 below the heatsink face; length measured from the top of the head
        z0 = z_plate + 0.4
        head = cq.Solid.makeCone(2.75, 1.5, 1.25, cq.Vector(x, y, z0))
        shank = cq.Solid.makeCylinder(1.5, 12 - 1.25, cq.Vector(x, y, z0 + 1.25))
        a.add(head.fuse(shank), name=f"plastite_M3x12_{ref}", color=black)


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
    a = cq.Assembly(name="SNBussy")
    # the PCBA keeps KiCad's colours, one node per reference designator
    pc = cq.Assembly(name="pcba")
    seen = {}
    for inst, pieces in kicad_parts(pcba):
        seen[inst] = seen.get(inst, 0) + 1
        nm = inst if seen[inst] == 1 else f"{inst}_{seen[inst]}"
        if len(pieces) == 1:
            pc.add(pieces[0][0], name=nm, color=pieces[0][1])
        else:
            part = cq.Assembly(name=nm)
            for k, (sh, col) in enumerate(pieces):
                part.add(sh, name=f"{nm}_{k}", color=col)
            pc.add(part)
    a.add(pc)
    a.add(face_solid(tim2d, -SHIM_T, SHIM_T), name="tim_pad_compressed", color=cq.Color(0.85, 0.45, 0.55))
    z_plate = -SHIM_T - G.PLATE_T
    a.add(plate.translate(cq.Vector(0, 0, z_plate)), name="heatsink_plate", color=cq.Color(0.72, 0.75, 0.78))
    a.add(cover.translate(cq.Vector(0, 0, C.PLATE_TOP + C.BOARD_T)), name="top_cover",
          color=cq.Color(0.80, 0.90, 0.97, 0.55))
    add_hardware(a, screws, G.cover_screws(w, h), z_plate)
    a.save(os.path.join(dirs["assembly"], "snbussy_assembly.step"))

    for d in dirs.values():
        for f in sorted(os.listdir(d)):
            print(f"fab_mech/{os.path.basename(d)}/{f}  {os.path.getsize(os.path.join(d, f)) / 1e3:.0f} kB")


if __name__ == "__main__":
    main()
