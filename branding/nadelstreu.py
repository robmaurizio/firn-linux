#!/usr/bin/env python3
"""Nadelstreu: larch needle litter, generated without repeats.

Writes an SVG at the requested size. Same seed = same scene, and every size
shares one world (scaled to height), so 16:9 and 21:9 versions match.

Usage: nadelstreu.py WIDTH HEIGHT OUT.svg [--seed N] [--no-gold]
"""
import argparse
import math

import numpy as np

BG = "#22372C"
DEEP = "#2B4537"     # far layer
MID = "#2F4A3B"      # original darker needle tone
LIGHT = "#3D5A49"    # original lighter needle tone
GOLD = "#D4A83C"

REF_H = 1440.0        # design height; everything scales from here


def value_noise(rng, cells=6):
    """Smooth 2D noise in [0,1], sampled at (u, v) in world units / world size."""
    g = rng.uniform(0, 1, (cells + 3, cells + 3))

    def f(u, v):
        x, y = u * cells, v * cells
        i, j = int(x), int(y)
        fx, fy = x - i, y - j
        sx, sy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
        a = g[j, i] * (1 - sx) + g[j, i + 1] * sx
        b = g[j + 1, i] * (1 - sx) + g[j + 1, i + 1] * sx
        return a * (1 - sy) + b * sy
    return f


def poisson(rng, w, h, r, k=30, limit=None):
    """Bridson Poisson-disc points: even, natural spacing with no grid feel."""
    cell = r / math.sqrt(2)
    gw, gh = int(w / cell) + 1, int(h / cell) + 1
    grid = -np.ones((gh, gw), int)
    pts, active = [], []

    def ok(p):
        gx, gy = int(p[0] / cell), int(p[1] / cell)
        for yy in range(max(gy - 2, 0), min(gy + 3, gh)):
            for xx in range(max(gx - 2, 0), min(gx + 3, gw)):
                i = grid[yy, xx]
                if i >= 0 and (pts[i][0] - p[0]) ** 2 + (pts[i][1] - p[1]) ** 2 < r * r:
                    return False
        return True

    p0 = (rng.uniform(0, w), rng.uniform(0, h))
    pts.append(p0); active.append(0); grid[int(p0[1] / cell), int(p0[0] / cell)] = 0
    while active and (limit is None or len(pts) < limit):
        idx = active[rng.integers(len(active))]
        base = pts[idx]
        for _ in range(k):
            a, d = rng.uniform(0, 2 * math.pi), rng.uniform(r, 2 * r)
            p = (base[0] + d * math.cos(a), base[1] + d * math.sin(a))
            if 0 <= p[0] < w and 0 <= p[1] < h and ok(p):
                pts.append(p); active.append(len(pts) - 1)
                grid[int(p[1] / cell), int(p[0] / cell)] = len(pts) - 1
                break
        else:
            active.remove(idx)
    return pts


def needle(x, y, ang, length, bend, width, color, opacity=1.0):
    """One needle: a gently curved stroke with round ends."""
    ex, ey = x + length * math.cos(ang), y + length * math.sin(ang)
    # control point pushed sideways for curvature
    mx, my = (x + ex) / 2, (y + ey) / 2
    nx, ny = -math.sin(ang), math.cos(ang)
    cx, cy = mx + nx * bend * length, my + ny * bend * length
    op = "" if opacity >= 0.999 else f' stroke-opacity="{opacity:.2f}"'
    return (f'<path d="M{x:.1f},{y:.1f} Q{cx:.1f},{cy:.1f} {ex:.1f},{ey:.1f}" '
            f'stroke="{color}" stroke-width="{width:.2f}"{op}/>')


def cluster(rng, x, y, scale, color, kind):
    """A larch short-shoot fascicle. Kinds vary in how it lies on the ground."""
    out = []
    knob = 3.6 * scale
    heading = rng.uniform(0, 2 * math.pi)
    if kind == "rosette":          # fell flat, needles all round
        n, spread, base_len = rng.integers(18, 28), rng.uniform(170, 240), rng.uniform(32, 44)
    elif kind == "fan":            # the classic: a half-open brush
        n, spread, base_len = rng.integers(16, 28), rng.uniform(70, 130), rng.uniform(38, 54)
    elif kind == "tuft":           # tight, barely open
        n, spread, base_len = rng.integers(12, 20), rng.uniform(25, 50), rng.uniform(40, 58)
    else:                          # "sparse": half its needles already shed
        n, spread, base_len = rng.integers(6, 12), rng.uniform(60, 150), rng.uniform(30, 48)
    sweep = rng.uniform(-0.12, 0.12)               # whole cluster leans one way
    for i in range(n):
        t = (i + rng.uniform(-0.35, 0.35)) / max(n - 1, 1)
        a = heading + math.radians((t - 0.5) * spread)
        L = base_len * scale * rng.uniform(0.7, 1.12) * (0.9 + 0.2 * math.cos((t - 0.5) * math.pi))
        start = knob * 0.6
        sx, sy = x + start * math.cos(a), y + start * math.sin(a)
        out.append(needle(sx, sy, a, L, sweep + rng.normal(0, 0.05), rng.uniform(1.9, 2.8) * scale, color))
    if kind != "rosette":
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{knob:.1f}" fill="{color}"/>')
    return out


