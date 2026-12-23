"""Build the project footprint library dev/kicad/FuseBus.pretty.

WAGO footprints are drawn from the WAGO dimension drawings (see dev/README.md).
The SMT Keystone fuse holders (3582 MAXI, 3588 mini) are drawn from the
Keystone catalog mounting details. LED, resistor and mounting-hole footprints
are copied from the stock KiCad libraries so the project is self-contained.
"""
import os
import shutil
import sys

import pcbnew

sys.path.insert(0, os.path.dirname(__file__))
import layout as L  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.normpath(os.path.join(HERE, "..", "kicad", "FuseBus.pretty"))
STOCK = "/usr/share/kicad/footprints"

mm = pcbnew.FromMM
V = lambda x, y: pcbnew.VECTOR2I(mm(x), mm(y))  # noqa: E731


def rect(fp, layer, x0, y0, x1, y1, w):
    for (a, b) in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)),
                   ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        s = pcbnew.FP_SHAPE(fp, pcbnew.SHAPE_T_SEGMENT)
        s.SetStart0(V(*a))
        s.SetEnd0(V(*b))
        s.SetLayer(layer)
        s.SetWidth(mm(w))
        fp.Add(s)


def text(fp, layer, x, y, s, size=1.0):
    t = pcbnew.FP_TEXT(fp)
    t.SetText(s)
    t.SetLayer(layer)
    t.SetPos0(V(x, y))
    t.SetTextSize(V(size, size))
    t.SetTextThickness(mm(size * 0.15))
    fp.Add(t)


def tht_pad(fp, num, x, y, drill, dia):
    p = pcbnew.PAD(fp)
    p.SetNumber(str(num))
    p.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
    p.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
    p.SetSize(V(dia, dia))
    p.SetDrillSize(V(drill, drill))
    p.SetLayerSet(pcbnew.PAD.PTHMask())
    p.SetPos0(V(x, y))
    p.SetPosition(V(x, y))
    p.SetZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
    fp.Add(p)


def new_fp(name, descr, ref="J"):
    fp = pcbnew.FOOTPRINT(None)
    fp.SetFPID(pcbnew.LIB_ID("FuseBus", name))
    fp.SetDescription(descr)
    fp.SetAttributes(pcbnew.FP_THROUGH_HOLE)
    fp.Reference().SetText(ref + "**")
    fp.Value().SetText(name)
    return fp


def body(fp, x0, y0, x1, y1, entry_y=None):
    rect(fp, pcbnew.F_Fab, x0, y0, x1, y1, 0.1)
    rect(fp, pcbnew.F_CrtYd, x0 - 0.25, y0 - 0.25, x1 + 0.25, y1 + 0.25, 0.05)
    if entry_y is not None:
        text(fp, pcbnew.F_Fab, (x0 + x1) / 2, entry_y + 1.5, "WIRE ENTRY", 1.0)


def wago_2616_1354(poles=4):
    """Origin: pole 1, first pin, front row. +y towards the back face."""
    name = f"WAGO_2616-13{50 + poles:02d}"
    fp = new_fp(name, f"WAGO 2616-13{50 + poles:02d} PCB terminal block, 25 mm2, "
                f"15 mm pitch, double pinning, side entry, lever. Drill 1.7 mm")
    for p in range(poles):
        for k in range(3):
            x = p * 15.0 + k * L.W2616_PIN_DX
            tht_pad(fp, p + 1, x, 0.0, L.W2616_DRILL, 2.6)
            tht_pad(fp, p + 1, x, L.W2616_ROW, L.W2616_DRILL, 2.6)
    x0 = -L.W2616_LEFT
    x1 = (poles - 1) * 15.0 + 2 * L.W2616_PIN_DX + L.W2616_RIGHT
    body(fp, x0, -L.W2616_ENTRY, x1, L.W2616_ROW + L.W2616_BACK, -L.W2616_ENTRY)
    fp.Reference().SetPos0(V((x0 + x1) / 2, 7.5))
    fp.Value().SetPos0(V((x0 + x1) / 2, 10.0))
    fp.Value().SetLayer(pcbnew.F_Fab)
    return fp


