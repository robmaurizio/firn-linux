#!/usr/bin/env python3
"""Turn a Firn mark SVG into a truecolor half-block logo for fastfetch.

Each terminal cell shows two pixels (upper/lower half block), so a 24x24 px
render becomes 24 columns x 12 rows. Colours snap to the flat fills the SVG
itself uses, so the mark stays crisp instead of turning into blurry
in-between shades.

Usage: make_fastfetch_logo.py firn/firn.svg 24 logo.txt [PREVIEW.png]
"""
import io
import re
import subprocess
import sys

from PIL import Image

svg, cols, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
preview = sys.argv[4] if len(sys.argv) > 4 else None

# the mark's own palette, read from its fill="#rrggbb" attributes
with open(svg) as f:
    fills = sorted(set(re.findall(r'fill="#([0-9A-Fa-f]{6})"', f.read())))
PALETTE = [tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) for h in fills]
if not PALETTE:
    sys.exit(f"no flat fills found in {svg}")

# Render big, snap every pixel to the palette, then let each logo pixel take
# whichever colour covers most of its block. Averaging instead would invent
# in-between colours along edges (stray blue where snow meets forest).
S = 16
big = subprocess.run(["rsvg-convert", "-w", str(cols * S), svg], check=True, capture_output=True).stdout
img = Image.open(io.BytesIO(big)).convert("RGBA")
rows_px = round(img.height / S)
rows_px += rows_px % 2                               # even, two pixels per cell
img = img.resize((cols * S, rows_px * S), Image.LANCZOS)
src = img.load()


def snap(px):
    r, g, b, a = px
    if a < 128:
        return None                                  # transparent: terminal background shows
    return min(PALETTE, key=lambda c: (c[0] - r) ** 2 + (c[1] - g) ** 2 + (c[2] - b) ** 2)


def cell(x, y):
    votes = {}
    for j in range(y * S, y * S + S):
        for i in range(x * S, x * S + S):
            c = snap(src[i, j])
            votes[c] = votes.get(c, 0) + 1
    return max(votes, key=votes.get)


grid = [[cell(x, y) for x in range(cols)] for y in range(rows_px)]

lines = []
for y in range(0, rows_px, 2):
    line = ""
    for x in range(cols):
        top, bot = grid[y][x], grid[y + 1][x]
        if top is None and bot is None:
            line += "\x1b[0m "
        elif top is None:
            line += "\x1b[0m\x1b[38;2;%d;%d;%dm▄" % bot
        elif bot is None:
            line += "\x1b[0m\x1b[38;2;%d;%d;%dm▀" % top
        else:
            line += "\x1b[38;2;%d;%d;%dm\x1b[48;2;%d;%d;%dm▀" % (top + bot)
    lines.append(line + "\x1b[0m")
# drop fully empty rows top and bottom
while lines and lines[0].replace("\x1b[0m", "").strip() == "":
    lines.pop(0)
while lines and lines[-1].replace("\x1b[0m", "").strip() == "":
    lines.pop()
with open(out, "w") as f:
    f.write("\n".join(lines) + "\n")
print(f"{cols} cols x {len(lines)} rows")

if preview:                                          # how it looks in a dark terminal
    px, bg = 10, (24, 28, 26)                        # a cell is ~1:2, so each half-block pixel is square
    im = Image.new("RGB", (cols * px, rows_px * px), bg)
    for y in range(rows_px):
        for x in range(cols):
            if grid[y][x]:
                im.paste(grid[y][x], (x * px, y * px, x * px + px, y * px + px))
    im.save(preview)
