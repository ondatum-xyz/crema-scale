// Host tests for lib/ScaleCore: BLE payload, UUID byte order, 24-bit decoding, tare, calibration,
// stability and the noise meter. Run: pio test -e native
#include <unity.h>
#include <initializer_list>
#include <math.h>
#include <stdio.h>
#include <string.h>
#include "Button.h"
#include "PowerPolicy.h"
#include "CremaProtocol.h"
#include "ScaleCore.h"

using namespace crema;

void setUp() {}
void tearDown() {}

static void uuidStringToLE(const char* s, uint8_t out[16]) {
    uint8_t be[16];
    int n = 0;
    for (const char* p = s; *p && n < 16; p++) {
        if (*p == '-') continue;
        unsigned v;
        sscanf(p, "%2x", &v);
        be[n++] = (uint8_t)v;
        p++;
    }
    for (int i = 0; i < 16; i++) out[i] = be[15 - i];
}

static void test_uuid_bytes_match_strings() {
    uint8_t le[16];
    uuidStringToLE(CREMA_SERVICE_UUID, le);
    TEST_ASSERT_EQUAL_UINT8_ARRAY(le, kServiceUuidLE, 16);
    uuidStringToLE(CREMA_WEIGHT_UUID, le);
    TEST_ASSERT_EQUAL_UINT8_ARRAY(le, kWeightUuidLE, 16);
    uuidStringToLE(CREMA_CONTROL_UUID, le);
    TEST_ASSERT_EQUAL_UINT8_ARRAY(le, kControlUuidLE, 16);
}

static void test_encode_matches_readme_example() {
    uint8_t buf[WEIGHT_PAYLOAD_LEN];
    encodeWeight(36.42f, true, buf);
    const uint8_t expected[] = {0x3A, 0x0E, 0x00, 0x00, 0x01};
    TEST_ASSERT_EQUAL_UINT8_ARRAY(expected, buf, 5);
}

static void test_encode_negative() {
    uint8_t buf[WEIGHT_PAYLOAD_LEN];
    encodeWeight(-0.5f, false, buf);   // -50 cg
    const uint8_t expected[] = {0xCE, 0xFF, 0xFF, 0xFF, 0x00};
    TEST_ASSERT_EQUAL_UINT8_ARRAY(expected, buf, 5);
}

static void test_sign_extend_24() {
    TEST_ASSERT_EQUAL_INT32(0, signExtend24(0x000000));
    TEST_ASSERT_EQUAL_INT32(8388607, signExtend24(0x7FFFFF));
    TEST_ASSERT_EQUAL_INT32(-8388608, signExtend24(0x800000));
    TEST_ASSERT_EQUAL_INT32(-1, signExtend24(0xFFFFFF));
}

static ScaleConfig cfg() {
    ScaleConfig c;
    c.emaAlpha = 0.5f;
    c.defaultFactor = 1000.0f;
    return c;
}

static void feed(ScaleCore& s, int32_t raw, int n) {
    for (int i = 0; i < n; i++) s.onRaw(raw);
}

static void test_tare_then_weight() {
    ScaleCore s(cfg());
    s.requestTare();
    TEST_ASSERT_TRUE(s.taring());
    TEST_ASSERT_EQUAL_FLOAT(0.0f, s.weight());
    ScaleCore::Event e = ScaleCore::Event::None;
    for (int i = 0; i < 16; i++) e = s.onRaw(5000);
    TEST_ASSERT_EQUAL((int)ScaleCore::Event::Tared, (int)e);
    TEST_ASSERT_EQUAL_INT32(5000, s.offset());
    feed(s, 5000 + 18000, 60);          // 18 g at 1000 counts/g
    TEST_ASSERT_FLOAT_WITHIN(0.01f, 18.0f, s.weight());
}