def wago_2616_1102_020():
    """2-pole, 10 mm pitch, W pinning: pole 1 in the back row, pole 2 in the front row."""
    fp = new_fp("WAGO_2616-1102_020-000",
                "WAGO 2616-1102/020-000 PCB terminal block, 25 mm2, 10 mm pitch, "
                "W pinning, side entry, lever. Drill 1.7 mm")
    for k in range(3):
        tht_pad(fp, 1, k * 2.5, L.W2616_ROW, L.W2616_DRILL, 2.6)
        tht_pad(fp, 2, 10.0 + k * 2.5, 0.0, L.W2616_DRILL, 2.6)
    x0, x1 = -L.W2616_LEFT, 10.0 + 5.0 + 3.4
    body(fp, x0, -L.W2616_ENTRY, x1, L.W2616_ROW + L.W2616_BACK, -L.W2616_ENTRY)
    fp.Reference().SetPos0(V(7.0, 7.5))
    fp.Value().SetPos0(V(7.0, 10.0))
    fp.Value().SetLayer(pcbnew.F_Fab)
    return fp


def wago_2604(poles=10):
    name = f"WAGO_2604-11{poles:02d}"
    fp = new_fp(name, f"WAGO {name[5:]} PCB terminal block, 4 mm2, 5 mm pitch, "
                f"side entry, lever. Drill 1.3 mm")
    for p in range(poles):
        x = p * L.W2604_PITCH
        tht_pad(fp, p + 1, x, 0.0, L.W2604_DRILL, 2.3)
        tht_pad(fp, p + 1, x, L.W2604_ROW, L.W2604_DRILL, 2.3)
    x0 = -L.W2604_LEFT
    x1 = (poles - 1) * L.W2604_PITCH + L.W2604_RIGHT
    body(fp, x0, -L.W2604_ENTRY, x1, L.W2604_ROW + L.W2604_BACK, -L.W2604_ENTRY)
    fp.Reference().SetPos0(V((x0 + x1) / 2, 4.1))
    fp.Value().SetPos0(V((x0 + x1) / 2, 6.0))
    fp.Value().SetLayer(pcbnew.F_Fab)
    return fp


def smd_pad(fp, num, x, y, w, h):
    p = pcbnew.PAD(fp)
    p.SetNumber(str(num))
    p.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
    p.SetShape(pcbnew.PAD_SHAPE_ROUNDRECT)
    p.SetRoundRectRadiusRatio(0.08)
    p.SetSize(V(w, h))
    p.SetLayerSet(pcbnew.PAD.SMDMask())
    p.SetPos0(V(x, y))
    p.SetPosition(V(x, y))
    p.SetZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
    fp.Add(p)


def smt_holder(name, descr, ref_y):
    fp = pcbnew.FOOTPRINT(None)
    fp.SetFPID(pcbnew.LIB_ID("FuseBus", name))
    fp.SetDescription(descr)
    fp.SetAttributes(pcbnew.FP_SMD)
    fp.SetReference("F**")
    fp.Reference().SetPos0(V(0, ref_y))
    fp.Reference().SetLayer(pcbnew.F_Fab)
    fp.Value().SetPos0(V(0, ref_y + 1.2))
    fp.Value().SetLayer(pcbnew.F_Fab)
    return fp


def keystone_3582():
    """SMT MAXI holder. Origin = holder centre, blade axis = x. Pad 1 (line) at -x."""
    fp = smt_holder("Keystone_3582_MAXI_SMT",
                    "Keystone 3582 SMT MAXI blade fuse holder (UL 40 A), catalog K75 p46. "
                    "Pads 12.2 x 6.4 per Keystone mounting detail. Pad 1 = line, pad 2 = load. "
                    "Current reaches the inner layers through the via fields placed by gen_pcb.py.", 0)
    for num, sx in ((1, -1), (2, 1)):
        smd_pad(fp, num, sx * L.K3582_PAD_X, 0, L.K3582_PAD_L, L.K3582_PAD_W)
    bl, bw = L.K3582_BODY_L / 2, L.K3582_BODY_W / 2
    rect(fp, pcbnew.F_Fab, -bl, -bw, bl, bw, 0.1)
    hw = L.K3555_FUSE_W / 2               # MAXI fuse body above the housing
    rect(fp, pcbnew.F_Fab, -14.6, -hw + 0.15, 14.6, hw - 0.15, 0.1)
    # silk: housing sides only, between the pads
    for y in (-bw - 0.15, bw + 0.15):
        s = pcbnew.FP_SHAPE(fp, pcbnew.SHAPE_T_SEGMENT)
        x = L.K3582_PAD_X - L.K3582_PAD_L / 2 - 0.4
        s.SetStart0(V(-x, y))
        s.SetEnd0(V(x, y))
        s.SetLayer(pcbnew.F_SilkS)
        s.SetWidth(mm(0.12))
        fp.Add(s)
    sp = L.K3582_SPAN / 2
    rect(fp, pcbnew.F_CrtYd, -sp, -hw - 0.2, sp, hw + 0.2, 0.05)
    return fp


