"""Shared bits for the Firn holiday wallpapers: brand palette and flat-shape SVG helpers."""
import math

import numpy as np

BG = "#22372C"        # Bergwald
TANNE = "#1B2D24"
DEEP = "#2B4537"
MID = "#2F4A3B"
LATSCHE = "#3D5A49"
FLECHTE = "#AFC0B3"
CREAM = "#F5F1E8"     # Edelweiss
KALK = "#E9E5DB"
KALK_D = "#D8D2C4"
SCHIEFER = "#5E5E57"
GOLD = "#D4A83C"      # Nordstern
GOLD_SH = "#B88F2E"
RED = "#B8322E"       # Stechpalme
RED_SH = "#8F2723"
SEE = "#2B6584"
SEE_H = "#7FB3CC"
STRAW = "#E2D2A2"
STRAW_SH = "#C9B783"

W, H = 2560, 1440


def world(pw, ph):
    """World is always 1440 high; width follows the screen's aspect ratio."""
    return 1440.0 * pw / ph, 1440.0


def svg(body, bg, pw=W, ph=H):
    w, h = world(pw, ph)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{pw}" height="{ph}" viewBox="0 0 {w:.1f} {h:.1f}">'
            f'<rect x="-20" y="-20" width="{w + 40:.1f}" height="{h + 40:.1f}" fill="{bg}"/>{body}</svg>')


_MARK = None


def mark(x, y, size, rot=0.0):
    """Firn's primary mark (edelweiss-flower-reverse.svg: forest flower for light grounds)."""
    global _MARK
    if _MARK is None:
        import os, re
        import xml.etree.ElementTree as ET
        here = os.path.dirname(os.path.abspath(__file__))
        src = next(p for p in (os.path.join(here, "edelweiss-flower-reverse.svg"), os.path.join(here, "..", "edelweiss-flower-reverse.svg")) if os.path.exists(p))
        root = ET.parse(src).getroot()
        g = [c for c in root if c.tag.endswith("}g")][0]
        raw = ET.tostring(g, encoding="unicode")
        raw = re.sub(r'\s(?:ns\d+|inkscape|sodipodi):[\w-]+="[^"]*"', "", raw)
        raw = re.sub(r"</?ns\d+:", lambda m: m.group(0).replace(m.group(0).split(":")[0].lstrip("</") + ":", ""), raw)
        raw = re.sub(r'\sxmlns(?::\w+)?="[^"]*"', "", raw)
        _MARK = raw
    return f'<g transform="translate({x:.1f},{y:.1f}) rotate({rot:.1f}) scale({size / 248:.4f})">{_MARK}</g>'



def poly(pts, fill, extra=""):
    return f'<path d="M' + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + f'Z" fill="{fill}"{extra}/>'


def smooth(pts, fill, extra="", closed=True):
    """Closed smooth path through points (quadratic via midpoints)."""
    n = len(pts)
    mid = lambda a, b: ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    m0 = mid(pts[-1], pts[0])
    d = [f"M{m0[0]:.1f},{m0[1]:.1f}"]
    for i in range(n):
        p, q = pts[i], pts[(i + 1) % n]
        m = mid(p, q)
        d.append(f"Q{p[0]:.1f},{p[1]:.1f} {m[0]:.1f},{m[1]:.1f}")
    return f'<path d="{" ".join(d)}Z" fill="{fill}"{extra}/>'


def line(pts, stroke, w, extra=""):
    return (f'<path d="M' + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts) +
            f'" fill="none" stroke="{stroke}" stroke-width="{w:.2f}" stroke-linecap="round" stroke-linejoin="round"{extra}/>')


def blob(rng, x, y, r, fill, k=14, wob=0.12, sq=1.0):
    pts = []
    ph = rng.uniform(0, 6.3)
    for i in range(k):
        a = 2 * math.pi * i / k
        rr = r * (1 + wob * math.sin(3 * a + ph) + rng.normal(0, wob / 3))
        pts.append((x + rr * math.cos(a), y + rr * sq * math.sin(a)))
    return smooth(pts, fill)


def lancet(cx, cy, ang, L, wd, tip_round=True):
    """The edelweiss bract: lancet, widest in the outer third, round tip."""
    pts = []
    for k in range(25):
        t = k / 24
        w = wd * math.sin(math.pi * t ** 0.62) ** 0.9
        pts.append((t * L, w))
    pts = pts + [(p[0], -p[1]) for p in pts[::-1]]
    ca, sa = math.cos(ang), math.sin(ang)
    return [(cx + a * ca - b * sa, cy + a * sa + b * ca) for a, b in pts]


def ridge(rng, x0, x1, y, amp, rough=0.55, levels=8, seed_pts=None):
    """Midpoint displacement ridge line from x0 to x1."""
    pts = seed_pts or [(x0, y + rng.normal(0, amp * 0.3)), (x1, y + rng.normal(0, amp * 0.3))]
    a = amp
    for _ in range(levels):
        new = [pts[0]]
        for p, q in zip(pts, pts[1:]):
            m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2 + rng.normal(0, a))
            new += [m, q]
        pts = new
        a *= rough
    return pts
