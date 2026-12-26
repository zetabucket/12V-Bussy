"""Turn shapely's faceted outlines back into true lines and arcs.

The plate and cover outlines are built with shapely (buffer, union, difference), which stores every
round edge as a chain of short flats. Every vertex of such a chain still sits on the original
circle (buffer puts them there and Douglas-Peucker only drops vertices), so a ring can be split
into runs that fit a straight line or a circle within FIT_TOL, and each run rebuilt as a LINE or
an ARC. The result goes to:
  * CadQuery wires and faces (STEP: planar and cylindrical/conical faces, not hundreds of flats)
  * ezdxf LINE / ARC / CIRCLE entities (laser and waterjet CAM read these as true geometry)
"""
import math

import numpy as np

FIT_TOL = 0.004       # mm: max deviation of any source vertex from the fitted line or arc
MAX_R = 200.0         # anything flatter than this is treated as a line (no design arc is this big)
SPLIT_DEG = 170.0
MAX_CHORD = 2.0       # mm: buffer() facets on the radii used here are under 1 mm
MAX_STEP_DEG = 15.0   # buffer() facets are 2.8-5.6 deg; a bigger step is a straight edge, not arc     # arcs longer than this are split (three-point arcs and DXF stay unambiguous)


def _circle(p0, p1, p2):
    """Centre and radius of the circle through three points, or None if they are collinear."""
    (ax, ay), (bx, by), (cx, cy) = p0, p1, p2
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(d) < 1e-12:
        return None
    a2, b2, c2 = ax * ax + ay * ay, bx * bx + by * by, cx * cx + cy * cy
    ux = (a2 * (by - cy) + b2 * (cy - ay) + c2 * (ay - by)) / d
    uy = (a2 * (cx - bx) + b2 * (ax - cx) + c2 * (bx - ax)) / d
    return (ux, uy), math.hypot(ax - ux, ay - uy)


def _fits_line(P):
    a, b = P[0], P[-1]
    d = b - a
    L = math.hypot(*d)
    if L < 1e-9:
        return False
    dist = np.abs(d[0] * (P[:, 1] - a[1]) - d[1] * (P[:, 0] - a[0])) / L
    t = ((P - a) @ d) / (L * L)
    return dist.max() <= FIT_TOL and np.all(np.diff(t) > 0)


