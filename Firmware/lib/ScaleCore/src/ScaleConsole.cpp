#ifdef ARDUINO
#include "ScaleConsole.h"
#include <stdlib.h>
#include <string.h>

namespace crema {

// Print::print(float, digits) is used instead of printf("%f") because newlib-nano on the
// nRF52 core may be built without float printf support.

void ScaleConsole::poll() {
    while (io_.available()) {
        char ch = (char)io_.read();
        if (ch == '\n' || ch == '\r') {
            buf_[len_] = '\0';
            if (len_ > 0) run(buf_);
            len_ = 0;
        } else if (len_ < sizeof(buf_) - 1) {
            buf_[len_++] = ch;
        }
    }
}

void ScaleConsole::printHelp() {
    io_.print("commands: tare | cal <grams> | factor <n> | info | noise [samples] | speed 10|80 | mode live|avg10|mean | log | stream [s] | help");
    if (hooks_.extraHelp) { io_.print(" | "); io_.print(hooks_.extraHelp); }
    io_.println();
}

void ScaleConsole::printInfo() {
    io_.print("board=");    io_.print(hooks_.board);
    if (hooks_.version) { io_.print(" fw="); io_.print(hooks_.version); }
    io_.print(" weight=");  io_.print(core_.weight(), 2);
    io_.print(" g stable="); io_.print(core_.stable() ? 1 : 0);
    io_.print(" raw=");     io_.print(core_.lastRaw());
    io_.print(" offset=");  io_.print(core_.offset());
    io_.print(" factor=");  io_.print(core_.factor(), 3);
    static const char* const kModes[] = {"live", "avg10", "mean"};
    io_.print(" mode=");    io_.print(kModes[(int)core_.output()]);
    io_.print(" zerotrack="); io_.print(core_.zeroTrim(), 3);
    if (core_.output() == Output::Mean) { io_.print(" n="); io_.print(core_.meanCount()); }
    if (hooks_.speed) { io_.print(" sps="); io_.print(hooks_.speed()); }
    if (hooks_.clients) { io_.print(" clients="); io_.print(hooks_.clients()); }
    io_.println();
}

void ScaleConsole::run(char* line) {
    while (*line == ' ') line++;
    char* arg = strchr(line, ' ');
    if (arg) { *arg++ = '\0'; while (*arg == ' ') arg++; }

    if (!strcmp(line, "tare")) {
        core_.requestTare();
    } else if (!strcmp(line, "cal")) {
        float g = arg ? (float)atof(arg) : 0;
        if (g > 0) {
            io_.print("calibrating with "); io_.print(g, 1); io_.println(" g...");
            core_.requestCalibrate(g);
        } else {
            io_.println("usage: cal <grams>   e.g. cal 100  (tare the empty scale first)");
        }
    } else if (!strcmp(line, "factor")) {
        float f = arg ? (float)atof(arg) : 0;
        if (f != 0) {
            core_.setFactor(f);
            if (hooks_.saveFactor) hooks_.saveFactor(f);
            io_.print("factor="); io_.print(f, 3); io_.println(" (saved)");
        } else {
            io_.println("usage: factor <counts per gram>");
        }
    } else if (!strcmp(line, "info")) {
        printInfo();
    } else if (!strcmp(line, "noise")) {
        int n = arg ? atoi(arg) : 0;
        if (n < 2) n = hooks_.speed ? hooks_.speed() * 10 : 100;   // ~10 s of samples
        io_.print("measuring noise over "); io_.print(n); io_.println(" samples - keep the scale still...");
        core_.requestNoise(n);
    } else if (!strcmp(line, "speed")) {
        int sps = arg ? atoi(arg) : 0;
        if (!hooks_.setSpeed) {
            io_.println("this board sets the rate in hardware (HX711 RATE pin)");
        } else if ((sps == 10 || sps == 80) && hooks_.setSpeed(sps)) {
            io_.print("speed="); io_.print(sps); io_.println(" SPS; re-taring");
            core_.requestTare();
        } else {
            io_.println("usage: speed 10|80");
        }
    } else if (!strcmp(line, "mode")) {
        if (arg && !strcmp(arg, "live"))       core_.requestOutput(Output::Live);
        else if (arg && !strcmp(arg, "avg10")) core_.requestOutput(Output::Average10);
        else if (arg && !strcmp(arg, "mean"))  core_.requestOutput(Output::Mean);
        else { io_.println("usage: mode live|avg10|mean"); return; }
        io_.print("mode "); io_.println(arg);
    } else if (!strcmp(line, "stream")) {
        long secs = arg ? atol(arg) : 30;
        if (secs < 1) secs = 1;
        if (secs > 600) secs = 600;
        io_.print("stream: ms,raw,grams for "); io_.print(secs); io_.print(" s, clients=");
        io_.println(hooks_.clients ? hooks_.clients() : 0);
        streamUntil_ = millis() + (uint32_t)secs * 1000u;
    } else if (!strcmp(line, "log")) {
        logging_ = !logging_;
        logStart_ = lastLog_ = millis();
        io_.println(logging_ ? "log on: seconds,grams,raw (type `log` to stop)" : "log off");
    } else if (hooks_.command && hooks_.command(line, arg ? arg : "", io_)) {
        // handled by the board
    } else {
        printHelp();
    }
}

void ScaleConsole::report(ScaleCore::Event e) {
    switch (e) {
    case ScaleCore::Event::Tared:
        io_.println("tared");
        break;
    case ScaleCore::Event::Calibrated:
        if (hooks_.saveFactor) hooks_.saveFactor(core_.factor());
        io_.print("calibrated: factor="); io_.print(core_.factor(), 3); io_.println(" counts/g (saved)");
        break;
    case ScaleCore::Event::CalFailed:
        io_.println("cal failed: no load detected - tare empty, then place the weight and retry");
        break;
    case ScaleCore::Event::NoiseDone: {
        const auto& n = core_.noise();
        io_.print("noise: n=");  io_.print(n.n);
        io_.print(" mean=");     io_.print(n.meanG, 3);
        io_.print(" g sd=");     io_.print(n.sdG, 3);
        io_.print(" g p-p=");    io_.print(n.ppG, 3);
        io_.print(" g (sd ");    io_.print(n.sdCounts, 1);
        io_.println(" counts, unfiltered)");
        break;
    }
    default:
        break;
    }
}

void ScaleConsole::sample(uint32_t nowMs, int32_t raw) {
    if (!streamUntil_) return;
    if ((int32_t)(nowMs - streamUntil_) >= 0) { streamUntil_ = 0; io_.println("stream end"); return; }
    io_.print(nowMs); io_.print(','); io_.print(raw); io_.print(','); io_.println(core_.weight(), 3);
}

void ScaleConsole::tick(uint32_t nowMs) {
    if (!logging_ || nowMs - lastLog_ < 1000) return;
    lastLog_ = nowMs;
    io_.print((nowMs - logStart_) / 1000);
    io_.print(',');
    io_.print(core_.weight(), 2);
    io_.print(',');
    io_.println(core_.lastRaw());
}

}  // namespace crema
#endif
