"""Small helpers that write a KiCad 10 schematic and board from one parts-and-nets table.

Run with KiCad's own Python (it has pcbnew). Every net connects by label, so the schematic and the
board come from the same data and KiCad's ERC, DRC and schematic-parity checks compare the two.
"""
import os, pathlib, re, uuid
import pcbnew
from pcbnew import FromMM, VECTOR2I

SHARE = pathlib.Path(os.environ.get("KICAD_SHARE") or next(p for p in pathlib.Path(pcbnew.__file__).resolve().parents if (p / "SharedSupport").is_dir()) / "SharedSupport")
NS = uuid.UUID("5b0c1f0e-7c55-4a3e-9d6b-2f3a4c5d6e7f")
def uid(*k): return str(uuid.uuid5(NS, "/".join(map(str, k))))

# ---------------------------------------------------------------- s-expressions
def parse(t):
    tok = re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+', t); st = [[]]
    for x in tok:
        if x == "(": st.append([])
        elif x == ")": l = st.pop(); st[-1].append(l)
        else: st[-1].append(x)
    return st[0][0]
def dump(x, d=0):
    if isinstance(x, str): return x
    if all(isinstance(i, str) for i in x): return "(" + " ".join(x) + ")"
    return "(" + " ".join(i for i in x if isinstance(i, str)) + "".join("\n" + "\t" * (d + 1) + dump(i, d + 1) for i in x if not isinstance(i, str)) + "\n" + "\t" * d + ")"
def q(s): return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"') + '"'
def uq(s): return s[1:-1].replace('\\"', '"') if s.startswith('"') else s
def kids(x, k): return [i for i in x if isinstance(i, list) and i and i[0] == k]

class Symbols:
    def __init__(self, local): self.local, self.libs = pathlib.Path(local), {}
    def lib(self, n):
        if n not in self.libs:
            p = self.local / f"{n}.kicad_sym"
            if not p.exists(): p = SHARE / "symbols" / f"{n}.kicad_sym"
            self.libs[n] = {uq(s[1]): s for s in kids(parse(p.read_text()), "symbol")}
        return self.libs[n]
    def get(self, ref):
        ln, n = ref.split(":"); s = self.lib(ln)[n]; ext = kids(s, "extends")
        if ext:                                   # flatten a derived symbol onto its parent
            b = uq(ext[0][1]); base = self.lib(ln)[b]
            props = {uq(p[1]): p for p in kids(s, "property")}
            out = [props.get(uq(i[1]), i) if isinstance(i, list) and i[0] == "property" else i for i in base]
            s = [[*i[:1], q(uq(i[1]).replace(b, n, 1)), *i[2:]] if isinstance(i, list) and i[0] == "symbol" else i for i in out]
        return [s[0], q(ref), *s[2:]]
    def pins(self, ref):
        out = {}
        for u in kids(self.get(ref), "symbol"):
            m = re.search(r"_(\d+)_(\d+)$", uq(u[1]))
            if m and int(m[2]) > 1: continue
            for p in kids(u, "pin"):
                a = kids(p, "at")[0]; out[uq(kids(p, "number")[0][1])] = (float(a[1]), float(a[2]), int(float(a[3])), uq(kids(p, "name")[0][1]), p[1], int(m[1]) if m else 1)
        return out