def _fits_arc(P):
    if len(P) < 3:
        return None
    c = _circle(P[0], P[len(P) // 2], P[-1])
    if c is None or c[1] > MAX_R:
        return None
    (ux, uy), r = c
    if np.abs(np.hypot(P[:, 0] - ux, P[:, 1] - uy) - r).max() > FIT_TOL:
        return None
    # the points must run one way round the centre, by less than a full turn
    ang = np.unwrap(np.arctan2(P[:, 1] - uy, P[:, 0] - ux))
    step = np.diff(ang)
    if not (np.all(step > 0) or np.all(step < 0)) or abs(ang[-1] - ang[0]) >= 2 * math.pi - 1e-6:
        return None
    # a real faceted arc has short steps; a long chord in the run means a straight edge was
    # swallowed (a few points fit almost any circle), so reject it
    if np.abs(step).max() > math.radians(MAX_STEP_DEG) or np.hypot(*np.diff(P, axis=0).T).max() > MAX_CHORD:
        return None
    return (ux, uy), r, ang[0], ang[-1]


def fit_ring(coords):
    """Segments for a closed ring: ('C', centre, r) for a whole circle, otherwise a list of
    ('L', p0, p1) and ('A', p0, pmid, p1, centre, r, a0, a1) running round the ring."""
    pts = np.array(list(coords)[:-1] if tuple(coords[0]) == tuple(coords[-1]) else list(coords), float)
    n = len(pts)
    if n >= 8:
        c = _circle(pts[0], pts[n // 3], pts[2 * n // 3])
        if c and np.abs(np.hypot(pts[:, 0] - c[0][0], pts[:, 1] - c[0][1]) - c[1]).max() <= FIT_TOL:
            return [("C", c[0], c[1])]
    # start at the sharpest corner, so no run straddles the seam
    v1 = pts - np.roll(pts, 1, 0)
    v2 = np.roll(pts, -1, 0) - pts
    turn = np.abs(np.arctan2(v1[:, 0] * v2[:, 1] - v1[:, 1] * v2[:, 0], (v1 * v2).sum(1)))
    s = int(np.argmax(turn))
    P = np.vstack([np.roll(pts, -s, 0), np.roll(pts, -s, 0)[:1]])   # closed, starts at the corner
    segs, i, m = [], 0, len(P) - 1
    while i < m:
        best = ("L", i + 1, None)
        j = i + 2
        line_ok, arc_ok = True, True
        while j <= m and (line_ok or arc_ok):
            Q = P[i:j + 1]
            if line_ok:
                line_ok = _fits_line(Q)
                if line_ok:
                    best = ("L", j, None)
            if arc_ok:
                a = _fits_arc(Q)
                arc_ok = a is not None
                if arc_ok and (best[0] == "A" or best[1] < j):
                    best = ("A", j, a)
            j += 1
        kind, j, a = best
        if kind == "L":
            segs.append(("L", tuple(P[i]), tuple(P[j])))
        else:
            (ux, uy), r, a0, a1 = a
            k = max(1, math.ceil(abs(math.degrees(a1 - a0)) / SPLIT_DEG))
            for q in range(k):
                t0, t1 = a0 + (a1 - a0) * q / k, a0 + (a1 - a0) * (q + 1) / k
                p0 = tuple(P[i]) if q == 0 else (ux + r * math.cos(t0), uy + r * math.sin(t0))
                p1 = tuple(P[j]) if q == k - 1 else (ux + r * math.cos(t1), uy + r * math.sin(t1))
                tm = (t0 + t1) / 2
                segs.append(("A", p0, (ux + r * math.cos(tm), uy + r * math.sin(tm)), p1, (ux, uy), r, t0, t1))
        i = j
    return segs


def polys(g):
    return list(g.geoms) if hasattr(g, "geoms") else [g]


def rings(geom):
    """Every exterior and interior ring of a (multi)polygon."""
    for p in polys(geom):
        if p.geom_type != "Polygon" or p.is_empty:
            continue
        yield p.exterior.coords
        for i in p.interiors:
            yield i.coords


# ------------------------------------------------------------------- CadQuery
def ring_wire(coords, z=0.0):
    import cadquery as cq
    V = lambda p: cq.Vector(p[0], p[1], z)  # noqa: E731
    edges = []
    for s in fit_ring(coords):
        if s[0] == "C":
            return cq.Wire.assembleEdges([cq.Edge.makeCircle(s[2], V(s[1]))])
        if s[0] == "L":
            edges.append(cq.Edge.makeLine(V(s[1]), V(s[2])))
        else:
            edges.append(cq.Edge.makeThreePointArc(V(s[1]), V(s[2]), V(s[3])))
    return cq.Wire.assembleEdges(edges)


def poly_face(p, z=0.0):
    import cadquery as cq
    return cq.Face.makeFromWires(ring_wire(p.exterior.coords, z), [ring_wire(i.coords, z) for i in p.interiors])


def extrude(geom, z0, height, taper=0.0, min_area=0.5):
    """Each polygon of geom as a solid from z0, height up. taper in degrees, > 0 shrinks going up.
    Holes inside a polygon are extruded with it (and taper the opposite way, as OCC drafts faces)."""
    import cadquery as cq
    out = []
    for p in polys(geom):
        if p.geom_type != "Polygon" or p.area < min_area:
            continue
        outer = ring_wire(p.exterior.coords, z0)
        inner = [ring_wire(i.coords, z0) for i in p.interiors]
        if taper:
            out.append(cq.Solid.extrudeLinear(outer, inner, cq.Vector(0, 0, height), taper))
        else:
            out.append(cq.Solid.extrudeLinear(cq.Face.makeFromWires(outer, inner), cq.Vector(0, 0, height)))
    return out


# ---------------------------------------------------------------------- ezdxf
def dxf_add(msp, geom, layer):
    """Every ring of geom as LINE / ARC / CIRCLE entities on layer."""
    n = 0
    for ring in rings(geom):
        for s in fit_ring(ring):
            att = {"layer": layer}
            if s[0] == "C":
                msp.add_circle(s[1], s[2], dxfattribs=att)
            elif s[0] == "L":
                msp.add_line(s[1], s[2], dxfattribs=att)
            else:
                _, p0, _, p1, c, r, t0, t1 = s
                a0, a1 = math.degrees(t0), math.degrees(t1)
                if a1 < a0:              # DXF arcs run counter-clockwise from start to end angle
                    a0, a1 = a1, a0
                msp.add_arc(c, r, a0, a1, dxfattribs=att)
            n += 1
    return n


def count(geom):
    """(lines, arcs, circles) that geom becomes: for the build log."""
    cnt = {"L": 0, "A": 0, "C": 0}
    for ring in rings(geom):
        for s in fit_ring(ring):
            cnt[s[0]] += 1
    return cnt["L"], cnt["A"], cnt["C"]


def drafted_prism(wire, z0, height, deg):
    """Straight prism of a closed wire from z0 up by height, then every side face drafted by deg
    about the base plane with pull direction +Z (OCC BRepOffsetAPI_DraftAngle: planes stay planes,
    cylinders become cones). deg > 0 shrinks the section going up, deg < 0 grows it."""
    import cadquery as cq
    from OCP.BRepOffsetAPI import BRepOffsetAPI_DraftAngle
    from OCP.gp import gp_Dir, gp_Pln, gp_Pnt
    base = cq.Solid.extrudeLinear(cq.Face.makeFromWires(wire), cq.Vector(0, 0, height))
    d = BRepOffsetAPI_DraftAngle(base.wrapped)
    pln = gp_Pln(gp_Pnt(0, 0, z0), gp_Dir(0, 0, 1))
    for f in base.Faces():
        if abs(f.normalAt().z) < 1e-6:
            d.Add(f.wrapped, gp_Dir(0, 0, 1), math.radians(deg), pln)
            if not d.AddDone():
                raise RuntimeError(f"draft refused on the side face at {f.Center()}")
    d.Build()
    return cq.Solid(d.Shape())


def drafted(geom, z0, height, deg, min_area=0.5):
    """drafted_prism of the exterior of every polygon in geom."""
    return [drafted_prism(ring_wire(p.exterior.coords, z0), z0, height, deg)
            for p in polys(geom) if p.geom_type == "Polygon" and p.area >= min_area]
