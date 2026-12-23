#!/usr/bin/env python3
"""Crema carrier board, rev C. Writes the KiCad project: schematic, board, and the two module footprints.

Run with KiCad's Python (see README.md). x and y are the enclosure's coordinates in mm (Hardware cad/build.py).
"""
import json, pathlib
HERE = pathlib.Path(__file__).resolve().parent
import sys; sys.path.insert(0, str(HERE))
import kigen as k
NAME, REV = "crema-carrier", "C"

# ---- modules: pin 1 of each row is the end away from the USB-C (MCU) or the crystal end (ADC); chip side up
MCU_A = ["D9", "D8", "D7", "D6", "D5", "D4", "D3", "D2", "GND", "GND", "D0", "D1", "B-"]
MCU_B = ["P0.09", "P0.10", "P1.11", "P1.13", "P1.15", "P0.02", "P0.29", "P0.31", "VCC", "RST", "GND", "RAW", "B+"]
ADC_A = ["+5V", "GND", "REFP", "SCLK", "DOUT", "PDMN", "SPEED", "GAIN1", "GAIN0"]
ADC_B = ["3.3V", "GND", "TEMP", "A0", "CLKIN", "AINN1", "AINP1", "AINN2", "AINP2"]

def module_symbol(n, a, b, desc):
    N = len(a); h = (N + 1) * 1.27; t = f'(symbol "{n}" (exclude_from_sim no) (in_bom yes) (on_board yes) (property "Reference" "U" (at 0 {h + 2:g} 0) (effects (font (size 1.27 1.27)))) (property "Value" "{n}" (at 0 {-h - 2:g} 0) (effects (font (size 1.27 1.27)))) (property "Footprint" "crema:{n}" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes))) (property "Datasheet" "~" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes))) (property "Description" "{desc}" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))\n(symbol "{n}_0_1" (rectangle (start -12.7 {h:g}) (end 12.7 {-h:g}) (stroke (width 0.254) (type default)) (fill (type background))))\n(symbol "{n}_1_1"'
    for s, row in ((-1, a), (1, b)):
        for i, pn in enumerate(row):
            t += f'\n(pin passive line (at {s * 15.24:g} {(N - 1) * 1.27 - i * 2.54:g} {0 if s < 0 else 180}) (length 2.54) (name "{pn}" (effects (font (size 1.27 1.27)))) (number "{i + 1 + (N if s > 0 else 0)}" (effects (font (size 1.27 1.27)))))'
    return t + "))"

def module_footprint(n, count, L, W, first, extra, pad=(1.6, 1.0)):
    """Origin at the module's centre; pin 1 at +x, row A at +y on the sheet (toward the load cell)."""
    P = []
    for r, y in ((0, 7.62), (1, -7.62)):
        for i in range(count):
            P.append(f'(pad "{i + 1 + r * count}" thru_hole {"rect" if i == 0 and r == 0 else "circle"} (at {L / 2 - first - 2.54 * i:g} {y}) (size {pad[0]} {pad[0]}) (drill {pad[1]}) (layers "*.Cu" "*.Mask"))')
    def rect(x0, y0, x1, y1, lay, w): return f'(fp_rect (start {x0:g} {y0:g}) (end {x1:g} {y1:g}) (stroke (width {w}) (type solid)) (fill no) (layer "{lay}"))'
    return (f'(footprint "{n}" (version 20241229) (generator "crema") (layer "F.Cu") (attr through_hole)\n(property "Reference" "U" (at 0 -1.5 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))\n(property "Value" "{n}" (at 0 1.5 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))\n'
            + rect(-L / 2, -W / 2, L / 2, W / 2, "F.Fab", 0.1) + rect(-L / 2 - 0.1, -W / 2 - 0.1, L / 2 + 0.1, W / 2 + 0.1, "F.CrtYd", 0.05) + extra + "\n".join(P) + ")\n")

def line(x0, y0, x1, y1): return f'(fp_line (start {x0:g} {y0:g}) (end {x1:g} {y1:g}) (stroke (width 0.15) (type solid)) (layer "F.SilkS"))'

def write_libs():
    (HERE / "crema.pretty").mkdir(exist_ok=True)
    (HERE / "crema.kicad_sym").write_text('(kicad_symbol_lib (version 20241209) (generator "crema") (generator_version "9.0")\n' + module_symbol("ProMicro_nRF52840", MCU_A, MCU_B, "SuperMini nRF52840 / nice!nano v2 compatible module, 13 pins a side") + "\n" + module_symbol("CJMCU-1232", ADC_A, ADC_B, "ADS1232 load cell ADC module") + ")\n")
    # long sides carry pads, so only the short ends are drawn on the silkscreen
    (HERE / "crema.pretty/ProMicro_nRF52840.kicad_mod").write_text(module_footprint("ProMicro_nRF52840", 13, 33, 18, 1.5, line(16.5, -9, 16.5, 9) + line(-15.9, -6, -15.9, 6)))
    (HERE / "crema.pretty/CJMCU-1232.kicad_mod").write_text(module_footprint("CJMCU-1232", 9, 23.5, 18.5, 1.59, line(11.75, -9.25, 11.75, 9.25) + line(-11.75, -9.25, -11.75, 9.25)))

