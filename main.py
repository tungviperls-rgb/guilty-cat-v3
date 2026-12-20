#!/usr/bin/env python3
"""Guilty Cat v3: a tuxedo cat caught red-handed, paws up in surrender.

Pure standard library. Draws a 1024x1024 cartoon scene with a tiny
rasterizer (2x supersampled, then box-downscaled) and writes a PNG
using zlib/struct only -- no PIL, no network, fully deterministic.
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2                      # supersampling factor for smooth edges
SW, SH = W * SS, H * SS
buf = bytearray(SW * SH * 3)


def _set(x, y, color):
    if 0 <= x < SW and 0 <= y < SH:
        i = (y * SW + x) * 3
        buf[i:i + 3] = bytes(color)


def rect(x0, y0, x1, y1, color):
    for y in range(int(y0 * SS), int(y1 * SS)):
        row = y * SW * 3
        for x in range(int(x0 * SS), int(x1 * SS)):
            i = row + x * 3
            buf[i:i + 3] = bytes(color)


def ellipse(cx, cy, rx, ry, color, rot=0.0):
    """Filled ellipse, optionally rotated (radians)."""
    cr, sr = math.cos(rot), math.sin(rot)
    ext = max(rx, ry)
    x_lo, x_hi = int((cx - ext) * SS), int((cx + ext) * SS) + 1
    y_lo, y_hi = int((cy - ext) * SS), int((cy + ext) * SS) + 1
    for py in range(y_lo, y_hi):
        dy = (py + 0.5) / SS - cy
        for px in range(x_lo, x_hi):
            dx = (px + 0.5) / SS - cx
            u = (dx * cr + dy * sr) / rx
            v = (-dx * sr + dy * cr) / ry
            if u * u + v * v <= 1.0:
                _set(px, py, color)


def ring(cx, cy, rx, ry, width, color):
    """Ellipse outline band of the given width."""
    ext = max(rx, ry) + width
    for py in range(int((cy - ext) * SS), int((cy + ext) * SS) + 1):
        dy = (py + 0.5) / SS - cy
        for px in range(int((cx - ext) * SS), int((cx + ext) * SS) + 1):
            dx = (px + 0.5) / SS - cx
            d = math.sqrt((dx / rx) ** 2 + (dy / ry) ** 2)
            if abs(d - 1.0) * min(rx, ry) <= width / 2:
                _set(px, py, color)


def polygon(points, color):
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    for py in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
        y = (py + 0.5) / SS
        for px in range(int(min(xs) * SS), int(max(xs) * SS) + 1):
            x = (px + 0.5) / SS
            inside = False
            j = len(points) - 1
            for i in range(len(points)):
                xi, yi = points[i]
                xj, yj = points[j]
                if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
                    inside = not inside
                j = i
            if inside:
                _set(px, py, color)


def line(x0, y0, x1, y1, width, color):
    """Thick line with round caps."""
    ext = width / 2 + 1
    x_lo = int((min(x0, x1) - ext) * SS)
    x_hi = int((max(x0, x1) + ext) * SS) + 1
    y_lo = int((min(y0, y1) - ext) * SS)
    y_hi = int((max(y0, y1) + ext) * SS) + 1
    dx, dy = x1 - x0, y1 - y0
    length2 = dx * dx + dy * dy or 1.0
    for py in range(y_lo, y_hi):
        y = (py + 0.5) / SS
        for px in range(x_lo, x_hi):
            x = (px + 0.5) / SS
            t = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / length2))
            ddx, ddy = x - (x0 + t * dx), y - (y0 + t * dy)
            if ddx * ddx + ddy * ddy <= (width / 2) ** 2:
                _set(px, py, color)


def curve(p0, p1, p2, width, color):
    """Quadratic bezier as a chain of thick segments."""
    prev = p0
    for i in range(1, 33):
        t = i / 32
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        line(prev[0], prev[1], x, y, width, color)
        prev = (x, y)


def rounded_rect(x0, y0, x1, y1, r, color):
    rect(x0 + r, y0, x1 - r, y1, color)
    rect(x0, y0 + r, x1, y1 - r, color)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        ellipse(cx, cy, r, r, color)


# 5x7 bitmap font for the one short punchline.
FONT = {
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    ",": ["00000", "00000", "00000", "00000", "01100", "00100", "01000"],
    " ": ["00000"] * 7,
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "?": ["01110", "10001", "00001", "00010", "00100", "00000", "00100"],
}


def text(s, cx, cy, scale, color):
    total_w = len(s) * 6 * scale - scale
    x = cx - total_w / 2
    y = cy - 7 * scale / 2
    for ch in s:
        glyph = FONT[ch]
        for row_i, row in enumerate(glyph):
            for col_i, bit in enumerate(row):
                if bit == "1":
                    rect(x + col_i * scale, y + row_i * scale,
                         x + (col_i + 1) * scale, y + (row_i + 1) * scale, color)
        x += 6 * scale


def paw_print(cx, cy, size, rot, color):
    """A coffee paw print: one pad plus three toes."""
    cr, sr = math.cos(rot), math.sin(rot)

    def place(dx, dy):
        return cx + dx * cr - dy * sr, cy + dx * sr + dy * cr

    px, py = place(0, size * 0.35)
    ellipse(px, py, size * 0.62, size * 0.5, color, rot)
    for dx, dy in ((-size * 0.62, -size * 0.28), (0, -size * 0.52),
                   (size * 0.62, -size * 0.28)):
        px, py = place(dx, dy)
        ellipse(px, py, size * 0.3, size * 0.38, color, rot)


def draw():
    # Palette
    wall = (247, 208, 138)
    wall_dot = (240, 190, 110)
    table = (138, 90, 51)
    table_dark = (112, 70, 38)
    cream = (255, 246, 224)
    ink = (43, 43, 51)          # tuxedo cat charcoal
    ink_soft = (62, 62, 74)
    white = (255, 252, 245)
    pink = (244, 143, 160)
    pink_dark = (224, 102, 128)
    coffee = (94, 52, 28)
    coffee_light = (140, 86, 46)
    mug = (110, 72, 180)        # purple mug (v1 teal, v2 red -- new axis)
    mug_dark = (82, 50, 140)
    mug_light = (150, 112, 214)
    teal = (24, 138, 140)

    # --- Room: warm wall, polka dots, wooden table ---
    rect(0, 0, W, H, wall)
    for gy in range(60, 700, 120):
        for gx in range(60 + (60 if (gy // 120) % 2 else 0), 1024, 120):
            ellipse(gx, gy, 13, 13, wall_dot)
    ellipse(390, 470, 360, 360, cream)            # halo behind the cat
    polygon([(0, 716), (1024, 716), (1024, 1024), (0, 1024)], table)
    rect(0, 716, 1024, 738, table_dark)
    for plank_y in (812, 908):
        rect(0, plank_y, 1024, plank_y + 7, table_dark)

    # Soft shadows on the table
    ellipse(390, 972, 300, 42, table_dark)
    ellipse(838, 912, 190, 36, table_dark)

    # --- Coffee spill + paw-print trail (the undeniable evidence) ---
    ellipse(792, 892, 238, 54, coffee)            # main puddle
    ellipse(700, 868, 120, 34, coffee)
    ellipse(792, 884, 180, 36, coffee_light)
    for dx, dy, r in ((560, 838, 15), (610, 912, 11), (962, 846, 13),
                      (928, 926, 9), (660, 812, 9)):
        ellipse(dx, dy, r, r * 0.7, coffee)      # splash droplets
    # Trail of prints in the foreground, from the puddle to the cat's feet.
    paw_print(862, 968, 32, -1.45, coffee)
    paw_print(762, 986, 32, -1.25, coffee)
    paw_print(668, 966, 32, -1.45, coffee)

    # --- Tipped purple mug, still leaking ---
    ring(874, 696, 56, 46, 24, mug_dark)          # handle, half behind body
    polygon([(742, 692), (902, 656), (926, 828), (764, 864)], mug)
    polygon([(742, 692), (902, 656), (910, 716), (750, 752)], mug_light)
    ellipse(752, 778, 38, 88, mug_dark, rot=0.18)  # open mouth
    ellipse(750, 778, 24, 68, coffee, rot=0.18)    # coffee inside
    polygon([(734, 830), (758, 822), (776, 884), (728, 884)], coffee)
    ellipse(838, 742, 34, 34, cream)               # mug logo dot
    ellipse(838, 742, 20, 20, mug_dark)

    # --- Cat tail curling around, tip twitching ---
    curve((560, 930), (700, 960), (700, 830), 46, ink)
    ellipse(700, 822, 30, 38, white)

    # --- Raised surrender arms (behind body edges) ---
    line(238, 720, 138, 500, 92, ink)             # left arm up
    line(548, 720, 648, 500, 92, ink)             # right arm up

    # --- Body ---
    ellipse(390, 782, 238, 222, ink)
    ellipse(390, 822, 132, 168, white)            # tuxedo chest
    ellipse(252, 962, 96, 44, ink)                # feet
    ellipse(528, 962, 96, 44, ink)
    ellipse(252, 952, 58, 30, white)
    ellipse(528, 952, 58, 30, white)
    for fx in (222, 252, 282, 498, 528, 558):     # toe lines
        line(fx, 936, fx, 962, 7, ink_soft)

    # --- Ears ---
    polygon([(196, 330), (222, 108), (368, 238)], ink)
    polygon([(584, 330), (558, 108), (412, 238)], ink)
    polygon([(228, 292), (242, 168), (322, 240)], pink)
    polygon([(552, 292), (538, 168), (458, 240)], pink)

    # --- Head ---
    ellipse(390, 448, 258, 222, ink)
    ellipse(390, 556, 158, 102, white)            # muzzle
    polygon([(352, 268), (428, 268), (408, 470), (372, 470)], white)  # blaze

    # Coffee splashed across the forehead and cheek -- caught red-handed.
    ellipse(512, 322, 46, 30, coffee, rot=0.5)
    ellipse(552, 362, 24, 17, coffee, rot=0.5)
    ellipse(478, 292, 18, 13, coffee)
    line(520, 340, 528, 398, 15, coffee)          # drip running down
    ellipse(529, 406, 11, 15, coffee)
    ellipse(238, 520, 30, 21, coffee, rot=-0.4)   # cheek splash
    line(232, 538, 226, 582, 12, coffee)

    # --- Face: wide eyes glancing away, brows up, whistling mouth ---
    ellipse(292, 448, 64, 80, white)
    ellipse(488, 448, 64, 80, white)
    ellipse(322, 420, 30, 40, ink)                # pupils look up-right
    ellipse(518, 420, 30, 40, ink)
    ellipse(334, 402, 11, 14, white)              # highlights
    ellipse(530, 402, 11, 14, white)
    curve((232, 348), (292, 318), (352, 344), 15, ink_soft)   # raised brows
    curve((428, 344), (488, 318), (548, 348), 15, ink_soft)
    polygon([(362, 528), (418, 528), (390, 562)], pink_dark)  # nose
    ellipse(390, 530, 30, 15, pink)
    curve((390, 562), (390, 586), (362, 600), 9, ink)         # mouth left
    ellipse(452, 592, 24, 24, ink)                # whistling "o" mouth
    ellipse(452, 592, 12, 12, pink_dark)
    # Whiskers
    for x0, y0, x1, y1 in ((268, 540, 128, 512), (268, 568, 138, 578),
                           (512, 540, 652, 512), (512, 568, 642, 578)):
        line(x0, y0, x1, y1, 8, white)
    # Whistle notes floating away
    for nx, ny, s in ((668, 372, 1.0), (726, 300, 0.8)):
        ellipse(nx, ny, 20 * s, 15 * s, teal, rot=-0.4)
        line(nx + 17 * s, ny - 4 * s, nx + 17 * s, ny - 62 * s, 9 * s, teal)
        polygon([(nx + 17 * s, ny - 62 * s), (nx + 48 * s, ny - 48 * s),
                 (nx + 17 * s, ny - 34 * s)], teal)

    # --- Surrender paws with pink pads and dripping coffee ---
    for px, py in ((128, 452), (658, 452)):
        ellipse(px, py, 72, 84, ink)
        ellipse(px, py + 26, 34, 28, pink)        # main pad
        for tx, ty in ((-44, -34), (-15, -52), (15, -52), (44, -34)):
            ellipse(px + tx, py + ty, 15, 19, pink)   # toe beans
        ellipse(px - 30, py + 58, 26, 18, coffee, rot=0.4)  # coffee stain
        line(px - 18, py + 72, px - 14, py + 122, 13, coffee)  # drip
        ellipse(px - 13, py + 132, 10, 14, coffee)

    # --- Speech bubble: the over-acted innocence ---
    polygon([(640, 196), (706, 196), (618, 292)], white)
    rounded_rect(606, 62, 972, 208, 42, white)
    text("WHO, ME?", 789, 136, 8, ink)


def encode_png():
    """Downscale the supersampled buffer and encode as PNG bytes."""
    raw = bytearray()
    for y in range(H):
        raw.append(0)                             # filter: none
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * SW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += buf[i]
                    g += buf[i + 1]
                    b += buf[i + 2]
            n = SS * SS
            raw += bytes((r // n, g // n, b // n))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    draw()
    png = encode_png()
    try:
        os.makedirs("/output", exist_ok=True)
        with open("/output/entry.png", "wb") as fh:
            fh.write(png)
    except OSError:
        with open("entry.png", "wb") as fh:
            fh.write(png)


if __name__ == "__main__":
    main()
