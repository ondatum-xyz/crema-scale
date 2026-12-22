#include "ADS1232.h"
#include <Arduino.h>
#include "ScaleCore.h"
#include "nrf_pins.h"

// SCLK high/low must each be >= 100 ns. 1 us keeps edges clean on breadboard wiring;
// a full 25-clock read takes ~55 us, far inside the 12.5 ms window at 80 SPS.
static inline void halfPeriod() { delayMicroseconds(1); }

void ADS1232::clockPulse() {
    nrfpin::write(p_.sclk, true);
    halfPeriod();
    nrfpin::write(p_.sclk, false);
    halfPeriod();
}

bool ADS1232::begin(Gain gain, int sps, uint8_t channel) {
    nrfpin::input(p_.dout);
    nrfpin::output(p_.sclk);
    nrfpin::write(p_.sclk, false);
    nrfpin::output(p_.pdwn);
    nrfpin::output(p_.speed);
    nrfpin::output(p_.gain0);
    nrfpin::output(p_.gain1);
    nrfpin::output(p_.a0);

    // Hold in power-down while the strap pins settle, then release.
    nrfpin::write(p_.pdwn, false);
    sps_ = (sps == 10) ? 10 : 80;
    nrfpin::write(p_.speed, sps_ == 80);
    nrfpin::write(p_.gain0, ((uint8_t)gain) & 1);
    nrfpin::write(p_.gain1, ((uint8_t)gain) & 2);
    nrfpin::write(p_.a0, channel != 0);
    delay(1);
    return powerUp();
}

bool ADS1232::ready() const { return !nrfpin::read(p_.dout); }

bool ADS1232::waitReady(uint32_t timeoutMs) const {
    uint32_t start = millis();
    while (!ready()) {
        if (millis() - start > timeoutMs) return false;
        delay(1);
    }
    return true;
}

uint32_t ADS1232::shiftIn24() {
    uint32_t v = 0;
    for (int i = 0; i < 24; i++) {
        nrfpin::write(p_.sclk, true);
        halfPeriod();                       // DOUT valid within 50 ns of the rising edge
        v = (v << 1) | (nrfpin::read(p_.dout) ? 1u : 0u);
        nrfpin::write(p_.sclk, false);
        halfPeriod();
    }
    return v;
}

int32_t ADS1232::read() {
    uint32_t v = shiftIn24();
    clockPulse();                           // 25th: force DOUT high until the next conversion
    return crema::signExtend24(v);
}

int32_t ADS1232::readAndCalibrate() {
    uint32_t v = shiftIn24();
    clockPulse();                           // 25th
    clockPulse();                           // 26th: start offset calibration
    return crema::signExtend24(v);
}

bool ADS1232::calibrate() {
    // Calibration is started from a data-ready state; allow ~4 conversions of settling first.
    uint32_t settleMs = (sps_ == 10) ? 500 : 70;
    if (!waitReady(settleMs + 500)) return false;
    readAndCalibrate();
    return waitReady(sps_ == 10 ? 1200 : 300);
}

bool ADS1232::setSpeed(int sps) {
    if (p_.speed < 0 || (sps != 10 && sps != 80)) return false;
    sps_ = sps;
    nrfpin::write(p_.speed, sps_ == 80);
    calibrate();
    return true;
}

void ADS1232::setGain(Gain g) {
    nrfpin::write(p_.gain0, ((uint8_t)g) & 1);
    nrfpin::write(p_.gain1, ((uint8_t)g) & 2);
    calibrate();
}

void ADS1232::setChannel(uint8_t ch) { nrfpin::write(p_.a0, ch != 0); }

void ADS1232::powerDown() {
    nrfpin::write(p_.sclk, false);
    nrfpin::write(p_.pdwn, false);
}

bool ADS1232::powerUp() {
    nrfpin::write(p_.pdwn, true);
    // First data after power-up arrives after the oscillator and digital filter settle.
    if (!waitReady(sps_ == 10 ? 1000 : 300)) return false;
    read();
    return calibrate();
}
