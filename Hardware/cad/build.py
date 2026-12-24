#!/usr/bin/env python3
"""Crema Tara scale, rev B.8: writes the SolidCraft command script (crema-open.batch.json).

    python3 build.py                                  # write the script
    solidcraft-cli run crema-open.batch.json --save crema-open.sc

Add --carrier for the build with the carrier board (../pcb): it swaps the tray for a small USB face
plate and writes crema-carrier.batch.json. The base, carrier, platter and cap are the same.

Every dimension is a named parameter in PARAMS. Units are mm, z is up, z = 0 is the
underside of the base, x = 0 / y = 0 is the centre of the platter and of the load cell.
Python 3 standard library only.
"""
import json, math, pathlib, sys

PARAMS = [
 # name, expression, meaning
 ("P", "100", "platter outer size"),
 ("R_plat", "17", "platter corner radius"),
 ("edge_c", "1.6", "chamfer round the platter top"),
 ("foot_c", "2.5", "45 degree taper at the bottom of the base"),
 ("skirt_t", "2", "skirt thickness"),
 ("gap_r", "2", "radial gap, skirt to base wall"),
 ("B", "P - 2*(skirt_t + gap_r)", "base outer size"),
 ("wall", "2.5", "base wall"),
 ("floor_t", "2.5", "base floor"),
 ("plat_t", "5", "platter plate"),
 ("mat_d", "90", "round silicone mat in the platter top. The flat of the platter is 96.8 across"),
 ("mat_t", "2", "mat thickness"),
 ("mat_dp", "1", "recess depth: the rest of the mat stands proud, so wide cups rest on it too"),
 ("mat_clr", "0.3", "clearance round the mat"),
 ("mat_c", "0.4", "chamfer round the recess"),
 ("vgap", "1.5", "wall top to platter underside"),
 ("skirt_ovl", "4", "skirt overlap below the wall top"),
 ("stop_gap", "1", "printed gap at the overload stops"),
 # load cell
 ("beam_L", "58", "load cell length"),
 ("beam_W", "12.7", "load cell width"),
 ("beam_H", "12.7", "load cell height"),
 ("hole_a", "4.5", "outer hole centre from the cell end"),
 ("hole_b", "12", "inner hole centre from the cell end"),
 ("cell_tol", "0.3", "extra slot length each way for hole-position variation between cells"),
 # M4 socket heads
 ("shcs_head_d", "7", "M4 socket head diameter"),
 ("shcs_head_h", "4", "M4 socket head height"),
 ("shcs_L", "10", "M4 screw length (reference model)"),
 ("cbore_clear", "0.3", "clearance above a head"),
 ("m4_clear", "4.5", "M4 clearance hole"),
 ("strip_t", "1", "steel plate under each pair of heads: spreads the clamp load, so the plastic creeps less"),
 ("strip_w", "8", "steel plate width: a bar with round ends, centred on the two screws"),
 ("strip_clr", "0.2", "clearance round the steel plate"),
 ("strip_L", "hole_b - hole_a + strip_w", "steel plate length"),
 ("cbore_w", "strip_w + 2*strip_clr", "pill-shaped pocket width: takes the heads and the plate"),
 ("seat_fix", "2", "plastic between strip and cell, fixed end"),
 ("seat_load", "1.5", "plastic between strip and cell, load end"),
 ("cbore_wall", "1.9", "wall outside a counterbore"),
 ("cbore_x", "cbore_w/2", "radius of the pocket's round ends"),
 ("cbore_h", "strip_t + shcs_head_h + cbore_clear", "pocket depth: plate, head and clearance"),
 ("end_ext", "max(0, cbore_x + cbore_wall - hole_a)", "pedestal and carrier run-out past the cell ends"),
 # stiffening inside the base
 ("floor_r", "2", "radius where the floor meets the walls. The taper outside leaves only 1.8 mm there without it"),
 ("post_r", "3", "radius between a corner post and the walls"),
 ("flare", "1.5", "45 degree flare at the foot of bosses"),
 ("rib_w", "1.6", "floor ribs and wall gussets, width"),
 ("up_d", "1.3", "depth of the upright on the +Y wall. The board sits 2 mm from that wall"),
 ("rib_t", "2.5", "floor ribs, height. Clears the board's solder tails and the overload travel of the cell"),
 ("clip_w", "3.2", "wire clips: channel width, for two pairs of thin wires"),
 ("clip_m", "1.2", "wire clips: mouth. Each wire is pressed through on its own; its insulation gives, not the clip"),
 ("clip_t", "1.6", "wire clips: finger thickness"),
 ("clip_h", "4", "wire clips: channel height below the lips"),
 ("clip_hn", "2", "the clip beside the board: lower, for one pair of wires, so the plugs slide out over it"),
 ("spine_h", "8", "height of the long rib between the load cell and the battery"),
 ("gus_d", "4", "wall gussets, depth at the floor"),
 ("ped_h", "max(3, cbore_h + seat_fix - floor_t)", "pedestal height above the floor"),
 ("clamp_fix", "15", "pedestal length on the cell"),
 ("clamp_L", "hole_b + cbore_x + cbore_wall", "carrier clamp length on the cell"),
 # carrier
 ("rib_h", "2", "platter slot depth over the carrier rib"),
 ("rib_clr", "0.2", "rib to slot floor"),
 ("car_t", "max(4, cbore_h + seat_load - (rib_h - rib_clr))", "carrier plate thickness"),
 ("car_half", "beam_L/2 + end_ext", "half size of the square carrier"),
 ("car_slot", "beam_W/2 + 1.75", "half width of the carrier's slot over the cell"),
 ("fit", "0.3", "locating clearance, platter to carrier"),
 ("frame_t", "2", "platter locating frame thickness"),
 ("frame_h", "2.5", "platter locating frame depth"),
 # heights
 ("beam_z0", "floor_t + ped_h", "cell underside"),
 ("beam_z1", "beam_z0 + beam_H", "cell top"),
 ("plat_z0", "beam_z1 + car_t", "platter underside"),
 ("plat_z1", "plat_z0 + plat_t", "platter top"),
 ("wall_z", "plat_z0 - vgap", "base wall top"),
 ("skirt_z", "wall_z - skirt_ovl", "skirt lower lip"),
 ("post_z", "plat_z0 - stop_gap", "corner stop post top"),
 ("bstop_z", "beam_z0 - stop_gap", "beam stop boss top"),
 # stops
 ("post_xy", "38", "corner stop posts"),
 ("post_d", "8", "corner stop post diameter"),
 ("insert_d", "4", "M3 heat-set insert hole (2.7 to self-tap instead)"),
 ("insert_h", "4.5", "insert hole depth"),
 ("insert_ch", "0.5", "chamfer at the mouth of the insert holes: centres the insert and takes the plastic it pushes up"),
 ("pilot_d", "2.6", "hole at tray boss B: an M3 screw forms its own thread. No brass here, it is beside the antenna"),
 ("key_d", "2.5", "key hole, across flats"),
 ("bstop_x", "(beam_L/2 - hole_a + beam_L/2 - hole_b)/2", "beam stop position"),
 # magnets
 ("mag_d", "4.2", "magnet pocket diameter (4 x 1.5 magnets)"),
 ("mag_h", "1.6", "magnet pocket depth"),
 ("mag_xy", "25", "magnet positions"),
 # electronics tray
 ("brd_y", "23", "board stack centre line"),
 ("tray_z", "6", "tray underside (boss tops, window sill)"),
 ("tray_t", "2", "tray plate"),
 ("rail_h", "2", "rails: room for solder joints under the board"),
 ("pm_L", "33", "MCU board length"),
 ("pm_W", "18", "MCU board width"),
 ("pm_pcb_t", "1", "MCU board thickness"),
 ("hdr_h", "2.5", "header plastic between the boards"),
 ("ads_L", "23.5", "ADC board length"),
 ("ads_W", "18.5", "ADC board width"),
 ("ads_over", "0.34", "ADC board overhang past the MCU board's far end"),
 ("pcb_t", "1.6", "ADC board thickness"),
 ("pin_proud", "1.5", "pins left above the ADC board"),
 ("board_clr", "0.3", "board to tray clearance"),
 ("usb_over", "1", "USB-C shell overhang past the board end"),
 ("usb_c", "1.6", "USB-C centre above the board's top face"),
 ("usb_w", "12.5", "USB-C opening width"),
 ("usb_h", "7", "USB-C opening height"),
 ("usb_r", "1.5", "USB-C opening corner radius"),
 ("win_w", "17", "base window width"),
 ("win_clr", "0.2", "face plate to window clearance, each side"),
 ("fl_t", "1.2", "face plate flange thickness"),
 ("fl_ovl", "1.6", "flange overlap behind the wall"),
 ("fl_clr", "0.15", "flange to wall, flange to board"),
 ("m3_clear", "3.4", "M3 clearance hole"),
 ("boss_d", "7", "tray screw boss"),
 ("pm_z", "tray_z + tray_t + rail_h", "MCU board underside"),
 ("ads_z", "pm_z + pm_pcb_t + hdr_h", "ADC board underside"),
 ("stack_z", "ads_z + pcb_t + pin_proud", "stack top"),
 ("usb_z", "pm_z + pm_pcb_t + usb_c", "USB-C centre height"),
 ("brd_x0", "-B/2 + wall + 2*fl_clr + fl_t", "MCU board, USB end"),
 ("brd_x1", "brd_x0 + pm_L", "MCU board, far end"),
 ("ads_x1", "brd_x1 + ads_over", "ADC board, far end"),
 # battery
 ("bat_L", "40", "LiPo length"), ("bat_W", "30", "LiPo width"), ("bat_T", "6", "LiPo thickness"),
 ("bat_x", "-11.5", "LiPo centre x"), ("bat_y", "-25.5", "LiPo centre y"),
 ("bat_lift", "1.5", "raised strips under the LiPo: it stays out of any water on the floor"), ("bat_rib", "3 + bat_lift", "ribs round the LiPo, height"),
 ("drain_d", "3", "drain holes in the floor"),
 # tare button
 ("btn_x", "24", "tare button x"), ("btn_z", "10.3", "tare button z"),
 ("btn_h", "5", "tact switch total height, legs excluded"),
 ("btn_body", "6", "tact switch body, square"),
 ("cap_d", "8.4", "tare cap diameter"), ("cap_clr", "0.35", "cap to hole, radial"),
 ("cap_cone", "1.3", "45 degree cone that keeps the cap captive"),
 ("cap_proud", "1", "cap proud of the wall"),
 ("key_dp", "0.5", "depth of the power symbol engraved in the cap"),
 ("btn_depth", "8", "wall inner face to switch back"),
 ("sb_z", "6", "switch bracket underside (top of its pad)"), ("sb_clr", "0.3", "switch to bracket and bracket to guides, each side"),
 ("sb_cheek", "2", "bracket cheek thickness: leaves 1.4 beside the slots for the legs"), ("sb_adj", "0.8", "bracket slides this far each way to set the button feel"),
 ("sb_hw", "btn_body/2 + sb_clr + sb_cheek", "bracket half width"),
 ("sb_yb", "-(B/2 - wall) + btn_depth", "switch back, front of the bracket plate"), ("sb_ys", "sb_yb + 8", "bracket screw"),
 # feet
 ("feet_xy", "32", "feet positions"), ("feet_d", "10.5", "feet pocket diameter"), ("feet_dp", "0.5", "feet pocket depth"), ("mark_dp", "0.8", "depth of the engraved logo"),
]

