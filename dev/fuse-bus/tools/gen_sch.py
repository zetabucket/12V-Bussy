"""Generate dev/kicad/fuse_bus.kicad_sch (KiCad 7 format) from netlist.py.

Every connection is made with net labels / power symbols placed exactly on
pin ends, so the drawing stays readable and the netlist is guaranteed to match
gen_pcb.py. Symbol UUIDs match the PCB footprint paths, so "Update PCB from
Schematic" lines up 1:1.
"""
import math
import os
import re
import sys
import uuid

sys.path.insert(0, os.path.dirname(__file__))
import netlist as N  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "kicad", "fuse_bus.kicad_sch"))
SYMDIR = "/usr/share/kicad/symbols"

LIBS = {
    "Device:R": ("Device", "R"), "Device:LED": ("Device", "LED"), "Device:Fuse": ("Device", "Fuse"),
    "Connector_Generic:Conn_01x02": ("Connector_Generic", "Conn_01x02"),
    "Connector_Generic:Conn_01x04": ("Connector_Generic", "Conn_01x04"),
    "Connector_Generic:Conn_01x10": ("Connector_Generic", "Conn_01x10"),
    "Mechanical:MountingHole_Pad": ("Mechanical", "MountingHole_Pad"),
    "Mechanical:MountingHole": ("Mechanical", "MountingHole"),
    "power:+12V": ("power", "+12V"), "power:GND": ("power", "GND"), "power:PWR_FLAG": ("power", "PWR_FLAG"),
}


def extract(lib, name):
    s = open(os.path.join(SYMDIR, lib + ".kicad_sym")).read()
    i = s.find(f'(symbol "{name}"')
    d = 0
    for j in range(i, len(s)):
        if s[j] == "(":
            d += 1
        elif s[j] == ")":
            d -= 1
            if d == 0:
                return s[i:j + 1]
    raise KeyError(name)


SYM_TEXT = {k: extract(*v) for k, v in LIBS.items()}


def pins_of(lib_id):
    t = SYM_TEXT[lib_id]
    out = {}
    for m in re.finditer(r'\(pin \w+ \w+ \(at ([-\d.]+) ([-\d.]+) [-\d.]+\).*?\(number "([^"]+)"', t, re.S):
        out[m.group(3)] = (float(m.group(1)), float(m.group(2)))
    return out


def pin_xy(lib_id, num, at, rot):
    px, py = pins_of(lib_id)[num]
    a = math.radians(rot)
    rx = px * math.cos(a) - py * math.sin(a)
    ry = px * math.sin(a) + py * math.cos(a)
    return round(at[0] + rx, 3), round(at[1] - ry, 3)


