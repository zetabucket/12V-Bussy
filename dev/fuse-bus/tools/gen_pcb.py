"""Generate dev/kicad/fuse_bus.kicad_pcb from layout.py + netlist.py.

Run gen_footprints.py first. Produces a placed, poured, DRC-checked board.
"""
import math
import os
import sys

import pcbnew

sys.path.insert(0, os.path.dirname(__file__))
import layout as L  # noqa: E402
import netlist as N  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
KDIR = os.path.normpath(os.path.join(HERE, "..", "kicad"))
LIB = os.path.join(KDIR, "FuseBus.pretty")
OUT = os.path.join(KDIR, "fuse_bus.kicad_pcb")

OX, OY = 50.0, 50.0          # board origin on the KiCad canvas
mm = pcbnew.FromMM
CU = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu]

ZONE_CLR = 0.6           # IPC-2221B B2 (external, uncoated) for 31-50 V: covers 24 V
                         # systems up to the 32 V fuse rating and suppressed load dump
GND_W = 0.5
RING_W = 1.0
SIG_W = 0.25
VERSION = "SNBussy v0.6"
ATM_FW = 1.9      # half-width of an ATM strip in the fan (keeps 0.6 mm square to the next fan)
ATM_LED_DX, ATM_LED_DY, ATM_R_DY = 1.45, 1.2, 3.7    # ATM LED / R centres from column, body edge
MAXI_LED_DX, MAXI_R_DX, MAXI_IND_DY = 0.45, 1.7, 1.92  # MAXI LED / R from strip edge, body edge
ATM_SW = 2.0      # half-width of a strip / bus finger passing between two staggered holders
SPOKE_W = {                     # thermal spoke width per footprint (mm)
    "XFCN_XF-507P-A_MAXI": 2.0,     # 40 A per clip, 2 pins
    "Kefa_KF207RB-10.16-4P": 1.5,   # 40 A per pole, 2 pins
    "Dorabo_DB252-5.0-10P": 1.0,    # 10 A per pole, 2 pins
}
VIA_D, VIA_DRILL = 0.65, 0.35     # stitching vias for the SMT fuse holder pads
# Thermal via grid in the +12 V bus: ties all four 2 oz layers together and carries heat
# through to a back-side heatsink (insulating pad). Tented both sides.
TV_D, TV_DRILL, TV_PITCH = 0.6, 0.3, 2.5
TV_EDGE = 0.45                    # via ring to the edge of the filled pour, every layer
TV_PAD_CLR = 0.6                  # via ring to any pad (no via-in-pad, no wicking)
TV_VIA_CLR = 0.9                  # centre to centre against existing vias
# Around J1 and the MAXI holders (the 200 A bus) a second grid sits at the centre of each
# 2.5 mm square: double the via density, but any straight cut across the bus still meets
# only one 0.3 mm hole per 2.5 mm, so the lateral bus copper is not reduced further.
TV_DENSE_R = 6.0                  # mm beyond the J1 / MAXI pad outline that gets the extra grid


def V(x, y):
    return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))


def my(y):
    return L.mirror_y(y)


