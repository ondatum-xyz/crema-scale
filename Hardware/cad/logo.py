#!/usr/bin/env python3
"""The Crema Tara logo, drawn from single strokes of even width, so it engraves and prints cleanly. No font is used.

    python3 logo.py        # needs shapely. Writes logo.json (used by build.py, check.py and the board) and images/logo*.svg (logo-mark: the simplified logo)

Millimetres, y up, centred on the origin. "shapes" are filled outlines: the first ring is the outside, the rest are holes.
"strokes" are the same as centre lines with a width, for the board. "key" is the simplified logo at the size of the power button. "probes" lie on the middle of each stroke, for checking the engraving.
"""
import json, math, pathlib
HERE = pathlib.Path(__file__).parent

def arc(cx, cy, r, a0, a1):
    n = max(6, math.ceil(abs(a1 - a0) / 7.5))
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]

# Letters on a grid where round letters have radius 1: baseline -1, x-height 1. (strokes, left edge, right edge)
O = arc(0, 0, 1, 0, 360)
def arch(x, r): return arc(x + r, 1 - r, r, 180, 0)
LETTERS = {
    "c": ([arc(0, 0, 1, 48, 312)], -1, .72),
    "r": ([[(0, 1), (0, -1)], arc(.8, .2, .8, 180, 62)], 0, 1.12),
    "e": ([[(-1, 0)] + arc(0, 0, 1, 0, 312)], -1, 1),
    "m": ([[(0, 1), (0, -1)], arch(0, .72) + [(1.44, -1)], arch(1.44, .72) + [(2.88, -1)]], 0, 2.88),
    "a": ([O, [(1, 1), (1, -1)]], -1, 1),
    "t": ([[(0, 1.75), (0, -.4)] + arc(.6, -.4, .6, 180, 285), [(-.5, 1), (.72, 1)]], -.5, .75),
    "o": ([O], -1, 1),
    "n": ([[(0, 1), (0, -1)], arch(0, .85) + [(1.7, -1)]], 0, 1.7),
    "d": ([O, [(1, 2.1), (1, -1)]], -1, 1),
    "u": ([[(0, 1)] + arc(.85, -.15, .85, 180, 360) + [(1.7, 1)], [(1.7, 1), (1.7, -1)]], 0, 1.7),
}
def word(text, r, gap):
    """Strokes of a word with its left edge at x = 0 and its middle line at y = 0, and its width. gap is between stroke centres."""
    out, x = [], 0
    for ch in text:
        st, lo, hi = LETTERS[ch]; out += [[(x + (px - lo) * r, py * r) for px, py in s] for s in st]; g = gap - (.22 * r if ch in 'cr' else 0); x += (hi - lo) * r + g
    return out, x - g
def put(strokes, x, y): return [[(px + x, py + y) for px, py in s] for s in strokes]

SCALE = .92
def lockup():
    """(stroke, width) pairs: a cup on its dial, as in the app's icon, then crema over tara and ondatum."""
    out = [(arc(0, 0, 4.1, 0, 360), 1.5), ([(4.4, 0), (5.8, 0)], 1.5)]
    for i in range(24):
        a = math.radians(15 * i); big = i % 6 == 0
        out.append(([(q * math.cos(a), q * math.sin(a)) for q in ((8.1 if big else 8.5), 9.9)], 1.1 if big else .75))
    x0 = 15.6
    big, w = word("crema", 3.7, 3.4); out += [(s, 1.25) for s in put(big, x0, 3.6)]
    t, tw = word("tara", 1.4, 1.8); o, ow = word("ondatum", 1.4, 1.8); y = -6.4
    out += [(s, .8) for s in put(t, x0, y) + put(o, x0 + w - ow, y)]
    return [([(px * SCALE, py * SCALE) for px, py in s], w) for s, w in out]