def build(width, height, seed=26, gold=True):
    rng = np.random.default_rng(seed)
    s = height / REF_H
    W = width / s                                   # world width at design height
    drift = value_noise(rng, 5)                     # where litter gathers
    layers = {DEEP: [], MID: [], LIGHT: [], GOLD: []}

    # --- loose needles: three depths, density follows drifts ---
    for color, count, lmin, lmax, wid in ((DEEP, 900, 10, 26, 1.8), (MID, 650, 12, 30, 2.4), (LIGHT, 380, 14, 34, 2.7)):
        made = 0
        while made < count * W / 3440:
            x, y = rng.uniform(-40, W + 40), rng.uniform(-40, REF_H + 40)
            if rng.uniform() > 0.32 + 0.68 * drift(x / max(W, 1), y / REF_H) ** 1.4:
                continue
            made += 1
            kind = rng.uniform()
            ang = rng.uniform(0, 2 * math.pi)
            L = rng.uniform(lmin, lmax)
            if kind < 0.70:                        # single, slight random curve
                layers[color].append(needle(x, y, ang, L, rng.normal(0, 0.08), wid, color))
            elif kind < 0.85:                      # crossed pair
                layers[color].append(needle(x, y, ang, L, rng.normal(0, 0.06), wid, color))
                c = ang + rng.uniform(0.22, 0.55) * rng.choice([-1, 1])   # shallow overlap, not an X
                layers[color].append(needle(x + L * 0.15 * math.cos(ang) + rng.normal(0, 3), y + L * 0.15 * math.sin(ang) + rng.normal(0, 3), c, L * rng.uniform(0.7, 1.0), rng.normal(0, 0.06), wid, color))
            elif kind < 0.95:                      # small drifted clump, roughly aligned
                for _ in range(rng.integers(3, 6)):
                    a = ang + rng.normal(0, 0.25)
                    layers[color].append(needle(x + rng.normal(0, 5), y + rng.normal(0, 5), a, L * rng.uniform(0.7, 1.1), rng.normal(0, 0.07), wid, color))
            else:                                  # hooked / strongly bent needle
                layers[color].append(needle(x, y, ang, L * 1.1, rng.choice([-1, 1]) * rng.uniform(0.18, 0.3), wid, color))

    # --- clusters: Poisson spacing, mixed kinds and sizes, two tones ---
    # one golden cluster, on the lower-left third so it never sits behind the splash lockup
    gx, gy = W * 0.31, REF_H * 0.62
    pts = poisson(rng, W + 120, REF_H + 120, r=140)
    for (x, y) in pts:
        x, y = x - 60, y - 60
        if (x - gx) ** 2 + (y - gy) ** 2 < 130 ** 2:   # give the gold one room
            continue
        if rng.uniform() > 0.4 + 0.6 * drift(max(x, 0) / max(W, 1), max(y, 0) / REF_H):
            continue
        kind = rng.choice(["fan", "fan", "rosette", "tuft", "sparse"], p=[0.38, 0.22, 0.07, 0.15, 0.18])
        scale = rng.uniform(0.6, 1.35)
        color = LIGHT if rng.uniform() < 0.62 else MID
        layers[color].extend(cluster(rng, x, y, scale, color, kind))
    if gold:
        grng = np.random.default_rng(seed + 1009)    # its own seed: the rest of the scene is unchanged
        layers[GOLD].extend(cluster(grng, gx, gy, 1.2, GOLD, "fan"))

    body = []
    for color in (DEEP, MID, LIGHT, GOLD):
        if layers[color]:
            body.append(f'<g fill="none" stroke-linecap="round">{"".join(layers[color])}</g>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {W:.1f} {REF_H:.1f}" preserveAspectRatio="xMidYMid slice">'
            f'<title>Nadelstreu</title><rect x="-50" y="-50" width="{W + 100:.1f}" height="{REF_H + 100:.1f}" fill="{BG}"/>'
            + "".join(body) + "</svg>")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("width", type=int)
    ap.add_argument("height", type=int)
    ap.add_argument("out")
    ap.add_argument("--seed", type=int, default=26)
    ap.add_argument("--no-gold", dest="gold", action="store_false")
    a = ap.parse_args()
    with open(a.out, "w") as f:
        f.write(build(a.width, a.height, a.seed, a.gold))
