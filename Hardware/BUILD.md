# Build guide

Read each section through before you start it.

## 1. Print

PETG, 0.4 mm nozzle, 0.2 mm layers, **no supports**. The STLs are already the right way up.

| Part | Walls | Infill | Note |
|---|---|---|---|
| `fit-coupon` | 4 | 30 % | print this first |
| `base` | 4 | 30 % | 100 % around the load-cell pedestal and the five stop posts, if your slicer has modifiers |
| `carrier` | 6 | **100 %** | it carries the load: stiffness and creep matter |
| `platter` | 4 | 30 % | the visible top is on the bed; a clean plate gives a clean top |
| `tray` | 4 | 100 % | |
| `tare-cap` | 4 | 100 % | print with a brim |

**Check the coupon**, from the end with the wide round pocket:

| Feature | Should | If not |
|---|---|---|
| Wide round pocket | M4 socket head drops in and sits 0.3 mm below the top | raise `cbore_clear` |
| 4.0 mm hole | insert starts by hand, sinks with heat | `insert_d` |
| 4.2 mm pocket | magnet pushes in flush | `mag_d` |
| 8.9 mm hole | tare cap slides freely | `cap_clr` |
| Rectangle | your USB-C plug's plastic body passes through | `usb_w`, `usb_h` |
| Open slot | tact switch slides in | `btn_body` |

## 2. Solder the boards

**Using the carrier board?** Follow [its page](pcb/README.md) for this step and step 3, and print `usb-face` instead of `tray`. What follows is the stacked build.

Follow **[Stacked build](../../Firmware/BREADBOARD.md#stacked-build-the-default)**, drawn to scale in [`stack.png`](../../Firmware/docs/stack.png). In short:

1. Header strips into the Pro Micro, long pins up, plastic on the component side. Trim the pins under the board: there is 2 mm of room.
2. Rest the CJMCU-1232 on the pins, chip up, crystal away from the USB-C. **Check before soldering:** AINP2 must sit over VCC and GAIN0 over GND.
3. Clip the seven pins marked in the diagram (P0.09, P0.10, P1.06, P1.04, P0.11, P0.02, P0.29) so they stop short of the upper board. Solder the other eleven.
4. Link the ADC's 3.3V, +5V and REFP to the AINP2 pin, and its GND to the GAIN0 pin, with insulated wire on top.
5. Trim every pin to 1.5 mm above the upper board.

| Wire | To | Length |
|---|---|---|
| Load cell red | the 3.3 V link (REFP) | as supplied |
| Load cell black | GND | |
| Load cell green | AINP1 | |
| Load cell white | AINN1 | |
| Tare switch, two diagonal legs | D0 (P0.08) and GND | 90 mm |
| LiPo + / − (optional) | B+ / B− | see step 7 |

Cell wire colours vary. If pressing down makes the weight fall, swap green and white.

## 3. Flash and test on the bench

Do this before anything goes in the case: the reset button ends up under the ADC board.

1. In `Firmware/`: `pio run -e nrf52840 -t upload`, then `pio device monitor` ([details](../../Firmware/README.md)).
2. Type `info` and press on the cell: `raw` must change. Short D0 to GND: it must say it is taring.
3. If the VCC pin reads 0 V, see `VCC_CTRL_ACTIVE_LOW` in `Firmware/src/nrf52/config.h`.

## 4. Inserts, stops and magnets

1. Iron at 230–245 °C. Sink an insert flush into the four corner posts, the round stop near the right of the floor, and the two tray bosses.
2. Wind an M3 × 4 set screw into each of the five **stop** inserts, from above, until it is just below the surface.
3. Glue four magnets into the carrier and let them set. Put a second magnet on each, mark its outer face, and glue it **marked face down into the platter pocket**, so each pair attracts. Test before the glue sets.

## 5. Load cell

![Inside](images/inside.png)

1. Stand the cell on the pedestal, **wired end towards the USB window, label arrow pointing down**.
2. Two M4 × 10 from underneath. Snug with a short hex key, no more: the heads bear on plastic.
3. Loop a cable tie through the anchor beside the cell and tie the lead down with a little slack before it. A pull on the lead must not reach the cell.

## 6. Tare button

**The cap goes in before the switch.** Push the cap out through the wall from inside until its cone seats, then drop the switch into its slot, stem towards the cap, legs either side of the back rib. It should click with no free play. A dab of hot glue behind the switch holds it.

## 7. Battery (optional, unproven)

Nobody has run this design from a battery yet. Leave it out if you're unsure.

- **Check polarity with a multimeter.** LiPo plugs aren't standardised. In the hand-wired build, reversed polarity destroys the board. The carrier board has a transistor (Q1) to block it, not yet tested.
- **LiPo or Li-ion only.** The board charges to 4.2 V, which is unsafe for a LiFePO4 cell.
- Hold the cell in its pocket with foam tape. Nothing sharp may touch it, and it needs a little room to swell.
- The board charges at 100 mA. Only bridge the BOOST jumper (300 mA) for a cell above 500 mAh.
- Battery level relies on a divider that some clones leave out; then it shows as unknown.

## 8. Electronics tray

**Carrier board:** put the face plate in the window, lower the board under its foot, then fit the M3 × 8 steel screw through the foot and the M3 × 6 nylon screw beside the antenna. Go to step 4 below.

1. Slide the board stack onto the tray with the USB-C in the opening. The far end drops in front of the end wall.
2. Fix the Pro Micro to the side walls with two dabs of hot glue.
3. Lower the tray, face plate into the window in the wall. Two M3 × 6 screws.
4. Tape the wires to the floor. **Nothing may touch the cell, the carrier or the platter.** This is the most common cause of drift.

## 9. Carrier and platter

1. Carrier on the free end of the cell, rib up. Two M4 × 10 from above, snug.
2. Platter on top: the slot in its underside goes over the rib, and the magnets pull it down.
3. Press lightly in the middle and at each corner. It must spring back without rubbing anywhere.

## 10. Set the overload stops

The gap depends on your cell, so set it on the real thing, with `pio device monitor` or the app open.

1. Tare. Put about 2.5 kg in the centre.
2. From below, turn the screw **under the cell** up with the 1.5 mm key until the reading starts to fall, then back 1/16 turn.
3. The same for each corner screw.
4. Take the weight off and tare. Press hard in the middle and at each corner: the reading should stop rising, then return to zero.

A drop of low-strength threadlocker on each screw is optional; keep it off the plastic, since some grades crack it.

## 11. Seal and finish

- Stick the feet into the four round pockets.
- Cover the screw recess and the five key holes with waterproof vinyl tape. The recess opens into the case by about 1 mm, so don't skip it.
- Fit the USB plug when no cable is in.

## 12. Calibrate

1. Leave it powered for 5 minutes.
2. Empty platter: `tare`.
3. Known weight in the centre: `cal 200` (use your real grams). It is saved.
4. Check with a second, different weight.
5. Pair: hold the tare button 3 s, then connect from the app.

Then do the tests in [VERIFY.md](VERIFY.md).
