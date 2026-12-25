"""Single source of truth for the Fuse-Bus floorplan.

All numbers are millimetres in board coordinates: origin at the top-left
board corner, +x right, +y down (KiCad convention). Both gen_footprints.py,
gen_pcb.py and gen_sch.py import this, so the schematic, PCB and docs never
drift apart.

Datasheet sources for every dimension are listed in dev/README.md.
"""

# ---------------------------------------------------------------- stack-up
CU_LAYERS = 4            # 4 layers, 2 oz (70 um) on every layer
EDGE_PAD = 3.0           # Dorabo front pin row to board edge (body 0.4 inside the edge)

# --------------------------------------------------------------- terminals
# Kefa KF207RA/RB-10.16 (LCSC C2975087 2P "RA", C2975094 4P "RB"): 10.16 mm
# pitch lever terminal, 16 mm2 / AWG 6, UL 58 A / IEC 67 A per pole. Two pins per
# pole (3.6 mm apart) in ONE of two rows 10.16 apart; poles alternate rows.
# RA: pole 1 in the back row; RB: pole 1 in the front row. Body 31.9 deep, 31.2 tall,
# P x 10.16 + 1.0 long. Datasheet: lcsc.com/datasheet/C2975087.pdf
KF_PITCH = 10.16
KF_PAIR = 3.6            # the two pins of one pole
KF_ROW = 10.16           # front row to back row
KF_ENTRY = 31.9 - 6.6 - 10.16   # front row to wire-entry face (15.14)
KF_BACK = 6.6            # back row to back face
KF_LEFT = 3.77           # body edge to pole 1's first pin
KF_RIGHT = 3.79          # last pole's second pin to body edge
KF_DRILL = 2.0
KF_PAD = 3.2
KF_H = 31.2
KF_MID = KF_PAIR / 2     # pole centre from its first pin
# Input: XFCN TM86260206-2000 (LCSC C45384762) M8 PCB solder terminal. U-shaped H62
# brass strap 3.0 thick, 26.0 across the legs x 20.6 deep x 20.0 tall, clinched M8 nut.
# Each leg ends in 3 tabs (4.75 wide x 4.0 long) at 7.63 mm pitch. Maker PCB layout:
# two rows of slots 23.0 apart, slot 5.25 x 3.5. 300 A rated, M8 torque 3.0 N*m.
TM_W = 26.0              # across the legs (x)
TM_D = 20.6              # along the legs (y)
TM_H = 20.0
TM_T = 3.0               # strap thickness
TM_ROW = 23.0            # slot row spacing
TM_PITCH = 7.63
# The maker shows square 3.5 x 5.25 holes, but a drilled/routed plated slot has round
# ends (radius = width/2). A 3.0 x 4.75 rectangular tab only clears a round-ended slot if
# the slot is long enough for its corners: 3.8 wide needs >= 6.6 long. 3.8 x 6.8 gives
# 0.4 mm side clearance and 0.16 mm at the corners, inside JLC's +/-0.15 slot tolerance.
TM_SLOT = (3.8, 6.8)     # finished plated slot, x by y
TM_PAD = (6.4, 8.4)      # pads of one leg merge (same net)
TM_TAB_W = 4.75
TM_TAB_L = 4.0

# Dorabo DB252-5.0-10P (LCSC C5454557): 5 mm pitch, 45 deg entry, lever,
# 1.5 mm2 / AWG 16, UL 10 A / IEC 17.5 A. Two pins per pole, one in each row.
# Body 11.05 deep, 12.7 tall, N x 5 + 1.5 long. Datasheet: lcsc.com/datasheet/C5454557.pdf
DB_PITCH = 5.0
DB_ROW = 6.0
DB_ENTRY = 2.6           # front row to front (entry side) face
DB_BACK = 11.05 - 2.6 - 6.0
DB_LEFT = 2.5
DB_RIGHT = 4.0
DB_DRILL = 1.4
DB_PAD = 2.2
DB_H = 12.7

