#pragma once
// Serial command line shared by all boards (115200 baud, newline-terminated):
//   tare | cal <grams> | factor <n> | info | noise [samples] | speed 10|80 | mode ... | log | stream [s] | help
#ifdef ARDUINO
#include <Arduino.h>
#include "ScaleCore.h"

namespace crema {

struct ConsoleHooks {
    const char* board = "";
    const char* version = nullptr;         // firmware version for `info`, if the board has one
    void (*saveFactor)(float factor) = nullptr;
    bool (*setSpeed)(int sps) = nullptr;   // nullptr: board can't change rate from firmware
    int  (*speed)() = nullptr;             // current samples per second, if known
    int  (*clients)() = nullptr;           // connected BLE centrals
    // Board-specific commands (e.g. `pair`, `unpair`): return true if handled. Listed by `help` via `extraHelp`.
    bool (*command)(const char* cmd, const char* arg, Stream& io) = nullptr;
    const char* extraHelp = nullptr;
};

class ScaleConsole {
public:
    ScaleConsole(Stream& io, ScaleCore& core, const ConsoleHooks& hooks)
        : io_(io), core_(core), hooks_(hooks) {}

    void poll();                      // read and run serial commands
    void report(ScaleCore::Event e);  // print the outcome of tare / cal / noise
    void tick(uint32_t nowMs);        // `log` mode: one line per second (drift test)
    // `stream` mode: one `ms,raw,grams` line for every raw reading (call after each ScaleCore::onRaw).
    void sample(uint32_t nowMs, int32_t raw);
    void printHelp();

private:
    void run(char* line);
    void printInfo();

    Stream& io_;
    ScaleCore& core_;
    ConsoleHooks hooks_;
    char buf_[48];
    uint8_t len_ = 0;
    bool logging_ = false;
    uint32_t logStart_ = 0, lastLog_ = 0;
    uint32_t streamUntil_ = 0;
};

}  // namespace crema
#endif
