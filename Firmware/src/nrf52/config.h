#pragma once
// Pro Micro nRF52840 (nice!nano v2 compatible) + CJMCU-1232 (ADS1232) + TAL220 2 kg.
// Pins are raw nRF52840 GPIO numbers (P0.xx = xx, P1.xx = 32 + xx), so they don't depend on the
// Arduino variant the build borrows (adafruit_feather_nrf52840). Wiring: ../../BREADBOARD.md.
#include "ScaleCore.h"
#include "nrf_pins.h"
#include "ADS1232.h"

// Board layout. 1 = CJMCU-1232 stacked on the Pro Micro's own header pins (docs/stack.png):
// 7 Pro Micro pins clipped, 2 jumpers on top, GAIN0 lands on GND so the gain is 64.
// 0 = boards side by side on a breadboard, wired as in docs/wiring.png (gain 128).
#ifndef CREMA_STACKED
#define CREMA_STACKED 1
#endif

#if CREMA_STACKED
//                          Pro Micro label   ADS1232 pin (lands straight on it)
constexpr int8_t PIN_ADC_DOUT  = P0(24);  // D5   DOUT/DRDY (input)
constexpr int8_t PIN_ADC_SCLK  = P1(0);   // D6   SCLK
constexpr int8_t PIN_ADC_PDWN  = P0(22);  // D4   PDMN  (high = run)
constexpr int8_t PIN_ADC_SPEED = P0(20);  // D3   SPEED (low 10 SPS / high 80 SPS)
constexpr int8_t PIN_ADC_GAIN0 = -1;      // GND  GAIN0 sits on the Pro Micro's GND pin
constexpr int8_t PIN_ADC_GAIN1 = P0(17);  // D2   GAIN1
constexpr int8_t PIN_ADC_A0    = P1(13);  //      A0    (low = AIN1, the load cell)
constexpr int8_t PIN_ADC_TEMP  = P1(11);  //      TEMP  (held low: normal input)
constexpr int8_t PIN_ADC_CLKIN = P1(15);  //      CLKIN (held low: internal oscillator)
constexpr ADS1232::Gain ADC_GAIN = ADS1232::Gain::x64;   // GAIN1:GAIN0 = 10
constexpr int8_t PIN_BUTTON    = P0(8);   // D0   momentary button to GND (internal pull-up)
// Not driven, left as disconnected inputs: P0.31 (under AINN2). Clipped: P0.09, P0.10, P1.06,
// P1.04, P0.11, P0.02, P0.29.
#else
//                          Pro Micro label   ADS1232 pin
constexpr int8_t PIN_ADC_DOUT  = P0(17);  // D2   DOUT/DRDY (input)
constexpr int8_t PIN_ADC_SCLK  = P0(20);  // D3   SCLK
constexpr int8_t PIN_ADC_PDWN  = P0(22);  // D4   PDWN  (high = run)
constexpr int8_t PIN_ADC_SPEED = P0(24);  // D5   SPEED (low 10 SPS / high 80 SPS)
constexpr int8_t PIN_ADC_GAIN0 = P1(0);   // D6   GAIN0
constexpr int8_t PIN_ADC_GAIN1 = P0(11);  // D7   GAIN1
constexpr int8_t PIN_ADC_A0    = P1(4);   // D8   A0    (low = AIN1, the load cell)
constexpr int8_t PIN_ADC_TEMP  = -1;      //      TEMP strapped to GND
constexpr int8_t PIN_ADC_CLKIN = -1;      //      CLKIN strapped to GND
constexpr ADS1232::Gain ADC_GAIN = ADS1232::Gain::x128;
constexpr int8_t PIN_BUTTON    = P1(6);   // D9   momentary button to GND (internal pull-up)
#endif
// Set any of PDWN/SPEED/GAIN0/GAIN1/A0 to -1 if you strap that pin on the breakout instead.