class Builder:
    def __init__(self):
        self.b = pcbnew.CreateEmptyBoard()
        self.b.SetCopperLayerCount(L.CU_LAYERS)
        self.nets = {}
        self.fps = {}
        ds = self.b.GetDesignSettings()
        ds.SetBoardThickness(mm(1.6))
        nc = ds.m_NetSettings.m_DefaultNetClass
        nc.SetClearance(mm(0.3))
        nc.SetTrackWidth(mm(SIG_W))
        nc.SetViaDiameter(mm(0.6))
        nc.SetViaDrill(mm(0.3))
        ds.m_TrackMinWidth = mm(0.2)
        ds.m_MinClearance = mm(0.2)
        ds.m_HoleClearance = mm(0.25)
        ds.m_HoleToHoleMin = mm(0.25)
        ds.m_CopperEdgeClearance = mm(0.5)
        ds.m_MinThroughDrill = mm(0.3)

    # ------------------------------------------------------------ helpers
    def net(self, name):
        if name not in self.nets:
            n = pcbnew.NETINFO_ITEM(self.b, name)
            self.b.Add(n)
            self.nets[name] = n
        return self.nets[name]

    def place(self, comp, x, y, rot):
        lib, name = comp["footprint"].split(":")
        fp = pcbnew.FootprintLoad(LIB, name)
        fp.SetReference(comp["ref"])
        fp.SetValue(comp["value"])
        fp.SetPath(pcbnew.KIID_PATH(f"/{comp['uuid']}"))
        fp.SetFPID(pcbnew.LIB_ID("FuseBus", name))
        self.b.Add(fp)
        fp.SetOrientationDegrees(rot)
        fp.SetPosition(V(x, y))
        for p in fp.Pads():
            num = p.GetNumber()
            if num in comp["pins"]:
                p.SetNet(self.net(comp["pins"][num]))
            # Solid pour connections everywhere except the plain THT terminal and holder pins.
            # On 2 oz x 4 layers a solid PTH pad sinks so much heat that hand, wave or
            # selective soldering can't reach full barrel fill. Wide 4-spoke reliefs keep the
            # current path (4 spokes x 4 layers per pin) and let the joint wet properly.
            # J1 stays solid: its 300 A path needs all the copper (solder it with preheat).
            spoke = SPOKE_W.get(comp["footprint"].split(":")[1])
            if spoke and p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
                p.SetZoneConnection(pcbnew.ZONE_CONNECTION_THERMAL)
                p.SetThermalSpokeWidth(mm(spoke))
                p.SetThermalGap(mm(ZONE_CLR))
            else:
                p.SetZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
        if comp["ref"].startswith(("R", "D")):
            fp.Value().SetVisible(False)
        if not comp["ref"].startswith(("J", "H")):
            fp.Reference().SetLayer(pcbnew.F_Fab)
            fp.Reference().SetTextSize(pcbnew.VECTOR2I(mm(0.6), mm(0.6)))
            fp.Reference().SetTextThickness(mm(0.09))
        self.fps[comp["ref"]] = fp
        return fp

    def pad_pos(self, ref, num):
        for p in self.fps[ref].Pads():
            if p.GetNumber() == str(num):
                v = p.GetPosition()
                return pcbnew.ToMM(v.x) - OX, pcbnew.ToMM(v.y) - OY
        raise KeyError((ref, num))

    def track(self, pts, width, net, layer=pcbnew.F_Cu):
        for a, b in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(self.b)
            t.SetStart(V(*a))
            t.SetEnd(V(*b))
            t.SetWidth(mm(width))
            t.SetLayer(layer)
            t.SetNet(self.net(net))
            self.b.Add(t)

    def via(self, x, y, net, dia=VIA_D, drill=VIA_DRILL):
        v = pcbnew.PCB_VIA(self.b)
        v.SetPosition(V(x, y))
        v.SetWidth(mm(dia))
        v.SetDrill(mm(drill))
        v.SetNet(self.net(net))
        self.b.Add(v)

    def via_field(self, cx, cy, nx, ny, pitch, net):
        """nx x ny via grid centred on (cx, cy): carries SMT pad current to In1/In2/B.Cu."""
        for i in range(nx):
            for j in range(ny):
                self.via(cx + (i - (nx - 1) / 2) * pitch, cy + (j - (ny - 1) / 2) * pitch, net)

    def zone(self, pts, net, layers=CU, priority=1, name=""):
        z = pcbnew.ZONE(self.b)
        ls = pcbnew.LSET()
        for l in layers:
            ls.AddLayer(l)
        z.SetLayerSet(ls)
        z.SetNet(self.net(net))
        z.SetAssignedPriority(priority)
        z.SetLocalClearance(mm(ZONE_CLR))
        z.SetMinThickness(mm(0.25))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
        z.SetThermalReliefGap(mm(0.3))
        z.SetThermalReliefSpokeWidth(mm(0.4))
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        if name:
            z.SetZoneName(name)
        o = z.Outline()
        o.NewOutline()
        for x, y in pts:
            o.Append(mm(OX + x), mm(OY + y))
        self.b.Add(z)
        return z

    def keepout_circle(self, cx, cy, r, layers, tracks=True):
        z = pcbnew.ZONE(self.b)
        z.SetIsRuleArea(True)
        z.SetDoNotAllowCopperPour(True)
        z.SetDoNotAllowTracks(tracks)
        z.SetDoNotAllowVias(True)
        z.SetDoNotAllowPads(False)
        z.SetDoNotAllowFootprints(False)
        ls = pcbnew.LSET()
        for l in layers:
            ls.AddLayer(l)
        z.SetLayerSet(ls)
        o = z.Outline()
        o.NewOutline()
        for k in range(32):
            a = 2 * math.pi * k / 32
            o.Append(mm(OX + cx + r * math.cos(a)), mm(OY + cy + r * math.sin(a)))
        self.b.Add(z)

    def silk(self, x, y, s, size=0.8, layer=pcbnew.F_SilkS, rot=0, mirror=False):
        t = pcbnew.PCB_TEXT(self.b)
        t.SetText(s)
        t.SetLayer(layer)
        t.SetPosition(V(x, y))
        t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
        t.SetTextThickness(mm(max(0.12, size * 0.15)))
        t.SetTextAngleDegrees(rot)
        t.SetMirrored(mirror)
        self.b.Add(t)

    def silk_line(self, a, b, w=0.2, layer=pcbnew.F_SilkS):
        sh = pcbnew.PCB_SHAPE(self.b, pcbnew.SHAPE_T_SEGMENT)
        sh.SetStart(V(*a))
        sh.SetEnd(V(*b))
        sh.SetLayer(layer)
        sh.SetWidth(mm(w))
        self.b.Add(sh)

    def gnd_symbol(self, x, y, d=1):
        """Earth/ground symbol: stem from (x, y), bars stepping away in direction d (+1 = +y)."""
        self.silk_line((x, y), (x, y + d * 1.4))
        for k, hw in enumerate((1.5, 1.0, 0.5)):
            yy = y + d * (1.4 + 0.7 * k)
            self.silk_line((x - hw, yy), (x + hw, yy))

    def edge(self):
        m = L.MARGIN
        x0, y0, w, h = -m, -m, L.BOARD_W + m, L.BOARD_H + m
        for a, b in (((x0, y0), (w, y0)), ((w, y0), (w, h)), ((w, h), (x0, h)), ((x0, h), (x0, y0))):
            s = pcbnew.PCB_SHAPE(self.b, pcbnew.SHAPE_T_SEGMENT)
            s.SetStart(V(*a))
            s.SetEnd(V(*b))
            s.SetLayer(pcbnew.Edge_Cuts)
            s.SetWidth(mm(0.1))
            self.b.Add(s)


