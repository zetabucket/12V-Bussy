"""Build dev/fuse-bus/kicad/FuseBus.3dshapes/*.step.

* LED 0603 and R 0402 come from the KiCad 3D library (gitlab.com/kicad).
* WAGO terminals, the Keystone 3582 / 3588 SMT holders and the MAXI / mini fuses are envelope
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
    "LED_0603_1608Metric.step": "LED_SMD.3dshapes/LED_0603_1608Metric.step",
    "R_0402_1005Metric.step": "Resistor_SMD.3dshapes/R_0402_1005Metric.step",
}

GREY = cq.Color(0.62, 0.64, 0.66)
ORANGE = cq.Color(1.0, 0.45, 0.05)
TIN = cq.Color(0.80, 0.80, 0.82)
BLACK = cq.Color(0.08, 0.08, 0.08)
MAXI_RED = cq.Color(0.10, 0.75, 0.20, 0.85)     # 40 A colour code (green)
MINI_YEL = cq.Color(0.95, 0.80, 0.10, 0.85)     # 20 A colour code


def box(x0, x1, yf0, yf1, z0, z1):
    """Axis box given in footprint coordinates (y down); converted to model Y = -y."""
    return (cq.Workplane("XY")
            .box(x1 - x0, yf1 - yf0, z1 - z0, centered=False)
            .translate((x0, -yf1, z0)))


def save(assy, name):
    path = os.path.join(OUT, name)
    assy.save(path, exportType="STEP")
    print("saved", name)


def wago_2616(poles, pitch, pin_sets, name, x1):
    """WAGO 2616 family: 27.8 deep, 33.2 tall, 25 mm2 entry, orange lever."""
    asm = cq.Assembly(name=name)
    x0 = -L.W2616_LEFT
    ye, yb = -L.W2616_ENTRY, L.W2616_ROW + L.W2616_BACK
    body = box(x0, x1, ye, yb, 0, 33.2)
    for p in range(poles):
        cx = p * pitch + L.W2616_PIN_DX
        # wire entry, 8.5 x 8.5 for 25 mm2 ferrules, 22 mm deep
        body = body.cut(box(cx - 4.25, cx + 4.25, ye - 1, ye + 22.0, 7.0, 15.5))
        # slot between poles so the block reads as separate clamps
        if p:
            sx = cx - pitch / 2
            body = body.cut(box(sx - 0.4, sx + 0.4, ye - 1, yb - 6.0, 20.0, 34.0))
    asm.add(body, color=GREY, name="body")
    for p in range(poles):
        cx = p * pitch + L.W2616_PIN_DX
        lever = box(cx - 4.5, cx + 4.5, ye - 4.2, ye + 16.0, 30.5, 34.2)
        asm.add(lever, color=ORANGE, name=f"lever{p + 1}")
    for x, yf in pin_sets:
        asm.add(box(x - 0.5, x + 0.5, yf - 0.6, yf + 0.6, -4.0, 0.5), color=TIN)
    save(asm, name + ".step")


def wago_2616_1354():
    ps = [(p * 15.0 + k * L.W2616_PIN_DX, yf) for p in range(4) for k in range(3) for yf in (0.0, L.W2616_ROW)]
    wago_2616(4, 15.0, ps, "WAGO_2616-1354", 45.0 + 2 * L.W2616_PIN_DX + L.W2616_RIGHT)


def wago_2616_1102_020():
    ps = [(k * 2.5, L.W2616_ROW) for k in range(3)] + [(10.0 + k * 2.5, 0.0) for k in range(3)]
    wago_2616(2, 10.0, ps, "WAGO_2616-1102_020-000", 10.0 + 5.0 + 3.4)


def wago_2604_1110():
    asm = cq.Assembly(name="WAGO_2604-1110")
    poles = 10
    x0, x1 = -L.W2604_LEFT, (poles - 1) * L.W2604_PITCH + L.W2604_RIGHT
    ye, yb = -L.W2604_ENTRY, L.W2604_ROW + L.W2604_BACK
    body = box(x0, x1, ye, yb, 0, 16.7)
    for p in range(poles):
        cx = p * L.W2604_PITCH
        body = body.cut(box(cx - 1.6, cx + 1.6, ye - 1, ye + 10.0, 4.0, 8.0))
    asm.add(body, color=GREY, name="body")
    for p in range(poles):
        cx = p * L.W2604_PITCH
        asm.add(box(cx - 1.8, cx + 1.8, ye - 2.9, ye + 7.5, 14.5, 17.2), color=ORANGE, name=f"lever{p + 1}")
        for yf in (0.0, L.W2604_ROW):
            asm.add(box(cx - 0.5, cx + 0.5, yf - 0.4, yf + 0.4, -4.0, 0.5), color=TIN)
    save(asm, "WAGO_2604-1110.step")


def keystone_3582():
    """SMT MAXI: housing 33.7 x 6.4 x 14.1, clip feet to 44.5 mm, MAXI fuse seated (top ~36 mm)."""
    asm = cq.Assembly(name="Keystone_3582_MAXI")
    bl, bw = L.K3582_BODY_L / 2, L.K3582_BODY_W / 2
    housing = box(-bl, bl, -bw, bw, 0.4, L.K3582_H)
    housing = housing.cut(box(-14.9, 14.9, -4.3, 4.3, 3.0, L.K3582_H + 1))   # fuse pocket (open top)
    asm.add(housing, color=BLACK, name="housing")
    sp = L.K3582_SPAN / 2
    for sx in (-1, 1):
        x_in = L.K3582_PAD_X - L.K3582_PAD_L / 2 + 0.6
        foot = box(min(sx * x_in, sx * (sp - 0.4)), max(sx * x_in, sx * (sp - 0.4)), -2.3, 2.3, 0, 0.4)
        asm.add(foot, color=TIN, name=f"foot{sx}")
    asm.add(box(-14.6, 14.6, -4.25, 4.25, 2.4, 36.0), color=MAXI_RED, name="maxi_fuse")
    save(asm, "Keystone_3582_MAXI.step")


def keystone_3588():
    """SMT mini: body 16.0 x 6.6 x 8.3, four gull-wing feet, mini fuse seated (top ~17.8 mm)."""
    asm = cq.Assembly(name="Keystone_3588_ATM")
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
    asm.add(box(-5.45, 5.45, -1.9, 1.9, L.K3588_H, 17.8), color=MINI_YEL, name="mini_fuse")
    save(asm, "Keystone_3588_ATM.step")


def fetch_stock():
    for name, rel in STOCK.items():
        dst = os.path.join(OUT, name)
        if not os.path.exists(dst):
            urllib.request.urlretrieve(KICAD_3D + rel, dst)
            print("fetched", name)


def main():
    os.makedirs(OUT, exist_ok=True)
    fetch_stock()
    wago_2616_1354()
    wago_2616_1102_020()
    wago_2604_1110()
    keystone_3582()
    keystone_3588()


if __name__ == "__main__":
    main()