# Looser fits for parts made by a printing service (+-0.2 to 0.3 mm). Applied on export, see export.py.
# fl_clr and fl_t change together, so the board stays where it is. Resin can't take heat-set inserts: its holes are for gluing them in.
_SERVICE = ["fit=0.4 mm", "fl_clr=0.25 mm", "fl_t=1 mm", "win_clr=0.35 mm", "cap_clr=0.45 mm", "sb_clr=0.4 mm", "mag_d=4.4 mm", "mag_h=1.8 mm"]
LOGO, LOGO_Y = json.loads((pathlib.Path(__file__).parent / "logo.json").read_text()), -15
FINISHES = {"nylon": _SERVICE, "resin": _SERVICE + ["insert_d=4.8 mm"]}

S = []
def cmd(c, **p): S.append({"command": c, "params": p})
def e(v): return v if isinstance(v, str) else repr(v)
def d(a, b): return f"({e(b)}) - ({e(a)})"

def box(name, x, y, z, op="new", body=None, on=None):
    p = dict(corner=[e(x[0]), e(y[0]), e(z[0])], length=d(*x), width=d(*y), height=d(*z), operation=op, name=name)
    if body: p["body_name"] = body
    if on: p["targets"] = [on]
    cmd("solid.box", **p)

def cyl(name, dia, x, y, z, op="new", body=None, on=None, axis="Z", h=None):
    """z = (from, to) for a Z cylinder; for another axis z is the base height and h the length."""
    p = dict(diameter=e(dia), operation=op, name=name)
    if axis == "Z": p.update(base=[e(x), e(y), e(z[0])], height=d(*z))
    else: p.update(base=[e(x), e(y), e(z)], height=e(h), axis=axis)
    if body: p["body_name"] = body
    if on: p["targets"] = [on]
    cmd("solid.cylinder", **p)

def poly(name, pts, z, op="cut", on=None, body=None):
    """Extruded polygon, points may be expressions."""
    cmd("sketch.create", plane="XY", offset=e(z[0]), name=name + "Sk")
    cmd("sketch.line", points=[[e(a), e(b)] for a, b in pts], closed=True)
    cmd("sketch.finish")
    p = dict(distance=d(*z), operation=op, name=name)
    if on: p["targets"] = [on]
    if body: p["body_name"] = body
    cmd("solid.extrude", **p)

def headpocket(name, x1, x2, z, on):
    """Pill-shaped pocket for a steel plate and two M4 socket heads. Its round ends are centred on the screws, at x1 and x2."""
    box(name + "Mid", (x1, x2), ("-cbore_w/2", "cbore_w/2"), z, "cut", on=on)
    for n, x in (("A", x1), ("B", x2)): cyl(name + n, "cbore_w", x, 0, z, "cut", on=on)

def keyhole(name, x, y, z, on):
    """12-sided hole, key_d across flats. A true 2.5 mm circle exports as very short segments that make some printers stutter."""
    r = "(key_d/2/cos(15 deg))"
    poly(name, [(f"({e(x)}) + {r}*{math.cos(math.radians(a)):.6f}", f"({e(y)}) + {r}*{math.sin(math.radians(a)):.6f}") for a in range(15, 375, 30)], z, "cut", on)