// Average of 10: the mean of the last 10 raw readings, so older readings drop out.
static void test_average_of_10() {
    ScaleCore s(cfg());
    s.requestTare();
    feed(s, 0, 16);
    s.requestOutput(Output::Average10);
    feed(s, 10000, 10);                 // 10 g x10
    TEST_ASSERT_EQUAL((int)Output::Average10, (int)s.output());
    TEST_ASSERT_FLOAT_WITHIN(0.001f, 10.0f, s.weight());
    feed(s, 20000, 5);                  // the spike filter delays a step by one reading: 6 x 10 g + 4 x 20 g
    TEST_ASSERT_FLOAT_WITHIN(0.001f, 14.0f, s.weight());
    feed(s, 20000, 6);                  // the 10 g readings have dropped out
    TEST_ASSERT_FLOAT_WITHIN(0.001f, 20.0f, s.weight());
}

// Continuous: the mean of every reading since the mode was chosen, restarted by a tare.
static void test_continuous_mean() {
    ScaleCore s(cfg());
    s.requestTare();
    feed(s, 0, 16);
    s.requestOutput(Output::Mean);
    feed(s, 10000, 30);
    feed(s, 40000, 10);                 // (31 x 10 + 9 x 40) / 40 = 16.75 g (the step is one reading late)
    TEST_ASSERT_FLOAT_WITHIN(0.001f, 16.75f, s.weight());
    TEST_ASSERT_EQUAL_UINT32(40, s.meanCount());
    s.requestTare();
    feed(s, 40000, 16);                 // tare at 40 g restarts the mean
    TEST_ASSERT_EQUAL_UINT32(0, s.meanCount());
    feed(s, 42000, 4);
    TEST_ASSERT_FLOAT_WITHIN(0.001f, 2.0f, s.weight());
    s.requestOutput(Output::Live);
    feed(s, 42000, 1);
    TEST_ASSERT_EQUAL((int)Output::Live, (int)s.output());
}

// The info payload the app parses (Crema/Scale/ScaleProtocol.swift, ScaleProtocolTests.info).
static void test_encode_info() {
    uint8_t b[INFO_PAYLOAD_LEN];
    encodeInfo(0, 5, 0, 535.0f, CalState::Done, 87, POWER_USB, b);
    const uint8_t want[INFO_PAYLOAD_LEN] = {1, 0, 5, 0, 0x00, 0xC0, 0x05, 0x44, 2, 87, 1};   // 535.0f = 0x4405C000
    TEST_ASSERT_EQUAL_HEX8_ARRAY(want, b, INFO_PAYLOAD_LEN);
    const uint8_t cmd[5] = {CMD_CALIBRATE, 0x10, 0x27, 0x00, 0x00};                       // 100.00 g
    TEST_ASSERT_EQUAL_UINT32(10000, readU32LE(cmd + 1));
}

static void test_battery_percent() {
    TEST_ASSERT_EQUAL_UINT8(BATTERY_UNKNOWN, batteryPercent(0));      // nothing on the pin
    TEST_ASSERT_EQUAL_UINT8(BATTERY_UNKNOWN, batteryPercent(2400));
    TEST_ASSERT_EQUAL_UINT8(0, batteryPercent(3200));
    TEST_ASSERT_EQUAL_UINT8(20, batteryPercent(3700));
    TEST_ASSERT_EQUAL_UINT8(52, batteryPercent(3850));                // halfway between 42 and 62
    TEST_ASSERT_EQUAL_UINT8(100, batteryPercent(4200));
    TEST_ASSERT_EQUAL_UINT8(100, batteryPercent(4350));                // charging, above the curve
    uint8_t last = 0;                                                  // never goes down as the voltage rises
    for (uint16_t mv = 3300; mv <= 4200; mv += 5) { uint8_t p = batteryPercent(mv); TEST_ASSERT_TRUE(p >= last); last = p; }
}

