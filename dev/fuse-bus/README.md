# Fuse-Bus (SNBussy v0.6): 28-channel 12-24 V fuse distribution PCBA

8 MAXI + 20 ATM fused outputs on one board, LCSC-stocked lever terminals on every
connection, and a "fuse present" LED on every output.

![top copper and assembly](docs/pcb_top.png)

| | |
|---|---|
| Board | 116.3 × 152.9 mm, 4 layers, **2 oz (70 µm) copper on every layer**, 1.6 mm FR4, ENIG |
| Input | J1, XFCN TM86260206-2000 M8 solder power terminal (LCSC C45384762). One M8 ring lug, right edge, centred between the two ATM rows |
| MAXI outputs | 8 × XFCN XF-507P-A through-hole holders (LCSC C5249802) → J2 (top-left) and J3 (bottom-left), Kefa KF207RB-10.16-4P (LCSC C2975094), 4 poles each |
| ATM outputs | 20 × XFCN XF-508PVS-B-B-R SMT holders (LCSC C42419935) → J4 (top-right) and J5 (bottom-right), Dorabo DB252-5.0-10P-BK (LCSC C5454557), 10 poles each |
| Indicators | 28 × (15 kΩ 0603 + XINGLIGHT XL-1005UBC blue 0402 LED (LCSC C22355736)) from each output to GND |
| Mounting | 4 × M3 plated corner holes (Ø3.2 mm) (GND), joined by a 1.0 mm GND ring around the perimeter, + 3 × M3 non-plated holes in the +12 V bus (Ø3.2 mm): H5 centre, H6/H7 at mid-height on the left and right edges to clamp the board flat onto the heatsink TIM pad. Each has a 12 mm copper-free ring on the outer layers; metal M3 OK with a washer ≤ 10 mm OD |

The bottom silkscreen carries the version mark "SNBussy v0.6" next to a sad-fumo
logo traced from a photo (`tools/fumo_art.py`, vector copy in `docs/sad_fumo.svg`).
Change `VERSION` in `tools/gen_pcb.py` to bump it.

## Layout rules followed

* Input on the right edge (in the gap between the top and bottom ATM rows), MAXI 4 top-left +
  4 bottom-left, ATM 10 top-right + 10 bottom-right. Moving the input off the left edge took
  about 25 mm off the width.
* Every fuse straddles a central +12 V bus strip that runs the full width on all
  four layers. Top-row fuses have their line clip at the bottom, bottom-row fuses
  at the top, so the bus is one solid pour.
* Each output is its own pour on all four layers, straight from the holder's load
  clip to its terminal pole.

### Compactness choices (please review)

1. **No terminal overhangs the board.** The Kefa blocks' front pin row sits 15.54 mm
   in from the edge, so their 31.9 mm deep bodies end 0.4 mm inside it, the same as
   the Dorabo ATM blocks. Every pin is fully supported. To trade support for area,
   set `KF_EDGE` in `tools/layout.py` to `EDGE_PAD` and regenerate (overhangs the Kefa
   blocks by 12.1 mm and saves about 12.5 mm on three sides).
2. **The ATM holders are staggered in two rows** so their 5 mm column pitch
   matches the 5 mm ATM terminal pitch exactly. The XF-508PVS is 8.0 mm wide over its
   pads, so it can't sit at 5 mm pitch in a single row. The ATM half uses height the MAXI half needs anyway,
   so the stagger costs no board area.
3. **The MAXI holders are on a 12.0 mm pitch.** That leaves 3.2 mm between 8.8 mm
   fuse envelopes (3.5 mm between real 8.5 mm fuses), enough for a fuse puller.
   The XF-507P-A is 35.8 mm long against the 3582's 44.5 mm span, which took
   17.4 mm off the board height. The terminal is centred over them, so
   the outputs fan out by ±4.5 mm at most.
4. **A 4.5 mm outboard strip runs around the whole board.** It carries large output
   numbers (M1…M8 at 2.0 mm, A1…A20 at 1.6 mm, "+12V" at the input) right outside each
   terminal's wire-entry face, and the GND ring that ties the four corner holes
   together. Each LED's GND return is its own 0.25 mm trace that runs straight out
   through the gap between its terminal pole and the neighbouring one (between the
   pads, never across them) to that ring, so no GND track crosses an output pour, the
   +12 V bus or the input terminal.
