#!/usr/bin/env python3
"""Stechpalme: the Christmas edition of Nadelstreu.

The stock Nadelstreu scene (same seed, same needles) with a few holly sprigs
fallen into the litter. Holly sits between the mid and light needle layers,
so some needles lie across it. The golden larch cluster stays the one gold.

Usage: stechpalme.py WIDTH HEIGHT OUT.svg [--seed N]
"""
import argparse
import math

import numpy as np

import nadelstreu as N

LEAF = "#4E6B2A"        # Moos tief: holly green that still reads on forest
LEAF_SH = "#3E5722"     # its one darker step
BERRY = "#B8322E"       # Stechpalme
BERRY_SH = "#8F2723"    # its one darker step

# Where the sprigs fell, as fractions of the screen, so 16:9 and 21:9 match.
# Kept off the centre (splash lockup) and clear of the golden cluster.
SPRIGS = [  # (x, y, scale, leaves, berries)
    (0.395, 0.235, 1.00, 3, 3),
    (0.700, 0.460, 0.92, 2, 2),
    (0.860, 0.465, 0.80, 2, 1),
    (0.365, 0.770, 0.86, 2, 2),
    (0.795, 0.860, 0.78, 2, 1),
    (0.115, 0.900, 1.04, 3, 4),
]
LONE_LEAVES = [(0.565, 0.700, 0.70), (0.170, 0.300, 0.62)]   # single fallen leaves
LOOSE_BERRIES = [(0.410, 0.790), (0.880, 0.505)]               # rolled away a little


def leaf(rng, x, y, ang, L):
    """Holly leaf: a lancet with 3-4 spines a side; midrib cut as a Fuge."""
    spines = int(rng.integers(3, 5))
    hw = L * rng.uniform(0.21, 0.25)
    sides = []
    for sgn in (1, -1):
        pts = []
        for k in range(1, spines * 2 + 1):
            t = k / (spines * 2)
            prof = math.sin(math.pi * min(t * 1.06, 1.0)) ** 0.8
            spike = k % 2 == 1
            w = hw * prof * ((1.18 * rng.uniform(0.94, 1.08)) if spike else 0.80)
            pts.append((t * L + (L * 0.035 if spike else 0), sgn * w))
        sides.append(pts)
    bend = rng.uniform(-0.06, 0.06)             # leaves are never quite flat
    ca, sa = math.cos(ang), math.sin(ang)

    def tp(p):
        px, py = p[0], p[1] + bend * p[0] ** 2 / L
        return x + px * ca - py * sa, y + px * sa + py * ca

    tip = (L * 1.04, 0)
    whole = [(0, 0)] + sides[0] + [tip] + sides[1][::-1]
    lower = [(0, 0)] + sides[1] + [tip]
    path = lambda pts: "M" + " L".join(f"{a:.1f},{b:.1f}" for a, b in map(tp, pts)) + "Z"
    (r0x, r0y), (r1x, r1y) = tp((L * 0.05, 0)), tp((L * 0.88, 0))
    return (f'<path d="{path(whole)}" fill="{LEAF}" stroke="{LEAF}" stroke-width="1.2" stroke-linejoin="round"/>'
            f'<path d="{path(lower)}" fill="{LEAF_SH}"/>'
            f'<path d="M{r0x:.1f},{r0y:.1f} L{r1x:.1f},{r1y:.1f}" stroke="{N.BG}" '
            f'stroke-width="{L / 42:.2f}" stroke-linecap="round" fill="none"/>')


def berry(rng, x, y, r):
    """Flat berry, darker half away from the light, calyx dot, ground-colour gap."""
    rot = rng.uniform(25, 65)
    return (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r * 1.22:.1f}" fill="{N.BG}"/>'
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{BERRY}"/>'
            f'<path d="M{x - r:.1f},{y:.1f} A{r:.1f},{r:.1f} 0 0 0 {x + r:.1f},{y:.1f} Z" fill="{BERRY_SH}" '
            f'transform="rotate({rot:.0f} {x:.1f} {y:.1f})"/>'
            f'<circle cx="{x + r * 0.32:.1f}" cy="{y - r * 0.32:.1f}" r="{r * 0.14:.1f}" fill="{N.BG}"/>')


def sprig(rng, x, y, scale, n_leaves, n_berries):
    out = []
    base = rng.uniform(0, 2 * math.pi)
    for i in range(n_leaves):
        a = base + (i - (n_leaves - 1) / 2) * rng.uniform(0.95, 1.35) + rng.normal(0, 0.08)
        L = 96 * scale * rng.uniform(0.9, 1.1)
        out.append(leaf(rng, x + 7 * scale * math.cos(a), y + 7 * scale * math.sin(a), a, L))
    r = 9.8 * scale
    spots = [(x, y)]
    while len(spots) < n_berries:
        a = rng.uniform(0, 2 * math.pi)
        p = (x + r * 2.0 * math.cos(a), y + r * 2.0 * math.sin(a))
        if all((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 > (r * 1.9) ** 2 for q in spots):
            spots.append(p)
    for bx, by in spots:
        out.append(berry(rng, bx, by, r * rng.uniform(0.9, 1.1)))
    return "".join(out)


def holly(W, H, seed):
    rng = np.random.default_rng(seed + 4242)
    out = []
    for fx, fy, sc, nl, nb in SPRIGS:
        out.append(sprig(rng, fx * W, fy * H, sc, nl, nb))
    for fx, fy, sc in LONE_LEAVES:
        out.append(leaf(rng, fx * W, fy * H, rng.uniform(0, 2 * math.pi), 96 * sc))
    for fx, fy in LOOSE_BERRIES:
        out.append(berry(rng, fx * W, fy * H, 9.0 * rng.uniform(0.9, 1.1)))
    return f'<g>{"".join(out)}</g>'


def build(width, height, seed=26):
    svg = N.build(width, height, seed)
    W, H = width / (height / N.REF_H), N.REF_H
    marker = '<g fill="none" stroke-linecap="round">'
    head, *groups = svg[:-len("</svg>")].split(marker)    # groups: deep, mid, light, gold
    groups = [marker + g for g in groups]
    return head + "".join(groups[:2]) + holly(W, H, seed) + "".join(groups[2:]) + "</svg>"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("width", type=int)
    ap.add_argument("height", type=int)
    ap.add_argument("out")
    ap.add_argument("--seed", type=int, default=26)
    a = ap.parse_args()
    with open(a.out, "w") as f:
        f.write(build(a.width, a.height, a.seed))
