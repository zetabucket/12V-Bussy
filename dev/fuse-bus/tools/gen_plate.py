#!/usr/bin/env python3
"""Mounting / heatsink plate and TIM pad for the SNBussy board.

Reads the hole and through-hole pad positions from kicad/fuse_bus.kicad_pcb (run gen_pcb.py
first) and writes, in board coordinates (origin = board bottom-left = aux origin, +y up):

  mech/heatsink_plate.dxf   laser profile: outline, M5 locators, PEM stud holes, pin windows
  mech/tim_pad.dxf          0.03" TIM pad outline with the same windows and spacer holes
  mech/heatsink_plate.step  3D plate (3/16" 5052-H32)
  mech/heatsink_plate.png   dimensioned overview with the board outline overlaid

Stack (bottom up): plate 4.76 / 0.5 mm insulating shim washers at H1-H7 (compression stop)
+ TIM pad 0.76 mm compressed to 0.5 mm / board. Every through-hole pin tail on the board's
back is live (+12 V bus or an output), so the plate gets a window under each one.
"""
import math
import os

import ezdxf
import pcbnew
from shapely.geometry import Point, box
from shapely.ops import unary_union
from shapely import affinity

DEV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PCB = os.path.join(DEV, "kicad", "fuse_bus.kicad_pcb")
OUT = os.path.join(DEV, "mech")

IN = 25.4
PLATE_T = 3 / 16 * IN          # 4.7625 mm, 5052-H32
FLANGE = 15.0                  # plate extends this far past each board edge
CORNER_R = 4.0
SIDE_MARGIN = 11.0             # plate body past the PCB's left/right edges: carries the cover screws
END_MARGIN = 4.0               # plate body past the PCB's top/bottom edges: carries the cover skirt
COVER_SCREW_X = 5.0            # cover screws sit this far outboard of the PCB's left/right edges
COVER_SCREW_Y = (14.0, None, -14.0)  # from the bottom edge, mid-height, from the top edge
EAR_R = 8.0                    # corner ear radius about the M5 hole (5 mm edge web at 6.0 hole)
EAR_ROOT = 22.0                # tab sides meet the PCB edges this far from the corner
EAR_FILLET = 2.0               # small radius where the tab meets the body
M5_INSET = 8.0                 # M5 hole centre from the plate corner (x and y)
LOC_D = 5.1                    # 4-way locator (M5 shoulder / 5 mm dowel)
LOC_SLOT_FLOAT = 1.0           # slot length = LOC_D + 2 x float, aimed at the round locator
M5_CLR = 6.0                   # free M5 clearance holes
PEM_HOLE = 3.0                 # PEM FH/FHS-M3 mounting hole, +0.08/-0 (PEM FH bulletin)
PEM_PART = "FHS-M3-12"         # McMaster 93580A698. Flush head, L 12: 7.2 mm above the plate (shim 0.5
                               # + PCB 1.6 + flange nut 4.0 = 6.1, leaves ~1.1 mm, 2 threads, past the nut)
WIN_CLR = 1.5                  # pin window: pad edge to plate edge, all round
WIN_CLOSE = 1.0                # merge windows closer than 2 x this into one opening
SHIM_OD = 6.0                  # McMaster 95610A704 nylon washer, M3: ID 3.2, OD 6.0, 0.5-0.7 thick
COVER_CLR = 3.4                # top cover screw clearance through the plate
COVER_CSK = 6.3                # 90 deg countersink on the heatsink face: McMaster 95893A192 head (5.5) sits 0.4 below flush
TIM_EDGE = 1.0                 # TIM pad stops this far inside the board outline
TIM_HOLE = SHIM_OD + 2.0       # TIM cleared around each shim
TIM_WIN_EXTRA = 0.5            # TIM windows 0.5 mm bigger than the plate's
TIM_T, TIM_T_COMP = 0.03 * IN, 0.5