def add_logo(B, cx, cy, size, layer=pcbnew.B_SilkS, mirror=True):
    """Sad-fumo line art (tools/fumo_art.py) as filled silkscreen polygons, size mm square."""
    import cv2
    import fumo_art
    img = fumo_art.draw(8.0)
    _, img = cv2.threshold(img, 127, 255, cv2.THRESH_BINARY)
    k = size / img.shape[0]
    cs, hier = cv2.findContours(img, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    hier = hier[0]

    def pts(c):
        c = cv2.approxPolyDP(c, 1.5, True)[:, 0, :]
        out = []
        for px, py in c:
            x = (px * k - size / 2)
            out.append((float(cx - x if mirror else cx + x), float(cy + py * k - size / 2)))
        return out

    for i, c in enumerate(cs):
        if hier[i][3] != -1 or cv2.contourArea(c) < 20:
            continue
        def poly(c):
            p = pcbnew.SHAPE_POLY_SET()
            p.NewOutline()
            for x, y in pts(c):
                p.Append(mm(OX + x), mm(OY + y))
            return p
        ps = poly(c)
        j = hier[i][2]
        while j != -1:
            if cv2.contourArea(cs[j]) > 20:
                ps.BooleanSubtract(poly(cs[j]), pcbnew.SHAPE_POLY_SET.PM_STRICTLY_SIMPLE)
            j = hier[j][0]
        ps.Fracture(pcbnew.SHAPE_POLY_SET.PM_STRICTLY_SIMPLE)
        sh = pcbnew.PCB_SHAPE(B.b, pcbnew.SHAPE_T_POLY)
        sh.SetPolyShape(ps)
        sh.SetFilled(True)
        sh.SetWidth(0)
        sh.SetLayer(layer)
        B.b.Add(sh)


def mirror_pts(pts):
    return [(x, my(y)) for x, y in reversed(pts)]


def build():
    B = Builder()
    comps = {c["ref"]: c for c in N.components()}
    B.edge()

    # ---------------------------------------------------------- terminals
    B.place(comps["J1"], L.INPUT_X, L.Y_C, 90)
    B.place(comps["J2"], L.MAXI_POLE_X[0] - L.KF_MID, L.MAXI_FRONT_Y, 0)
    B.place(comps["J3"], L.MAXI_POLE_X[3] + L.KF_MID, my(L.MAXI_FRONT_Y), 180)
    B.place(comps["J4"], L.ATM_COL_X[0], L.ATM_FRONT_Y, 0)
    B.place(comps["J5"], L.ATM_COL_X[9], my(L.ATM_FRONT_Y), 180)

    # ------------------------------------------------------ mounting holes
    hi = L.HOLE_C
    for ref, (x, y) in zip(("H1", "H2", "H3", "H4"),
                           ((hi, hi), (L.BOARD_W - hi, hi), (L.BOARD_W - hi, L.BOARD_H - hi), (hi, L.BOARD_H - hi))):
        B.place(comps[ref], x, y, 0)
        down = y < L.BOARD_H / 2                       # symbol on the board side of the hole
        B.gnd_symbol(x, y + (4.4 if down else -4.4), 1 if down else -1)
    # H1-H4 carry only the LED return current: say so next to H1, running down the left edge
    B.silk(L.HOLE_C + 1.0, L.HOLE_C + 20.0, "GROUND FOR LED CIRCUIT ONLY", size=0.9, rot=90)
    B.place(comps["H5"], *L.CENTER_HOLE, 0)
    B.keepout_circle(*L.CENTER_HOLE, L.H5_KEEP_R, [pcbnew.F_Cu, pcbnew.B_Cu])
    B.keepout_circle(*L.CENTER_HOLE, L.H5_KEEP_IN, [pcbnew.In1_Cu, pcbnew.In2_Cu])
    # heatsink clamp screws on the left/right edges: +12 V pour pulled back like H5. The GND
    # ring may pass under the washer (screw and heatsink are chassis GND), so tracks are allowed.
    for ref, pos in (("H6", L.EDGE_HOLE_L), ("H7", L.EDGE_HOLE_R)):
        B.place(comps[ref], *pos, 0)
        B.keepout_circle(*pos, L.H5_KEEP_R, [pcbnew.F_Cu, pcbnew.B_Cu], tracks=False)
        B.keepout_circle(*pos, L.H5_KEEP_IN, [pcbnew.In1_Cu, pcbnew.In2_Cu], tracks=False)

    # top cover plastite clearance holes: copper pulled back on every layer (screw is chassis GND)
    for k, pos in enumerate(L.COVER_HOLES, start=8):
        B.place(comps[f"H{k}"], *pos, 0)
        B.keepout_circle(*pos, L.COVER_HOLE_KEEP, [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu])

    # ------------------------------------------------------------ channels
    ring_x = []                  # (top, x) where each LED GND path meets the ring
    gnd_top = []  # (x,) of LED cathode drops, not needed for routing but kept for silk
    for n, (ch, kind, half, idx, tref, pole) in enumerate(N.CHANNELS, start=1):
        top = half == "top"
        f = comps[f"F{n}"]
        if kind == "MAXI":
            hx = L.MAXI_X[idx]
            px = L.MAXI_POLE_X[idx]
            mc = L.MAXI_C if top else my(L.MAXI_C)
            B.place(f, hx, mc, 90 if top else 270)
            # through-hole pins tie all four copper layers: no via fields needed
            led_y, gnd_y = L.MAXI_LED_Y, L.MAXI_GND_Y
            yf = L.MAXI_BODY_Y - 1.0                   # funnel start, just inside the terminal body
            frac = (led_y - yf) / (L.MAXI_HOLDER_TOP - yf)
            cc = px + frac * (hx - px)                 # strip centre line at the LED row
            # output zone
            hw = L.KF_PITCH / 2 - 0.55
            # LED + R hug the strip's left edge (cathode just inside it, next to the GND gap)
            # so the notch is a bite at the edge, not a cut through the middle of the copper
            el = cc - (hw + frac * ((L.MAXI_PITCH / 2 - 0.6) - hw))
            xc = el + 2.0
            pl, pr = px - hw, min(px + hw, L.GND_X_MID - 0.6)
            hl, hr = hx - (L.MAXI_PITCH / 2 - 0.6), hx + (L.MAXI_PITCH / 2 - 0.6)
            zb = L.MAXI_C - 0.6
            # no copper under the wire-entry half of the terminal: current enters at the pins
            y0 = L.MAXI_FRONT_Y - L.KF_PAD / 2 - 1.0
            zp = [(pl, y0), (pr, y0), (pr, yf), (hr, L.MAXI_HOLDER_TOP), (hr, zb),
                  (hl, zb), (hl, L.MAXI_HOLDER_TOP), (pl, yf)]
            # LED GND path: up the gap on this channel's left, between this pole's pads and
            # the previous pole's (M1: outside its pour, past H1/H4), out to the GND ring.
            if idx == 0:
                gx_led = (pl + frac * (hl - pl)) - 1.0
                gx_t = gx_led
            else:
                ppx, phx = L.MAXI_POLE_X[idx - 1], L.MAXI_X[idx - 1]
                gx_led = (cc + ppx + frac * (phx - ppx)) / 2
                gx_t = (px + ppx) / 2
            gpath = [(gx_led, led_y), (gx_t, yf), (gx_t, L.RING_OUT)]
        else:
            c = L.ATM_COL_X[idx]                       # terminal pole column (5 mm pitch)
            h = L.ATM_HOLD_X[idx]                      # holder column (wider pitch)
            outer = idx % 2 == 0
            bus_y = L.OUTER_BUS_Y if outer else L.INNER_BUS_Y
            out_y = L.OUTER_OUT_Y if outer else L.INNER_OUT_Y
            hc = (bus_y + out_y) / 2
            if top:
                B.place(f, h, hc, 90)
                B.via_field(h, out_y, 3, 3, 1.0, N.out_net(ch))
                B.via_field(h, bus_y, 3, 3, 1.0, N.BUS)
            else:
                B.place(f, h, my(hc), 270)
                B.via_field(h, my(out_y), 3, 3, 1.0, N.out_net(ch))
                B.via_field(h, my(bus_y), 3, 3, 1.0, N.BUS)
            led_y, gnd_y = L.ATM_LED_Y, L.ATM_GND_Y
            xc = c
            gpath = None                               # built after the LED is placed
            f0, f1 = L.ATM_FAN_Y0, L.OUTER_TOP         # fan from the terminal column to the holder
            fan = [(c + ATM_FW, f0), (h + ATM_FW, f1)]
            fanl = [(h - ATM_FW, f1), (c - ATM_FW, f0)]
            if outer:
                zp = ([(c - 2.0, 0.5), (c + 2.0, 0.5), (c + 2.0, f0)] + fan +
                      [(h + 2.9, f1), (h + 2.9, out_y + 2.2), (h - 2.9, out_y + 2.2), (h - 2.9, f1)] +
                      fanl + [(c - 2.0, f0)])
            else:
                yw = out_y - 1.9
                zp = ([(c - 2.0, 0.5), (c + 2.0, 0.5), (c + 2.0, f0)] + fan +
                      [(h + ATM_SW, f1), (h + ATM_SW, yw), (h + 2.9, yw), (h + 2.9, out_y + 2.2),
                       (h - 2.9, out_y + 2.2), (h - 2.9, yw), (h - ATM_SW, yw), (h - ATM_SW, f1)] +
                      fanl + [(c - 2.0, f0)])
        if not top:
            zp = mirror_pts(zp)
            led_y, gnd_y = my(led_y), my(gnd_y)
            gpath = gpath and [(x, my(y)) for x, y in gpath]
        B.zone(zp, N.out_net(ch), priority=2, name=f"OUT_{ch}")

        # indicator: LED (cathode left, towards the GND gap) then R (pad1 = output, right)
        r = comps[f"R{n}"]
        d = comps[f"D{n}"]
        if kind == "MAXI":
            # MAXI: the 3.35 mm between the terminal and holder courtyards is too short to
            # stand LED + R in line, so both stand upright side by side at the strip's left
            # edge (cathode and R pad 2 knocked out; R pad 1 is the output and stays in the pour)
            yc = L.MAXI_BODY_Y + MAXI_IND_DY
            for comp, x in ((d, el + MAXI_LED_DX), (r, el + MAXI_R_DX)):
                # LED pad 1 (cathode) and R pad 1 (output) towards the terminal
                B.place(comp, x, yc if top else my(yc), 90)
                if (B.pad_pos(comp["ref"], 1)[1] < (yc if top else my(yc))) != top:
                    B.fps[comp["ref"]].SetOrientationDegrees(270)
                B.fps[comp["ref"]].Reference().SetVisible(False)
        else:
            # ATM: LED and R stand in line with the strip along its right edge (cathode
            # towards the terminal), so the pour notch is a 1.5 mm bite at the edge and the
            # rest of the 4 mm strip runs past on F.Cu. R pad 1 (output) lands in the fan.
            def ly(y):
                return y if top else my(y)
            sx = c + ATM_LED_DX
            yd, yr = L.ATM_BODY_Y + ATM_LED_DY, L.ATM_BODY_Y + ATM_R_DY
            for comp, y, want_up in ((d, yd, True), (r, yr, False)):
                # LED pad 1 (cathode) towards the terminal, R pad 1 (output) away from it
                B.place(comp, sx, ly(y), 90)
                up = (B.pad_pos(comp["ref"], 1)[1] < ly(y)) == top
                if up != want_up:
                    B.fps[comp["ref"]].SetOrientationDegrees(270)
                # no room for refdes silk beside a 5 mm column (the CPL carries the refs)
                B.fps[comp["ref"]].Reference().SetVisible(False)
        B.track([B.pad_pos(r["ref"], 2), B.pad_pos(d["ref"], 2)], SIG_W, N.led_net(ch))
        kx, ky = B.pad_pos(d["ref"], 1)
        if kind == "MAXI":
            gpath = [(gpath[0][0], ky)] + gpath[1:]
        if gpath is None:
            # ATM: 5 mm pitch leaves no room beside the LED row, so step towards the
            # terminal first, then into the gap between this column's pads and the last's.
            gx = c + L.DB_PITCH / 2                # gap on this column's right
            ring = L.RING_OUT if top else my(L.RING_OUT)
            gpath = [(gx, ky), (gx, ring)]
        B.track([(kx, ky)] + gpath, SIG_W, N.GND)
        ring_x.append((top, gpath[-1][0]))
        num_y = (L.MAXI_NUM_Y if kind == "MAXI" else L.ATM_NUM_Y)
        B.silk(px + 1.5 if kind == "MAXI" else c - 0.7, num_y if top else my(num_y), ch, size=1.2)

    # ------------------------------------------------------------- GND net
    # Perimeter ring in the outboard strip joins H1-H4; each LED band's GND collector runs
    # out sideways to the ring (MAXI bands to the left edge, ATM bands to the right edge),
    # so no GND track crosses the +12 V bus or the input terminal.
    r0, r1 = L.RING_OUT, L.BOARD_H - L.RING_OUT
    xl, xr_ = L.GND_X_LEFT, L.GND_X_RIGHT
    for top, yr in ((True, r0), (False, r1)):        # split at every junction (no T mid-segment)
        xs = sorted({xl, xr_} | {x for t, x in ring_x if t == top})
        for a_, b_ in zip(xs, xs[1:]):
            B.track([(a_, yr), (b_, yr)], RING_W, N.GND)
    B.track([(xl, r0), (xl, r1)], RING_W, N.GND)
    B.track([(xr_, r0), (xr_, r1)], RING_W, N.GND)

    # ------------------------------------------------------------- +12V bus
    xa = L.MAXI_TERM_R + 0.1          # MAXI / ATM seam
    xr = L.ATM_HOLD_X[-1] + 3.6
    bus_top = L.INNER_OUT_Y + 7.4     # ATM bus pour starts below the inner holders' output pads
    yb = L.MAXI_C + 0.6
    # bus starts just outboard of the first MAXI holder's pins (nothing flows further left)
    xm = L.MAXI_X[0] - L.XF507_PAD / 2 - 1.0
    B.zone([(xm, yb), (xa, yb), (xa, my(yb)), (xm, my(yb))], N.BUS, priority=1, name="BUS_MAXI")
    B.zone([(xa - 1.0, bus_top), (xr, bus_top), (xr, my(bus_top)), (xa - 1.0, my(bus_top))], N.BUS, priority=1, name="BUS_ATM")
    # input J1 (right edge) lands inside BUS_ATM; widen the pour out to the board edge under it
    yi = L.Y_C - 12.0
    xi = L.INPUT_X + L.INPUT_HALF_X + 1.0     # pour ends just past J1's outboard pads
    B.zone([(xr - 1.0, yi), (xi, yi), (xi, my(yi)), (xr - 1.0, my(yi))],
           N.BUS, priority=1, name="BUS_IN")
    for idx in range(0, 10, 2):       # fingers to the outer ATM holders
        c = L.ATM_HOLD_X[idx]
        y = L.OUTER_BUS_Y
        fz = [(c - 2.9, y - 1.9), (c + 2.9, y - 1.9), (c + 2.9, y + 2.0), (c + ATM_SW, y + 2.0),
              (c + ATM_SW, bus_top + 0.5), (c - ATM_SW, bus_top + 0.5), (c - ATM_SW, y + 2.0),
              (c - 2.9, y + 2.0)]
        B.zone(fz, N.BUS, priority=1, name=f"BUS_FINGER_T{idx}")
        B.zone(mirror_pts(fz), N.BUS, priority=1, name=f"BUS_FINGER_B{idx}")

    # ------------------------------------------------------------ silkscreen
    ytop = L.Y_C - max(L.TM_W / 2, L.INPUT_HALF_Y) - 0.3   # top of J1's silk outline
    # the three J1 lines sit between the bottom of the inner ATM holders (and the fuse heads
    # standing on them) and J1's outline: keep the top line 0.7 mm clear of the holders
    B.silk(L.INPUT_X, ytop - 4.15, "+12-24V IN  M8", size=1.0)
    B.silk(L.INPUT_X, ytop - 2.6, "100A NOM / 200A HEATSINK", size=0.9)
    B.silk(L.INPUT_X, ytop - 1.05, "MAX TORQUE 3.0 Nm", size=0.9)
    # outboard output numbers, readable from the wire side of each terminal
    for (ch, kind, half, idx, tref, pole) in N.CHANNELS:
        x = L.MAXI_POLE_X[idx] if kind == "MAXI" else L.ATM_COL_X[idx]
        y = L.NUM_OUT if half == "top" else my(L.NUM_OUT)
        B.silk(x, y, ch, size=2.0 if kind == "MAXI" else 1.6)
    B.silk(L.BOARD_W - L.NUM_OUT, L.Y_C + 14.0, "+12-24V", size=1.6, rot=90)   # clear of H7
    # info block, version and logo on the TOP side, in the column between H5's screw-head
    # keep-out and J1 (the back stays plain for the heatsink pad)
    x0 = L.CENTER_HOLE[0] + L.H5_KEEP_R + 0.5
    x1 = L.INPUT_BODY_X - 0.8
    cx = (x0 + x1) / 2
    y = L.INNER_BOT - 0.4          # first line clears the inner ATM holders by about 1 mm
    for txt, sz in (("FUSE-BUS 28CH", 1.0),
                    ("12-24V DC", 1.0),
                    ("8x MAXI <=40A", 0.9),
                    ("20x ATM <=10A", 0.9),
                    ("100A NOMINAL", 0.9),
                    ("200A HEATSINKED", 0.9),
                    ("4L 2oz ALL LAYERS", 0.85),
                    ("LED ON = FUSE OK", 0.85),
                    ("H1-H4 = GND", 0.85)):
        y += sz + 0.9
        B.silk(cx, y, txt, size=sz, layer=pcbnew.F_SilkS)
    add_logo(B, cx, y + 8.0, 12.0, layer=pcbnew.F_SilkS, mirror=False)
    B.silk(cx, y + 15.6, VERSION, size=1.4, layer=pcbnew.F_SilkS)
    ybot = L.Y_C + max(L.TM_W / 2, L.INPUT_HALF_Y) + 0.3     # bottom of J1's silk outline
    B.silk(L.INPUT_X, ybot + 1.3, "github.com/zetabucket/LVDC-BUS", size=0.8, layer=pcbnew.F_SilkS)
    return B


def main():
    B = build()
    pcbnew.SaveBoard(OUT, B.b)
    # the filler needs a board loaded from disk (fresh boards lack connectivity data)
    b = pcbnew.LoadBoard(OUT)
    b.BuildConnectivity()
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    n = thermal_vias(b)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    # drill/place origin at the board's bottom-left corner: gerbers and the CPL then share
    # positive, board-relative coordinates (what JLCPCB's placement import expects)
    b.GetDesignSettings().SetAuxOrigin(pcbnew.VECTOR2I(mm(OX - L.MARGIN), mm(OY + L.BOARD_H + L.MARGIN)))
    pcbnew.SaveBoard(OUT, b)
    print("saved", OUT, "| thermal vias:", n)
    print("board", L.OUTER_W, "x", L.OUTER_H)
    rpt = os.path.join(KDIR, "drc_report.txt")
    pcbnew.WriteDRCReport(b, rpt, pcbnew.EDA_UNITS_MILLIMETRES, True)
    print("drc ->", rpt)
    add_stackup(OUT)


def thermal_vias(b):
    """Grid of tented vias wherever the +12 V pour is solid on all four layers."""
    import math
    net = b.FindNet(N.BUS)
    zones = [z for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname() == N.BUS]
    rules = [z for z in b.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowVias()]
    pads = [p for fp in b.GetFootprints() for p in fp.Pads()]
    holes = [(fp.GetPosition(), fp) for fp in b.GetFootprints()]
    old = [v.GetPosition() for v in b.GetTracks() if v.GetClass() == "PCB_VIA"]
    r = TV_D / 2 + TV_EDGE
    ring = [(r * math.cos(k * math.pi / 6), r * math.sin(k * math.pi / 6)) for k in range(12)] + [(0, 0)]

    def solid(x, y):
        for layer in CU:
            polys = [z.GetFilledPolysList(layer) for z in zones if z.IsOnLayer(layer)]
            for dx, dy in ring:
                pt = pcbnew.VECTOR2I(mm(OX + x + dx), mm(OY + y + dy))
                if not any(p.Contains(pt) for p in polys):
                    return False
        return True

    def clear(x, y):
        pt = pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))
        for z in rules:
            if z.Outline().Contains(pt):
                return False
        for p in pads:
            bb = p.GetBoundingBox()
            bb.Inflate(mm(TV_PAD_CLR + TV_D / 2))
            if bb.Contains(pt):
                return False
        for q in old:
            if math.hypot((q.x - pt.x) / 1e6, (q.y - pt.y) / 1e6) < TV_VIA_CLR:
                return False
        return True

    hot = [fp for fp in b.GetFootprints()
           if fp.GetReference() == "J1" or "XF-507P" in str(fp.GetFPID().GetLibItemName())]
    boxes = []
    for fp in hot:
        bb = fp.GetBoundingBox(False, False)
        bb.Inflate(mm(TV_DENSE_R))
        boxes.append(bb)

    def dense(x, y):
        pt = pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))
        return any(bb.Contains(pt) for bb in boxes)

    n = 0
    nx, ny = int(L.BOARD_W / TV_PITCH), int(L.BOARD_H / TV_PITCH)
    x0 = (L.BOARD_W - (nx - 1) * TV_PITCH) / 2
    y0 = (L.BOARD_H - (ny - 1) * TV_PITCH) / 2
    h = TV_PITCH / 2
    pts = [(x0 + i * TV_PITCH, y0 + j * TV_PITCH, False) for i in range(nx) for j in range(ny)]
    pts += [(x0 + h + i * TV_PITCH, y0 + h + j * TV_PITCH, True)
            for i in range(nx - 1) for j in range(ny - 1)]
    for x, y, extra in pts:
        if extra and not dense(x, y):
            continue
        if clear(x, y) and solid(x, y):
            v = pcbnew.PCB_VIA(b)
            v.SetPosition(pcbnew.VECTOR2I(mm(OX + x), mm(OY + y)))
            v.SetWidth(mm(TV_D))
            v.SetDrill(mm(TV_DRILL))
            v.SetNet(net)
            b.Add(v)
            n += 1
    return n


