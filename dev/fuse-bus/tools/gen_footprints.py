"""Build the project footprint library dev/kicad/FuseBus.pretty.

Terminal footprints are drawn from the Kefa / Dorabo LCSC datasheets and the XFCN TM86260206-2000 drawing (see README.md).
The XFCN XF-507P-A MAXI holder is drawn from the XFCN drawing; the SMT XFCN
XF-508PVS-B-B-R mini holder from its XFCN mounting detail. LED, resistor and mounting-hole footprints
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


def kf207(poles, variant):
    """Kefa KF207R{A,B}-10.16. Origin: pole 1 first pin, FRONT row at y = 0, +y towards the
    back face. Poles alternate rows: RA starts in the back row, RB in the front row."""
    name = f"Kefa_KF207R{variant}-10.16-{poles}P"
    fp = new_fp(name, f"Kefa KF207R{variant}-10.16-{poles}P lever terminal block, 10.16 mm pitch, "
                f"16 mm2, UL 58 A / IEC 67 A per pole, 2 pins per pole, poles in alternating rows. "
                f"Drill {L.KF_DRILL} mm. Datasheet lcsc.com C2975087 / C2975094")
    for p in range(poles):
        back = (p % 2 == 0) == (variant == "A")
        y = L.KF_ROW if back else 0.0
        for k in range(2):
            tht_pad(fp, p + 1, p * L.KF_PITCH + k * L.KF_PAIR, y, L.KF_DRILL, L.KF_PAD)
    x0 = -L.KF_LEFT
    x1 = (poles - 1) * L.KF_PITCH + L.KF_PAIR + L.KF_RIGHT
    body(fp, x0, -L.KF_ENTRY, x1, L.KF_ROW + L.KF_BACK, -L.KF_ENTRY)
    fp.Reference().SetPos0(V((x0 + x1) / 2, 4.5))
    fp.Value().SetPos0(V((x0 + x1) / 2, 7.0))
    fp.Value().SetLayer(pcbnew.F_Fab)
    return fp


def oval_pad(fp, num, x, y, drill, size):
    p = pcbnew.PAD(fp)
    p.SetNumber(str(num))
    p.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
    p.SetShape(pcbnew.PAD_SHAPE_OVAL)
    p.SetSize(V(*size))
    p.SetDrillShape(pcbnew.PAD_DRILL_SHAPE_OBLONG)
    p.SetDrillSize(V(*drill))
    p.SetLayerSet(pcbnew.PAD.PTHMask())
    p.SetPos0(V(x, y))
    p.SetPosition(V(x, y))
    p.SetZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
    fp.Add(p)


def tm8626():
    """XFCN TM86260206-2000 M8 PCB solder terminal (LCSC C45384762). Origin at the stud
    centre. Two legs at x = +/-11.5, each with 3 tabs at 7.63 mm pitch in plated slots.
    Pads: 1 = left leg, 2 = right leg, both +12V (fits the two-pin schematic symbol)."""
    name = "XFCN_TM86260206-2000_M8"
    fp = new_fp(name, "XFCN TM86260206-2000 M8 PCB solder power terminal, 300 A, 6 tabs "
                f"4.75 x 3.0 mm in {L.TM_SLOT[0]} x {L.TM_SLOT[1]} mm plated slots, rows {L.TM_ROW} mm "
                "apart, 7.63 mm pitch. Datasheet lcsc.com C45384762")
    for num, x in ((1, -L.TM_ROW / 2), (2, L.TM_ROW / 2)):
        for k in (-1, 0, 1):
            oval_pad(fp, num, x, k * L.TM_PITCH, L.TM_SLOT, L.TM_PAD)
    w, d = L.TM_W / 2, L.TM_D / 2
    rect(fp, pcbnew.F_Fab, -w, -d, w, d, 0.1)
    pw = max(w, L.TM_ROW / 2 + L.TM_PAD[0] / 2)       # pads stick out past the strap
    pd = max(d, L.TM_PITCH + L.TM_PAD[1] / 2)
    rect(fp, pcbnew.F_CrtYd, -pw - 0.25, -pd - 0.25, pw + 0.25, pd + 0.25, 0.05)
    rect(fp, pcbnew.F_SilkS, -pw - 0.3, -pd - 0.3, pw + 0.3, pd + 0.3, 0.15)
    c = pcbnew.FP_SHAPE(fp, pcbnew.SHAPE_T_CIRCLE)
    c.SetCenter0(V(0, 0))
    c.SetEnd0(V(4.0, 0))
    c.SetLayer(pcbnew.F_Fab)
    c.SetWidth(mm(0.1))
    fp.Add(c)
    fp.Reference().SetPos0(V(0, -1.5))
    fp.Reference().SetLayer(pcbnew.F_Fab)
    fp.Value().SetPos0(V(0, 1.5))
    fp.Value().SetLayer(pcbnew.F_Fab)
    return fp


def db252(poles=10):
    """Dorabo DB252-5.0. Origin: pole 1 front-row pin, +y towards the back face."""
    name = f"Dorabo_DB252-5.0-{poles}P"
    fp = new_fp(name, f"Dorabo DB252-5.0-{poles}P lever terminal block, 5 mm pitch, 45 deg entry, "
                f"1.5 mm2, UL 10 A / IEC 17.5 A. Drill {L.DB_DRILL} mm. Datasheet lcsc.com C5454557")
    for p in range(poles):
        x = p * L.DB_PITCH
        tht_pad(fp, p + 1, x, 0.0, L.DB_DRILL, L.DB_PAD)
        tht_pad(fp, p + 1, x, L.DB_ROW, L.DB_DRILL, L.DB_PAD)
    x0 = -L.DB_LEFT
    x1 = (poles - 1) * L.DB_PITCH + L.DB_RIGHT
    body(fp, x0, -L.DB_ENTRY, x1, L.DB_ROW + L.DB_BACK, -L.DB_ENTRY)
    fp.Reference().SetPos0(V((x0 + x1) / 2, 3.0))
    fp.Value().SetPos0(V((x0 + x1) / 2, 4.6))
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


def xf507p_a():
    """XFCN XF-507P-A through-hole MAXI holder. Origin = holder centre, blade axis = x.
    Pad 1 (line) = the two pins at -x, pad 2 (load) = the two pins at +x."""
    fp = new_fp("XFCN_XF-507P-A_MAXI",
                "XFCN XF-507P-A through-hole MAXI blade fuse holder, 50 A (maker rating), LCSC C5249802. "
                f"Four {L.XF507_DRILL} mm holes 7.3 / 13.7 / 7.3 per XFCN drawing rev A1. "
                "Pad 1 = line, pad 2 = load.", ref="F")
    for num, sx in ((1, -1), (2, 1)):
        for px in (L.XF507_PIN_IN, L.XF507_PIN_OUT):
            tht_pad(fp, num, sx * px, 0, L.XF507_DRILL, L.XF507_PAD)
    bl, bw = L.XF507_L / 2, L.XF507_W / 2
    rect(fp, pcbnew.F_Fab, -bl, -bw, bl, bw, 0.1)
    hw = L.K3555_FUSE_W / 2               # MAXI fuse body above the holder
    rect(fp, pcbnew.F_Fab, -14.6, -hw + 0.15, 14.6, hw - 0.15, 0.1)
    # silk: load end of the base only (sides run between pads; the line ends of the top and
    # bottom holders sit 0.3 mm apart at the bus centre line)
    for sx in (1,):
        s_ = pcbnew.FP_SHAPE(fp, pcbnew.SHAPE_T_SEGMENT)
        s_.SetStart0(V(sx * (bl + 0.15), -bw - 0.15))
        s_.SetEnd0(V(sx * (bl + 0.15), bw + 0.15))
        s_.SetLayer(pcbnew.F_SilkS)
        s_.SetWidth(mm(0.12))
        fp.Add(s_)
    rect(fp, pcbnew.F_CrtYd, -bl - 0.1, -hw - 0.2, bl + 0.1, hw + 0.2, 0.05)
    fp.Reference().SetPos0(V(0, 0))
    fp.Reference().SetLayer(pcbnew.F_Fab)
    fp.Value().SetPos0(V(0, 1.2))
    fp.Value().SetLayer(pcbnew.F_Fab)
    return fp


def xf508pvs():
    """SMT mini (ATM) holder. Origin = holder centre, blade axis = x. Pad 1 (line) at -x."""
    fp = smt_holder("XFCN_XF-508PVS-B-B-R_ATM",
                    "XFCN XF-508PVS-B-B-R SMT vertical-entry mini (ATM) blade fuse holder, 30 A (maker rating), LCSC C42419935. "
                    "Drawing rev A1 2024-07-19: two 2.0 x 3.0 mm pads per blade. Pad 1 = line, pad 2 = load.", 0)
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
    """M3 plated hole with a 7.6 mm ring (washer/standoff contact for the GND path)."""
    fp = stock("MountingHole.pretty", "MountingHole_3.2mm_M3_Pad", "MountingHole_3.2mm_M3_Pad7.6")
    for p in fp.Pads():
        p.SetSize(V(7.6, 7.6))
    fp.Reference().SetLayer(pcbnew.F_Fab)       # no room for silk text beside the ring
    return fp


def mh_cover():
    """3.5 mm NPTH clearance hole for the top cover's M3 plastite (screw comes up from the plate)."""
    fp = stock("MountingHole.pretty", "MountingHole_3.2mm_M3", "MountingHole_3.5mm_NPTH_Cover")
    for p in fp.Pads():
        p.SetDrillSize(V(3.5, 3.5))
        p.SetSize(V(3.5, 3.5))
    fp.Reference().SetLayer(pcbnew.F_Fab)
    return fp