def key(r, w=None, on_rim=False):
    """The simplified logo, used as the power symbol: only the cup, a closed rim with its handle at 3 o'clock. The line is a third of
    the rim's radius unless a width is given, and the handle is longer than the full logo's, or it is lost at button size. r: rim radius in mm. Returns [outside, hole], middled on its width, or on the rim itself if on_rim (the button: a ring off the middle of a round cap looks wrong)."""
    from shapely.geometry import LineString
    from shapely.ops import unary_union
    w = w or r / 3; end = r * 1.7; dx = 0 if on_rim else (end - r) / 2
    g = unary_union([LineString([(x - dx, y) for x, y in s]).buffer(w / 2, quad_segs=8) for s in (arc(0, 0, r, 0, 360), [(r, 0), (end, 0)])]).simplify(.004)
    return [[[round(x, 3), round(y, 3)] for x, y in ring.coords[:-1]] for ring in (g.exterior, *g.interiors)]
KEY_R = 2.0             # rim radius on the open scale's button

def main():
    from shapely.geometry import LineString
    from shapely.ops import unary_union
    st = lockup(); u = unary_union([LineString(s).buffer(w / 2, quad_segs=6) for s, w in st]).simplify(.006)
    a, b, c, d = u.bounds; mx, my = (a + c) / 2, (b + d) / 2; f = lambda ring: [[round(x - mx, 3), round(y - my, 3)] for x, y in list(ring.coords)[:-1]]
    shapes = [[f(g.exterior)] + [f(i) for i in g.interiors] for g in u.geoms]
    probes = [[round(x - mx, 3), round(y - my, 3)] for s, _ in st for x, y in [LineString(s).interpolate(.5, normalized=True).coords[0]]]
    # clear places: inside the round letters and the cup, and between the strokes
    blank = []
    for x in range(int(a), int(c) + 1, 2):
        for y in range(int(b), int(d) + 1, 2):
            from shapely.geometry import Point
            if u.distance(Point(x, y)) > .45: blank.append([round(x - mx, 3), round(y - my, 3)])
    (HERE / "logo.json").write_text(json.dumps(dict(size=[round(c - a, 2), round(d - b, 2)], shapes=shapes, key=key(KEY_R, on_rim=True), strokes=[[w, [[round(x - mx, 3), round(y - my, 3)] for x, y in s]] for s, w in st], probes=probes, blank=blank)))
    gap = min(p.distance(q) for i, p in enumerate(u.geoms) for q in list(u.geoms)[i + 1:])
    print(f"{c - a:.1f} x {d - b:.1f} mm, {len(shapes)} shapes, {sum(len(r) for s in shapes for r in s)} points, narrowest gap between strokes {gap:.2f} mm")
    path = " ".join("M" + " L".join(f"{x + (c - a) / 2 + 1:.3f} {(d - b) / 2 + 1 - y:.3f}" for x, y in r) + "Z" for s in shapes for r in s)
    for name, ink in (("logo", "#1F1713"), ("logo-dark", "#F4ECE1")):
        (HERE.parent / "images" / f"{name}.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {c - a + 2:.2f} {d - b + 2:.2f}" width="560" role="img" aria-label="Crema Tara, by Ondatum"><path fill="{ink}" fill-rule="evenodd" d="{path}"/></svg>\n')
    mark = key(20); x0 = min(x for x, _ in mark[0]) - 1; y1 = max(y for _, y in mark[0]) + 1
    path = " ".join("M" + " L".join(f"{x - x0:.3f} {y1 - y:.3f}" for x, y in r) + "Z" for r in mark)
    for name, ink in (("logo-mark", "#1F1713"), ("logo-mark-dark", "#F4ECE1")):
        (HERE.parent / "images" / f"{name}.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {-2 * x0:.2f} {2 * y1:.2f}" width="280" role="img" aria-label="Crema"><path fill="{ink}" fill-rule="evenodd" d="{path}"/></svg>\n')
if __name__ == "__main__": main()
