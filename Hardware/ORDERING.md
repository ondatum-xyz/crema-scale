# Order the parts instead of making them

You can have the printed parts and the carrier board made, then assemble the scale with the [build guide](BUILD.md). You still need a soldering iron and the electronics in [BOM.md](BOM.md).

> [!WARNING]
> **Nobody has ordered or built this set yet.** Rev B.8 and the carrier board have only been checked in CAD. Order the fit coupon first, and the smallest quantity of everything else. The finished scale **isn't waterproof and has no IP rating**: read the [safety notes](../README.md#safety).

The files work with any 3D printing service and board maker. JLC is used as the example because its two shops, [JLC3DP](https://jlc3dp.com) for prints and [JLCPCB](https://jlcpcb.com) for boards, can [share one order](https://jlc3dp.com/help/article/How-to-combine-orders-for-JLC3DP-and-JLCPCB-products).

## 1. Printed parts

Pick a finish, then upload the files from its folder one by one, in **millimetres**, one of each. Order `fit-coupon.step` by itself first.

| | Black nylon | Opaque white | Clear |
|---|---|---|---|
| | ![Black nylon](images/finishes/nylon-black.jpg) | ![White resin](images/finishes/resin-white.jpg) | ![Clear resin](images/finishes/resin-clear.jpg) |
| Folder | [`step/nylon/`](step/nylon) | [`step/resin/`](step/resin) | [`step/resin/`](step/resin) |
| JLC3DP material | [MJF PA12-HP](https://jlc3dp.com/help/article/PA12-HP-Nylon), black | [SLA 9600](https://jlc3dp.com/help/article/photosensitive-9600-resin), matte white | [SLA 8001](https://jlc3dp.com/help/article/photosensitive-8001-resin), transparent |
| Print in it | everything | everything **except** `carrier` and `switch-bracket`: take those from `step/nylon/`, in nylon | the same as white |
| Softens at about | 175 °C | 59 °C | 53 °C |
| Inserts | melted in | **glued in** | **glued in** |
| Good for | daily use: **the one to choose** | looks | looks |

These are pictures of the model, not of real parts.

> [!CAUTION]
> **The two resins are for looks more than for use.** They soften near the temperature of a hot cup, so the platter can sag or mark. Resin is also brittle, and a load cell mounted on it may drift. Always use the silicone mat, don't stand hot metal on it, and keep it out of the sun. Nobody has tested either one.

| File | Size, mm | Volume | Needed for |
|---|---|---|---|
| `fit-coupon.step` | 62 × 16 × 7 | 5 cm³ | **first order** |
| `base.step` | 92 × 92 × 24 | 47 cm³ | every build |
| `platter.step` | 100 × 100 × 10.5 | 46 cm³ | every build |
| `carrier.step` | 61 × 61 × 6.8 | 15 cm³ | every build |
| `tare-cap.step` | 11 × 11 × 6.4 | 0.3 cm³ | every build |
| `switch-bracket.step` | 10.8 × 14.5 × 8.6 | 0.3 cm³ | every build |
| `usb-face.step` | 17.5 × 26.5 × 12.5 | 1 cm³ | carrier board |
| `tray.step` | 46.5 × 27.5 × 17.5 | 3 cm³ | hand-wired stack |

The last two are small. Order both if you haven't decided. These are STEP files, which hold true curves. If a service only takes STL, the same parts are in `stl/nylon/` and `stl/resin/`. Leave out `small-parts.stl`: services may refuse several parts in one file.

**Resin builds:** never heat an insert in resin, because it can crack. The insert holes in `step/resin/` are 4.8 mm wide so that inserts drop in. Fix each one with a little epoxy, with an oiled screw in it to keep glue out of the thread. Ask for clear parts to be finished on the outside only, since sanding changes the fits. Clear parts also show every wire and solder joint.

**A button in an accent colour:** order `tare-cap.step` in SLA 9600 with matte spray paint. JLC3DP offers sky blue, white, silver, red and black. For any other colour, such as the amber in the picture, print the cap at home or paint a white one. The cap in `step/resin/` has 0.45 mm of room all round, enough for a thin coat.

**Other materials:** ABS or ASA works too, with the files in `step/nylon/`. PLA softens under hot cups and creeps under load. Carbon-fibre nylon or metal near the antenna can weaken Bluetooth.

**Tolerance is the weak point.** The files directly in `stl/` and `step/` are for a tuned home printer, with fits of 0.15 to 0.35 mm. Those in `step/nylon/` and `step/resin/` have 0.25 to 0.45 mm instead, and larger magnet pockets. [JLC3DP quotes ±0.3 mm](https://jlc3dp.com/capabilities/3d-printing-service) for MJF and FDM, and warns that large flat parts can warp. So:

- Try every feature of the coupon with your own screws, inserts, magnets and switch before you order the rest.
- Expect to file the edges of the USB face or tray, and to open a hole or two with a drill bit turned by hand.
- Nylon needs a hotter iron for the inserts than PETG. Practise on the coupon.
- Nylon is slightly porous and stains. Don't put food directly on it.

## 2. Carrier board

Skip this for the hand-wired stack.

Upload [`pcb/fab/crema-carrier-C-gerbers.zip`](pcb/fab/crema-carrier-C-gerbers.zip) as it is, and leave everything else at its default:

| Setting | Value |
|---|---|
| Layers | 2 |
| Size (read from the file) | 75.5 × 34.9 mm |
| Quantity | the minimum |
| Thickness | 1.6 mm |
| Copper | 1 oz |
| Surface finish | any; lead-free if you can |
| Colour | any |
| Assembly | no |

Compare the preview with [this picture](images/carrier-board.png) before you pay.

Assembly isn't worth ordering. The two modules have to be bought separately, and everything but one optional transistor is an easy through-hole part. The [board's page](pcb/README.md#order-it) lists what goes on it.

## 3. Everything else

Buy the modules, load cell, connectors, screws, inserts and magnets from [BOM.md](BOM.md). Then start at [step 1 of the build guide](BUILD.md#1-choose-how-to-wire-it).
