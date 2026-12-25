# 12V Bus
- Phoenix contact fuse terminals w/ LEDs are too expensive ($15 per)
- I hate the COTS fuse distribution options: ring terminal terminations, no mixed atm , maxi fuse, or JCASE options.
- I hate how much labor it takes to build metripack + seals EATON fuse blocks.
- I hate the low density of the ring terminal type fuse blocks
- I hate the racecar tax
- Screw terminals require extra tools and are not more shock and vibe resistant than lever or spring terminal connectors.

I've designed plenty of dumb discrete boards like this in the past. In this project I am learning how to use claude in the PCBA workflow. 

# Bussy v0.6. A bench testing PCBA power distribution board.
- 8x MAXI Fuses (50A ea)
- 20x ATM Fuses (15A ea)
- Phoenix Contact or Weidmuller (best available) spring loaded or lever terminals
- Big ass Wurth redcube Input power
- LED fuse indication
- 150A nominal, 250A with a heatsink
<img width="1482" height="1329" alt="image" src="https://github.com/user-attachments/assets/5d8c01aa-2777-444b-8050-cb3b78c93520" />

# Heatsink mounting plate
A laser-cut 3/16" 5052 plate the board bolts to: 0.03" TIM pad, 0.5 mm insulating shims at every screw as the compression stop, PEM FHS-M3-12 studs, M5 corner ears (4-way round locator, 2-way slot, two clearance holes). Cut files and notes are in [`dev/fuse-bus/mech/`](dev/fuse-bus/mech/).

![Board on heatsink plate](dev/fuse-bus/docs/assembly_iso.png)
![Underside: plate windows under every through-hole pin](dev/fuse-bus/docs/assembly_underside.png)
![Plate drawing](dev/fuse-bus/docs/heatsink_plate.png)
