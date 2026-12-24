#pragma once
// LEGACY board: ESP32-C3 SuperMini + HX711. The current prototype is ../nrf52 (nRF52840 + ADS1232).
// BLE UUIDs and payload live in lib/ScaleCore/src/CremaProtocol.h (shared with every board).
#include "ScaleCore.h"

constexpr int PIN_HX711_DOUT = 4;
constexpr int PIN_HX711_SCK  = 5;
constexpr int PIN_TARE_BTN   = 9;   // BOOT button on most C3 boards; active low
constexpr int PIN_LED        = 8;   // onboard LED; active low on SuperMini

constexpr uint32_t NOTIFY_INTERVAL_MS = 50;  // 20 Hz to the app

inline crema::ScaleConfig scaleConfig() {
    crema::ScaleConfig c;
    c.emaAlpha      = 0.35f;   // HX711 at 80 SPS (RATE pin high)
    c.vibrationSamples = 1;    // not tried on this board
    c.stableSpanG   = 0.10f;
    c.tareSamples   = 16;
    c.calSamples    = 40;
    c.defaultFactor = 420.0f;  // raw counts per gram; replace with `cal` result
    return c;
}
