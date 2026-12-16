"""1 · Bergnacht: an alpine valley on a still winter night. One gold: a lit hut window.

Usage: bergnacht.py OUT.svg WIDTH HEIGHT
"""
import math
import sys

import numpy as np

from common import *

PW, PH = int(sys.argv[2]), int(sys.argv[3])
W, H = world(PW, PH)
F = W / 2560
R_ = lambda x: W - (2560 - x)
rng = np.random.default_rng(12)
b = []

# stars, sparse and uneven
for _ in range(int(170 * F)):
    x, y = rng.uniform(0, W), rng.uniform(0, H * 0.58) ** 1.0
    if rng.uniform() > 1.1 - y / (H * 0.58):
        pass
    r = rng.choice([1.1, 1.5, 2.1], p=[0.6, 0.3, 0.1])
    b.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r}" fill="{FLECHTE if r > 1.4 else LATSCHE}"/>')


def range_layer(peaks, fill, snow, thr, depth, seed, amp=26):
    peaks = [(x * F if 0 < x < 2560 else (W + 10 if x >= 2560 else x), y) for x, y in peaks]
    r = np.random.default_rng(seed)
    pts = ridge(r, 0, W, 0, amp, 0.55, 6, seed_pts=peaks)
    out = [poly(pts + [(W + 10, H + 10), (-10, H + 10)], fill)]
    # snow cap: settles below the ridge where it's high, and runs down gullies in fingers
    n = len(pts)
    base = np.array([max(0.0, thr - y) * depth for x, y in pts])
    fingers = np.zeros(n)
    for _ in range(int(n / 9)):
        c, wdt = int(r.integers(0, n)), int(r.integers(2, 4))
        L = r.uniform(0.45, 0.8)
        for k in range(-wdt, wdt + 1):
            if 0 <= c + k < n:
                fingers[c + k] = max(fingers[c + k], L * (1 - abs(k) / (wdt + 1)) ** 1.5)
    caps, cur = [], []
    for i, (x, y) in enumerate(pts):
        if base[i] > 6:
            cur.append(i)
        elif cur:
            caps.append(cur); cur = []
    if cur:
        caps.append(cur)
    for cap in caps:
        if len(cap) < 4:
            continue
        top = [(pts[i][0], pts[i][1] - 1) for i in cap]
        wave = [0.85 + 0.2 * math.sin(pts[i][0] / 90 + seed) for i in cap]
        low = [(pts[i][0], pts[i][1] + base[i] * wv * (1 - fingers[i]) + 3) for i, wv in zip(cap, wave)]
        out.append(poly(top + low[::-1], snow))
    return out, pts


far, _ = range_layer([(-10, 660), (240, 500), (470, 620), (840, 330), (1130, 590), (1400, 470),
                      (1720, 610), (2060, 380), (2320, 560), (2570, 500)], MID, KALK_D, 600, 0.55, 3)
b += far
mid, _ = range_layer([(-10, 820), (330, 690), (700, 860), (1020, 740), (1360, 900), (1720, 700),
                      (2040, 850), (2350, 760), (2570, 820)], BG, KALK, 810, 0.75, 7, amp=20)
b += mid

# snowfield, two rolling folds
fold1 = [(x, 1060 + 40 * math.sin(x / 520 + 0.6) + 18 * math.sin(x / 170)) for x in np.linspace(-10, W + 10, int(90 * F))]
b.append(poly(fold1 + [(W + 10, H + 10), (-10, H + 10)], KALK))
fold2 = [(x, 1210 - 70 * math.sin(x / 700 - 0.3) + 12 * math.sin(x / 210 + 1)) for x in np.linspace(-10, W + 10, int(90 * F))]
b.append(poly(fold2 + [(W + 10, H + 10), (-10, H + 10)], CREAM))


def fold_y(f, x):
    xs = [p[0] for p in f]
    return float(np.interp(x, xs, [p[1] for p in f]))


def spruce(x, y, h, fill, snow=None, lean=0.0):
    n = int(rng.integers(8, 12))
    w = h * rng.uniform(0.27, 0.33)
    L, R = [], []
    for i in range(n):
        t0 = i / n
        yb = y - h * 0.08 - t0 * h * 0.9
        wi = w * (1 - t0) ** 0.95 * rng.uniform(0.85, 1.12)
        th = h * 0.9 / n
        L.append(((x - wi, yb + th * 0.25), (x - wi * 0.32, yb - th * 0.6)))
        wi2 = w * (1 - t0) ** 0.95 * rng.uniform(0.85, 1.12)
        R.append(((x + wi2, yb + th * 0.25 + rng.normal(0, 2)), (x + wi2 * 0.32, yb - th * 0.6)))
    top = (x + rng.normal(0, 2), y - h)
    outline = [(x - h * 0.02, y)]
    for o, i in L:
        outline += [o, i]
    outline.append(top)
    for o, i in R[::-1]:
        outline += [i, o]
    outline.append((x + h * 0.02, y))
    sh = lambda p: (p[0] + (y - p[1]) * lean, p[1])
    out = [poly([sh(p) for p in outline], fill)]
    if snow:
        sw = max(h / 55, 2.5)
        for o, i in L + R:
            if rng.uniform() < 0.8:
                a, c = sh(o), sh(i)
                m = (a[0] + (c[0] - a[0]) * 0.65, a[1] + (c[1] - a[1]) * 0.65)
                out.append(line([a, m], snow, sw))
    return "".join(out)


