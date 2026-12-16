"""3 · Strohsterne: straw stars hanging on threads. One of them is gold.

Usage: strohsterne.py OUT.svg WIDTH HEIGHT
"""
import math
import sys

import numpy as np

from common import *

PW, PH = int(sys.argv[2]), int(sys.argv[3])
W, H = world(PW, PH)
rng = np.random.default_rng(31)
b = []


def straw(cx, cy, ang, L, wd, fill, shade, cut):
    """One flattened straw through the centre, both ends cut (point or swallowtail)."""
    ca, sa = math.cos(ang), math.sin(ang)
    T = lambda pts: [(cx + u * ca - v * sa, cy + u * sa + v * ca) for u, v in pts]
    if cut == "point":
        c = wd * 2.4
        outline = [(-L + c, wd), (L - c, wd), (L, 0), (L - c, -wd), (-L + c, -wd), (-L, 0)]
        lower = [(-L, 0), (L, 0), (L - c, -wd), (-L + c, -wd)]
    else:
        c = wd * 1.7
        outline = [(-L, wd), (L, wd), (L - c, 0), (L, -wd), (-L, -wd), (-L + c, 0)]
        lower = [(-L + c, 0), (L - c, 0), (L, -wd), (-L, -wd)]
    return [poly(T(outline), fill), poly(T(lower), shade)], T(outline)


def star(cx, cy, R, rays, fill, shade, rot, cut):
    out = []
    n = rays // 2
    for k in range(n):
        ang = rot + math.pi * k / n
        L = R * (1.0 if k % 2 == 0 else (0.72 if rays >= 8 else 1.0)) * rng.uniform(0.96, 1.04)
        wd = R * 0.055
        parts, outline = straw(cx, cy, ang, L, wd, fill, shade, cut)
        # Fuge: ground-colour border so crossing straws separate
        out.append(poly(outline, BG, f' stroke="{BG}" stroke-width="{R * 0.028:.1f}" stroke-linejoin="round"'))
        out += parts
    # bound in the middle: a straw boss, then the red thread wound round it
    out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{R * 0.15:.1f}" fill="{BG}"/>')
    out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{R * 0.12:.1f}" fill="{RED}"/>')
    out.append(f'<path d="M{cx - R * 0.12:.1f},{cy:.1f} A{R * 0.12:.1f},{R * 0.12:.1f} 0 0 0 {cx + R * 0.12:.1f},{cy:.1f} Z" fill="{RED_SH}" transform="rotate(35 {cx:.1f} {cy:.1f})"/>')
    out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{R * 0.05:.1f}" fill="{fill}"/>')
    return out


stars = [  # x, y(centre), R, rays, gold?
    (230, 520, 150, 8, False), (520, 330, 100, 8, False), (860, 760, 175, 12, False),
    (1420, 250, 92, 8, False), (1720, 600, 160, 8, True), (2060, 360, 118, 12, False),
    (2340, 780, 185, 8, False), (650, 1040, 104, 12, False), (1180, 1120, 80, 8, False),
]
for x, y, R, rays, gold in stars:
    x = x * W / 2560 + rng.normal(0, 8)
    R *= rng.uniform(0.92, 1.08)
    top_y = y - R * 1.02
    b.append(line([(x, -10), (x, top_y)], LATSCHE, 2.2))
    b.append(f'<circle cx="{x:.1f}" cy="{top_y + 4:.1f}" r="5" fill="none" stroke="{LATSCHE}" stroke-width="2.2"/>')
    rot = -math.pi / 2 + rng.normal(0, 0.06)
    fill, shade = (GOLD, GOLD_SH) if gold else (STRAW, STRAW_SH)
    b += star(x, y, R, rays, fill, shade, rot, "point" if rng.uniform() < 0.6 else "tail")

open(sys.argv[1], "w").write(svg("".join(b), BG, PW, PH))