# ---- nets: matches the firmware's CREMA_STACKED 0 pin map (Firmware/src/nrf52/config.h)
def rows(a, b, nets): return {str(i + 1): nets.get((r, n)) for i, (r, n) in enumerate([("A", n) for n in a] + [("B", n) for n in b])}
def names(a, b): return {str(i + 1): n for i, n in enumerate(a + b)}
G, V = "GND", "+3V3"
mcu = rows(MCU_A, MCU_B, {("A", "D9"): "TARE", ("A", "D5"): "ADC_SPEED", ("A", "D4"): "ADC_PDWN", ("A", "D3"): "ADC_SCLK", ("A", "D2"): "ADC_DOUT", ("A", "GND"): G, ("A", "B-"): G, ("B", "GND"): G, ("B", "VCC"): V, ("B", "B+"): "BAT+"})
adc = rows(ADC_A, ADC_B, {("A", "+5V"): V, ("A", "GND"): G, ("A", "REFP"): V, ("A", "SCLK"): "ADC_SCLK", ("A", "DOUT"): "ADC_DOUT", ("A", "PDMN"): "ADC_PDWN", ("A", "SPEED"): "ADC_SPEED", ("A", "GAIN1"): V, ("A", "GAIN0"): V,
    ("B", "3.3V"): V, ("B", "GND"): G, ("B", "TEMP"): G, ("B", "A0"): G, ("B", "CLKIN"): G, ("B", "AINN1"): "CELL_S-", ("B", "AINP1"): "CELL_S+", ("B", "AINN2"): G, ("B", "AINP2"): G})
PH = "Connector_JST:JST_PH_S%dB-PH-K_1x%02d_P2.00mm_Horizontal"
PARTS = [
 dict(ref="U1", sym="crema:ProMicro_nRF52840", val="ProMicro_nRF52840", fp="crema:ProMicro_nRF52840", nets=mcu, at=(80, 80), pinnames=names(MCU_A, MCU_B), desc="SuperMini nRF52840 / nice!nano v2 compatible module"),
 dict(ref="U2", sym="crema:CJMCU-1232", val="CJMCU-1232", fp="crema:CJMCU-1232", nets=adc, at=(170, 80), pinnames=names(ADC_A, ADC_B), desc="ADS1232 load cell ADC module"),
 dict(ref="J1", sym="Connector_Generic:Conn_01x04", val="Load cell", fp=PH % (4, 4), nets={"1": V, "2": "CELL_S+", "3": "CELL_S-", "4": G}, at=(240, 60), desc="JST PH 4-pin, side entry"),
 # + on circuit 1, minus on 2: the same way round as Adafruit's and SparkFun's boards and packs
 dict(ref="J2", sym="Connector_Generic:Conn_01x02", val="LiPo 1S", fp=PH % (2, 2), nets={"1": "BAT_IN", "2": G}, at=(240, 90), desc="JST PH 2-pin, side entry. Optional", dnp=False),
 # gate at ground: Q1 only conducts when the plug's + is positive, so a reversed cell is blocked
 dict(ref="Q1", sym="Transistor_FET:AO3401A", val="AO3401A", fp="Package_TO_SOT_SMD:SOT-23", nets={"1": G, "2": "BAT+", "3": "BAT_IN"}, at=(285, 90), desc="P-channel MOSFET, SOT-23. Reversed battery protection"),
 dict(ref="J3", sym="Connector_Generic:Conn_01x02", val="Tare", fp=PH % (2, 2), nets={"1": "TARE_SW", "2": G}, at=(240, 115), desc="JST PH 2-pin, side entry"),
 # J2 and J3 take the same plug: R1 limits the current into the pin if a battery ends up in the button's plug
 dict(ref="R1", sym="Device:R", val="1k", fp="Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", nets={"1": "TARE_SW", "2": "TARE"}, at=(285, 115), desc="1/4 W axial"),
 dict(ref="C1", sym="Device:C", val="10uF", fp="Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P2.50mm", nets={"1": V, "2": G}, at=(80, 135), desc="Ceramic, 10 V or more, 2.5 mm pitch"),
 dict(ref="C2", sym="Device:C", val="100nF", fp="Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P2.50mm", nets={"1": V, "2": G}, at=(110, 135), desc="Ceramic, 2.5 mm pitch"),
 dict(ref="H1", sym="Mechanical:MountingHole", val="M3", fp="MountingHole:MountingHole_3.2mm_M3", nets={}, at=(150, 135), nobom=True),
 dict(ref="H2", sym="Mechanical:MountingHole", val="M3 nylon", fp="MountingHole:MountingHole_3.2mm_M3", nets={}, at=(170, 135), nobom=True),
]
BYREF = {p["ref"]: p for p in PARTS}

