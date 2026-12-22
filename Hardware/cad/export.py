#!/usr/bin/env python3
"""Export STEP (assembled position) and STL (print orientation, on z = 0) for every printed part.

    python3 export.py        # needs solidcraft-cli on PATH
"""
import json, pathlib, struct, subprocess, tempfile
HERE = pathlib.Path(__file__).parent; ROOT = HERE.parent
FLIP = lambda p: (p[0], -p[1], -p[2])          # top face on the bed
FRONT = lambda p: (p[0], -p[2], p[1])          # -Y face on the bed
FACE = lambda p: (-p[2], p[1], p[0])            # -X face on the bed
PARTS = {"Base": ("base", None), "Tray": ("tray", None), "Carrier": ("carrier", None),
         "Platter": ("platter", FLIP), "TareCap": ("tare-cap", FRONT), "FitCoupon": ("fit-coupon", None)}

def main(sc="crema-open.sc", PARTS=PARTS, assembly="assembly.step"):
    with tempfile.TemporaryDirectory() as tmp:
        cmds = []
        for b, (f, _) in PARTS.items():
            cmds += [dict(command="file.export_step", params=dict(path=str(ROOT / "step" / f"{f}.step"), bodies=[b])),
                     dict(command="file.export_stl", params=dict(path=f"{tmp}/{f}.stl", bodies=[b], chord=0.05, curved_faces="chord", flat_faces="compact"))]
        if assembly: cmds.append(dict(command="file.export_step", params=dict(path=str(ROOT / "step" / assembly), bodies=[b for b in PARTS if b != "FitCoupon"])))
        s = pathlib.Path(tmp) / "x.json"; s.write_text(json.dumps({"commands": cmds}))
        subprocess.run(["solidcraft-cli", "run", str(s), "--in", str(HERE / sc), "--quiet"], check=True)
        for f, turn in PARTS.values():
            raw = pathlib.Path(f"{tmp}/{f}.stl").read_bytes(); n = struct.unpack_from("<I", raw, 80)[0]
            tris = [struct.unpack_from("<12f", raw, 84 + 50 * i) for i in range(n)]
            if turn: tris = [sum((turn(t[k:k + 3]) for k in (0, 3, 6, 9)), ()) for t in tris]
            v = [t[k + a] for t in tris for k in (3, 6, 9) for a in range(3)]
            lo = [min(v[a::3]) for a in range(3)]; hi = [max(v[a::3]) for a in range(3)]
            off = (-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2])
            out = bytearray(b"Crema Open rev B, mm, print orientation".ljust(80)) + struct.pack("<I", n)
            for t in tris: out += struct.pack("<12fH", *t[:3], *(t[3 + i] + off[i % 3] for i in range(9)), 0)
            (ROOT / "stl" / f"{f}.stl").write_bytes(out)
            print(f"{f}.stl  {hi[0]-lo[0]:.1f} x {hi[1]-lo[1]:.1f} x {hi[2]-lo[2]:.1f} mm, {n} triangles")

if __name__ == "__main__":
    main()
    main("crema-carrier.sc", {"UsbFace": ("usb-face", FACE)}, None)