def slot(name, x, y, dia, ext, z, on):
    """Hole stretched along x by ext each way (box plus two cylinders)."""
    X = f"({e(x)})"
    box(name + "Mid", (f"{X}-{ext}", f"{X}+{ext}"), (f"({e(y)})-{dia}/2", f"({e(y)})+{dia}/2"), z, "cut", on=on)
    cyl(name + "A", dia, f"{X}-{ext}", y, z, "cut", on=on)
    cyl(name + "B", dia, f"{X}+{ext}", y, z, "cut", on=on)

def fillet(name, pts, r, body): cmd("solid.fillet", edges=pts, radius=e(r), body=body, name=name)
def chamfer(name, pts, r, body): cmd("solid.chamfer", edges=pts, distance=e(r), body=body, name=name)
def corners(h, z): return [[sx*h, sy*h, z] for sx in (1, -1) for sy in (1, -1)]
SIGNS = [(1, 1), (-1, 1), (-1, -1), (1, -1)]

def params(ps):
    for n, x, c in ps: cmd("parameters.add", name=n, expression=x if not x.replace('.', '').replace('-', '').isdigit() else x + " mm", unit="mm", comment=c)

def write(path): pathlib.Path(path).write_text(json.dumps({"commands": S}, indent=1) + "\n")

# ------------------------------------------------------------------------------------------ model

def insert_hole(name, x, y, top, on):
    """Hole for a heat-set insert, from above, with a 45 degree chamfer at the mouth. top: the surface it starts from."""
    cyl(name, "insert_d", x, y, (f"{top} - insert_h", f"{top} + 1"), "cut", on=on)
    cmd("solid.cone", base=[e(x), e(y), f"{top} - insert_ch"], axis="Z", radius="insert_d/2", top_radius="insert_d/2 + insert_ch + 0.2", height="insert_ch + 0.2", operation="cut", targets=[on], name=name + "Chamfer")

def flare(name, dia, x, y, on):
    """45 degree cone round the foot of a post or boss."""
    cmd("solid.cone", base=[e(x), e(y), "floor_t"], axis="Z", radius=f"({e(dia)})/2 + flare", top_radius=f"({e(dia)})/2", height="flare", operation="join", targets=[on], name=name)

def gusset(name, plane, off, wall, sign, on, upright=False):
    """Triangle from the floor up a wall. plane XZ: on an X wall, centred on y = off. plane YZ: on a Y wall, centred on x = off."""
    z0, z1 = "floor_t - 0.5", "wall_z - 3"
    foot, top = ("up_d + 0.9", "up_d") if upright else ("gus_d", "0.8")   # upright: constant depth, with a small sloped foot
    side = [(foot, z0), (foot, "floor_t + rib_t")] + ([(top, "floor_t + rib_t + 0.9")] if upright else []) + [(top, z1), ("0", f"{z1} + {top}")]
    pts = [(f"{sign}*(({wall}) + 0.3)", z0)] + [(f"{sign}*(({wall}) - ({a}))", h) for a, h in side] + [(f"{sign}*(({wall}) + 0.3)", f"{z1} + {top}")]
    cmd("sketch.create", plane=plane, offset=f"{off} - rib_w/2", name=name + "Sk")
    # XZ: sketch y = -z. YZ: sketch x = y, y = z
    cmd("sketch.line", points=[[a, f"-({z})"] if plane == "XZ" else [a, z] for a, z in pts], closed=True)
    cmd("sketch.finish")
    cmd("solid.extrude", distance="rib_w", operation="join", targets=[on], name=name)

def stiffeners(b, hi):
    """Floor ribs, and gussets on the walls. They stay out of the battery bay, the button's path and the board's pin rows."""
    rib = ("floor_t - 0.5", "floor_t + rib_t"); end = f"{hi} + 0.3"; s = "bat_y + bat_W/2 + 0.5"
    # two long ribs beside the load cell, wall to wall. The south one carries on the battery bay's rib, at its height
    box("RibS", (f"-({end})", end), (s, s + " + rib_w"), ("floor_t - 0.5", "floor_t + bat_rib"), "join", on=b)
    box("Spine", (f"-({end})", "bat_x + bat_L/2 + 2.6"), (s, s + " + rib_w"), ("floor_t - 0.5", "floor_t + spine_h"), "join", on=b)
    box("RibN", (f"-({end})", end), ("10 - rib_w", 10), rib, "join", on=b)
    # cross ribs: through the overload stop to the button's pad, through a tray boss between the two rows of pins, and beyond the board
    box("RibStop", ("bstop_x - rib_w/2", "bstop_x + rib_w/2"), ("sb_ys + 4", 10), rib, "join", on=b)
    box("RibBoss", ("tb_bx - rib_w/2", "tb_bx + rib_w/2"), ("10 - rib_w", end), rib, "join", on=b)
    box("RibEast", ("post_xy - post_d/2 + 0.8 - rib_w/2", "post_xy - post_d/2 + 0.8 + rib_w/2"), (f"-({end})", end), rib, "join", on=b)
    # the load cell's wires pass under the front edge of the board, along the rib: a gap for them in the cross rib
    box("WireGap", ("tb_bx - 2", "tb_bx + 2"), (10.01, 14.2), ("floor_t", "floor_t + rib_t + 1"), "cut", on=b)
    # water: small gaps at floor level join the bays, and each group of bays has a hole
    for n, X, Y in (("A", ("bstop_x - 2", "post_xy - 2"), (6.5, 8)), ("B", ("post_xy - 5", "post_xy - 1"), (12, 13.5)), ("C", ("post_xy - 5", "post_xy - 1"), (-20, -18.5)), ("D", ("bstop_x - 2", "bstop_x + 2"), (-13.5, -12))):
        box(f"Weep{n}", X, Y, ("floor_t", "floor_t + 1.2"), "cut", on=b)
    for n, x, y in (("Battery", 14.5, -33), ("Cell", 8, 0), ("Mcu", -20, 23), ("Adc", 12, 23)): cyl(f"Drain{n}", "drain_d", x, y, (-1, "floor_t + 1"), "cut", on=b)
    gusset("GusEastS", "XZ", s + " + rib_w/2", hi, 1, b); gusset("GusEastN", "XZ", "10 - rib_w/2", hi, 1, b); gusset("GusWest", "XZ", s + " + rib_w/2", hi, -1, b)
    gusset("GusSouth", "YZ", "13", hi, -1, b)
    # the board sits 2 mm from the +Y wall: a shallow upright instead of a gusset
    gusset("UprightN", "YZ", "tb_bx", hi, 1, b, upright=True)