// Battery: the nice!nano reads B+ through a 806 k / 2 M divider into P0.04 (AIN2; the Feather variant's A0).
constexpr uint32_t BAT_DIVIDER_TOP_K    = 806;
constexpr uint32_t BAT_DIVIDER_BOTTOM_K = 2000;
constexpr uint32_t BAT_SAMPLE_MS        = 2000;   // one reading every 2 s, smoothed
constexpr int8_t PIN_LED       = P0(15);  // on-board blue LED, active high (lit while busy)
constexpr int8_t PIN_VCC_CTRL  = P0(13);  // switches the board's VCC (3.3 V out) pin
// SuperMini nRF52840 (and nice!nano v2): P0.13 HIGH = VCC on, LOW = VCC cut off.
// If the VCC pin reads 0 V after boot, flip this.
constexpr bool   VCC_CTRL_ACTIVE_LOW = false;

constexpr int      ADC_DEFAULT_SPS    = 80;   // 80 for pours; `speed 10` for the quietest reading
constexpr uint32_t NOTIFY_INTERVAL_MS = 50;   // 20 Hz to the app
constexpr uint32_t ADC_TIMEOUT_MS     = 1500; // warn if DRDY never falls (wiring / power)
constexpr int8_t   BLE_TX_DBM         = 4;

// Bluetooth security: only phones paired with this scale may read the weight or tare it.
// Pairing is "Just Works" (no screen for a passkey) and only accepted in a window opened from the scale itself.
// The button's timings are in lib/ScaleCore/src/Button.h.
constexpr uint32_t BTN_FLASH_MS        = 150;    // a press flashes the LED this long: the scale is on
constexpr uint32_t PAIR_WINDOW_MS      = 60000;  // how long the window stays open
constexpr uint32_t UNSECURED_DROP_MS   = 10000;  // drop a central that hasn't encrypted with a known pairing by then
constexpr uint32_t BLE_TARE_MIN_GAP_MS = 500;    // ignore Bluetooth tare commands closer together than this

// Firmware version, shown in the app (Scale tab) and by `info`.
constexpr uint8_t FW_MAJOR = 0, FW_MINOR = 9, FW_PATCH = 0;

// Bump whenever a Bluetooth service or characteristic is added, removed or reordered. Phones cache a paired
// scale's layout; each one is told once per revision to look again (see announceLayout in main.cpp).
constexpr uint8_t  GATT_LAYOUT_REV      = 1;
constexpr uint32_t LAYOUT_SETTLE_MS     = 2000;    // after encryption, let the phone finish its own setup first
constexpr uint32_t LAYOUT_GIVE_UP_MS    = 15000;   // stop trying for this connection

// EMA is applied per raw sample, so it is retuned when the rate changes.

constexpr float EMA_ALPHA_80SPS = 0.60f;
constexpr float EMA_ALPHA_10SPS = 0.70f;
// Adaptive stage (see ScaleConfig): the same ~0.5 s steady time constant at either rate.
constexpr float STEADY_ALPHA_80SPS = 0.025f;
constexpr float STEADY_ALPHA_10SPS = 0.18f;
constexpr float MOVING_ALPHA_80SPS = 0.5f;
constexpr float MOVING_ALPHA_10SPS = 0.95f;
// Averages out the machine's shaking (see ScaleConfig). At 10 SPS it would add 0.35 s of delay, so it's off there.
constexpr int   VIBRATION_SAMPLES_80SPS = 8;
constexpr int   VIBRATION_SAMPLES_10SPS = 1;

inline crema::ScaleConfig scaleConfig() {
    crema::ScaleConfig c;
    c.emaAlpha      = EMA_ALPHA_80SPS;
    c.vibrationSamples = VIBRATION_SAMPLES_80SPS;
    c.stableSpanG   = 0.10f;
    c.tareSamples   = 16;     // 0.2 s at 80 SPS (1.6 s at 10 SPS)
    c.calSamples    = 40;
    // TAL220 2 kg ~1 mV/V at 3.3 V excitation, VREF = 3.3 V -> ~1070 counts/g at gain 128,
    // ~535 at gain 64. Replace with the `cal` result; the sign depends on the cell wiring.
    c.defaultFactor = (ADC_GAIN == ADS1232::Gain::x128) ? 1070.0f : 535.0f;
    return c;
}
