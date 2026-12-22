// Crema Scale (LEGACY ESP32-C3 + HX711): load cell -> filtered grams -> BLE notify.
// Signal chain, tare, calibration and serial commands are shared: lib/ScaleCore.
#include <Arduino.h>
#include <HX711.h>
#include <NimBLEDevice.h>
#include <Preferences.h>
#include "config.h"
#include "CremaProtocol.h"
#include "ScaleConsole.h"

static HX711 hx;
static Preferences prefs;
static NimBLEServer* server = nullptr;
static NimBLECharacteristic* weightChar = nullptr;

static crema::ScaleCore core(scaleConfig());

static void saveFactor(float f) { prefs.putFloat("factor", f); }
static int clientCount() { return server ? server->getConnectedCount() : 0; }

static crema::ConsoleHooks hooks() {
    crema::ConsoleHooks h;
    h.board = "esp32-c3+hx711";
    h.saveFactor = saveFactor;
    h.clients = clientCount;
    return h;
}
static crema::ScaleConsole console(Serial, core, hooks());

// ---------- BLE ----------

class ServerCallbacks : public NimBLEServerCallbacks {
    void onConnect(NimBLEServer* s, NimBLEConnInfo& info) override {
        // 15–30 ms connection interval keeps 20 Hz notifications smooth.
        s->updateConnParams(info.getConnHandle(), 12, 24, 0, 200);
        Serial.println("BLE: connected");
    }
    void onDisconnect(NimBLEServer*, NimBLEConnInfo&, int reason) override {
        Serial.printf("BLE: disconnected (%d), advertising\n", reason);
        NimBLEDevice::startAdvertising();
    }
};

class ControlCallbacks : public NimBLECharacteristicCallbacks {
    void onWrite(NimBLECharacteristic* c, NimBLEConnInfo&) override {
        NimBLEAttValue v = c->getValue();
        if (v.length() >= 1 && v.data()[0] == crema::CMD_TARE) core.requestTare();
    }
};

static void setupBLE() {
    NimBLEDevice::init(CREMA_ADV_NAME);
    NimBLEDevice::setPower(9);  // dBm
    server = NimBLEDevice::createServer();
    server->setCallbacks(new ServerCallbacks());

    NimBLEService* svc = server->createService(CREMA_SERVICE_UUID);
    weightChar = svc->createCharacteristic(CREMA_WEIGHT_UUID, NIMBLE_PROPERTY::READ | NIMBLE_PROPERTY::NOTIFY);
    NimBLECharacteristic* control =
        svc->createCharacteristic(CREMA_CONTROL_UUID, NIMBLE_PROPERTY::WRITE | NIMBLE_PROPERTY::WRITE_NR);
    control->setCallbacks(new ControlCallbacks());

    NimBLEAdvertising* adv = NimBLEDevice::getAdvertising();
    adv->addServiceUUID(CREMA_SERVICE_UUID);
    adv->setName(CREMA_ADV_NAME);
    adv->start();
}

static void publish(float grams, bool stable) {
    uint8_t buf[crema::WEIGHT_PAYLOAD_LEN];
    crema::encodeWeight(grams, stable, buf);
    weightChar->setValue(buf, sizeof(buf));
    if (server->getConnectedCount() > 0) weightChar->notify();
}

// ---------- Button ----------

static void handleButton() {
    static bool last = HIGH;
    static uint32_t changedAt = 0;
    bool now = digitalRead(PIN_TARE_BTN);
    if (now != last && millis() - changedAt > 30) {
        changedAt = millis();
        last = now;
        if (now == LOW) core.requestTare();
    }
}

// ---------- Main ----------

void setup() {
    Serial.begin(115200);
    pinMode(PIN_TARE_BTN, INPUT_PULLUP);
    pinMode(PIN_LED, OUTPUT);
    digitalWrite(PIN_LED, HIGH);

    prefs.begin("crema", false);
    core.setFactor(prefs.getFloat("factor", scaleConfig().defaultFactor));

    hx.begin(PIN_HX711_DOUT, PIN_HX711_SCK);
    setupBLE();
    core.requestTare();
    Serial.print("Crema Scale (legacy ESP32-C3) ready. factor=");
    Serial.println(core.factor(), 3);
    console.printHelp();
}

void loop() {
    console.poll();
    handleButton();

    if (hx.is_ready()) console.report(core.onRaw(hx.read()));

    static uint32_t lastNotify = 0;
    if (millis() - lastNotify >= NOTIFY_INTERVAL_MS) {
        lastNotify = millis();
        core.tick();
        publish(core.weight(), core.stable());
    }
    digitalWrite(PIN_LED, core.busy() ? LOW : HIGH);  // active low: lit while taring/calibrating
    console.tick(millis());
}
