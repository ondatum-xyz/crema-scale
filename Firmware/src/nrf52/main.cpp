// Crema Scale: Pro Micro nRF52840 + ADS1232 + TAL220 2 kg -> filtered grams -> BLE notify.
// Same GATT contract as the ESP32 build (lib/ScaleCore/src/CremaProtocol.h); the app needs no changes.
#include <Arduino.h>
#include <bluefruit.h>
#include <Adafruit_LittleFS.h>
#include <InternalFileSystem.h>
#include "config.h"
#include "nrf_pins.h"
#include "ADS1232.h"
#include "Button.h"
#include "CremaProtocol.h"
#include "PowerPolicy.h"
#include "ScaleCore.h"
#include "ScaleConsole.h"

using namespace Adafruit_LittleFS_Namespace;

static ADS1232 adc([] {
    ADS1232::Pins p;
    p.dout = PIN_ADC_DOUT;
    p.sclk = PIN_ADC_SCLK;
    p.pdwn = PIN_ADC_PDWN;
    p.speed = PIN_ADC_SPEED;
    p.gain0 = PIN_ADC_GAIN0;
    p.gain1 = PIN_ADC_GAIN1;
    p.a0 = PIN_ADC_A0;
    return p;
}());

static crema::ScaleCore core(scaleConfig());

static BLEService        cremaService(crema::kServiceUuidLE);
static BLECharacteristic weightChr(crema::kWeightUuidLE);
static BLECharacteristic controlChr(crema::kControlUuidLE);
static BLECharacteristic infoChr(crema::kInfoUuidLE);
static crema::CalState calState = crema::CalState::Idle;
static uint16_t batteryMv = 0;                         // smoothed B+ voltage; 0 until the first reading
static uint8_t  batteryPct = crema::BATTERY_UNKNOWN;
static uint8_t  powerFlags = 0;
static crema::PowerPolicy powerPolicy;                // switches off when idle or flat, on battery only

// Refresh the info characteristic (and notify subscribed phones) after the factor or calibration state changes.
static void publishInfo() {
    uint8_t buf[crema::INFO_PAYLOAD_LEN];
    crema::encodeInfo(FW_MAJOR, FW_MINOR, FW_PATCH, core.factor(), calState, batteryPct, powerFlags, buf);
    infoChr.write(buf, sizeof buf);
    for (uint16_t h = 0; h < BLE_MAX_CONNECTION; h++)
        if (Bluefruit.connected(h) && infoChr.notifyEnabled(h)) infoChr.notify(h, buf, sizeof buf);
}

// ---------- Battery ----------

static uint16_t readBatteryMv() {
    analogReference(AR_INTERNAL);   // 0.6 V x 6: 0 .. 3.6 V at the pin (4.2 V on B+ is 2.99 V there)
    analogReadResolution(12);
    analogSampleTime(40);           // the divider is 2.8 MOhm: give the sample capacitor time to charge
    analogOversampling(8);
    uint32_t pinMv = (uint32_t)analogRead(A0) * 3600 / 4095;
    return (uint16_t)(pinMv * (BAT_DIVIDER_TOP_K + BAT_DIVIDER_BOTTOM_K) / BAT_DIVIDER_BOTTOM_K);
}

static bool usbPowered() {
    uint32_t status = 0;
    sd_power_usbregstatus_get(&status);
    return status & POWER_USBREGSTATUS_VBUSDETECT_Msk;
}

// Sample, smooth, and publish only when the shown figure moves (2 % either way) or USB comes or goes.
static void updateBattery(bool force = false) {
    static uint32_t last = 0;
    if (!force && millis() - last < BAT_SAMPLE_MS) return;
    last = millis();
    uint16_t mv = readBatteryMv();
    batteryMv = batteryMv == 0 || force ? mv : (uint16_t)((batteryMv * 7u + mv) / 8u);
    uint8_t pct = crema::batteryPercent(batteryMv);
    uint8_t flags = usbPowered() ? crema::POWER_USB : 0;
    bool moved = (pct == crema::BATTERY_UNKNOWN) != (batteryPct == crema::BATTERY_UNKNOWN) ||
                 (pct != crema::BATTERY_UNKNOWN && abs((int)pct - (int)batteryPct) >= 2);
    if (moved || flags != powerFlags || force) {
        batteryPct = pct;
        powerFlags = flags;
        if (!force) publishInfo();
    }
}

