"""Build dev/fuse-bus/kicad/FuseBus.3dshapes/*.step.

* LED 0402 and R 0603 come from the KiCad 3D library (gitlab.com/kicad).
* Kefa / Dorabo / XFCN M8 terminals, the XFCN XF-507P-A MAXI holder, the XFCN XF-508PVS-B-B-R SMT holder and the MAXI / mini fuses are envelope
  models built here from the datasheet dimensions in layout.py. They are accurate
  for clearance checks (body, lever, wire entry, fuse height), not for pretty renders.

Models use KiCad 3D coordinates: X = footprint x, Y = -footprint y, Z up from the board.
Requires: pip install cadquery
"""
import os
import sys
import urllib.request

import cadquery as cq

sys.path.insert(0, os.path.dirname(__file__))
import layout as L  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "kicad", "FuseBus.3dshapes"))
KICAD_3D = "https://gitlab.com/kicad/libraries/kicad-packages3D/-/raw/master/"
STOCK = {
    "LED_0402_1005Metric.step": "LED_SMD.3dshapes/LED_0402_1005Metric.step",
    "R_0603_1608Metric.step": "Resistor_SMD.3dshapes/R_0603_1608Metric.step",
}

GREY = cq.Color(0.62, 0.64, 0.66)
ORANGE = cq.Color(1.0, 0.45, 0.05)
TIN = cq.Color(0.80, 0.80, 0.82)
BLACK = cq.Color(0.08, 0.08, 0.08)
MAXI_RED = cq.Color(0.10, 0.75, 0.20, 0.85)     # 40 A colour code (green)
MINI_YEL = cq.Color(0.95, 0.80, 0.10, 0.85)     # 20 A colour code


def box(x0, x1, yf0, yf1, z0, z1):
    """Axis box given in footprint coordinates (y down); converted to model Y = -y."""
    x0, x1 = sorted((x0, x1))
    yf0, yf1 = sorted((yf0, yf1))
    return (cq.Workplane("XY")
            .box(x1 - x0, yf1 - yf0, z1 - z0, centered=False)
            .translate((x0, -yf1, z0)))


def save(assy, name):
    path = os.path.join(OUT, name)
    assy.save(path, exportType="STEP")
    print("saved", name)


GREEN = cq.Color(0.15, 0.55, 0.25)


def kf207(poles, variant):
    """Kefa KF207R{A,B}-10.16: green body 31.9 deep x 31.2 tall, wire entry low on the front face,
    lever on top. Same origin as the footprint (pole 1 first pin, front row)."""
    name = f"Kefa_KF207R{variant}-10.16-{poles}P"
    asm = cq.Assembly(name=name)
    x0 = -L.KF_LEFT
    x1 = (poles - 1) * L.KF_PITCH + L.KF_PAIR + L.KF_RIGHT
    ye, yb = -L.KF_ENTRY, L.KF_ROW + L.KF_BACK
    body = box(x0, x1, ye, yb, 0, L.KF_H - 3.0)
    for p in range(poles):
        cx = p * L.KF_PITCH + L.KF_MID
        body = body.cut(box(cx - 3.4, cx + 3.4, ye - 1, ye + 18.0, 3.0, 10.5))   # 16 mm2 entry
        if p:
            sx = cx - L.KF_PITCH / 2
            body = body.cut(box(sx - 0.3, sx + 0.3, ye - 1, yb + 1, 12.0, L.KF_H))
    asm.add(body, color=GREEN, name="body")
    for p in range(poles):
        cx = p * L.KF_PITCH + L.KF_MID
        asm.add(box(cx - 4.2, cx + 4.2, ye + 1.0, yb - 6.0, L.KF_H - 3.0, L.KF_H), color=ORANGE, name=f"lever{p + 1}")
        back = (p % 2 == 0) == (variant == "A")
        yf = L.KF_ROW if back else 0.0
        for k in range(2):
            x = p * L.KF_PITCH + k * L.KF_PAIR
            asm.add(box(x - 0.7, x + 0.7, yf - 0.45, yf + 0.45, -3.5, 0.5), color=TIN)
    save(asm, name + ".step")


BRASS_TIN = cq.Color(0.78, 0.76, 0.70)


def tm8626():
    """XFCN TM86260206-2000: U-shaped 3 mm tinned brass strap, 26 x 20.6 x 20 mm, clinched
    M8 nut under the top, 3 tabs per leg into the board. Origin at the stud centre."""
    name = "XFCN_TM86260206-2000_M8"
    asm = cq.Assembly(name=name)
    w, d, t, h = L.TM_W / 2, L.TM_D / 2, L.TM_T, L.TM_H - L.TM_TAB_L
    strap = box(-w, w, -d, d, h - t, h)
    strap = strap.union(box(-w, -w + t, -d, d, 0, h)).union(box(w - t, w, -d, d, 0, h))
    strap = strap.cut(cq.Workplane("XY").circle(4.2).extrude(t + 2).translate((0, 0, h - t - 1)))
    asm.add(strap, color=BRASS_TIN, name="strap")
    nut = cq.Workplane("XY").polygon(6, 14.4).extrude(6.5).translate((0, 0, h - t - 6.5))
    nut = nut.cut(cq.Workplane("XY").circle(3.4).extrude(10).translate((0, 0, h - t - 8)))
    asm.add(nut, color=GREY, name="nut")
    for sx in (-1, 1):
        x = sx * L.TM_ROW / 2
        for k in (-1, 0, 1):
            y = k * L.TM_PITCH
            asm.add(box(x - t / 2, x + t / 2, y - L.TM_TAB_W / 2, y + L.TM_TAB_W / 2, -L.TM_TAB_L, 0.1),
                    color=BRASS_TIN, name=f"tab{sx}_{k}")
    save(asm, name + ".step")


