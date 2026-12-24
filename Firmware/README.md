# Crema Scale firmware

Load-cell firmware that implements the BLE scale protocol in [PROTOCOL.md](../PROTOCOL.md). The Crema iOS app connects to it with no changes.

| Env | Hardware | Status |
|---|---|---|
| `nrf52840` (default) | Pro Micro nRF52840 (nice!nano v2 compatible) + CJMCU-1232 (ADS1232) + TAL220 2 kg | **Current prototype.** Wiring: [BREADBOARD.md](BREADBOARD.md) |
| `esp32-c3` | ESP32-C3 SuperMini + HX711 | Legacy first prototype. Still builds |
| `native` | your computer | Unit tests for the shared signal chain |

## Layout
```
lib/ScaleCore/src/
  CremaProtocol.h    BLE UUIDs (strings + LE bytes), payload encoder: the contract with the app
  ScaleCore.*        counts -> grams, EMA, non-blocking tare/cal, stable flag, noise meter (no Arduino deps)
  ScaleConsole.*     serial commands, shared by both boards
src/nrf52/           nRF52840 + ADS1232: main.cpp (Bluefruit BLE, LittleFS), ADS1232 driver, config.h (pins)
src/esp32/           legacy ESP32-C3 + HX711: main.cpp (NimBLE, Preferences), config.h
test/test_scale_core host tests: pio test -e native
```

## Why nRF52840 + ADS1232
- **nRF52840 Pro Micro**: BLE at a few mA (the ESP32-C3 draws tens of mA with the radio on), a LiPo charger on the board, and USB-C. That makes a battery-powered scale possible.
- **ADS1232** instead of the HX711: lower noise at the same 10/80 SPS rates, built-in offset self-calibration, and clean 3.3 V operation with ratiometric reference. It is designed for bridge sensors.
- **ADS1256** (also owned) is overkill here. It has 8 channels and up to 30 kSPS, wants a 5 V analogue supply and SPI, and uses more power. It's worth keeping for a multi-cell platform or for experiments.
- **TAL220 2 kg**: a cup plus an espresso yield is usually under 600 g, so 2 kg leaves headroom for heavy cups and a portafilter while keeping good resolution. Overload protection still matters (see BREADBOARD.md).
- Optional later: the **BNO055** IMU could flag tilt and bumps so the firmware rejects bad readings (for example, a cup being set down). The **BME280** could feed temperature compensation, but it isn't needed yet.

## Build and flash (nRF52840)
```
pio run -e nrf52840                 # or: ~/.platformio/penv/bin/pio run -e nrf52840
pio run -e nrf52840 -t upload       # serial DFU through the Adafruit bootloader
pio device monitor                  # 115200 baud
```
The first build downloads the Nordic nRF52 platform, the Adafruit nRF52 Arduino core and the ARM GCC toolchain, which together take several hundred MB.

The build borrows the `adafruit_feather_nrf52840` board definition, because the nice!nano runs the same Adafruit bootloader and SoftDevice (S140 v6.1.1). Pins are addressed by raw GPIO number (`src/nrf52/nrf_pins.h`), so the Feather's Arduino pin map doesn't matter. To check your bootloader, double-tap RST to GND: a USB drive appears, and its `INFO_UF2.TXT` should name S140 6.1.1.

**If upload fails, use UF2 instead.** Double-tap RST so the drive appears, then:
```
python3 ~/.platformio/packages/framework-arduinoadafruitnrf52/tools/uf2conv/uf2conv.py \
  -f 0xADA52840 -c -o firmware.uf2 .pio/build/nrf52840/firmware.hex
cp firmware.uf2 /Volumes/NICENANO/      # the drive name varies by clone
```

## Calibrate (once)
1. Empty scale → type `tare`.
2. Put a known weight on it: a calibration weight, or water in a tared cup (1 ml ≈ 1 g).
3. Type `cal 200` (use the real grams). The factor is saved to flash: LittleFS on nRF, Preferences on ESP32.

