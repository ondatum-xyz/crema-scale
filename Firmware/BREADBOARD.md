# Breadboard prototype: Pro Micro nRF52840 + ADS1232 + TAL220 2 kg

The first breadboard build of the Crema scale, using parts already on hand. Firmware: `pio run -e nrf52840` (see [README.md](README.md)).

## Parts
| Qty | Part | Role |
|---|---|---|
| 1 (of 2) | Pro Micro nRF52840 (nice!nano v2 compatible) | MCU, BLE, USB-C, LiPo charger |
| 1 (of 2) | CJMCU-1232 (TI ADS1232 breakout) | 24-bit load-cell ADC |
| 1 (of 2) | TAL220(A) 2 kg single-point load cell | Sensor |
| 1 | Momentary push button | Wake and pair |
| — | Breadboard, jumper wires, 2.54 mm headers | |
| 2 | Plates (acrylic, aluminium or 3D printed), M4/M5 screws, spacers/washers | Base and platform |
| opt. | 10 µF + 100 nF capacitors | Extra decoupling at the ADS1232 if the breakout lacks it |
| opt. | 3.7 V LiPo (JST to B+/B−) | Battery operation; charges over USB |

Not used yet: the ADS1256 (overkill for one cell), the BNO055 (could reject readings taken while the scale is tilted or bumped), and the BME280 (could drive temperature compensation later).

## Wiring

## Stacked build (the default)

![Stacked boards](docs/stack.png)

The CJMCU-1232 sits directly on the SuperMini nRF52840's (Pro Micro's) own header pins: chip side up, crystal end away from the USB-C, far edges flush. The firmware's default pin map (`CREMA_STACKED 1` in `src/nrf52/config.h`) matches this. The diagram ([`docs/stack.svg`](docs/stack.svg), regenerated with `python3 docs/stack.py`) is to scale.

1. **Check the orientation first.** With the ADS sitting on the pins, unsoldered, the Pro Micro pin under the ADS's **AINP2** hole must be **VCC 3.3V**, and the one under **GAIN0** must be **GND**. If not, the ADS is flipped.
2. **Clip 7 Pro Micro pins** so they stop below the ADS: P0.09, P0.10, P1.06 (D9), P1.04 (D8), P0.11 (D7), P0.02, P0.29. They would land on the ADS's 3.3V, GND, +5V, GND, REFP, AINN1 and AINP1.
3. **Solder the other 11** through both boards.
4. **Jumpers on top:** AINP2 pin (= VCC 3.3 V) to the ADS's 3.3V, +5V and REFP holes. GAIN0 pin (= GND) to an ADS GND hole. The two GND holes are joined on the CJMCU board; confirm with a continuity test.
5. **Load cell:** green to AINP1, white to AINN1, red to the 3.3 V jumper (REFP or +5V), black to GND.
6. **Button** on D0 (P0.08) to GND. **LiPo** on **B+ and B−**: the 13th hole on each side, at the USB-C end (B− on the D-pin side, B+ on the VCC side). RAW is also battery +. Leave those two holes without header pins and solder the battery wires straight in.

| ADS1232 pin | Lands on | Firmware |
|---|---|---|
| DOUT | D5 P0.24 | input |
| SCLK | D6 P1.00 | bit-banged clock |
| PDMN | D4 P0.22 | high = run |
| SPEED | D3 P0.20 | 80 / 10 SPS |
| GAIN1 | D2 P0.17 | high |
| GAIN0 | GND | fixed low, so **gain 64** (GAIN1:GAIN0 = 10) |
| A0 | P1.13 | low = AIN1 |
| TEMP | P1.11 | held low |
| CLKIN | P1.15 | held low before the ADS is powered (internal oscillator) |
| AINN2 / AINP2 | P0.31 / VCC | unused channel |

