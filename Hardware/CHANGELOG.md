# Changelog

## Rev B.8

- **The button carries the simplified Crema logo:** a cup seen from above, its handle at 3 o'clock, engraved 0.5 mm deep. The cup is in the middle of the cap.
- The cap is round, so turn it until the handle points right when you fit it. A fingertip can straighten it later.
- Only the tare cap changed. It fits any rev B.6 or B.7 base, and an older cap still works.

## Firmware 0.9

- **Hold the button for 2 seconds to switch the scale off,** on battery. A press switches it on, as before.
- **The button can be given other jobs** while the scale is on: short press, double press and hold can each be off, tare, pair, change mode or nothing. Set with `button` over USB. As shipped it is for power only, and switching on can't be changed.
- **Hold the button for 10 seconds to pair,** not 3. It always works: on battery or USB, on or off, whatever the settings. On battery the scale switches off after 2 seconds; keep holding.
- **The button no longer forgets phones.** Type `unpair` over USB instead.
- Tested in software, not yet on a real button.

## Firmware 0.5.1, published here with 0.9

- **Calibrating over Bluetooth works.** Earlier versions in this repository rejected the command without saying so.
- A phone paired with an older version is told once that the scale's services have changed, then reconnects.
- `info` over USB shows the firmware version.

## Rev B.7

- **A round silicone mat in the top.** The platter has a recess 90.6 mm wide and 1 mm deep for a 90 × 2 mm mat, with a small chamfer round it.
- The platter's plate is 5 mm thick, not 4, so the plastic under the recess is as thick as before. The scale is 1 mm taller, and the mat stands 1 mm above that.
- The platter now needs supports in the recess. The mat covers the marks they leave.
- Only the platter changed. It fits any rev B.6 base and carrier.
- New renders of every view that shows the top.

## Firmware 0.8

- **Averages out the pump's shaking.** The live weight uses the mean of the last 8 readings, 0.1 s, which cancels shaking at 50 and 60 Hz. The spike filter now replaces only readings that stand out, because the old one turned fast shaking into a slow wobble. Tested in software, not yet on a machine.
- The weight follows a pour about 0.03 s later than before.

## Firmware 0.7

- **The button wakes the scale and no longer tares it.** Tare from the app. Holding it for 3 seconds still opens pairing, and for 10 seconds still forgets every phone. No printed part changes; the button's part is still called `tare-cap`.

## Rev B.6