class Sch:
    def __init__(self):
        self.items = []
        self.pwr = 0
        self.flg = 0

    def u(self, tag):
        return str(uuid.uuid5(N.NS, f"sch-{tag}-{len(self.items)}"))

    def symbol(self, lib_id, ref, value, at, rot=0, footprint="", sym_uuid=None, mpn=None,
               hide_ref=False, ref_off=(0, -2.54), val_off=(0, 2.54)):
        su = sym_uuid or self.u("sym" + ref)
        props = [("Reference", ref, ref_off, hide_ref), ("Value", value, val_off, False),
                 ("Footprint", footprint, (0, 0), True), ("Datasheet", "~", (0, 0), True)]
        if mpn:
            props.append(("MPN", mpn, (0, 0), True))
        ptxt = ""
        fa = rot if rot in (90, 270) else 0
        for k, v, (dx, dy), hide in props:
            h = " hide" if hide else ""
            ptxt += (f'    (property "{k}" "{v}" (at {at[0] + dx} {at[1] + dy} {fa})\n'
                     f'      (effects (font (size 1.27 1.27)){h}))\n')
        pins = "".join(f'    (pin "{p}" (uuid {self.u("pin" + ref + p)}))\n' for p in pins_of(lib_id))
        self.items.append(
            f'  (symbol (lib_id "{lib_id}") (at {at[0]} {at[1]} {rot}) (unit 1)\n'
            f'    (in_bom {"no" if ref.startswith("#") else "yes"}) (on_board {"no" if ref.startswith("#") else "yes"}) (dnp no)\n'
            f'    (uuid {su})\n{ptxt}{pins}'
            f'    (instances (project "{N.PROJECT}" (path "/{N.ROOT_UUID}" (reference "{ref}") (unit 1))))\n  )\n')

    def power(self, kind, at, rot=0):
        if kind == "PWR_FLAG":
            self.flg += 1
            ref = f"#FLG{self.flg:02d}"
        else:
            self.pwr += 1
            ref = f"#PWR{self.pwr:03d}"
        off = (0, -3.81) if kind != "GND" else (0, 3.81)
        self.symbol(f"power:{kind}", ref, kind, at, rot, hide_ref=True, val_off=off)

    def label(self, name, at, rot=0, justify="left"):
        self.items.append(f'  (label "{name}" (at {at[0]} {at[1]} {rot}) (fields_autoplaced)\n'
                          f'    (effects (font (size 1.27 1.27)) (justify {justify} bottom))\n'
                          f'    (uuid {self.u("lbl" + name)}))\n')

    def wire(self, a, b):
        self.items.append(f'  (wire (pts (xy {a[0]} {a[1]}) (xy {b[0]} {b[1]}))\n'
                          f'    (stroke (width 0) (type default)) (uuid {self.u("w")}))\n')

    def text(self, s, at, size=1.27):
        s = s.replace('"', "'")
        self.items.append(f'  (text "{s}" (at {at[0]} {at[1]} 0)\n'
                          f'    (effects (font (size {size} {size})) (justify left bottom))\n'
                          f'    (uuid {self.u("txt")}))\n')

    def write(self, path):
        libsyms = ""
        for k, t in SYM_TEXT.items():
            name = LIBS[k][1]
            libsyms += "    " + t.replace(f'(symbol "{name}"', f'(symbol "{k}"', 1) + "\n"
        body = "".join(self.items)
        s = (f'(kicad_sch (version 20230121) (generator eeschema)\n\n  (uuid {N.ROOT_UUID})\n\n'
             f'  (paper "A3")\n\n'
             f'  (title_block\n    (title "Fuse-Bus 28-channel 12-24 V fuse distribution")\n'
             f'    (date "2026-12-23")\n    (rev "A")\n    (company "RX7 FD EV conversion")\n'
             f'    (comment 1 "8x MAXI (XFCN XF-507P-A THT) + 20x ATM (XFCN XF-508PVS-B-B-R SMT), LCSC lever terminals (Kefa KF207 / Dorabo DB252)")\n'
             f'    (comment 2 "LED on = fuse present and output live. GND via plated mounting holes H1-H4")\n  )\n\n'
             f'  (lib_symbols\n{libsyms}  )\n\n{body}\n'
             f'  (sheet_instances\n    (path "/" (page "1"))\n  )\n)\n')
        open(path, "w").write(s)


def snap(v):
    return round(round(v / 1.27) * 1.27, 3)


