# To check on a physical print

CAD proves that parts fit each other at nominal size. It doesn't prove anything below. **None of it has been tested on rev B.**

Parts from a printing service vary more than the fits allow for. Test the coupon first: see [ORDERING.md](ORDERING.md).

## Measure before printing

- [ ] Load cell: 58 × 12.7 × 12.7 mm; holes 4.5 and 12 mm from the ends; M4 at **both** ends
- [ ] Gauge potting no more than 1.9 mm proud, and inside x = −12 … +9 mm from the middle
- [ ] Microcontroller 33 × 18 × 1.0 mm; USB-C overhangs its end by about 1 mm; underside clear 4 mm either side of the centre line
- [ ] Header plastic 2.5 mm; ADC board 1.6 mm thick (both assumed)

## Print and fit

- [ ] Every coupon feature
- [ ] Bridges over the USB opening and the screw pockets are flat enough for the steel plate to seat
- [ ] Inserts stay put when a stop is pressed hard. There is 1.8 mm of floor under the cell's stop
- [ ] The nylon screw beside the antenna holds in its bare 2.6 mm hole, and still does after five refits
- [ ] Water poured on the floor inside (no electronics fitted) runs out of the four drain holes and doesn't reach the battery's raised strips
- [ ] With the board screwed in, each plug can be pushed home and pulled out again
- [ ] Each wire clip keeps hold of a wire when the base is turned over
- [ ] Tray face plate sits flush in the wall; two screws hold it against pushing and pulling a USB cable
- [ ] The cap goes in from inside, and the switch bracket slides in behind it
- [ ] The switch bracket stays put after 100 presses
- [ ] Tare cap moves freely, clicks, and doesn't rattle or stick when wet
- [ ] Magnets hold the platter when the scale is picked up by it, and let go without straining the cell

## Carrier board

- [ ] Bench checks on [its page](pcb/README.md) pass before power is applied
- [ ] Reversed battery: before fitting the modules, feed J2 backwards from a bench supply (4.2 V, 50 mA limit). No current, and nothing on the Pro Micro's B+ pad
- [ ] **Reversed battery with USB in.** Not covered by the test above: with USB in, the module drives B+ itself, which could hold Q1 on. Modules fitted, USB in, feed J2 backwards through a 100 Ω resistor from the same limited supply and measure the current. Until someone has done this, always unplug USB before you connect a battery
- [ ] USB cable goes fully home, and pushing it doesn't flex the board
- [ ] Bluetooth range compared with the stacked build
- [ ] `noise 800` compared with the stacked build

## Battery drain when off

- [ ] Meter in the battery lead, µA range, USB unplugged, scale switched off with the button. Under about 25 µA is good. About 0.7 mA means the processor board has the leaky 5.6k resistor: swap the board. Start on the mA range, because the scale draws more while it is on
- [ ] It switches on with a quick tap, 50 times out of 50, and stays off after a long hold until the next press
- [ ] Holding it past 2 s switches it off, and letting go doesn't switch it back on
- [ ] Plugging in USB while it is off starts it
- [ ] Holding for 10 s opens pairing (slow blink) every time: on battery from on, on battery from off, and on USB. Letting go between 2 and 10 s on battery leaves it off
- [ ] With `button press tare`: the press that switches it on doesn't tare again, and later presses do

## Weighing

- [ ] **Corner test:** the same 200 g at the centre and near all four corners. Aim for under 0.2 g difference
- [ ] **USB-edge test:** 500 g at the left edge. This is what the carrier is meant to fix
- [ ] Noise: `noise 800`. The rev A prototype measured about 0.017 g sd filtered at rest; rev B should be compared with that, not assumed equal
- [ ] Linearity with at least three weights; return to zero after each
- [ ] Creep: 300 g for 10 minutes with `log`. Repeat a week later, since PETG settles under screws even with the steel plates. Check that the four M4 screws are still snug
- [ ] Heat: a cup of hot water for 5 minutes, then remove it and watch the zero

## Overload and load path

- [ ] Real deflection at 2.5 kg. If it is over about 0.8 mm, raise `stop_gap`
- [ ] Carrier stiffness. Calculated about 0.4 mm of sag at its far edge per kg placed there, for solid PETG at 1.8 GPa, ignoring the platter
- [ ] After pressing hard on each corner, the zero returns

## Not covered at all

- Battery operation, charging and heat in the closed case
- What the scale draws from the battery when it has switched itself off, and that the button wakes it. The timing has only been tested in software
- Splash resistance: nothing has been wetted. No IP rating is claimed
- Bluetooth range in the case. The board's antenna may sit under the ADC board, depending on the clone
- Drop, dishwasher, and food-contact safety. PETG prints have gaps that hold dirt; use a cup