Full procedure and bench tests: [BREADBOARD.md](BREADBOARD.md).

## Serial commands (both boards)
| Command | Does |
|---|---|
| `tare` | Zero the scale. The app's tare (`0x01`) does the same |
| `cal <grams>` | Calibrate with a known weight on the tared scale |
| `factor <n>` | Set counts-per-gram directly |
| `info` | Firmware version (nRF only), weight, stable flag, raw counts, offset, factor, SPS, BLE clients |
| `noise [n]` | Std dev and peak-to-peak in grams over the next n raw samples (default ~10 s) |
| `speed 10\|80` | ADS1232 rate (nRF only), then re-tare. The HX711 rate is set by its RATE pin |
| `mode live\|avg10\|mean` | What the scale reports: the smoothed live weight, the mean of the last 10 raw readings, or the mean of every reading since the last tare or mode change. The app sets it from the Scale tab and holds `live` while a shot runs |
| `log` | Toggle one `seconds,grams,raw` line per second (drift test, paste into a spreadsheet) |
| `stream [s]` | One `ms,raw,grams` line for every raw reading (80 a second) for s seconds (default 30): for noise and spike analysis |
| `pair` | nRF only: open the 60 s pairing window |
| `unpair` | nRF only: forget every paired phone |
| `button [press\|double\|hold <action>]` | nRF only: show or set what the button does while the scale is on. `button reset` goes back to power only |
| `battery` | nRF only: the B+ voltage now and smoothed, the percentage (`unknown` below 2.5 V: no cell, or no divider on P0.04) whether USB power is present, and how long the scale has been idle |

## Behaviour
- The nRF build reads the ADS1232 at 80 SPS by default (gain 128) and runs offset self-calibration at power-up and after each speed change.
- Each raw reading passes a **spike filter** (a lone reading that stands out from the recent ones, such as interference, is replaced by the median of it and its neighbours), then a **vibration filter** (the mean of the last 8 readings), then a light EMA, then an **adaptive stage**: heavy smoothing (about 0.5 s) while the weight holds still, rising smoothly to fast as the reading moves, so a pour is followed with about 0.25 g of lag at 2 g/s and there are no steps. Retuned per rate. Notified to the app at **20 Hz** (int32 centigrams + stable flag).
- **Vibration filter:** 8 readings at 80 SPS last 0.1 s, a whole number of cycles at 50, 60, 100 and 120 Hz, so a pump's shaking averages out. In the unit tests ±2 g of shaking comes out under 0.1 g, where it was up to 0.7 g, including at 24 to 25 Hz as from a rotary pump. **Not measured on a machine yet.** It adds about 0.03 s of delay (0.06 g at 2 g/s). It is off at 10 SPS. The *average of 10* and *mean* outputs don't use it, and `noise` shows the readings before any filter.
- **Zero tracking:** while the scale is stable within 0.5 g of zero, the zero follows the reading at up to 0.02 g/s, so warm-up drift and creep don't show. A tare resets it; `info` shows how far it has moved (`zerotrack=`).
- Measured on the prototype, empty, for 2 minutes after a reflash: raw noise 0.07 g sd, plus a 0.13-0.18 g warm-up drift. Output before: 0.07 g sd, the app's display changed 56 times. After: 0.017 g sd, no display changes.
- *Stable* means the last ~0.4 s of output spans ≤ 0.1 g.
- Tare is non-blocking (16 readings: 0.2 s at 80 SPS) and can be triggered from the app or serial (on the legacy ESP32-C3 board, also its button). While taring, the scale reports 0 g, not stable.
- Advertises as `Crema` with the 128-bit service UUID, because a longer name wouldn't fit in the 31-byte advertising packet. Advertising restarts after a disconnect.

## Bluetooth security (nRF)
Only a phone paired with the scale can read the weight or tare it: both need an encrypted link with a bonded phone (LE Secure Connections, "Just Works", since the scale has no screen for a passkey).