def main():
    S = Sch()
    comps = {c["ref"]: c for c in N.components()}

    # ------------------------------------------------ channel rows
    for n, (ch, kind, half, idx, tref, pole) in enumerate(N.CHANNELS, start=1):
        colx = 50.8 if n <= 14 else 165.1
        row = (n - 1) % 14
        y = snap(45.72 + row * 15.24)
        x0 = colx
        f, r, d = comps[f"F{n}"], comps[f"R{n}"], comps[f"D{n}"]
        # fuse horizontal: pin1 (line) left, pin2 (load) right
        S.symbol("Device:Fuse", f["ref"], f["value"], (x0, y), 90, f["footprint"], f["uuid"], f["mpn"],
                 ref_off=(0, -2.54), val_off=(0, 3.81))
        p1 = pin_xy("Device:Fuse", "1", (x0, y), 90)
        p2 = pin_xy("Device:Fuse", "2", (x0, y), 90)
        S.power("+12V", p1)
        S.label(N.out_net(ch)[1:], p2)
        # R
        rx = x0 + 22.86
        S.symbol("Device:R", r["ref"], r["value"], (rx, y), 90, r["footprint"], r["uuid"], r["mpn"],
                 ref_off=(0, -2.54), val_off=(0, 3.81))
        q1 = pin_xy("Device:R", "1", (rx, y), 90)
        q2 = pin_xy("Device:R", "2", (rx, y), 90)
        S.wire((p2[0], p2[1]), (q1[0], q1[1]))
        # LED, rotated 180 so the anode faces the resistor
        dx = rx + 15.24
        S.symbol("Device:LED", d["ref"], "LED green", (dx, y), 180, d["footprint"], d["uuid"], d["mpn"],
                 ref_off=(0, -3.81), val_off=(0, 3.81))
        a = pin_xy("Device:LED", "2", (dx, y), 180)
        k = pin_xy("Device:LED", "1", (dx, y), 180)
        S.wire(q2, a)
        S.label(N.led_net(ch)[1:], (q2[0] + 1.27, q2[1]))
        S.wire(k, (k[0] + 3.81, k[1]))
        S.power("GND", (k[0] + 3.81, k[1] + 0.0))

    # ------------------------------------------------ terminals
    def terminal(ref, at):
        c = comps[ref]
        S.symbol(c["symbol"], ref, c["value"], at, 0, c["footprint"], c["uuid"], c["mpn"],
                 ref_off=(2.54, -15.24 if "10" in c["symbol"] else -7.62),
                 val_off=(2.54, 15.24 if "10" in c["symbol"] else 7.62))
        for pnum, net in c["pins"].items():
            px, py = pin_xy(c["symbol"], pnum, at, 0)
            end = (px - 7.62, py)
            S.wire((px, py), end)
            if net == N.BUS:
                S.power("+12V", end)
            else:
                S.label(net[1:], end, 0, "left")

    terminal("J1", (330.2, 50.8))
    terminal("J2", (330.2, 81.28))
    terminal("J3", (330.2, 109.22))
    terminal("J4", (330.2, 147.32))
    terminal("J5", (330.2, 203.2))

    # ------------------------------------------------ mounting holes + flags
    for k in range(1, 5):
        c = comps[f"H{k}"]
        at = (360.68 + (k - 1) * 10.16, 50.8)
        S.symbol(c["symbol"], c["ref"], c["value"], at, 0, c["footprint"], c["uuid"], c["mpn"],
                 ref_off=(0, -5.08), val_off=(0, -7.62))
        p = pin_xy(c["symbol"], "1", at, 0)
        S.power("GND", (p[0], p[1] + 2.54))
        S.wire(p, (p[0], p[1] + 2.54))
    for k, ref in enumerate(("H5", "H6", "H7")):
        c = comps[ref]
        S.symbol(c["symbol"], ref, c["value"], (360.68 + 12.7 * k, 76.2), 0, c["footprint"], c["uuid"], c["mpn"],
                 ref_off=(0, -5.08), val_off=(0, -7.62))
    S.power("+12V", (304.8, 30.48))
    S.power("PWR_FLAG", (304.8, 30.48), 0)
    S.power("GND", (320.04, 30.48))
    S.power("PWR_FLAG", (320.04, 30.48), 0)

    notes = [
        "RATINGS (see dev/README.md):",
        "Input J1: M8 stud terminal (XFCN TM86260206-2000, LCSC C45384762), 100 A continuous max. Protect the feed upstream.",
        "MAXI F1-F8: XFCN XF-507P-A holders (50 A maker rating, derated) -> 40 A fuse max, 32 A continuous.",
        "ATM F9-F28: 10 A fuse max per channel (DB252 terminal is UL 10 A, 1.5 mm2 wire).",
        "Indicator: R 15k 0603 + green 0402 LED to GND, 0.6 mA at 12 V to 1.7 mA at 29 V. Lit = fuse present AND output live.",
        "GND for the LEDs comes only through plated mounting holes H1-H4 (bolt to chassis).",
        "H5, H6, H7 sit in the +12 V bus (H6/H7 = heatsink clamp screws): 12 mm copper-free ring, use a washer <= 10 mm OD.",
    ]
    for i, line in enumerate(notes):
        S.text(line, (254.0, 210.82 + i * 5.08), 1.5)
    S.write(OUT)
    print("saved", OUT)


if __name__ == "__main__":
    main()