def clip(name, x, y, along, on, h="clip_h"):
    """Two fingers with 45 degree lips. The wires run along X or Y."""
    l = "(clip_w - clip_m)/2"; z = f"floor_t + {h}"
    prof = [("clip_w/2 + clip_t", "floor_t - 0.5"), ("clip_w/2", "floor_t - 0.5"), ("clip_w/2", z), (f"clip_w/2 - {l}", f"{z} + {l}"), (f"clip_w/2 - {l}", f"{z} + {l} + 0.4"),
            ("clip_w/2 + 0.4", f"{z} + 2*{l} + 0.8"), ("clip_w/2 + clip_t", f"{z} + 2*{l} + 0.8")]
    for n, sg in (("A", 1), ("B", -1)):
        c = x if along == "Y" else y
        pts = [(f"({e(c)}) + {sg}*({a})", h) for a, h in prof]
        cmd("sketch.create", plane="XZ" if along == "Y" else "YZ", offset=f"({e(y if along == 'Y' else x)}) - 2", name=f"{name}{n}Sk")
        cmd("sketch.line", points=[[a, f"-({h})"] if along == "Y" else [a, h] for a, h in pts], closed=True)
        cmd("sketch.finish")
        cmd("solid.extrude", distance=4, operation="join", targets=[on], name=name + n)

# button and battery leads: past the battery bay, then round the free end of the load cell to the electronics
CLIPS = [("ClipBattery", 13.7, -17, "Y"), ("ClipSouth", 28, -16.5, "X"), ("ClipEast", "B/2 - wall - 4.8", 0, "Y"), ("ClipNorth", "B/2 - wall - 4.8", 17, "Y")]

def base():
    b = "Base"; hi = "B/2 - wall"
    box("BaseBlock", ("-B/2", "B/2"), ("-B/2", "B/2"), (0, "wall_z"), body=b)
    # the corner posts are carved out of the pocket, so the wall, the post and the floor blend in one unbroken radius
    box("BasePocketTool", (f"-({hi})", hi), (f"-({hi})", hi), ("floor_t", "wall_z + 5"), body="PocketTool")
    Z = ("floor_t - 1", "wall_z + 6"); lo, out = "post_xy - post_d/2", f"{hi} + 1"
    for i, (sx, sy) in enumerate(SIGNS, 1):
        side = lambda s, a: (a, out) if s > 0 else (f"-({out})", f"-({a})")
        cyl(f"Post{i}", "post_d", f"{sx}*post_xy", f"{sy}*post_xy", Z, "cut", on="PocketTool")
        box(f"PostWeb{i}A", side(sx, lo), side(sy, "post_xy"), Z, "cut", on="PocketTool")
        box(f"PostWeb{i}B", side(sx, "post_xy"), side(sy, lo), Z, "cut", on="PocketTool")
    fillet("PostToWall", [[sx * a, sy * b_, 12] for sx, sy in SIGNS for a, b_ in ((34, 43.5), (43.5, 34))], "post_r", "PocketTool")
    fillet("BasePocketFloor", [[0, -43.5, 2.5]], "floor_r", "PocketTool")
    # the USB part's flange needs the square corner beside the window, above the sill
    box("FlangeRoom", (f"-({hi})", f"-({hi}) + post_r + 0.5"), (f"{lo} - post_r - 0.5", lo), ("tray_z - 0.5", "wall_z + 5"), "join", on="PocketTool")
    cmd("solid.combine", target=b, tools=["PocketTool"], operation="cut", name="BasePocket")
    stiffeners(b, hi)
    # fixed end of the cell
    box("Pedestal", ("-(beam_L/2 + end_ext)", "-(beam_L/2) + clamp_fix"), (-10, 10), ("floor_t - 0.5", "beam_z0"), "join", on=b)
    # a 45 degree slope closes the end of the inner screw's recess. It runs midway between the recess and the
    # cell's coating, which starts 17 mm from the cell's end and hangs 1.1 mm below the cell. On XZ, sketch y = -z.
    px, z0, z1 = "-(beam_L/2) + clamp_fix", "floor_t - 0.5", "beam_z0"
    cmd("sketch.create", plane="XZ", offset="-10", name="PedSlopeSk")
    cmd("sketch.line", points=[[e(x), f"-({z})"] for x, z in ((px + " - 0.5", z0), (px + " - 0.5", z1), (px, z1), (f"{px} + ({z1}) - ({z0})", z0))], closed=True)
    cmd("sketch.finish")
    cmd("solid.extrude", distance=20, operation="join", targets=[b], name="PedSlope")
    headpocket("FixCbore", "-(beam_L/2) + hole_a", "-(beam_L/2) + hole_b", (-1, "cbore_h"), b)
    for n, a in (("Outer", "hole_a"), ("Inner", "hole_b")):
        x = f"-(beam_L/2) + {a}"
        slot(f"FixHole{n}", x, 0, "m4_clear", "cell_tol", ("cbore_h - 0.5", "beam_z0 + 1"), b)
    # overload stops: corner posts merged into the wall corners, and a boss under the load end
    for i, (sx, sy) in enumerate(SIGNS, 1):
        cyl(f"PostTop{i}", "post_d", f"{sx}*post_xy", f"{sy}*post_xy", ("wall_z - 1", "post_z"), "join", on=b)
        insert_hole(f"PostInsert{i}", f"{sx}*post_xy", f"{sy}*post_xy", "post_z", b)
        keyhole(f"PostKey{i}", f"{sx}*post_xy", f"{sy}*post_xy", (-1, "post_z - insert_h + 0.5"), b)
    flare("BeamStopFlare", 9, "bstop_x", 0, b)
    cyl("BeamStop", 9, "bstop_x", 0, ("floor_t - 0.5", "bstop_z"), "join", on=b)
    insert_hole("BeamStopInsert", "bstop_x", 0, "bstop_z", b)
    keyhole("BeamStopKey", "bstop_x", 0, (-1, "bstop_z - insert_h + 0.2"), b)
    # tray window in the -X wall (open at the top: no bridge) and tray bosses
    box("TrayWindow", ("-B/2 - 1", "-B/2 + wall + 0.5"), ("brd_y - win_w/2", "brd_y + win_w/2"), ("tray_z", "wall_z + 1"), "cut", on=b)
    for n, x, y in (("A", "tb_ax", "tb_ay"), ("B", "tb_bx", "brd_y")):
        flare(f"TrayBoss{n}Flare", "boss_d", x, y, b)
        cyl(f"TrayBoss{n}", "boss_d", x, y, ("floor_t - 0.5", "tray_z"), "join", on=b)
        if n == "A": insert_hole("TrayInsertA", x, y, "tray_z", b)
        else: cyl("TrayInsertB", "pilot_d", x, y, ("tray_z - insert_h", "tray_z + 1"), "cut", on=b)
    # LiPo pocket: ribs on three sides, open toward the button for the lead
    x0, x1, y0, y1 = "bat_x - bat_L/2 - 0.5", "bat_x + bat_L/2 + 0.5", "bat_y - bat_W/2 - 0.5", "bat_y + bat_W/2 + 0.5"
    box("BatRibN", (x0 + " - rib_w", x1), (y1, y1 + " + rib_w"), ("floor_t - 0.5", "floor_t + bat_rib"), "join", on=b)
    box("BatRibE", (x1, x1 + " + rib_w"), (y0 + " + 8", y1 + " + rib_w"), ("floor_t - 0.5", "floor_t + bat_rib"), "join", on=b)
    box("BatRibW", (x0 + " - rib_w", x0), (y0 + " + 8", y1 + " + rib_w"), ("floor_t - 0.5", "floor_t + bat_rib"), "join", on=b)
    for i in (-1, 0, 1): box(f"BatPad{i + 2}", (f"bat_x + {13 * i} - 3", f"bat_x + {13 * i} + 3"), ("bat_y - bat_W/2 + 1", "bat_y + bat_W/2 - 1"), ("floor_t - 0.5", "floor_t + bat_lift"), "join", on=b)
    # cable-tie anchor for the load-cell lead
    box("TieAnchor", (-39.5, -34.5), (-4, 4), ("floor_t - 0.5", "floor_t + 4.5"), "join", on=b)
    box("TieTunnel", (-41, -33), (-1.75, 1.75), ("floor_t + 1", "floor_t + 3"), "cut", on=b)
    # tare button: conical hole and switch holder
    cyl("CapHole", "cap_d + 2*cap_clr", "btn_x", "-B/2 - 1", "btn_z", "cut", on=b, axis="Y", h="wall + 2")
    cmd("solid.cone", base=["btn_x", "-(B/2 - wall) - cap_cone", "btn_z"], axis="Y",
        radius="cap_d/2 + cap_clr", top_radius="cap_d/2 + cap_clr + cap_cone + 0.01", height="cap_cone + 0.01", operation="cut", targets=[b], name="CapSeat")
    # pad and guides for the screw-in switch bracket. The space between wall and pad must stay longer than the cap's shaft and flange.
    box("SwPad", ("btn_x - sb_hw - sb_clr - 1.6", "btn_x + sb_hw + sb_clr + 1.6"), ("sb_yb - 1.5", "sb_ys + 4.5"), ("floor_t - 0.5", "sb_z"), "join", on=b)
    for s, x0, x1 in (("L", "btn_x - sb_hw - sb_clr - 1.6", "btn_x - sb_hw - sb_clr"), ("R", "btn_x + sb_hw + sb_clr", "btn_x + sb_hw + sb_clr + 1.6")):
        box(f"SwGuide{s}", (x0, x1), ("sb_yb - 1.5", "sb_ys + 4.5"), ("sb_z - 0.5", "sb_z + 2"), "join", on=b)
    insert_hole("SwInsert", "btn_x", "sb_ys", "sb_z", b)
    for n, x, y, along in CLIPS: clip(n, x, y, along, b, "clip_hn" if n == "ClipNorth" else "clip_h")
    for i, (sx, sy) in enumerate(SIGNS, 1):
        cyl(f"FootPocket{i}", "feet_d", f"{sx}*feet_xy", f"{sy}*feet_xy", (-1, "feet_dp"), "cut", on=b)
    fillet("BaseCorners", corners(46, 10), "R_plat - skirt_t - gap_r", b)
    chamfer("BaseTaper", [[0, -46, 0]], "foot_c", b)
    # the logo engraved in the underside (logo.json, from logo.py), mirrored so it reads from below, clear of the feet and the holes
    cmd("sketch.create", plane="XY", offset="-0.2 mm", name="LogoSk")
    for ring in (r for shape in LOGO["shapes"] for r in shape): cmd("sketch.line", points=[[-x, y + LOGO_Y] for x, y in ring], closed=True)
    cmd("sketch.finish")
    cmd("solid.extrude", distance="mark_dp + 0.2 mm", operation="cut", targets=[b], name="Logo")