Holding the button for 10 s opens pairing: see [The button](#the-button-nrf).

- **Pairing a phone:** open the pairing window with [the button](#the-button-nrf), then connect from the app and tap Pair when iOS asks. The app then connects only to that scale.
- **Outside the window** the scale hangs up as soon as a phone asks to pair, so the phone stores no keys and nothing needs forgetting in iOS.
- **A device that doesn't encrypt with a known pairing within 10 s is dropped,** so nobody can hold the scale's only connection.
- Bluetooth tare commands closer than 0.5 s apart are ignored.
- Calibration and settings are on USB serial only, and there is no update over Bluetooth: changing them needs the cable.
- **If the app says "Not paired with this iPhone"** after the scale forgot its phones: open the pairing window again; if iOS still refuses, forget *Crema* in Settings › Bluetooth and pair again.

## The button (nRF)
**While the scale is off, any press switches it on.** No setting changes that. The press that switches it on does nothing else.

While it is on, each kind of press can be given a job. As shipped, the button is for power only:

| Press | As shipped | Can be |
|---|---|---|
| Short | nothing, only restarts the idle clock | `none`, `off`, `tare`, `pair` or `mode` (next of live, average of 10, mean) |
| Double | nothing | the same |
| Hold 2 s | `off` | the same |

Set it over USB, for example `button press tare`, `button double mode` or `button hold none`. It is kept in flash. With a job on the double press, a short press acts 0.35 s later, because the scale waits to see whether a second one follows. A press moves the scale a little, so a tare from the button may need a second try.

**Holding the button for 10 s always opens pairing,** whatever the settings, on battery or USB, and whether the scale was on or off. Then pair one phone within 60 s. The light blinks slowly while pairing is open.

On battery, as shipped, the scale switches off 2 s into that hold. Keep holding: at 10 s it starts again with pairing open.

To forget every paired phone, type `unpair` over USB.

The press logic has unit tests. **None of it has been tried on a real button yet.**

## Switching off (nRF, 0.6 and later)
On battery the scale switches off when you hold the button for 2 s, and by itself. On USB power it never does.

| When | LED | Set in `PowerPolicy.h` |
|---|---|---|
| The button is held for 2 s, as shipped | one blink | `button` command |
| 5 minutes without use: no button, no change over 2 g | one blink | `idleMs`, `moveG` |
| 30 minutes without use, with a phone connected | one blink | `idlePhoneMs` |
| The cell stays below 3.3 V for 10 s | five blinks | `lowMv`, `lowMs` |

The load cell and ADC lose power and the chip stops, so the drain falls to the module's own standby current. **Press the button to switch it back on.** It zeroes itself once as it starts, so take the cup off first; after that, tare from the app. Plugging in USB also restarts it. The timing has unit tests; the current it draws when off hasn't been measured.

**Some SuperMini boards leak when off.** [Other builders report](https://github.com/joric/nrfmicro/wiki/Alternatives) about 0.7 mA on batches with a 5.6k resistor on the VCC switch, and under 20 µA on good ones. By calculation 0.7 mA empties a 600 mAh cell in about 5 weeks. Measure yours before you rely on a battery: [VERIFY.md](../Hardware/VERIFY.md).

## Legacy ESP32-C3 + HX711
`pio run -e esp32-c3 -t upload`. Wiring: HX711 DT→GPIO4, SCK→GPIO5, VCC→3V3, tare button on GPIO9 (BOOT), LED on GPIO8. Bridge the HX711's RATE pin to VCC for 80 SPS. Load cell red E+, black E−, white A−, green A+.

## Next
- Battery Service (0x180F) from the Pro Micro's battery divider (P0.04).
- Temperature compensation and creep correction (BME280 or the ADS1232's TEMP input).
- Tilt and bump rejection with the BNO055.
- An onboard display and a timer button (protocol commands 0x02/0x03 are reserved).
