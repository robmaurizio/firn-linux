"""5 · Päckchen: wrapped parcels seen from above. One gold: the bow on the kraft parcel.

Usage: paeckchen.py OUT.svg WIDTH HEIGHT
"""
import math
import sys

import numpy as np

from common import *

PW, PH = int(sys.argv[2]), int(sys.argv[3])
W, H = world(PW, PH)
L_ = lambda x: x                    # left-anchored
R_ = lambda x: W - (2560 - x)       # right-anchored
C_ = lambda x: x * W / 2560         # spread with the width
rng = np.random.default_rng(44)
b = []
KRAFT, KRAFT_SH = "#C9A676", "#B08E5F"


def rect(cx, cy, w, h, ang):
    ca, sa = math.cos(ang), math.sin(ang)
    return [(cx + u * ca - v * sa, cy + u * sa + v * ca) for u, v in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]


def parcel(cx, cy, w, h, ang, paper, shade, twine, pattern, bow_col, ox, oy):
    ca, sa = math.cos(ang), math.sin(ang)
    T = lambda u, v: (cx + u * ca - v * sa, cy + u * sa + v * ca)
    out = [poly(rect(cx, cy, w + 26, h + 26, ang), BG, ' stroke-linejoin="round"')]     # Fuge
    out.append(poly(rect(cx, cy, w, h, ang), paper))
    # one darker step: the folded flap along one long edge
    out.append(poly([T(-w / 2, h / 2 - h * 0.1), T(w / 2, h / 2 - h * 0.1), T(w / 2, h / 2), T(-w / 2, h / 2)], shade))
    clip_id = f"c{int(cx)}{int(cy)}"
    pat = []
    if pattern == "dots":
        for u in np.arange(-w / 2 + 22, w / 2, 46):
            for j, v in enumerate(np.arange(-h / 2 + 22, h / 2, 40)):
                x, y = T(u + (23 if j % 2 else 0), v)
                pat.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{shade}"/>')
    elif pattern == "stripes":
        for u in np.arange(-w / 2 - h, w / 2 + h, 34):
            pat.append(poly([T(u, -h / 2), T(u + 12, -h / 2), T(u + 12 + h * 0.4, h / 2), T(u + h * 0.4, h / 2)], shade))
    elif pattern == "needles":
        for _ in range(int(w * h / 2600)):
            u, v = rng.uniform(-w / 2, w / 2), rng.uniform(-h / 2, h / 2)
            a = rng.uniform(0, 6.28)
            x, y = T(u, v)
            pat.append(line([(x, y), (x + 16 * math.cos(a), y + 16 * math.sin(a))], shade, 3.2))
    if pat:
        out.append(f'<clipPath id="{clip_id}">{poly(rect(cx, cy, w, h, ang), "#000")}</clipPath>'
                   f'<g clip-path="url(#{clip_id})">{"".join(pat)}</g>')
    # twine, off-centre, both ways round
    tw = 7
    kx, ky = ox * w, oy * h
    out.append(line([T(kx, -h / 2), T(kx, h / 2)], twine, tw))
    out.append(line([T(-w / 2, ky), T(w / 2, ky)], twine, tw))
    # bow: two loops (the bract) and two tails
    bx, by = T(kx, ky)
    col = bow_col or twine
    s = 2.0 if bow_col else 1.45
    for a, L, wd in ((ang - 2.6, 60, 20), (ang - 0.45, 58, 19)):
        out.append(poly(lancet(bx, by, a, L * s + 4, wd * s + 4), paper))
        out.append(poly(lancet(bx, by, a, L * s, wd * s), col))
    for a, L in ((ang + 1.2, 70), (ang + 1.95, 62)):
        out.append(line([(bx, by), (bx + L * s * math.cos(a) + 6, by + L * s * math.sin(a))], col, 6 * s))
    out.append(f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="{12 * s:.1f}" fill="{paper}"/>')
    out.append(f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="{9 * s:.1f}" fill="{col}"/>')
    return "".join(out)


parcels = [  # cx, cy, w, h, angle(deg), paper, shade, twine, pattern, bow colour, knot offset
    (L_(210), 260, 520, 380, -8, RED, RED_SH, CREAM, None, None, (0.18, -0.12)),
    (C_(780), -40, 420, 320, 6, KALK, KALK_D, RED, "stripes", None, (-0.2, 0.2)),
    (R_(2330), 200, 560, 420, 12, LATSCHE, MID, CREAM, "dots", GOLD, (-0.15, 0.1)),
    (R_(1880), 1240, 640, 470, -6, KRAFT, KRAFT_SH, RED, None, BG, (-0.08, -0.14)),
    (R_(2460), 900, 360, 360, 20, SEE, "#245571", CREAM, None, None, (0.12, 0.12)),
    (L_(240), 1120, 560, 440, 4, CREAM, KALK_D, LATSCHE, "needles", None, (0.2, 0.15)),
    (C_(980), 1380, 380, 300, -14, TANNE, "#162620", RED, None, None, (-0.18, -0.2)),
]
for cx, cy, w, h, deg, paper, shade, twine, pat, bow_col, (ox, oy) in parcels:
    b.append(parcel(cx, cy, w, h, math.radians(deg), paper, shade, twine, pat, bow_col, ox, oy))

# a gift tag with Firn's mark, tied on with the loose end of the red twine (a lark's head knot)
tx, ty, ta = C_(1660) + 40, 600, math.radians(14)
tw_, th_ = 230, 136
ca, sa = math.cos(ta), math.sin(ta)
T = lambda u, v: (tx + u * ca - v * sa, ty + u * sa + v * ca)
TWINE = f'fill="none" stroke="{RED}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"'
hole = T(-tw_ / 2 + 24, 0)
edge_top, edge_back = T(-tw_ / 2, -9), T(-tw_ / 2, 9)
knot = T(-tw_ / 2 - 30, 2)
pt = lambda p: f"{p[0]:.1f},{p[1]:.1f}"

# the twine trailing off to the left, ending in the knot
sx = C_(1180)
way = [(sx, 520), (sx + 120, 480), (sx + 270, 585), T(-tw_ / 2 - 60, 12), knot]


def catmull(p, n=24):
    p = [p[0]] + p + [p[-1]]
    out = []
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        for k in range(n):
            t = k / n
            out.append(tuple(0.5 * (2 * p1[j] + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t * t
                                    + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t ** 3) for j in (0, 1)))
    return out + [p[-2]]


b.append(line(catmull(way), RED, 6))
# the strand that runs under the tag: hole -> round the back -> knot (mostly hidden by the tag)
b.append(f'<path d="M{pt(hole)} L{pt(edge_back)} Q{pt(T(-tw_ / 2 - 14, 12))} {pt(knot)}" {TWINE}/>')

b.append(poly([T(-tw_ / 2 + 30, -th_ / 2), T(tw_ / 2, -th_ / 2), T(tw_ / 2, th_ / 2), T(-tw_ / 2 + 30, th_ / 2),
               T(-tw_ / 2, th_ / 2 - 30), T(-tw_ / 2, -th_ / 2 + 30)], CREAM))
b.append(f'<circle cx="{hole[0]:.1f}" cy="{hole[1]:.1f}" r="8.5" fill="{BG}"/>')
# the strand over the top of the tag: out of the hole, over the edge, into the knot
b.append(f'<path d="M{pt(hole)} L{pt(edge_top)} Q{pt(T(-tw_ / 2 - 14, -10))} {pt(knot)}" {TWINE}/>')
# the knot itself, with a short tail
b.append(f'<circle cx="{knot[0]:.1f}" cy="{knot[1]:.1f}" r="8" fill="{RED}"/>')
b.append(f'<path d="M{pt(knot)} Q{pt(T(-tw_ / 2 - 44, 24))} {pt(T(-tw_ / 2 - 40, 44))}" {TWINE}/>')

mx, my = T(24, 0)
b.append(mark(mx, my, 118, math.degrees(ta)))

open(sys.argv[1], "w").write(svg("".join(b), BG, PW, PH))