// ---------- Persistence (LittleFS on internal flash) ----------

// One file per gain, so a factor calibrated at gain 128 is never reused at gain 64 (half the counts).
static const char* FACTOR_FILE = (ADC_GAIN == ADS1232::Gain::x128) ? "/crema_factor" : "/crema_factor_g64";

static float loadFactor(float fallback) {
    File f(InternalFS);
    float v = fallback;
    if (f.open(FACTOR_FILE, FILE_O_READ)) {
        float stored;
        if (f.read(&stored, sizeof stored) == sizeof stored && stored == stored && stored != 0) v = stored;
        f.close();
    }
    return v;
}

static void saveFactor(float v) {
    InternalFS.remove(FACTOR_FILE);         // FILE_O_WRITE appends, so start fresh
    File f(InternalFS);
    if (f.open(FACTOR_FILE, FILE_O_WRITE)) {
        f.write((const uint8_t*)&v, sizeof v);
        f.close();
    }
    publishInfo();   // the app shows the factor
}

static const char* BUTTON_FILE = "/crema_button";    // what each press does: one byte per kind of press
static crema::ButtonMap buttonMap;

static void loadButtonMap() {
    File f(InternalFS);
    uint8_t b[crema::BUTTON_PRESS_COUNT + 1];
    if (!f.open(BUTTON_FILE, FILE_O_READ)) return;
    buttonMap.load(b, f.read(b, sizeof b));
    f.close();
}

static bool saveButtonMap() {
    InternalFS.remove(BUTTON_FILE);
    File f(InternalFS);
    if (!f.open(BUTTON_FILE, FILE_O_WRITE)) return false;
    bool ok = f.write((const uint8_t*)buttonMap.on, sizeof buttonMap.on) == sizeof buttonMap.on;
    f.close();
    return ok;
}

// ---------- Console hooks ----------

static void applyRate(int sps) {
    if (sps == 10) core.setRate(10, EMA_ALPHA_10SPS, STEADY_ALPHA_10SPS, MOVING_ALPHA_10SPS, VIBRATION_SAMPLES_10SPS);
    else           core.setRate(80, EMA_ALPHA_80SPS, STEADY_ALPHA_80SPS, MOVING_ALPHA_80SPS, VIBRATION_SAMPLES_80SPS);
}

static bool setSpeed(int sps) {
    bool ok = adc.setSpeed(sps);
    if (ok) applyRate(sps);
    return ok;
}
static int currentSpeed() { return adc.sps(); }
static int clientCount() { return Bluefruit.connected(); }

// ---------- Pairing ----------
// The weight and the tare command need an encrypted link with a bonded phone. A phone can only bond while the
// pairing window is open (hold the button, see Button below, or `pair` on USB); a bond made outside it is deleted and the
// phone dropped. A central that never encrypts is dropped after UNSECURED_DROP_MS, so a stranger can't hold the
// scale's only connection.

static const char* LAYOUT_FILE = "/crema_gatt";   // phones told about the current layout (see announceLayout)

static uint32_t pairWindowUntil = 0;
static bool pairWindowOpen() { return pairWindowUntil && (int32_t)(pairWindowUntil - millis()) > 0; }

static void openPairWindow() {
    pairWindowUntil = millis() + PAIR_WINDOW_MS;
    if (!pairWindowUntil) pairWindowUntil = 1;
    Serial.println("BLE: pairing window open for 60 s");
}

static void forgetAllPhones() {
    for (uint16_t h = 0; h < BLE_MAX_CONNECTION; h++) {
        BLEConnection* c = Bluefruit.Connection(h);
        if (c && c->connected()) c->disconnect();
    }
    Bluefruit.Periph.clearBonds();
    InternalFS.remove(LAYOUT_FILE);
    Serial.println("BLE: all paired phones forgotten");
}