// Calibrating after the zero has tracked some drift measures from the tracked zero, not the tare.
static void test_calibration_after_zero_tracking() {
    ScaleConfig c; c.defaultFactor = 535.0f;
    ScaleCore s(c);
    s.requestTare(); feed(s, 0, 16);
    for (int i = 0; i < 80 * 40; i++) {                 // drift to +0.2 g, tracked away
        float drift = i < 1600 ? 0.2f * i / 1600 : 0.2f;
        s.onRaw((int32_t)(drift * 535.0f));
        if (i % 4 == 0) s.tick();
    }
    s.requestCalibrate(100.0f);
    ScaleCore::Event e = ScaleCore::Event::None;
    // True factor 500 counts/g: 100 g reads 50000 counts above the drifted zero.
    for (int i = 0; i < 60 && e == ScaleCore::Event::None; i++) e = s.onRaw((int32_t)(0.2f * 535.0f) + 50000);
    TEST_ASSERT_EQUAL((int)ScaleCore::Event::Calibrated, (int)e);
    TEST_ASSERT_FLOAT_WITHIN(1.5f, 500.0f, s.factor());
}

static void test_encode_mode_bits() {
    uint8_t b[WEIGHT_PAYLOAD_LEN];
    encodeWeight(36.42f, true, b, 2);
    TEST_ASSERT_EQUAL_HEX8(0x05, b[4]);  // stable + mode 2
    encodeWeight(1.0f, false, b, 1);
    TEST_ASSERT_EQUAL_HEX8(0x02, b[4]);
}

// Deterministic noise in [-1, 1).
static float noise(uint32_t& st) { st = st * 1664525u + 1013904223u; return (float)(st >> 8) / 8388608.0f - 1.0f; }

static ScaleConfig realistic() {        // the board's 80 SPS tuning, 535 counts/g as on the prototype
    ScaleConfig c;
    c.defaultFactor = 535.0f;
    return c;
}

// A single bad reading, as interference gives, never moves the output.
static void test_spike_is_ignored() {
    ScaleCore s(realistic());
    s.requestTare(); feed(s, 0, 16);
    feed(s, 0, 40);
    s.onRaw(-150);                      // -0.28 g, one reading
    feed(s, 0, 2);
    TEST_ASSERT_FLOAT_WITHIN(0.001f, 0.0f, s.weight());
}

// Steady: noise of 0.06 g sd at the input (as recorded on the prototype) comes out under 0.06 g peak to peak, so
// with the zero held by zero tracking it stays well inside the app's +-0.15 g zero hold. (Recorded before: 0.39 g.)
static void test_steady_noise_is_smoothed() {
    ScaleCore s(realistic());
    s.requestTare(); feed(s, 0, 16);
    uint32_t st = 7;
    float lo = 1e9f, hi = -1e9f;
    for (int i = 0; i < 1600; i++) {    // 20 s
        s.onRaw((int32_t)(noise(st) * 0.1f * 535.0f));   // uniform +-0.1 g (sd 0.058 g)
        if (i > 400) { float w = s.weight(); if (w < lo) lo = w; if (w > hi) hi = w; }
    }
    char msg[48]; snprintf(msg, sizeof msg, "p-p %.4f g", hi - lo);
    TEST_ASSERT_TRUE_MESSAGE(hi - lo < 0.06f, msg);
}

// Moving: a 2 g/s pour is followed closely, and a placed weight settles within half a second.
static void test_pour_is_followed() {
    ScaleCore s(realistic());
    s.requestTare(); feed(s, 0, 16);
    s.setRate(80, 0.6f, 0.025f, 0.5f, 8);
    for (int i = 0; i < 400; i++) s.onRaw((int32_t)(2.0f * i / 80.0f * 535.0f));   // 5 s at 2 g/s
    TEST_ASSERT_FLOAT_WITHIN(0.25f, 2.0f * 399 / 80.0f, s.weight());
    feed(s, (int32_t)(18.0f * 535.0f), 40);                                   // a step to 18 g
    TEST_ASSERT_FLOAT_WITHIN(0.05f, 18.0f, s.weight());
}

