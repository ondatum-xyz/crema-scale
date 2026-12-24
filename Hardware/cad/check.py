#!/usr/bin/env python3
"""Acceptance checks for crema-open.sc: expected vs measured, then rebuilds with other parameters.

    python3 check.py [design.sc]        # needs solidcraft-cli on PATH; exits 1 if a check fails

Works on both builds: crema-open.sc (stacked boards on a tray) and crema-carrier.sc (carrier board).
"""
import json, math, pathlib, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
HERE = pathlib.Path(__file__).parent
from build import FINISHES
SC = sys.argv[1] if len(sys.argv) > 1 else str(HERE / "crema-open.sc")
bad = 0
PCB = "carrier" in pathlib.Path(SC).name; T = "UsbFace" if PCB else "Tray"   # what holds the USB opening
TOP = "REF_ADC_Parts" if PCB else "REF_PinsN"                                 # the tallest electronics

def run(cmds, params=()):
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f: json.dump({"commands": cmds}, f)
    a = ["solidcraft-cli", "run", f.name, "--in", SC, "--results"]
    for p in params: a += ["--param", p]
    r = subprocess.run(a, capture_output=True, text=True); pathlib.Path(f.name).unlink()
    if r.returncode: return None, (r.stderr or r.stdout)[-400:]
    j = json.loads(r.stdout); j = j["results"] if isinstance(j, dict) else j
    return [x.get("result", x) for x in j], ""

def row(name, want, got, ok):
    global bad; bad += not ok
    print(f"{'PASS' if ok else 'FAIL'} | {name} | {want} | {got}")

def near(name, want, got, tol=0.02): row(name, want, round(got, 3), abs(got - want) <= tol)

def ray(o, d, bodies): return dict(command="view.pick", params=dict(rays=[dict(origin=o, dir=d)], bodies=bodies, all=True))
def hits(r):
    q = r.get("picks") or r.get("hits") or r.get("results") or [r]
    q = q[0] if isinstance(q, list) else q
    h = q.get("hits", q) if isinstance(q, dict) else q
    return h if isinstance(h, list) else [h]
def clear(a, b): return dict(command="inspect.clearance", params=dict(bodies=[a], against=[b], clearance=30))
def dist(r):
    if r.get("overlaps"): return -1   # no distance is listed for bodies that overlap
    n = r.get("near") or []
    return min((x.get("distance_mm", x.get("distance", x.get("clearance"))) for x in n), default=99)

EXTRA = [("Base", "REF_McuTailsS", 0.5, "Base to MCU solder tails"), ("Base", "REF_AdsTailsS", 0.5, "Base to ADC solder tails"), ("Base", "REF_AdsTailsN", 0.5, "Base to ADC solder tails, far row"), 
         ("Carrier", "REF_Plug_Tare", 5.0, "Carrier to the tare plug"), ("Platter", "REF_Plug_Cell", 5.0, "Platter to the load cell plug"), ("Platter", "REF_Plug_LiPo", 5.0, "Platter to the battery plug"), ("Carrier", "REF_Plug_Cell", 5.0, "Carrier to the load cell plug"),
         ("Base", "REF_Plug_Tare", 1.5, "Corner post to the tare plug"), ("Base", "REF_Plug_LiPo", 0.5, "Wire clip to the battery plug"), ("REF_LoadCell", "REF_Plug_LiPo", 1.0, "Load cell to the battery plug"),
         ("Base", "REF_PlugWay_Cell", 0.2, "The load cell plug can slide out"), ("Base", "REF_PlugWay_LiPo", 0.2, "The battery plug can slide out"), ("Base", "REF_PlugWay_Tare", 0.2, "The tare plug can slide out"),
         ("Base", "REF_PlugTails_Cell", 0.5, "Base to the load cell plug's solder tails"), ("Base", "REF_PlugTails_LiPo", 0.5, "Base to the battery plug's solder tails"), ("Base", "REF_PlugTails_Tare", 0.5, "Base to the tare plug's solder tails"),
         ("REF_M3_A", "REF_MCU", 0.5, "Face plate screw to the MCU module")] if PCB else []