def tray():
    t = "Tray"
    xf0, xf1 = "-B/2", "-B/2 + wall + fl_clr"            # face plate, outer face to flange front
    xf2 = f"{xf1} + fl_t"
    hw = "(win_w/2 - win_clr)"; fw = "(win_w/2 + fl_ovl)"
    box("TrayPlate", (xf1, "ads_x1 + board_clr + 1.5"), (f"brd_y - {fw}", f"brd_y + {fw}"), ("tray_z", "tray_z + tray_t"), body=t)
    box("TrayFlange", (xf1, xf2), (f"brd_y - {fw}", f"brd_y + {fw}"), ("tray_z", "wall_z - 0.2"), "join", on=t)
    box("TrayFace", (xf0, f"{xf1} + 0.5"), (f"brd_y - {hw}", f"brd_y + {hw}"), ("tray_z", "wall_z - 0.2"), "join", on=t)
    # ears on the two bosses
    box("TrayEarA", ("tb_ax - boss_d/2", "tb_ax + boss_d/2"), ("tb_ay - boss_d/2", f"brd_y - {fw} + 1"), ("tray_z", "tray_z + tray_t"), "join", on=t)
    box("TrayEarB", ("ads_x1", "tb_bx + boss_d/2"), ("brd_y - boss_d/2", "brd_y + boss_d/2"), ("tray_z", "tray_z + tray_t"), "join", on=t)
    for n, x, y in (("A", "tb_ax", "tb_ay"), ("B", "tb_bx", "brd_y")):
        cyl(f"TrayHole{n}", "m3_clear", x, y, ("tray_z - 1", "tray_z + tray_t + 1"), "cut", on=t)
    # board cradle
    for n, y in (("S", "brd_y - 4"), ("N", "brd_y + 4")):
        box(f"Rail{n}", (f"{xf2} - 0.5", "brd_x1 + 0.3"), (f"{y} - 1", f"{y} + 1"), ("tray_z + tray_t - 0.5", "pm_z"), "join", on=t)
    zt = ("tray_z", "ads_z - 0.5")
    box("SideS", ("tb_ax + boss_d/2 - 0.3", "brd_x1 - 1"), ("brd_y - pm_W/2 - board_clr - 1.5", "brd_y - pm_W/2 - board_clr"), zt, "join", on=t)
    box("SideN", ("brd_x0 + 9", "brd_x1 - 1"), ("brd_y + pm_W/2 + board_clr", "brd_y + pm_W/2 + board_clr + 1.5"), zt, "join", on=t)
    box("EndStop", ("ads_x1 + board_clr", "ads_x1 + board_clr + 1.5"), ("brd_y - 6", "brd_y + 6"), ("tray_z", "ads_z + pcb_t"), "join", on=t)
    box("EndStopMcu", ("brd_x1 + 0.1", "ads_x1 + board_clr + 0.5"), ("brd_y - 6", "brd_y + 6"), zt, "join", on=t)
    box("UsbOpening", ("-B/2 - 1", f"{xf2} + 0.1"), ("brd_y - usb_w/2", "brd_y + usb_w/2"), ("usb_z - usb_h/2", "usb_z + usb_h/2"), "cut", on=t)
    fillet("UsbCorners", [[-44, 23 + a*6.25, 12.6 + b*3.5] for a in (1, -1) for b in (1, -1)], "usb_r", t)

PCB_OUTLINE = [(-42.1, 33.4), (-33.2, 33.4), (-33.2, 41.5), (33.4, 41.5), (33.4, 9.1), (22.4, 9.1), (22.4, 11), (-32.2, 11), (-32.2, 6.6), (-42.1, 6.6)]   # as in ../pcb/build.py
PCB_PARAMS = [
 ("cb_z", "tray_z", "carrier board underside, on the tray bosses"), ("cb_t", "1.6", "carrier board thickness"),
 ("cb_pm_z", "cb_z + cb_t + hdr_h", "module undersides"), ("cb_usb_z", "cb_pm_z + pm_pcb_t + usb_c", "USB-C centre height"),
 ("cb_ads_x0", "1", "ADC module, USB side"), ("cb_tail", "1.5", "solder tails under the board"), ("face_t", "2", "face plate foot on the board"),
]

