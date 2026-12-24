#include "ScaleCore.h"
#include <math.h>

namespace crema {

ScaleCore::ScaleCore(const ScaleConfig& cfg) : cfg_(cfg), factor_(cfg.defaultFactor) {}

void ScaleCore::setFactor(float f) {
    if (fabsf(f) < 1e-6f) return;
    factor_ = f;
    resetFilter();
}

void ScaleCore::requestNoise(int samples) {
    if (samples < 2) samples = 2;
    noiseRequested_ = samples;
}

void ScaleCore::resetFilter() {
    filtered_ = 0;
    fast_ = 0;
    medN_ = 0;
    vibN_ = 0;
    for (float& j : jump_) j = 0;
    windowCount_ = 0;
    windowPos_ = 0;
    resetAverages();
}

// The reading itself, or the median of it and its neighbours if it stands out far more than recent readings did.
// Using the median for every reading would be simpler, but it turns fast shaking into a slow wobble (three readings
// per cycle, as 25 or 50 Hz can give, is the worst case), and no average removes that afterwards.
int32_t ScaleCore::withoutSpike(int32_t reading, int32_t median) {
    float largest = 0;
    for (float j : jump_) if (j > largest) largest = j;
    float limit = 0.05f * fabsf(factor_) + 2.0f * largest;
    float jump = fabsf((float)(reading - median));
    jump_[jumpPos_] = jump < limit ? jump : limit;   // capped, so a big spike doesn't let the next one through
    jumpPos_ = (jumpPos_ + 1) % 8;
    return jump > limit ? median : reading;
}

// Mean of the last vibrationSamples readings, relative to the offset. Kept in counts, so zero tracking doesn't disturb it.
float ScaleCore::vibrationMean(int32_t counts) {
    int n = cfg_.vibrationSamples;
    if (n > kMaxVibrationSamples) n = kMaxVibrationSamples;
    if (n <= 1) return (float)(counts - offset_);
    if (vibN_ == 0) vibPos_ = 0;
    vib_[vibPos_] = counts;
    vibPos_ = (vibPos_ + 1) % n;
    if (vibN_ < n) vibN_++;
    int64_t sum = 0;
    for (int i = 0; i < vibN_; i++) sum += vib_[i] - (int64_t)offset_;
    return (float)sum / vibN_;
}

void ScaleCore::resetAverages() {
    ringPos_ = ringCount_ = 0;
    meanSum_ = 0;
    meanN_ = 0;
}

void ScaleCore::startJob(Job j) {
    job_ = j;
    jobSamples_ = (j == Job::Tare) ? cfg_.tareSamples : cfg_.calSamples;
    jobRemaining_ = jobSamples_;
    jobSum_ = 0;
}

ScaleCore::Event ScaleCore::finishJob() {
    int32_t avg = (int32_t)(jobSum_ / jobSamples_);
    Event e = Event::None;
    if (job_ == Job::Tare) {
        offset_ = avg;
        zeroTrim_ = 0;
        resetFilter();
        e = Event::Tared;
    } else if (job_ == Job::Calibrate) {
        float f = ((float)(avg - offset_) - zeroTrim_) / calGrams_;   // measured from the tracked zero
        if (fabsf(f) < 1.0f) {
            e = Event::CalFailed;
        } else {
            factor_ = f;
            resetFilter();
            // Start the filter at the calibration weight so the reading doesn't ramp up from 0.
            filtered_ = fast_ = calGrams_;
            e = Event::Calibrated;
        }
    }
    job_ = Job::None;
    return e;
}

ScaleCore::Event ScaleCore::onRaw(int32_t raw) {
    lastRaw_ = raw;
    Event result = Event::None;

    uint8_t req = requestedOutput_;
    if (req != 0xFF) {
        requestedOutput_ = 0xFF;
        if (req <= (uint8_t)Output::Mean) { output_ = (Output)req; resetAverages(); }
    }

    if (noiseRequested_ > 0) {
        noiseRemaining_ = noiseRequested_;
        noiseRequested_ = 0;
        noiseN_ = 0;
        noiseSum_ = noiseSumSq_ = 0;
        noiseMin_ = noiseMax_ = raw;
    }
    if (noiseRemaining_ > 0) {
        noiseSum_ += raw;
        noiseSumSq_ += (double)raw * raw;
        if (raw < noiseMin_) noiseMin_ = raw;
        if (raw > noiseMax_) noiseMax_ = raw;
        noiseN_++;
        if (--noiseRemaining_ == 0) {
            double mean = noiseSum_ / noiseN_;
            double var = noiseSumSq_ / noiseN_ - mean * mean;
            if (var < 0) var = 0;
            double sd = sqrt(var * noiseN_ / (noiseN_ - 1));
            noise_.n = noiseN_;
            noise_.sdCounts = (float)sd;
            noise_.meanG = (float)((mean - offset_) / factor_);
            noise_.sdG = (float)(sd / fabs(factor_));
            noise_.ppG = (float)((noiseMax_ - noiseMin_) / fabs(factor_));
            result = Event::NoiseDone;
        }
    }

    if (job_ == Job::None && pending_ != Job::None) {
        Job j = pending_;
        pending_ = Job::None;
        startJob(j);
    }

    if (job_ != Job::None) {
        jobSum_ += raw;
        if (--jobRemaining_ == 0) {
            Event e = finishJob();
            if (e != Event::None) result = e;
        }
        return result;
    }

    // Median of the last three readings: a single bad reading (an interference spike) never reaches the output.
    med_[medN_ % 3] = raw;
    medN_++;
    int32_t m = raw;
    if (medN_ >= 3) {
        int32_t a = med_[0], b = med_[1], c = med_[2];
        m = a > b ? (b > c ? b : (a > c ? c : a)) : (a > c ? a : (b > c ? c : b));
    }
    float grams = ((float)(m - offset_) - zeroTrim_) / factor_;
    int32_t clean = m;
    if (cfg_.vibrationSamples > 1 && medN_ >= 3) clean = withoutSpike(med_[(medN_ - 2) % 3], m);   // the middle one of the three
    float calm = (vibrationMean(clean) - zeroTrim_) / factor_;
    if (medN_ == 1) { fast_ = filtered_ = calm; }
    fast_ += cfg_.emaAlpha * (calm - fast_);
    float e = fast_ - filtered_;
    float k = fminf(1.0f, (e * e) / (cfg_.adaptBandG * cfg_.adaptBandG));
    filtered_ += (cfg_.steadyAlpha + (cfg_.movingAlpha - cfg_.steadyAlpha) * k) * e;

    // Zero tracking: nudge the zero toward a stable reading near zero, at most zeroTrackRateG per second.
    if (cfg_.zeroTrackRateG > 0 && fabsf(filtered_) < cfg_.zeroTrackBandG && stable()) {
        float maxStep = cfg_.zeroTrackRateG / cfg_.sps;
        float step = filtered_ / (2.0f * cfg_.sps);           // 2 s time constant
        if (step > maxStep) step = maxStep;
        if (step < -maxStep) step = -maxStep;
        zeroTrim_ += step * factor_;
        filtered_ -= step;
        fast_ -= step;
        grams -= step;
    }
    ring_[ringPos_] = grams;
    ringPos_ = (ringPos_ + 1) % kAverageSamples;
    if (ringCount_ < kAverageSamples) ringCount_++;
    meanSum_ += grams;
    meanN_++;
    return result;
}

void ScaleCore::tick() {
    if (taring()) return;
    window_[windowPos_] = filtered_;
    windowPos_ = (windowPos_ + 1) % kStableWindow;
    if (windowCount_ < kStableWindow) windowCount_++;
}

float ScaleCore::weight() const {
    if (taring()) return 0.0f;
    switch (output_) {
    case Output::Average10: {
        if (ringCount_ == 0) return filtered_;
        float sum = 0;
        for (int i = 0; i < ringCount_; i++) sum += ring_[i];
        return sum / ringCount_;
    }
    case Output::Mean:
        return meanN_ ? (float)(meanSum_ / meanN_) : filtered_;
    default:
        return filtered_;
    }
}

bool ScaleCore::stable() const {
    if (busy() || windowCount_ < kStableWindow) return false;
    float lo = window_[0], hi = window_[0];
    for (int i = 1; i < kStableWindow; i++) {
        if (window_[i] < lo) lo = window_[i];
        if (window_[i] > hi) hi = window_[i];
    }
    return hi - lo <= cfg_.stableSpanG;
}

}  // namespace crema