def board_data():
    b = pcbnew.LoadBoard(PCB)
    ao = b.GetDesignSettings().GetAuxOrigin()

    def xy(v):
        return pcbnew.ToMM(v.x - ao.x), -pcbnew.ToMM(v.y - ao.y)

    bb = b.GetBoardEdgesBoundingBox()
    w = pcbnew.ToMM(bb.GetWidth()) - 0.1          # less the 0.1 mm edge line
    h = pcbnew.ToMM(bb.GetHeight()) - 0.1
    screws, cover, pads = [], [], []
    for fp in b.GetFootprints():
        ref = fp.GetReference()
        for p in fp.Pads():
            if p.GetAttribute() not in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH):
                continue
            x, y = xy(p.GetPosition())
            if ref.startswith("H"):
                screws.append((ref, x, y))
                continue
            sx, sy = pcbnew.ToMM(p.GetSize().x), pcbnew.ToMM(p.GetSize().y)
            ang = p.GetOrientation().AsDegrees()
            pads.append((ref, x, y, sx, sy, ang))
    return w, h, sorted(screws), cover_screws(w, h), pads


def windows(pads, extra=0.0):
    shapes = []
    for ref, x, y, sx, sy, ang in pads:
        c = WIN_CLR + extra
        if abs(sx - sy) < 0.01:
            shapes.append(Point(x, y).buffer(sx / 2 + c, 32))
        else:                                       # slot pad (J1): rounded rectangle
            r = box(-sx / 2, -sy / 2, sx / 2, sy / 2)
            r = affinity.rotate(r, ang, origin=(0, 0)).buffer(c, 16)
            shapes.append(affinity.translate(r, x, y))
    u = unary_union(shapes)
    u = u.buffer(WIN_CLOSE, 16).buffer(-WIN_CLOSE, 16).simplify(0.005)
    # an island of plate left between pins (the DB252 rows) would drop out: cut it with them
    from shapely.geometry import Polygon
    return unary_union([Polygon(g.exterior) for g in polys(u)])   # close small gaps between pins


def polys(geom):
    return list(geom.geoms) if hasattr(geom, "geoms") else [geom]


