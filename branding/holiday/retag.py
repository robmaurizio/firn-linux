"""Replace the image generator's copy of the Firn mark on Päckchen's gift tag with the real SVG.

Usage: retag.py IN OUT X0 Y0 X1 Y1 MARK.svg [DEBUG.png]
(X0..Y1: a box around the tag, in image pixels)
"""
import io
import math
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image

src, out = sys.argv[1], sys.argv[2]
x0, y0, x1, y1 = map(int, sys.argv[3:7])
mark_svg = sys.argv[7]
debug = sys.argv[8] if len(sys.argv) > 8 else None

im = np.array(Image.open(src).convert("RGB"))
roi = im[y0:y1, x0:x1].copy()
hsv = cv2.cvtColor(roi, cv2.COLOR_RGB2HSV)
lab = cv2.cvtColor(roi, cv2.COLOR_RGB2LAB)
# the tag's paper: light and nearly unsaturated
cream = ((lab[..., 0] > 205) & (hsv[..., 1] < 40)).astype(np.uint8)
n, lbl, stats, _ = cv2.connectedComponentsWithStats(cream, 8)
tag_id = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
paper = (lbl == tag_id).astype(np.uint8)
# the tag's outline: convex hull of the paper (fills the mark and the hole)
cnts, _ = cv2.findContours(paper, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
hull = cv2.convexHull(max(cnts, key=cv2.contourArea))
tag = np.zeros_like(paper)
cv2.fillConvexPoly(tag, hull, 1)
inner = cv2.erode(tag, np.ones((9, 9), np.uint8))
ink = ((inner == 1) & (paper == 0)).astype(np.uint8)
# the mark is the biggest blob of ink on the tag (the punched hole is small)
n, lbl, stats, cents = cv2.connectedComponentsWithStats(cv2.dilate(ink, np.ones((7, 7), np.uint8)), 8)
mid = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
mark_mask = (lbl == mid).astype(np.uint8)
ys, xs = np.nonzero(mark_mask)
cx, cy = xs.mean(), ys.mean()

# tag angle from its long axis
rect = cv2.minAreaRect(hull)
(_, _), (rw, rh), ang = rect
if rw < rh:
    ang += 90
ang = ((ang + 90) % 180) - 90                      # long edge angle, degrees, clockwise-positive in image coords

# size of the old mark measured in the tag's own frame
t = math.radians(ang)
u = (xs - cx) * math.cos(t) + (ys - cy) * math.sin(t)
v = -(xs - cx) * math.sin(t) + (ys - cy) * math.cos(t)
size = max(u.max() - u.min(), v.max() - v.min())

# paint the old mark out with the tag's own paper colour
paper_px = roi[(paper == 1) & (inner == 1)]
fill = np.median(paper_px, axis=0).astype(np.uint8)
erase = cv2.dilate(mark_mask, np.ones((11, 11), np.uint8)) & inner
roi[erase == 1] = fill

# the real mark, upright in the tag's frame
png = subprocess.run(["rsvg-convert", "-w", str(int(size * 4)), mark_svg], check=True, capture_output=True).stdout
m = Image.open(io.BytesIO(png)).convert("RGBA")
m = m.resize((round(size), round(size * m.height / m.width)), Image.LANCZOS)
m = m.rotate(-ang, resample=Image.BICUBIC, expand=True)
base = Image.fromarray(roi)
base.paste(m, (round(cx - m.width / 2), round(cy - m.height / 2)), m)
im[y0:y1, x0:x1] = np.array(base)
Image.fromarray(im).save(out)
print(f"tag angle {ang:.1f} deg, mark {size:.0f} px at ({x0 + cx:.0f},{y0 + cy:.0f}), paper {tuple(fill)}")
if debug:
    Image.fromarray(im[y0:y1, x0:x1]).save(debug)
