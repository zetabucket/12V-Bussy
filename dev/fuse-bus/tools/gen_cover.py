#!/usr/bin/env python3
"""Top cover for the SNBussy board: a printed deck over the nuts, the LED/resistor bands and
the open copper, with the fuses, MAXI holders and terminals coming up through it.

Reads the board (run gen_pcb.py first) and writes, in board coordinates (origin = board
bottom-left, +y up, z = 0 on the board's top face):

  fab_mech/top_cover/top_cover.step   cover solid, plate face on z = 0
  fab_mech/top_cover/top_cover.stl    the same, for printing
  docs/top_cover.png                  plan view with the board outline and screw bosses

The cover stands on the heatsink plate, not the board: its skirt runs round the outside of the
PCB and six bosses outboard of the left and right edges take M3 x 12 flat-head thread-forming
screws (McMaster 95893A192) driven up through countersinks in the plate. The board has no
extra holes.
"""
import os

import pcbnew
from shapely.geometry import MultiPoint, Point, Polygon, box
from shapely.ops import unary_union

import arcfit  # true lines and arcs for the STEP (same folder)

DEV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PCB = os.path.join(DEV, "kicad", "fuse_bus.kicad_pcb")
OUT = os.path.join(DEV, "fab_mech", "top_cover")
DOCS = os.path.join(DEV, "docs")

DECK_Z = 7.8          # deck underside above the board top: 0.4 mm over the ATM holder tops (7.4),
                      # so the deck laps over the holders and only the fuses come through