def ring_wire(coords, z=0.0):
    """A shapely ring as a CadQuery wire, with the evenly faceted runs that buffer() makes turned
    back into true arcs, so the STEP has round holes and fillets instead of hundreds of flats."""
    import math
    import cadquery as cq
    pts = list(coords)[:-1]
    n = len(pts)
    seg = [(pts[(i + 1) % n][0] - pts[i][0], pts[(i + 1) % n][1] - pts[i][1]) for i in range(n)]
    ln = [math.hypot(*v) for v in seg]
    turn = []                                   # turn at the vertex where segment i meets i + 1
    for i in range(n):
        a, b = seg[i], seg[(i + 1) % n]
        turn.append(math.degrees(math.atan2(a[0] * b[1] - a[1] * b[0], a[0] * b[0] + a[1] * b[1])))

    def joins(i):                               # segment i + 1 carries on segment i's arc
        j, k = (i + 1) % n, (i - 1) % n
        return (0.2 < abs(turn[i]) < 25 and abs(ln[i] - ln[j]) < 0.02 * max(ln[i], ln[j])
                and (abs(turn[k] - turn[i]) < 0.05 or abs(turn[(i + 1) % n] - turn[i]) < 0.05))
    J = [joins(i) for i in range(n)]
    V = lambda i: cq.Vector(pts[i % n][0], pts[i % n][1], z)  # noqa: E731
    if all(J):                                  # a full circle
        cx = sum(p[0] for p in pts) / n
        cy = sum(p[1] for p in pts) / n
        r = sum(math.hypot(p[0] - cx, p[1] - cy) for p in pts) / n
        return cq.Wire.assembleEdges([cq.Edge.makeCircle(r, cq.Vector(cx, cy, z))])
    start = next(i for i in range(n) if not J[i]) + 1   # a vertex that starts a new run
    edges, i = [], 0
    while i < n:
        k = i
        while k < n - 1 and J[(start + k) % n]:
            k += 1
        a, b = start + i, start + k + 1          # run covers segments i..k: vertices a..b
        if k - i >= 2:
            # split long arcs so no piece is near 180 deg
            m = max(1, math.ceil(abs(sum(turn[(start + t) % n] for t in range(i, k))) / 120))
            cuts = [a + round((b - a) * q / m) for q in range(m + 1)]
            for c0, c1 in zip(cuts, cuts[1:]):
                edges.append(cq.Edge.makeThreePointArc(V(c0), V((c0 + c1) // 2), V(c1)) if c1 - c0 >= 2
                             else cq.Edge.makeLine(V(c0), V(c1)))
        else:
            for t in range(a, b):
                edges.append(cq.Edge.makeLine(V(t), V(t + 1)))
        i = k + 1
    return cq.Wire.assembleEdges(edges)


def poly_face(p, z=0.0):
    import cadquery as cq
    return cq.Face.makeFromWires(ring_wire(p.exterior.coords, z), [ring_wire(i.coords, z) for i in p.interiors])


def cover_screws(w, h):
    """Top cover screw positions: M3 x 12 flat-head thread-forming screws (McMaster 95893A192) up
    through countersinks in the plate, outboard of the PCB, into bosses in the cover."""
    out, n = [], 1
    for x in (-COVER_SCREW_X, w + COVER_SCREW_X):
        for y in COVER_SCREW_Y:
            out.append((f"C{n}", x, h / 2 if y is None else (y if y > 0 else h + y)))
            n += 1
    return out


def plate_geometry(w, h):
    x0, y0, x1, y1 = -FLANGE, -FLANGE, w + FLANGE, h + FLANGE
    # The body is the PCB outline grown by SIDE/END_MARGIN (room for the top cover's skirt and
    # screws), with straight corner tabs out to the M5 holes.
    core = box(-SIDE_MARGIN, -END_MARGIN, w + SIDE_MARGIN, h + END_MARGIN)
    ears = []
    for cx, cy, sx, sy in ((x0 + M5_INSET, y0 + M5_INSET, 0, 0), (x1 - M5_INSET, y0 + M5_INSET, w, 0),
                           (x0 + M5_INSET, y1 - M5_INSET, 0, h), (x1 - M5_INSET, y1 - M5_INSET, w, h)):
        # straight tapered tab: hull of the hole boss and two points EAR_ROOT along the PCB edges
        ux, uy = (1 if sx == 0 else -1), (1 if sy == 0 else -1)
        ex, ey = sx - ux * SIDE_MARGIN, sy - uy * END_MARGIN
        root = [(ex + ux * EAR_ROOT, ey), (ex, ey + uy * EAR_ROOT), (ex, ey)]
        from shapely.geometry import MultiPoint
        ears.append(unary_union([Point(cx, cy).buffer(EAR_R, 64), MultiPoint(root).convex_hull]).convex_hull)
    outline = unary_union([core] + ears)
    outline = outline.buffer(EAR_FILLET, 32).buffer(-EAR_FILLET, 32)     # radius inside corners
    outline = outline.buffer(-CORNER_R, 32).buffer(CORNER_R, 32)         # radius outside corners
    a = (x0 + M5_INSET, y0 + M5_INSET)               # bottom-left: 4-way round locator
    s = (x1 - M5_INSET, y1 - M5_INSET)               # top-right: 2-way slot aimed at it
    c1 = (x0 + M5_INSET, y1 - M5_INSET)              # top-left / bottom-right: free 6 mm
    c2 = (x1 - M5_INSET, y0 + M5_INSET)
    ang = math.atan2(s[1] - a[1], s[0] - a[0])
    half = LOC_SLOT_FLOAT
    p = (s[0] - half * math.cos(ang), s[1] - half * math.sin(ang))
    q = (s[0] + half * math.cos(ang), s[1] + half * math.sin(ang))
    from shapely.geometry import LineString
    slot = LineString([p, q]).buffer(LOC_D / 2, 32)
    return outline, (x0, y0, x1, y1), a, slot, (p, q), (c1, c2)


def dxf_poly(msp, geom, layer):
    for g in polys(geom):
        msp.add_lwpolyline(list(g.exterior.coords), close=True, dxfattribs={"layer": layer})
        for i in g.interiors:
            msp.add_lwpolyline(list(i.coords), close=True, dxfattribs={"layer": layer})


def main():
    os.makedirs(OUT, exist_ok=True)
    w, h, screws, cover, pads = board_data()
    win = windows(pads)
    outline, ext, loc, slot, (sp, sq), clr = plate_geometry(w, h)

    # ------------------------------------------------------------- plate DXF
    doc = ezdxf.new("R2010", setup=True)
    doc.units = ezdxf.units.MM
    for name, col in (("CUT", 7), ("PEM_M3", 1), ("CSK_M3", 5), ("NOTES", 3), ("BOARD_REF", 8)):
        doc.layers.add(name, color=col)
    msp = doc.modelspace()
    dxf_poly(msp, outline, "CUT")
    msp.add_circle(loc, LOC_D / 2, dxfattribs={"layer": "CUT"})
    dxf_poly(msp, slot, "CUT")
    for c in clr:
        msp.add_circle(c, M5_CLR / 2, dxfattribs={"layer": "CUT"})
    for ref, x, y in screws:
        msp.add_circle((x, y), PEM_HOLE / 2, dxfattribs={"layer": "PEM_M3"})
    for ref, x, y in cover:
        msp.add_circle((x, y), COVER_CLR / 2, dxfattribs={"layer": "CSK_M3"})
    dxf_poly(msp, win, "CUT")
    msp.add_lwpolyline([(0, 0), (w, 0), (w, h), (0, h)], close=True, dxfattribs={"layer": "BOARD_REF"})
    msp.add_text(f"5052-H32 3/16in ({PLATE_T:.2f} mm). PEM_M3 layer: {PEM_HOLE} +0.08/-0 mm holes for {PEM_PART} (7x), "
                 "heads flush on the heatsink face, studs up. Size these holes to tolerance (ream if needed), no deburr. "
                 f"CSK_M3 layer: {COVER_CLR} mm thru ({len(cover)}x), then 90 deg countersink to {COVER_CSK} mm on the heatsink face "
                 "for M3 flat-head plastites into the top cover. Deburr all pin windows. BOARD_REF = PCB outline, do not cut.",
                 height=2.5, dxfattribs={"layer": "NOTES"}).set_placement((ext[0], ext[1] - 6))
    doc.saveas(os.path.join(OUT, "heatsink_plate.dxf"))

    # ---------------------------------------------------------------- TIM DXF
    tim = box(TIM_EDGE, TIM_EDGE, w - TIM_EDGE, h - TIM_EDGE)
    tim = tim.difference(windows(pads, TIM_WIN_EXTRA))
    for ref, x, y in screws:
        tim = tim.difference(Point(x, y).buffer(TIM_HOLE / 2, 32))
    doc = ezdxf.new("R2010", setup=True)
    doc.units = ezdxf.units.MM
    doc.layers.add("CUT", color=7)
    msp = doc.modelspace()
    dxf_poly(msp, tim, "CUT")
    doc.saveas(os.path.join(OUT, "tim_pad.dxf"))

    # ------------------------------------------------------------------ STEP
    try:
        import cadquery as cq

        # one face (outline less every opening, done in 2D) extruded once: far faster than
        # dozens of boolean cuts on the solid
        holes = [Point(loc).buffer(LOC_D / 2, 64), slot] + \
                [Point(c).buffer(M5_CLR / 2, 64) for c in clr] + \
                [Point(x, y).buffer(PEM_HOLE / 2, 32) for _, x, y in screws] + \
                [Point(x, y).buffer(COVER_CLR / 2, 32) for _, x, y in cover] + polys(win)
        face2d = outline.difference(unary_union(holes))
        face = poly_face(face2d)
        solid = cq.Workplane("XY").add(cq.Solid.extrudeLinear(face, cq.Vector(0, 0, PLATE_T)))
        for _, x, y in cover:            # 90 deg countersinks on the heatsink (bottom) face
            d = (COVER_CSK - COVER_CLR) / 2
            cone = cq.Solid.makeCone(COVER_CSK / 2, COVER_CLR / 2, d, cq.Vector(x, y, -0.001))
            solid = solid.cut(cq.Workplane().add(cone))
        cq.exporters.export(solid, os.path.join(OUT, "heatsink_plate.step"))
    except ImportError:
        print("cadquery missing: STEP skipped")

    # ------------------------------------------------------------- overview
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(9, 11), dpi=150)

    def draw(g, **kw):
        for p in polys(g):
            ax.fill(*p.exterior.xy, **kw)
            for i in p.interiors:
                ax.fill(*i.xy, color="white")
    draw(outline, color="#b8c2cc", ec="k", lw=0.8)
    draw(win, color="white", ec="k", lw=0.6)
    draw(slot, color="white", ec="k", lw=0.6)
    for c, d, lab in [(loc, LOC_D, f"Ø{LOC_D} 4-way locator")] + [(c, M5_CLR, f"Ø{M5_CLR} M5 clearance") for c in clr]:
        ax.add_patch(plt.Circle(c, d / 2, color="white", ec="k", lw=0.6))
        ax.annotate(lab, c, xytext=(c[0] + (6 if c[0] < w / 2 else -6), c[1] + (6 if c[1] < h / 2 else -6)),
                    fontsize=7, ha="left" if c[0] < w / 2 else "right")
    sc = ((sp[0] + sq[0]) / 2, (sp[1] + sq[1]) / 2)
    ax.annotate(f"{LOC_D} x {LOC_D + 2 * LOC_SLOT_FLOAT} slot, 2-way", sc, xytext=(sc[0] - 6, sc[1] - 6),
                fontsize=7, ha="right")
    for ref, x, y in screws:
        ax.add_patch(plt.Circle((x, y), PEM_HOLE / 2, color="#c00"))
        ax.add_patch(plt.Circle((x, y), SHIM_OD / 2, fill=False, ec="#c00", ls=":", lw=0.6))
        ax.text(x + 2.2, y + 2.2, f"{ref} {PEM_PART}", fontsize=6, color="#c00")
    for ref, x, y in cover:
        ax.add_patch(plt.Circle((x, y), COVER_CSK / 2, fill=False, ec="#55a", lw=0.8))
        ax.add_patch(plt.Circle((x, y), COVER_CLR / 2, color="white", ec="#55a", lw=0.6))
        ax.text(x - 2.2, y + 3.6, f"{ref} CSK", fontsize=6, color="#55a", ha="right")
    ax.plot([0, w, w, 0, 0], [0, 0, h, h, 0], "--", color="#2a7", lw=0.8)
    ax.text(w / 2, h + 3, f"PCB outline {w:.2f} x {h:.2f}", ha="center", fontsize=7, color="#2a7")
    X0, Y0, X1, Y1 = ext
    ax.text((X0 + X1) / 2, Y0 - 6, f"Plate {X1 - X0:.2f} x {Y1 - Y0:.2f} x {PLATE_T:.2f} (3/16\") 5052-H32, "
            f"perimeter carries the top cover screws. Origin = PCB bottom-left.", ha="center", fontsize=7)
    ax.set_aspect("equal")
    ax.set_xlim(X0 - 4, X1 + 4)
    ax.set_ylim(Y0 - 10, Y1 + 6)
    ax.axis("off")
    fig.savefig(os.path.join(OUT, "heatsink_plate.png"), bbox_inches="tight")

    area_board = w * h
    print(f"plate {X1 - X0:.2f} x {Y1 - Y0:.2f} mm, windows {win.area:.0f} mm2 "
          f"({100 * win.area / area_board:.1f}% of board), {len(polys(win))} openings")
    print(f"TIM {tim.area:.0f} mm2, compression {TIM_T:.2f} -> {TIM_T_COMP} mm "
          f"({100 * (TIM_T - TIM_T_COMP) / TIM_T:.0f}%)")
    print("PEM studs at", [(r, round(x, 2), round(y, 2)) for r, x, y in screws])
    print("locator", [round(v, 2) for v in loc], "slot centre", [round(v, 2) for v in sc],
          "clearance", [[round(v, 2) for v in c] for c in clr])


if __name__ == "__main__":
    main()