static bool boardCommand(const char* cmd, const char* arg, Stream& io) {
    if (!strcmp(cmd, "button")) {
        if (*arg) {
            bool ok = true;
            if (!strcmp(arg, "reset")) buttonMap = crema::ButtonMap();
            else ok = buttonMap.set(arg);
            if (!ok) { io.println("usage: button press|double|hold none|off|tare|pair|mode, or button reset"); return true; }
            if (!saveButtonMap()) io.println("button: couldn't save, so this lasts until the scale switches off");
        }
        io.print("button:");
        for (int i = 0; i < crema::BUTTON_PRESS_COUNT; i++) {
            io.print(' '); io.print(crema::BUTTON_PRESSES[i]); io.print('='); io.print(crema::BUTTON_ACTIONS[(int)buttonMap.on[i]]);
        }
        io.println(" (while off, any press switches the scale on)");
        return true;
    }
    if (!strcmp(cmd, "pair"))   { openPairWindow(); return true; }
    if (!strcmp(cmd, "unpair")) { forgetAllPhones(); return true; }
    if (!strcmp(cmd, "battery")) {
        uint16_t mv = readBatteryMv();
        io.print("battery: now="); io.print(mv); io.print(" mV smoothed="); io.print(batteryMv);
        io.print(" mV pct=");
        if (batteryPct == crema::BATTERY_UNKNOWN) io.print("unknown"); else io.print(batteryPct);
        io.print(" usb="); io.print(usbPowered() ? 1 : 0);
        io.print(" idle="); io.print(powerPolicy.idleFor(millis()) / 1000); io.println(" s");
        return true;
    }
    return false;
}

static crema::ConsoleHooks hooks() {
    crema::ConsoleHooks h;
    h.board = "nrf52840+ads1232";
    static char version[12];
    snprintf(version, sizeof version, "%u.%u.%u", FW_MAJOR, FW_MINOR, FW_PATCH);
    h.version = version;
    h.saveFactor = saveFactor;
    h.setSpeed = PIN_ADC_SPEED >= 0 ? setSpeed : nullptr;
    h.speed = currentSpeed;
    h.clients = clientCount;
    h.command = boardCommand;
    h.extraHelp = "pair | unpair | battery | button [press|double|hold <action>]";
    return h;
}
static crema::ScaleConsole console(Serial, core, hooks());

// ---------- BLE ----------

static void onControlWrite(uint16_t, BLECharacteristic*, uint8_t* data, uint16_t len) {
    static uint32_t lastTare = 0;
    if (len >= 2 && data[0] == crema::CMD_MODE) {
        if (data[1] <= (uint8_t)crema::Output::Mean) core.requestOutput((crema::Output)data[1]);
        return;
    }
    if (len >= 5 && data[0] == crema::CMD_CALIBRATE) {
        uint32_t cg = crema::readU32LE(data + 1);
        if (cg < crema::CAL_MIN_CG || cg > crema::CAL_MAX_CG || core.busy()) return;
        calState = crema::CalState::Running;
        core.requestCalibrate(cg / 100.0f);
        publishInfo();
        return;
    }
    if (len < 1 || data[0] != crema::CMD_TARE) return;
    if (lastTare && millis() - lastTare < BLE_TARE_MIN_GAP_MS) return;   // rate limit
    lastTare = millis();
    core.requestTare();   // just sets a flag
}

// When each connection started; 0 = no connection on that handle.
static uint32_t connectedAt[BLE_MAX_CONNECTION] = {};

static void onConnect(uint16_t h) {
    if (h < BLE_MAX_CONNECTION) connectedAt[h] = millis() | 1;
    Serial.println("BLE: connected");
}

// ---------- Layout changes ----------
// iOS remembers a paired scale's services, so after an update that adds one it keeps using the old list. Send each
// paired phone one Service Changed indication per GATT_LAYOUT_REV, and once it confirms, hang up: the app
// reconnects by itself and discovers the current services. LAYOUT_FILE holds the revision, then the 6-byte
// identity address of every phone that has confirmed it.

static volatile bool layoutConfirmed[BLE_MAX_CONNECTION] = {};   // set from the BLE task
constexpr int LAYOUT_MAX_PHONES = 8;

static int loadLayoutPhones(uint8_t list[LAYOUT_MAX_PHONES][6]) {
    File f(InternalFS);
    if (!f.open(LAYOUT_FILE, FILE_O_READ)) return 0;
    int n = 0;
    if (f.read() == GATT_LAYOUT_REV)
        while (n < LAYOUT_MAX_PHONES && f.read(list[n], 6) == 6) n++;
    f.close();
    return n;
}

