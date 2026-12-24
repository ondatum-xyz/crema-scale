#!/usr/bin/env python3
"""Export STEP (assembled position) and STL (print orientation, on z = 0) for every printed part.

    python3 export.py        # needs solidcraft-cli on PATH
"""
import json, math, pathlib, struct, subprocess, tempfile
from build import FINISHES
HERE = pathlib.Path(__file__).parent; ROOT = HERE.parent
FLIP = lambda p: (p[0], -p[1], -p[2])          # top face on the bed
FRONT = lambda p: (p[0], -p[2], p[1])          # -Y face on the bed
FACE = lambda p: (-p[2], p[1], p[0])            # -X face on the bed
PARTS = {"Base": ("base", None), "Tray": ("tray", None), "Carrier": ("carrier", None),
         "Platter": ("platter", FLIP), "TareCap": ("tare-cap", FRONT), "SwitchBracket": ("switch-bracket", None), "FitCoupon": ("fit-coupon", None)}

def main(sc="crema-open.sc", PARTS=PARTS, assembly="assembly.step", finish=None):
    stl = ROOT / "stl" / (finish or ""); stl.mkdir(exist_ok=True)
    step = ROOT / "step" / (finish or ""); step.mkdir(exist_ok=True)   # one set per finish: the fits differ
    with tempfile.TemporaryDirectory() as tmp:
        cmds = []
        for b, (f, _) in PARTS.items():
            cmds.append(dict(command="file.export_step", params=dict(path=str(step / f"{f}.step"), bodies=[b])))
            cmds.append(dict(command="file.export_stl", params=dict(path=f"{tmp}/{f}.stl", bodies=[b], chord=0.05, curved_faces="chord", flat_faces="compact")))
        if assembly: cmds.append(dict(command="file.export_step", params=dict(path=str(ROOT / "step" / assembly), bodies=[b for b in PARTS if b != "FitCoupon"])))
        s = pathlib.Path(tmp) / "x.json"; s.write_text(json.dumps({"commands": cmds}))
        subprocess.run(["solidcraft-cli", "run", str(s), "--in", str(HERE / sc), "--quiet"] + [a for p in FINISHES.get(finish, []) for a in ("--param", p)], check=True)
        for f, turn in PARTS.values():
            raw = pathlib.Path(f"{tmp}/{f}.stl").read_bytes(); n = struct.unpack_from("<I", raw, 80)[0]
            tris = [struct.unpack_from("<12f", raw, 84 + 50 * i) for i in range(n)]
            if turn: tris = [sum((turn(t[k:k + 3]) for k in (0, 3, 6, 9)), ()) for t in tris]
            v = [t[k + a] for t in tris for k in (3, 6, 9) for a in range(3)]
            lo = [min(v[a::3]) for a in range(3)]; hi = [max(v[a::3]) for a in range(3)]
            off = (-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2])
            out = bytearray(b"Crema Tara rev B.8, mm, print orientation".ljust(80)) + struct.pack("<I", n)
            for t in tris: out += struct.pack("<12fH", *t[:3], *(t[3 + i] + off[i % 3] for i in range(9)), 0)
            (stl / f"{f}.stl").write_bytes(out)
            print(f"{finish or 'home'}/{f}.stl  {hi[0]-lo[0]:.1f} x {hi[1]-lo[1]:.1f} x {hi[2]-lo[2]:.1f} mm, {n} triangles")

def read(p):
    raw = pathlib.Path(p).read_bytes(); n = struct.unpack_from("<I", raw, 80)[0]
    return [struct.unpack_from("<12f", raw, 84 + 50 * i) for i in range(n)]

def plate(names, out, gap=6):
    """The small parts side by side in one file: both USB parts, so nobody has to pick a build before printing."""
    tris, x = [], 0.0
    for f in names:
        t = read(ROOT / "stl" / f"{f}.stl"); xs = [v for q in t for v in (q[3], q[6], q[9])]; w = max(xs) - min(xs)
        tris += [q[:3] + tuple(v + (x + w / 2 if i % 3 == 0 else 0) for i, v in enumerate(q[3:])) for q in t]; x += w + gap
    w = x - gap; b = bytearray(b"Crema Tara small parts, mm, print orientation".ljust(80)) + struct.pack("<I", len(tris))
    for q in tris: b += struct.pack("<12fH", *q[:3], *(v - (w / 2 if i % 3 == 0 else 0) for i, v in enumerate(q[3:])), 0)
    (ROOT / "stl" / f"{out}.stl").write_bytes(b); print(f"{out}.stl  {w:.1f} mm wide, {len(names)} parts, {len(tris)} triangles")

def strip():
    """The steel plate under the load-cell screws, as a DXF for a laser cutter: a bar with round ends. Sizes from build.py: strip_w, m4_clear, hole_a, hole_b."""
    W, D, s = 8, 4.5, 7.5; g = lambda *v: "\n".join(map(str, v)) + "\n"; r = W / 2
    out = "".join(g(0, "LINE", 8, 0, 10, r, 20, y, 11, r + s, 21, y) for y in (0, W)) + "".join(g(0, "ARC", 8, 0, 10, x, 20, r, 40, r, 50, p, 51, q) for x, p, q in ((r, 90, 270), (r + s, 270, 90)))
    out += "".join(g(0, "CIRCLE", 8, 0, 10, x, 20, r, 40, D / 2) for x in (r, r + s))
    (ROOT / "step" / "strip.dxf").write_text(g(0, "SECTION", 2, "HEADER", 9, "$ACADVER", 1, "AC1009", 0, "ENDSEC", 0, "SECTION", 2, "ENTITIES") + out + g(0, "ENDSEC", 0, "EOF"))

def same_base():
    """One base takes both electronics builds: export it from each design and compare."""
    with tempfile.TemporaryDirectory() as tmp:
        for sc in ("crema-open", "crema-carrier"):
            s = pathlib.Path(tmp) / f"{sc}.json"
            s.write_text(json.dumps({"commands": [dict(command="file.export_stl", params=dict(path=f"{tmp}/{sc}.stl", bodies=[b], chord=0.05, curved_faces="chord", flat_faces="compact")) for b in ("Base",)]}))
            subprocess.run(["solidcraft-cli", "run", str(s), "--in", str(HERE / f"{sc}.sc"), "--quiet"], check=True)
        key = lambda f: sorted(tuple(round(v, 3) + 0.0 for v in q[3:]) for q in read(f"{tmp}/{f}.stl"))
        assert key("crema-open") == key("crema-carrier"), "the two builds need different bases"
    print("base: identical in both builds")

if __name__ == "__main__":
    main()
    strip()
    main("crema-carrier.sc", {"UsbFace": ("usb-face", FACE)}, None)
    plate(["tray", "usb-face", "switch-bracket", "tare-cap"], "small-parts")
    same_base()
    for finish in FINISHES:   # for printing services: single parts, no combined file
        main(assembly=None, finish=finish)
        main("crema-carrier.sc", {"UsbFace": ("usb-face", FACE)}, None, finish)