**Gain 64** gives an input range of ±25.8 mV against the cell's ~3.3 mV at 2 kg, about **535 counts per gram** (the default factor in this build), still far finer than the 0.1 g display. A factor calibrated at gain 128 is stored separately and isn't reused, so run `cal` once on the stack.

**SuperMini notes.** The SuperMini has 13 holes per side: the usual 12 Pro Micro pins plus B− / B+ at the USB-C end, so the stack is unaffected (the ADS sits flush with the far end). P1.01, P1.02 and P1.07 are three more holes about 4 mm in from the far end; they end up under the ADS and stay empty. P0.13 HIGH turns the board's VCC pin on (`VCC_CTRL_ACTIVE_LOW = false`). The BOOST jumper raises LiPo charging from 100 to 300 mA; only bridge it for a cell larger than 500 mAh (the 603040 is about 700 mAh).

## Side-by-side breadboard build

Set `CREMA_STACKED 0` (or build with `-DCREMA_STACKED=0`) and wire as below. The diagram uses the chip's pin names: on the CJMCU board, DVDD is the **3.3V** pin, AVDD is **+5V**, AIN1P/AIN1N are **AINP1/AINN1**, PDWN is **PDMN**, and REFN is tied to GND on the board.

![Wiring diagram](docs/wiring.png)

The diagram ([`docs/wiring.svg`](docs/wiring.svg), regenerated with `python3 docs/wiring.py`) has a connection checklist at the bottom you can print and tick off. The tables below say the same thing.

Labels differ between Pro Micro clones and CJMCU revisions, so **check the silkscreen on your boards**. The nRF GPIO column is what the firmware uses (`src/nrf52/config.h`).

### Load cell → ADS1232
| TAL220 wire | Signal | CJMCU-1232 pin |
|---|---|---|
| Red | E+ (excitation +) | AVDD (3.3 V). Also tie REFP here |
| Black | E− (excitation −) | AGND / GND. Also tie REFN here |
| Green | A+ (signal +) | AIN1P (AIN1+) |
| White | A− (signal −) | AIN1N (AIN1−) |

- **REFP/REFN** must be the bridge excitation (REFP = AVDD = E+, REFN = GND = E−). That makes the reading ratiometric, so supply drift cancels out. Many CJMCU-1232s already tie these on the board, which you can confirm with a multimeter. If yours exposes them as pins, wire them, and ideally take REFP from the E+ wire at the cell.
- If the weight goes *down* when you press, swap green and white. Alternatively, leave them and let `cal` learn a negative factor.
- Twist the four cell wires together and keep them away from the USB cable.

### ADS1232 → Pro Micro nRF52840
| CJMCU-1232 pin | Pro Micro pin | nRF GPIO | Notes |
|---|---|---|---|
| DVDD | VCC | (3.3 V out) | Switched by P0.13; the firmware turns it on at boot |
| AVDD | VCC | (3.3 V out) | Separate wire from DVDD back to VCC if you can |
| GND / AGND / DGND | GND | | Use one ground point at the Pro Micro |
| DOUT (DRDY/DOUT) | D2 | P0.17 | Input |
| SCLK | D3 | P0.20 | Idles low |
| PDWN | D4 | P0.22 | High = run |
| SPEED | D5 | P0.24 | Firmware: high = 80 SPS, low = 10 SPS |
| GAIN0 | D6 | P1.00 | Firmware sets gain 128 (both high) |
| GAIN1 | D7 | P0.11 | |
| A0 | D8 | P1.04 | Low = AIN1 (load cell) |
| TEMP | GND | | Must be low for normal measurement |
| CLKIN | GND | | Selects the internal oscillator (skip if the board has a crystal fitted) |

### Other
| Part | Pro Micro pin | nRF GPIO |
|---|---|---|
| Button | D9 → button → GND (stacked build: D0, P0.08) | P1.06 (internal pull-up) |
| Status LED | on-board blue LED | P0.15. Lit while taring/calibrating |
| VCC switch | internal | P0.13 (`VCC_CTRL_ACTIVE_LOW` in config.h) |