def usb_face():
    """Carrier-board build: the USB face plate, held by the screw at tray boss A."""
    t = "UsbFace"
    xf1 = "-B/2 + wall + fl_clr"; xf2 = f"{xf1} + fl_t"; hw = "(win_w/2 - win_clr)"; fw = "(win_w/2 + fl_ovl)"
    box("FaceFlange", (xf1, xf2), (f"brd_y - {fw}", f"brd_y + {fw}"), ("tray_z", "wall_z - 0.2"), body=t)
    box("FacePlate", ("-B/2", f"{xf1} + 0.5"), (f"brd_y - {hw}", f"brd_y + {hw}"), ("tray_z", "wall_z - 0.2"), "join", on=t)
    box("FaceRib", (xf1, xf2), ("tb_ay - 3.4", "brd_y - 9"), ("cb_z + cb_t", "cb_z + cb_t + 7"), "join", on=t)
    box("FaceFoot", (xf1, "tb_ax + 3.5"), ("tb_ay - 3.4", "tb_ay + 3.4"), ("cb_z + cb_t", "cb_z + cb_t + face_t"), "join", on=t)
    cyl("FaceHole", "m3_clear", "tb_ax", "tb_ay", ("cb_z", "cb_z + cb_t + face_t + 1"), "cut", on=t)
    box("FaceOpening", ("-B/2 - 1", f"{xf2} + 0.1"), ("brd_y - usb_w/2", "brd_y + usb_w/2"), ("cb_usb_z - usb_h/2", "cb_usb_z + usb_h/2"), "cut", on=t)
    fillet("FaceCorners", [[-44, 23 + a*6.25, 12.7 + b*3.5] for a in (1, -1) for b in (1, -1)], "usb_r", t)

def carrier_refs():
    """The carrier board and what sits on it, for fit checks only."""
    poly("REF_Board", PCB_OUTLINE, ("cb_z", "cb_z + cb_t"), "new", body="REF_Carrier_PCB")
    for n, x, y in (("A", "tb_ax", "tb_ay"), ("B", "tb_bx", "brd_y")):
        cyl(f"REF_BoardHole{n}", 3.2, x, y, ("cb_z - 1", "cb_z + cb_t + 1"), "cut", on="REF_Carrier_PCB")
        z = "cb_z + cb_t + face_t" if n == "A" else "cb_z + cb_t"
        cyl(f"REF_M3{n}Head", 5.5, x, y, (z, z + " + 3"), body=f"REF_M3_{n}")
        cyl(f"REF_M3{n}Shank", 2.9 if n == "A" else 2.5, x, y, ("tray_z - 3", z + " + 0.1"), "join", on=f"REF_M3_{n}")
    box("REF_Mcu", ("-42", "-42 + pm_L"), ("brd_y - pm_W/2", "brd_y + pm_W/2"), ("cb_pm_z", "cb_pm_z + pm_pcb_t"), body="REF_MCU")
    box("REF_Usb", ("-42 - usb_over", "-35.5"), ("brd_y - 4.47", "brd_y + 4.47"), ("cb_pm_z + pm_pcb_t", "cb_pm_z + pm_pcb_t + 3.2"), body="REF_USBC")
    box("REF_Ads", ("cb_ads_x0", "cb_ads_x0 + ads_L"), ("brd_y - ads_W/2", "brd_y + ads_W/2"), ("cb_pm_z", "cb_pm_z + pcb_t"), body="REF_ADC")
    box("REF_AdsParts", ("cb_ads_x0 + 2", "cb_ads_x0 + 21.5"), ("brd_y - 5", "brd_y + 5"), ("cb_pm_z + pcb_t", "cb_pm_z + pcb_t + 4"), body="REF_ADC_Parts")
    for n, y in (("S", "brd_y - 7.62"), ("N", "brd_y + 7.62")):
        for m, a, b in (("Mcu", -42, "-9.2"), ("Ads", "cb_ads_x0 + 0.3", "cb_ads_x0 + ads_L - 0.3")):
            box(f"REF_{m}Hdr{n}", (a, b), (y + " - 1.27", y + " + 1.27"), ("cb_z + cb_t", "cb_pm_z"), body=f"REF_{m}Header{n}")
            box(f"REF_{m}Tail{n}", (a, b), (y + " - 0.8", y + " + 0.8"), ("cb_z - cb_tail", "cb_z"), body=f"REF_{m}Tails{n}")
    # JST PH side-entry headers with their plugs in (9.6 x 4.8 mm, from JST's drawing), the solder tails, and the way each plug slides out
    for n, y0, y1 in (("Cell", 16.5, 26.4), ("LiPo", 9.55, 15.45), ("Tare", 27.45, 33.35)):
        box(f"REF_Plug{n}", (25.25, 34.85), (y0, y1), ("cb_z + cb_t", "cb_z + cb_t + 4.8"), body=f"REF_Plug_{n}")
        box(f"REF_PlugWay{n}", (34.86, 39.7), (y0 + 0.05, y1 - 0.05), ("cb_z + cb_t + 0.15", "cb_z + cb_t + 4.65"), body=f"REF_PlugWay_{n}")
        box(f"REF_PlugTail{n}", (26.1, 27.1), (y0 + 1.5, y1 - 1.5), ("cb_z - 1.8", "cb_z"), body=f"REF_PlugTails_{n}")
    box("REF_R1", (3, 10.6), (36.75, 39.25), ("cb_z + cb_t", "cb_z + cb_t + 2.5"), body="REF_Resistor")
    box("REF_Caps", (13.2, 25.3), (35.7, 38.3), ("cb_z + cb_t", "cb_z + cb_t + 6"), body="REF_Capacitors")

def carrier():
    c = "Carrier"; z = ("beam_z1", "plat_z0")
    box("CarrierPlate", ("-car_half", "car_half"), ("-car_half", "car_half"), z, body=c)
    fillet("CarrierCorners", corners(30.6, 21), 4, c)
    box("CarrierSlot", ("-car_half - 1", "beam_L/2 - clamp_L"), ("-car_slot", "car_slot"), ("beam_z1 - 1", "plat_z0 + 1"), "cut", on=c)
    box("CarrierRib", ("beam_L/2 - clamp_L", "car_half"), ("-beam_W/2", "beam_W/2"), ("plat_z0 - 1", "plat_z0 + rib_h - rib_clr"), "join", on=c)
    headpocket("LoadCbore", "beam_L/2 - hole_b", "beam_L/2 - hole_a", ("beam_z1 + seat_load", "plat_z0 + rib_h + 1"), c)
    for n, a in (("Outer", "hole_a"), ("Inner", "hole_b")):
        x = f"beam_L/2 - {a}"
        slot(f"LoadHole{n}", x, 0, "m4_clear", "cell_tol", ("beam_z1 - 1", "beam_z1 + seat_load + 0.5"), c)
    for i, (sx, sy) in enumerate(SIGNS, 1):
        cyl(f"CarrierMag{i}", "mag_d", f"{sx}*mag_xy", f"{sy}*mag_xy", ("plat_z0 - mag_h", "plat_z0 + 1"), "cut", on=c)