print("result | check | expected | measured")
res, err = run([{"command": "inspect.measure", "params": {}}, {"command": "inspect.interference", "params": {}},
    clear("Base", "Platter"), clear("Carrier", TOP), clear("Carrier", "Base"), clear("Carrier", T),
    clear("Platter", T), clear("Carrier", "REF_GaugeTop"), clear("Platter", "REF_GaugeTop"), clear("Base", "REF_GaugeBottom"),
    clear("REF_Carrier_PCB" if PCB else T, "REF_LoadCell"), clear("Carrier", "TareCap"), clear("TareCap", "Platter"), clear("REF_M4_3", "Platter"), clear(T, "REF_USBC"),
    clear("Carrier", "REF_LiPo")] + [clear(a, b) for a, b, *_ in EXTRA])
if err: sys.exit(err)
B = {b["name"]: b for b in res[0]["bodies"]}
def ext(n, i): return B[n]["bbox"]["max"][i] - B[n]["bbox"]["min"][i]
row("Overlapping bodies", 0, res[1]["count"], res[1]["count"] == 0 and not res[1]["unchecked"])
near("Platter width", 100, ext("Platter", 0)); near("Platter depth", 100, ext("Platter", 1))
near("Base width", 92, ext("Base", 0)); near("Nothing sticks out below the base", 0, B["Base"]["bbox"]["min"][2]); near("Platter top above base underside", 30.0, B["Platter"]["bbox"]["max"][2])
near("Skirt to base wall (radial)", 2.0, (ext("Platter", 0) - ext("Base", 0)) / 2 - 2)
near("Platter to corner stop (printed)", 1.0, dist(res[2]))
def gap(name, want, o1, d1, b1, o2, d2, b2, ax):
    """Distance along ax between the first hits of two rays on two bodies."""
    r, err = run([ray(o1, d1, [b1]), ray(o2, d2, [b2])])
    if err: return row(name, want, err, False)
    p = [x["hits"][0][0]["point"][ax] for x in r]; near(name, want, abs(p[0] - p[1]))
UP, DN = [0, 0, 1], [0, 0, -1]
HOLES = [("corner stop " + str(i + 1), x, y, 24, "Base") for i, (x, y) in enumerate(((38, 38), (38, -38), (-38, 38), (-38, -38)))] + [("cell stop", 20.75, 0, 6.3, "Base"), ("electronics", -37, 10, 6, "Base"), ("switch bracket", 24, -27.5, 6, "Base"), ("fit coupon", 89, -12, 7, "FitCoupon")]
r, err = run([ray([x, y, top - 0.25], [d, 0, 0], [b]) for _, x, y, top, b in HOLES for d in (1, -1)])
if err: row("Insert hole chamfers", 4.5, err, False)
else:
    p = [q["hits"][0][0]["point"][0] for q in r]
    for i, h in enumerate(HOLES): near(f"Insert hole, {h[0]}: width halfway down its chamfer", 4.5, p[2 * i] - p[2 * i + 1])
# the pocket for each pair of M4 heads is a pill: 8.4 wide between the screws, with round ends centred on them
for part, top, sg in (("Base", 1.0, -1), ("Carrier", B["Carrier"]["bbox"]["max"][2] - 0.5, 1)):
    A = [(24.5, c, s) for c, s in ((0, 1), (.6, .8), (1, 0), (.6, -.8), (0, -1))] + [(17.0, -c, s) for c, s in ((0, 1), (.6, .8), (1, 0), (.6, -.8), (0, -1))] + [(20.75, 0, 1), (20.75, 0, -1)]
    r, err = run([ray([sg * x, 0, top], [sg * c, s, 0], [part]) for x, c, s in A])
    q = err or [math.hypot(h["hits"][0][0]["point"][0] - sg * x, h["hits"][0][0]["point"][1]) for h, (x, _, _) in zip(r, A)]
    row(f"{part}: pill-shaped screw pocket, distance to its wall in {len(A)} directions", 4.2, err or f"{min(q):.2f} to {max(q):.2f}", not err and all(abs(v - 4.2) < .02 for v in q))