// The machine's pump shakes the scale. +-2 g at the usual pump frequencies comes out under 0.1 g, with the converter's
// clock up to 3 % off, at any phase. Without the vibration filter it was up to 0.7 g.
static void test_vibration_is_averaged_out() {
    for (double hz : {24.0, 25.0, 50.0, 60.0, 100.0, 120.0})
        for (double sps : {77.6, 80.0, 82.4})
            for (double phase : {0.0, 0.4, 0.8, 1.2}) {
                ScaleCore s(realistic());
                float worst = 0;
                for (int i = 0; i < 1600; i++) {
                    s.onRaw((int32_t)lround((36.0 + 2.0 * sin(6.283185307 * hz * i / sps + phase)) * 535.0));
                    if (i > 800) worst = fmaxf(worst, fabsf(s.weight() - 36.0f));
                }
                char msg[80]; snprintf(msg, sizeof msg, "%.0f Hz at %.1f SPS: %.3f g", hz, sps, worst);
                TEST_ASSERT_TRUE_MESSAGE(worst < 0.1f, msg);
            }
}

// Lone 3 g spikes in ordinary noise stay out of the average, and pouring while the machine shakes is still followed.
static void test_vibration_filter_keeps_spikes_out_and_follows_a_pour() {
    ScaleCore s(realistic());
    uint32_t st = 9;
    float worst = 0;
    for (int i = 0; i < 4000; i++) {
        double x = 36 + noise(st) * 0.1 + (i > 400 && i % 200 == 0 ? 3 : 0);
        s.onRaw((int32_t)lround(x * 535));
        if (i > 400) worst = fmaxf(worst, fabsf(s.weight() - 36.0f));
    }
    TEST_ASSERT_TRUE(worst < 0.05f);

    ScaleCore p(realistic());
    worst = 0;
    for (int i = 0; i < 1600; i++) {
        double t = i / 80.0, g = t > 10 ? 2 * (t - 10) : 0;
        p.onRaw((int32_t)lround((g + 2 * sin(6.283185307 * 50 * t + 0.4)) * 535));
        if (t > 12) worst = fmaxf(worst, fabsf(p.weight() - (float)g));
    }
    TEST_ASSERT_TRUE(worst < 0.3f);
}

// Changing the rate refills the filter from new readings and doesn't make the weight jump; 1 sample turns it off.
static void test_rate_change_keeps_the_weight() {
    ScaleCore s(realistic());
    feed(s, 18 * 535, 200);
    s.setRate(10, 0.7f, 0.18f, 0.95f, 1);
    for (int i = 0; i < 10; i++) { s.onRaw(18 * 535); TEST_ASSERT_FLOAT_WITHIN(0.01f, 18.0f, s.weight()); }
    s.setRate(80, 0.6f, 0.025f, 0.5f, 8);
    for (int i = 0; i < 20; i++) { s.onRaw(18 * 535); TEST_ASSERT_FLOAT_WITHIN(0.01f, 18.0f, s.weight()); }
}

// Zero tracking: a slow drift of 0.2 g on an empty scale is followed, so it keeps reading about zero; a real
// weight (above 0.5 g) is left alone.
static void test_zero_tracking() {
    ScaleCore s(realistic());
    s.requestTare(); feed(s, 0, 16);
    for (int i = 0; i < 80 * 40; i++) {                 // 40 s, drifting to +0.2 g over the first 20 s
        float drift = i < 1600 ? 0.2f * i / 1600 : 0.2f;
        s.onRaw((int32_t)(drift * 535.0f));
        if (i % 4 == 0) s.tick();
    }
    TEST_ASSERT_FLOAT_WITHIN(0.05f, 0.0f, s.weight());
    TEST_ASSERT_FLOAT_WITHIN(0.05f, 0.2f, s.zeroTrim());

    ScaleCore w(realistic());
    w.requestTare(); feed(w, 0, 16);
    for (int i = 0; i < 80 * 20; i++) { w.onRaw((int32_t)(5.0f * 535.0f)); if (i % 4 == 0) w.tick(); }
    TEST_ASSERT_FLOAT_WITHIN(0.01f, 5.0f, w.weight());
}

static void test_calibration() {
    ScaleCore s(cfg());
    s.requestTare();
    feed(s, -2000, 16);
    s.requestCalibrate(100.0f);
    ScaleCore::Event e = ScaleCore::Event::None;
    for (int i = 0; i < 40 && e == ScaleCore::Event::None; i++) e = s.onRaw(-2000 + 107000);
    TEST_ASSERT_EQUAL((int)ScaleCore::Event::Calibrated, (int)e);
    TEST_ASSERT_FLOAT_WITHIN(0.01f, 1070.0f, s.factor());
    feed(s, -2000 + 107000, 10);
    TEST_ASSERT_FLOAT_WITHIN(0.01f, 100.0f, s.weight());
}