def platter():
    p = "Platter"; h = "P/2 - skirt_t"
    box("PlatterBlock", ("-P/2", "P/2"), ("-P/2", "P/2"), ("skirt_z", "plat_z1"), body=p)
    fillet("PlatterCorners", corners(50, 20), "R_plat", p)
    box("PlatterPocketTool", (f"-({h})", h), (f"-({h})", h), ("skirt_z - 5", "plat_z0"), body="PocketTool2")
    fillet("PlatterPocketCorners", corners(48, 20), "R_plat - skirt_t", "PocketTool2")
    cmd("solid.combine", target=p, tools=["PocketTool2"], operation="cut", name="PlatterPocket")
    fo, fi = "(car_half + fit + frame_t)", "(car_half + fit)"
    fz = ("plat_z0 - frame_h", "plat_z0 + 0.5")
    for n, X, Y in (("E", (fi, fo), (f"-{fo}", fo)), ("W", (f"-{fo}", f"-{fi}"), (f"-{fo}", fo)),
                    ("N", (f"-{fo}", fo), (fi, fo)), ("S", (f"-{fo}", fo), (f"-{fo}", f"-{fi}"))):
        box(f"Frame{n}", X, Y, fz, "join", on=p)
    box("RibSlot", ("beam_L/2 - clamp_L - fit", "car_half + fit"), ("-beam_W/2 - fit", "beam_W/2 + fit"), ("plat_z0 - 1", "plat_z0 + rib_h"), "cut", on=p)
    for i, (sx, sy) in enumerate(SIGNS, 1):
        cyl(f"PlatterMag{i}", "mag_d", f"{sx}*mag_xy", f"{sy}*mag_xy", ("plat_z0 - 1", "plat_z0 + mag_h"), "cut", on=p)
    cyl("MatRecess", "mat_d + 2*mat_clr", 0, 0, ("plat_z1 - mat_dp", "plat_z1 + 1"), "cut", on=p)
    chamfer("MatRecessEdge", [[45.3, 0, 30]], "mat_c", p)
    chamfer("PlatterEdge", [[0, -50, 27.5]], "edge_c", p)

def tare_cap():
    c = "TareCap"; yi = "-(B/2 - wall)"
    y0 = "-B/2 - cap_proud"; yc = f"{yi} - cap_cone"
    cyl("CapShaft", "cap_d", "btn_x", y0, "btn_z", body=c, axis="Y", h=f"({yc}) - ({y0}) + 0.01")
    cmd("solid.cone", base=["btn_x", yc, "btn_z"], axis="Y", radius="cap_d/2", top_radius="cap_d/2 + cap_cone", height="cap_cone", operation="join", targets=[c], name="CapCone")
    cyl("CapFlange", "cap_d + 2*cap_cone", "btn_x", f"{yi} - 0.01", "btn_z", "join", on=c, axis="Y", h=0.81)
    cyl("CapTail", 5, "btn_x", f"{yi} + 0.5", "btn_z", "join", on=c, axis="Y", h="btn_depth - btn_h - 0.1 - 0.5")
    # the simplified logo (logo.json, from logo.py) is the power symbol, engraved in the face. On XZ, sketch y = -z and the plane faces the inside
    cmd("sketch.create", plane="XZ", offset="-(B/2 + cap_proud + 0.2 mm)", name="KeySk")
    for ring in LOGO["key"]: cmd("sketch.line", points=[[f"btn_x + {x}", f"-(btn_z + {y})"] for x, y in ring], closed=True)
    cmd("sketch.finish")
    cmd("solid.extrude", distance="key_dp + 0.2 mm", operation="cut", targets=[c], name="KeySymbol")

def switch_bracket():
    """Holds the tact switch: solder it in on the bench, slide it forward against the cap, tighten one M3 x 6."""
    t = "SwitchBracket"; L, R = "btn_x - sb_hw", "btn_x + sb_hw"; top = "btn_z + btn_body/2 + 1.3"
    box("SbPlate", (L, R), ("sb_yb", "sb_yb + 2"), ("sb_z", top), body=t)
    box("SbFoot", (L, R), ("sb_yb + 1", "sb_ys + 4"), ("sb_z", "sb_z + 2"), "join", on=t)
    box("SbLedge", (L, R), ("sb_yb - 2.5", "sb_yb + 0.5"), ("sb_z", "btn_z - btn_body/2 - 0.1"), "join", on=t)
    for s, x0, x1 in (("L", L, L + " + sb_cheek"), ("R", R + " - sb_cheek", R)):
        box(f"SbCheek{s}", (x0, x1), ("sb_yb - 2.5", "sb_yb + 0.5"), ("sb_z", top), "join", on=t)
    # the switch legs pass through two slots that run down through the foot, so they can be bent and soldered from behind
    for s, x in (("L", "btn_x - 3.05"), ("R", "btn_x + 3.05")):
        box(f"SbLegs{s}", (x + " - 0.95", x + " + 0.95"), ("sb_yb - 1.2", "sb_yb + 4.2"), ("btn_z - 3.1", "btn_z + 3.1"), "cut", on=t)
    X, z = "btn_x", ("sb_z - 1", "sb_z + 3")
    box("SbHoleMid", ("btn_x - m3_clear/2", "btn_x + m3_clear/2"), ("sb_ys - sb_adj", "sb_ys + sb_adj"), z, "cut", on=t)
    for s, y in (("A", "sb_ys - sb_adj"), ("B", "sb_ys + sb_adj")): cyl(f"SbHole{s}", "m3_clear", X, y, z, "cut", on=t)

def coupon():
    """20-minute test print: every fit in one small block."""
    c = "FitCoupon"; x0, y0 = 70, -20
    box("CouponBlock", (x0, x0 + 62), (y0, y0 + 16), (0, 7), body=c)
    cyl("CouponCbore", "cbore_w", x0 + 8, y0 + 8, ("7 - cbore_h + strip_t", 8), "cut", on=c)
    slot("CouponHole", x0 + 8, y0 + 8, "m4_clear", "cell_tol", (-1, 5), c)
    insert_hole("CouponInsert", x0 + 19, y0 + 8, "7", c)
    cyl("CouponPilot", "pilot_d", x0 + 19, y0 + 2.8, ("7 - insert_h", 8), "cut", on=c)
    cyl("CouponMagnet", "mag_d", x0 + 27, y0 + 8, ("7 - mag_h", 8), "cut", on=c)
    cyl("CouponCap", "cap_d + 2*cap_clr", x0 + 37, y0 + 8, (-1, 8), "cut", on=c)
    box("CouponUsb", (x0 + 46, f"{x0 + 46} + usb_h"), (f"{y0 + 8} - usb_w/2", f"{y0 + 8} + usb_w/2"), (-1, 8), "cut", on=c)
    box("CouponSwitch", (x0 + 56, x0 + 63), (f"{y0 + 8} - btn_body/2 - sb_clr", f"{y0 + 8} + btn_body/2 + sb_clr"), (3, 8), "cut", on=c)