# ------------------------------------------------------------ fuse holders
# XFCN XF-507P-A (LCSC C5249802): through-hole MAXI blade fuse holder, 50 A @ 500 V AC
# (maker's rating), PBT UL94V-0, brass tin-over-nickel. Base 35.8 x 6.1, 11.4 tall above
# the board, pins 3.3 long. Four pins on one line, 7.3 / 13.7 / 7.3 apart (two per clip),
# PCB holes 4.2 mm. Datasheet: lcsc.com/datasheet/C5249802.pdf (drawing rev A1 2025-08-22).
XF507_L = 35.8           # base length (blade axis)
XF507_W = 6.1            # base width
XF507_H = 11.4
XF507_PIN_IN = 13.7 / 2  # inner pin of each clip from holder centre
XF507_PIN_OUT = XF507_PIN_IN + 7.3   # outer pin (14.15)
XF507_DRILL = 4.2
XF507_PAD = 6.0          # 0.9 mm annular ring
K3555_FUSE_W = 8.8       # MAXI fuse body thickness envelope (8.5 nom + margin)
# XFCN XF-508PVS-B-B-R (LCSC C42419935): SMT vertical-entry mini (ATM) blade fuse holder,
# 30 A @ 500 V AC (maker's rating), nylon 6T UL94V-0, tin-over-nickel brass clips. Body
# 16.00 x 6.73 x 7.37 mm. Mounting detail: per blade two 2.0 x 3.0 mm pads, blades 9.92
# apart, pads 8.00 overall across the blade axis. Datasheet: lcsc.com/datasheet/C42419935.pdf
# (drawing rev A1 2024-07-19). Constant names kept from the Keystone 3588 it replaced.
K3588_AX = 9.92          # blade-to-blade (pad column) spacing
K3588_PAD = (2.0, 3.0)   # along / across the blade axis
K3588_PAD_Y = 8.0 / 2 - 3.0 / 2   # pad centre off the blade axis (2.5)
K3588_BODY = (16.0, 6.73)
K3588_H = 7.37
# names kept from the through-hole layout (now XF-508PVS values)
K3568_AX = K3588_AX
K3568_PRE = (K3588_BODY[0] - K3588_AX) / 2           # body before first terminal
K3568_POST = K3568_PRE

# Kefa front pin row to board edge: the 15.14 mm entry overhang plus 0.4 mm, so the
# whole body sits on the board (no overhang).
KF_EDGE = KF_ENTRY + 0.4

# Corner holes
HOLE_D = 3.2
HOLE_INSET = 4.5         # hole centre from the OUTER board edge
# Outboard strip on every side (outside the terminal bodies): big output numbers next
# to the terminal faces and the GND ring tying the four corner holes together, so no
# GND track crosses the +12 V bus. Layout coordinates below are the inner frame; the
# board edge sits MARGIN outside it.
MARGIN = 4.5
NUM_OUT = -1.5           # number row centre, outside the inner frame edge
RING_OUT = -MARGIN + 1.0 # GND ring centre (1.0 mm track, 0.5 mm to the edge)
HOLE_C = HOLE_INSET - MARGIN   # hole centre in inner-frame coordinates
HOLE_KEEP_R = 4.5        # screw head/washer keep-out radius (outer layers; M3 DIN 125 washer is 7 mm)
H5_KEEP_R = 6.0          # centre hole (metal M3 allowed): 12 mm copper-free on F/B.Cu,
                         # 1.5 mm over a 9 mm DIN 125 washer / 8 mm standoff
H5_KEEP_IN = HOLE_D / 2 + 1.5  # inner layers: 1.5 mm from the hole wall

# ---------------------------------------------------------------- floorplan
GAP = 0.3                # body-to-body gap
BAND = 3.4               # output-number row + LED + resistor band height

