"""Generates wiring.svg, the breadboard wiring diagram. Run: python3 wiring.py
Pins match src/nrf52/config.h and BREADBOARD.md."""

W = H = 1500
P = 44          # pin pitch in the drawing
TOP = 300       # y of the first Pro Micro pin row
out = []
A = out.append

INK, MUTED, PAPER = "#1F1713", "#6B5D53", "#F7F3EC"
RED, BLK = "#D62828", "#111111"
SIG = {"A0": "#8E44AD", "GAIN1": "#2980B9", "GAIN0": "#16A085", "SPEED": "#D35400",
       "PDWN": "#C0392B", "SCLK": "#C9A100", "DOUT": "#27AE60"}


def text(x, y, s, size=14, fill=INK, anchor="start", weight=400):
    A(f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}">{s}</text>')


def wire(pts, col, w=4):
    d = "M" + " L".join(f"{x},{y}" for x, y in pts)
    A(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"/>')


def pin(x, y, used=True, stroke="#0F2238"):
    A(f'<circle cx="{x}" cy="{y}" r="7" fill="{"#E8C26A" if used else "#7D8B99"}" stroke="{stroke}" stroke-width="1.5"/>')


def dot(x, y, col):
    A(f'<circle cx="{x}" cy="{y}" r="5" fill="{col}"/>')


def ground(x, y):
    """Ground symbol hanging below (x, y)."""
    wire([(x, y), (x, y + 14)], BLK, 3)
    for k, half in enumerate((14, 9, 4)):
        A(f'<line x1="{x - half}" y1="{y + 14 + k * 6}" x2="{x + half}" y2="{y + 14 + k * 6}" stroke="{BLK}" stroke-width="3"/>')


A(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
  f'font-family="-apple-system, Helvetica, Arial, sans-serif">')
A(f'<rect width="{W}" height="{H}" fill="{PAPER}"/>')
text(60, 80, "Crema Scale: breadboard wiring", 38, weight=600)
text(60, 118, "Pro Micro nRF52840 + CJMCU-1232 (ADS1232) + 2 kg load cell (58 × 12.7 mm, 4 × M4).", 18, MUTED)
text(60, 144, "The Pro Micro is drawn top side up with its USB-C pointing DOWN, so its D2–D9 column faces the ADS1232.", 18, MUTED)
text(60, 170, "Pin names vary between clones: check the silkscreen on your boards. Every ⏚ symbol means a wire to GND.", 18, MUTED)

# ---------------- Pro Micro ----------------
px0, px1 = 170, 400
A(f'<rect x="{px0}" y="{TOP - 60}" width="{px1 - px0}" height="{11 * P + 120}" rx="12" fill="#1E3A5F" stroke="#0F2238" stroke-width="2"/>')
text((px0 + px1) / 2, TOP - 28, "Pro Micro nRF52840", 17, "#fff", "middle", 600)
A(f'<rect x="{(px0 + px1) / 2 - 34}" y="{TOP + 11 * P + 52}" width="68" height="30" rx="6" fill="#B9C2CC" stroke="#556"/>')
text((px0 + px1) / 2, TOP + 11 * P + 72, "USB-C", 13, "#222", "middle", 600)
right = ["D9 · P1.06", "D8 · P1.04", "D7 · P0.11", "D6 · P1.00", "D5 · P0.24", "D4 · P0.22",
         "D3 · P0.20", "D2 · P0.17", "GND", "GND", "D0 · P0.08", "D1 · P0.06"]
left = ["P0.09", "P0.10", "P1.11", "P1.13", "P1.15 ✕", "P0.02", "P0.29", "P0.31",
        "VCC 3.3 V", "RST", "GND", "B+ (RAW)"]
used_r, used_l = set(range(9)), {8, 10, 11}
for i in range(12):
    y = TOP + i * P
    pin(px1, y, i in used_r)
    text(px1 - 14, y + 5, right[i], 14, "#fff" if i in used_r else "#9fb3c8", "end", 600 if i in used_r else 400)
    pin(px0, y, i in used_l)
    text(px0 + 14, y + 5, left[i], 14, "#fff" if i in used_l else "#9fb3c8", "start", 600 if i in used_l else 400)

# ---------------- ADS1232 breakout ----------------
ax0, ax1 = 760, 1010
rows = ["A0", "GAIN1", "GAIN0", "SPEED", "PDWN", "SCLK", "DOUT", "GND"]   # aligned with D8..D2, GND
low = {"DVDD": TOP + 9 * P + 20, "AVDD": TOP + 10 * P + 20, "TEMP": TOP + 11 * P + 20, "CLKIN": TOP + 12 * P + 20}
A(f'<rect x="{ax0}" y="{TOP - 60}" width="{ax1 - ax0}" height="{12 * P + 110}" rx="12" fill="#2F6B3A" stroke="#1C4424" stroke-width="2"/>')
text((ax0 + ax1) / 2, TOP - 28, "CJMCU-1232 (ADS1232)", 17, "#fff", "middle", 600)
A(f'<rect x="{ax0 + 150}" y="{TOP + 8 * P}" width="70" height="110" rx="4" fill="#1A1A1A"/>')
text(ax0 + 185, TOP + 8 * P + 60, "ADS1232", 11, "#bbb", "middle")
for i, name in enumerate(rows, start=1):
    y = TOP + i * P
    pin(ax0, y, stroke="#1C4424")
    text(ax0 + 14, y + 5, name, 14, "#fff", weight=600)
for name, y in low.items():
    pin(ax0, y, stroke="#1C4424")
    text(ax0 + 14, y + 5, name, 14, "#fff", weight=600)
cell_side = [("AVDD / REFP", TOP + 1 * P), ("AGND / REFN", TOP + 2 * P), ("AIN1P (AIN1+)", TOP + 3 * P), ("AIN1N (AIN1−)", TOP + 4 * P)]
for name, y in cell_side:
    pin(ax1, y, stroke="#1C4424")
    text(ax1 - 14, y + 5, name, 14, "#fff", "end", 600)

# Signals: straight across
for i, name in enumerate(rows, start=1):
    y = TOP + i * P
    col = SIG.get(name, BLK)
    wire([(px1 + 7, y), (ax0 - 7, y)], col)
    text((px1 + ax0) / 2, y - 7, name if name != "GND" else "GND", 13, col, "middle", 600)

# TEMP and CLKIN to ground
for name in ("TEMP", "CLKIN"):
    y = low[name]
    wire([(ax0 - 7, y), (ax0 - 40, y)], BLK, 3)
    ground(ax0 - 40, y)

# VCC (left column) down under the board, across, up to DVDD and AVDD
vy, by, vx = TOP + 8 * P, TOP + 11 * P + 120, ax0 - 90
wire([(px0 - 7, vy), (px0 - 60, vy), (px0 - 60, by), (vx, by), (vx, low["DVDD"]), (ax0 - 7, low["DVDD"])], RED)
wire([(vx, low["AVDD"]), (ax0 - 7, low["AVDD"])], RED)
dot(vx, low["AVDD"], RED)
text((px1 + vx) / 2 + 20, by + 24, "VCC 3.3 V to DVDD and AVDD (switched by P0.13; the firmware turns it on)", 13, RED, "middle", 600)

# Tare button on D9
bx, byb = 560, TOP - 80
wire([(px1 + 7, TOP), (px1 + 50, TOP), (px1 + 50, byb), (bx - 34, byb)], "#555")
A(f'<rect x="{bx - 34}" y="{byb - 24}" width="68" height="48" rx="7" fill="#333"/><circle cx="{bx}" cy="{byb}" r="13" fill="#B33"/>')
text(bx + 110, byb + 5, "Tare button (D9 to GND)", 14, INK, "start", 600)
wire([(bx + 34, byb), (bx + 70, byb)], BLK, 3)
ground(bx + 70, byb)

# LiPo (optional)
ly = TOP + 11 * P + 170
A(f'<rect x="60" y="{ly}" width="220" height="86" rx="9" fill="#5B6770" stroke="#333"/>')
text(170, ly + 38, "1S LiPo 3.7 V", 16, "#fff", "middle", 600)
text(170, ly + 62, "603040 ~700 mAh (optional)", 12, "#dde", "middle")
wire([(px0 - 7, TOP + 11 * P), (px0 - 30, TOP + 11 * P), (px0 - 30, ly - 22), (240, ly - 22), (240, ly)], RED, 3)
wire([(px0 - 7, TOP + 10 * P), (px0 - 20, TOP + 10 * P), (px0 - 20, ly - 10), (100, ly - 10), (100, ly)], BLK, 3)
text(300, ly + 30, "+ to B+ (RAW), − to GND (or the B+/B− pads on the back).", 13, MUTED)
text(300, ly + 50, "The board charges it over USB-C. Leave it off for the first bench test.", 13, MUTED)

# Load cell
lx0, lx1, ly0 = 1130, 1440, TOP - 20
A(f'<rect x="{lx0}" y="{ly0}" width="{lx1 - lx0}" height="66" rx="6" fill="#C9CDD2" stroke="#7A8088" stroke-width="2"/>')
mid = (lx0 + lx1) / 2
A(f'<ellipse cx="{mid - 20}" cy="{ly0 + 33}" rx="24" ry="20" fill="{PAPER}" stroke="#7A8088"/><ellipse cx="{mid + 20}" cy="{ly0 + 33}" rx="24" ry="20" fill="{PAPER}" stroke="#7A8088"/>')
for hx in (lx0 + 16, lx0 + 44, lx1 - 44, lx1 - 16):
    A(f'<circle cx="{hx}" cy="{ly0 + 33}" r="6" fill="{PAPER}" stroke="#7A8088"/>')
text(mid, ly0 - 12, "2 kg load cell (wired end left)", 15, INK, "middle", 600)
text(mid, ly0 + 92, "Red E+ · Black E− · Green A+ · White A−", 13, MUTED, "middle", 600)
cell_wires = [(RED, "Red · E+"), (BLK, "Black · E−"), ("#2E8B57", "Green · A+ (S+)"), ("#D8D8D8", "White · A− (S−)")]
for k, ((col, label), (_, y)) in enumerate(zip(cell_wires, cell_side)):
    ey, mx = ly0 + 12 + k * 14, 1060 + k * 16
    wire([(ax1 + 7, y), (mx, y), (mx, ey), (lx0, ey)], col)
    if col == "#D8D8D8":
        wire([(ax1 + 7, y), (mx, y), (mx, ey), (lx0, ey)], "#999", 1)

# Notes
nx, ny = 1060, TOP + 4 * P + 70
notes = [("Before you power up", True),
         ("• REFP must be on E+ (AVDD), REFN on E− (GND).", False),
         ("  Many CJMCU-1232s tie these on the board:", False),
         ("  check with a multimeter.", False),
         ("• Weight goes down when you press? Swap", False),
         ("  green and white, or let `cal` learn it.", False),
         ("• Twist the four load cell wires together;", False),
         ("  keep them away from the USB cable.", False),
         ("• Use one ground point at the Pro Micro.", False),
         ("• ✕ Avoid P1.15 (D18): the borrowed Feather", False),
         ("  board definition drives it at boot.", False),
         ("• No gain or speed jumpers: the firmware", False),
         ("  drives SPEED, GAIN0/1, PDWN and A0.", False),
         ("", False),
         ("First test", True),
         ("USB only. Open the serial monitor at 115200,", False),
         ("send `tare`, put on 100 g, send `cal 100`.", False)]
A(f'<rect x="{nx - 24}" y="{ny - 34}" width="410" height="{len(notes) * 23 + 34}" rx="12" fill="#fff" stroke="#E2D9CB"/>')
for k, (t, bold) in enumerate(notes):
    text(nx, ny + k * 23, t, 14, INK, weight=600 if bold else 400)


# Connection checklist
rows_t = [("Pro Micro", "→", "CJMCU-1232 / part", "Wire"),
          ("D8 (P1.04)", "→", "A0", "purple"), ("D7 (P0.11)", "→", "GAIN1", "blue"),
          ("D6 (P1.00)", "→", "GAIN0", "teal"), ("D5 (P0.24)", "→", "SPEED", "orange"),
          ("D4 (P0.22)", "→", "PDWN", "red-brown"), ("D3 (P0.20)", "→", "SCLK", "yellow"),
          ("D2 (P0.17)", "→", "DOUT", "green"), ("GND", "→", "GND, TEMP, CLKIN", "black"),
          ("VCC 3.3 V", "→", "DVDD and AVDD", "red"), ("D9 (P1.06)", "→", "tare button, other leg to GND", "grey"),
          ("Load cell red / black", "→", "AVDD-REFP / AGND-REFN", ""), ("Load cell green / white", "→", "AIN1P / AIN1N", "")]
tx, ty = 60, 1110
text(tx, ty - 22, "Connection checklist", 18, INK, weight=600)
cols = (tx, tx + 250, tx + 290, tx + 620)
for r, row in enumerate(rows_t):
    y = ty + 12 + r * 26
    if r % 2 == 0:
        A(f'<rect x="{tx - 10}" y="{y - 18}" width="1380" height="26" fill="#EFE8DC"/>')
    for cx, cell in zip(cols, row):
        text(cx, y, cell, 14, INK if r else MUTED, weight=600 if r == 0 else 400)
    if r:
        A(f'<rect x="{tx + 1330}" y="{y - 14}" width="16" height="16" rx="3" fill="#fff" stroke="{MUTED}"/>')

A("</svg>")
open("wiring.svg", "w").write("\n".join(out))
print("wrote wiring.svg")