def board():
    B = k.Board(HERE / f"{NAME}.kicad_pcb", HERE)
    def P(r, *a): return B.place(BYREF[r], NAME, *a)
    P("U1", -25.5, 23); P("U2", 12.75, 23)
    # All three plugs sit at the end away from the antenna and open toward the side wall, so no wire rises toward the platter.
    # The battery's is nearest to the battery; the two 2-pin plugs are kept apart. J3 ends below the corner post (y 33.5)
    P("J2", 26.6, 11.5, 90); P("J1", 26.6, 18.45, 90); P("J3", 26.6, 29.4, 90); P("Q1", -21.5, 37.4, 180); P("R1", 10.6, 38, 180)
    P("C1", 14.5, 37); P("C2", 21.5, 37); P("H1", -37, 10); P("H2", -2.96, 23)
    # USB end; ear on tray boss A clears the cell pedestal; the notch clears a stop post; the tab carries J2
    out = [(-42.1, 33.4), (-33.2, 33.4), (-33.2, 41.5), (33.4, 41.5), (33.4, 9.1), (22.4, 9.1), (22.4, 11), (-32.2, 11), (-32.2, 6.6), (-42.1, 6.6)]
    B.outline(out, 1.0)
    pad = B.pad; m = lambda r, n: pad("U1", (MCU_A.index(n) if r == "A" else 13 + MCU_B.index(n)) + 1); a = lambda r, n: pad("U2", (ADC_A.index(n) if r == "A" else 9 + ADC_B.index(n)) + 1)
    def lane(net, p, y, q): B.track(net, [p, (p[0], y + 0.4), (p[0] + 0.4, y), (q[0] - 0.4, y), (q[0], y + 0.4), q])
    lane("ADC_SPEED", m("A", "D5"), 14.0, a("A", "SPEED")); lane("ADC_PDWN", m("A", "D4"), 13.5, a("A", "PDMN")); lane("ADC_SCLK", m("A", "D3"), 13.0, a("A", "SCLK"))
    p, q = m("A", "D2"), a("A", "DOUT"); B.track("ADC_DOUT", [p, (p[0], 12.7), (p[0] + 0.4, 12.3), (q[0], 12.3)]); B.via("ADC_DOUT", q[0], 12.3); B.track("ADC_DOUT", [(q[0], 12.3), q], layer="B.Cu")
    ex = 32.7   # button: along the front edge and up the far end
    p, q = m("A", "D9"), pad("R1", 2); B.track("TARE", [p, (p[0], 12.05), (p[0] + 0.4, 11.65), (23, 11.65), (24.6, 10.05), (ex - 0.4, 10.05), (ex, 10.45), (ex, 39), (ex - 0.4, 39.4), (q[0] + 0.4, 39.4), (q[0], 39), q], layer="B.Cu")
    p, q = pad("R1", 1), pad("J3", 1); B.track("TARE_SW", [p, (p[0], 38.5), (p[0] + 0.4, 38.9), (28.8, 38.9), (29.4, 38.3), (29.4, q[1] + 0.6), (28.8, q[1]), q])
    # supply: along the back edge, down past the ADC, then under it to the reference and gain pins
    p = m("B", "VCC"); y = 33.6; q = a("B", "3.3V"); B.track(V, [p, (p[0], y - 0.5), (p[0] + 0.5, y), (23.8, y), (24.6, y - 0.8), (24.6, 18.45), (24.15, 18), (a("A", "GAIN0")[0], 18)], 0.8)
    B.track(V, [q, (q[0], y)], 0.8)
    for n in ("+5V", "REFP", "GAIN1", "GAIN0"): c = a("A", n); B.track(V, [c, (c[0], 18)], 0.8 if n == "+5V" else 0.4)
    for r in ("C1", "C2"): c = pad(r, 1); B.track(V, [c, (c[0], y)], 0.6)
    c = pad("J1", 1); B.track(V, [(24.6, c[1]), c], 0.6)
    # the cell's two signals: straight across under the ADC module, with ground poured round them
    for n, i, pn in (("CELL_S+", 2, "AINP1"), ("CELL_S-", 3, "AINN1")):
        c = pad("J1", i); q = a("B", pn); B.track(n, [c, (q[0] + 0.5, c[1]), (q[0], c[1] + 0.5), q], layer="B.Cu")
    # battery: J2, up the far end and along the back edge to Q1, then the module's B+
    c, d, t = pad("J2", 1), pad("Q1", 3), pad("Q1", 2); q = m("B", "B+"); vx, by, bx = -18.9, 40.7, 31.55
    B.track("BAT_IN", [c, (bx - 0.5, c[1]), (bx, c[1] + 0.5), (bx, by - 0.6), (bx - 0.6, by), (d[0] + 0.6, by), (d[0], by - 0.6), d], 0.8)
    B.track("BAT+", [t, (vx, t[1])], 0.8); B.via("BAT+", vx, t[1], 0.8, 0.4)
    B.track("BAT+", [q, (q[0], 32.2), (q[0] + 0.5, 32.7), (vx - 0.5, 32.7), (vx, 33.2), (vx, t[1])], 0.8, "B.Cu")
    B.keepout("Antenna", [(-14.2, 14.7), (0.4, 14.7), (0.4, 32.8), (-14.2, 32.8)], ["F.Cu", "B.Cu"], tracks=False)   # no copper area; one slow button trace leaves the module here
    ins = [(-41.7, 33.0), (-32.8, 33.0), (-32.8, 41.1), (33, 41.1), (33, 9.5), (22.8, 9.5), (22.8, 11.4), (-32.6, 11.4), (-32.6, 7.0), (-41.7, 7.0)]
    B.zone(G, ins, ["F.Cu", "B.Cu"])
    for x, yy in ((-25, 36), (-10, 36), (-2, 36), (-17, 35), (3.5, 35.5), (-39, 24), (-28, 22), (-20, 22), (3, 28), (4, 21), (18, 19.3), (18, 28), (22.5, 28), (-3, 39), (12, 19.3), (26.2, 36.6)): B.via(G, x, yy)
    T = B.text
    # the modules and plugs hide the front near the pads, so the pads are marked on the back too
    for i, t in enumerate("RGWB"): T(t, 23.3, 18.45 + 2 * i, 0.8); T(t, 28.4, 18.45 + 2 * i, 0.9, "B.SilkS")
    T("LiPo +", 22.4, 12.3, 0.9); T("BUTTON", 29.6, 34.5, 0.8)
    T("+", 28.4, 11.5, 1.0, "B.SilkS"); T("-", 28.4, 13.5, 1.0, "B.SilkS"); T("LiPo", 28.6, 15.2, 0.8, "B.SilkS"); T("button", 29.4, 30.4, 0.8, "B.SilkS")
    T("LiPo 1S: check", -9, 37.6, 0.9); T("+ and - first!", -9, 36.2, 0.9)
    T("USB-C", -40.2, 23, 1.0, rot=90); T("crema tara / ondatum", -9, 39.2, 1.0)
    T("ANTENNA", -4, 29, 0.8); T("keep clear", -4, 27.6, 0.8); T("crystal end", 21.6, 23, 0.8, rot=90)
    B.art(json.loads((HERE.parent / "cad/logo.json").read_text())["strokes"], -26.2, 26.5, 0.31, "B.SilkS"); T("carrier board rev C", -26.6, 21, 1.0, "B.SilkS"); T("CERN-OHL-S-2.0", -26.6, 19.2, 1.0, "B.SilkS")
    for r in ("H1", "H2"): B.fp[r].Reference().SetVisible(False)
    for r, x, yy in (("J1", 23.3, 26.6), ("J2", 24, 10.4), ("J3", 26.2, 34.5), ("Q1", -23.3, 35.2), ("C1", 15.75, 34.8), ("C2", 22.75, 34.8), ("R1", 6.8, 36)): f = B.fp[r].Reference(); f.SetPosition(B.pt(x, yy)); f.SetTextSize(k.VECTOR2I(k.FromMM(.8), k.FromMM(.8))); f.SetTextAngleDegrees(0)
    for f in B.fp.values(): f.Value().SetVisible(False)
    B.save()

if __name__ == "__main__":
    write_libs(); k.lib_tables(HERE, "crema", PARTS)
    k.schematic(HERE / f"{NAME}.kicad_sch", NAME, PARTS, k.Symbols(HERE), "Crema carrier board", REV, ["Pro Micro nRF52840 + CJMCU-1232 side by side", "Firmware: build with CREMA_STACKED=0", "CERN-OHL-S-2.0"], "A3", [(G, 200, 135), (V, 215, 135)])
    pro = HERE / f"{NAME}.kicad_pro"
    pro.write_text(json.dumps({"meta": {"filename": pro.name, "version": 3}, "board": {"design_settings": {"rules": {"min_clearance": 0.15, "min_track_width": 0.2, "min_copper_edge_clearance": 0.3, "min_via_diameter": 0.6, "min_through_hole_diameter": 0.3, "min_hole_clearance": 0.25}}},
        "net_settings": {"classes": [{"name": "Default", "clearance": 0.2, "track_width": 0.25, "via_diameter": 0.6, "via_drill": 0.3}]}}, indent=1) + "\n")
    board()