def refs(stack=True):
    """Bought parts, for fit checks only. Not for printing."""
    box("REF_Cell", ("-beam_L/2", "beam_L/2"), ("-beam_W/2", "beam_W/2"), ("beam_z0", "beam_z1"), body="REF_LoadCell")
    for s in ("-", ""):
        for a in ("hole_a", "hole_b"):
            cyl(f"REF_CellTap{s}{a}", 3.3, f"{s}(beam_L/2 - {a})", 0, ("beam_z0 - 1", "beam_z1 + 1"), "cut", on="REF_LoadCell")
    box("REF_PotTop", (-12, 9), (-5, 5), ("beam_z1", "beam_z1 + 1.1"), body="REF_GaugeTop")
    box("REF_PotBot", (-12, 9), (-5, 5), ("beam_z0 - 1.1", "beam_z0"), body="REF_GaugeBottom")
    if stack: stack_refs()
    cyl("REF_MatDisc", "mat_d", 0, 0, ("plat_z1 - mat_dp", "plat_z1 - mat_dp + mat_t"), body="REF_Mat")
    box("REF_Bat", ("bat_x - bat_L/2", "bat_x + bat_L/2"), ("bat_y - bat_W/2", "bat_y + bat_W/2"), ("floor_t + bat_lift", "floor_t + bat_lift + bat_T"), body="REF_LiPo")
    box("REF_Joint", (36, 41.3), (-31, -11), ("floor_t", "floor_t + 6"), body="REF_LeadJoint")   # the plug pair, if the battery needs an extension lead
    box("REF_Sw", ("btn_x - btn_body/2", "btn_x + btn_body/2"), ("sb_yb - 3.5", "sb_yb"), ("btn_z - btn_body/2", "btn_z + btn_body/2"), body="REF_Switch")
    cyl("REF_SwStem", 3.4, "btn_x", "sb_yb - btn_h", "btn_z", "join", on="REF_Switch", axis="Y", h="btn_h - 3.5 + 0.1")
    for i, (sx, sz) in enumerate(SIGNS, 1):
        box(f"REF_SwLeg{i}", (f"btn_x + {sx*3.05} - 0.35", f"btn_x + {sx*3.05} + 0.35"), ("sb_yb - 0.1", "sb_yb + 3.5"), (f"btn_z + {sz*2.25} - 0.35", f"btn_z + {sz*2.25} + 0.35"), "join", on="REF_Switch")
    cyl("REF_SbHead", 5.5, "btn_x", "sb_ys", ("sb_z + 2", "sb_z + 5"), body="REF_M3_Bracket")
    cyl("REF_SbShank", 2.9, "btn_x", "sb_ys", ("sb_z - 4", "sb_z + 2.1"), "join", on="REF_M3_Bracket")
    for n, x, z in (("Fix", "-(beam_L/2) + (hole_a + hole_b)/2", ("cbore_h - strip_t", "cbore_h")), ("Load", "beam_L/2 - (hole_a + hole_b)/2", ("beam_z1 + seat_load", "beam_z1 + seat_load + strip_t"))):
        cyl(f"REF_Strip{n}1", "strip_w", f"{x} - (hole_b - hole_a)/2", 0, z, body=f"REF_Strip_{n}"); cyl(f"REF_Strip{n}2", "strip_w", f"{x} + (hole_b - hole_a)/2", 0, z, "join", on=f"REF_Strip_{n}"); box(f"REF_Strip{n}Mid", (f"{x} - (hole_b - hole_a)/2", f"{x} + (hole_b - hole_a)/2"), ("-strip_w/2", "strip_w/2"), z, "join", on=f"REF_Strip_{n}")
        for m, sg in (("A", "-"), ("B", "+")): cyl(f"REF_Strip{n}{m}", "m4_clear", f"{x} {sg} (hole_b - hole_a)/2", 0, (z[0] + " - 1", z[1] + " + 1"), "cut", on=f"REF_Strip_{n}")
    for i, (x, up) in enumerate((("-(beam_L/2 - hole_a)", 1), ("-(beam_L/2 - hole_b)", 1), ("beam_L/2 - hole_a", 0), ("beam_L/2 - hole_b", 0)), 1):
        n = f"REF_M4_{i}"
        if up:
            cyl(n + "Head", "shcs_head_d", x, 0, ("cbore_h - strip_t - shcs_head_h", "cbore_h - strip_t"), body=n)
            cyl(n + "Shank", 3.1, x, 0, ("cbore_h - strip_t - 0.1", "cbore_h - strip_t + shcs_L"), "join", on=n)
        else:
            cyl(n + "Head", "shcs_head_d", x, 0, ("beam_z1 + seat_load + strip_t", "beam_z1 + seat_load + strip_t + shcs_head_h"), body=n)
            cyl(n + "Shank", 3.1, x, 0, ("beam_z1 + seat_load + strip_t - shcs_L", "beam_z1 + seat_load + strip_t + 0.1"), "join", on=n)

def stack_refs():
    box("REF_Mcu", ("brd_x0", "brd_x1"), ("brd_y - pm_W/2", "brd_y + pm_W/2"), ("pm_z", "pm_z + pm_pcb_t"), body="REF_MCU")
    box("REF_Usb", ("brd_x0 - usb_over", "brd_x0 + 6.5"), ("brd_y - 4.47", "brd_y + 4.47"), ("pm_z + pm_pcb_t", "pm_z + pm_pcb_t + 3.2"), body="REF_USBC")
    for n, s in (("S", "-"), ("N", "+")):
        box(f"REF_Hdr{n}", ("brd_x0 + 2.5", "brd_x1"), (f"brd_y {s} 7.62 - 1.27", f"brd_y {s} 7.62 + 1.27"), ("pm_z + pm_pcb_t", "ads_z"), body=f"REF_Header{n}")
        box(f"REF_Pins{n}", ("brd_x0 + 3", "brd_x1 - 1"), (f"brd_y {s} 7.62 - 0.32", f"brd_y {s} 7.62 + 0.32"), ("ads_z + pcb_t", "stack_z"), body=f"REF_Pins{n}")
    box("REF_Ads", ("ads_x1 - ads_L", "ads_x1"), ("brd_y - ads_W/2", "brd_y + ads_W/2"), ("ads_z", "ads_z + pcb_t"), body="REF_ADC")
    for n, x, y in (("A", "tb_ax", "tb_ay"), ("B", "tb_bx", "brd_y")):
        cyl(f"REF_M3{n}Head", 5.5, x, y, ("tray_z + tray_t", "tray_z + tray_t + 3"), body=f"REF_M3_{n}")
        cyl(f"REF_M3{n}Shank", 2.9 if n == "A" else 2.5, x, y, ("tray_z + tray_t - 6 + 2", "tray_z + tray_t + 0.1"), "join", on=f"REF_M3_{n}")

PARAMS += [("tb_ax", "brd_x0 + 5", "tray boss A x"), ("tb_ay", "10", "tray boss A y"), ("tb_bx", "ads_x1 + board_clr + 1.5 + 3.9", "tray boss B x")]
PRINTED = {"Base": "#2b2a28", "Tray": "#2b2a28", "Carrier": "#8f8a82", "Platter": "#ece6da", "TareCap": "#b88a44", "SwitchBracket": "#8f8a82", "FitCoupon": "#8f8a82"}

if __name__ == "__main__":
    params(PARAMS)
    PCB = "--carrier" in sys.argv
    if PCB: params(PCB_PARAMS); PRINTED["UsbFace"] = PRINTED.pop("Tray")
    base(); usb_face() if PCB else tray(); carrier(); platter(); tare_cap(); switch_bracket(); coupon(); refs(not PCB)
    if PCB: carrier_refs()
    for b, col in PRINTED.items(): cmd("appearance.assign", bodies=[b], color=col)
    out = pathlib.Path(__file__).with_name("crema-carrier.batch.json" if PCB else "crema-open.batch.json"); write(out); print(out.name, len(S), "steps")