Avoid D18 (P1.15). The borrowed Feather board definition drives it as an LED at boot.

## Power
- **USB-C** on the Pro Micro powers everything for bench work. The board's regulator feeds its **VCC** pin (3.3 V), which feeds both ADS1232 supplies and the bridge. The TAL220 is a ~1 kΩ bridge, so excitation draws ~3.3 mA and the ADS1232 ~1 mA, well within the regulator's budget.
- **VCC is switched** on nice!nano-style boards (P0.13). The firmware turns it on. If the VCC pin measures 0 V while the firmware is running, flip `VCC_CTRL_ACTIVE_LOW` in `src/nrf52/config.h`. Clones differ.
- **AVDD and DVDD both run at 3.3 V.** The ADS1232 accepts 2.7–5.3 V on each, and 3.3 V logic matches the nRF52840 directly, so no level shifting is needed.
- **Reference = excitation (3.3 V).** With gain 128 the input range is ±VREF/(2·128) = ±12.9 mV. The TAL220's ~1 mV/V output gives ~3.3 mV at 2 kg, inside the range with plenty of headroom. That works out to roughly **1000–1100 counts per gram**, which is the firmware's default factor before calibration.
- **Battery (optional):** a 1S LiPo on B+/B− charges over USB-C. From firmware 0.6 the scale switches off when idle or empty ([README](README.md)); the button wakes it.
- **Decoupling:** most CJMCU-1232s have 0.1 µF on each supply. If readings are noisy, add 10 µF + 100 nF across AVDD-GND right at the module.

## Gain, speed and channel settings
The firmware drives GAIN0, GAIN1, SPEED and A0 itself, so no jumpers are needed:

| Setting | Pins | Value used |
|---|---|---|
| Gain | GAIN1:GAIN0 = 11 | **128** (00 = 1, 01 = 2, 10 = 64) |
| Speed | SPEED | **80 SPS** at boot (high). Type `speed 10` for 10 SPS (low), the quietest mode |
| Channel | A0 | **AIN1** (low) |
| Temp sensor | TEMP | off (strap to GND) |

If your CJMCU board has solder jumpers or pull resistors on these pins, leave them open so the GPIOs control the pins. To save Pro Micro pins you can strap them instead, for example GAIN0/GAIN1 to DVDD for gain 128 and SPEED to DVDD for 80 SPS. Then set that pin's constant to `-1` in `config.h`. A strapped SPEED pin disables the `speed` command.

The firmware runs the ADS1232's **offset self-calibration** (26 SCLKs) at power-up and after every speed change, then re-tares.

## Mounting the TAL220
```
                    cup
  ════════════════════════════════════   platform (top plate)
                              ▐▌         spacer, load end only
       ┌──────────────────────────┐
       │fixed    (gauges)     load│      TAL220 beam, arrow pointing down
       └──────────────────────────┘
        ▐▌                               spacer, fixed end only
  ════════════════════════════════════   base (bottom plate)
```
- **Fixed end**: bolt one end of the beam to the base, through a spacer (stacked washers, 3–5 mm) so the beam sits clear of the base.
- **Load end**: bolt the other end to the platform, again through a spacer, so the platform touches the beam only at that end.
- The middle of the beam, where the gauges sit under the white potting, must not touch either plate. It has to flex freely.
- **Screws:** each end has two threaded holes. On most TAL220s these are **M4 at one end and M5 at the other**, so check yours with a screw before buying bolts. Use screws that **don't protrude past the beam** into the other plate. A protruding screw stops the beam flexing and the reading saturates.
- Mount the beam so the **arrow on the label points in the direction of the load** (down).
- Centre the platform over the beam's middle. Single-point cells tolerate off-centre loads, but check this with the corner test below.
- **Overload protection matters.** A 2 kg cell is typically rated for about 150% safe overload. Tamping on the scale, leaning on it, or dropping a portafilter can exceed that and permanently bend the beam. Add a **stop screw** under the free corner of the platform, set with a gap of a sheet or two of paper (~0.1–0.2 mm). Full-scale deflection is only a fraction of a millimetre. Adjust the gap until the stop touches at about 2.5 kg.

