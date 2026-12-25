#!/usr/bin/env python3
"""Top cover for the SNBussy board: a thin plastic deck over the nuts, the LED/resistor bands
and the open copper, with the fuse holders and terminals poking through.

Reads the courtyards and hole positions from kicad/fuse_bus.kicad_pcb (run gen_pcb.py first)
and writes, in board coordinates (origin = board bottom-left, +y up, z = 0 on the board's top):

  mech/top_cover.step   cover solid
  mech/top_cover.stl    the same, for printing
  mech/top_cover.png    plan view with the board outline and screw bosses

Fixing: four M3 x 12 90-degree flat-head plastites (thread-forming for plastic) driven up from
the heatsink face of the plate, through the plate's countersinks and the board's 3.5 mm NPTH
holes H8-H11, into the cover's bosses. The bosses bear on the board, so the screws also clamp it.
"""
import os

import pcbnew
from shapely.geometry import MultiPoint, Point, Polygon, box
from shapely.ops import unary_union

DEV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PCB = os.path.join(DEV, "kicad", "fuse_bus.kicad_pcb")
OUT = os.path.join(DEV, "mech")

DECK_Z = 4.6          # deck underside above the board top: clears the M3 flange nuts (3.7 mm) by 0.9 mm
                      # and sits below the ATM holder tops (7.4 mm), so every holder stands proud of it
DECK_T = 1.6          # deck thickness
WALL_T = 1.2          # perimeter skirt down to the board
CUT_CLR = 0.8         # cutout clearance round each part's body where it passes the deck
EDGE_RUN = 12.0       # openings this close to the top/bottom edge are terminals: run them out
MIN_WEB = 2.0         # deck strips narrower than this are dropped (they would print badly and snap)
NUT_POCKET_D = 8.0    # over each M3 flange nut (7.1 flange): stud tip stands 5.1 above the board,
NUT_POCKET_H = 1.0    # 0.5 into the deck, so a 1.0 deep pocket leaves a 0.6 mm skin
BOSS_OD = 7.0
PILOT_D = 2.5         # M3 plastite (48-2) pilot in PC / PETG / ABS: check with the screw maker
BOSS_H = 8.0          # boss stands 1.8 mm proud of the deck for screw engagement
PILOT_DEPTH = BOSS_H - 1.0           # blind from below: 1 mm skin keeps the screw tip covered
BOARD_T = 1.6


def board():
    b = pcbnew.LoadBoard(PCB)
    ao = b.GetDesignSettings().GetAuxOrigin()

    def xy(v):
        return pcbnew.ToMM(v.x - ao.x), -pcbnew.ToMM(v.y - ao.y)

    bb = b.GetBoardEdgesBoundingBox()
    w, h = pcbnew.ToMM(bb.GetWidth()) - 0.1, pcbnew.ToMM(bb.GetHeight()) - 0.1
    holes = [(fp.GetReference(), *xy(fp.GetPosition())) for fp in b.GetFootprints()
             if fp.GetReference().startswith("H")]
    bosses = [hh for hh in holes if int(hh[0][1:]) >= 8]
    studs = [hh for hh in holes if int(hh[0][1:]) < 8]
    return w, h, sorted(bosses), sorted(studs)


def bodies_through_deck(w, h):
    """Plan outline of every part body that passes through the deck: the 3D assembly (KiCad
    STEP export, board bottom at z = 0) cut by the deck slab, each slice face projected to 2D."""
    import subprocess
    import tempfile
    import cadquery as cq
    step = os.path.join(tempfile.mkdtemp(), "board.step")
    subprocess.run(["kicad-cli", "pcb", "export", "step", "--drill-origin", "--subst-models", "-f",
                    "-o", step, PCB], check=True, capture_output=True)
    asm = cq.importers.importStep(step).val()
    zc = BOARD_T + DECK_Z
    out = []
    for solid in asm.Solids() or asm.Shells():
        if solid.BoundingBox().zmax <= zc:
            continue                       # wholly under the deck: LEDs, resistors, holder bases
        verts, _ = solid.tessellate(0.1, 0.3)
        pts = [(v.x, v.y) for v in verts if v.z >= zc - 0.01]
        if len(pts) >= 3:
            # the cover drops on from above, so open up the whole plan outline of everything that
            # reaches the deck (e.g. under the M8 terminal's bridge), not just its slice
            out.append(MultiPoint(pts).convex_hull)
    return out


def polys(g):
    return list(g.geoms) if hasattr(g, "geoms") else [g]


