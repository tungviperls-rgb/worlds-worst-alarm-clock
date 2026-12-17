#!/usr/bin/env python3
"""World's Worst Alarm Clock: Wake the Cat.

One wordless frame: a giant twin-bell alarm clock has leapt onto the
bed and is screaming itself hoarse -- bells clanging, arms flailing,
sweat flying, sound waves bouncing off one flopped ear -- while the
huge orange cat sprawls belly-up across the mattress, tongue out,
snore bubbles rising, utterly unreachable.

Pure Python standard library only: a small supersampling rasterizer
(drawn at 2048x2048, box-downsampled to 1024x1024) plus a PNG encoder
built on zlib/struct. No network, no Pillow, no text anywhere in the
image (the clock face carries tick marks, never numerals).
"""

import math
import os
import struct
import zlib

SS = 2                      # supersampling factor
W = H = 1024                # final size
SW, SH = W * SS, H * SS     # supersampled canvas

# Palette: dawn bedroom, bold flat shapes, two hot focal colours.
WALL_TOP = (34, 38, 82)     # deep indigo
WALL_BOT = (74, 66, 122)    # dawn violet
WALL_DOT = (92, 84, 142)
FLOOR = (122, 79, 52)
FLOOR_DARK = (96, 60, 40)
RUG = (168, 62, 78)
RUG_RING = (226, 170, 104)
WOOD = (146, 94, 58)
WOOD_DARK = (112, 68, 42)
SHEET = (250, 238, 214)
BLANKET = (32, 140, 138)    # teal
BLANKET_DARK = (24, 110, 110)
BLANKET_DOT = (120, 214, 200)
PILLOW = (255, 248, 230)
INK = (40, 26, 34)
ORANGE = (244, 142, 40)     # the cat
ORANGE_DARK = (204, 102, 22)
ORANGE_LIGHT = (252, 178, 92)
CREAM = (255, 241, 216)
PINK = (246, 148, 158)
RED = (214, 44, 44)         # the clock
RED_DARK = (162, 28, 32)
RED_LIGHT = (244, 102, 84)
FACE = (255, 246, 224)
GOLD = (248, 188, 64)
MOUTH = (110, 24, 36)
TONGUE = (238, 110, 128)
SKY_TOP = (255, 176, 102)   # sunrise
SKY_BOT = (255, 222, 150)
SUN = (255, 240, 180)
CURTAIN = (196, 74, 92)
SOUND = (255, 214, 84)
SWEAT = (140, 214, 250)
BUBBLE = (196, 228, 252)
SHADOW = (52, 44, 92)

buf = bytearray(SW * SH * 3)


def fill_rect(x0, y0, x1, y1, color):
    x0, y0 = max(0, int(x0 * SS)), max(0, int(y0 * SS))
    x1, y1 = min(SW, int(x1 * SS)), min(SH, int(y1 * SS))
    if x1 <= x0 or y1 <= y0:
        return
    row = bytes(color) * (x1 - x0)
    for y in range(y0, y1):
        i = (y * SW + x0) * 3
        buf[i:i + len(row)] = row


def ellipse(cx, cy, rx, ry, color):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    y0, y1 = int(cy - ry), int(cy + ry) + 1
    col = bytes(color)
    for y in range(max(0, y0), min(SH, y1)):
        dy = (y - cy) / ry
        if abs(dy) > 1:
            continue
        span = rx * math.sqrt(1 - dy * dy)
        xa, xb = max(0, int(cx - span)), min(SW, int(cx + span) + 1)
        if xb <= xa:
            continue
        i = (y * SW + xa) * 3
        buf[i:i + (xb - xa) * 3] = col * (xb - xa)


