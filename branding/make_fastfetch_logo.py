#!/usr/bin/env python3
"""Turn the edelweiss mark into a truecolor half-block logo for fastfetch.

Each terminal cell shows two pixels (upper/lower half block), so a 20x20 px
render becomes 20 columns x 10 rows. Colours snap to the brand palette so the
flower stays crisp instead of turning into blurry in-between shades.

Usage: LUMA=110 make_fastfetch_logo.py edelweiss-emoji.svg 24 logo.txt [PREVIEW.png]
"""
import io
import subprocess
import sys

from PIL import Image

svg, cols, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
preview = sys.argv[4] if len(sys.argv) > 4 else None

LUMA = int(__import__("os").environ.get("LUMA", 190))  # above: petal; below: outline or heart
PALETTE = {                     # brand colours present in the mark
    "snow": (244, 241, 234),
    "forest": (34, 55, 44),
    "gold": (212, 168, 60),
}

# render big, then downsample with a box filter for clean coverage
big = subprocess.run(["rsvg-convert", "-w", str(cols * 16), svg], check=True, capture_output=True).stdout
img = Image.open(io.BytesIO(big)).convert("RGBA")
rows_px = round(img.height * cols / img.width)
rows_px += rows_px % 2                               # even, two pixels per cell
small = img.resize((cols, rows_px), Image.BOX)


def snap(px):
    r, g, b, a = px
    if a < 110:
        return None                                  # transparent: terminal background shows
    if max(r, g, b) - min(r, g, b) > 70 and r > g > b:
        return PALETTE["gold"]                       # only genuinely gold pixels
    return PALETTE["snow"] if (0.3 * r + 0.59 * g + 0.11 * b) > LUMA else PALETTE["forest"]


grid = [[snap(small.getpixel((x, y))) for x in range(cols)] for y in range(rows_px)]
# the mark's thin dark outline is noise at this size on a dark terminal: drop
# forest pixels that touch the outside, keep the forest heart of the flower
outside = lambda x, y: not (0 <= x < cols and 0 <= y < rows_px) or grid[y][x] is None
grid = [[None if (c == PALETTE["forest"] and any(outside(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))) else c
         for x, c in enumerate(row)] for y, row in enumerate(grid)]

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