static bool layoutKnownBy(const uint8_t addr[6]) {
    uint8_t list[LAYOUT_MAX_PHONES][6];
    int n = loadLayoutPhones(list);
    for (int i = 0; i < n; i++)
        if (!memcmp(list[i], addr, 6)) return true;
    return false;
}

static void rememberLayoutPhone(const uint8_t addr[6]) {
    uint8_t list[LAYOUT_MAX_PHONES][6];
    int n = loadLayoutPhones(list);
    if (n == LAYOUT_MAX_PHONES) memmove(list[0], list[1], 6 * --n);   // forget the oldest
    memcpy(list[n++], addr, 6);
    InternalFS.remove(LAYOUT_FILE);
    File f(InternalFS);
    if (!f.open(LAYOUT_FILE, FILE_O_WRITE)) return;
    f.write(GATT_LAYOUT_REV);
    f.write(list[0], 6 * n);
    f.close();
}

static void announceLayout() {
    enum class Step : uint8_t { Idle, Settling, Sent, Finished };
    static Step step[BLE_MAX_CONNECTION] = {};
    static uint32_t since[BLE_MAX_CONNECTION] = {};
    static uint32_t lastTry = 0;
    static uint8_t addr[BLE_MAX_CONNECTION][6];
    if (millis() - lastTry < 250) return;
    lastTry = millis();

    for (uint16_t h = 0; h < BLE_MAX_CONNECTION; h++) {
        BLEConnection* c = Bluefruit.Connection(h);
        if (!c || !c->connected() || !c->secured()) { step[h] = Step::Idle; continue; }
        uint32_t waited = millis() - since[h];
        switch (step[h]) {
        case Step::Idle:
            layoutConfirmed[h] = false;
            since[h] = millis();
            step[h] = Step::Settling;
            break;
        case Step::Settling: {
            if (waited < LAYOUT_SETTLE_MS) break;
            bond_keys_t keys;
            if (!c->bonded() || !c->loadBondKey(&keys)) {   // still pairing: its keys aren't stored yet
                if (waited > LAYOUT_GIVE_UP_MS) step[h] = Step::Finished;
                break;
            }
            memcpy(addr[h], keys.peer_id.id_addr_info.addr, 6);
            if (layoutKnownBy(addr[h])) { step[h] = Step::Finished; break; }
            uint16_t first = 0;
            sd_ble_gatts_initial_user_handle_get(&first);
            uint32_t err = sd_ble_gatts_service_changed(h, first, infoChr.handles().cccd_handle);
            if (err == NRF_SUCCESS) {
                step[h] = Step::Sent;
            } else if (waited > LAYOUT_GIVE_UP_MS) {
                Serial.print("BLE: couldn't tell the phone its services changed (0x");
                Serial.print(err, HEX);
                Serial.println("); if the app shows an old version, forget the scale and pair again");
                step[h] = Step::Finished;
            }
            break;
        }
        case Step::Sent:
            if (!layoutConfirmed[h]) break;
            rememberLayoutPhone(addr[h]);
            Serial.println("BLE: phone told its services changed; reconnecting");
            step[h] = Step::Finished;
            c->disconnect();
            break;
        case Step::Finished:
            break;
        }
    }
}

// Refuse pairing before it completes when the window is closed: hang up as soon as the phone asks to pair, so it
// never stores keys the scale doesn't have. (Bluefruit has already answered the request; this runs after it.)
// A phone that's already paired doesn't ask: it just encrypts with its stored keys.
static void onBleEvent(ble_evt_t* evt) {
    if (evt->header.evt_id == BLE_GATTS_EVT_SC_CONFIRM) {
        uint16_t h = evt->evt.gatts_evt.conn_handle;
        if (h < BLE_MAX_CONNECTION) layoutConfirmed[h] = true;
    }
    if (evt->header.evt_id != BLE_GAP_EVT_SEC_PARAMS_REQUEST || pairWindowOpen()) return;
    Serial.println("BLE: pairing refused (window closed): open the pairing window first");
    sd_ble_gap_disconnect(evt->evt.gap_evt.conn_handle, BLE_HCI_REMOTE_USER_TERMINATED_CONNECTION);
}