def main():
    w, h, bosses, studs = board()
    cuts = bodies_through_deck(w, h)
    outline = box(0, 0, w, h)
    holes = unary_union([c.buffer(CUT_CLR, join_style=2) for c in cuts])
    holes = holes.buffer(0.6, join_style=2).buffer(-0.6, join_style=2)   # merge near-touching openings
    # the terminal blocks along the top and bottom edges take their wires from the edge side, so
    # their openings run out through the edge: no deck or skirt in the way of the wire entry
    ext = []
    for p in polys(holes):
        x0, y0, x1, y1 = p.bounds
        if y1 > h - EDGE_RUN:
            ext.append(box(x0, y0, x1, h + 5))
        if y0 < EDGE_RUN:
            ext.append(box(x0, -5, x1, y1))
    holes = unary_union([holes] + ext)
    keep = unary_union([Point(x, y).buffer(BOSS_OD / 2 + 1.0, 32) for _, x, y in bosses])
    deck = outline.difference(holes)
    deck = deck.buffer(-MIN_WEB / 2, join_style=2).buffer(MIN_WEB / 2, join_style=2)  # drop thin webs
    deck = unary_union([deck, keep.intersection(outline)]).difference(holes).buffer(0)
    skirt = outline.difference(outline.buffer(-WALL_T, join_style=2)).intersection(deck)
    nut_clr = unary_union([Point(x, y).buffer(NUT_POCKET_D / 2, 32) for _, x, y in studs])
    skirt = skirt.difference(nut_clr)      # the skirt steps round the edge and corner flange nuts

    import cadquery as cq

    def wire(cs, z):
        return cq.Wire.makePolygon([cq.Vector(x, y, z) for x, y in list(cs)[:-1]], close=True)

    def prism(g, z0, t):
        out = []
        for p in polys(g.simplify(0.02)):
            if p.area < 0.5:
                continue
            f = cq.Face.makeFromWires(wire(p.exterior.coords, z0), [wire(i.coords, z0) for i in p.interiors])
            out.append(cq.Solid.extrudeLinear(f, cq.Vector(0, 0, t)))
        return out

    body = None
    for sol in prism(deck, DECK_Z, DECK_T) + prism(skirt, 0, DECK_Z + DECK_T / 2):  # skirt overlaps the deck
        body = sol if body is None else body.fuse(sol)
    cover = cq.Workplane().add(body.clean())
    for _, x, y in bosses:
        boss = cq.Workplane().center(x, y).circle(BOSS_OD / 2).extrude(BOSS_H)
        cover = cover.union(boss)
    for _, x, y in bosses:
        cover = cover.cut(cq.Workplane().center(x, y).circle(PILOT_D / 2).extrude(PILOT_DEPTH))
    for _, x, y in studs:                  # blind pocket over each PEM stud tip
        cover = cover.cut(cq.Workplane().workplane(offset=DECK_Z - 0.5).center(x, y)
                          .circle(NUT_POCKET_D / 2).extrude(NUT_POCKET_H + 0.5))
    assert cover.val().isValid(), "cover solid is invalid"
    os.makedirs(OUT, exist_ok=True)
    cq.exporters.export(cover, os.path.join(OUT, "top_cover.step"))
    cq.exporters.export(cover, os.path.join(OUT, "top_cover.stl"), tolerance=0.05, angularTolerance=0.2)

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(8, 10), dpi=150)
    for p in polys(deck):
        ax.fill(*p.exterior.xy, color="#cfe3f0", ec="k", lw=0.7)
        for i in p.interiors:
            ax.fill(*i.xy, color="white", ec="k", lw=0.5)
    for ref, x, y in bosses:
        ax.add_patch(plt.Circle((x, y), BOSS_OD / 2, fill=False, ec="#c00", lw=0.8))
        ax.add_patch(plt.Circle((x, y), PILOT_D / 2, color="#c00"))
        ax.text(x + 4, y + 1, f"{ref} M3 plastite boss", fontsize=6, color="#c00")
    ax.plot([0, w, w, 0, 0], [0, 0, h, h, 0], "--", color="#2a7", lw=0.7)
    ax.text(w / 2, -6, f"Top cover {w:.2f} x {h:.2f}, deck {DECK_T} mm at {DECK_Z} mm above the board, "
            f"{WALL_T} mm skirt. Shaded = plastic, white = open.", ha="center", fontsize=7)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.savefig(os.path.join(OUT, "top_cover.png"), bbox_inches="tight")
    print(f"cover deck {deck.area:.0f} mm2 of {w * h:.0f} ({100 * deck.area / (w * h):.0f}% covered), "
          f"{len(polys(holes))} openings, bosses {[(r, round(x, 2), round(y, 2)) for r, x, y in bosses]}")


if __name__ == "__main__":
    main()
