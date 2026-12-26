# Mechanical fab package

Everything mechanical lives here. It is generated, so do not edit the files by hand: run
`tools/gen_plate.py` (plate and TIM DXF), then `tools/gen_cover.py` (cover), then
`tools/gen_fab_mech.py` (TIM STEP and the assembly), from `dev/fuse-bus`. Preview drawings go to
`docs/heatsink_plate.png` and `docs/top_cover.png`.

Each made part has its own folder with its STEP and its cut or print file. Every part file has its
base face on z = 0, with x/y in board coordinates (origin at the PCB's bottom-left corner), so
they line up when you drop them into one CAD file.

All geometry is true lines and arcs: the STEPs carry planar, cylindrical and conical faces, and
the DXFs carry LINE, ARC and CIRCLE entities (no polylines), so CAM and CAD can pick up hole
sizes and radii directly. `tools/arcfit.py` rebuilds them from the 2D outlines.

| Folder | Part | Qty | Material / process | Files |
|---|---|---|---|---|
| `heatsink_plate/` | Heatsink and mounting plate | 1 | 3/16" (4.76 mm) 5052-H32, laser cut. Secondary ops: 6x 90° countersinks to 6.3 mm on the heatsink face, press in 7x PEM studs | `heatsink_plate.step`, `heatsink_plate.dxf` |
| `tim_pad/` | Thermal pad | 1 | 0.03" (0.76 mm) gap pad, die or knife cut. Compresses to 0.5 mm at the shims | `tim_pad.step`, `tim_pad.dxf` |
| `top_cover/` | Top cover | 1 | Clear PETG or PC, printed or moulded. 5° draft, pull +Z | `top_cover.step`, `top_cover.stl` |
| `assembly/` | Full assembly | - | `snbussy_assembly.step` is the whole unit in position (board bottom at z = 0): the PCBA with KiCad's colours and one node per reference designator, the TIM (compressed to 0.5 mm), plate, cover, 7 PEM studs, 7 nylon washers, 7 flange nuts and 6 cover screws. `pcba.step` is KiCad's board export on its own | `snbussy_assembly.step`, `pcba.step` |

## Bought hardware (McMaster-Carr)
These are in the assembly STEP, modelled to catalogue dimensions without threads.

| Item | Qty | McMaster |
|---|---|---|
| PEM FHS-M3-12 flush-head stud, 18-8 | 7 | 93580A698 |
| M3 flange nut, 18-8, plain flange | 7 | 93033A107 |
| M3 nylon washer, 3.2 ID x 6.0 OD x 0.5-0.7 (TIM stop and isolator) | 7 | 95610A704 |
| M3 x 12 Torx flat-head thread-forming screw for plastic, 18-8 (cover) | 6 | 95893A192 |

McMaster's own STEP models for these can be downloaded from each part's page.

The washer's thickness band (0.5-0.7) sets the TIM gap: 34-8 % compression of a 0.76 mm pad. Nylon creeps under clamp load; for a tighter, creep-free stop, cut 0.5 mm G-10/FR4 or PEI shims.

## Heatsink plate
- 5052-H32, 3/16" (4.76 mm), 146.33 x 182.90 mm overall. The body runs 11 mm past the PCB's left and right edges (it carries the cover screws) and 4 mm past the top and bottom, with straight tapered corner tabs out to the M5 holes.
- M5 mounting, holes 8 mm in from each corner:
  - bottom-left: 5.1 mm round, 4-way locator
  - top-right: 5.1 x 7.1 mm slot aimed at the round hole, 2-way locator
  - top-left, bottom-right: 6.0 mm clearance
- Board fixing: PEM FHS-M3-12 flush-head studs at H1-H7, heads flush on the heatsink face, 7.2 mm protruding up. Board goes over the studs, M3 flange nut on top (non-serrated, no washer). Serrated flanges would gouge the H1-H4 ground pads. Hole tolerance is +0.08/-0: ream if the laser can't hold it, and don't deburr (PEM instruction).
- DXF layers: CUT = cut through; PEM_M3 = 3.0 +0.08/-0 holes for the studs (7x); CSK_M3 = 3.4 mm through, then 90 deg countersink to 6.3 mm on the heatsink face (6x, a secondary op after laser); BOARD_REF = PCB outline, do not cut.
- Windows under every through-hole pin (F1-F8, J1-J5): pad edge + 1.5 mm, merged where closer than 2 mm.

## Stack
plate / 0.5 mm nylon washer (isolator) on every stud / TIM 0.76 mm compressed to 0.5 mm (34 %) / PCB. The washers are the compression stop.

## Electrical isolation
The PCB back copper and the thermal vias are the +12 V bus. The plate is normally chassis ground. The TIM must be an electrically insulating gap pad, and no pin tail or solder fillet may reach the plate. Check every window after assembly and hipot / megger the bus to the plate before power-up.

## Top cover
- Printed in clear PETG or polycarbonate so the blue LEDs show through. 2.0 mm deck with its underside 7.8 mm above the board (0.4 mm over the ATM holder tops), 2.0 mm skirt.
- Shrink-wrapped: the skirt runs 0.8 mm off the PCB edge, bulging out only into a lobe round each screw boss. It stays at least 6 mm from every plate M5 hole centre, so an M5 socket-head (8.5 head) or a 10 mm washer drops in and a hex key reaches it from above.
- 5 deg draft (pull +Z) on the skirt inside and out, every deck opening and the bosses. Only the 2.45 mm thread-forming pilots are straight, per the screw maker's spec (use a core pin, or drill them).
- Openings follow every part body that reaches the deck (ATM fuses, MAXI holders, terminals, the M8 input) with 1.0 mm clearance for fuse-puller jaws. The terminal openings run out through the top and bottom edges to keep the wire entries clear.
- The skirt and six bosses (8.5 mm at the plate, drafting to about 7.5 at the top) stand on the plate outside the PCB. The board has no cover holes.
