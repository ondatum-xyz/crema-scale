# Bill of materials

The base and most parts are the same for both wiring versions. Specs only, so you can buy anywhere. **Measure what arrives:** clones vary.

## Electronics

| Qty | Part | Spec to look for |
|---|---|---|
| 1 | nRF52840 Pro Micro board | "nice!nano v2 compatible" or "SuperMini nRF52840". 33 × 18 mm, USB-C, Adafruit UF2 bootloader. For battery use, avoid batches with a 5.6k resistor on the VCC switch: they are [reported](https://github.com/joric/nrfmicro/wiki/Alternatives) to leak about 0.7 mA when off |
| 1 | ADS1232 breakout, CJMCU-1232 | 23.5 × 18.5 mm, two rows of 9 holes, 15.24 mm between rows |
| 1 | Load cell | 2 kg single-point (parallel beam), **58 × 12.7 × 12.7 mm, 4 × M4 tapped**, holes 4.5 and 12 mm from each end. Longer 75–80 mm cells with M4 + M5 holes don't fit |
| 1 | Tact switch | 6 × 6 mm through-hole, 5 mm total height |
| 2 | Pin header strip (stack only) | 1 × 12, 2.54 mm, 2.5 mm plastic |
| 1 | LiPo (optional) | 1S 3.7 V, 603040 (6 × 30 × 40 mm), **with a protection circuit** |
| – | Wire | 28–30 AWG silicone, 1 m in total: two 180 mm button wires, short links, and two 180 mm battery wires if you fit one |

**With the [carrier board](pcb/README.md)** you don't need the 1 × 12 headers or most of the wire. Its own parts list is on that page.

## Hardware

| Qty | Part | Use |
|---|---|---|
| 4 | M4 × 10 socket head cap screw (ISO 4762, head 7 × 4 mm), stainless | load cell, both ends. Longer than 14 mm hits the stop |
| 2 | **Steel plate, 15.5 × 8 × 1 mm**, round ends, two 4.5 mm holes 7.5 mm apart | under each pair of M4 heads. See below |
| 2 | M3 × 6 socket head cap screw | 1 switch bracket, 1 electronics tray. The carrier board uses an M3 × 8 in place of the second |
| 1 | M3 × 6 **nylon** screw | beside the antenna, both versions |
| 5 | M3 × 4 set screw, flat point, 1.5 mm key | overload stops |
| 7 | M3 heat-set insert, 4 mm long, for a 4.0 mm hole | 5 stops, 1 electronics, 1 switch bracket. Buy a spare to test in the coupon |
| 8 | Disc magnet, 4 mm diameter × 1.5 mm | 4 pairs, platter to carrier |
| 1 | Round silicone mat, 90 mm diameter × 2 mm, food grade | lies in the platter. Or cut one from a 2 mm sheet. For another size, change `mat_d` and `mat_t` |
| 4 | Silicone bumper foot, 10 mm diameter × 2.5 mm, self-adhesive | feet |
| 1 | Cable tie, 2.5 mm wide | load-cell lead |
| – | CA glue, hot glue (stack only), Kapton tape, foam tape, waterproof vinyl tape | |
| 1 | JST PH 2-pin extension lead, 100 mm (carrier board with a battery only) | only if the pack's own wires are under about 130 mm |
| 1 | Silicone USB-C dust plug (optional) | splash protection |

**The steel plates** stop the screw heads from sinking into the plastic. Each is an 8 mm bar with round ends, to fit the pill-shaped pockets. Have them laser cut from [`step/strip.dxf`](step/strip.dxf) (in mm; two, 1 mm stainless). Or make them from 8 × 1 mm flat bar: drill the holes and file both ends round. Take the burrs off. Two ordinary M4 washers don't fit side by side. The scale goes together without the plates, but then expect the zero to drift more and check the screws often.

**No heat-set inserts?** Set `insert_d` to 2.7 mm and let the M3 screws cut their own thread. It wears if you adjust it often.

## Printed parts

| Qty | File | Volume |
|---|---|---|
| 1 | `base.stl` | 47 cm³ |
| 1 | `platter.stl` | 46 cm³ |
| 1 | `carrier.stl` | 15 cm³ |
| 1 | `small-parts.stl` | 5 cm³: the four parts below in one print |
| (1) | `switch-bracket.stl` | 0.3 cm³ |
| (1) | `tare-cap.stl` | 0.3 cm³ |
| (1) | `tray.stl` | 3 cm³, for the hand-wired stack |
| (1) | `usb-face.stl` | 1 cm³, for the carrier board |
| 1 | `fit-coupon.stl` | 5 cm³ |

About 150 g of PETG if every part were solid (calculated at 1.27 g/cm³); less at the infill below.

## For calibration

A known weight between 100 and 500 g, and about 2.5 kg of anything steady (a jug of water) to set the overload stops.
