# Order the parts instead of making them

You can have the printed parts and the carrier board made, then assemble the scale with the [build guide](BUILD.md). You still need a soldering iron and the electronics in [BOM.md](BOM.md).

> [!WARNING]
> **Nobody has ordered or built this set yet.** Rev B.2 and the carrier board have only been checked in CAD. Order the fit coupon first, and the smallest quantity of everything else. The finished scale **isn't waterproof and has no IP rating**: read the [safety notes](../README.md#safety).

The files work with any 3D printing service and board maker. JLC is used as the example because its two shops, [JLC3DP](https://jlc3dp.com) for prints and [JLCPCB](https://jlcpcb.com) for boards, can [share one order](https://jlc3dp.com/help/article/How-to-combine-orders-for-JLC3DP-and-JLCPCB-products).

## 1. Printed parts

Upload the files from [`stl/`](stl) one by one, in **millimetres**, one of each. Order `fit-coupon.stl` by itself first.

| File | Size, mm | Volume | Needed for |
|---|---|---|---|
| `fit-coupon.stl` | 62 × 16 × 7 | 5 cm³ | **first order** |
| `base.stl` | 92 × 92 × 22.5 | 42 cm³ | every build |
| `platter.stl` | 100 × 100 × 9.5 | 43 cm³ | every build |
| `carrier.stl` | 61 × 61 × 6.3 | 14 cm³ | every build |
| `tare-cap.stl` | 11 × 11 × 6.4 | 0.3 cm³ | every build |
| `switch-bracket.stl` | 10 × 14.5 × 8 | 0.3 cm³ | every build |
| `usb-face.stl` | 16 × 26.5 × 12.5 | 1 cm³ | carrier board |
| `tray.stl` | 46.5 × 27 × 16 | 3 cm³ | hand-wired stack |

The last two are small. Order both if you haven't decided. Leave out `small-parts.stl`: it is those parts in one file for home printing, and services may refuse several parts in one file.

**Material:** choose **MJF nylon (PA12)**. It is tough, and takes heat-set inserts. ABS or ASA by FDM is the second choice.

| Avoid | Why |
|---|---|
| Resin (SLA) | brittle, and heat-set inserts can crack it |
| PLA | softens under hot cups and creeps under load |
| PA12-CF, metal | carbon fibre and metal near the antenna can weaken Bluetooth |

**Tolerance is the weak point.** The parts were drawn for a tuned home printer, with fits of 0.15 to 0.35 mm. [JLC3DP quotes ±0.3 mm](https://jlc3dp.com/capabilities/3d-printing-service) for MJF and FDM, and warns that large flat parts can warp. So:

- Try every feature of the coupon with your own screws, inserts, magnets and switch before you order the rest.
- Expect to file the edges of the USB face or tray, and to open a hole or two with a drill bit turned by hand.
- Nylon needs a hotter iron for the inserts than PETG. Practise on the coupon.
- Nylon is slightly porous and stains. Don't put food directly on it.

## 2. Carrier board

Skip this for the hand-wired stack.

Upload [`pcb/fab/crema-carrier-A-gerbers.zip`](pcb/fab/crema-carrier-A-gerbers.zip) as it is, and leave everything else at its default:

| Setting | Value |
|---|---|
| Layers | 2 |
| Size (read from the file) | 73.6 × 34.9 mm |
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
