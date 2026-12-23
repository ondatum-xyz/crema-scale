#!/usr/bin/env python3
"""Checks the finished board file against the firmware's pin map and the wiring guide. Plain Python 3."""
import pathlib, re, sys
H = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(H)); cfg = next(p for p in (H / "../../../Firmware/src/nrf52/config.h", H / "../../Firmware/src/nrf52/config.h") if p.exists()).read_text()
def parse(t):
    st = [[]]
    for x in re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+', t):
        if x == "(": st.append([])
        elif x == ")": l = st.pop(); st[-1].append(l)
        else: st[-1].append(x.strip('"'))
    return st[0][0]
def kids(x, k): return [i for i in x if isinstance(i, list) and i and i[0] == k]
pads = {}
for f in kids(parse((H / "crema-carrier.kicad_pcb").read_text()), "footprint"):
    ref = next(p[2] for p in kids(f, "property") if p[1] == "Reference")
    for p in kids(f, "pad"):
        if kids(p, "net"): pads[ref, p[1]] = kids(p, "net")[0][-1]
# module pad number of each nRF GPIO (SuperMini nRF52840 / nice!nano v2) and each CJMCU-1232 pin
GPIO = {"P1(6)": 1, "P1(4)": 2, "P0(11)": 3, "P1(0)": 4, "P0(24)": 5, "P0(22)": 6, "P0(20)": 7, "P0(17)": 8, "P0(8)": 11, "P0(6)": 12}
ADC = {n: i + 1 for i, n in enumerate("+5V GND REFP SCLK DOUT PDMN SPEED GAIN1 GAIN0 3.3V GND2 TEMP A0 CLKIN AINN1 AINP1 AINN2 AINP2".split())}
side = cfg.split("#if CREMA_STACKED")[1].split("#else")[1].split("#endif")[0]
pin = dict(re.findall(r"constexpr int8_t (PIN_\w+)\s*=\s*(P\d\(\d+\)|-1)", side))
bad = 0
def row(n, want, got):
    global bad; ok = want == got; bad += not ok; print("PASS" if ok else "FAIL", "|", n, "|", want, "|", got)
print("result | check | expected | measured")
for c, a in (("DOUT", "DOUT"), ("SCLK", "SCLK"), ("PDWN", "PDMN"), ("SPEED", "SPEED")):
    row(f"{c}: firmware {pin['PIN_ADC_' + c]} reaches ADC {a}", pads["U2", str(ADC[a])], pads["U1", str(GPIO[pin["PIN_ADC_" + c]])])
row("Tare button through R1 to the firmware's pin", [pads["J3", "1"], pads["U1", str(GPIO[pin["PIN_TARE_BTN"]])]], [pads["R1", "1"], pads["R1", "2"]])
row("Firmware gain with GAIN0 and GAIN1 high", "x128", re.search(r"ADC_GAIN = ADS1232::Gain::(\w+)", side)[1])
for a, n in (("GAIN0", "+3V3"), ("GAIN1", "+3V3"), ("REFP", "+3V3"), ("+5V", "+3V3"), ("3.3V", "+3V3"), ("A0", "GND"), ("TEMP", "GND"), ("CLKIN", "GND"), ("GND", "GND"), ("GND2", "GND")): row(f"ADC {a}", n, pads["U2", str(ADC[a])])
for c in ("GAIN0", "GAIN1", "A0"):   # tied on the board, so the firmware's pin must not reach anything
    row(f"MCU pin the firmware drives for {c} is unconnected", True, pads["U1", str(GPIO[pin["PIN_ADC_" + c]])].startswith("unconnected"))
row("Load cell plug E+ S+ S- E-", ["+3V3", pads["U2", str(ADC["AINP1"])], pads["U2", str(ADC["AINN1"])], "GND"], [pads["J1", str(i)] for i in (1, 2, 3, 4)])
row("Battery plug: + on circuit 1, - on 2, as on Adafruit and SparkFun boards", ("BAT_IN", "GND"), (pads["J2", "1"].split("/")[-1], pads["J2", "2"].split("/")[-1]))
row("Battery plug + reaches only Q1's drain", ["J2.1", "Q1.3"], sorted(f"{r}.{n}" for (r, n), v in pads.items() if v == pads["J2", "1"]))
row("Q1 gate to ground, source to the module's B+", ["GND", pads["U1", "26"]], [pads["Q1", "1"], pads["Q1", "2"]])
row("Battery plug - to the module's B-", pads["U1", "13"], pads["J2", "2"])
row("Battery + is not on the 3.3 V net", True, "+3V3" not in (pads["J2", "1"], pads["Q1", "2"]))
print(f"\n{bad} failed"); sys.exit(bool(bad))