def db252(poles=10):
    """Dorabo DB252-5.0: black body 11.05 deep x 12.7 tall, 45 deg entry, orange levers."""
    name = f"Dorabo_DB252-5.0-{poles}P"
    asm = cq.Assembly(name=name)
    x0, x1 = -L.DB_LEFT, (poles - 1) * L.DB_PITCH + L.DB_RIGHT
    ye, yb = -L.DB_ENTRY, L.DB_ROW + L.DB_BACK
    body = box(x0, x1, ye, yb, 0, L.DB_H)
    # 45 deg chamfer on the entry side, top edge
    cut = (cq.Workplane("YZ").polyline([(-ye + 0.01, L.DB_H + 0.01), (-ye + 0.01, L.DB_H - 4.0),
                                         (-ye - 4.0, L.DB_H + 0.01)]).close()
           .extrude(x1 - x0 + 2).translate((x0 - 1, 0, 0)))
    body = body.cut(cut)
    for p in range(poles):
        cx = p * L.DB_PITCH
        body = body.cut(box(cx - 1.3, cx + 1.3, ye - 1, ye + 6.0, L.DB_H - 5.5, L.DB_H - 3.0))
    asm.add(body, color=BLACK, name="body")
    for p in range(poles):
        cx = p * L.DB_PITCH
        asm.add(box(cx - 1.4, cx + 1.4, ye + 3.5, yb - 1.0, L.DB_H - 0.5, L.DB_H + 0.85), color=ORANGE,
                name=f"lever{p + 1}")
        for yf in (0.0, L.DB_ROW):
            asm.add(box(cx - 0.5, cx + 0.5, yf - 0.3, yf + 0.3, -3.5, 0.5), color=TIN)
    save(asm, name + ".step")


def xf507p_a():
    """Through-hole MAXI: base 35.8 x 6.1 x 1.8, two clip towers 10 x 4.6 to 11.4 mm,
    pins 3.3 below the board, MAXI fuse seated (blades in the clips, top ~34 mm)."""
    asm = cq.Assembly(name="XFCN_XF-507P-A_MAXI")
    bl, bw = L.XF507_L / 2, L.XF507_W / 2
    base = box(-bl, bl, -bw, bw, 0, 1.8)
    for sx in (-1, 1):
        base = base.union(box(sx * 5.5, sx * 15.5, -2.3, 2.3, 0, L.XF507_H))
        base = base.cut(box(sx * 6.5, sx * 14.5, -1.0, 1.0, 2.5, L.XF507_H + 1))   # blade slot
    asm.add(base, color=BLACK, name="housing")
    for sx in (-1, 1):
        for px in (L.XF507_PIN_IN, L.XF507_PIN_OUT):
            asm.add(box(sx * px - 1.0, sx * px + 1.0, -0.4, 0.4, -3.3, 0.2), color=TIN)
    asm.add(box(-14.6, 14.6, -4.25, 4.25, 3.0, 34.0), color=MAXI_RED, name="maxi_fuse")
    save(asm, "XFCN_XF-507P-A_MAXI.step")


def xf508pvs():
    """SMT mini: body 16.0 x 6.73 x 7.37, four feet, mini fuse seated (top ~16.9 mm)."""
    asm = cq.Assembly(name="XFCN_XF-508PVS-B-B-R_ATM")
    bl, bw = L.K3588_BODY[0] / 2, L.K3588_BODY[1] / 2
    body = box(-bl, bl, -bw, bw, 0.3, L.K3588_H)
    for sx in (-1, 1):                                         # blade slots
        body = body.cut(box(sx * L.K3588_AX / 2 - 2.0, sx * L.K3588_AX / 2 + 2.0, -0.6, 0.6, 2.0, L.K3588_H + 1))
    asm.add(body, color=BLACK, name="body")
    ax, py = L.K3588_AX / 2, L.K3588_PAD_Y
    for sx in (-1, 1):
        for sy in (-1, 1):
            y0, y1 = sorted((sy * (bw - 0.3), sy * (py + 1.2)))
            asm.add(box(sx * ax - 0.6, sx * ax + 0.6, y0, y1, 0, 0.3), color=TIN)
    asm.add(box(-5.45, 5.45, -1.9, 1.9, L.K3588_H, L.K3588_H + 9.5), color=MINI_YEL, name="mini_fuse")
    save(asm, "XFCN_XF-508PVS-B-B-R_ATM.step")


def fetch_stock():
    for name, rel in STOCK.items():
        dst = os.path.join(OUT, name)
        if not os.path.exists(dst):
            urllib.request.urlretrieve(KICAD_3D + rel, dst)
            print("fetched", name)


def main():
    os.makedirs(OUT, exist_ok=True)
    fetch_stock()
    tm8626()
    kf207(4, "B")
    db252(10)
    xf507p_a()
    xf508pvs()


if __name__ == "__main__":
    main()