// Backstop: if a bond completes outside the window anyway, delete it.
static void onPairComplete(uint16_t h, uint8_t status) {
    BLEConnection* c = Bluefruit.Connection(h);
    if (!c || status != BLE_GAP_SEC_STATUS_SUCCESS) return;
    if (!pairWindowOpen()) {
        Serial.println("BLE: pairing refused (window closed): open the pairing window first");
        c->removeBondKey();
        c->disconnect();
        return;
    }
    pairWindowUntil = 0;   // one phone per window
    Serial.println("BLE: phone paired");
}

// Drop any central that hasn't encrypted the link with a known pairing in time.
static void dropUnsecured() {
    for (uint16_t h = 0; h < BLE_MAX_CONNECTION; h++) {
        if (!connectedAt[h]) continue;
        BLEConnection* c = Bluefruit.Connection(h);
        if (!c || !c->connected()) { connectedAt[h] = 0; continue; }
        if (c->secured()) continue;
        uint32_t limit = pairWindowOpen() ? PAIR_WINDOW_MS : UNSECURED_DROP_MS;
        if (millis() - connectedAt[h] > limit) {
            Serial.println("BLE: dropping a phone that isn't paired");
            connectedAt[h] = 0;
            c->disconnect();
        }
    }
}
static void onDisconnect(uint16_t h, uint8_t reason) {
    if (h < BLE_MAX_CONNECTION) connectedAt[h] = 0;
    Serial.print("BLE: disconnected (0x");
    Serial.print(reason, HEX);
    Serial.println("), advertising");
}

static void setupBLE() {
    Bluefruit.autoConnLed(false);          // the Feather's LED pins aren't wired on a Pro Micro
    Bluefruit.begin();
    Bluefruit.setTxPower(BLE_TX_DBM);
    Bluefruit.setName(CREMA_ADV_NAME);
    Bluefruit.Periph.setConnInterval(12, 24);   // 15–30 ms keeps 20 Hz notifications smooth
    Bluefruit.Periph.setConnectCallback(onConnect);
    Bluefruit.Periph.setDisconnectCallback(onDisconnect);
    Bluefruit.Security.setIOCaps(false, false, false);   // no screen or keypad: "Just Works" (LE Secure Connections)
    Bluefruit.Security.setMITM(false);
    Bluefruit.Security.setPairCompleteCallback(onPairComplete);
    Bluefruit.setEventCallback(onBleEvent);

    cremaService.begin();

    weightChr.setProperties(CHR_PROPS_READ | CHR_PROPS_NOTIFY);
    weightChr.setPermission(SECMODE_ENC_NO_MITM, SECMODE_NO_ACCESS);   // its notify switch follows the read rule
    weightChr.setFixedLen(crema::WEIGHT_PAYLOAD_LEN);
    weightChr.begin();

    controlChr.setProperties(CHR_PROPS_WRITE | CHR_PROPS_WRITE_WO_RESP);
    controlChr.setPermission(SECMODE_NO_ACCESS, SECMODE_ENC_NO_MITM);
    controlChr.setMaxLen(crema::CONTROL_MAX_LEN);
    controlChr.setWriteCallback(onControlWrite);
    controlChr.begin();

    infoChr.setProperties(CHR_PROPS_READ | CHR_PROPS_NOTIFY);
    infoChr.setPermission(SECMODE_ENC_NO_MITM, SECMODE_NO_ACCESS);
    infoChr.setFixedLen(crema::INFO_PAYLOAD_LEN);
    infoChr.begin();

    // flags (3) + 128-bit service UUID (18) + "Crema" (7) = 28 of 31 bytes.
    Bluefruit.Advertising.addFlags(BLE_GAP_ADV_FLAGS_LE_ONLY_GENERAL_DISC_MODE);
    Bluefruit.Advertising.addService(cremaService);
    Bluefruit.Advertising.addName();
    Bluefruit.Advertising.restartOnDisconnect(true);
    Bluefruit.Advertising.setInterval(32, 244);   // 20 ms fast, 152.5 ms slow (0.625 ms units)
    Bluefruit.Advertising.setFastTimeout(30);
    Bluefruit.Advertising.start(0);               // advertise forever
}