static void test_calibration_without_load_fails() {
    ScaleCore s(cfg());
    s.requestTare();
    feed(s, 0, 16);
    s.requestCalibrate(100.0f);
    ScaleCore::Event e = ScaleCore::Event::None;
    for (int i = 0; i < 40 && e == ScaleCore::Event::None; i++) e = s.onRaw(10);
    TEST_ASSERT_EQUAL((int)ScaleCore::Event::CalFailed, (int)e);
    TEST_ASSERT_EQUAL_FLOAT(1000.0f, s.factor());
}

static void test_stability() {
    ScaleCore s(cfg());
    for (int i = 0; i < kStableWindow; i++) { feed(s, 0, 4); s.tick(); }
    TEST_ASSERT_TRUE(s.stable());
    // A pour: the reading climbs 1 g per tick.
    for (int i = 0; i < kStableWindow; i++) { feed(s, (i + 1) * 1000, 20); s.tick(); }
    TEST_ASSERT_FALSE(s.stable());
    s.requestTare();
    TEST_ASSERT_FALSE(s.stable());
}

static void test_noise_meter() {
    ScaleCore s(cfg());
    s.requestNoise(4);
    ScaleCore::Event e = ScaleCore::Event::None;
    const int32_t raws[] = {-100, 100, -100, 100};   // +-0.1 g
    for (int32_t r : raws) e = s.onRaw(r);
    TEST_ASSERT_EQUAL((int)ScaleCore::Event::NoiseDone, (int)e);
    TEST_ASSERT_EQUAL(4, s.noise().n);
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 0.2f, s.noise().ppG);
    TEST_ASSERT_FLOAT_WITHIN(1e-3f, 0.11547f, s.noise().sdG);   // sample sd
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 0.0f, s.noise().meanG);
}

static void test_power_policy() {
    using crema::PowerOff;
    const uint32_t MIN = 60000;
    auto is = [](PowerOff want, PowerOff got) { TEST_ASSERT_EQUAL((int)want, (int)got); };
    {   // idle on battery: off after 5 minutes, and use restarts the clock
        crema::PowerPolicy p;
        is(PowerOff::No, p.update(1000, false, false, false, 0, 3900));
        is(PowerOff::No, p.update(1000 + 5 * MIN - 1, false, false, false, 0.5f, 3900));
        is(PowerOff::No, p.update(1000 + 5 * MIN, false, false, false, 40, 3900));      // a cup went on
        is(PowerOff::No, p.update(1000 + 9 * MIN, false, false, true, 40, 3900));       // button
        is(PowerOff::No, p.update(1000 + 14 * MIN - 1, false, false, false, 40, 3900));
        is(PowerOff::Idle, p.update(1000 + 14 * MIN, false, false, false, 40, 3900));
    }
    {   // a connected phone: 30 minutes; it leaving counts as use
        crema::PowerPolicy p;
        p.update(0, false, true, false, 0, 3900);
        is(PowerOff::No, p.update(29 * MIN, false, true, false, 0, 3900));
        is(PowerOff::No, p.update(29 * MIN + 1, false, false, false, 0, 3900));
        is(PowerOff::Idle, p.update(34 * MIN + 1, false, false, false, 0, 3900));
    }
    {   // never on USB, even with a flat cell
        crema::PowerPolicy p;
        for (uint32_t t = 0; t < 300 * MIN; t += MIN) is(PowerOff::No, p.update(t, true, false, false, 0, 3000));
        is(PowerOff::No, p.update(300 * MIN, false, false, false, 0, 3900));   // unplugged: the clock starts now
    }
    {   // flat cell: only if it stays low for 10 s, whatever is connected. No cell reading: ignored
        crema::PowerPolicy p;
        is(PowerOff::No, p.update(0, false, true, true, 0, 3400));
        is(PowerOff::No, p.update(1000, false, true, true, 0, 3250));
        is(PowerOff::No, p.update(9000, false, true, true, 0, 3310));
        is(PowerOff::No, p.update(10000, false, true, true, 0, 3250));
        is(PowerOff::LowBattery, p.update(19000, false, true, true, 0, 3250));
        crema::PowerPolicy q;
        for (uint32_t t = 0; t < 60000; t += 1000) is(PowerOff::No, q.update(t, false, false, true, 0, 0));
    }
    {   // the millisecond counter wraps after 49 days
        crema::PowerPolicy p;
        p.update(0xFFFFFFFFu - 1000, false, false, false, 0, 3900);
        is(PowerOff::No, p.update(5 * MIN - 2000, false, false, false, 0, 3900));
        is(PowerOff::Idle, p.update(5 * MIN, false, false, false, 0, 3900));
    }
}