# MAXI side (sets board height)
MAXI_FRONT_Y = KF_EDGE
MAXI_BACK_Y = MAXI_FRONT_Y + KF_ROW
MAXI_BODY_Y = MAXI_BACK_Y + KF_BACK                  # 19.76
MAXI_NUM_Y = MAXI_BODY_Y + 0.9                       # output number row
MAXI_LED_Y = MAXI_BODY_Y + 2.6                       # parts row centre
MAXI_GND_Y = MAXI_BODY_Y + 3.8                       # GND trace centre
MAXI_HOLDER_TOP = MAXI_BODY_Y + BAND + GAP           # 23.6, outer (load) end of the base
MAXI_C = MAXI_HOLDER_TOP + XF507_L / 2               # holder centre, top row
MAXI_HOLDER_BOT = MAXI_HOLDER_TOP + XF507_L          # inner (line) end of the base
Y_C = MAXI_HOLDER_BOT + 0.15                         # bus centre line (bases 0.3 apart)
BOARD_H = 2 * Y_C

MAXI_PITCH = 12.0                                    # fuse 8.5 thick: 3.5 mm finger gap
# Input is on the right edge now, so the MAXI group starts at the left edge: its
# terminal clears the corner hole's screw-head keep-out by 0.3 mm.
MAXI_X0 = (HOLE_C + HOLE_KEEP_R + 0.3 + KF_MID + max(KF_LEFT, KF_RIGHT)
           + 1.5 * (KF_PITCH - MAXI_PITCH))           # first holder centre (terminal-driven)
# The holders sit MAXI_SHIFT right of the terminal-centred position so the left-edge
# heatsink clamp screw (H6) keeps its copper-free ring clear of M1/M5's bus pins.
MAXI_SHIFT = 1.0
MAXI_X = [MAXI_X0 + MAXI_SHIFT + i * MAXI_PITCH for i in range(4)]

# MAXI terminal centred over the un-shifted holder positions (pole centres)
MAXI_POLE_PITCH = KF_PITCH
_maxi_mean = MAXI_X0 + 1.5 * MAXI_PITCH
MAXI_POLE_X = [_maxi_mean + (i - 1.5) * MAXI_POLE_PITCH for i in range(4)]
MAXI_TERM_L = MAXI_POLE_X[0] - KF_MID - KF_LEFT
MAXI_TERM_R = MAXI_POLE_X[3] + KF_MID + KF_RIGHT


# ATM side
# The bottom MAXI terminal is rotated 180 deg, so its left/right margins swap.
MAXI_TERM_R_BOT = MAXI_POLE_X[3] + KF_MID + KF_LEFT
# First ATM column: clear the MAXI terminals and the GND jog (GND_X_MID) with the
# ATM holder's outer pads, and clear the last MAXI holder's courtyard.
ATM_COL0 = max(max(MAXI_TERM_R, MAXI_TERM_R_BOT) + 0.6 + max(DB_LEFT, DB_RIGHT,
                                                             K3588_PAD_Y + K3588_PAD[1] / 2 + 0.3),
               MAXI_X[3] + K3555_FUSE_W / 2 + 0.2 + K3588_PAD_Y + K3588_PAD[1] / 2 + 0.3)
ATM_TERM_L = ATM_COL0 - max(DB_LEFT, DB_RIGHT)
ATM_COL_X = [ATM_COL0 + i * DB_PITCH for i in range(10)]
ATM_TERM_R = ATM_COL_X[-1] + max(DB_LEFT, DB_RIGHT)
ATM_FRONT_Y = EDGE_PAD
ATM_BACK_Y = ATM_FRONT_Y + DB_ROW
ATM_BODY_Y = ATM_BACK_Y + DB_BACK                    # 11.45
ATM_NUM_Y = ATM_BODY_Y + 0.9
ATM_LED_Y = ATM_BODY_Y + 2.6
ATM_GND_Y = ATM_BODY_Y + 3.8
# The ATM holders sit on a wider pitch than the 5 mm terminal (see ATM_HOLD_X), so each
# output strip fans out sideways over ATM_FAN mm between the LED row and the holders.
ATM_FAN = 4.0
ATM_FAN_Y0 = ATM_BODY_Y + BAND + GAP                 # fan start (below the LED row)
OUTER_TOP = ATM_FAN_Y0 + ATM_FAN                     # fan end = top of the outer holders
OUTER_OUT_Y = OUTER_TOP + K3568_PRE                  # output pin pair
OUTER_BUS_Y = OUTER_OUT_Y + K3568_AX                 # bus pin pair
OUTER_BOT = OUTER_BUS_Y + K3568_POST
INNER_TOP = OUTER_BOT + 0.4
INNER_OUT_Y = INNER_TOP + K3568_PRE
INNER_BUS_Y = INNER_OUT_Y + K3568_AX
INNER_BOT = INNER_BUS_Y + K3568_POST