def schematic(path, name, parts, syms, title, rev, comments=(), paper="A3", flags=()):
    """parts: list of dict(ref, sym, val, fp, nets={pin: net or None}, at=(x, y) in mm, props={}, dnp=False)"""
    root = uid(name, "root"); body, used = [], {}
    def label(net, x, y, a, key):
        just = {0: "left", 180: "right", 90: "left", 270: "right"}[a]
        body.append(f'(global_label {q(net)} (shape passive) (at {x:g} {y:g} {a}) (effects (font (size 1.27 1.27)) (justify {just})) (uuid "{uid(name, key)}"))')
    for p in parts:
        used[p["sym"]] = syms.get(p["sym"]); pins = syms.pins(p["sym"])
        extra = set(p["nets"]) - set(pins)
        if extra or set(pins) - set(p["nets"]): raise SystemExit(f"{p['ref']}: unknown pins {extra}, missing {set(pins) - set(p['nets'])}")
        units = sorted({v[5] for v in pins.values() if v[5]}) or [1]
        for un in units:
            X, Y = [round(c / 2.54) * 2.54 for c in (p["at"] if un == units[0] else p["at%d" % un])]
            ys = [-v[1] for v in pins.values()] or [0]; top, bot = min(ys), max(ys); u = uid(name, p["ref"], un)
            pr = [("Reference", p["ref"], X, Y + top - 5.08, False), ("Value", p["val"], X, Y + bot + 5.08, False), ("Footprint", p["fp"], X, Y, True), ("Datasheet", p.get("ds", "~"), X, Y, True), ("Description", p.get("desc", ""), X, Y, True)]
            pr += [(k, v, X, Y, True) for k, v in p.get("props", {}).items()]
            body.append(f'(symbol (lib_id {q(p["sym"])}) (at {X:g} {Y:g} 0) (unit {un}) (exclude_from_sim no) (in_bom {"no" if p.get("nobom") else "yes"}) (on_board yes) (dnp {"yes" if p.get("dnp") else "no"}) (uuid "{u}")\n'
                + "\n".join(f'(property {q(k)} {q(v)} (at {x:g} {y:g} 0) (effects (font (size 1.27 1.27)){" (hide yes)" if h else ""}))' for k, v, x, y, h in pr) + "\n"
                + "\n".join(f'(pin {q(n)} (uuid "{uid(name, p["ref"], un, n)}"))' for n in pins)
                + f'\n(instances (project {q(name)} (path "/{root}" (reference {q(p["ref"])}) (unit {un})))))')
            seen = set()
            for n, (px, py, a, pn, typ, pu) in pins.items():
                if pu not in (0, un): continue
                x, y = X + px, Y - py; net = p["nets"][n]
                if (px, py) in seen: continue
                seen.add((px, py))
                if net is None: body.append(f'(no_connect (at {x:g} {y:g}) (uuid "{uid(name, p["ref"], n, "nc")}"))'); continue
                dx, dy = {0: (-1, 0), 180: (1, 0), 90: (0, 1), 270: (0, -1)}[a]; x2, y2 = x + 2.54 * dx, y + 2.54 * dy
                body.append(f'(wire (pts (xy {x:g} {y:g}) (xy {x2:g} {y2:g})) (stroke (width 0) (type default)) (uuid "{uid(name, p["ref"], n, "w")}"))')
                label(net, x2, y2, {0: 180, 180: 0, 90: 270, 270: 90}[a], f"{p['ref']}/{n}/l")
    if flags: used["power:PWR_FLAG"] = syms.get("power:PWR_FLAG")
    for i, (net, x, y) in enumerate(flags, 1):
        x, y = [round(c / 2.54) * 2.54 for c in (x, y)]
        body.append(f'(symbol (lib_id "power:PWR_FLAG") (at {x:g} {y:g} 0) (unit 1) (exclude_from_sim no) (in_bom no) (on_board no) (dnp no) (uuid "{uid(name, "flag", i)}") (property "Reference" "#FLG{i:02d}" (at {x:g} {y:g} 0) (effects (font (size 1.27 1.27)) (hide yes))) (property "Value" "PWR_FLAG" (at {x:g} {y - 5.08:g} 0) (effects (font (size 1.27 1.27)))) (pin "1" (uuid "{uid(name, "flagpin", i)}")) (instances (project {q(name)} (path "/{root}" (reference "#FLG{i:02d}") (unit 1)))))')
        label(net, x, y, 270, f"flag/{i}")
    c = "".join(f"(comment {i} {q(t)})" for i, t in enumerate(comments, 1))
    pathlib.Path(path).write_text(f'(kicad_sch (version 20250114) (generator "eeschema") (generator_version "9.0") (uuid "{root}") (paper {q(paper)})\n(title_block (title {q(title)}) (rev {q(rev)}) {c})\n(lib_symbols\n' + "\n".join(dump(s) for s in used.values()) + ")\n" + "\n".join(body) + '\n(sheet_instances (path "/" (page "1")))\n(embedded_fonts no))\n')

def lib_tables(folder, local, parts):
    """Project library tables: the local library plus the stock KiCad ones in use, so the project opens anywhere."""
    for kind, key, var, ext, extra in (("sym", "sym", "KICAD10_SYMBOL_DIR", "kicad_sym", {"power"}), ("fp", "fp", "KICAD10_FOOTPRINT_DIR", "pretty", set())):
        libs = sorted({p[key].split(":")[0] for p in parts} | extra)
        (pathlib.Path(folder) / f"{kind}-lib-table").write_text(f"({kind}_lib_table (version 7)\n" + "".join(f'(lib (name "{l}")(type "KiCad")(uri "${{{"KIPRJMOD" if l == local else var}}}/{l}.{ext}")(options "")(descr ""))\n' for l in libs) + ")\n")

