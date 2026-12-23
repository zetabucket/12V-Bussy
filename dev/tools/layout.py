"""Single source of truth for the Fuse-Bus floorplan.

All numbers are millimetres in board coordinates: origin at the top-left
board corner, +x right, +y down (KiCad convention). Both gen_footprints.py,
gen_pcb.py and gen_sch.py import this, so the schematic, PCB and docs never
drift apart.

Datasheet sources for every dimension are listed in dev/README.md.
"""

# ---------------------------------------------------------------- stack-up
CU_LAYERS = 4            # 4 layers, 2 oz (70 um) on every layer
EDGE_PAD = 3.0           # terminal pin row centre to board edge (overhang design)

# --------------------------------------------------------------- terminals
# WAGO 2616-13xx (25 mm2, 15 mm pole pitch, "double pinning")
W2616_ROW = 15.0         # front row to back row
W2616_ENTRY = 10.2       # front row to wire-entry face
W2616_BACK = 2.6         # back row to back face
W2616_PIN_DX = 2.5       # 3 pins per pole per row
W2616_LEFT = 4.4         # body left edge to first pin
W2616_RIGHT = 2.1        # last pin to body right edge
W2616_DRILL = 1.7

# WAGO 2604-11xx (4 mm2, 5 mm pitch)
W2604_PITCH = 5.0
W2604_ROW = 8.2
W2604_ENTRY = 5.2
W2604_BACK = 2.9
W2604_LEFT = 3.6
W2604_RIGHT = 3.8
W2604_DRILL = 1.3

# ------------------------------------------------------------ fuse holders
# Keystone 3555-2 (MAXI). Holes along the blade axis at 0, 8.4, 21.1, 29.5.
K3555_HOLES = (0.0, 8.4, 21.1, 29.5)
K3555_END = 3.15         # base overhang past first/last hole
K3555_FUSE_W = 8.8       # MAXI fuse body thickness envelope (8.5 nom + margin)
# Keystone 3568 (mini / ATM). Two pin pairs 9.92 apart, pins in a pair 3.4 apart.
K3568_AX = 9.92
K3568_PAIR = 3.4
K3568_PRE = 3.14         # body before first hole (along blade axis)
K3568_POST = 3.14        # body past second hole
K3568_HALF_W = 3.47      # half body width across the blade axis

# ---------------------------------------------------------------- floorplan
GAP = 0.3                # body-to-body gap
BAND = 2.7               # LED + resistor + GND trace band height

# MAXI side (sets board height)
MAXI_FRONT_Y = EDGE_PAD
MAXI_BACK_Y = MAXI_FRONT_Y + W2616_ROW
MAXI_BODY_Y = MAXI_BACK_Y + W2616_BACK              # 20.6
MAXI_LED_Y = MAXI_BODY_Y + 1.0                       # parts row centre
MAXI_GND_Y = MAXI_BODY_Y + 2.2                       # GND trace centre
MAXI_HOLDER_TOP = MAXI_BODY_Y + BAND + GAP           # 23.6
MAXI_H_OUT2 = MAXI_HOLDER_TOP + K3555_END            # outer output hole
MAXI_H = [MAXI_H_OUT2 + h for h in K3555_HOLES]      # y of 4 holes, top row
MAXI_HOLDER_BOT = MAXI_H[3] + K3555_END
Y_C = MAXI_HOLDER_BOT + 0.25                         # bus centre line
BOARD_H = 2 * Y_C

INPUT_FRONT_X = EDGE_PAD                             # 2616-1102 front row
INPUT_BACK_X = INPUT_FRONT_X + W2616_ROW
INPUT_BODY_X = INPUT_BACK_X + W2616_BACK             # 20.6

MAXI_PITCH = 12.0
MAXI_X0 = INPUT_BODY_X + 0.5 + K3555_FUSE_W / 2      # first holder centre
MAXI_X = [MAXI_X0 + i * MAXI_PITCH for i in range(4)]

