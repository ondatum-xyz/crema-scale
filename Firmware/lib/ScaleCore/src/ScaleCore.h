#pragma once
// Board-independent signal chain: raw ADC counts -> grams, EMA filter, non-blocking tare and
// calibration, stability flag, and a noise meter for bench tests. No Arduino dependency, so it
// builds for ESP32, nRF52 and the native unit tests alike.
#include <stdint.h>

namespace crema {

// Sign-extend a 24-bit two's complement ADC word (HX711, ADS1232, ADS1256).
inline int32_t signExtend24(uint32_t v) {
    v &= 0xFFFFFFu;
    return (v & 0x800000u) ? (int32_t)(v | 0xFF000000u) : (int32_t)v;
}

constexpr int kMaxVibrationSamples = 8;

struct ScaleConfig {
    // Vibration filter: the mean of the last vibrationSamples readings, with lone spikes taken out. 8 readings at 80 SPS
    // last 0.1 s, which holds a whole number of cycles of every multiple of 10 Hz, so shaking at 50, 60, 100 or 120 Hz
    // averages out. It adds 44 ms of delay. 1 turns it off; at 10 SPS it would take 0.8 s, so it's off there.
    int   vibrationSamples = kMaxVibrationSamples;
    float emaAlpha      = 0.6f;    // first, light smoothing per raw sample (higher = faster, noisier)
    // Adaptive second stage: heavy smoothing (steadyAlpha) while the weight holds still, rising smoothly to
    // movingAlpha as the reading moves away from the output by adaptBandG or more. Steady readings settle; a pour
    // is followed with about 0.25 g of lag at 2 g/s. No switching, so no steps.
    float steadyAlpha   = 0.025f;
    float movingAlpha   = 0.5f;
    float adaptBandG    = 0.25f;
    // Zero tracking: while the scale is stable within zeroTrackBandG of zero, the zero follows the reading at no
    // more than zeroTrackRateG per second, so warm-up drift and creep don't show. 0 turns it off.
    float zeroTrackBandG = 0.5f;
    float zeroTrackRateG = 0.02f;
    float sps            = 80.0f;  // samples per second, for the zero tracking rate
    float stableSpanG   = 0.10f;   // max-min within the window for "stable"
    int   tareSamples   = 16;
    int   calSamples    = 40;
    float defaultFactor = 420.0f;  // raw counts per gram until calibrated
};

constexpr int kStableWindow = 8;   // tick()s (~0.4 s at 20 Hz) used to judge stability
constexpr int kAverageSamples = 10; // raw readings in the "average of 10" output

// What weight() reports. Live: the EMA-filtered reading. Average10: the mean of the last 10 raw readings.
// Mean: the mean of every reading since the last tare, calibration or mode change. The values match the
// mode byte of the BLE protocol (CMD_MODE) and the mode bits of the weight flags.
enum class Output : uint8_t { Live = 0, Average10 = 1, Mean = 2 };

class ScaleCore {
public:
    enum class Event : uint8_t { None, Tared, Calibrated, CalFailed, NoiseDone };

    struct NoiseStats {
        int   n = 0;
        float meanG = 0, sdG = 0, ppG = 0;   // unfiltered grams
        float sdCounts = 0;
    };

    explicit ScaleCore(const ScaleConfig& cfg = ScaleConfig());

    // Safe to call from BLE callbacks / ISRs: only sets a flag picked up by onRaw().
    void requestTare() { pending_ = Job::Tare; }
    void requestCalibrate(float grams) { calGrams_ = grams; pending_ = Job::Calibrate; }
    // Collect statistics over the next `samples` raw readings without disturbing the output.
    void requestNoise(int samples);

    // Feed one raw ADC reading. Returns an event when a tare / calibration / noise run finishes.
    Event onRaw(int32_t raw);

    // Call once per notify interval (20 Hz): advances the stability window.
    void tick();

    // Safe to call from BLE callbacks: applied (and the averages restarted) at the next onRaw().
    void   requestOutput(Output o) { requestedOutput_ = (uint8_t)o; }
    Output output() const { return output_; }
    uint32_t meanCount() const { return meanN_; }   // readings in the continuous mean

    float weight() const;            // grams in the current output mode; 0 while taring
    bool  stable() const;            // false while any job is running
    bool  busy() const { return job_ != Job::None || pending_ != Job::None; }
    bool  taring() const { return job_ == Job::Tare || pending_ == Job::Tare; }

    float   factor() const { return factor_; }
    void    setFactor(float f);
    int32_t offset() const { return offset_; }
    int32_t lastRaw() const { return lastRaw_; }
    float   calGrams() const { return calGrams_; }
    void    setEmaAlpha(float a) { cfg_.emaAlpha = a; }
    // Retune the per-sample smoothing for a new rate, keeping the same time constants.
    void    setRate(float sps, float emaAlpha, float steadyAlpha, float movingAlpha, int vibrationSamples) {
        cfg_.sps = sps; cfg_.emaAlpha = emaAlpha; cfg_.steadyAlpha = steadyAlpha; cfg_.movingAlpha = movingAlpha;
        cfg_.vibrationSamples = vibrationSamples; vibN_ = 0;   // refills from the next reading
    }
    float   zeroTrim() const { return zeroTrim_ / factor_; }   // grams the zero tracking has moved since the tare
    const NoiseStats& noise() const { return noise_; }

private:
    enum class Job : uint8_t { None, Tare, Calibrate };

    void startJob(Job j);
    Event finishJob();
    void resetFilter();

    ScaleConfig cfg_;
    float   factor_;
    int32_t offset_ = 0;
    int32_t lastRaw_ = 0;
    float   filtered_ = 0;   // output: the adaptive second stage
    float   fast_ = 0;       // first stage
    float   zeroTrim_ = 0;   // counts added to the offset by zero tracking since the tare
    int32_t med_[3] = {};    // last three raw readings, for the median-of-3 spike filter
    int     medN_ = 0;
    int32_t vib_[kMaxVibrationSamples] = {};   // last readings without spikes, for the vibration filter
    int     vibPos_ = 0, vibN_ = 0;
    float   vibrationMean(int32_t counts);
    float   jump_[8] = {};                     // how far each of the last readings stood out from its neighbours, counts
    int     jumpPos_ = 0;
    int32_t withoutSpike(int32_t reading, int32_t median);

    Output  output_ = Output::Live;
    volatile uint8_t requestedOutput_ = 0xFF;   // 0xFF: no change asked for
    float   ring_[kAverageSamples] = {};
    int     ringPos_ = 0, ringCount_ = 0;
    double  meanSum_ = 0;
    uint32_t meanN_ = 0;
    void    resetAverages();

    float window_[kStableWindow] = {};
    int   windowPos_ = 0;
    int   windowCount_ = 0;

    volatile Job pending_ = Job::None;
    Job     job_ = Job::None;
    int     jobRemaining_ = 0;
    int     jobSamples_ = 0;
    int64_t jobSum_ = 0;
    volatile float calGrams_ = 0;

    volatile int noiseRequested_ = 0;
    int    noiseRemaining_ = 0;
    int    noiseN_ = 0;
    double noiseSum_ = 0, noiseSumSq_ = 0;
    int32_t noiseMin_ = 0, noiseMax_ = 0;
    NoiseStats noise_;
};

}  // namespace crema