STACKUP = """    (stackup
      (layer "F.SilkS" (type "Top Silk Screen"))
      (layer "F.Paste" (type "Top Solder Paste"))
      (layer "F.Mask" (type "Top Solder Mask") (thickness 0.01))
      (layer "F.Cu" (type "copper") (thickness 0.07))
      (layer "dielectric 1" (type "prepreg") (thickness 0.2) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
      (layer "In1.Cu" (type "copper") (thickness 0.07))
      (layer "dielectric 2" (type "core") (thickness 0.88) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
      (layer "In2.Cu" (type "copper") (thickness 0.07))
      (layer "dielectric 3" (type "prepreg") (thickness 0.2) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
      (layer "B.Cu" (type "copper") (thickness 0.07))
      (layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01))
      (layer "B.Paste" (type "Bottom Solder Paste"))
      (layer "B.SilkS" (type "Bottom Silk Screen"))
      (copper_finish "ENIG")
      (dielectric_constraints no)
    )
"""


def add_stackup(path):
    """4 layers, 2 oz (70 um) copper on every layer, 1.6 mm, ENIG."""
    s = open(path).read()
    if "(stackup" not in s:
        s = s.replace("  (setup\n", "  (setup\n" + STACKUP, 1)
        open(path, "w").write(s)


if __name__ == "__main__":
    main()
