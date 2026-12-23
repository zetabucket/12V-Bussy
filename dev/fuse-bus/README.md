# Fuse-Bus rev B: 28-channel 12 V fuse distribution PCBA

8 MAXI + 20 ATM fused outputs on one board, WAGO lever terminals on every
connection, and a "fuse present" LED on every output.

![top copper and assembly](docs/pcb_top.png)

| | |
|---|---|
| Board | 137.0 × 136.5 mm, 4 layers, **2 oz (70 µm) copper on every layer**, 1.6 mm FR4, ENIG |
| Input | J1, WAGO 2616-1102/020-000, 2 poles, up to 25 mm² (AWG 4) each, left edge |
| MAXI outputs | 8 × Keystone 3582 SMT holders → J2 (top-left) and J3 (bottom-left), WAGO 2616-1354, 4 poles each |
| ATM outputs | 20 × Keystone 3588 SMT holders → J4 (top-right) and J5 (bottom-right), WAGO 2604-1110, 10 poles each |
| Indicators | 28 × (5.6 kΩ 0402 + green 0603 LED) from each output to GND |
| Mounting | 4 × M4 plated corner holes (GND) + 1 × M4 non-plated centre hole (nylon only) |

## Layout rules followed

* Input on the left edge, MAXI 4 top-left + 4 bottom-left, ATM 10 top-right + 10 bottom-right.
* Every fuse straddles a central +12 V bus strip that runs the full width on all
  four layers. Top-row fuses have their line clip at the bottom, bottom-row fuses
  at the top, so the bus is one solid pour.
* Each output is its own pour on all four layers, straight from the holder's load
  clip to its terminal pole.

### Compactness choices (please review)

1. **Terminals overhang the board edge.** The pin rows of every WAGO block sit
   3.0 mm from the board edge (1.7 mm copper-to-edge). The 2616 blocks overhang
   by 7.2 mm and the 2604 blocks by 2.2 mm. About 20 of the 2616's 27.8 mm depth
   still sits on the board, with 6 pins per pole soldered. This saves about 14 mm
   of height. If you want the blocks fully supported, set `EDGE_PAD` in
   `tools/layout.py` to `W2616_ENTRY` and regenerate.
2. **The ATM holders are staggered in two rows** so their 5 mm column pitch
   matches the 2604 terminal pitch exactly. The 3588 is 8.8 mm wide over its
   pads, so it can't sit at 5 mm pitch in a single row. The ATM half uses height the MAXI half needs anyway,
   so the stagger costs no board area.
3. **The MAXI holders are on a 12.4 mm pitch**, Keystone's 6.0 mm minimum
   pad-to-pad spacing for the 3582. That leaves 3.6 mm between 8.8 mm fuse
   bodies, enough for a fuse puller. The terminal is centred over them, so
   the outputs fan out by ±4.5 mm at most.
4. **The LEDs sit in a 2.7 mm band** just inside each terminal block, one per
   column, labelled M1…M8 and A1…A20. They stay visible when every fuse is fitted.
5. **The centre hole H5** sits in the gap between the MAXI and ATM groups,
   on the bus centre line. It is about 4.5 mm right of true centre because the
   MAXI fuse bodies occupy the true centre.

## Ratings and limits

| Path | Limit | Set by |
|---|---|---|
| Input (J1, both poles) | **150 A continuous** | WAGO 2616: 76 A/pole (16 mm²) to 100 A/pole (25 mm²) at ≤ 50 °C ambient, derating to ~60 A/pole at 70 °C. The bus (≥ 30 mm × 4 layers × 70 µm ≈ 8.4 mm²) gives about 190 A at a 20 °C rise by IPC-2221. |
| Bus at the MAXI/ATM seam (around H5) | ~100 A into the ATM group | Narrowest bus cross-section (outer layers keep a 4.5 mm screw-head clearance) |
| MAXI channel | **40 A fuse max, 32 A continuous** | Keystone 3582 SMT holder is UL 40 A (the through-hole 3555-2 was 50 A). Each pad feeds the inner layers through a 5 × 4 field of 0.35 mm vias. |
| ATM channel | **20 A fuse max, 16 A continuous** | Keystone 3588 SMT holder is UL 20 A. Each blade feeds the inner layers through a 3 × 3 via field. 2604 10-pole block derates to about 25 A at 65 °C. The 2.5 mm trace × 4 layers between staggered holders is about 30 A at a 20 °C rise. |
| ATM group total per side | Keep ≤ 100 A | Bus fingers and the ATM bus strip |