def keystone_3588():
    """SMT mini (ATM) holder. Origin = holder centre, blade axis = x. Pad 1 (line) at -x."""
    fp = smt_holder("Keystone_3588_ATM_SMT",
                    "Keystone 3588 SMT vertical-entry mini (ATM) blade fuse holder (UL 20 A), "
                    "catalog K75 p49. Two gull-wing pads per blade. Pad 1 = line, pad 2 = load.", 0)
    ax = L.K3588_AX / 2
    for num, sx in ((1, -1), (2, 1)):
        for sy in (-1, 1):
            smd_pad(fp, num, sx * ax, sy * L.K3588_PAD_Y, *L.K3588_PAD)
    bl, bw = L.K3588_BODY[0] / 2, L.K3588_BODY[1] / 2
    rect(fp, pcbnew.F_Fab, -bl, -bw, bl, bw, 0.1)
    rect(fp, pcbnew.F_Fab, -5.45, -1.9, 5.45, 1.9, 0.1)        # mini fuse body
    # no silk: outer/inner rows sit 0.4 mm apart, the Fab outline shows the body
    py = L.K3588_PAD_Y + L.K3588_PAD[1] / 2
    rect(fp, pcbnew.F_CrtYd, -bl - 0.15, -py - 0.15, bl + 0.15, py + 0.15, 0.05)
    return fp


def stock(lib, name, new=None):
    fp = pcbnew.FootprintLoad(os.path.join(STOCK, lib), name)
    fp.SetFPID(pcbnew.LIB_ID("FuseBus", new or name))
    return fp


def mh_pad():
    """M4 plated hole with a 7.6 mm ring so it stays 0.7 mm off the board edge."""
    fp = stock("MountingHole.pretty", "MountingHole_4.3mm_M4_Pad", "MountingHole_4.3mm_M4_Pad7.6")
    for p in fp.Pads():
        p.SetSize(V(7.6, 7.6))
    return fp


MODELS = {
    "WAGO_2616-1354": ["WAGO_2616-1354.step"],
    "WAGO_2616-1102_020-000": ["WAGO_2616-1102_020-000.step"],
    "WAGO_2604-1110": ["WAGO_2604-1110.step"],
    "Keystone_3582_MAXI_SMT": ["Keystone_3582_MAXI.step"],
    "Keystone_3588_ATM_SMT": ["Keystone_3588_ATM.step"],
    "LED_0603_1608Metric": ["LED_0603_1608Metric.step"],
    "R_0402_1005Metric": ["R_0402_1005Metric.step"],
}


def set_models(fp):
    """Point the footprint at the project 3D models (built by gen_3d.py)."""
    name = str(fp.GetFPID().GetLibItemName())
    fp.Models().clear()
    for f in MODELS.get(name, []):
        m = pcbnew.FP_3DMODEL()
        m.m_Filename = "${KIPRJMOD}/FuseBus.3dshapes/" + f
        fp.Models().append(m)


def main():
    if os.path.isdir(LIB):
        shutil.rmtree(LIB)
    os.makedirs(LIB)
    fps = [
        wago_2616_1354(4),
        wago_2616_1102_020(),
        wago_2604(10),
        keystone_3582(),
        keystone_3588(),
        stock("LED_SMD.pretty", "LED_0603_1608Metric"),
        stock("Resistor_SMD.pretty", "R_0402_1005Metric"),
        mh_pad(),
        stock("MountingHole.pretty", "MountingHole_4.3mm_M4"),
    ]
    for fp in fps:
        set_models(fp)
        pcbnew.FootprintSave(LIB, fp)
        print("saved", fp.GetFPID().GetLibItemName())


if __name__ == "__main__":
    main()
