"""Generates stack.svg, the stacked-board assembly drawing (third-angle projection, to scale).
Run: python3 stack.py
Render to PNG on macOS (qlmanage crops to a square, so use Chrome):
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --hide-scrollbars \
    --force-device-scale-factor=1.3 --window-size=1840,2120 --screenshot="$PWD/stack.png" "file://$PWD/stack.svg"

Views (third-angle: the plan sits above the front view, the right-hand view to its right):
  1. Plan: the assembly from above, with the jumpers and off-board wires.
  2. Front view: looking at the 3.3V/RAW row edge.
  3. Right-hand view: looking at the USB-C end.
  4. Detail A: the SuperMini on its own (ADS removed), every pin labelled.
"""
import os

S = 22.0                        # px per mm (all views)
P = 2.54                        # pin pitch, mm
ROW = 15.24                     # row spacing, mm
PRO_L, PRO_W, PRO_T = 33.0, 18.0, 1.0
ADS_L, ADS_W, ADS_T = 23.5, 18.5, 1.6
HDR_TOP = PRO_T + 2.5           # top of header plastic = underside of the ADS
ADS_TOP = HDR_TOP + ADS_T       # 5.1
PIN_TOP = ADS_TOP + 1.5         # 6.6
PIN_BOT = -2.5                  # below the Pro Micro (trim flush if you like)
USB_L, USB_W, USB_H = 7.5, 9.0, 3.2
USB_OVER = 10 / S               # how far the USB-C shell overhangs the board end, mm

INK, MUTED, PAPER, LINE = "#1F1713", "#6B5D53", "#F7F3EC", "#B8AEA4"
RED, BLK, GRN, PUR, GOLD = "#D62828", "#111111", "#2E9E5B", "#6A2C91", "#C9A24A"
PRO_FILL, PRO_EDGE = "#14243A", "#0A1424"
ADS_FILL, ADS_EDGE = "#7B3FA8", "#4B1F70"
USB_FILL = "#B9C2CC"

# Pin data, index 0 = far end (away from USB-C), 11 = USB-C end.
# Back row (top of the plan) and front row (bottom of the plan).
back_pro = [("D9", "P1.06"), ("D8", "P1.04"), ("D7", "P0.11"), ("D6", "P1.00"), ("D5", "P0.24"),
            ("D4", "P0.22"), ("D3", "P0.20"), ("D2", "P0.17"), ("GND", ""), ("GND", ""),
            ("D0", "P0.08"), ("D1", "P0.06"), ("B−", "battery −")]
front_pro = [("", "P0.09"), ("", "P0.10"), ("", "P1.11"), ("", "P1.13"), ("", "P1.15"),
             ("", "P0.02"), ("", "P0.29"), ("", "P0.31"), ("VCC", "3.3 V out"), ("RST", ""),
             ("GND", ""), ("RAW", "= B+"), ("B+", "battery +")]
back_ads = ["+5V", "GND", "REFP", "SCLK", "DOUT", "PDMN", "SPEED", "GAIN1", "GAIN0"]
front_ads = ["3.3V", "GND", "TEMP", "A0", "CLKIN", "AINN1", "AINP1", "AINN2", "AINP2"]
clip_back, clip_front = {0, 1, 2}, {0, 1, 5, 6}
# what the off-board wires and the free pins do
back_use = {9: "tare", 10: "tare", 11: "free", 12: "LiPo −"}
front_use = {9: "free", 10: "free", 11: "free", 12: "LiPo +"}
inner = [("P1.01", 4.3, 4.4), ("P1.02", 4.3, 6.9), ("P1.07", 4.3, 9.4)]   # (name, mm from far end, mm from back edge), from the SuperMini pinout

out = []
A = out.append


def t(x, y, s, size=14, fill=INK, anchor="middle", w=400, halo=True):
    stroke = f' stroke="{PAPER}" stroke-width="4" paint-order="stroke"' if halo else ""
    A(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" '
      f'font-weight="{w}"{stroke}>{s}</text>')


def path(d, col, w=4, op=1, dash=""):
    A(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{w}" stroke-linecap="round" '
      f'stroke-linejoin="round" opacity="{op}" {dash}/>')


def rect(x, y, w, h, fill, stroke="none", sw=0, rx=0, op=1, dash=""):
    A(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" fill="{fill}" '
      f'fill-opacity="{op}" stroke="{stroke}" stroke-width="{sw}" {dash}/>')


