# Carrier board

A two-layer board that replaces the hand wiring. The Pro Micro nRF52840 and the CJMCU-1232 solder onto it side by side, and the load cell, tare button and battery plug in. Everything is through-hole except one small transistor, Q1, and you can leave that off if you don't use a battery.

![Carrier board](../images/carrier-board.png)

> **Status: designed and checked, not yet made.** Order the minimum quantity first, and do the bench checks below before fitting it.

## Order it

Upload [`fab/crema-carrier-C-gerbers.zip`](fab/crema-carrier-C-gerbers.zip) to any board maker: 2 layers, 1.6 mm, 1 oz copper, any colour. It is 75.5 × 34.9 mm. The smallest track is 0.25 mm, so the cheapest process is fine. [ORDERING.md](../ORDERING.md#2-carrier-board) lists the settings.

| Ref | Part | Note |
|---|---|---|
| U1 | Pro Micro nRF52840 (SuperMini, nice!nano v2 compatible) | 2 × 13 pins, rows 15.24 mm apart |
| U2 | CJMCU-1232 | 2 × 9 pins, rows 15.24 mm apart |
| J1 | JST PH, 4-pin, side entry (S4B-PH-K) | load cell |
| J2, J3 | JST PH, 2-pin, side entry (S2B-PH-K) | battery (optional), tare button |
| Q1 | AO3401A, SOT-23 | blocks a reversed battery. Only needed with a battery |
| R1 | 1 kΩ, ¼ W axial | protects the tare pin if a battery is plugged into J3 by mistake |
| C1 | 10 µF ceramic, 5 mm radial | |
| C2 | 100 nF ceramic, 5 mm radial | |
| – | Pin header, 2.54 mm: 2 × 13 and 2 × 9 | plain headers. Sockets make it too tall for the case |
| – | JST PH leads, 1 × 4-pin and 1 or 2 × 2-pin | ready crimped is easiest |
| H1, H2 | M3 × 8 steel; M3 × 6 **nylon** | H2 is beside the antenna, so no metal there |

## Build it

The [build guide](../BUILD.md#7a-carrier-board) has this step by step, with the rest of the scale.

1. Solder Q1 first if you're using a battery: three legs, it only fits one way. Then R1, C1, C2 and the three connectors.
2. Solder the header strips to the board, short ends down. Trim the tails to 1.5 mm.
3. Fit the modules chip side up: USB-C and the crystal end where the board says. Solder, then trim the pins.
4. Join the load cell to the J1 lead by colour: R (E+), G (S+), W (S−), B (E−). If pressing down makes the weight fall, swap green and white.

All three plugs are at the end away from the antenna, so no wire has to cross in front of it. J2 and J3 take the same plug: the battery's is marked **LiPo**.

The plugs go in from the side, so buy the side-entry sockets (part numbers starting with **S**, not B). The usual vertical ones would have their wires bending just under the moving platter.

**Before you connect a battery, unplug USB.** J2 is a 2-pin JST PH with + on circuit 1 and − on circuit 2. That is the same way round as Adafruit's Feather and SparkFun's Thing Plus boards, checked against their published board files. It is a common habit, not a standard, and packs from other sellers come in both polarities. Check yours against the + and − marks with a multimeter. Q1 is there to block a reversed cell, so the scale should just stay off, but **nobody has tested it on a real board**. That is with USB unplugged: with USB in, the module drives its own battery pin, and that could hold Q1 on. Don't bridge Q1's pads: without it a reversed cell destroys the board.

Q1 doesn't replace the cell's own protection circuit. Only use a LiPo or Li-ion cell: the module charges to 4.2 V, which is **unsafe for LiFePO4**.

**Bench checks, unpowered, with a multimeter:**

- No short between VCC and GND, or between battery + and −.
- Q1 fitted: diode test, red probe on J2 +, black on the Pro Micro's B+. Expect about 0.5 to 0.7 V, and no reading with the probes swapped. A beep both ways means a solder bridge.
- The Pro Micro's B− connects to its GND. The board assumes it does; if yours doesn't, don't fit J2.

## Firmware

The pins differ from the stacked build, so it needs its own build. Calibrate again afterwards.

```
pio run -e nrf52840_carrier -t upload
```

| Signal | Pro Micro pin | nRF pin |
|---|---|---|
| ADC data, clock | D2, D3 | P0.17, P0.20 |
| ADC power down, speed | D4, D5 | P0.22, P0.24 |
| Tare button, through R1 | D9 | P1.06 |

Gain is fixed at 128 on the board.

## In the case

It screws to the two bosses the tray uses. It uses `stl/usb-face.stl` instead of the tray; the base and every other part are the same. Slide the face onto the USB-C socket before you lower the board in. The face plate's foot sits on the board under the H1 screw.

## Change it

The board is generated: edit `build.py`, then run `./run.sh` (needs KiCad 10). It rebuilds the project and runs KiCad's checks. `python3 check.py` then compares the finished board with the firmware's pin map. Edits made in KiCad are overwritten by the next run.
