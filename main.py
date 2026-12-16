"""Draw a tiny flour-dusted kitchen robot proudly holding a lopsided loaf.

Pure-stdlib renderer: shapes are rasterised on a 2x canvas, box-downsampled
for anti-aliasing, and encoded as a 1024x1024 PNG written to /output.
"""
import math
import os
import struct
import zlib

S = 2            # supersampling factor
W = H = 1024
CW, CH = W * S, H * S
px = bytearray(CW * CH * 3)


def put(x, y, rgb):
    if 0 <= x < CW and 0 <= y < CH:
        i = (y * CW + x) * 3
        px[i:i + 3] = bytes(rgb)


def span(y, x0, x1, rgb):
    y = int(round(y * S))
    if not 0 <= y < CH:
        return
    a = max(0, int(round(x0 * S)))
    b = min(CW - 1, int(round(x1 * S)))
    if b < a:
        return
    row = bytes(rgb) * (b - a + 1)
    i = (y * CW + a) * 3
    px[i:i + len(row)] = row


def rect(x0, y0, x1, y1, rgb):
    for yy in range(int(y0 * S), int(y1 * S)):
        span(yy / S, x0, x1, rgb)


def ellipse(cx, cy, rx, ry, rgb, rot=0.0):
    """Filled ellipse, optionally rotated by rot radians."""
    ext = math.hypot(rx, ry) + 2
    cosr, sinr = math.cos(rot), math.sin(rot)
    for yy in range(int((cy - ext) * S), int((cy + ext) * S)):
        y = yy / S
        # solve for x range on this scanline in rotated frame
        dy = y - cy
        # points: (dx*cos+dy*sin)^2/rx^2 + (-dx*sin+dy*cos)^2/ry^2 <= 1
        A = (cosr / rx) ** 2 + (sinr / ry) ** 2
        B = 2 * dy * (cosr * sinr / rx ** 2 - sinr * cosr / ry ** 2)
        C = (dy * sinr / rx) ** 2 + (dy * cosr / ry) ** 2 - 1
        disc = B * B - 4 * A * C
        if disc < 0:
            continue
        root = math.sqrt(disc)
        span(y, cx + (-B - root) / (2 * A), cx + (-B + root) / (2 * A), rgb)


def circle(cx, cy, r, rgb):
    ellipse(cx, cy, r, r, rgb)


def rrect(x0, y0, x1, y1, r, rgb):
    rect(x0 + r, y0, x1 - r, y1, rgb)
    rect(x0, y0 + r, x1, y1 - r, rgb)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, rgb)


def polygon(points, rgb):
    ys = [p[1] for p in points]
    for yy in range(int(min(ys) * S), int(max(ys) * S)):
        y = yy / S
        xs = []
        for (x1, y1), (x2, y2) in zip(points, points[1:] + points[:1]):
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(y, xs[i], xs[i + 1], rgb)


def line(x1, y1, x2, y2, width, rgb):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * S))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2, rgb)


def arc(cx, cy, r, a0, a1, width, rgb):
    steps = max(8, int(abs(a1 - a0) * r * S))
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        circle(cx + r * math.cos(a), cy + r * math.sin(a), width / 2, rgb)


# palette
CREAM = (255, 243, 214)
WALL = (255, 231, 196)
FLOOR = (238, 183, 130)
FLOOR_D = (222, 158, 104)
TEAL = (64, 170, 168)
TEAL_D = (38, 128, 130)
MINT = (168, 230, 207)
FACE = (255, 251, 238)
INK = (43, 52, 69)
PINK = (255, 150, 150)
RED = (232, 84, 84)
CRUST = (214, 138, 62)
CRUST_D = (176, 102, 40)
CRUST_L = (240, 178, 96)
FLOUR = (255, 255, 255)
WOOD = (166, 106, 62)
YELLOW = (255, 205, 84)

