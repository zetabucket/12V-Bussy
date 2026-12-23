"""Component list and connectivity, shared by gen_pcb.py and gen_sch.py."""
import uuid

NS = uuid.UUID("5f0b6a52-6c1e-4d0e-9b55-0f5e0b05b0a1")
PROJECT = "fuse_bus"
ROOT_UUID = str(uuid.uuid5(NS, "root-sheet"))

BUS = "+12V"
GND = "GND"

R_VALUE = "5.6k"
LED_VALUE = "Green 2mA (APTD1608LZGCK)"


def uid(name):
    return str(uuid.uuid5(NS, name))


# Channel table -------------------------------------------------------------
# (channel, kind, half, index-in-group, terminal ref, terminal pole)
CHANNELS = []
for i in range(4):                               # top-left MAXI, J2 pole 1 at left
    CHANNELS.append((f"M{i + 1}", "MAXI", "top", i, "J2", i + 1))
for i in range(4):                               # bottom-left MAXI, J3 rotated 180
    CHANNELS.append((f"M{i + 5}", "MAXI", "bot", i, "J3", 4 - i))
for i in range(10):                              # top-right ATM, J4 pole 1 at left
    CHANNELS.append((f"A{i + 1}", "ATM", "top", i, "J4", i + 1))
for i in range(10):                              # bottom-right ATM, J5 rotated 180
    CHANNELS.append((f"A{i + 11}", "ATM", "bot", i, "J5", 10 - i))


def out_net(ch):
    return f"/{ch}"


def led_net(ch):
    return f"/LED_{ch}"


def components():
    """Return list of dicts: ref, value, footprint, symbol, pins {pad: net}."""
    comps = []
    comps.append(dict(ref="J1", value="KF207RA-10.16-2P (12V IN)",
                      footprint="FuseBus:Kefa_KF207RA-10.16-2P",
                      symbol="Connector_Generic:Conn_01x02",
                      pins={"1": BUS, "2": BUS}, mpn="Kefa KF207RA-10.16-2P"))
    term = {"J2": ("KF207RB-10.16-4P", "Kefa_KF207RB-10.16-4P", 4, "Conn_01x04", "Kefa"),
            "J3": ("KF207RB-10.16-4P", "Kefa_KF207RB-10.16-4P", 4, "Conn_01x04", "Kefa"),
            "J4": ("DB252-5.0-10P-BK", "Dorabo_DB252-5.0-10P", 10, "Conn_01x10", "Dorabo"),
            "J5": ("DB252-5.0-10P-BK", "Dorabo_DB252-5.0-10P", 10, "Conn_01x10", "Dorabo")}
    for ref, (pn, fpn, n, sym, mfr) in term.items():
        pins = {}
        for ch, kind, half, idx, tref, pole in CHANNELS:
            if tref == ref:
                pins[str(pole)] = out_net(ch)
        assert len(pins) == n
        comps.append(dict(ref=ref, value=pn, footprint=f"FuseBus:{fpn}",
                          symbol=f"Connector_Generic:{sym}", pins=pins, mpn=f"{mfr} {pn}"))
    for n, (ch, kind, half, idx, tref, pole) in enumerate(CHANNELS, start=1):
        if kind == "MAXI":
            comps.append(dict(ref=f"F{n}", value=f"{ch} MAXI <=40A",
                              footprint="FuseBus:Keystone_3582_MAXI_SMT",
                              symbol="Device:Fuse", pins={"1": BUS, "2": out_net(ch)},
                              mpn="Keystone 3582"))
        else:
            comps.append(dict(ref=f"F{n}", value=f"{ch} ATM <=10A",
                              footprint="FuseBus:Keystone_3588_ATM_SMT",
                              symbol="Device:Fuse", pins={"1": BUS, "2": out_net(ch)},
                              mpn="Keystone 3588"))
        comps.append(dict(ref=f"R{n}", value=R_VALUE, footprint="FuseBus:R_0402_1005Metric",
                          symbol="Device:R", pins={"1": out_net(ch), "2": led_net(ch)},
                          mpn="5.6k 1% 0402 AEC-Q200"))
        comps.append(dict(ref=f"D{n}", value=LED_VALUE, footprint="FuseBus:LED_0603_1608Metric",
                          symbol="Device:LED", pins={"1": GND, "2": led_net(ch)},
                          mpn="Kingbright APTD1608LZGCK"))
    for k in range(1, 5):
        comps.append(dict(ref=f"H{k}", value="M4 GND", footprint="FuseBus:MountingHole_4.3mm_M4_Pad7.6",
                          symbol="Mechanical:MountingHole_Pad", pins={"1": GND}, mpn="-"))
    comps.append(dict(ref="H5", value="M4 (nylon)", footprint="FuseBus:MountingHole_4.3mm_M4",
                      symbol="Mechanical:MountingHole", pins={}, mpn="-"))
    for c in comps:
        c["uuid"] = uid("sym-" + c["ref"])
    return comps


# LCSC / JLCPCB part numbers (blank = not stocked at LCSC; use JLC Global
# Sourcing or hand-solder). Checked on lcsc.com 2026-12-23.
LCSC = {
    "Keystone 3582": "",                    # not stocked at LCSC (new part): JLC global sourcing or hand-solder
    "Keystone 3588": "C3206309",
    "5.6k 1% 0402 AEC-Q200": "C25908",      # UNI-ROYAL 0402WGF5601TCE, JLC basic part
    "Kingbright APTD1608LZGCK": "C72043",   # substituted: Everlight 19-217/GHC-YR1S2/3T green 0603, JLC basic
    "Kefa KF207RA-10.16-2P": "C2975087",
    "Kefa KF207RB-10.16-4P": "C2975094",
    "Dorabo DB252-5.0-10P-BK": "C5454557",
}
JLC_MPN = {
    "5.6k 1% 0402 AEC-Q200": "UNI-ROYAL 0402WGF5601TCE",
    "Kingbright APTD1608LZGCK": "Everlight 19-217/GHC-YR1S2/3T",
}


def channel_index(ch):
    for n, row in enumerate(CHANNELS, start=1):
        if row[0] == ch:
            return n
    raise KeyError(ch)