// Plays a button to the reader every 5 ms and keeps the events that aren't None.
struct Finger {
    ButtonReader b;
    uint32_t t;
    bool useDouble, useHold;
    ButtonEvent got[8];
    int n = 0;
    explicit Finger(bool dbl = false, bool hold = true, uint32_t start = 1000) : t(start), useDouble(dbl), useHold(hold) {}
    void play(bool down, uint32_t ms) {
        for (uint32_t end = t + ms; t != end; t += 5) {
            ButtonEvent e = b.update(t, down, useDouble, useHold);
            if (e != ButtonEvent::None && n < 8) got[n++] = e;
        }
    }
    void saw(std::initializer_list<ButtonEvent> want) {
        TEST_ASSERT_EQUAL((int)want.size(), n);
        int i = 0;
        for (ButtonEvent e : want) TEST_ASSERT_EQUAL((int)e, (int)got[i++]);
        n = 0;
    }
};

static void test_button_presses() {
    using E = ButtonEvent;
    {   // no double press set: a press counts as soon as it ends
        Finger f; f.play(false, 100); f.play(true, 200); f.play(false, 5); f.saw({E::Press});
        f.play(false, 1000); f.saw({});
    }
    {   // with one set: a press waits to see whether another follows
        Finger f(true); f.play(false, 100); f.play(true, 200); f.play(false, 300); f.saw({});
        f.play(false, 100); f.saw({E::Press});
        f.play(true, 100); f.play(false, 200); f.play(true, 100); f.play(false, 600); f.saw({E::Double});
        f.play(true, 100); f.play(false, 200); f.play(true, 100); f.play(false, 200); f.play(true, 100); f.play(false, 600); f.saw({E::Double, E::Press});
    }
    {   // the hold fires once, while the button is down, and uses up the press
        Finger f; f.play(false, 100); f.play(true, 1995); f.saw({}); f.play(true, 20); f.saw({E::Hold});
        f.play(true, 5000); f.play(false, 1000); f.saw({});
        f.play(true, 200); f.play(false, 100); f.saw({E::Press});
    }
    {   // 10 s always pairs: once, while the button is down, whether or not the hold did something on the way
        Finger f; f.play(false, 100); f.play(true, 9995); f.saw({E::Hold}); f.play(true, 20); f.saw({E::Pair});
        f.play(true, 20000); f.play(false, 1000); f.saw({});
        f.play(true, 200); f.play(false, 100); f.saw({E::Press});
    }
    {   // no hold (none set, or off on USB power): nothing between a short press and 10 s
        Finger f(false, false); f.play(false, 100);
        f.play(true, 1500); f.play(false, 500); f.saw({});
        f.play(true, 2500); f.play(false, 500); f.saw({});
        f.play(true, 9900); f.play(false, 500); f.saw({});
        f.play(true, 10500); f.play(false, 500); f.saw({E::Pair});
    }
    {   // contacts that chatter make one press, and so does the counter wrapping
        Finger f(false, true, 0xFFFFFFFFu - 299); f.play(false, 200);
        for (int i = 0; i < 3; i++) { f.play(true, 5); f.play(false, 5); }
        f.play(true, 200); f.play(false, 5); f.play(true, 5); f.play(false, 300); f.saw({E::Press});
    }
}