def ellipse_rot(cx, cy, rx, ry, deg, color):
    """Ellipse rotated by deg (clockwise on screen)."""
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    reach = max(rx, ry) + 2
    col = bytes(color)
    for fy in range(int(cy - reach), int(cy + reach) + 1):
        for fx in range(int(cx - reach), int(cx + reach) + 1):
            dx, dy = fx - cx, fy - cy
            u = (dx * ca + dy * sa) / rx
            v = (-dx * sa + dy * ca) / ry
            if u * u + v * v <= 1.0:
                x, y = fx * SS, fy * SS
                for yy in (y, y + 1):
                    if 0 <= yy < SH:
                        i = (yy * SW + x) * 3
                        if 0 <= x < SW - 1:
                            buf[i:i + 6] = col * 2


def polygon(points, color):
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    y0, y1 = max(0, int(min(ys))), min(SH, int(max(ys)) + 1)
    n = len(pts)
    col = bytes(color)
    for y in range(y0, y1):
        nodes = []
        for i in range(n):
            x1, yy1 = pts[i]
            x2, yy2 = pts[(i + 1) % n]
            if (yy1 <= y < yy2) or (yy2 <= y < yy1):
                nodes.append(x1 + (y - yy1) / (yy2 - yy1) * (x2 - x1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            xa, xb = max(0, int(nodes[i])), min(SW, int(nodes[i + 1]) + 1)
            j = (y * SW + xa) * 3
            buf[j:j + (xb - xa) * 3] = col * (xb - xa)


def capsule(x1, y1, x2, y2, radius, color):
    """Thick line segment with round caps (distance-to-segment test)."""
    x1, y1, x2, y2, r = x1 * SS, y1 * SS, x2 * SS, y2 * SS, radius * SS
    xa, xb = max(0, int(min(x1, x2) - r)), min(SW, int(max(x1, x2) + r) + 1)
    ya, yb = max(0, int(min(y1, y2) - r)), min(SH, int(max(y1, y2) + r) + 1)
    dx, dy = x2 - x1, y2 - y1
    length2 = dx * dx + dy * dy or 1.0
    col = bytes(color)
    for y in range(ya, yb):
        base = y * SW * 3
        for x in range(xa, xb):
            t = ((x - x1) * dx + (y - y1) * dy) / length2
            t = 0.0 if t < 0 else (1.0 if t > 1 else t)
            px, py = x1 + t * dx - x, y1 + t * dy - y
            if px * px + py * py <= r * r:
                i = base + x * 3
                buf[i:i + 3] = col


def polyline(points, radius, color):
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        capsule(x1, y1, x2, y2, radius, color)
    for x, y in points:
        ellipse(x, y, radius, radius, color)


def arc(cx, cy, rx, ry, start_deg, end_deg, radius, color, steps=48):
    pts = []
    for i in range(steps + 1):
        a = math.radians(start_deg + (end_deg - start_deg) * i / steps)
        pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    polyline(pts, radius, color)


def outlined_ellipse(cx, cy, rx, ry, fill, outline=INK, width=7):
    ellipse(cx, cy, rx + width, ry + width, outline)
    ellipse(cx, cy, rx, ry, fill)


def speckle(x0, y0, x1, y1, count, colors, seed, rmax=3):
    """Deterministic confetti grain so flat areas feel printed, not empty."""
    state = seed
    for _ in range(count):
        state = (state * 1103515245 + 12345) & 0x7FFFFFFF
        x = x0 + state % max(1, x1 - x0)
        state = (state * 1103515245 + 12345) & 0x7FFFFFFF
        y = y0 + state % max(1, y1 - y0)
        state = (state * 1103515245 + 12345) & 0x7FFFFFFF
        r = 1 + state % rmax
        ellipse(x, y, r, r, colors[state % len(colors)])


def star(cx, cy, r, color):
    polygon([(cx, cy - r), (cx + r * 0.28, cy - r * 0.28),
             (cx + r, cy), (cx + r * 0.28, cy + r * 0.28),
             (cx, cy + r), (cx - r * 0.28, cy + r * 0.28),
             (cx - r, cy), (cx - r * 0.28, cy - r * 0.28)], color)


def draw_room():
    # dawn wall: horizontal gradient bands + wallpaper grain
    bands = 28
    for i in range(bands):
        t = i / (bands - 1)
        col = tuple(int(WALL_TOP[c] + (WALL_BOT[c] - WALL_TOP[c]) * t)
                    for c in range(3))
        fill_rect(0, i * 860 // bands, W, (i + 1) * 860 // bands + 1, col)
    speckle(0, 0, W, 850, 2600, [WALL_DOT, (58, 54, 106)], seed=1712)
    # floor planks + rug
    fill_rect(0, 856, W, H, FLOOR)
    for y in (896, 940, 984):
        fill_rect(0, y, W, y + 5, FLOOR_DARK)
    for x in (140, 420, 700, 940):
        fill_rect(x, 856, x + 5, H, FLOOR_DARK)
    speckle(0, 860, W, H, 700, [FLOOR_DARK, (140, 94, 62)], seed=99)
    ellipse(512, 962, 430, 58, RUG)
    ellipse(512, 962, 378, 44, RUG_RING)
    ellipse(512, 962, 330, 34, RUG)

    # sunrise window, top right: the morning the cat is ignoring
    fill_rect(706, 52, 972, 356, WOOD_DARK)
    for i in range(16):
        t = i / 15
        col = tuple(int(SKY_TOP[c] + (SKY_BOT[c] - SKY_TOP[c]) * t)
                    for c in range(3))
        fill_rect(722, 68 + i * 17, 956, 68 + (i + 1) * 17 + 1, col)
    ellipse(839, 318, 86, 86, SUN)              # sun clearing the sill
    ellipse(839, 318, 62, 62, (255, 248, 206))
    for ang in (200, 235, 270, 305, 340):       # rays
        a = math.radians(ang)
        capsule(839 + 104 * math.cos(a), 318 + 104 * math.sin(a),
                839 + 138 * math.cos(a), 318 + 138 * math.sin(a), 7, GOLD)
    fill_rect(831, 68, 847, 340, WOOD_DARK)     # mullions
    fill_rect(722, 196, 956, 212, WOOD_DARK)
    polygon([(706, 52), (782, 52), (758, 356), (706, 356)], CURTAIN)
    polygon([(972, 52), (896, 52), (920, 356), (972, 356)], CURTAIN)
    for x in (730, 752, 926, 948):
        capsule(x, 70, x - 8, 340, 5, (164, 54, 74))
    fill_rect(692, 40, 986, 58, GOLD)           # curtain rod
    ellipse(692, 49, 14, 14, GOLD)
    ellipse(986, 49, 14, 14, GOLD)

    # little fish picture on the wall, dreaming of breakfast
    fill_rect(64, 84, 252, 232, WOOD_DARK)
    fill_rect(80, 100, 236, 216, (168, 220, 232))
    ellipse(146, 158, 46, 26, ORANGE)
    polygon([(186, 158), (222, 132), (222, 184)], ORANGE_DARK)
    ellipse(126, 150, 6, 6, INK)
    arc(112, 160, 12, 10, 60, 300, 4, INK, steps=20)
    for bx, by in ((96, 122), (116, 110), (206, 116)):
        ellipse(bx, by, 7, 7, BUBBLE)


def draw_bed():
    # headboard, mattress, blanket: the cat's fortress
    fill_rect(28, 372, 150, 872, WOOD)
    fill_rect(28, 372, 150, 404, WOOD_DARK)
    for x in (58, 92, 122):
        capsule(x, 420, x, 850, 5, WOOD_DARK)
    ellipse(89, 362, 34, 30, WOOD_DARK)
    fill_rect(120, 700, 992, 856, WOOD)         # bed base
    fill_rect(120, 700, 992, 726, WOOD_DARK)
    for x in (176, 920):                        # legs
        fill_rect(x, 856, x + 34, 936, WOOD_DARK)
    outlined_ellipse(556, 716, 448, 62, SHEET, width=6)   # mattress top
    # blanket draped over the right two thirds, patterned
    polygon([(430, 690), (992, 668), (992, 872), (470, 872),
             (428, 780)], BLANKET)
    polygon([(430, 690), (992, 668), (992, 706), (436, 728)], BLANKET_DARK)
    speckle(470, 720, 980, 860, 900, [BLANKET_DOT, BLANKET_DARK], seed=4242)
    for x in (560, 700, 840):                   # fold lines
        capsule(x, 716, x - 26, 856, 6, BLANKET_DARK)
    # pillow under the royal head
    ellipse_rot(452, 648, 168, 66, -6, INK)
    ellipse_rot(452, 644, 160, 60, -6, PILLOW)
    ellipse_rot(452, 636, 128, 40, -6, (255, 252, 240))


def draw_cat():
    # tail first: curls off the right edge of the bed, tip twitching
    tail = [(880, 700), (962, 724), (986, 792), (952, 852), (892, 862),
            (862, 826)]
    polyline(tail, 36, INK)
    polyline(tail, 29, ORANGE)
    for x, y in ((958, 748), (972, 812), (916, 856)):
        ellipse(x, y, 16, 26, ORANGE_DARK)
    polyline(tail[-2:], 29, ORANGE)
    ellipse(862, 826, 29, 29, ORANGE)

    # hind leg kicked up in the air, toe beans to the ceiling
    capsule(806, 640, 884, 500, 52, INK)
    capsule(806, 640, 884, 500, 45, ORANGE)
    capsule(852, 556, 884, 500, 45, ORANGE_LIGHT)
    outlined_ellipse(896, 472, 56, 66, ORANGE)
    ellipse(896, 486, 30, 36, PINK)             # main pad
    for dx, dy in ((-34, -34), (0, -46), (34, -34)):
        ellipse(896 + dx, 472 + dy, 13, 16, PINK)

    # the great sprawled body, belly to the sky
    ellipse_rot(668, 664, 318, 178, -7, INK)
    ellipse_rot(668, 660, 310, 170, -7, ORANGE)
    ellipse_rot(668, 628, 300, 150, -7, ORANGE_LIGHT)
    ellipse_rot(668, 660, 310, 170, -7, ORANGE)
    ellipse_rot(676, 648, 196, 118, -7, CREAM)  # belly
    speckle(520, 560, 850, 740, 500, [(255, 226, 188), CREAM], seed=777)
    # flank stripes hugging the body curve
    for dx, dy, tilt in ((-268, -60, 30), (-282, 6, 18), (262, -84, -34),
                         (288, -18, -20), (272, 52, -8)):
        capsule(668 + dx, 660 + dy, 668 + dx - tilt, 660 + dy + 54,
                12, ORANGE_DARK)
    # front paw draped limp over the belly, utterly relaxed
    capsule(540, 600, 636, 700, 46, INK)
    capsule(540, 600, 636, 700, 39, ORANGE)
    outlined_ellipse(648, 712, 52, 42, CREAM)
    for t in (-24, 0, 24):
        capsule(648 + t, 692, 648 + t, 722, 4, INK)
    # second front paw flopped out toward the clock, waving it away
    capsule(478, 668, 388, 724, 44, INK)
    capsule(478, 668, 388, 724, 37, ORANGE)
    outlined_ellipse(372, 732, 50, 40, CREAM)
    for t in (-22, 0, 22):
        capsule(372 + t, 714, 372 + t, 742, 4, INK)

    # head: tipped back on the pillow, blissful, unreachable
    # far ear upright, near ear flopped shut against the noise
    polygon([(392, 420), (362, 292), (474, 356)], INK)
    polygon([(400, 408), (382, 322), (452, 364)], ORANGE)
    polygon([(408, 392), (398, 342), (436, 366)], PINK)
    ellipse_rot(584, 428, 78, 40, 38, INK)       # flopped ear
    ellipse_rot(582, 424, 70, 33, 38, ORANGE)
    ellipse_rot(586, 428, 44, 18, 38, PINK)
    outlined_ellipse(472, 508, 168, 150, ORANGE)
    ellipse(472, 470, 150, 118, ORANGE_LIGHT)
    ellipse(472, 508, 168, 150, ORANGE)
    for dx, tilt in ((-64, -16), (0, 0), (64, 16)):   # forehead stripes
        capsule(472 + dx, 372, 472 + dx + tilt, 428, 12, ORANGE_DARK)
    for s in (-1, 1):                           # cheek stripes
        capsule(472 + s * 154, 512, 472 + s * 102, 526, 10, ORANGE_DARK)
        capsule(472 + s * 148, 556, 472 + s * 100, 562, 10, ORANGE_DARK)
    ellipse(472, 586, 104, 72, CREAM)           # muzzle
    ellipse(352, 566, 40, 24, PINK)             # blush of deep sleep
    ellipse(592, 566, 40, 24, PINK)
    # eyes sealed in happy downward curves, lashes and all
    for s in (-1, 1):
        arc(472 + s * 78, 492, 44, 30, 15, 165, 10, INK)
        capsule(472 + s * 120, 506, 472 + s * 136, 520, 6, INK)
    # nose, open snoring mouth, tongue lolling out sideways
    polygon([(450, 556), (494, 556), (472, 582)], PINK)
    ellipse_rot(472, 618, 40, 30, 0, INK)
    ellipse_rot(472, 618, 34, 24, 0, MOUTH)
    ellipse_rot(496, 640, 30, 16, 24, INK)
    ellipse_rot(496, 638, 25, 12, 24, TONGUE)
    capsule(488, 632, 506, 644, 4, (214, 84, 104))
    # drool bead of profound unconsciousness
    ellipse(428, 644, 10, 14, SWEAT)
    ellipse(424, 638, 4, 5, (255, 255, 255))
    # whiskers, slack
    for s in (-1, 1):
        for dy, tilt in ((-14, -18), (8, 2), (30, 24)):
            capsule(472 + s * 84, 580 + dy, 472 + s * 216, 580 + dy + tilt,
                    5, INK)


def draw_clock():
    # The world's worst alarm clock, mid-leap on the mattress, leaning
    # into the cat's face and screaming. Centre (232, 452), tilted.
    cx, cy, tilt = 232, 452, 12
    a = math.radians(tilt)
    ca, sa = math.cos(a), math.sin(a)

    def R(x, y):
        dx, dy = x - cx, y - cy
        return (cx + dx * ca - dy * sa, cy + dx * sa + dy * ca)

    # vibration arcs behind it: the whole clock is shaking
    for r in (196, 232, 268):
        arc(cx - 6, cy, r, r, 128, 232, 9, SOUND)
    # motion swoosh under the leap
    arc(cx + 10, cy + 196, 150, 44, 18, 162, 8, BUBBLE)

    # legs: kicked out mid-jump, little shoes
    for (hx, hy, kx, ky, fx, fy) in ((176, 584, 118, 656, 84, 640),
                                     (292, 584, 344, 664, 386, 690)):
        polyline([R(hx, hy), R(kx, ky), R(fx, fy)], 17, INK)
        ex, ey = R(fx, fy)
        ellipse_rot(ex, ey, 40, 24, tilt - 14, INK)
        ellipse_rot(ex, ey - 4, 34, 19, tilt - 14, GOLD)
    # arms flailing: one up in despair, one jabbing at the cat
    polyline([R(104, 452), R(38, 372), R(58, 288)], 16, INK)
    hx, hy = R(58, 288)
    outlined_ellipse(hx, hy, 30, 34, FACE, width=6)
    for dx, dy in ((-24, -30), (0, -40), (24, -30)):
        capsule(hx, hy - 20, hx + dx, hy + dy, 8, INK)
    polyline([R(356, 500), R(404, 560), R(372, 624)], 16, INK)
    hx, hy = R(372, 624)
    outlined_ellipse(hx, hy, 30, 32, FACE, width=6)
    for dx, dy in ((-26, 22), (0, 34), (26, 22)):
        capsule(hx, hy + 18, hx + dx, hy + dy, 8, INK)

    # twin bells + hammer, clanging
    for s in (-1, 1):
        bx, by = R(cx + s * 108, cy - 158)
        ellipse_rot(bx, by, 76, 58, tilt + s * 32, INK)
        ellipse_rot(bx, by, 68, 50, tilt + s * 32, GOLD)
        ellipse_rot(bx - 18, by - 16, 30, 16, tilt + s * 32, (255, 224, 140))
        # bell motion arcs
        arc(bx, by, 96, 80, 190 if s < 0 else 268,
            268 if s < 0 else 350, 8, SOUND)
    hx, hy = R(cx, cy - 196)
    capsule(*R(cx, cy - 150), hx, hy, 10, INK)
    outlined_ellipse(hx, hy, 24, 24, RED, width=6)

    # body: fat red disc, cream face
    ellipse(cx, cy, 166, 166, INK)
    ellipse(cx, cy, 158, 158, RED)
    ellipse(cx - 44, cy - 52, 104, 96, RED_LIGHT)
    ellipse(cx, cy, 158, 158, RED)
    ellipse(cx, cy, 132, 132, INK)
    ellipse(cx, cy, 125, 125, FACE)
    speckle(cx - 110, cy - 110, cx + 110, cy + 110, 260,
            [(255, 238, 204), FACE], seed=31337)
    ellipse(cx, cy, 125, 125, FACE)
    # tick marks only -- no numerals, no text
    for k in range(12):
        ang = math.radians(k * 30 - 90 + tilt)
        r0 = 96 if k % 3 == 0 else 104
        capsule(cx + r0 * math.cos(ang), cy + r0 * math.sin(ang),
                cx + 116 * math.cos(ang), cy + 116 * math.sin(ang),
                7 if k % 3 == 0 else 5, INK)
    # hands stuck at seven, quivering
    for ang_deg, length, width in ((-90, 84, 11), (118, 66, 13)):
        ang = math.radians(ang_deg + tilt)
        capsule(cx, cy, cx + length * math.cos(ang),
                cy + length * math.sin(ang), width, INK)
    outlined_ellipse(cx, cy - 66, 13, 13, RED, width=5)  # centre, shifted up

    # face: eyes squeezed shut in fury, brows knotted, mouth a cavern
    for s in (-1, 1):
        ex, ey = R(cx + s * 56, cy - 34)
        arc(ex, ey, 30, 20, 195, 345, 10, INK)          # squeezed eye
        bx1, by1 = R(cx + s * 88, cy - 88)
        bx2, by2 = R(cx + s * 30, cy - 62)
        capsule(bx1, by1, bx2, by2, 11, INK)            # angry brow
    # anger vein popping on the forehead
    vx, vy = R(cx, cy - 96)
    for dx, dy in ((-20, -14), (20, -14), (-20, 14), (20, 14)):
        capsule(vx, vy, vx + dx, vy + dy, 8, RED_DARK)
    # screaming mouth, wide open toward the cat
    mx, my = R(cx + 14, cy + 62)
    ellipse_rot(mx, my, 62, 52, tilt, INK)
    ellipse_rot(mx, my, 55, 45, tilt, MOUTH)
    ellipse_rot(mx + 6, my + 26, 34, 18, tilt, TONGUE)  # tongue
    for dx in (-30, -6, 18):                            # upper teeth
        tx, ty = R(cx + 14 + dx, cy + 30)
        polygon([(tx - 10, ty), (tx + 10, ty), (tx, ty + 22)], (255, 255, 255))
    # cheeks puffed red with effort
    for s in (-1, 1):
        px, py = R(cx + s * 96, cy + 44)
        ellipse(px, py, 26, 18, (248, 150, 130))

    # sweat drops flying off in every direction
    for (x, y, r, ang) in ((84, 210, 17, -30), (150, 150, 13, -12),
                           (330, 168, 15, 24), (404, 262, 12, 40),
                           (52, 420, 13, -60), (392, 420, 11, 55)):
        ellipse_rot(x, y, r * 0.72, r, ang, SWEAT)
        ellipse(x - r * 0.25, y - r * 0.3, r * 0.22, r * 0.3, (255, 255, 255))


def draw_effects():
    # sound waves blasting from the clock's mouth toward the cat's ear,
    # bouncing off the flopped ear in a little starburst of nothing
    for r, wdt in ((58, 11), (104, 11), (150, 10)):
        arc(300, 540, r, r * 0.92, -46, 46, wdt, SOUND)
    star(618, 402, 30, GOLD)
    star(662, 452, 20, SOUND)
    star(596, 356, 18, SOUND)
    # snore bubbles drifting up from the cat's nose, growing, serene
    for x, y, r in ((512, 540, 14), (548, 486, 20), (592, 420, 27),
                    (646, 344, 36), (712, 262, 46)):
        ellipse(x, y, r, r, BUBBLE)
        ellipse(x, y, r - 6, r - 6, (226, 242, 253))
        ellipse(x - r * 0.34, y - r * 0.36, r * 0.2, r * 0.26, (255, 255, 255))
    # slippers waiting on the rug, ignored by everyone
    for x, flip in ((300, 1), (428, -1)):
        ellipse_rot(x, 946, 66, 30, flip * 8, INK)
        ellipse_rot(x, 942, 60, 25, flip * 8, CURTAIN)
        ellipse_rot(x - flip * 26, 934, 30, 18, flip * 8, (226, 128, 146))
        ellipse(x + flip * 34, 922, 16, 14, CREAM)      # pom-pom
    # blanket tassels along the hem, alternating teal and gold
    for i, x in enumerate(range(492, 984, 36)):
        polygon([(x, 868), (x + 20, 868), (x + 10, 900)],
                GOLD if i % 2 else BLANKET_DARK)
    # last stars of the night still twinkling on the wall between the
    # picture and the window, plus a denser printed grain in the
    # background bands so the flat colour feels like a storybook page
    for x, y, r in ((330, 96, 15), (452, 62, 11), (566, 128, 14),
                    (648, 70, 10), (398, 196, 10), (612, 216, 12),
                    (292, 262, 11), (520, 262, 9)):
        star(x, y, r, (255, 232, 160))
    speckle(270, 8, 690, 188, 1600, [WALL_DOT, (58, 54, 106), (120, 110, 170)],
            seed=20261217)
    speckle(8, 858, 480, 890, 400, [FLOOR_DARK, (140, 94, 62)], seed=555)


def draw():
    draw_room()
    draw_bed()
    draw_cat()
    draw_clock()
    draw_effects()


def downsample():
    """Box-downsample the supersampled buffer to 1024x1024 RGB rows."""
    rows = []
    for y in range(H):
        row = bytearray(W * 3)
        top = (2 * y) * SW * 3
        bot = (2 * y + 1) * SW * 3
        for x in range(W):
            i = top + 2 * x * 3
            j = bot + 2 * x * 3
            o = x * 3
            row[o] = (buf[i] + buf[i + 3] + buf[j] + buf[j + 3]) // 4
            row[o + 1] = (buf[i + 1] + buf[i + 4] + buf[j + 1] + buf[j + 4]) // 4
            row[o + 2] = (buf[i + 2] + buf[i + 5] + buf[j + 2] + buf[j + 5]) // 4
        rows.append(bytes(row))
    return rows


def write_png(path, rows):
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    raw = b"".join(b"\x00" + r for r in rows)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    draw()
    rows = downsample()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    try:
        os.makedirs(out_dir, exist_ok=True)
        path = os.path.join(out_dir, "entry.png")
        size = write_png(path, rows)
    except OSError:
        path = os.path.join(os.getcwd(), "entry.png")
        size = write_png(path, rows)
    print("wrote %s (%dx%d, %d bytes)" % (path, W, H, size))


if __name__ == "__main__":
    main()
