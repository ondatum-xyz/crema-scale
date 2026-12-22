#pragma once
// TI ADS1232 24-bit load-cell ADC (CJMCU-1232 breakout), bit-banged over DOUT/DRDY + SCLK.
//
// Datasheet behaviour this driver relies on (SBAS350):
//  - DOUT/DRDY falls when a conversion is ready; 24 bits follow MSB first, shifted out on SCLK
//    rising edges (valid <= 50 ns later), two's complement.
//  - A 25th SCLK forces DOUT high, so the next falling edge marks fresh data (otherwise DOUT
//    sits at the LSB and a 0 LSB would look like "ready" again).
//  - A 26th SCLK starts offset self-calibration; DRDY falls again when it finishes
//    (~801 ms at 10 SPS, ~101 ms at 80 SPS). Do it after power-up and after gain/speed changes.
//  - SCLK idles LOW: holding it high after a read puts the chip into standby.
//  - PDWN low = power-down. SPEED low/high = 10/80 SPS. GAIN1:GAIN0 = 00 x1, 01 x2, 10 x64, 11 x128.
//    A0 low = AIN1, high = AIN2. TEMP should be strapped to GND (normal input).
#include <stdint.h>

class ADS1232 {
public:
    struct Pins {
        int8_t dout, sclk;
        int8_t pdwn = -1, speed = -1, gain0 = -1, gain1 = -1, a0 = -1;  // -1 = strapped on the board
    };
    enum class Gain : uint8_t { x1 = 0, x2 = 1, x64 = 2, x128 = 3 };

    explicit ADS1232(const Pins& p) : p_(p) {}

    // Configure pins, power up, wait for the first conversion and run offset calibration.
    // Returns false if DRDY never fell (no power, wrong wiring).
    bool begin(Gain gain, int sps, uint8_t channel = 0);

    bool ready() const;                 // DRDY low: a new 24-bit word can be read
    int32_t read();                     // call only when ready(); 25 clocks
    int32_t readAndCalibrate();         // 26 clocks: read, then start offset calibration
    bool waitReady(uint32_t timeoutMs) const;

    bool setSpeed(int sps);             // 10 or 80; recalibrates
    void setGain(Gain g);               // recalibrates
    void setChannel(uint8_t ch);        // 0 = AIN1, 1 = AIN2 (output settles after 4 conversions)
    void powerDown();
    bool powerUp();                     // waits for data and recalibrates

    int sps() const { return sps_; }

private:
    uint32_t shiftIn24();
    void clockPulse();
    bool calibrate();

    Pins p_;
    int sps_ = 80;
};
