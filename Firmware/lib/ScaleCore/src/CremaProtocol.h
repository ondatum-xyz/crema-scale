#pragma once
// BLE contract — must match PROTOCOL.md and the Crema iOS app.
// Shared by every board (ESP32-C3 legacy, nRF52840) and by the native unit tests. Do not change.
#include <stdint.h>
#include <math.h>

namespace crema {

#define CREMA_SERVICE_UUID "C0FFEE00-0000-4000-8000-00000000C0DE"
#define CREMA_WEIGHT_UUID  "C0FFEE01-0000-4000-8000-00000000C0DE"
#define CREMA_CONTROL_UUID "C0FFEE02-0000-4000-8000-00000000C0DE"
#define CREMA_INFO_UUID    "C0FFEE03-0000-4000-8000-00000000C0DE"

// The same UUIDs as raw bytes, least-significant byte first (the order Nordic/Bluefruit BLEUuid wants).
// test/test_scale_core checks these against the strings above.
constexpr uint8_t kServiceUuidLE[16] = {0xDE, 0xC0, 0x00, 0x00, 0x00, 0x00, 0x00, 0x80,
                                        0x00, 0x40, 0x00, 0x00, 0x00, 0xEE, 0xFF, 0xC0};
constexpr uint8_t kWeightUuidLE[16]  = {0xDE, 0xC0, 0x00, 0x00, 0x00, 0x00, 0x00, 0x80,
                                        0x00, 0x40, 0x00, 0x00, 0x01, 0xEE, 0xFF, 0xC0};
constexpr uint8_t kControlUuidLE[16] = {0xDE, 0xC0, 0x00, 0x00, 0x00, 0x00, 0x00, 0x80,
                                        0x00, 0x40, 0x00, 0x00, 0x02, 0xEE, 0xFF, 0xC0};
constexpr uint8_t kInfoUuidLE[16]    = {0xDE, 0xC0, 0x00, 0x00, 0x00, 0x00, 0x00, 0x80,
                                        0x00, 0x40, 0x00, 0x00, 0x03, 0xEE, 0xFF, 0xC0};

constexpr uint8_t CMD_TARE    = 0x01;  // 0x02 / 0x03 reserved for start / stop timer
constexpr uint8_t CMD_MODE    = 0x04;  // + 1 byte: 0 live, 1 average of the last 10 readings, 2 continuous mean
constexpr uint8_t CMD_CALIBRATE = 0x05; // + uint32 LE reference weight in centigrams (1 g to 5 kg), on the tared scale
constexpr int     CONTROL_MAX_LEN = 5; // the longest command: CMD_CALIBRATE + its uint32
constexpr uint32_t CAL_MIN_CG = 100, CAL_MAX_CG = 500000;
constexpr uint8_t FLAG_STABLE = 0x01;
constexpr uint8_t FLAG_MODE_SHIFT = 1; // flags bits 1-2: the output mode the value was measured in
constexpr uint8_t FLAG_MODE_MASK  = 0x06;
constexpr int     WEIGHT_PAYLOAD_LEN = 5;

// Info characteristic (read + notify): what the app shows about the scale, and how a calibration went.
//   [0] info format (1)  [1..3] firmware major, minor, patch  [4..7] factor, float32 LE counts/g
//   [8] calibration: 0 idle, 1 running, 2 done, 3 failed (no load)  [9] battery % (0xFF: not measured)
// Format 1 was 10 bytes (firmware 0.4.0); byte 10 (power flags) was added in 0.5.0. Readers accept 10 or more.
constexpr int INFO_PAYLOAD_LEN = 11;
constexpr uint8_t BATTERY_UNKNOWN = 0xFF;
constexpr uint8_t POWER_USB = 0x01;   // info byte 10, bit 0: USB power present (the LiPo charges, if one is fitted)
enum class CalState : uint8_t { Idle = 0, Running = 1, Done = 2, Failed = 3 };

inline void encodeInfo(uint8_t major, uint8_t minor, uint8_t patch, float factor, CalState cal, uint8_t battery,
                       uint8_t power, uint8_t out[INFO_PAYLOAD_LEN]) {
    out[0] = 1;
    out[1] = major; out[2] = minor; out[3] = patch;
    union { float f; uint32_t u; } v; v.f = factor;
    for (int i = 0; i < 4; i++) out[4 + i] = (uint8_t)((v.u >> (8 * i)) & 0xFF);
    out[8] = (uint8_t)cal;
    out[9] = battery;
    out[10] = power;
}

// State of charge of a 1S LiPo from its voltage, resting or under a light load (the scale draws a few mA).
// Piecewise linear through a typical discharge curve; good to about 10 %, which is all a battery icon needs.
// Below 2.5 V there's no cell (or no divider to read it through): BATTERY_UNKNOWN.
inline uint8_t batteryPercent(uint16_t mv) {
    static const uint16_t kMv[]  = {3300, 3500, 3600, 3700, 3750, 3800, 3900, 4000, 4100, 4200};
    static const uint8_t  kPct[] = {   0,    3,    8,   20,   30,   42,   62,   79,   90,  100};
    if (mv < 2500) return BATTERY_UNKNOWN;
    if (mv <= kMv[0]) return 0;
    for (int i = 1; i < 10; i++)
        if (mv <= kMv[i])
            return (uint8_t)(kPct[i - 1] + (uint32_t)(kPct[i] - kPct[i - 1]) * (mv - kMv[i - 1]) / (kMv[i] - kMv[i - 1]));
    return 100;
}

inline uint32_t readU32LE(const uint8_t* p) {
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

// The advertising packet holds 31 bytes: flags (3) + 128-bit UUID (18) leaves room for a 5-char name only.
#define CREMA_ADV_NAME "Crema"

// int32 little-endian centigrams + uint8 flags. 36.42 g stable -> 3A 0E 00 00 01 (live; mode 2 adds 0x04).
inline void encodeWeight(float grams, bool stable, uint8_t out[WEIGHT_PAYLOAD_LEN], uint8_t mode = 0) {
    int32_t cg = (int32_t)lroundf(grams * 100.0f);
    uint32_t u = (uint32_t)cg;
    out[0] = (uint8_t)(u & 0xFF);
    out[1] = (uint8_t)((u >> 8) & 0xFF);
    out[2] = (uint8_t)((u >> 16) & 0xFF);
    out[3] = (uint8_t)((u >> 24) & 0xFF);
    out[4] = (uint8_t)((stable ? FLAG_STABLE : 0) | ((mode << FLAG_MODE_SHIFT) & FLAG_MODE_MASK));
}

}  // namespace crema
