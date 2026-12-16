"""6 · Lichterkette: strings of glass bulbs. Only one is lit, and it's the gold.

Usage: lichterkette.py OUT.svg WIDTH HEIGHT
"""
import math
import sys

import numpy as np

from common import *

PW, PH = int(sys.argv[2]), int(sys.argv[3])
W, H = world(PW, PH)
rng = np.random.default_rng(19)
b = []
GLASS = [(CREAM, KALK_D), (FLECHTE, "#93A497"), (SEE_H, "#5F95AE"), (RED, RED_SH), (LATSCHE, MID)]


def catenary(x0, y0, x1, y1, sag, n=200):
    pts = []
    for i in range(n + 1):
        t = i / n
        pts.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t + sag * 4 * t * (1 - t)))
    return pts


def bulb(x, y, ang, s, glass, shade):
    out = []
    # socket
    ca, sa = math.cos(ang), math.sin(ang)
    T = lambda u, v: (x + u * ca - v * sa, y + u * sa + v * ca)
    out.append(poly([T(0, -9 * s), T(22 * s, -10 * s), T(22 * s, 10 * s), T(0, 9 * s)], TANNE))
    for k in range(3):
        out.append(line([T((5 + k * 6) * s, -10 * s), T((5 + k * 6) * s, 10 * s)], LATSCHE, 1.6 * s))
    # glass: the bract shape, round tip
    bx, by = T(21 * s, 0)
    body = lancet(bx, by, ang, 64 * s, 17 * s)
    out.append(poly(lancet(bx, by, ang, 64 * s + 5, 17 * s + 4), BG))
    out.append(poly(body, glass))
    half = [p for p in body[len(body) // 2:]] + [T(21 * s, 0)]
    out.append(poly(half, shade))
    return "".join(out)


F = W / 2560
strands = [  # endpoints and sag; x spreads with the screen width
    ((-40, 80), (1250 * F, -30), 330), ((980 * F, -30), (W + 40, 140), 360),
    ((-40, 930), (W + 40, 860), 360),
]
bulbs = []
for (x0, y0), (x1, y1), sag in strands:
    pts = catenary(x0, y0, x1, y1, sag)
    b.append(line(pts[::4] + [pts[-1]], LATSCHE, 3.2))
    # wire is twisted: a second thinner strand weaving along it
    tw = [(x, y + 4 * math.sin(i * 0.9)) for i, (x, y) in enumerate(pts[::2])]
    b.append(line(tw, MID, 2.0))
    L = sum(math.hypot(q[0] - p[0], q[1] - p[1]) for p, q in zip(pts, pts[1:]))
    step = 205
    d, acc = rng.uniform(40, 110), 0
    for p, q in zip(pts, pts[1:]):
        acc += math.hypot(q[0] - p[0], q[1] - p[1])
        if acc >= d:
            d += step * rng.uniform(0.92, 1.08)
            if 0 < p[0] < W and 0 < p[1] < H + 40 and all(math.hypot(p[0] - a, p[1] - c) > 120 for a, c in bulbs):
                bulbs.append((p[0], p[1]))

gold_i = int(np.argmin([abs(x - 0.64 * W) + abs(y - 330) for x, y in bulbs]))
prev = None
for i, (x, y) in enumerate(bulbs):
    choices = [g for g in GLASS if g != prev]
    glass, shade = choices[int(rng.integers(len(choices)))]
    prev = (glass, shade)
    if i == gold_i:
        glass, shade = GOLD, GOLD_SH
    ang = math.pi / 2 + rng.normal(0, 0.18)
    b.append(bulb(x, y - 4, ang, 1.45 * rng.uniform(0.92, 1.08), glass, shade))

open(sys.argv[1], "w").write(svg("".join(b), BG, PW, PH))