# MAXI terminal placed so fan-out is symmetric (+-4.5 / +-1.5)
MAXI_POLE_PITCH = 15.0
_maxi_mean = sum(MAXI_X) / 4
MAXI_POLE_X = [_maxi_mean + (i - 1.5) * MAXI_POLE_PITCH for i in range(4)]
MAXI_TERM_L = MAXI_POLE_X[0] - W2616_PIN_DX - W2616_LEFT
MAXI_TERM_R = MAXI_POLE_X[3] + W2616_PIN_DX + W2616_RIGHT

# Corner holes
HOLE_D = 4.3
HOLE_INSET = 4.5
HOLE_KEEP_R = 4.5        # M4 head/washer keep-out radius (outer layers)

# ATM side
# The 2616 body is asymmetric (4.4 mm / 2.1 mm past the pins), so the bottom
# terminal (rotated 180 deg) reaches further right than the top one.
MAXI_TERM_R_BOT = MAXI_POLE_X[3] + W2616_PIN_DX + W2616_LEFT
ATM_COL0 = max(MAXI_TERM_R, MAXI_TERM_R_BOT) + 0.6 + max(W2604_LEFT, W2604_RIGHT)
ATM_TERM_L = ATM_COL0 - W2604_LEFT
ATM_COL_X = [ATM_COL0 + i * W2604_PITCH for i in range(10)]
ATM_TERM_R = ATM_COL_X[-1] + W2604_RIGHT
ATM_FRONT_Y = EDGE_PAD
ATM_BACK_Y = ATM_FRONT_Y + W2604_ROW
ATM_BODY_Y = ATM_BACK_Y + W2604_BACK                 # 14.1
ATM_LED_Y = ATM_BODY_Y + 1.0
ATM_GND_Y = ATM_BODY_Y + 2.2
OUTER_TOP = ATM_BODY_Y + BAND + GAP
OUTER_OUT_Y = OUTER_TOP + K3568_PRE                  # output pin pair
OUTER_BUS_Y = OUTER_OUT_Y + K3568_AX                 # bus pin pair
OUTER_BOT = OUTER_BUS_Y + K3568_POST
INNER_TOP = OUTER_BOT + 0.4
INNER_OUT_Y = INNER_TOP + K3568_PRE
INNER_BUS_Y = INNER_OUT_Y + K3568_AX
INNER_BOT = INNER_BUS_Y + K3568_POST

BOARD_W = ATM_TERM_R + 2 * HOLE_INSET + 0.4
GND_X_LEFT = HOLE_INSET
GND_X_RIGHT = BOARD_W - HOLE_INSET
GND_X_MID = MAXI_TERM_R_BOT + 0.3                       # jog between the two terminals

CENTER_HOLE = (MAXI_X[3] + K3555_FUSE_W / 2 + HOLE_KEEP_R + 0.4, Y_C)


def mirror_y(y):
    """Top-half y to bottom-half y."""
    return BOARD_H - y


def summary():
    return {
        "board_w": round(BOARD_W, 2), "board_h": round(BOARD_H, 2),
        "y_c": round(Y_C, 2), "maxi_x": [round(v, 2) for v in MAXI_X],
        "maxi_pole_x": [round(v, 2) for v in MAXI_POLE_X],
        "maxi_term": (round(MAXI_TERM_L, 2), round(MAXI_TERM_R, 2)),
        "atm_cols": [round(v, 2) for v in ATM_COL_X],
        "atm_term": (round(ATM_TERM_L, 2), round(ATM_TERM_R, 2)),
        "outer": (round(OUTER_TOP, 2), round(OUTER_BOT, 2)),
        "inner": (round(INNER_TOP, 2), round(INNER_BOT, 2)),
        "center_hole": tuple(round(v, 2) for v in CENTER_HOLE),
    }


if __name__ == "__main__":
    for k, v in summary().items():
        print(f"{k:12s} {v}")