static void test_button_that_switched_the_scale_on() {
    using E = ButtonEvent;
    {   // however short or long, it isn't a press, a double or a hold, so it can't tare or switch off again
        Finger f(true); f.play(true, 100); f.play(false, 1000); f.saw({});
        f.play(true, 100); f.play(false, 1000); f.saw({E::Press});
        Finger g(true); g.play(true, 2500); g.play(false, 1000); g.saw({});
        Finger h(true); h.play(true, 100); h.play(false, 100); h.play(true, 100); h.play(false, 1000); h.saw({E::Press});   // not half of a double
    }
    {   // but holding on for 10 s still pairs, whatever the hold is set to
        Finger f; f.play(true, 9900); f.play(false, 500); f.saw({});
        Finger g; g.play(true, 10500); g.play(false, 500); g.saw({E::Pair});
        Finger h(true, false); h.play(true, 10500); h.play(false, 500); h.saw({E::Pair});
    }
}

static void test_button_map() {
    ButtonMap m;
    auto is = [&](ButtonAction p, ButtonAction d, ButtonAction h) {
        TEST_ASSERT_EQUAL((int)p, (int)m.press()); TEST_ASSERT_EQUAL((int)d, (int)m.twice()); TEST_ASSERT_EQUAL((int)h, (int)m.hold());
    };
    is(ButtonAction::None, ButtonAction::None, ButtonAction::Off);       // as shipped: power only
    TEST_ASSERT_TRUE(m.set("press tare")); TEST_ASSERT_TRUE(m.set("double  mode")); TEST_ASSERT_TRUE(m.set("hold none"));
    is(ButtonAction::Tare, ButtonAction::Mode, ButtonAction::None);
    for (const char* bad : {"", "press", "press ", "press jump", "pres tare", "presses tare", "hold off now"}) TEST_ASSERT_FALSE(m.set(bad));
    is(ButtonAction::Tare, ButtonAction::Mode, ButtonAction::None);
    const uint8_t good[] = {0, 3, 1}, bad[] = {1, 9, 1};
    TEST_ASSERT_FALSE(m.load(bad, 3)); TEST_ASSERT_FALSE(m.load(good, 2)); TEST_ASSERT_FALSE(m.load(good, -1));
    is(ButtonAction::Tare, ButtonAction::Mode, ButtonAction::None);
    TEST_ASSERT_TRUE(m.load(good, 3));
    is(ButtonAction::None, ButtonAction::Pair, ButtonAction::Off);
}

int main() {
    UNITY_BEGIN();
    RUN_TEST(test_uuid_bytes_match_strings);
    RUN_TEST(test_encode_matches_readme_example);
    RUN_TEST(test_encode_negative);
    RUN_TEST(test_sign_extend_24);
    RUN_TEST(test_tare_then_weight);
    RUN_TEST(test_average_of_10);
    RUN_TEST(test_continuous_mean);
    RUN_TEST(test_encode_mode_bits);
    RUN_TEST(test_spike_is_ignored);
    RUN_TEST(test_steady_noise_is_smoothed);
    RUN_TEST(test_pour_is_followed);
    RUN_TEST(test_zero_tracking);
    RUN_TEST(test_encode_info);
    RUN_TEST(test_calibration_after_zero_tracking);
    RUN_TEST(test_calibration);
    RUN_TEST(test_calibration_without_load_fails);
    RUN_TEST(test_vibration_is_averaged_out);
    RUN_TEST(test_vibration_filter_keeps_spikes_out_and_follows_a_pour);
    RUN_TEST(test_rate_change_keeps_the_weight);
    RUN_TEST(test_stability);
    RUN_TEST(test_noise_meter);
    RUN_TEST(test_battery_percent);
    RUN_TEST(test_power_policy);
    RUN_TEST(test_button_presses);
    RUN_TEST(test_button_that_switched_the_scale_on);
    RUN_TEST(test_button_map);
    return UNITY_END();
}