def larch_bare(x, y, h, fill, lean):
    out = [line([(x, y), (x + h * lean, y - h)], fill, h / 55)]
    for k in range(int(rng.integers(9, 14))):
        t = rng.uniform(0.18, 0.95)
        px, py = x + h * lean * t, y - h * t
        side = rng.choice([-1, 1])
        L = h * 0.24 * (1 - t) ** 0.8 * rng.uniform(0.7, 1.2) + 6
        ex, ey = px + side * L, py + L * rng.uniform(0.05, 0.35)
        mx, my = px + side * L * 0.55, py - L * 0.12
        out.append(f'<path d="M{px:.1f},{py:.1f} Q{mx:.1f},{my:.1f} {ex:.1f},{ey:.1f}" fill="none" stroke="{fill}" '
                   f'stroke-width="{h / 140:.2f}" stroke-linecap="round"/>')
    return "".join(out)


# treeline on the far fold: small, dark, dense-ish clumps
for cx, n, spread in ((260, 9, 260), (1500 * F, 6, 200), (R_(2150), 11, 300)):
    for _ in range(n):
        x = cx + rng.normal(0, spread / 2)
        b.append(spruce(x, fold_y(fold1, x) + 6, rng.uniform(70, 150), TANNE, lean=rng.normal(0, 0.02)))

# the hut on the right third
hx = 0.711 * W
hy = fold_y(fold2, hx) + 4
hw, hh = 150, 92
b.append(poly([(hx - hw / 2, hy), (hx - hw / 2, hy - hh), (hx + hw / 2, hy - hh), (hx + hw / 2, hy)], TANNE))
roof = [(hx - hw / 2 - 26, hy - hh + 6), (hx + rng.normal(0, 1), hy - hh - 78), (hx + hw / 2 + 26, hy - hh + 6)]
b.append(poly(roof, TANNE))
b.append(poly([(hx - hw / 2 - 30, hy - hh + 4), (hx - hw / 2 - 18, hy - hh - 6), (hx, hy - hh - 86),
               (hx + hw / 2 + 18, hy - hh - 6), (hx + hw / 2 + 32, hy - hh + 6), (hx + hw / 2 + 4, hy - hh - 10),
               (hx, hy - hh - 70), (hx - hw / 2 - 4, hy - hh - 12)], CREAM))
b.append(poly([(hx + 34, hy - hh - 40), (hx + 34, hy - hh - 92), (hx + 56, hy - hh - 92), (hx + 56, hy - hh - 22)], TANNE))
b.append(poly([(hx + 31, hy - hh - 92), (hx + 59, hy - hh - 92), (hx + 58, hy - hh - 100), (hx + 32, hy - hh - 101)], CREAM))
b.append(poly([(hx - 44, hy - 30), (hx - 44, hy - 66), (hx - 8, hy - 66), (hx - 8, hy - 30)], GOLD))
b.append(line([(hx - 26, hy - 66), (hx - 26, hy - 30)], TANNE, 4))
b.append(poly([(hx + 18, hy), (hx + 18, hy - 62), (hx + 46, hy - 62), (hx + 46, hy)], BG))
# smoke: three loose wisps
for i, (dx, dy, a, L) in enumerate(((44, -112, -1.45, 54), (58, -182, -1.85, 48), (40, -246, -1.3, 40))):
    b.append(poly(lancet(hx + dx, hy - hh + dy, a, L, 8.5 - i * 1.6), LATSCHE))
# snow drifted against the hut
b.append(smooth([(hx - hw / 2 - 40, hy + 6), (hx - hw / 2 - 10, hy - 22), (hx - 50, hy - 12), (hx + 10, hy - 4),
                 (hx + hw / 2 + 50, hy + 4), (hx + 20, hy + 18)], CREAM))

# foreground trees: big, left and far right, snowed on
for x, h in ((120, 520), (330, 380), (470, 300), (R_(2440), 470), (R_(2290), 330)):
    b.append(spruce(x, fold_y(fold2, x) + 30, h, TANNE, snow=None, lean=rng.normal(0, 0.015)))


# a soft drift shadow and a path of footprints up to the door
b.append(smooth([(300 * F, 1290), (900 * F, 1255), (1500 * F, 1300), (2100 * F, 1262), (2500 * F, 1300), (2100 * F, 1286), (1500 * F, 1318), (900 * F, 1276)], KALK))
for i in range(26):
    t = i / 25
    px = 1180 * F + (hx + 32 - 1180 * F) * t + 60 * math.sin(t * 3.0)
    py = H + 20 - (H + 20 - hy - 6) * t ** 0.9
    side = 1 if i % 2 else -1
    sz = 15 * (1 - 0.65 * t) + 3
    b.append(f'<ellipse cx="{px + side * sz * 0.7:.1f}" cy="{py:.1f}" rx="{sz * 0.45:.1f}" ry="{sz * 0.75:.1f}" fill="{KALK_D}"/>')

# a little falling snow in front of the dark parts
for _ in range(int(260 * F)):
    x, y = rng.uniform(0, W), rng.uniform(0, H * 0.9)
    b.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{rng.uniform(1.6, 3.4):.1f}" fill="{KALK_D}"/>')

open(sys.argv[1], "w").write(svg("".join(b), TANNE, PW, PH))