static void publish(float grams, bool stable) {
    uint8_t buf[crema::WEIGHT_PAYLOAD_LEN];
    crema::encodeWeight(grams, stable, buf, (uint8_t)core.output());
    weightChr.write(buf, sizeof buf);             // value for reads
    if (weightChr.notifyEnabled()) weightChr.notify(buf, sizeof buf);
}

// ---------- Button ----------
// While the scale is off, any press switches it on (wakeOnLow, below). While it is on, a press, a double press and a
// 2 s hold each do what the user chose with `button`; as shipped only the hold does something: it switches off.
// Held for 10 s the button always opens the pairing window, on or off, whatever the settings. If the 2 s hold switched
// the scale off on the way, it starts again at 10 s with the window open (see switchOff).

static crema::ButtonReader button;

static void switchOff(crema::PowerOff why);

static bool canDo(crema::ButtonAction a) {
    return a != crema::ButtonAction::None && !(a == crema::ButtonAction::Off && usbPowered());
}

static void doAction(crema::ButtonAction a) {
    if (!canDo(a)) return;
    switch (a) {
    case crema::ButtonAction::Off:  switchOff(crema::PowerOff::Button); break;
    case crema::ButtonAction::Tare: core.requestTare(); break;
    case crema::ButtonAction::Pair: openPairWindow(); break;
    case crema::ButtonAction::Mode: core.requestOutput((crema::Output)(((uint8_t)core.output() + 1) % 3)); break;
    case crema::ButtonAction::None: break;
    }
}

static void handleButton() {
    switch (button.update(millis(), !nrfpin::read(PIN_BUTTON), canDo(buttonMap.twice()), canDo(buttonMap.hold()))) {
    case crema::ButtonEvent::Press:  doAction(buttonMap.press()); break;
    case crema::ButtonEvent::Double: doAction(buttonMap.twice()); break;
    case crema::ButtonEvent::Hold:   doAction(buttonMap.hold()); break;
    case crema::ButtonEvent::Pair:   openPairWindow(); break;
    case crema::ButtonEvent::None:   break;
    }
}

// LED: a short flash on a press, to show the scale is on; lit while taring; slow blink while pairing is open.
static void updateLed() {
    uint32_t t = millis(), held = button.heldFor(t);
    bool on;
    if (pairWindowOpen()) on = (t / 400) % 2;
    else                  on = core.busy() || (held && held < BTN_FLASH_MS);
    nrfpin::write(PIN_LED, on);
}

// ---------- Switching off ----------
// On battery the scale switches off when the button asks (see Button), after 5 minutes without use (30 with a phone
// connected), or when the cell is empty. System OFF: the chip draws microamps and the load cell and ADC have no power. The button, or
// plugging in USB, restarts it. It zeroes itself once on the way up, because the reading means nothing before that.

constexpr uint8_t RESTART_TO_PAIR = 0x50;   // left in GPREGRET2, which survives a restart: open the pairing window

static void switchOff(crema::PowerOff why) {
    bool held = button.down();
    uint32_t downAt = millis() - button.heldFor(millis());
    Serial.println(why == crema::PowerOff::LowBattery ? "Battery empty: switching off" : why == crema::PowerOff::Button ? "Button: switching off" : "Idle: switching off");
    Bluefruit.Advertising.restartOnDisconnect(false);
    Bluefruit.Advertising.stop();
    for (uint16_t h = 0; h < BLE_MAX_CONNECTION; h++) {
        BLEConnection* c = Bluefruit.Connection(h);
        if (c && c->connected()) c->disconnect();
    }
    for (int i = 0; i < (why == crema::PowerOff::LowBattery ? 10 : 2); i++) {   // 5 blinks: empty. 1 blink: idle or button
        nrfpin::write(PIN_LED, i % 2 == 0);
        delay(150);
    }
    adc.powerDown();
    // Every line to the ADS1232 low before its supply goes, so none of them feeds it.
    static const int8_t kLow[] = {PIN_ADC_SPEED, PIN_ADC_GAIN0, PIN_ADC_GAIN1, PIN_ADC_A0, PIN_ADC_TEMP, PIN_ADC_CLKIN, PIN_LED};
    for (int8_t p : kLow) nrfpin::write(p, false);
    nrfpin::write(PIN_VCC_CTRL, VCC_CTRL_ACTIVE_LOW);
    nrfpin::release(PIN_ADC_DOUT);
    // A button that is still down would switch the scale straight back on: wait until it has been up for 50 ms.
    // Held on to 10 s, it starts the scale again to pair.
    for (uint32_t up = millis(); millis() - up < 50; delay(5)) {
        bool down = !nrfpin::read(PIN_BUTTON);
        if (down) up = millis();
        if (down && held && millis() - downAt >= button.config().pairMs) {
            sd_power_gpregret_clr(1, 0xFF);
            sd_power_gpregret_set(1, RESTART_TO_PAIR);
            NVIC_SystemReset();
        }
        if ((down && !held) || usbPowered()) NVIC_SystemReset();   // pressed or plugged in just now: start, as it would from off
    }
    nrfpin::wakeOnLow(PIN_BUTTON);
    delay(5);
    sd_power_system_off();
    NVIC_SystemReset();   // only reached if the call was refused
}