# ---------------------------------------------------------------- board
class Board:
    """Board coordinates are the enclosure's x and y (y up); ORG is where its origin sits on the sheet."""
    def __init__(self, path, local, layers=2, org=(150, 110)):
        pathlib.Path(path).write_text('(kicad_pcb (version 20241229) (generator "pcbnew") (general (thickness 1.6)) (paper "A4") (layers (0 "F.Cu" signal) (2 "B.Cu" signal) (13 "F.Paste" user) (15 "B.Paste" user) (5 "F.SilkS" user) (7 "B.SilkS" user) (1 "F.Mask" user) (3 "B.Mask" user) (25 "Edge.Cuts" user) (31 "F.CrtYd" user) (29 "B.CrtYd" user) (35 "F.Fab" user) (33 "B.Fab" user)) (net 0 ""))')
        self.b = pcbnew.LoadBoard(str(path)); self.b.SetCopperLayerCount(layers); self.local, self.org, self.path = pathlib.Path(local), org, path; self.fp, self.nets = {}, {}
        self.b.GetDesignSettings().SetBoardThickness(FromMM(1.6))
    def pt(self, x, y): return VECTOR2I(FromMM(self.org[0] + x), FromMM(self.org[1] - y))
    def net(self, n):
        if n not in self.nets: self.nets[n] = pcbnew.NETINFO_ITEM(self.b, n); self.b.Add(self.nets[n])
        return self.nets[n]
    def place(self, p, name, x, y, rot=0, back=False):
        lib, n = p["fp"].split(":"); d = self.local / f"{lib}.pretty"
        f = pcbnew.FootprintLoad(str(d if d.exists() else SHARE / "footprints" / f"{lib}.pretty"), n)
        f.SetFPID(pcbnew.LIB_ID(lib, n)); f.SetReference(p["ref"]); f.SetValue(p["val"]); f.SetPath(pcbnew.KIID_PATH("/" + uid(name, p["ref"], 1)))
        f.SetField("Datasheet", p.get("ds", "~")); f.SetField("Description", p.get("desc", ""))
        for k, v in p.get("props", {}).items(): f.SetField(k, v)
        for fl in f.GetFields():
            if fl.GetName() not in ("Reference", "Value"): fl.SetVisible(False)
        if p.get("dnp"): f.SetDNP(True)
        if p.get("nobom"): f.SetExcludedFromBOM(True)
        self.b.Add(f); f.SetPosition(self.pt(x, y))
        if back: f.Flip(self.pt(x, y), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        f.SetOrientationDegrees(rot); self.fp[p["ref"]] = f
        for pad in f.Pads():
            if pad.GetNumber() in p["nets"]:
                nn = p["nets"][pad.GetNumber()]; pn = p.get("pinnames", {}).get(pad.GetNumber())
                pad.SetNet(self.net(nn if nn else f"unconnected-({p['ref']}-{pn + '-' if pn else ''}Pad{pad.GetNumber()})"))
        return f
    def pad(self, ref, n):
        c = next(p for p in self.fp[ref].Pads() if p.GetNumber() == str(n)).GetPosition()
        return (pcbnew.ToMM(c.x) - self.org[0], self.org[1] - pcbnew.ToMM(c.y))
    def track(self, net, pts, w=0.25, layer="F.Cu"):
        for a, b in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(self.b); t.SetStart(self.pt(*a)); t.SetEnd(self.pt(*b)); t.SetWidth(FromMM(w)); t.SetLayer(self.b.GetLayerID(layer)); t.SetNet(self.net(net)); self.b.Add(t)
    def via(self, net, x, y, d=0.6, h=0.3):
        v = pcbnew.PCB_VIA(self.b); v.SetPosition(self.pt(x, y)); v.SetWidth(FromMM(d)); v.SetDrill(FromMM(h)); v.SetNet(self.net(net)); self.b.Add(v)
    def outline_of(self, z, pts):
        z.Outline().NewOutline(); [z.Outline().Append(self.pt(*p)) for p in pts]
    def zone(self, net, pts, layers, clearance=0.25, minw=0.25, prio=0, solid=False):
        z = pcbnew.ZONE(self.b); ls = pcbnew.LSET(); [ls.AddLayer(self.b.GetLayerID(l)) for l in layers]; z.SetLayerSet(ls); self.outline_of(z, pts); z.SetNet(self.net(net))
        z.SetLocalClearance(FromMM(clearance)); z.SetMinThickness(FromMM(minw)); z.SetAssignedPriority(prio); z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL if solid else pcbnew.ZONE_CONNECTION_THERMAL); z.SetThermalReliefGap(FromMM(0.3)); z.SetThermalReliefSpokeWidth(FromMM(0.4)); self.b.Add(z); return z
    def keepout(self, name, pts, layers, tracks=True, pour=True, vias=True):
        z = pcbnew.ZONE(self.b); z.SetIsRuleArea(True); ls = pcbnew.LSET(); [ls.AddLayer(self.b.GetLayerID(l)) for l in layers]; z.SetLayerSet(ls); self.outline_of(z, pts); z.SetZoneName(name)
        z.SetDoNotAllowTracks(tracks); z.SetDoNotAllowVias(vias); z.SetDoNotAllowZoneFills(pour); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False); self.b.Add(z)
    def outline(self, pts, r=1.0):
        """Closed outline; every corner rounded by r."""
        import math; n = len(pts); seg = []
        for i in range(n):
            a, c, b = pts[i - 1], pts[i], pts[(i + 1) % n]
            u = [(p[0] - c[0], p[1] - c[1]) for p in (a, b)]; L = [math.hypot(*v) for v in u]; u = [(v[0] / l, v[1] / l) for v, l in zip(u, L)]
            h = math.acos(max(-1, min(1, u[0][0] * u[1][0] + u[0][1] * u[1][1]))) / 2; t = r / math.tan(h)
            p1, p2 = [(c[0] + v[0] * t, c[1] + v[1] * t) for v in u]; m = (u[0][0] + u[1][0], u[0][1] + u[1][1]); ml = math.hypot(*m); o = r / math.sin(h)
            ctr = (c[0] + m[0] / ml * o, c[1] + m[1] / ml * o); mid = (ctr[0] - m[0] / ml * r, ctr[1] - m[1] / ml * r); seg.append((p1, mid, p2))
        for i, (p1, mid, p2) in enumerate(seg):
            s = pcbnew.PCB_SHAPE(self.b, pcbnew.SHAPE_T_ARC); s.SetArcGeometry(self.pt(*p1), self.pt(*mid), self.pt(*p2)); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(FromMM(0.1)); self.b.Add(s)
            s = pcbnew.PCB_SHAPE(self.b, pcbnew.SHAPE_T_SEGMENT); s.SetStart(self.pt(*p2)); s.SetEnd(self.pt(*seg[(i + 1) % n][0])); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(FromMM(0.1)); self.b.Add(s)
    def text(self, s, x, y, size=1.0, layer="F.SilkS", rot=0, just="c"):
        t = pcbnew.PCB_TEXT(self.b); t.SetText(s); t.SetPosition(self.pt(x, y)); t.SetLayer(self.b.GetLayerID(layer)); t.SetTextSize(VECTOR2I(FromMM(size), FromMM(size))); t.SetTextThickness(FromMM(max(0.12, size * 0.15)))
        t.SetTextAngleDegrees(rot); t.SetMirrored(layer.startswith("B."))
        t.SetHorizJustify({"c": pcbnew.GR_TEXT_H_ALIGN_CENTER, "l": pcbnew.GR_TEXT_H_ALIGN_LEFT, "r": pcbnew.GR_TEXT_H_ALIGN_RIGHT}[just]); self.b.Add(t)
    def art(self, strokes, x, y, scale=1.0, layer="F.SilkS"):
        """Line art: (width, centre line) pairs, centred on x, y. Mirrored on the back."""
        m = -scale if layer.startswith("B.") else scale
        for w, pts in strokes:
            for p, q in zip(pts, pts[1:]):
                s = pcbnew.PCB_SHAPE(self.b, pcbnew.SHAPE_T_SEGMENT); s.SetStart(self.pt(x + m * p[0], y + scale * p[1])); s.SetEnd(self.pt(x + m * q[0], y + scale * q[1]))
                s.SetLayer(self.b.GetLayerID(layer)); s.SetWidth(FromMM(w * scale)); self.b.Add(s)
    def save(self):   # copper areas are filled by kicad-cli (run.sh)
        pcbnew.SaveBoard(str(self.path), self.b)
