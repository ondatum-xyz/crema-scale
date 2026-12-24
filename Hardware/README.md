# Crema Tara: a Bluetooth espresso scale you can print

Rev B.8 prototype. A 100 × 100 mm load-cell scale that streams weight over Bluetooth to the Crema iOS app. Six printed parts, a round silicone mat, off-the-shelf electronics.

![Assembled](images/assembled.png)

| USB side | Underside |
|---|---|
| ![USB side](images/rear.png) | ![Underside](images/underside.png) |

> [!WARNING]
> **Not waterproof, no IP rating, and not safety tested.** Read the [safety notes](../README.md#safety) before you build or use it.

> **Status: designed and checked in CAD, not yet printed.** Its predecessor, rev A, has been printed and works. Go through [VERIFY.md](VERIFY.md) on your first build. Accuracy hasn't been measured on this enclosure.

| | |
|---|---|
| Size | 100 × 100 mm, 30 mm to the top, about 33 mm with feet and mat |
| Load cell | 2 kg single-point, 58 × 12.7 × 12.7 mm, 4 × M4. Use it for cups, not for tamping |
| Electronics | Pro Micro nRF52840 (nice!nano v2 compatible) and a CJMCU-1232 (ADS1232), either stacked and hand-wired or on the [carrier board](pcb/README.md) |
| Power | USB-C, or an optional 1S LiPo charged through the board. On battery it switches off after 5 minutes without use, or when you hold the button. The battery option is **unproven** |
| Display | None: the phone is the display. The floor at the back right is free for one later |
| Printer | Any bed of 105 mm or more, PETG, 0.4 mm nozzle |
| Tools | Soldering iron, 1.5 / 2.5 / 3 mm hex keys, side cutters, multimeter |

## Where to start

1. [BOM.md](BOM.md): what to buy, and which clone dimensions matter.
2. [ORDERING.md](ORDERING.md): how to have the parts and the board made, if you don't have a printer.
3. [BUILD.md](BUILD.md): the step-by-step guide, from the fit coupon to calibration.
4. [VERIFY.md](VERIFY.md): what CAD can't prove.
5. [CHANGELOG.md](CHANGELOG.md): what changed since rev A, and why.

## How it works

![Exploded](images/exploded.png)

- **Load path:** platter → carrier → load cell → base. The **carrier** is bolted to the free end of the cell and reaches back under the whole platter, so the platter rests on a 61 mm square centred under the cup. The other end of the cell is bolted to the base. Nothing else may touch the carrier or platter.
- **Platter:** drops onto the carrier. Weight holds it down, a frame locates it, and magnets stop it lifting off. Pull it off to wash it; the calibration isn't disturbed.
- **Overload stops:** four corner screws and one under the cell, set from below. They take the load before the cell bends too far.
- **One base for both wiring versions.** The hand-wired stack and the carrier board use the same window and the same two bosses. Only a small part differs, and `small-parts.stl` has both.
- **Electronics tray (hand-wired):** the board stack sits on a small tray that includes the USB face plate. If your clone board is a different size, change three numbers and reprint only the tray.
- **Carrier board:** both modules side by side on a small circuit board, with plugs for the load cell, button and battery. It uses `usb-face.stl` instead of the tray.
- **Mat:** a 90 mm round silicone mat, 2 mm thick, lies in a 1 mm recess in the platter. Half of it stands proud, so a cup wider than the mat rests on it too. It isn't glued: lift it out to wash it. It is there for grip and to protect the top. By a rough calculation, a mat this thin does almost nothing against the machine's vibration.

![The mat, fitted and lifted out](images/mat.png)

- **Splash protection:** the platter's skirt hangs 4 mm below the wall top and stands 2 mm clear of it. The USB opening is under it, 6.6 mm above the inside floor. The button has a cone seat, and its switch sits on a bracket that slides, so you can set the feel. It is meant to shed drips, which hasn't been tested; **it isn't waterproof**. Don't rinse the base.

![Section through the load cell](images/section.png)

## Files

| Path | What |
|---|---|
| `stl/` | Print files for a home printer, already in print orientation |
| `stl/nylon/`, `stl/resin/` | Looser fits for a printing service: see [ORDERING.md](ORDERING.md#1-printed-parts) |
| `step/` | One STEP per part, plus `assembly.step`, for any CAD program. `step/nylon/` and `step/resin/` have the looser fits for printing services. `strip.dxf` is the steel plate, for a laser cutter |
| `cad/build.py` | **The source.** Every dimension is a named parameter at the top; writes the script below |
| `cad/crema-open.batch.json` | Generated SolidCraft command script |
| `cad/crema-open.sc` | The SolidCraft design, with reference models of the bought parts (`REF_*`, not for printing) |
| `cad/crema-carrier.*` | The same design with the carrier board in place of the tray |
| `pcb/` | [The carrier board](pcb/README.md): KiCad project, factory files, build notes |
| `jlc/` | Text and file list for a JLC3DP listing |
| `cad/check.py`, `cad/export.py` | The acceptance checks, and the STEP/STL export |

To change something: edit `PARAMS` in `build.py`, then

```
cd cad
python3 build.py
solidcraft-cli run crema-open.batch.json --save crema-open.sc
python3 build.py --carrier
solidcraft-cli run crema-carrier.batch.json --save crema-carrier.sc
python3 check.py && python3 check.py crema-carrier.sc && python3 export.py
```

| If yours differs | Change | Reprint |
|---|---|---|
| Microcontroller board size | `pm_L`, `pm_W`, `pm_pcb_t` | tray |
| Header plastic height, ADC board size | `hdr_h`, `ads_L`, `ads_W` | tray |
| USB plug won't fit the opening | `usb_w`, `usb_h` | tray |
| Tact switch height | `btn_h` (4.3 to 7) | tare cap |
| Switch or bracket too tight | `sb_clr` | switch bracket, base |
| Load cell length or height | `beam_L` (up to 60), `beam_H` | base, carrier, platter |
| Mat size, thickness, recess depth | `mat_d` (up to 95), `mat_t`, `mat_dp` | platter |
| Magnet size | `mag_d`, `mag_h` | carrier, platter |
| Battery | `bat_L`, `bat_W`, `bat_T` | base |

Rerun `check.py` after every change.

## Checks

`check.py` compares the model with numbers written down before modelling. Result for the published files: **99 of 99 pass** for the stacked build, and **116 of 116** for the carrier-board build. The numbers below are for the stacked build.

| Check | Expected | Measured |
|---|---|---|
| Overlaps between any two bodies, bought parts included | 0 | 0 |
| Platter / base / height | 100 / 92 / 30 mm | 100 / 92 / 30 |
| Skirt to wall, radial | 2.0 | 2.0 |
| Platter to corner stops, cell to its stop (as printed) | 1.0, 1.0 | 1.0, 1.0 |
| Plastic between the steel plates and the cell: base, carrier | 2.0, 1.5 | 2.0, 1.5 |
| Floor left under the cell's stop | 1.8 | 1.8 |
| Battery above the floor; four drain holes | 1.5; 3.0 | 1.5; 3.0 |
| Base wall, floor | 2.5, 2.5 | 2.5, 2.5 |
| Plastic outside a corner insert, on the diagonal | 3.9 | 3.9 |
| Recess for the mat: across, depth. Mat above the platter | 90.6, 1.0. 1.0 | 90.6, 1.0. 1.0 |
| Platter over the rib slot, over a magnet | 2.0, 2.4 | 2.0, 2.4 |
| Carrier to the gauge potting, to the board pins | ≥ 1.0, ≥ 1.5 | 1.9, 3.4 |
| Base to the gauge potting | ≥ 0.6 | 0.64 |
| Wall that closes the inner screw recess, 0.8 below its top. It slopes, and is about 0.6 at its thinnest edge | 1.6 | 1.6 |
| Floor-to-wall corner, across | 2.6 | 2.6 |
| Floor ribs, tall rib beside the battery | 2.5, 8 | 2.5, 8 |
| Rib under the load cell to the cell, which can move 1.0 | 2.3 | 2.3 |
| Rib width, on the floor and up the wall | 1.6, 1.6 | 1.6, 1.6 |
| Pill-shaped pocket for each pair of M4 heads | 8.4 × 15.9 | 8.4 × 15.9 |
| Chamfer at the mouth of the insert holes | 0.5 | 0.5 |
| Four wire clips: channel, mouth | 3.2, 1.2 | 3.2, 1.2 |
| Depth of the engraved logo. Its thinnest stroke is 0.75 wide | 0.8 | 0.8 |
| Depth of the simplified logo on the button. Its line is 0.67 wide | 0.5 | 0.5 |
| Platter supported out to | ≥ 30 | 30.6 |
| USB opening | 12.5 × 7.0 | 12.5 × 7.0 |
| Tightest gap while each part is put in: tare cap, switch bracket, electronics, load cell, carrier | ≥ 0.3, 0.25, 0.14, 0.25, 0.25 | 0.35, 0.30, 0.15, 0.30, 0.30 |
| Rebuild with 10 parameter sets (nylon and resin fits, 110 mm platter, bigger board, 7 and 4.3 mm switches, 3 mm heads, wider hole tolerance, 60 mm cell, 13 mm cell) | no overlaps | no overlaps |

`export.py` also checks that both wiring versions give an identical base.

### Stiffness of the base

![Ribs, gussets and wire clips in the base](images/ribs.png)

A simple stress model compared this base with the first rev B base, which had no ribs, corner radius, flares or gussets and was 1.5 mm lower. This one has 12% more plastic in it.

| Load | Moves less by |
|---|---|
| 2 kg on the platter: tilt of the load cell's mount | 53% |
| 2 kg on the platter: sag of the floor | 47% |
| One foot off the table: twist | 30% |
| Squeezing the walls | 7 to 31% |
| 6 kg on the overload stop | 42% |

This is a comparison on a coarse 1 × 1 × 0.5 mm grid with solid plastic, not a strength rating. Nothing has been load tested.

The STLs are watertight, one shell per part. In print orientation the mat recess needs supports, 1 mm high, and the mat hides the marks. The only other unsupported spans are bridges and small round holes: 12.5 mm over the USB opening, 8.4 mm across in the screw pockets, the 0.5 mm deep foot pockets, the 9.1 mm button hole and the 3.5 mm cable-tie tunnel.

## Licence

CERN-OHL-S-2.0. The published copy, with the licence text, is [crema-scale](https://github.com/ondatum-xyz/crema-scale).
