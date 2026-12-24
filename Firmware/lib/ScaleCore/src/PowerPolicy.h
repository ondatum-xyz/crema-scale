#pragma once
// When a battery-powered scale should switch itself off. Plain logic, no hardware: see test/test_scale_core.
#include <math.h>
#include <stdint.h>

namespace crema {

struct PowerConfig {
    uint32_t idleMs      = 5 * 60000UL;    // nothing happening and no phone connected
    uint32_t idlePhoneMs = 30 * 60000UL;   // nothing happening, but a phone is still connected
    float    moveG       = 2.0f;           // a change in weight this large counts as use
    uint16_t lowMv       = 3300;           // the cell is empty: below this for lowMs, switch off
    uint32_t lowMs       = 10000;
    uint16_t presentMv   = 2500;           // below this the reading isn't a LiPo, so lowMv doesn't apply
};

enum class PowerOff : uint8_t { No = 0, Idle = 1, LowBattery = 2, Button = 3 };   // Button: asked for, never returned by update()

class PowerPolicy {
public:
    explicit PowerPolicy(const PowerConfig& c = PowerConfig()) : c_(c) {}

    // Call often. inUse: button held, taring, calibrating or pairing. On USB power the answer is always No.
    PowerOff update(uint32_t now, bool usb, bool phone, bool inUse, float grams, uint16_t batteryMv) {
        bool moved = !(fabsf(grams - refG_) < c_.moveG);
        if (!started_ || usb || inUse || moved || phone != phone_) { activeAt_ = now; refG_ = grams; }
        started_ = true;
        phone_ = phone;
        bool low = !usb && batteryMv >= c_.presentMv && batteryMv < c_.lowMv;
        if (!low) lowAt_ = now;
        if (usb) return PowerOff::No;
        if (low && now - lowAt_ >= c_.lowMs) return PowerOff::LowBattery;
        if (now - activeAt_ >= (phone ? c_.idlePhoneMs : c_.idleMs)) return PowerOff::Idle;
        return PowerOff::No;
    }
    uint32_t idleFor(uint32_t now) const { return started_ ? now - activeAt_ : 0; }

private:
    PowerConfig c_;
    uint32_t activeAt_ = 0, lowAt_ = 0;
    float refG_ = 0;
    bool started_ = false, phone_ = false;
};

}  // namespace crema