MODELS = {
    "XFCN_TM86260206-2000_M8": ["XFCN_TM86260206-2000_M8.step"],
    "Kefa_KF207RB-10.16-4P": ["Kefa_KF207RB-10.16-4P.step"],
    "Dorabo_DB252-5.0-10P": ["Dorabo_DB252-5.0-10P.step"],
    "XFCN_XF-507P-A_MAXI": ["XFCN_XF-507P-A_MAXI.step"],
    "XFCN_XF-508PVS-B-B-R_ATM": ["XFCN_XF-508PVS-B-B-R_ATM.step"],
    "LED_0402_1005Metric": ["LED_0402_1005Metric.step"],
    "R_0603_1608Metric": ["R_0603_1608Metric.step"],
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
        tm8626(),
        kf207(4, "B"),
        db252(10),
        xf507p_a(),
        xf508pvs(),
        stock("LED_SMD.pretty", "LED_0402_1005Metric"),
        stock("Resistor_SMD.pretty", "R_0603_1608Metric"),
        mh_pad(),
        stock("MountingHole.pretty", "MountingHole_3.2mm_M3"),
        mh_cover(),
    ]
    for fp in fps:
        set_models(fp)
        pcbnew.FootprintSave(LIB, fp)
        print("saved", fp.GetFPID().GetLibItemName())


if __name__ == "__main__":
    main()
