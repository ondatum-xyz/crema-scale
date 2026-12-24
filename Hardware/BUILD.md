# Build guide

From a pile of parts to a calibrated scale. Read a whole step before you start it, and do the check at the end before moving on.

> [!WARNING]
> **Not waterproof, and it has no IP rating.** This is an untested prototype for people who are comfortable with soldering and small electronics. Read the [safety notes](../README.md#safety) first. Unplug it before you open it, and disconnect the battery.

> **Status:** rev B.8 has been checked in CAD, including whether every part can be put in, but nobody has printed it yet. The carrier board hasn't been made yet either. If a step doesn't work, please open an issue.

**Steps**

1. [Choose how to wire it](#1-choose-how-to-wire-it)
2. [Get the parts and tools](#2-get-the-parts-and-tools)
3. [Print the fit coupon](#3-print-the-fit-coupon)
4. [Print the parts](#4-print-the-parts)
5. [Fit the inserts](#5-fit-the-inserts)
6. [Fit the stop screws and magnets](#6-fit-the-stop-screws-and-magnets)
7. [Solder the electronics](#7-solder-the-electronics): [carrier board](#7a-carrier-board) or [hand-wired stack](#7b-hand-wired-stack)
8. [Flash and test on the bench](#8-flash-and-test-on-the-bench)
9. [Mount the load cell](#9-mount-the-load-cell)
10. [Fit the button](#10-fit-the-button)
11. [Fit the battery (optional)](#11-fit-the-battery-optional)
12. [Fit the electronics](#12-fit-the-electronics)
13. [Fit the carrier and platter](#13-fit-the-carrier-and-platter)
14. [Set the overload stops](#14-set-the-overload-stops)
15. [Seal the underside](#15-seal-the-underside)
16. [Calibrate and pair](#16-calibrate-and-pair)
17. [If something is wrong](#17-if-something-is-wrong)

## 1. Choose how to wire it

| | Carrier board | Hand-wired stack |
|---|---|---|
| What it is | Both modules side by side on a circuit board you order | One module soldered on top of the other, with wire links |
| Soldering | Straightforward: pin headers and plugs | Fiddly: clipped pins and wires on small pads |
| Load cell, button, battery | Plug in | Soldered on |
| Tested | Design only | This wiring runs on the working prototype |
| Small printed part | `usb-face` | `tray` |

**The base is the same for both.** So are the platter, carrier, tare cap and switch bracket, so you can print now, choose later, or change over with two screws. `small-parts.stl` holds the small parts for both; put the one you don't use aside.

> Two things are called *carrier*. The **carrier** is the printed plate under the platter. The **carrier board** is the circuit board.

## 2. Get the parts and tools

Buy what is in [BOM.md](BOM.md). To have the parts and the board made for you, see [ORDERING.md](ORDERING.md).

**Tools**

- Soldering iron with a fine tip, solder and side cutters. A second old tip or an insert tip for the heat-set inserts
- Hex keys: 1.5 mm (stops), 2.5 mm (M3), 3 mm (M4, a short one)
- Multimeter with a continuity beeper and a diode test
- Calipers
- A computer with USB, and a USB-C cable that carries data
- A known weight of 100 to 500 g, and about 2.5 kg of something steady

**Measure before you print.** Clones vary, and the parts are drawn around these sizes:

| Part | Should be | If yours differs |
|---|---|---|
| Load cell | 58 × 12.7 × 12.7 mm, holes 4.5 and 12 mm from each end, M4 at **both** ends. The coating in the middle must start at least 17 mm from the end | up to 60 mm long: change `beam_L`. An M5 hole at one end: wrong cell |
| Pro Micro | 33 × 18 × 1.0 mm | `pm_L`, `pm_W`, `pm_pcb_t` |
| CJMCU-1232 | 23.5 × 18.5 mm | `ads_L`, `ads_W` |
| Tact switch | 6 × 6 mm, 5 mm tall including the stem | 4.3 to 7 mm: change `btn_h` |
| M4 screw heads | 7 mm across, 4 mm high | `shcs_head_d`, `shcs_head_h` |

[Hardware/README.md](README.md#files) shows how to change a number and rebuild the files.

## 3. Print the fit coupon

`stl/fit-coupon.stl` is one small block with every critical fit in it. It costs 5 cm³ of plastic and can save you a base. Print it with the same material and settings as the real parts, or order it first if someone else is printing for you.

Start from the end with the wide round pocket:

| Feature | Should | If not, change |
|---|---|---|
| Wide round pocket | take one end of a steel plate and an M4 socket head on it. Too tight: `strip_clr`. Head too high: `cbore_clear` | `strip_clr`, `cbore_clear` |
| Small hole beside it, 2.6 mm | take a steel M3 screw, which cuts its own thread | `pilot_d` |
| 4.0 mm hole with a chamfer | let an insert start by hand, then sink with heat (use a spare) | `insert_d` |
| 4.2 mm pocket | take a magnet, flush | `mag_d` |
| 9.1 mm hole | let the tare cap slide freely | `cap_clr` |
| Rectangle | let the plastic body of your USB-C plug through | `usb_w`, `usb_h` |
| Open slot | let the tact switch slide in with a little play | `sb_clr` |

**Check:** every row passes. A tight hole can be opened with a drill bit turned by hand.

## 4. Print the parts

PETG, 0.4 mm nozzle, 0.2 mm layers, **no supports except under the platter**. The files are already the right way up. Avoid PLA: it softens under hot cups and creeps under load.

| File | Qty | Walls | Infill | Note |
|---|---|---|---|---|
| `base` | 1 | 4 | 30 % | 100 % around the load-cell pedestal and the five stops, if your slicer has modifiers |
| `platter` | 1 | 4 | 30 % | the visible top is on the bed: a clean plate gives a clean top. **Turn supports on, from the bed only**: they fill the 1 mm recess for the mat, which hides the marks |
| `carrier` | 1 | 6 | **100 %** | it carries the load, so stiffness matters |
| `small-parts` | 1 | 4 | 100 % | tray, USB face, switch bracket and tare cap in one go. Use a brim |

`tray`, `usb-face`, `switch-bracket` and `tare-cap` are also there one by one, for reprints.

**Check:**

- [ ] The base sits flat, the screw pocket underneath is clean, and its steel plate drops in
- [ ] The tare cap slides through the hole in the base wall **from the inside** and stops on its cone
- [ ] The tray or USB face drops into the window in the wall. File its edges if it binds
- [ ] The switch bracket slides between its two guides

## 5. Fit the inserts

> **Resin parts:** don't use heat. Glue the inserts in, as described in [ORDERING.md](ORDERING.md#1-printed-parts).

![Where the seven inserts go](images/steps/inserts.jpg)

![An insert above its hole, small end down](images/steps/insert.jpg)

Seven M3 inserts, all from above:

| Where | Qty | For |
|---|---|---|
| Tops of the corner posts | 4 | overload stops |
| Round boss on the floor, on the button side of the middle | 1 | stop under the load cell |
| Round boss beside the USB window | 1 | tray or carrier board |
| Block beside the button hole | 1 | switch bracket |

1. Set the iron to about 230 to 245 °C for PETG. Work in moving air.
2. Stand an insert on its hole, small end down. The chamfer centres it. Rest the tip in it and let the weight of the iron do the work.
3. Stop when it is flush. Press a flat piece of metal on it for a few seconds while it cools, so it sets level.

The second round boss, between the two boards, has a smaller 2.6 mm hole and **no insert**: brass there would weaken the Bluetooth signal. Wind a steel M3 screw in and out of it once, so it cuts a thread for the nylon one.

**Check:** an M3 screw winds into each insert by hand and stands upright, and the nylon screw winds into the hole without an insert.

## 6. Fit the stop screws and magnets

**Stop screws**

1. Wind an M3 × 4 set screw into each of the four corner inserts and the one under the load cell. Leave each **just below the surface**. You'll set them in step 14.
2. Look at the underside. The 1.5 mm key must reach each screw through its small hole.

**Magnets**, four pairs:

1. Glue one magnet into each pocket in the top of the carrier. Wipe off any glue that stands proud. Let it set.
2. Drop a second magnet onto each one, so it finds its own way round. Mark the face you can see.
3. Lift them off one at a time and glue each into the platter pocket at the same corner, **marked face into the pocket**.
4. Before the glue sets, offer the platter up to the carrier: all four corners must pull.

> [!CAUTION]
> These magnets are small enough to swallow, and two swallowed magnets can cause serious internal injury. Keep them away from children and pets, and count them.

## 7. Solder the electronics

Do 7a **or** 7b. Nothing is plugged in during this step.

### 7a. Carrier board

![Carrier board](images/carrier-board.png)

The board and its parts list are described on [its own page](pcb/README.md).

1. **Q1**, only if you'll use a battery. It is the one small part: tin one pad, tack a leg, check it is straight, then solder the other two. It only fits one way.
2. **C1** (10 µF) and **C2** (100 nF). Either way round.
3. **R1** (1 kΩ), either way round. Then **J1, J2, J3**: match the outline printed on the board, with the openings facing off the end of the board. Press them flat before you solder. J2 is only for a battery.
4. **Pin headers**: push the short ends down through the board, black plastic on top. Solder one pin at each end, check they stand upright, then do the rest. Trim the tails underneath to 1.5 mm.
5. **Modules**, chip side up: the Pro Micro with its **USB-C over the "USB-C" mark**, the CJMCU-1232 with its **crystal at the "crystal end" mark**. Solder, then trim the pins on top.
6. **Load-cell lead.** Join the cell's wires to a 4-pin JST PH lead by colour and cover each joint with heat-shrink: red to **R**, green to **G**, white to **W**, black to **B**. Leads don't follow a colour code, so go by the letters on the board, not the lead's own colours.
7. Leave the button lead for step 10.

**Check, unpowered, with the multimeter:**

- [ ] VCC to GND: no beep. Battery + to −: no beep
- [ ] J3 to the Pro Micro's D9: about 1 kΩ on one pin
- [ ] Q1 fitted: diode test, red probe on J2 +, black on the Pro Micro's B+. Expect about 0.5 to 0.7 V, and nothing with the probes swapped
- [ ] The Pro Micro's B− beeps to GND. If it doesn't, don't fit J2

### 7b. Hand-wired stack

![Stacked boards, to scale](../Firmware/docs/stack.png)

The [wiring page](../Firmware/BREADBOARD.md#stacked-build-the-default) has the full pin table.

1. Solder a header strip into each side of the Pro Micro: long pins up, black plastic on the component side. Leave the two battery holes at the USB end empty. Trim the pins underneath to under 2 mm.
2. Rest the CJMCU-1232 on the pins **without soldering it**: chip up, crystal away from the USB-C, far edges level.
3. **Stop and check.** The pin under **AINP2** must be the Pro Micro's **VCC**, and the pin under **GAIN0** must be **GND**. If not, the board is the wrong way round.
4. Lift it off. Clip these seven pins so they can't touch the upper board: **P0.09, P0.10, P1.06, P1.04, P0.11, P0.02, P0.29**.
5. Put it back and solder the other eleven.
6. With thin insulated wire on top, link:
   - the AINP2 pin to **3.3V**, **+5V** and **REFP**
   - the GAIN0 pin to **GND**
7. Trim every pin to 1.5 mm above the upper board.
8. Solder on the load cell:

| Load cell wire | To |
|---|---|
| Red | REFP (part of the 3.3 V link) |
| Black | GND |
| Green | AINP1 |
| White | AINN1 |

9. Solder a 180 mm wire to **D0 (P0.08)** and another to **GND**, for the button. Leave the far ends free. They go the long way round, through the clips.

**Check, unpowered:**

- [ ] VCC to GND: no beep
- [ ] None of the seven clipped pins beeps to the pad above it, apart from the ones that are both GND

## 8. Flash and test on the bench

Do this before anything goes in the case, while everything is easy to reach.

1. Install [PlatformIO Core](https://docs.platformio.org/en/latest/core/installation/index.html). Download this repository and open a terminal in `Firmware/`.
2. Plug in the USB cable. Build and upload the version that matches your wiring. The first build downloads several hundred MB.

   Carrier board:

   ```bash
   pio run -e nrf52840_carrier -t upload
   ```

   Hand-wired stack:

   ```bash
   pio run -e nrf52840 -t upload
   ```

3. If the upload fails, briefly connect RST to GND twice in a row. A USB drive appears: use the [UF2 method](../Firmware/README.md#build-and-flash-nrf52840). For the carrier board, swap `nrf52840` for `nrf52840_carrier` in the path of the `.hex` file.
4. Open the serial monitor and type the commands below, each followed by Enter:

   ```bash
   pio device monitor
   ```

**Check:**

- [ ] It starts without "ADS1232 not responding"
- [ ] `info`, then press on the free end of the cell and type `info` again: `raw` has changed
- [ ] Pushing **down** makes the weight go **up**. If not, swap green and white
- [ ] Touch the two button wires together for a moment (on the carrier board, the two pins of J3): the light flashes
- [ ] With the wrong build the scale doesn't read. Go back to step 2 and try the other one

Unplug it.

## 9. Mount the load cell

![The load cell and its two lower screws](images/steps/cell.jpg)

![The raised block. Its sloped face closes the end of the screw recess](images/steps/mount.jpg)

1. Find the arrow on the cell's label. It must point **down**, and the **wired end goes towards the USB window**.
2. Stand the cell on the raised block and line up the two holes.
3. Drop a **steel plate** into the pocket underneath, then fit two **M4 × 10** screws through it. Start both by hand, then tighten with a short 3 mm key until snug, and stop there. The plate spreads the pressure, but there is still plastic between it and the cell.
4. Tighten them again a day later, before you calibrate: the plastic settles.
5. Push a cable tie through the tunnel in the small block next to the cell. Tie the lead down, leaving a little slack between the tie and the cell.

**Check:**

- [ ] The cell is parallel to the walls, and its free end touches nothing
- [ ] The screw heads are inside the pocket, not proud of the underside
- [ ] Pulling on the lead moves the tie, not the cell

## 10. Fit the button

The cap goes in from the inside, then the switch comes up behind it on its own bracket.

**Solder the switch into its bracket, on the bench**

![Switch in its bracket, from behind](images/steps/switch.jpg)

1. Straighten the four legs. Turn the switch so two legs go through each slot, and push it in until its back is flat on the plate.
2. The four legs are two joined pairs. Find two that beep **only while the button is pressed**; two diagonally opposite legs always work.
3. Solder a wire to each of those two: the 180 mm wires of the stack, or a 2-pin JST PH lead at least 150 mm long for the carrier board. It has no polarity.
4. Bend all four legs outwards a little so the switch can't fall out, and trim them. Nothing may stick out below the foot.

**Fit the cap**

![The cap goes down behind the wall, then outwards](images/steps/cap.jpg)

5. Lower the cap behind the wall, small end towards the middle of the scale. Push it out through the hole until its cone seats. About 1 mm shows outside. Turn it until the cup's handle on its face points right.

**Fit the bracket**

![The bracket drops between its guides](images/steps/bracket.jpg)

6. Hold the cap out with a finger. Lower the bracket between its guides, well back from the cap.
7. Start an **M3 × 6** screw through the slot. Leave it loose.
8. Slide the bracket forward until the switch just touches the cap **without clicking**. Check that the cup's handle still points right. Tighten the screw.

![Finished button](images/steps/button-done.jpg)

**Check:**

- [ ] Pressing the cap clicks, and it comes back every time, also when pressed near its edge
- [ ] It isn't pressed all the time (beeper on the two wires). If it is, slide the bracket back a little
- [ ] The slot gives 0.8 mm each way. If that isn't enough, your switch is a different height: change `btn_h`

## 11. Fit the battery (optional)

> [!CAUTION]
> **Nobody has run this design from a battery yet.** A LiPo cell that is shorted, punctured, crushed, wet or wired backwards can catch fire. If you aren't sure, skip this step: the scale works from USB.

1. Use a 1S LiPo or Li-ion cell, 603040, **with a protection circuit**. Not LiFePO4: the board charges to 4.2 V, which is unsafe for it.
2. **Measure the polarity** at the plug with a multimeter. No standard fixes the polarity of battery plugs, and the wire colours can be wrong.
   - Carrier board: J2 is wired like Adafruit's and SparkFun's boards, so their 1S packs should plug straight in. Packs from other sellers are often the other way round. Match the + and − printed beside J2. Q1 is there to block a reversed cell, but that hasn't been tested on a real board.
   - Hand-wired: + to **B+**, − to **B−**. There is no protection, and a reversed cell destroys the board. Insulate each wire until it is soldered.
   - **Unplug USB before you connect or disconnect a battery.** With USB in, the board can already be driving the battery line, and what happens to a reversed cell then hasn't been tested.
3. Feel the battery pocket for sharp edges or stray plastic and remove them.
4. The battery's wires need about 130 mm to reach J2 through the clips (about 180 mm to the hand-wired stack). If the pack has less, use a JST PH extension lead, and check its polarity too. The joined plugs lie on the floor in the corner between the button and the wall, where there is 20 × 5 × 6 mm for them. Don't cut the pack's own wires.
5. Hold the cell on the three raised strips in its pocket with foam tape. They keep it off the floor if water gets in. Leave it a little room to swell. No screw, pin or wire end may touch it.
6. Leave the BOOST jumper open. It triples the charging current, which is only for cells above 500 mAh.

Watch the first charge from start to finish, on a surface that can't burn. Stop if the cell gets warm or swells.

## 12. Fit the electronics

Both versions drop into the same window and use the same two bosses.

**Carrier board**

![Carrier board and USB face go in together](images/steps/board.jpg)

1. Lay the load cell's wires side by side along the floor, about 12 mm from the middle of the case, through the gap in the cross rib. They end up under the board's front edge.
2. Slide the USB face onto the USB-C socket, with its foot flat on the board. Hold them together: the face can't be added afterwards.
3. Lower both, face into the window, and check that no wire is pinched.
4. Fit the **M3 × 8 steel** screw through the foot and the **M3 × 6 nylon** screw beside the antenna. No metal there: it weakens the Bluetooth signal.
5. With **USB unplugged**, plug in the load cell (J1), the button (J3) and the battery if you have one (J2). The plugs slide in sideways, from the wall. There is about 10 mm of room, so push them home with a fingertip or a blunt tool, never by the wires. J2 and J3 are the same size: the battery goes in the one marked **LiPo**, nearest the load cell.

**Hand-wired stack**

![Tray and stack](images/steps/tray.jpg)

1. Slide the stack onto the tray, USB-C first, until the socket sits in the opening and the far end drops in front of the end wall.
2. Hold the Pro Micro to the side walls with two dabs of hot glue. Keep it off the USB socket.
3. Lower the tray, face into the window. An **M3 × 6** steel screw beside the USB window, and an **M3 × 6 nylon** one at the far end, beside the antenna.

**Both: tidy the wires**

![The wires in their clips, carrier board version](images/steps/wires.jpg)

Four clips in the floor lead the button and battery wires around the free end of the load cell.

1. Press the wires into each clip **one at a time**. The mouth is 1.2 mm wide, so ordinary plug leads, 1.3 to 1.6 mm across, press through and stay in. Thinner wires can lift out: add a dab of hot glue. Don't bend the fingers open, above all in resin.
2. Battery: along the clip beside the battery, then with the button wires through the next two. The last clip, beside the board, is lower and only has room for the button wires.
3. Load cell: from its cable tie, along the floor **under the front edge of the board** (or tray), through the gap in the cross rib. On the carrier board, come up between the end of the board and the wall, just past the last clip, and turn into J1. Keep these wires out of the space between the two modules: the antenna is there.
4. Tape down any loop that stands up.

**Check:**

- [ ] **No wire touches the free end of the cell**, or can rise up to the carrier or platter. This is the most common cause of a drifting scale
- [ ] The USB cable goes fully home, and the board doesn't move when you push it in
- [ ] The scale still answers `info`, and the light still flashes when you press the button

![Inside, with the carrier board](images/inside-carrier-board.png)

## 13. Fit the carrier and platter

![Carrier](images/steps/carrier.jpg)

1. Lay the carrier on the free end of the cell, magnets and raised rib **up**, with its open slot over the rest of the cell.
2. Drop the second **steel plate** into its pocket, then two **M4 × 10** screws from above, snug. The heads must sit below the top of the rib.

![Platter](images/steps/platter.jpg)

3. Lower the platter. The slot in its underside goes over the rib, and the magnets pull it home.
4. Clear any support left in the round recess, so its floor is flat. Lay the mat in it. Don't glue it.

**Check:**

- [ ] The gap around the skirt is even, about 2 mm
- [ ] Press lightly in the middle and at each corner: it springs back and rubs nowhere
- [ ] The mat lies flat and stands about 1 mm above the platter
- [ ] Lift the platter off and put it back: the reading returns to where it was

## 14. Set the overload stops

The stops take the load before the cell bends too far. The right gap depends on your cell, so set it on the finished scale. You need the reading in view (serial monitor or app) and access from below: rest the scale's edges on two equal blocks.

![Underside](images/underside.png)

1. Tare. Put about 2.5 kg in the middle of the platter.
2. **Under the cell first:** with the 1.5 mm key, turn the screw up until the reading just starts to fall. Turn it back 1/16 of a turn.
3. Do the same for each corner screw.
4. Take the weight off and tare again.

**Check:** press hard in the middle and at each corner. The reading stops climbing, and returns to zero afterwards.

Threadlocker is optional. Use a drop of a low-strength one on the thread only, since some grades crack plastic.

## 15. Seal the underside

1. Stick the four feet into their round pockets.
2. Cover the screw pocket and the five small key holes with waterproof vinyl tape. Don't skip the pocket: it opens into the case.
3. Leave the four **3 mm drain holes** open. They let water out if some gets in.
4. Fit a USB-C dust plug when no cable is in.

This keeps drips out. **It doesn't make the scale waterproof.**

## 16. Calibrate and pair

1. Leave it powered for 5 minutes to warm up.
2. In the serial monitor, with an empty platter: `tare`.
3. Put your known weight in the middle and type `cal 200`, using its real weight in grams. The scale saves the result.
4. Check with a second, different weight.
5. **Pair:** hold the button for 10 seconds until the light blinks slowly, then connect from the app within a minute. On battery the scale switches off on the way: keep holding. To forget every paired phone, type `unpair` over USB.
6. **Optional: give the button other jobs.** As shipped it is for power: press to switch on, hold 2 seconds to switch off (on battery). `button press tare` makes a short press tare, for example. The [firmware page](../Firmware/README.md#the-button-nrf) lists the choices.

Calibrate again if you change from one wiring version to the other: they measure at different gains.

Now go through [VERIFY.md](VERIFY.md). Its corner test is the quickest way to find a mistake in steps 9 to 14.

## 17. If something is wrong

| What you see | Likely cause |
|---|---|
| No serial port | Charge-only USB cable, or the board is in its bootloader: unplug it and plug it back in |
| "ADS1232 not responding" | Firmware for the other wiring version, or a bad joint on the data, clock or power-down pin |
| VCC pin reads 0 V | Some clones switch it the other way: see `VCC_CTRL_ACTIVE_LOW` in `Firmware/src/nrf52/config.h` |
| Weight falls when you press | Green and white swapped, or the cell is upside down |
| Reading stuck at a limit | A cell wire is off, or a screw is so long that it stops the cell bending |
| Reads low above a certain weight | A stop is set too high: repeat step 14 |
| Different reading at each corner | The platter or carrier rubs, or a stop touches |
| Slow drift | A wire touches the cell, carrier or platter; or it hasn't warmed up |
| Button always pressed, or never clicks | Slide the bracket back or forward (step 10) |
| Battery flat after a few weeks unused | Some processor boards leak when off: measure it, see [VERIFY.md](VERIFY.md#battery-drain-when-off) |
| Scale is off when you come back to it | On battery it switches off after 5 minutes without use, or when the battery is empty (five blinks). Take the cup off and press the button |
| App can't pair | The one-minute window has closed: hold the button for 10 seconds again. If it still fails, forget *Crema* in the phone's Bluetooth settings |