## Calibration (with a known weight)
1. Power from USB and leave it **5 minutes** to warm up. The bridge and ADC drift while they warm.
2. Open the serial monitor (`pio device monitor`, 115200).
3. With the empty platform (and nothing else), type `tare` and wait for `tared`.
4. Place a known weight in the centre. Use something in the range you'll actually weigh: a 100–500 g calibration weight, or water in a container tared first (1 ml ≈ 1 g at room temperature, if measured carefully).
5. Type `cal <grams>`, e.g. `cal 200`, and keep the scale still for about a second. You'll see `calibrated: factor=… counts/g (saved)`. The factor is stored in flash and survives reboots.
6. Verify with a different known weight. It should read within ±0.1 g. Remove it, check that the empty scale returns to 0.00 ± 0.05 g, and re-`tare` if not.
7. If the factor is wildly off from ~1000 counts/g, check REFP/REFN, the gain pins and the cell wiring.

## Bench test checklist
Record the results. They decide whether the next revision needs better shielding, a different rate, or temperature compensation.

- [ ] **Bring-up:** VCC pin reads 3.3 V. Serial prints `ready` with no "ADS1232 not responding". `info` shows `raw` changing when you press the beam.
- [ ] **BLE:** the Crema app (Scale ▸ Crema Scale) finds and connects to `Crema`. The live reading updates smoothly. The app's Tare zeroes the scale. A short press of the button only flashes the light.
- [ ] **Noise at 10 SPS:** `speed 10`, wait 5 s, `noise 100` (10 s). Note the sd and p-p in grams. Goal: sd ≤ 0.02 g.
- [ ] **Noise at 80 SPS:** `speed 80`, `noise 800` (10 s). Note the sd and p-p. Goal: sd ≤ 0.1 g raw. The EMA-filtered output in the app should hold steady to 0.1 g with the stable flag on.
- [ ] **Drift over 10 minutes:** `tare`, then `log` for 10 minutes with the platform empty. Paste the output into a spreadsheet. Goal: < 0.2 g wander. Repeat with ~300 g on the platform to see creep.
- [ ] **Response to a pour:** tare a cup, then pour water at roughly espresso rate (1–3 g/s) for ~30 s while watching the app's shot chart. Check that the curve is smooth with no visible lag (< ~0.3 s), that *stable* drops during the pour and returns about 1 s after you stop, and that the final weight matches a kitchen scale within ±0.2 g.
- [ ] **Linearity and repeatability:** weigh 0 / 100 / 500 / 1000 g (or water equivalents) three times each. Errors should be < 0.1% of the reading.
- [ ] **Corner load:** move the same weight to each corner of the platform. The reading should change < 0.2 g.
- [ ] **Overload stop:** press down firmly by hand. The stop screw should take the force (reading saturates, then returns to zero after release with no lasting offset).
- [ ] **USB vs battery (if fitted):** compare noise with the USB cable plugged into a laptop vs on LiPo alone.

## What has to be done by hand
- Solder header pins to the Pro Micro and the CJMCU-1232.
- Solder or crimp the TAL220's four wires to header pins or a screw terminal. They're thin, so add strain relief.
- Strap TEMP and CLKIN to GND, and confirm REFP/REFN are tied to AVDD/GND (on the board or with wires).
- Check that the bootloader is the Adafruit nRF52 UF2 bootloader with S140 6.1.1 (double-tap RST, read `INFO_UF2.TXT`).
- Cut or drill two plates, add spacers, mount the TAL220 as above, and set the overload stop.