5. **Output numbers and LEDs also sit in a 3.4 mm band** just inside each terminal block:
   a 1.2 mm M1…M8 / A1…A20 label directly under each terminal pole, then the LED
   and its resistor. They stay visible when every fuse is fitted.
6. **The centre hole H5** sits in the gap between the MAXI and ATM groups,
   on the bus centre line. It is about 6 mm right of true centre because the
   MAXI fuse bodies occupy the true centre.

## Ratings and limits

| Path | Limit | Set by |
|---|---|---|
| Input (J1) | **100 A nominal; about 200 A heatsinked (calculated, not tested)** | Set by the board copper (2 oz on all 4 layers), not by J1. The 200 A figure is a hand calculation for a 30 °C heatsink on the back through a 1 mm, 2 W/m·K insulating pad, with the thermal vias counted as margin. Keep the upstream fuse at 100 A or less until a loaded board has been checked with a thermal camera. Order 2 oz inner layers as well (JLC's default inner copper is thinner). The XFCN terminal is rated 300 A. Use a ring lug and cable sized for the upstream fuse. XFCN specifies only **3.0 N·m** on the clinched M8 nut, well under a normal M8 torque, so use a spring washer and do not over-torque. |
| Bus at the MAXI/ATM seam (around H5) | ~100 A into the MAXI group | Narrowest bus cross-section (outer layers keep a 6.0 mm-radius screw/washer clearance) |
| MAXI channel | **40 A fuse max, 32 A continuous** | XFCN XF-507P-A holder is rated 50 A by the maker, with no UL listing, so it is held to 40 A. Its four Ø4.2 mm plated pins tie all four copper layers directly. |
| ATM channel | **10 A fuse max, 8 A continuous** | Dorabo DB252 terminal is UL 10 A (IEC 17.5 A) and takes 1.5 mm² / AWG 16 wire at most. The XF-508PVS holder (30 A maker rating) and the copper would allow 20 A. |
| ATM group total per side | Keep ≤ 100 A | Bus fingers and the ATM bus strip |

**Protect the feed upstream.** This board has no main fuse. The battery,
the DC-DC output and the feed cable need their own fuse (for example ANL or
MEGA, ≤ 100 A) at the source, sized for the feed cable.

## Thermal via grid

About 690 tented vias (0.3 mm drill, 0.6 mm pad, 2.5 mm grid; a second staggered grid doubles
the density within 6 mm of J1 and the MAXI holders) fill the +12 V bus wherever
the pour is solid on all four layers. They are kept 0.6 mm off every pad (no via-in-pad) and out
of the H5 screw-head keep-out. They tie the four 2 oz layers together and carry heat to the
back, so the bus can run cooler against a back-side heatsink. **Every via is live +12 V:**
they are covered with solder mask on both sides, but still mount the heatsink through an
insulating thermal pad, never bare metal.

## LED indicator (fuse presence)

`output → 15 kΩ → LED → GND`. Sized for 12–24 V systems: about 0.6 mA at 12 V (dimmer than
before but visible; the InGaN LED is rated 600 mcd at 20 mA) up to 1.7 mA and 45 mW at 29 V
(24 V charging) in a 100 mW 0603 resistor, 56 mW at 32 V.
The LED is lit only when the fuse is present and intact. It stays dark for a
missing fuse, a blown fuse, or a dead bus.

* **The LEDs' GND comes only through plated corner holes H1–H4.** Bolt at least
  one corner to chassis ground with metal hardware, or put a ring terminal from a
  GND wire under a corner screw. On nylon standoffs the LEDs never light. All
  four holes are tied together on the board.
* **Reverse polarity:** with the input reversed, each LED sees about −12 V to −29 V,
  which is more than the usual 5 V reverse rating. The current is limited to
  microamps, so most LEDs survive, but it isn't guaranteed. If the upstream
  reverse-polarity protection doesn't cover this board (see
  `safety/reverse_polarity_zombieverter_dingopdm.md` in the project), a 1N4148WS
  in series with each LED fixes it.

## Safety notes

* This is an LV 12-24 V system, not HV, but a 12 V or 24 V battery can deliver kA into a
  short. H5 sits in the +12 V bus pour with a 12 mm copper-free ring on both
  outer layers (1.5 mm from the hole wall on the inner layers). A metal M3 is fine
  with a standard washer (≤ 10 mm OD) or standoff (≤ 10 mm across); never a fender
  washer, which would reach the live bus copper under the solder mask.