def through(x, y):
    A(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="9" fill="{GOLD}" stroke="{GRN}" stroke-width="4"/>')


def clipped(x, y):
    A(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="9" fill="{PAPER}" stroke="{RED}" stroke-width="3"/>')
    path(f"M{x-6},{y-6} L{x+6},{y+6} M{x-6},{y+6} L{x+6},{y-6}", RED, 3)


def plain(x, y, r=8):
    A(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="#E8C26A" stroke="#7A5B10" stroke-width="1.5"/>')


def hidden_pin(x, y):
    A(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="7" fill="none" stroke="#9AA6B4" stroke-width="2" '
      f'stroke-dasharray="3 3"/>')


def view_title(x, y, s, sub=""):
    t(x, y, s, 17, INK, "start", 700)
    if sub:
        t(x, y + 20, sub, 13, MUTED, "start")


W, H = 1840, 2120
A(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
  f'font-family="-apple-system, Helvetica, Arial, sans-serif">')
rect(0, 0, W, H, PAPER)
t(60, 70, "Crema scale: stacked boards", 34, anchor="start", w=600)
t(60, 102, "CJMCU-1232 on the SuperMini nRF52840 (Pro Micro)'s own header pins: chip side up, crystal end "
   "away from the USB-C, far edges flush. Third-angle projection, all views to the same scale.", 15, MUTED, "start")

# third-angle symbol (top right)
sx0, sy0 = W - 190, 52
path(f"M{sx0},{sy0} L{sx0+56},{sy0+10} L{sx0+56},{sy0+34} L{sx0},{sy0+44} Z", INK, 2)
path(f"M{sx0-8},{sy0+22} L{sx0+64},{sy0+22}", INK, 1, dash='stroke-dasharray="8 3 2 3"')
A(f'<circle cx="{sx0+108}" cy="{sy0+22}" r="22" fill="none" stroke="{INK}" stroke-width="2"/>')
A(f'<circle cx="{sx0+108}" cy="{sy0+22}" r="12" fill="none" stroke="{INK}" stroke-width="2"/>')
t(sx0 + 54, sy0 + 66, "third-angle", 11, MUTED)

# ---------------------------------------------------------------- 1. Plan
OX, OY = 190, 400                       # far end, back edge of the Pro Micro
X = lambda mm: OX + mm * S              # plan x (mm from the far end)
Yp = lambda mm: OY + mm * S             # plan y (mm from the back edge)
y_back = Yp((PRO_W - ROW) / 2)
y_front = y_back + ROW * S
pin_x = lambda i: X(1.5 + i * P)
ads_x0 = 1.5 - (ADS_L - 8 * P) / 2      # ADS starts here, mm (flush with the far end)
ads_y0 = PRO_W / 2 - ADS_W / 2

view_title(60, 170, "1  Plan", "Top view of the assembly, with the jumpers and the off-board wires.")
rect(X(0), Yp(0), PRO_L * S, PRO_W * S, PRO_FILL, PRO_EDGE, 2, 10)
rect(X(PRO_L) - 10, Yp(PRO_W / 2 - USB_W / 2), USB_L * S, USB_W * S, USB_FILL, "#667", 1.5, 10)
t(X(PRO_L) + 2.0 * S, Yp(PRO_W / 2) + 5, "USB-C", 13, "#333", w=600, halo=False)
rect(X(ads_x0), Yp(ads_y0), ADS_L * S, ADS_W * S, ADS_FILL, ADS_EDGE, 2, 6, op=0.93)
A(f'<ellipse cx="{X(ads_x0 + 5.6)}" cy="{Yp(PRO_W/2)}" rx="{2.6*S}" ry="{1.6*S}" fill="none" '
  f'stroke="#E9DDF3" stroke-width="2"/>')
t(X(ads_x0 + 5.6), Yp(PRO_W / 2) + 5, "crystal", 11, "#E9DDF3", halo=False)
rect(X(ads_x0 + 10.5), Yp(ads_y0 + 6.2), 7.8 * S, 6.1 * S, "#161616", rx=3)
t(X(ads_x0 + 14.4), Yp(ads_y0 + 9.6), "ADS1232", 12, "#bbb", halo=False)
t(X(ads_x0 + 14.4), Yp(ads_y0 + 14.6), "CJMCU-1232, chip up", 12, "#EADCF5", w=600, halo=False)
# the three far-end pins are under the ADS: hidden, no header
for name, ix, iy in inner:
    hidden_pin(X(ix), Yp(iy))

# jumpers on top of the ADS
yt, yb = y_back + 1.6 * S, y_front - 1.6 * S
ya = y_back - 0.95 * S
path(f"M{pin_x(8)},{y_front} L{pin_x(8)},{yb} L{pin_x(0)},{yb} L{pin_x(0)},{y_front}", RED, 5)
path(f"M{pin_x(0)},{yb} L{pin_x(0)},{y_back}", RED, 5)
path(f"M{pin_x(0)},{y_back} L{pin_x(0)},{ya} L{pin_x(2)},{ya} L{pin_x(2)},{y_back}", RED, 5)
path(f"M{pin_x(8)},{y_back} L{pin_x(8)},{yt} L{pin_x(1)},{yt} L{pin_x(1)},{y_back}", BLK, 5)


def plan_label(i, y, ads, pro, below):
    x = pin_x(i)
    d, sp = (1, 34) if below else (-1, 40)
    lines = []
    if ads:
        lines.append((ads, 13, PUR, 700))
    name, gpio = pro
    lines.append((name or gpio, 12, INK, 700))
    if name and gpio:
        lines.append((gpio, 11, MUTED, 400))
    if not below:
        lines = lines[::-1]
    y0 = y + d * sp if below else y - sp - 16 * (len(lines) - 1)
    for k, (s, size, col, w) in enumerate(lines):
        t(x, y0 + k * 16 + (12 if below else 0), s, size, col, w=w)


def lead(i, y, col, label, down, dx=0, length=150):
    x = pin_x(i)
    y2 = y + (length if down else -length)
    ym = y + (78 if down else -78)
    path(f"M{x},{y} L{x},{ym} L{x+dx},{y2}", col, 4)
    if col == "#DDD":
        path(f"M{x},{y} L{x},{ym} L{x+dx},{y2}", "#999", 1)
    t(x + dx, y2 + (18 if down else -8), label, 12, INK, w=600)


lead(0, y_back, RED, "E+ red", False, -34)
lead(1, y_front, BLK, "E− black", True, -40)
lead(5, y_front, "#DDD", "A− white", True, 6)
lead(6, y_front, GRN, "A+ green", True, 40)
t(pin_x(3), y_front + 196, "to the load cell (twist the four wires)", 13, MUTED)
lead(9, y_back, BLK, "", False, 0)
lead(10, y_back, "#666", "tare button", False, -30)
lead(12, y_back, BLK, "LiPo − (B−)", False, 40)
lead(12, y_front, RED, "LiPo + (B+)", True, 40)

for i in range(13):
    for y, ads_list, pro_list, clips, below in ((y_back, back_ads, back_pro, clip_back, False),
                                                (y_front, front_ads, front_pro, clip_front, True)):
        ads = ads_list[i] if i < 9 else None
        if ads is None:
            plain(pin_x(i), y)
        elif i in clips:
            clipped(pin_x(i), y)
        else:
            through(pin_x(i), y)
        plan_label(i, y, ads, pro_list[i], below)


# ---------------------------------------------------------------- 2. Front view
FB = 1290                                    # z = 0 (underside of the Pro Micro), px
Z = lambda mm: FB - mm * S
view_title(60, FB - 220, "2  Front view", "Looking at the 3.3V / RAW row. Behind it, the back row is hidden.")
# projection lines from the plan (thin)
rect(X(0), Z(PRO_T), PRO_L * S, PRO_T * S, PRO_FILL)
rect(X(PRO_L) - 10, Z(PRO_T + USB_H), USB_L * S, USB_H * S, USB_FILL, "#667", 1)
t(X(PRO_L) - 10 + USB_L * S / 2, Z(PRO_T + USB_H / 2) + 5, "USB-C", 11, "#333", halo=False)
rect(X(0), Z(HDR_TOP), (12 * P) * S, (HDR_TOP - PRO_T) * S, "#262626")      # 12-pin header plastic
rect(X(ads_x0), Z(ADS_TOP), ADS_L * S, ADS_T * S, ADS_FILL)
rect(X(ads_x0 + 10.5), Z(ADS_TOP + 1.2), 7.8 * S, 1.2 * S, "#161616")      # ADS1232 chip
for i in range(12):
    x = pin_x(i)
    top = HDR_TOP if (i in clip_front) else PIN_TOP
    rect(x - 0.32 * S, Z(top), 0.64 * S, (top - PIN_BOT) * S, GOLD if i not in clip_front else "#D9B6B6")
    if i in clip_front:
        path(f"M{x-8},{Z(HDR_TOP)-2} L{x+8},{Z(HDR_TOP)-2}", RED, 3)
    t(x, Z(PIN_BOT) + 18, front_pro[i][1] if not front_pro[i][0] else front_pro[i][0], 10, MUTED)
t(pin_x(12), Z(PIN_BOT) + 18, "B+ (wire)", 10, MUTED)
t(X(0), Z(PIN_BOT) + 44, "Red bars: the four front-row pins clipped flush with the header plastic. "
   "Pins below the Pro Micro: trim flush, or leave them for a breadboard.", 12, MUTED, "start")

# ---------------------------------------------------------------- 3. Right-hand view (USB-C end)
RX0 = 1230                                   # left edge = front edge of the boards
R = lambda mm: RX0 + mm * S                  # mm from the front edge (front row on the left)
view_title(RX0, FB - 220, "3  Right-hand view", "Looking at the USB-C end.")
rect(R(0), Z(PRO_T), PRO_W * S, PRO_T * S, PRO_FILL)
ads_front = PRO_W / 2 - ADS_W / 2
rect(R(ads_front), Z(ADS_TOP), ADS_W * S, ADS_T * S, ADS_FILL)
for rowmm in ((PRO_W - ROW) / 2, (PRO_W + ROW) / 2):
    rect(R(rowmm - 1.27), Z(HDR_TOP), 2.54 * S, (HDR_TOP - PRO_T) * S, "#262626")
    rect(R(rowmm) - 0.32 * S, Z(PIN_TOP), 0.64 * S, (PIN_TOP - PIN_BOT) * S, GOLD)
rect(R(PRO_W / 2 - USB_W / 2), Z(PRO_T + USB_H), USB_W * S, USB_H * S, USB_FILL, "#667", 1.5, 6)
A(f'<rect x="{R(PRO_W/2 - 3.4):.1f}" y="{Z(PRO_T + USB_H/2 + 0.6):.1f}" width="{6.8*S:.1f}" '
  f'height="{1.2*S:.1f}" rx="8" fill="#55606C"/>')
t(R((PRO_W - ROW) / 2), Z(PIN_BOT) + 18, "front row", 10, MUTED)
t(R((PRO_W + ROW) / 2), Z(PIN_BOT) + 18, "back row", 10, MUTED)
# height callouts
for z, lab in ((0, "0"), (PRO_T, "1.0  Pro Micro PCB"), (HDR_TOP, "3.5  top of header"),
               (ADS_TOP, "5.1  top of ADS PCB"), (PIN_TOP, "6.6  pins, trimmed 1.5 above")):
    path(f"M{R(ads_front + ADS_W) + 6},{Z(z)} L{R(ads_front + ADS_W) + 26},{Z(z)}", "#999", 1)
    t(R(ads_front + ADS_W) + 30, Z(z) + 4, lab.replace("  ", " mm  ", 1), 11, MUTED, "start")
# alignment lines between front and right-hand views
for z in (0, PRO_T, HDR_TOP, ADS_TOP, PIN_TOP):
    path(f"M{X(PRO_L) + USB_L*S},{Z(z)} L{R(0) - 8},{Z(z)}", "#D8D0C6", 1, dash='stroke-dasharray="2 5"')

# ---------------------------------------------------------------- 4. Detail A: SuperMini alone
DX, DY = 190, 1600
Xd = lambda mm: DX + mm * S
Yd = lambda mm: DY + mm * S
yb_d = Yd((PRO_W - ROW) / 2)
yf_d = yb_d + ROW * S
pxd = lambda i: Xd(1.5 + i * P)
view_title(60, DY - 120, "Detail A  SuperMini nRF52840 on its own (ADS removed)",
           "All 26 edge pins and the 3 inner ones, same orientation and scale as the plan. Coloured name: the ADS pin above it (red = clip that pin). Black: its use.")
rect(Xd(0), Yd(0), PRO_L * S, PRO_W * S, PRO_FILL, PRO_EDGE, 2, 10)
rect(Xd(PRO_L) - 10, Yd(PRO_W / 2 - USB_W / 2), USB_L * S, USB_W * S, USB_FILL, "#667", 1.5, 10)
t(Xd(PRO_L) + 2.0 * S, Yd(PRO_W / 2) + 5, "USB-C", 13, "#333", w=600, halo=False)
rect(Xd(ads_x0), Yd(ads_y0), ADS_L * S, ADS_W * S, "none", "#B79AD0", 2, 6,
     dash='stroke-dasharray="8 6"')
t(Xd(ads_x0 + ADS_L) - 8, Yd(PRO_W / 2) - 50, "ADS outline", 11, "#C8B3DC", "end", halo=False)
t(Xd(13), Yd(PRO_W / 2) + 5, "nRF52840 SuperMini, top side", 13, "#C9D3DE", w=600, halo=False)
t(Xd(13), Yd(PRO_W / 2) + 26, "LED P0.15 · VCC switch P0.13 (internal)", 11, "#8EA0B4", halo=False)
for name, ix, iy in inner:
    plain(Xd(ix), Yd(iy), 6)
    t(Xd(ix) + 14, Yd(iy) + 4, name, 11, "#E8EEF4", "start", 600, halo=False)
t(Xd(4.3) + 14, Yd(11.6), "no header, unused", 10, "#8EA0B4", "start", halo=False)


def detail_label(i, y, pro, ads, clip, use, below):
    x = pxd(i)
    name, gpio = pro
    main = name or gpio
    sub = gpio if (name and gpio) else ""
    if ads:
        note, ncol = (ads, RED if clip else PUR)
    else:
        note, ncol = (use or "", INK if use != "free" else MUTED)
    lines = [(main, 13, INK, 700)] + ([(sub, 11, MUTED, 400)] if sub else []) + [(note, 11, ncol, 600)]
    if below:
        for k, (s, size, col, w) in enumerate(lines):
            t(x, y + 52 + k * 16, s, size, col, w=w)
    else:
        for k, (s, size, col, w) in enumerate(reversed(lines)):
            t(x, y - 42 - k * 16, s, size, col, w=w)


def detail_pin(i, y, ads, clip):
    if ads is None:
        plain(pxd(i), y)
    elif clip:
        clipped(pxd(i), y)
    else:
        through(pxd(i), y)


for i in range(13):
    detail_pin(i, yb_d, back_ads[i] if i < 9 else None, i in clip_back)
    detail_pin(i, yf_d, front_ads[i] if i < 9 else None, i in clip_front)
    detail_label(i, yb_d, back_pro[i], back_ads[i] if i < 9 else None, i in clip_back, back_use.get(i), False)
    detail_label(i, yf_d, front_pro[i], front_ads[i] if i < 9 else None, i in clip_front, front_use.get(i), True)
t(Xd(0), yf_d + 120, "B+ and B− are the 13th hole on each side, at the USB-C end: solder the LiPo there (RAW is also battery +). Underneath: SWD pads and the "
   "BOOST jumper (300 mA charging; bridge only for a cell over 500 mAh).", 12, MUTED, "start")

# ---------------------------------------------------------------- legend
LX, LY = 1290, 1590
t(LX, LY - 30, "Key", 17, INK, "start", 700)
items = [("ring", GRN, "Straight through: the pin passes up through the ADS hole; solder both boards (11)"),
         ("x", RED, "Clip below the ADS, flush with the header plastic (7)"),
         ("dot", None, "Pro Micro pin outside the ADS: wire or leave free"),
         ("line", RED, "Jumper on top: AINP2 pin (= VCC 3.3 V) to 3.3V, +5V and REFP"),
         ("line", BLK, "Jumper on top: GAIN0 pin (= GND) to an ADS GND hole"),
         ("hid", None, "Hidden: P1.01, P1.02 and P1.07 sit under the ADS (no header)")]
for k, (kind, col, s) in enumerate(items):
    y = LY + k * 52
    x = LX + 12
    if kind == "ring":
        through(x, y)
    elif kind == "x":
        clipped(x, y)
    elif kind == "dot":
        plain(x, y)
    elif kind == "hid":
        hidden_pin(x, y)
    else:
        path(f"M{x-14},{y} L{x+14},{y}", col, 5)
    words, lines, cur = s.split(), [], ""
    for wd in words:
        if len(cur) + len(wd) > 44:
            lines.append(cur.strip())
            cur = ""
        cur += wd + " "
    lines.append(cur.strip())
    for j, ln in enumerate(lines):
        t(x + 26, y + 5 + j * 18, ln, 13, INK, "start")

A("</svg>")
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "stack.svg"), "w").write("\n".join(out))