gap("Beam stop boss to cell (printed)", 1.0, [20.75, 3.2, 7.25], DN, "Base", [20.75, 3.2, 6.6], UP, "REF_LoadCell", 2)
gap("Plastic under the load-end plate", 1.5, [24.5, 3.0, 26], DN, "Carrier", [24.5, 3.0, 18], UP, "Carrier", 2)
gap("Plastic over the fixed-end plate", 2.0, [-24.5, 3.0, 1], UP, "Base", [-24.5, 3.0, 18], DN, "Base", 2)
gap("Wall at the end of the inner screw recess", 1.6, [-15, 0, 4.5], [1, 0, 0], "Base", [-5, 0, 4.5], [-1, 0, 0], "Base", 0)
gap("Floor left under the beam stop's insert", 1.8, [20.75, 1.7, -1], UP, "Base", [20.75, 1.7, 7], DN, "Base", 2)
gap("Battery held above the floor", 1.5, [-11.5, -25.5, 12], DN, "Base", [-5, -25.5, 12], DN, "Base", 2)
gap("Hole beside the antenna, for a self-threading screw", 2.6, [-2.96, 23, 4], [1, 0, 0], "Base", [-2.96, 23, 4], [-1, 0, 0], "Base", 0)
gap("Wire channel under the board, over the cross rib", 0, [-2.96, 12, 5.9], DN, "Base", [-8, 12, 5.9], DN, "Base", 2)
for n, x, y in (("battery", 14.5, -33), ("load cell", 8, 0), ("MCU", -20, 23), ("ADC", 12, 23)):
    gap(f"Drain hole, {n} bay", 3, [x, y, 1.5], [1, 0, 0], "Base", [x, y, 1.5], [-1, 0, 0], "Base", 0)
gap("Base floor", 2.5, [30, 5, -1], UP, "Base", [30, 5, 10], DN, "Base", 2)
gap("Tall rib beside the battery", 8, [0, -9.2, 18], DN, "Base", [30, 5, 10], DN, "Base", 2)
for n, z in (("floor rib", 4), ("upright on the wall", 14)):
    gap(f"Width of the {n}, same for both", 1.6, [-8, 42.6, z], [1, 0, 0], "Base", [2, 42.6, z], [-1, 0, 0], "Base", 0)
gap("Floor rib height", 2.5, [15, 9.2, 5.9], DN, "Base", [30, 5, 10], DN, "Base", 2)
gap("Rib under the load cell to the cell (1.0 of overload travel)", 2.3, [20.75, 5.8, 7], DN, "Base", [20.75, 5.8, 6.6], UP, "REF_LoadCell", 2)
D = 0.70710678
gap("Plastic across the floor-to-wall corner (x part)", 1.836, [50, 5, -4], [-D, 0, D], "Base", [38, 5, 8], [D, 0, -D], "Base", 0)
for n, o, ax, lo in (("battery", [13.7, -17], 0, 0), ("south", [28, -16.5], 1, 0), ("east", [38.7, 0], 0, 0), ("north", [38.7, 17], 0, 2)):
    P, M = [0, 0, 0], [0, 0, 0]; P[ax], M[ax] = 1, -1
    gap(f"Wire clip, {n}: channel", 3.2, o + [4.5 - lo / 2], P, "Base", o + [4.5 - lo / 2], M, "Base", ax); gap(f"Wire clip, {n}: mouth", 1.2, o + [7.7 - lo], P, "Base", o + [7.7 - lo], M, "Base", ax)
gap("Base wall", 2.5, [50, 0, 12], [-1, 0, 0], "Base", [35, 0, 12], [1, 0, 0], "Base", 0)
gap("Platter over the rib slot", 2.0, [20, 0, 32], DN, "Platter", [20, 0, 20], UP, "Platter", 2)
gap("Platter over a magnet", 2.4, [25, 25, 32], DN, "Platter", [25, 25, 20], UP, "Platter", 2)
gap("Recess for the mat, across", 90.6, [0, 20, 29.3], [0, 1, 0], "Platter", [0, 20, 29.3], [0, -1, 0], "Platter", 1)
gap("Recess for the mat, depth", 1.0, [0, 47.5, 40], DN, "Platter", [0, 20, 40], DN, "Platter", 2)
gap("Mat stands above the platter", 1.0, [0, 20, 40], DN, "REF_Mat", [0, 47.5, 40], DN, "Platter", 2)
gap("Rib to platter slot, sideways", 0.3, [15, 10, 26.4], [0, -1, 0], "Carrier", [15, 0, 26.6], [0, 1, 0], "Platter", 1)
gap("USB opening width", 12.5, [-45, 23, 12], [0, 1, 0], T, [-45, 23, 12], [0, -1, 0], T, 1)
gap("USB opening height", 7.0, [-45, 23, 12], UP, T, [-45, 23, 12], DN, T, 2)
gap("Face plate beside the USB opening", 2.05, [-45, 23, 12], [0, 1, 0], T, [-45, 40, 12], [0, -1, 0], T, 1)
gap("USB sill above the base floor", 6.7 if PCB else 6.6, [-45, 23, 12], DN, T, [30, 5, 10], DN, "Base", 2)
gap("Base tapers in at the bottom, 0.5 mm up", 2.0, [50, 0, 0.5], [-1, 0, 0], "Base", [50, 0, 12], [-1, 0, 0], "Base", 0)
gap("Plastic outside a corner insert (3.93 on the diagonal, x part)", 2.778, [50, 50, 20], [-0.70710678, -0.70710678, 0], "Base", [38, 38, 20], [0.70710678, 0.70710678, 0], "Base", 0)
near("Screw heads inside the base", 0.3, B["REF_M4_1"]["bbox"]["min"][2])
near("Screw heads to platter", 0.5, dist(res[13]))
for n, i, w in (("Carrier to board pins", 3, 1.5), ("Carrier to base", 4, 1.0), (f"Carrier to {T}", 5, 1.0), (f"Platter to {T}", 6, 1.0),
                ("Carrier to gauge potting", 7, 1.0), ("Platter to gauge potting", 8, 1.0), ("Base to gauge potting", 9, 0.6),
                ("Carrier board to load cell" if PCB else "Tray to load cell", 10, 0.25 if PCB else 1.0), ("Carrier to tare cap", 11, 1.0), ("Platter to tare cap", 12, 1.0), (f"{T} to USB-C shell", 14, 1.0), ("Carrier to LiPo", 15, 2.0)):
    v = dist(res[i]); row(n, f">= {w}", round(v, 2), v >= w - 1e-3)