BOARD_W = ATM_TERM_R + 0.3 + HOLE_KEEP_R - HOLE_C   # right hole keep-out clears J4/J5
# Input terminal on the right edge, centred on the bus line in the gap between the
# top and bottom ATM rows, its outer face 0.8 mm in from the inner frame edge.
# J1 is turned 90 deg: legs run across the board (x), slot rows sit above and below.
INPUT_HALF_X = TM_PITCH + TM_PAD[1] / 2              # pad extent from the stud, x
INPUT_HALF_Y = TM_ROW / 2 + TM_PAD[0] / 2            # pad extent from the stud, y
# Heatsink clamp screws in the +12 V bus at mid-height on the left and right edges (in line
# with the corner holes), same copper-free ring as H5. J1 sits inboard of the right one.
EDGE_HOLE_L = (HOLE_C, None)
EDGE_HOLE_R = (BOARD_W - HOLE_C, None)
INPUT_X = EDGE_HOLE_R[0] - H5_KEEP_R - 0.6 - INPUT_HALF_X  # terminal centre
INPUT_BODY_X = INPUT_X - max(TM_D / 2, INPUT_HALF_X)  # inboard face
GND_X_LEFT = RING_OUT
GND_X_RIGHT = BOARD_W - RING_OUT
OUTER_W = BOARD_W + 2 * MARGIN
OUTER_H = BOARD_H + 2 * MARGIN
GND_X_MID = MAXI_TERM_R_BOT + 0.3                       # jog between the two terminals

# ATM holder columns: the first stays where the MAXI holders allow, the rest spread to the
# right so the strips and bus fingers that pass between staggered holders get wider. The
# last holder's bus pads stay >= 2 mm inside the GND ring (pitch 5.6 vs the 5.0 terminal).
ATM_HOLD_PITCH = 5.6
ATM_HOLD_X = [ATM_COL0 + i * ATM_HOLD_PITCH for i in range(10)]
EDGE_HOLE_L = (EDGE_HOLE_L[0], Y_C)
EDGE_HOLE_R = (EDGE_HOLE_R[0], Y_C)
CENTER_HOLE = (MAXI_X[3] + K3555_FUSE_W / 2 + H5_KEEP_R + 0.4, Y_C)
# Top cover fixings (H8-H11): 3.5 mm NPTH for M3 plastites driven up from the heatsink plate
# into the cover's bosses. Placed in the only part-free spots big enough for a 7 mm boss: the
# column left of the info text (either side of H5) and the right edge strip beside the ATM banks.
# Mirror pairs about the board's mid-height.
COVER_HOLE_KEEP = 3.5 / 2 + 1.5      # copper-free on every layer: 1.5 mm from the hole wall
COVER_HOLES = [(56.25, Y_C - 13.95), (56.25, Y_C + 13.95), (106.0, Y_C - 57.95), (106.0, Y_C + 57.95)]


def mirror_y(y):
    """Top-half y to bottom-half y."""
    return BOARD_H - y


def summary():
    return {
        "board_w": round(OUTER_W, 2), "board_h": round(OUTER_H, 2),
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