static void updatePower() {
    bool inUse = button.down() || core.busy() || pairWindowOpen();
    crema::PowerOff off = powerPolicy.update(millis(), usbPowered(), Bluefruit.connected() > 0, inUse, core.weight(), batteryMv);
    if (off != crema::PowerOff::No) switchOff(off);
}

// ---------- Main ----------

void setup() {
    bool pairNow = NRF_POWER->GPREGRET2 == RESTART_TO_PAIR;   // read before Bluetooth starts: after that the register is its own
    NRF_POWER->GPREGRET2 = 0;
    Serial.begin(115200);                         // USB CDC; doesn't wait for a host

    nrfpin::output(PIN_LED);
    nrfpin::write(PIN_LED, true);
    nrfpin::input(PIN_BUTTON, true);
    // TEMP and CLKIN low before the ADS1232 is powered, so it starts on its internal oscillator.
    nrfpin::output(PIN_ADC_TEMP);
    nrfpin::write(PIN_ADC_TEMP, false);
    nrfpin::output(PIN_ADC_CLKIN);
    nrfpin::write(PIN_ADC_CLKIN, false);
    nrfpin::output(PIN_VCC_CTRL);
    nrfpin::write(PIN_VCC_CTRL, !VCC_CTRL_ACTIVE_LOW);   // turn the VCC pin (ADS1232 supply) on
    delay(50);

    InternalFS.begin();
    core.setFactor(loadFactor(scaleConfig().defaultFactor));
    loadButtonMap();

    bool adcOk = adc.begin(ADC_GAIN, ADC_DEFAULT_SPS);
    applyRate(adc.sps());

    setupBLE();
    updateBattery(true);
    publishInfo();
    core.requestTare();
    if (pairNow) openPairWindow();
    nrfpin::write(PIN_LED, false);

    Serial.print("Crema Scale (nRF52840 + ADS1232) ready. factor=");
    Serial.print(core.factor(), 3);
    Serial.print(" sps=");
    Serial.println(adc.sps());
    if (!adcOk) Serial.println("ADS1232 not responding: check VCC, PDWN and DOUT wiring (BREADBOARD.md)");
    console.printHelp();
}

void loop() {
    console.poll();
    handleButton();

    static uint32_t lastData = millis();
    static bool warned = false;
    if (adc.ready()) {
        lastData = millis();
        warned = false;
        int32_t raw = adc.read();
        crema::ScaleCore::Event e = core.onRaw(raw);
        console.report(e);   // prints, and saves the factor on Calibrated
        if (e == crema::ScaleCore::Event::Calibrated || e == crema::ScaleCore::Event::CalFailed) {
            calState = e == crema::ScaleCore::Event::Calibrated ? crema::CalState::Done : crema::CalState::Failed;
            publishInfo();
        }
        console.sample(millis(), raw);
    } else if (!warned && millis() - lastData > ADC_TIMEOUT_MS) {
        warned = true;
        Serial.println("ADS1232: no data for 1.5 s - check power and wiring");
    }

    static uint32_t lastNotify = 0;
    if (millis() - lastNotify >= NOTIFY_INTERVAL_MS) {
        lastNotify = millis();
        core.tick();
        publish(core.weight(), core.stable());
    }

    updateBattery();
    dropUnsecured();
    announceLayout();
    updatePower();
    updateLed();
    console.tick(millis());
    delay(1);   // let the FreeRTOS idle task run (the ADC delivers at most one word per 12.5 ms)
}