DECK_T = 2.0          # deck thickness
WALL_T = 2.0          # perimeter skirt, standing on the plate outside the PCB
SKIRT_GAP = 0.8       # skirt inner face to the PCB edge, at the plate
CAVITY_R = 1.5        # skirt inside corner radius (clears the PCB corner by 0.5 mm at the plate)
LOBE_WALL = 1.0       # plastic round each screw boss where it bulges out of the skirt
LOBE_FILLET = 3.0     # radius where a lobe meets the skirt
M5_TOOL_R = 6.0       # from any M5 hole centre: SHCS head 8.5 (or a 10 mm washer) + clearance, hex key from above
DRAFT = 5.0           # degrees, on every wall the mould pulls past (pull direction +Z)
CUT_CLR = 1.0         # opening clearance round each body that reaches the deck (fuse puller jaws)
EDGE_RUN = 12.0       # openings this close to the top/bottom edge are terminals: run them out
MIN_WEB = 2.5         # deck strips narrower than this are dropped (they would print badly and snap)
BOSS_OD = 8.0         # at mid-height: 8.5 at the plate, drafting to ~7.5 at the top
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
    import math
    w, h, bosses = board()
    cuts = bodies_through_deck(w, h)
    board_r = box(0, 0, w, h)
    # shrink-wrapped outline at the plate: PCB + gap + wall, with a lobe round each screw boss
    lobes = [Point(x, y).buffer(BOSS_OD / 2 + LOBE_WALL, 32) for _, x, y in bosses]
    outline = unary_union([board_r.buffer(SKIRT_GAP + WALL_T, 16)] + lobes)
    outline = outline.buffer(LOBE_FILLET, 16).buffer(-LOBE_FILLET, 16)        # fillet lobe roots
    # cavity corners need a radius bigger than the draft run-in (H x tan 5 deg = 0.87 mm) or the
    # drafted corner cone would pass its apex
    g = SKIRT_GAP
    cavity = box(-g, -g, w + g, h + g).buffer(-CAVITY_R, join_style=2).buffer(CAVITY_R, 16)
    # the terminal blocks along the top and bottom edges take their wires from the edge side, so
    # each one's opening runs out through the cover edge: no deck or skirt in the wire entry
    ext = []
    big = SKIRT_GAP + WALL_T + 5
    for c in cuts:
        x0, y0, x1, y1 = c.buffer(CUT_CLR, join_style=2).bounds
        if y1 > h - EDGE_RUN:
            ext.append(box(x0, y0, x1, h + big))
        if y0 < EDGE_RUN:
            ext.append(box(x0, -big, x1, y1))
    holes = unary_union([c.buffer(CUT_CLR, join_style=2) for c in cuts])
    holes = holes.buffer(0.6, join_style=2).buffer(-0.6, join_style=2)   # merge near-touching openings
    ext = unary_union(ext).buffer(MIN_WEB, join_style=2).buffer(-MIN_WEB, join_style=2)  # no thin posts between run-outs
    deck = outline.difference(holes).difference(ext)
    slivers = deck.difference(deck.buffer(-MIN_WEB / 2, join_style=2).buffer(MIN_WEB / 2, join_style=2))
    slivers = slivers.difference(unary_union(lobes))
    holes = unary_union([holes, slivers.intersection(cavity)])      # thin deck webs become openings
    deck = outline.difference(holes).difference(ext)

    # keep clear of the plate's M5 mounting screws: head plus a socket or hex-key all round
    import gen_plate
    _, _, loc, _, (sp, sq), clr = gen_plate.plate_geometry(w, h)
    m5s = [loc, sp, sq, *clr]
    keep_out = unary_union([Point(c).buffer(M5_TOOL_R, 32) for c in m5s])
    outline = outline.difference(keep_out)
    deck = deck.difference(keep_out)
    m5_gap = min(outline.distance(Point(c)) for c in m5s)
    assert m5_gap >= M5_TOOL_R, f"cover is {m5_gap:.1f} mm from an M5 hole centre (needs {M5_TOOL_R})"
    print(f"cover to M5 hole centres: {m5_gap:.1f} mm (needs {M5_TOOL_R})")

    import cadquery as cq
    tan = math.tan(math.radians(DRAFT))
    H = DECK_Z + DECK_T - PLATE_TOP

    def tapered(g, z0, height, taper):
        """Each polygon of g as a prism up from z0, side faces drafted taper deg (> 0 shrinks going
        up). True lines and arcs (arcfit), so the walls come out as planes and cones."""
        return arcfit.drafted(g, z0, height, taper)

    def fuse_all(solids):
        body = solids[0]
        for sol in solids[1:]:
            body = body.fuse(sol)
        return body.clean()

    # outer skin and the cavity under the deck both draft inward going up (cover pulls upward)
    body = fuse_all(tapered(outline, PLATE_TOP, H, DRAFT))
    body = body.cut(fuse_all(tapered(cavity, PLATE_TOP - 0.01, DECK_Z - PLATE_TOP + 0.01, DRAFT)))
    # bosses: 5 deg cones standing on the plate
    for _, x, y in bosses:
        r0 = BOSS_OD / 2 + 0.5
        body = body.fuse(cq.Solid.makeCone(r0, r0 - H * tan, H, cq.Vector(x, y, PLATE_TOP)))
    # deck openings grow going up (5 deg); terminal run-outs cut through the skirt from the plate
    body = body.cut(fuse_all(tapered(holes, DECK_Z - 0.01, DECK_T + 0.02, -DRAFT)))
    body = body.cut(fuse_all(tapered(ext, PLATE_TOP - 0.01, H + 0.02, -DRAFT)))
    cover = cq.Workplane().add(body.clean())
    for _, x, y in bosses:      # thread-forming pilots stay straight (screw maker's spec)
        cover = cover.cut(cq.Workplane().workplane(offset=PLATE_TOP - 0.01).center(x, y)
                          .circle(PILOT_D / 2).extrude(PILOT_DEPTH))
    assert cover.val().isValid(), "cover solid is invalid"
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(DOCS, exist_ok=True)
    # built with z = 0 at the board top; the fab file sits with its plate face on z = 0
    fab = cover.translate((0, 0, -PLATE_TOP))
    cq.exporters.export(fab, os.path.join(OUT, "top_cover.step"))
    cq.exporters.export(fab, os.path.join(OUT, "top_cover.stl"), tolerance=0.05, angularTolerance=0.2)

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(8, 10), dpi=150)
    for p in [g for g in polys(deck) if g.geom_type == "Polygon"]:
        ax.fill(*p.exterior.xy, color="#cfe3f0", ec="k", lw=0.7)
        for i in p.interiors:
            ax.fill(*i.xy, color="white", ec="k", lw=0.5)
    for ref, x, y in bosses:
        ax.add_patch(plt.Circle((x, y), BOSS_OD / 2, fill=False, ec="#c00", lw=0.8))
        ax.add_patch(plt.Circle((x, y), PILOT_D / 2, color="#c00"))
        ax.text(x + 4, y + 1, f"{ref}", fontsize=6, color="#c00")
    ax.plot([0, w, w, 0, 0], [0, 0, h, h, 0], "--", color="#2a7", lw=0.7)
    for c in m5s:
        ax.add_patch(plt.Circle(c, 2.55, fill=False, ec="#555", lw=0.8))
        ax.add_patch(plt.Circle(c, M5_TOOL_R, fill=False, ec="#999", lw=0.6, ls=":"))
    ax.text(w / 2, -6, f"Top cover {w:.2f} x {h:.2f}, deck {DECK_T} mm at {DECK_Z} mm above the board, "
            f"{WALL_T} mm skirt {SKIRT_GAP} mm off the PCB edge,\n"
            f"{DRAFT:.0f} deg draft on all walls. Shaded = plastic, white = open, grey = plate M5 holes and clearance.", ha="center", fontsize=7)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.savefig(os.path.join(DOCS, "top_cover.png"), bbox_inches="tight")
    print(f"cover deck {deck.area:.0f} mm2 of {w * h:.0f} ({100 * deck.area / (w * h):.0f}% covered), "
          f"{len(polys(holes))} openings, bosses {[(r, round(x, 2), round(y, 2)) for r, x, y in bosses]}")


if __name__ == "__main__":
    main()