Every part checked against [JLC3DP's limits](https://jlc3dp.com/help/article/3d-printing-design-guideline) for small features.

- **Switch bracket:** the ledge under the switch was 0.9 mm, below the 1.0 mm that nylon needs. It is now 1.2 mm, the bridge over the switch legs 1.2 mm, and the walls beside the legs 1.4 mm. The button sits 0.3 mm higher to make room.
- **Wire clips:** fingers 1.6 mm thick, not 1.4. Two of them stood 0.1 mm from a rib and two 0.4 to 0.5 mm, too narrow to print or clean out. Now they join it.
- **Tray:** two slits of 0.1 and 0.5 mm beside the board's cradle are closed.
- **Logo** 0.8 mm deep, not 0.5, so a clear coat doesn't fill it. It sits 1 mm further from the switch bracket's insert.
- **STEP files with the looser fits**, in `step/nylon/` and `step/resin/`. A service gets true curves from them. Those directly in `step/` have the tight fits of a home printer.
- The base and the bracket changed: print both. The bracket is 0.8 mm wider, so it doesn't fit an older base.

## Rev B.5

- **The scale has a name: Crema Tara.** The app and the firmware still call it `Crema`, so nothing needs pairing again.
- **A new logo** in the underside and on the back of the carrier board: a cup on its dial, over lettering drawn in single strokes of even width. `cad/logo.py` draws it, so no font is needed. The board's copper, holes and outline are unchanged, so it stays rev C.
- **Pill-shaped pockets for the load-cell screws**, in the base and the carrier, in place of rectangular ones. The round ends are centred on the screws.
- **The steel plate under each pair has round ends too**, to fit, and is 1 mm longer: 15.5 × 8 × 1 mm. It has about 1.7 times the area of the bare heads. An old rectangular strip doesn't fit a new part unless you file its corners round.
- A 0.5 mm chamfer at the mouth of all seven insert holes, and in the fit coupon. It centres the insert and gives the plastic it pushes up somewhere to go.
- The base, the carrier and the coupon changed. Rev B.4 prints still work, with the old strips.

## Rev B.4

- The wire clip beside the board is 2 mm lower and holds one pair of wires, so the plugs of the rev C board slide in and out over it.
- Only the base changed. A rev B.3 base also takes the rev C board, but then connect the plugs before you lower the board.

## Rev B.3

Fixes from a design review. From rev B.2, print the base, carrier, USB face and coupon again.

- **Steel strips under both pairs of load-cell screws.** The heads pressed on a thin layer of plastic, which creeps and lets the zero drift. A 1 mm strip roughly doubles the area. The scale is 1.5 mm taller for it: 29 mm.
- **No brass beside the antenna.** The second board screw is nylon in both versions and cuts its thread in the plastic. Seven inserts, not eight.
- **Load cell wires run along the floor** under the board's front edge, through a gap in the cross rib, instead of across the front of the antenna.
- **The battery sits 1.5 mm above the floor** on three raised strips. Four 3 mm drain holes, and small gaps in the ribs that lead to them.
- Space on the floor for the plugs of a battery extension lead.
- 1.8 mm of floor under the cell's overload stop, was 0.8 mm.
- Wire clips have a 1.2 mm mouth, was 1.6 mm, so they hold ordinary plug leads.
- Guide: unplug USB before connecting a battery; retighten the load-cell screws after a day; more wire in the parts list.
- Firmware 0.6 switches the scale off on battery, when idle or empty. The tare button wakes it.

## Carrier board, rev C

- **The plugs now go in from the side.** The sockets are side-entry JST PH (S4B-PH-K and S2B-PH-K). With the vertical ones, the wires bent about 1 mm under the moving platter; now the plugs stay 7 mm or more below the moving parts.
- The board is 1.9 mm longer at the plug end. Same holes and pin map.
- "LiPo +" is printed beside the pin, where it can still be read with the modules fitted. The plug pins are also marked on the back.

## Carrier board, rev B

- All three plugs moved to the end away from the antenna. The battery's plug is nearest the battery, so most packs need a shorter lead.
- R1 (1 kΩ) in the button line: the battery's plug also fits the button's socket.
- Same outline, holes and pin map. A rev A board fits the case, but its load cell wires cross the antenna.

## Rev B.2

- **The tare button can now be assembled.** In rev B.1 the cap had to pass between the wall and a fixed switch holder with 0.3 mm to spare in total, and only glue held the switch. The switch now sits on a small bracket (`switch-bracket.stl`) that goes in after the cap, slides to set the feel, and is held by one M3 × 6 screw.
- `check.py` moves the cap, switch, electronics, load cell and carrier along their assembly paths and measures the tightest gap.
- One base for both wiring versions, checked on every export. `small-parts.stl` prints the small parts for both.
- The recess of the inner load-cell screw is closed at the end by a sloped face. It used to break out through the end of the raised block.
- Print files with looser fits for black nylon, white resin and clear resin.
- A stiffer base: floor ribs, gussets, a radius where the floor meets the walls, and flared feet on the bosses. The corner posts blend into the walls and floor with a 3 mm radius, and every rib is 1.6 mm wide, on the floor and up the wall.
- Four clips that hold the button and battery wires clear of the load cell. The button wires of the hand-wired stack are now 180 mm long, not 90.
- "crema" and "ondatum" on the underside of the base and on the carrier board.
- The battery plug's polarity is confirmed against Adafruit's and SparkFun's board files. No wiring change.
- 0.1 mm more clearance around the tare cap.
- A longer [build guide](BUILD.md), an [ordering guide](ORDERING.md) and [safety notes](../README.md#safety).
- From rev B.1: print the base and the switch bracket again. You need one more insert and one more M3 × 6 screw.

## Carrier board, rev A

- An optional [circuit board](pcb/README.md) that replaces the hand wiring. The base, carrier, platter and tare cap don't change; the tray becomes a small USB face plate.
- Firmware build `nrf52840_carrier` for its pin map.
- One transistor (Q1) blocks a battery plugged in backwards.

## Rev B.1

- **Round recesses for the M4 socket heads**, in place of hexagons. The heads are round, so the hexagons were wrong. Each pair of screws shares one round-ended pocket.
- Key holes are 12-sided, so they look round. True 2.5 mm circles export as very short segments, which make some printers stutter.
- Softer shape: 17 mm corners instead of 10, a 2.5 mm taper under the base, a 1.6 mm chamfer on the platter, and rounded USB corners. The working heights, the load path and the fits are unchanged.
- New suggested colours: off-white platter, near-black base and tray, gold button.
- Print the base, tray, carrier, platter and coupon again if you started from rev B. The tare cap is unchanged.

## Rev B (this folder), against rev A (`Hardware/`)

**Kept:** the 100 mm footprint and 27.5 mm height, the cell and its orientation, recesses for M4 socket heads, 2 mm of plastic under each head, simple corner posts, screw-adjusted stops, the skirt, the 4 × 1.5 mm magnets, the board stack and its firmware pin map.

| Change | Why |
|---|---|
| **The load spacer became a carrier under the whole platter** | See below. This is the important one |
| Electronics on a removable tray with its own USB face plate | Clone boards differ. A mismatch now costs a 3 cm³ part instead of the base, and the electronics come out with two screws |
| USB opening raised: its sill is 6.6 mm above the inside floor (1.1 mm in rev A) | Water on the floor no longer reaches the connector |
| Captive tare cap with a cone seat | Rev A needed a tall switch poking through an open hole. The common 5 mm switch now fits, and other heights only need a new cap |
| Screw holes stretched ±0.3 mm along the cell | Hole spacing varies between cells |
| Cable-tie anchor for the cell lead | Rev A had no strain relief |
| Set screws M3 × 4 instead of M3 × 5 | They can be wound fully down |
| Fit coupon | Finds a bad fit in 5 cm³ of plastic |
| Model rebuilt from one parameter list in a short script, with automatic checks | Rev A's cradles sat at fixed coordinates, and its hexagons didn't follow their parameters |
| STLs in print orientation | |

### Why the carrier

In rev A the platter rests on the spacer between x = 11 and x = 30, but the cup stands at x = 0. The load is outside the support, so only two pairs of magnets keep the platter from tipping towards the USB side.

Calculated, assuming each pair pulls 0.3 to 0.45 kgf (not measured):

| Load position | Rev A platter lifts at about |
|---|---|
| Centre | 0.8 to 1.2 kg |
| 30 mm towards the USB side | 0.2 to 0.35 kg |

Above that, part of the load would go to the corner stops and the scale would read low. It also means the 2.5 kg stop setting can't be done as described. In rev B the support reaches 30.6 mm in every direction and that moment goes through the M4 screws.

**To see it on a rev A scale:** put 300 to 500 g near the USB edge and compare the reading with the centre.

### Costs

One larger part (carrier 14 cm³, spacer 3 cm³), two more inserts, two more screws and four more magnets.