for i, (_, _, w, n) in enumerate(EXTRA, 16): v = dist(res[i]); row(n, f">= {w}", round(v, 2), v >= w - 1e-3)
if PCB: v = B["Platter"]["bbox"]["min"][2] - (12.7 + 3.5); row("Skirt lip above the USB opening", ">= 1.5", round(v, 2), v >= 1.5)
c = B["Carrier"]["bbox"]; s = min(-c["min"][0], c["max"][0], -c["min"][1], c["max"][1])
row("Platter supported out to |x|, |y|", ">= 30", round(s, 2), s >= 30)
for n in ("Base", T, "Carrier", "Platter", "TareCap", "SwitchBracket", "FitCoupon"): row(f"{n} is one closed body", True, B[n]["closed"], B[n]["closed"])

# the logo in the underside: a ray up from below at the middle of every stroke, and at places that must stay flat
from build import LOGO, LOGO_Y
for name, pts, want in (("Logo: every stroke is engraved", LOGO["probes"], 0.8), ("Logo: the places between strokes are flat", LOGO["blank"], 0.0)):
    r, err = run([dict(command="view.pick", params=dict(rays=[dict(origin=[-x, y + LOGO_Y, -5], dir=UP) for x, y in pts], bodies=["Base"], all=True))])
    if err: row(name, want, err, False); continue
    z = [h[0]["point"][2] if h else 99 for h in r[0]["hits"]]; off = [v for v in z if abs(v - want) > 0.02]
    row(name, f"{want} at {len(pts)} places", f"{len(pts) - len(off)} right", not off)

# the simplified logo on the button: rays from the front onto the middle of the rim's line at 24 places and of the handle, and onto the face inside and outside the rim
xs = [x for x, _ in LOGO["key"][0]]; r_out = max(y for _, y in LOGO["key"][0]); r_in = max(y for _, y in LOGO["key"][1]); cx = min(xs) + r_out; mid = (r_out + r_in) / 2
turn = lambda r, n: [(cx + r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n)) for i in range(n)]
for name, pts, want in (("Button: the cup's rim and handle are engraved", turn(mid, 24) + [(max(xs) - 0.5, 0)], 0.5), ("Button: the face stays flat inside and beside the cup", turn(r_in - 0.3, 12) + [p for p in turn(r_out + 0.4, 12) if p[0] < cx + 1], 0.0)):
    r, err = run([dict(command="view.pick", params=dict(rays=[dict(origin=[24 + x, -60, 10.3 + y], dir=[0, 1, 0]) for x, y in pts], bodies=["TareCap"], all=True))])
    if err: row(name, want, err, False); continue
    z = [h[0]["point"][1] + 47 if h else 99 for h in r[0]["hits"]]; row(name, f"{want} at {len(pts)} places", f"{sum(abs(v - want) <= 0.02 for v in z)} right", all(abs(v - want) <= 0.02 for v in z))