**Protect the feed upstream.** This board has no main fuse. The 12 V battery,
the DC-DC output and the feed cable need their own fuse (for example ANL or
MEGA, ≤ 150 A) at the source, sized for the feed cable.

## LED indicator (fuse presence)

`output → 5.6 kΩ → LED → GND`, ≈ 2 mA at 14.4 V, 25 mW in the 0402 resistor.
The LED is lit only when the fuse is present and intact. It stays dark for a
missing fuse, a blown fuse, or a dead bus.

* **The LEDs' GND comes only through plated corner holes H1–H4.** Bolt at least
  one corner to chassis ground with metal hardware, or put a ring terminal from a
  GND wire under a corner screw. On nylon standoffs the LEDs never light. All
  four holes are tied together on the board.
* **Reverse polarity:** with the input reversed, each LED sees about −12 V,
  which is more than the usual 5 V reverse rating. The current is limited to
  microamps, so most LEDs survive, but it isn't guaranteed. If the upstream
  reverse-polarity protection doesn't cover this board (see
  `safety/reverse_polarity_zombieverter_dingopdm.md` in the project), a 1N4148WS
  in series with each LED fixes it.

## Safety notes

* This is the LV 12 V system, not HV, but a 12 V battery can deliver kA into a
  short. Keep H5 nylon: its screw sits in the +12 V bus pour.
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
    FuseBus.pretty/ project footprint library (WAGO and Keystone drawn from datasheets)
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

* WAGO 2616-1354, 2616-1102/020-000 and 2604-1110 dimension drawings and
  current-capacity curves: wago.com product pages. 2616 pins: Ø1.7 mm, 3 per pole
  per row at 2.5 mm, rows 15 mm apart, 10.2 mm from the entry face, 2.6 mm from
  the back. 2604 pins: Ø1.3 mm, rows 8.2 mm apart, 5.2 mm from the entry face.
* Keystone 3582 (SMT MAXI, "low insertion SMT"): catalog K75 p.46. Housing
  33.7 × 6.4 × 14.1 mm; pads 12.2 × 6.4 mm min, 44.5 mm overall; 6.0 mm min
  spacing between holders; UL 40 A.
* Keystone 3588 (SMT vertical-entry mini): catalog K75 p.49. Body 16.0 mm long,
  8.3 mm tall; two 1.6 × 2.8 mm pads per blade, blades 9.9 mm apart, pads
  8.8 mm overall across; UL 20 A.

## Open items before fab

- [ ] Check the 3582 / 3588 pad patterns against Keystone's own drawings (the catalog
      page is small; the dimensions were read from it). Order one of each first.
- [ ] SMT holders rely on solder joints for retention. For a vehicle, consider a
      dab of staking adhesive at each housing, and check the 3582's 40 A rating
      covers the MAXI loads.
- [ ] Check the WAGO footprints against WAGO's own CAD (download from wago.com).
      Pay attention to the "W pinning" pole order on J1. Both poles are +12 V, so
      a swap there is harmless.
- [ ] Confirm the terminal overhang is acceptable for your mounting/enclosure.

## 3D models

`kicad/FuseBus.3dshapes/` holds a STEP model for every placed part, referenced from the footprints as
`${KIPRJMOD}/FuseBus.3dshapes/...`, so they load wherever the project folder is cloned.

* LED 0603 and R 0402: stock KiCad library models.
* WAGO 2616-1354, 2616-1102/020-000, 2604-1110, Keystone 3582 with a seated MAXI fuse, and Keystone 3588
  with a seated mini fuse: envelope models from `tools/gen_3d.py` (cadquery). Outer size, lever, wire entries and
  fuse height match the datasheets; internal detail is simplified. Good for enclosure clearance, not photo renders.
* Tallest part: MAXI fuse top at about 36 mm above the board (estimate). WAGO 2616 body is 33.2 mm.

![3D view](docs/fuse_bus_3d.png)