# --- background: warm kitchen wall, floor, window, shelf, bunting ---
rect(0, 0, W, H, WALL)
for i in range(64):  # soft vertical glow behind the robot
    r = 560 - i * 7
    ellipse(512, 500, r, r * 0.92, (255, 238 - i // 3, 205 - i // 2))
rect(0, 806, W, H, FLOOR)
for x in range(-200, 1200, 170):
    polygon([(x, 806), (x + 60, 806), (x - 40, 1024), (x - 110, 1024)], FLOOR_D)
rect(0, 798, W, 812, WOOD)

# window with sun (left)
rrect(66, 92, 300, 356, 26, WOOD)
rrect(86, 112, 280, 336, 16, (178, 226, 240))
circle(140, 168, 34, YELLOW)
ellipse(224, 176, 52, 24, FLOUR)
ellipse(252, 162, 36, 20, FLOUR)
rect(176, 112, 190, 336, WOOD)
rect(86, 216, 280, 230, WOOD)
rrect(52, 348, 314, 372, 10, WOOD)
for cx in (110, 183, 256):  # herb pots on the sill
    polygon([(cx - 24, 348), (cx + 24, 348), (cx + 16, 312), (cx - 16, 312)], RED)
    for dx, dy in ((-14, -34), (0, -46), (14, -34)):
        ellipse(cx + dx, 312 + dy, 13, 24, (92, 184, 110), rot=dx / 40)

# shelf with jars (right)
rect(716, 300, 972, 320, WOOD)
for cx, hgt, col in ((762, 92, (245, 170, 90)), (838, 118, (150, 205, 190)),
                     (918, 82, (245, 150, 150))):
    rrect(cx - 32, 320 - hgt, cx + 32, 320, 12, col)
    rrect(cx - 36, 312 - hgt, cx + 36, 330 - hgt, 8, WOOD)
    ellipse(cx, 320 - hgt / 2, 18, 14, FLOUR)

# bunting across the top
cols = [RED, YELLOW, TEAL, PINK, (150, 190, 245)]
for i in range(9):
    x = 60 + i * 112
    y = 36 + 26 * math.sin(i / 8 * math.pi)
    polygon([(x, y), (x + 72, y + 8), (x + 36, y + 78)], cols[i % len(cols)])

# --- the lopsided loaf, held high and leaning hard to the robot's left ---
# droopy big end on the left, skinny tail on the right: one clear comic idea
ellipse(512, 852, 300, 40, (205, 140, 90))          # soft shadow
ellipse(452, 268, 268, 150, CRUST_D, rot=-0.16)     # crust outline/shadow side
ellipse(448, 252, 262, 146, CRUST, rot=-0.16)
ellipse(330, 286, 150, 118, CRUST, rot=-0.35)       # the drooping bulge
ellipse(330, 272, 138, 104, CRUST_L, rot=-0.35)
ellipse(452, 214, 210, 92, CRUST_L, rot=-0.16)      # lit top
for i, (sx, sy) in enumerate(((330, 196), (452, 168), (572, 178))):
    # pale scoring slashes, following the lean
    ellipse(sx, sy, 58, 17, (255, 226, 168), rot=-0.5)
    ellipse(sx, sy + 8, 58, 10, CRUST_D, rot=-0.5)
for fx, fy, fr in ((262, 330, 26), (392, 140, 20), (618, 232, 22), (500, 300, 16)):
    ellipse(fx, fy, fr, fr * 0.55, FLOUR)            # flour dusting on crust
# steam curls
for sx in (356, 512, 648):
    arc(sx, 92, 26, math.pi * 0.9, math.pi * 1.9, 9, (255, 255, 255))
    arc(sx + 8, 52, 18, math.pi * 1.1, math.pi * 2.0, 8, (255, 255, 255))

# --- tiny robot, straining proudly under the loaf ---
# legs and feet planted wide
line(452, 742, 408, 828, 34, TEAL_D)
line(572, 742, 618, 828, 34, TEAL_D)
ellipse(398, 842, 58, 24, INK)
ellipse(630, 842, 58, 24, INK)
ellipse(398, 834, 58, 20, RED)
ellipse(630, 834, 58, 20, RED)
# arms stretched up, hands gripping the loaf underside
line(420, 612, 330, 420, 36, TEAL_D)
line(604, 612, 668, 428, 36, TEAL_D)
circle(326, 408, 34, TEAL)
circle(672, 416, 34, TEAL)
for dx in (-20, 0, 20):
    circle(326 + dx, 382, 13, TEAL)
    circle(672 + dx, 390, 13, TEAL)
# body
rrect(392, 566, 632, 764, 64, TEAL_D)
rrect(404, 556, 620, 754, 60, TEAL)
ellipse(512, 612, 86, 40, MINT)
# apron with a heart pocket
polygon([(448, 620), (576, 620), (596, 748), (428, 748)], FACE)
rect(448, 604, 576, 626, FACE)
circle(512, 690, 30, RED)
polygon([(484, 696), (540, 696), (512, 738)], RED)
circle(494, 676, 17, RED)
circle(530, 676, 17, RED)
# neck + head, tilted with effort
rect(484, 530, 540, 572, TEAL_D)
rrect(368, 356, 656, 556, 78, TEAL_D)
rrect(380, 344, 644, 544, 74, MINT)
rrect(404, 372, 620, 524, 58, FACE)
# ear caps + antenna with a flour-dusted bulb
circle(372, 456, 30, YELLOW)
circle(652, 456, 30, YELLOW)
line(512, 348, 512, 300, 12, TEAL_D)
circle(512, 288, 24, RED)
ellipse(503, 278, 12, 8, FLOUR)
# big earnest eyes looking up at the loaf
for ex in (462, 562):
    ellipse(ex, 448, 34, 42, INK)
    circle(ex - 10, 428, 12, FLOUR)
    circle(ex + 10, 462, 6, FLOUR)
arc(430, 402, 34, math.pi * 1.15, math.pi * 1.75, 10, INK)   # raised brows
arc(594, 402, 34, math.pi * 1.25, math.pi * 1.85, 10, INK)
ellipse(424, 500, 30, 17, PINK)                               # rosy cheeks
ellipse(600, 500, 30, 17, PINK)
arc(512, 478, 34, math.pi * 0.15, math.pi * 0.85, 11, INK)    # proud grin
ellipse(512, 512, 16, 10, RED)                                # tongue tip
# flour dust all over the robot
for fx, fy, fr in ((420, 372, 30), (606, 386, 24), (452, 584, 22),
                   (584, 724, 26), (398, 470, 16), (640, 500, 15),
                   (512, 356, 34), (470, 640, 14)):
    ellipse(fx, fy, fr, fr * 0.6, FLOUR)
# flour puffs kicked up at the feet + a dusting on the floor
for fx, fy, fr in ((300, 856, 42), (724, 856, 46), (512, 884, 60), (196, 896, 34)):
    ellipse(fx, fy, fr, fr * 0.42, FLOUR)
# sparkles of pride
for sx, sy, sr in ((176, 470, 26), (852, 452, 30), (792, 150, 22), (150, 640, 20)):
    polygon([(sx, sy - sr), (sx + sr * 0.28, sy - sr * 0.28), (sx + sr, sy),
             (sx + sr * 0.28, sy + sr * 0.28), (sx, sy + sr),
             (sx - sr * 0.28, sy + sr * 0.28), (sx - sr, sy),
             (sx - sr * 0.28, sy - sr * 0.28)], YELLOW)

# --- downsample 2x and encode PNG ---
out = bytearray(W * H * 3)
for y in range(H):
    for x in range(W):
        acc = [0, 0, 0]
        for dy in range(S):
            base = ((y * S + dy) * CW + x * S) * 3
            for dx in range(S):
                i = base + dx * 3
                acc[0] += px[i]
                acc[1] += px[i + 1]
                acc[2] += px[i + 2]
        o = (y * W + x) * 3
        out[o:o + 3] = bytes(v // (S * S) for v in acc)


def chunk(kind, data):
    body = kind + data
    return struct.pack(">I", len(data)) + body + struct.pack(
        ">I", zlib.crc32(body) & 0xFFFFFFFF)


raw = b"".join(b"\x00" + bytes(out[y * W * 3:(y + 1) * W * 3]) for y in range(H))
png = (b"\x89PNG\r\n\x1a\n"
       + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
       + chunk(b"IDAT", zlib.compress(raw, 9))
       + chunk(b"IEND", b""))

dest_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
os.makedirs(dest_dir, exist_ok=True)
with open(os.path.join(dest_dir, "entry.png"), "wb") as fh:
    fh.write(png)
print("wrote entry.png", len(png), "bytes")