* If any output feeds safety loads (contactor coils, HVIL / watchdog relay, BMS,
  VCU), decide on purpose which fuse those share, and keep them on dedicated
  channels so a blown accessory fuse can't take them out. A fuse board fails
  "open" by design. Make sure open is the safe state for every load on it
  (contactors drop, inverter disabled).

## Files

```
dev/fuse-bus/
  kicad/            KiCad project (made with KiCad 7, opens in 9/10 and upgrades on save)
    fuse_bus.kicad_pro / .kicad_sch / .kicad_pcb
    FuseBus.pretty/ project footprint library (all drawn from datasheets)
    fp-lib-table
    drc_report.txt  0 violations, 0 unconnected
  fab/              Gerbers + Excellon drill (zip), BOM, top pick-and-place
  docs/             PNG previews of each copper layer, schematic PDF/PNG, assembly PDF
  tools/            Python generators; layout.py is the single source of truth
```

Regenerate everything after editing `tools/layout.py`:

```
cd dev/fuse-bus/tools
python3 gen_footprints.py && python3 gen_pcb.py && python3 gen_sch.py && python3 gen_outputs.py
```
(Needs KiCad's `pcbnew` Python module and `kicad-cli` on the path.)

## Datasheet sources

* XFCN TM86260206-2000 (lcsc.com/datasheet/C45384762.pdf, rev A1 2025-02-19): U-shaped
  H62 brass strap 3.0 mm thick, tin over nickel, 26.0 across the legs × 20.6 deep × 20.0
  tall, clinched M8 nut. Each leg ends in 3 tabs 4.75 wide × 4.0 long at 7.63 mm pitch.
  Maker PCB layout: 2 rows of slots 23.0 mm apart, slot 5.25 × 3.5 mm. 300 A, 3.0 N·m.
  The footprint uses 3.8 × 6.8 mm plated slots with 6.4 × 8.4 mm pads. A routed slot has round
  ends, so the maker's square 3.5 × 5.25 hole is lengthened until the 3.0 × 4.75 mm tab corners
  clear it (0.16 mm at the corners, 0.4 mm on the sides).
* Kefa KF207RB-10.16 (lcsc.com/datasheet/C2975094.pdf): Ø2.0 mm
  holes, 2 pins per pole 3.6 mm apart, poles alternate between two rows 10.16 mm
  apart (RB: pole 1 in the front row). Back row 6.6 mm
  from the back face, body 31.9 deep × 31.2 tall, P × 10.16 + 1.0 long, first pin
  3.77 mm from the body end.
* Dorabo DB252-5.0 (lcsc.com/datasheet/C5454557.pdf): Ø1.4 mm holes, 2 pins per
  pole in rows 6.0 mm apart, front row 2.6 mm from the entry side, body 11.05 deep
  × 12.7 tall, N × 5 + 1.5 long, first pin 2.5 mm from the body end.
* XFCN XF-507P-A (through-hole MAXI, lcsc.com/datasheet/C5249802.pdf, drawing rev A1
  2025-08-22): base 35.8 × 6.1 mm, 11.4 mm tall, pins 3.3 mm below the board. Four
  Ø4.2 mm holes in line, 7.3 / 13.7 / 7.3 mm apart (two per clip); 50 A @ 500 V AC
  (maker rating); PBT UL94V-0 housing, tinned brass clips.
* XFCN XF-508PVS-B-B-R (SMT vertical-entry mini, lcsc.com/datasheet/C42419935.pdf, drawing
  rev A1 2024-07-19): body 16.00 × 6.73 × 7.37 mm; two 2.0 × 3.0 mm pads per blade, blades
  9.92 mm apart, pads 8.00 mm overall across; 30 A @ 500 V AC (maker rating); nylon 6T
  UL94V-0 housing, tinned brass clips.

## Open items before fab

- [ ] Test-fit one XF-507P-A and one XF-508PVS-B-B-R sample with fuses seated before ordering boards.
- [ ] The XF-508PVS SMT holders rely on solder joints for retention. For a vehicle, consider a
      dab of staking adhesive at each housing.
- [ ] Check the Kefa / Dorabo footprints against a sample. Which face is the wire
      entry was read from the side views; confirm it before ordering boards.

## Heatsink mounting plate
Generated by `tools/gen_plate.py` into `fab_mech/heatsink_plate/` and `fab_mech/tim_pad/` (laser DXF, TIM pad DXF, STEP). See `fab_mech/README.md` for the stack,
hardware and isolation notes.

![Board on heatsink plate](docs/assembly_iso.png)
![Top](docs/assembly_top.png)
![Underside](docs/assembly_underside.png)
![Section through a MAXI column](docs/assembly_section_maxi.png)
![Plate stack](docs/plate_stack.png)

## Top cover
Generated by `tools/gen_cover.py` into `fab_mech/top_cover/` (STEP, STL) and `docs/top_cover.png`. See `fab_mech/README.md`.

## Mechanical fab package
All mechanical outputs live in `fab_mech/`, one folder per made part (heatsink plate, TIM pad, top cover), plus `assembly/` with the full assembly STEP from `tools/gen_fab_mech.py`. See `fab_mech/README.md`.

![Top cover](docs/top_cover.png)
![Plate drawing](docs/heatsink_plate.png)

## 3D models

`kicad/FuseBus.3dshapes/` holds a STEP model for every placed part, referenced from the footprints as
`${KIPRJMOD}/FuseBus.3dshapes/...`, so they load wherever the project folder is cloned.

* LED 0402 and R 0603: stock KiCad library models.
* XFCN M8 input terminal, Kefa KF207RB, Dorabo DB252, XFCN XF-507P-A with a seated MAXI fuse, and XFCN XF-508PVS-B-B-R
  with a seated mini fuse: envelope models from `tools/gen_3d.py` (cadquery). Outer size, lever, wire entries and
  fuse height match the datasheets; internal detail is simplified. Good for enclosure clearance, not photo renders.
* Tallest part: MAXI fuse top at about 34 mm above the board (estimate). Kefa body is 31.2 mm, input terminal 20 mm.

![3D view](docs/fuse_bus_3d.png)

## Design review (v0.6, Dec 2026)

Numbers below come from the generated board (`tools` audit scripts), using IPC-2221 for a
20 °C rise on bare board in still air. That formula is for long traces, so it is conservative for
these short, wide pours.

| Path | Narrowest copper (F / In1 / In2 / B) | Capacity at 20 °C rise | Requirement |
|---|---|---|---|
| +12 V bus, J1 to the MAXI group | 30.7 / 36.2 / 36.2 / 30.7 mm | about 200 A | 100 A nominal, 200 A heatsinked |
| MAXI output, holder to terminal | 8.7 / 9.1 / 9.1 / 9.1 mm | about 79 A | 40 A fuse |
| ATM output, terminal pins (5 mm pitch) | 2.1 / 2.5 / 2.5 / 2.5 mm | about 27 A | 10 A (DB252 limit) |
| ATM strip / bus finger between staggered holders | 2.0-4.0 / 4.0 / 4.0 / 4.0 mm | about 35 A | 10 A |
| ATM holder pad to inner layers | 9 vias, 0.35 mm drill | about 24 A | 10 A |

- **Clearance:** 0.6 mm between every pair of power nets, which meets IPC-2221B B2 (external,
  uncoated) for 31-50 V. +12 V to GND is more than 3 mm everywhere, so the one unfused short
  path has the most margin. For a wet or dirty location (pollution degree 3), IEC 60664-1 asks
  for about 1.3 mm creepage at 32 V. Conformal coat the board, keeping coating off the
  fuse clips and terminal contacts, or mount it in a sealed box.
- **ATM holder pitch:** the holders sit on a 5.6 mm pitch (terminal stays 5.0 mm) and each
  output fans out over 4 mm below the LED row. The strips and bus fingers that pass between
  staggered holders grew from 2.5 to 4.0 mm per layer.
- **ATM LEDs:** each LED and resistor stand in line along the right edge of their output
  strip, cathode towards the terminal, with the GND return in the gap on the strip's right.
  The F.Cu strip at the LED row grew from 0.7 to 2.3 mm; the refdes silk for these 40 parts
  is hidden (no room at 5 mm pitch).
- **MAXI LEDs:** the LED and resistor stand upright side by side at the strip's left edge.
  The 3.35 mm between the KF207 and XF-507 courtyards is too short to stand them in line, so
  the F.Cu strip at the LED row grew only from 6.6-7.0 to 7.2-7.6 mm (inner layers 10.2 mm).
- **Thermal reliefs:** the MAXI holder, KF207 and DB252 pins use 4-spoke reliefs (2.0 / 1.5 /
  1.0 mm spokes) so solder can fill the barrels on 2 oz × 4 layers. J1 stays solid for its
  300 A path, so it needs preheat or a high-power iron.
