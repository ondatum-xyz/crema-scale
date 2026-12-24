#pragma once
// Minimal register-level GPIO for the nRF52840. Avoids Arduino pin numbers (which differ per
// variant) and is fast enough to bit-bang the ADS1232 without the digitalWrite() lookup.
#include <Arduino.h>   // pulls in nrf.h (NRF_P0, NRF_P1, GPIO_PIN_CNF_* bitfields)

constexpr int8_t P0(int n) { return (int8_t)n; }
constexpr int8_t P1(int n) { return (int8_t)(32 + n); }

namespace nrfpin {

inline NRF_GPIO_Type* port(int8_t pin) { return pin < 32 ? NRF_P0 : NRF_P1; }
inline uint32_t pinBit(int8_t pin) { return 1UL << (pin & 31); }

inline void output(int8_t pin) {
    if (pin < 0) return;
    port(pin)->PIN_CNF[pin & 31] =
        (GPIO_PIN_CNF_DIR_Output << GPIO_PIN_CNF_DIR_Pos) |
        (GPIO_PIN_CNF_INPUT_Disconnect << GPIO_PIN_CNF_INPUT_Pos) |
        (GPIO_PIN_CNF_PULL_Disabled << GPIO_PIN_CNF_PULL_Pos) |
        (GPIO_PIN_CNF_DRIVE_S0S1 << GPIO_PIN_CNF_DRIVE_Pos) |
        (GPIO_PIN_CNF_SENSE_Disabled << GPIO_PIN_CNF_SENSE_Pos);
}

inline void input(int8_t pin, bool pullUp = false) {
    if (pin < 0) return;
    port(pin)->PIN_CNF[pin & 31] =
        (GPIO_PIN_CNF_DIR_Input << GPIO_PIN_CNF_DIR_Pos) |
        (GPIO_PIN_CNF_INPUT_Connect << GPIO_PIN_CNF_INPUT_Pos) |
        ((pullUp ? GPIO_PIN_CNF_PULL_Pullup : GPIO_PIN_CNF_PULL_Disabled) << GPIO_PIN_CNF_PULL_Pos) |
        (GPIO_PIN_CNF_DRIVE_S0S1 << GPIO_PIN_CNF_DRIVE_Pos) |
        (GPIO_PIN_CNF_SENSE_Disabled << GPIO_PIN_CNF_SENSE_Pos);
}

// Pulled-up input that wakes the chip from System OFF when it goes low.
inline void wakeOnLow(int8_t pin) {
    if (pin < 0) return;
    input(pin, true);
    port(pin)->PIN_CNF[pin & 31] |= GPIO_PIN_CNF_SENSE_Low << GPIO_PIN_CNF_SENSE_Pos;
}

// Input buffer off, no pull: for a line whose other end has no power, so it can't float and draw current.
inline void release(int8_t pin) {
    if (pin >= 0) port(pin)->PIN_CNF[pin & 31] = GPIO_PIN_CNF_INPUT_Disconnect << GPIO_PIN_CNF_INPUT_Pos;
}

inline void write(int8_t pin, bool high) {
    if (pin < 0) return;
    if (high) port(pin)->OUTSET = pinBit(pin);
    else      port(pin)->OUTCLR = pinBit(pin);
}

inline bool read(int8_t pin) { return pin >= 0 && (port(pin)->IN & pinBit(pin)); }

}  // namespace nrfpin