# Can each part be put in? Move it along its assembly path and measure the tightest gap to what is already there.
def down(dy=0, top=24, low=0.3): return [(0, dy, z) for z in (top, 18, 14, 11, 8, 6, 4, 2, 1, low)]
def path(moving, against, points):
    cmds, at = [], (0, 0, 0)
    for q in points:
        cmds += [dict(command="solid.move", params=dict(bodies=moving, translate=[b - a for a, b in zip(at, q)])),
                 dict(command="inspect.clearance", params=dict(bodies=moving, against=against, clearance=30))]; at = q
    r, err = run(cmds)
    if err: return None, err
    gaps = [dist(x) for x in r[1::2]]; i = gaps.index(min(gaps)); return gaps[i], points[i]
BRD = ["UsbFace", "REF_Carrier_PCB", "REF_MCU", "REF_USBC", "REF_ADC", "REF_McuTailsS", "REF_McuTailsN", "REF_AdsTailsS", "REF_AdsTailsN"] + [f"REF_Plug{t}_{n}" for t in ("", "Tails") for n in ("Cell", "LiPo", "Tare")] if PCB else [n for n in B if n == "Tray" or n.startswith("REF_") and n[4:7] in ("MCU", "USB", "ADC")]
PATHS = {
    # the cap goes down behind the wall, then outward through its hole
    "Tare cap into the base, switch bracket out": (["TareCap"], ["Base"], down(4.2, low=0) + [(0, y, 0) for y in (3, 2, 1, 0.5)], 0.3),
    # the bracket goes down 0.8 mm back, then forward to the cap; it slides on its pad, so it is held 0.3 mm up here
    "Switch and bracket into the base, cap fitted": (["SwitchBracket", "REF_Switch"], ["Base", "TareCap"], down(0.8), 0.25),
    f"{T} and electronics into the base, load cell fitted": (BRD, ["Base", "REF_LoadCell"], down(), 0.14),
    "Load cell into the base": (["REF_LoadCell", "REF_GaugeTop", "REF_GaugeBottom"], ["Base"], down(), 0.25),
    "Carrier onto the load cell, everything fitted": (["Carrier"], ["Base", "REF_LoadCell", "REF_LiPo", "REF_Switch", "SwitchBracket", "REF_M3_Bracket", TOP], down(), 0.25),
}
with ThreadPoolExecutor(4) as pool: moved = list(pool.map(lambda v: path(*v[:3]), PATHS.values()))
print("\nresult | assembly path | tightest gap | measured (at offset)")
for (n, v), (g, at) in zip(PATHS.items(), moved): row(n, f">= {v[3]}", at if g is None else f"{g:.2f} at {at}", g is not None and g >= v[3] - 1e-3)

print("\nresult | rebuild with | expected | measured")
VARIANTS = {
    "resin fits": FINISHES["resin"], "nylon fits": FINISHES["nylon"],
    "platter 110": ["P=110 mm"],
    "thicker MCU clone" if PCB else "wider, thicker MCU clone": ["pm_pcb_t=1.6 mm"] if PCB else ["pm_W=18.6 mm", "pm_L=34 mm", "pm_pcb_t=1.6 mm"],
    "taller tact switch": ["btn_h=7 mm"],
    "shorter tact switch": ["btn_h=4.3 mm"],
    "low M4 heads": ["shcs_head_h=3 mm"],
    "cell hole tolerance 0.5": ["cell_tol=0.5 mm"],
    "60 mm cell": ["beam_L=60 mm"],
    "13 mm high cell": ["beam_H=13 mm"],
}
if PCB: del VARIANTS["platter 110"]   # the carrier board only fits the 100 mm scale
CMDS = [{"command": "inspect.measure", "params": {"summary": True}}, {"command": "inspect.interference", "params": {}}]
with ThreadPoolExecutor(4) as pool: built = list(pool.map(lambda ps: run(CMDS, ps), VARIANTS.values()))
for (label, ps), (r, err) in zip(VARIANTS.items(), built):
    ok = r is not None and r[1]["count"] == 0 and len(r[0]["bodies"]) == len(B) and all(b["closed"] for b in r[0]["bodies"])
    row(f"{label}: {', '.join(ps)}", "rebuilds, 0 overlaps", err or f"{r[1]['count']} overlaps " + str([(i.get('a'), i.get('b')) for i in r[1].get('interferences', [])][:4]), ok)
print(f"\n{bad} failed"); sys.exit(bool(bad))
