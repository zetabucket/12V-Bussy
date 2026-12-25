#!/usr/bin/env python3
"""Top cover for the SNBussy board: a printed deck over the nuts, the LED/resistor bands and
the open copper, with the fuses, MAXI holders and terminals coming up through it.

Reads the board (run gen_pcb.py first) and writes, in board coordinates (origin = board
bottom-left, +y up, z = 0 on the board's top face):

  mech/top_cover.step   cover solid
  mech/top_cover.stl    the same, for printing
  mech/top_cover.png    plan view with the board outline and screw bosses

The cover stands on the heatsink plate, not the board: its skirt runs round the outside of the
PCB and six bosses outboard of the left and right edges take M3 x 12 flat-head thread-forming
screws (McMaster 95893A192) driven up through countersinks in the plate. The board has no
extra holes.
"""
import os

import pcbnew
from shapely.geometry import MultiPoint, Point, Polygon, box
from shapely.ops import unary_union

DEV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PCB = os.path.join(DEV, "kicad", "fuse_bus.kicad_pcb")
OUT = os.path.join(DEV, "mech")

DECK_Z = 7.8          # deck underside above the board top: 0.4 mm over the ATM holder tops (7.4),
                      # so the deck laps over the holders and only the fuses come through
DECK_T = 2.0          # deck thickness
WALL_T = 2.0          # perimeter skirt, standing on the plate outside the PCB
COVER_SIDE = 9.5      # cover outline past the PCB's left/right edges (plate gives 11)
COVER_END = 2.5       # cover outline past the PCB's top/bottom edges (plate gives 4)
CORNER_R = 3.0
CUT_CLR = 1.0         # opening clearance round each body that reaches the deck (fuse puller jaws)
EDGE_RUN = 12.0       # openings this close to the top/bottom edge are terminals: run them out
MIN_WEB = 2.5         # deck strips narrower than this are dropped (they would print badly and snap)
BOSS_OD = 8.0
PILOT_D = 2.45        # McMaster 95893A192 (M3 x 12 Torx flat-head thread-forming for plastic): 41 ga drill
BOARD_T = 1.6
SHIM_T = 0.5
PLATE_TOP = -(BOARD_T + SHIM_T)      # plate top face, below the board top
PILOT_DEPTH = 9.0                    # screw stands 12 - 4.76 = 7.2 mm above the plate


def board():
    b = pcbnew.LoadBoard(PCB)
    ao = b.GetDesignSettings().GetAuxOrigin()

    def xy(v):
        return pcbnew.ToMM(v.x - ao.x), -pcbnew.ToMM(v.y - ao.y)

    bb = b.GetBoardEdgesBoundingBox()
    w, h = pcbnew.ToMM(bb.GetWidth()) - 0.1, pcbnew.ToMM(bb.GetHeight()) - 0.1
    import gen_plate
    return w, h, gen_plate.cover_screws(w, h)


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
    w, h, bosses = board()
    cuts = bodies_through_deck(w, h)
    outline = box(-COVER_SIDE + CORNER_R, -COVER_END + CORNER_R, w + COVER_SIDE - CORNER_R,
                  h + COVER_END - CORNER_R).buffer(CORNER_R, 16)
    # the terminal blocks along the top and bottom edges take their wires from the edge side, so
    # each one's opening runs out through the cover edge: no deck or skirt in the wire entry
    ext = []
    for c in cuts:
        x0, y0, x1, y1 = c.buffer(CUT_CLR, join_style=2).bounds
        if y1 > h - EDGE_RUN:
            ext.append(box(x0, y0, x1, h + COVER_END + 5))
        if y0 < EDGE_RUN:
            ext.append(box(x0, -COVER_END - 5, x1, y1))
    holes = unary_union([c.buffer(CUT_CLR, join_style=2) for c in cuts] + ext)
    holes = holes.buffer(0.6, join_style=2).buffer(-0.6, join_style=2)   # merge near-touching openings
    keep = unary_union([Point(x, y).buffer(BOSS_OD / 2 + 1.0, 32) for _, x, y in bosses])
    deck = outline.difference(holes)
    deck = deck.buffer(-MIN_WEB / 2, join_style=2).buffer(MIN_WEB / 2, join_style=2)  # drop thin webs
    deck = unary_union([deck, keep.intersection(outline)]).difference(holes).buffer(0)
    skirt = outline.difference(outline.buffer(-WALL_T, join_style=2)).intersection(deck)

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
    for sol in prism(deck, DECK_Z, DECK_T) + prism(skirt, PLATE_TOP, DECK_Z + DECK_T / 2 - PLATE_TOP):  # skirt overlaps the deck
        body = sol if body is None else body.fuse(sol)
    cover = cq.Workplane().add(body.clean())
    for _, x, y in bosses:
        boss = cq.Workplane().workplane(offset=PLATE_TOP).center(x, y).circle(BOSS_OD / 2).extrude(DECK_Z + DECK_T - PLATE_TOP)
        cover = cover.union(boss)
    for _, x, y in bosses:
        cover = cover.cut(cq.Workplane().workplane(offset=PLATE_TOP).center(x, y).circle(PILOT_D / 2).extrude(PILOT_DEPTH))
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
        ax.text(x + 4, y + 1, f"{ref}", fontsize=6, color="#c00")
    ax.plot([0, w, w, 0, 0], [0, 0, h, h, 0], "--", color="#2a7", lw=0.7)
    ax.text(w / 2, -6, f"Top cover {w:.2f} x {h:.2f}, deck {DECK_T} mm at {DECK_Z} mm above the board, "
            f"{WALL_T} mm skirt on the plate. Shaded = plastic, white = open.", ha="center", fontsize=7)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.savefig(os.path.join(OUT, "top_cover.png"), bbox_inches="tight")
    print(f"cover deck {deck.area:.0f} mm2 of {w * h:.0f} ({100 * deck.area / (w * h):.0f}% covered), "
          f"{len(polys(holes))} openings, bosses {[(r, round(x, 2), round(y, 2)) for r, x, y in bosses]}")


if __name__ == "__main__":
    main()
