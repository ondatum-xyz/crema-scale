#pragma once
// The open scale's one button: which press was that, and what does the user want it to do? Plain logic, no hardware:
// see test/test_scale_core. Switching on isn't here on purpose: while the scale is off, the chip's own wake-up
// answers any press, so no setting can stop the button from switching the scale on.
#include <stdint.h>
#include <string.h>

namespace crema {

enum class ButtonEvent : uint8_t { None, Press, Double, Hold, Pair };

struct ButtonConfig {
    uint32_t debounceMs  = 30;
    uint32_t shortMaxMs  = 1000;    // longer than this is no short press
    uint32_t doubleGapMs = 350;     // the second press must start this soon after the first ends
    uint32_t holdMs      = 2000;    // Hold fires here, while the button is still down
    uint32_t pairMs      = 10000;   // Pair fires here, always: also after Hold, and for the press that switched the scale on
};

class ButtonReader {
public:
    explicit ButtonReader(const ButtonConfig& c = ButtonConfig()) : c_(c) {}

    // Call often. down: the pin, as read. useDouble, useHold: those presses do something right now. Without a double
    // press to wait for, Press comes at once.
    // A press that is already down on the first call is the one that switched the scale on. It never counts as Press,
    // Double or Hold, but holding on still gives Pair.
    ButtonEvent update(uint32_t now, bool down, bool useDouble, bool useHold) {
        if (!started_) {
            started_ = true;
            down_ = waking_ = down;
            changedAt_ = downAt_ = now;
            return ButtonEvent::None;
        }
        if (down != down_ && now - changedAt_ > c_.debounceMs) {
            changedAt_ = now;
            down_ = down;
            if (down) {
                downAt_ = now;
                second_ = waiting_ && now - upAt_ <= c_.doubleGapMs;
                bool late = waiting_ && !second_;
                waiting_ = false;
                if (late) return ButtonEvent::Press;
                return ButtonEvent::None;
            }
            return released(now, useDouble);
        }
        if (down_ && !paired_ && now - downAt_ >= c_.pairMs) { spent_ = paired_ = true; return ButtonEvent::Pair; }
        if (down_ && !waking_ && !spent_ && useHold && now - downAt_ >= c_.holdMs) { spent_ = true; return ButtonEvent::Hold; }
        if (!down_ && waiting_ && now - upAt_ > c_.doubleGapMs) { waiting_ = false; return ButtonEvent::Press; }
        return ButtonEvent::None;
    }

    bool down() const { return down_; }
    uint32_t heldFor(uint32_t now) const { return down_ ? now - downAt_ : 0; }   // 0 when it is up
    const ButtonConfig& config() const { return c_; }

private:
    ButtonEvent released(uint32_t now, bool useDouble) {
        uint32_t held = now - downAt_;
        bool waking = waking_, spent = spent_, second = second_;
        waking_ = spent_ = second_ = paired_ = false;
        if (spent) return ButtonEvent::None;
        if (waking || held > c_.shortMaxMs) return ButtonEvent::None;
        if (second) return ButtonEvent::Double;
        if (!useDouble) return ButtonEvent::Press;
        waiting_ = true;
        upAt_ = now;
        return ButtonEvent::None;
    }

    ButtonConfig c_;
    uint32_t changedAt_ = 0, downAt_ = 0, upAt_ = 0;
    bool started_ = false, down_ = false, waking_ = false, spent_ = false, second_ = false, waiting_ = false, paired_ = false;
};

// ---------- What each press does. Set with `button` on the serial console, kept in flash ----------

enum class ButtonAction : uint8_t { None, Off, Tare, Pair, Mode };
constexpr const char* const BUTTON_ACTIONS[] = {"none", "off", "tare", "pair", "mode"};
constexpr const char* const BUTTON_PRESSES[] = {"press", "double", "hold"};
constexpr uint8_t BUTTON_ACTION_COUNT = 5, BUTTON_PRESS_COUNT = 3;

struct ButtonMap {
    ButtonAction on[BUTTON_PRESS_COUNT] = {ButtonAction::None, ButtonAction::None, ButtonAction::Off};   // press, double, hold

    ButtonAction press() const { return on[0]; }
    ButtonAction twice() const { return on[1]; }
    ButtonAction hold() const  { return on[2]; }

    // "hold off", "press tare" ... False, and nothing changed, if either word is unknown.
    bool set(const char* text) {
        const char* space = strchr(text, ' ');
        if (!space) return false;
        size_t n = (size_t)(space - text);
        while (*space == ' ') space++;
        for (uint8_t p = 0; p < BUTTON_PRESS_COUNT; p++) {
            if (strlen(BUTTON_PRESSES[p]) != n || strncmp(text, BUTTON_PRESSES[p], n)) continue;
            for (uint8_t a = 0; a < BUTTON_ACTION_COUNT; a++)
                if (!strcmp(space, BUTTON_ACTIONS[a])) { on[p] = (ButtonAction)a; return true; }
        }
        return false;
    }
    // From flash: all three or nothing, so a damaged file leaves the defaults.
    bool load(const uint8_t* b, int n) {
        if (n != BUTTON_PRESS_COUNT) return false;
        for (int i = 0; i < n; i++) if (b[i] >= BUTTON_ACTION_COUNT) return false;
        for (int i = 0; i < n; i++) on[i] = (ButtonAction)b[i];
        return true;
    }
};

}  // namespace crema
