#!/usr/bin/env python3
"""World's Worst Alarm Clock: Wake the Cat (v2).

A twin-bell alarm clock has completely given up: it is tucked into bed
beside a belly-up orange cat, eyes closed, snoring, one bell muffled by a
striped sock, a small white surrender flag drooping from the other bell,
and the cat's paw resting on its snooze button. No text, no numerals --
tick marks only.

Pure Python standard library. A small anti-aliased rasterizer (ellipses,
capsules, polygons, arcs) plus a hand-written PNG encoder (zlib/struct).
Deterministic: fixed seed, identical bytes on every run.
Output: /output/entry.png (1024x1024), mirrored to ./output/entry.png
next to this script when that directory exists.
"""

import math
import os
import random
import struct
import zlib

W = H = 1024
rng = random.Random(20261218)


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.buf = bytearray(w * h * 3)

    def blend(self, x, y, color, alpha):
        if alpha <= 0.0 or x < 0 or y < 0 or x >= self.w or y >= self.h:
            return
        i = (y * self.w + x) * 3
        if alpha >= 1.0:
            self.buf[i] = color[0]
            self.buf[i + 1] = color[1]
            self.buf[i + 2] = color[2]
        else:
            inv = 1.0 - alpha
            self.buf[i] = int(self.buf[i] * inv + color[0] * alpha)
            self.buf[i + 1] = int(self.buf[i + 1] * inv + color[1] * alpha)
            self.buf[i + 2] = int(self.buf[i + 2] * inv + color[2] * alpha)

    def rect(self, x0, y0, x1, y1, color, alpha=1.0):
        x0 = max(0, int(x0)); x1 = min(self.w, int(x1))
        y0 = max(0, int(y0)); y1 = min(self.h, int(y1))
        if x1 <= x0 or y1 <= y0:
            return
        if alpha >= 1.0:
            row = bytes(color) * (x1 - x0)
            for y in range(y0, y1):
                i = (y * self.w + x0) * 3
                self.buf[i:i + len(row)] = row
        else:
            for y in range(y0, y1):
                for x in range(x0, x1):
                    self.blend(x, y, color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0, angle=0.0):
        ca = math.cos(angle); sa = math.sin(angle)
        ex = math.sqrt((rx * ca) ** 2 + (ry * sa) ** 2) + 2
        ey = math.sqrt((rx * sa) ** 2 + (ry * ca) ** 2) + 2
        x0 = max(0, int(cx - ex)); x1 = min(self.w - 1, int(cx + ex))
        y0 = max(0, int(cy - ey)); y1 = min(self.h - 1, int(cy + ey))
        soft = min(rx, ry)
        for y in range(y0, y1 + 1):
            dy = y - cy
            for x in range(x0, x1 + 1):
                dx = x - cx
                u = dx * ca + dy * sa
                v = -dx * sa + dy * ca
                d = (u / rx) ** 2 + (v / ry) ** 2
                if d < 1.15:
                    a = alpha * max(0.0, min(1.0, (1.0 - math.sqrt(d)) * soft))
                    if a > 0.003:
                        self.blend(x, y, color, a)

    def circle(self, cx, cy, r, color, alpha=1.0):
        self.ellipse(cx, cy, r, r, color, alpha)

    def ring(self, cx, cy, rx, ry, color, alpha=1.0, inner=0.84, angle=0.0):
        ca = math.cos(angle); sa = math.sin(angle)
        ex = math.sqrt((rx * ca) ** 2 + (ry * sa) ** 2) + 2
        ey = math.sqrt((rx * sa) ** 2 + (ry * ca) ** 2) + 2
        x0 = max(0, int(cx - ex)); x1 = min(self.w - 1, int(cx + ex))
        y0 = max(0, int(cy - ey)); y1 = min(self.h - 1, int(cy + ey))
        for y in range(y0, y1 + 1):
            dy = y - cy
            for x in range(x0, x1 + 1):
                dx = x - cx
                u = dx * ca + dy * sa
                v = -dx * sa + dy * ca
                d = math.sqrt((u / rx) ** 2 + (v / ry) ** 2)
                if inner - 0.06 < d < 1.06:
                    a = alpha * max(0.0, min(1.0, (1.0 - abs(d - (1.0 + inner) / 2)
                                                  / ((1.0 - inner) / 2 + 0.06))))
                    if a > 0.003:
                        self.blend(x, y, color, a)

    def capsule(self, x1, y1, x2, y2, width, color, alpha=1.0):
        r = width / 2.0
        x0 = max(0, int(min(x1, x2) - r - 2)); x1b = min(self.w - 1, int(max(x1, x2) + r + 2))
        y0 = max(0, int(min(y1, y2) - r - 2)); y1b = min(self.h - 1, int(max(y1, y2) + r + 2))
        vx = x2 - x1; vy = y2 - y1
        length2 = vx * vx + vy * vy or 1.0
        for y in range(y0, y1b + 1):
            for x in range(x0, x1b + 1):
                t = ((x - x1) * vx + (y - y1) * vy) / length2
                t = max(0.0, min(1.0, t))
                px = x1 + t * vx; py = y1 + t * vy
                dist = math.hypot(x - px, y - py)
                if dist < r + 1.5:
                    a = alpha * max(0.0, min(1.0, r + 0.5 - dist))
                    if a > 0.003:
                        self.blend(x, y, color, a)

    def poly(self, points, color, alpha=1.0):
        ys = [p[1] for p in points]
        y0 = max(0, int(min(ys))); y1 = min(self.h - 1, int(max(ys)))
        n = len(points)
        for y in range(y0, y1 + 1):
            nodes = []
            for i in range(n):
                xa, ya = points[i]
                xb, yb = points[(i + 1) % n]
                if (ya <= y < yb) or (yb <= y < ya):
                    nodes.append(xa + (y - ya) * (xb - xa) / (yb - ya))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                xa = max(0, int(nodes[i])); xb = min(self.w, int(nodes[i + 1]) + 1)
                if xb > xa:
                    if alpha >= 1.0:
                        row = bytes(color) * (xb - xa)
                        j = (y * self.w + xa) * 3
                        self.buf[j:j + len(row)] = row
                    else:
                        for x in range(xa, xb):
                            self.blend(x, y, color, alpha)

    def arc(self, cx, cy, r, a0, a1, width, color, alpha=1.0, ry=None):
        ry = r if ry is None else ry
        steps = max(8, int(abs(a1 - a0) * max(r, ry) / 3))
        prev = None
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            p = (cx + r * math.cos(a), cy + ry * math.sin(a))
            if prev is not None:
                self.capsule(prev[0], prev[1], p[0], p[1], width, color, alpha)
            prev = p

    def star(self, cx, cy, r, color, alpha=1.0, rot=-math.pi / 2):
        pts = []
        for i in range(10):
            rad = r if i % 2 == 0 else r * 0.45
            a = rot + i * math.pi / 5
            pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
        self.poly(pts, color, alpha)


def shade(color, f):
    return tuple(max(0, min(255, int(c * f))) for c in color)


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


# ---------------------------------------------------------------- palette
WALL_TOP = (23, 58, 74)
WALL_BOT = (43, 105, 105)
WOOD = (122, 79, 50)
WOOD_D = (92, 57, 36)
CREAM = (255, 243, 214)
PILLOW = (250, 238, 210)
PILLOW_B = (196, 222, 228)
CAT = (232, 131, 58)
CAT_D = (196, 96, 38)
CAT_L = (246, 166, 92)
BELLY = (255, 231, 196)
PINK = (244, 150, 150)
CLOCK_RED = (201, 59, 50)
CLOCK_D = (158, 40, 36)
GOLD = (232, 178, 76)
INK = (52, 38, 34)
WHITE = (252, 250, 244)


def draw():
    c = Canvas(W, H)

    # ---- wall: vertical gradient + speckle texture
    for y in range(0, 760):
        c.rect(0, y, W, y + 1, mix(WALL_TOP, WALL_BOT, y / 760.0))
    c.rect(0, 760, W, H, mix(WALL_BOT, (30, 70, 72), 0.6))
    for _ in range(2600):
        x = rng.randrange(W); y = rng.randrange(740)
        c.blend(x, y, (255, 255, 230) if rng.random() < 0.5 else (10, 30, 36),
                rng.uniform(0.04, 0.12))

    # ---- star garland across the top
    pts = []
    for i in range(41):
        x = 30 + i * (964 / 40.0)
        y = 66 + 46 * math.sin(i / 40.0 * math.pi * 2.2) ** 2 + 14 * math.sin(i * 0.7)
        pts.append((x, y))
    for i in range(len(pts) - 1):
        c.capsule(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], 3,
                  (240, 220, 170), 0.75)
    for i in range(2, 40, 4):
        x, y = pts[i]
        c.capsule(x, y, x, y + 16, 3, (240, 220, 170), 0.8)
        c.star(x, y + 34, 17, GOLD, 0.95, rot=-math.pi / 2 + rng.uniform(-0.2, 0.2))
        c.star(x, y + 34, 9, (250, 214, 130), 0.9)

    # ---- round moon window, upper left
    c.circle(318, 212, 118, WOOD_D)
    c.circle(318, 212, 106, (18, 38, 66))
    for _ in range(70):
        a = rng.uniform(0, math.tau); rr = rng.uniform(0, 98)
        x = 318 + rr * math.cos(a); y = 212 + rr * math.sin(a)
        c.circle(x, y, rng.uniform(1.2, 2.8), (255, 248, 210), rng.uniform(0.5, 1.0))
    c.circle(352, 188, 44, (252, 238, 190))          # moon
    c.circle(330, 176, 40, (18, 38, 66))             # crescent cut
    c.capsule(318, 108, 318, 316, 9, WOOD_D, 0.9)    # mullions
    c.capsule(214, 212, 422, 212, 9, WOOD_D, 0.9)
    c.ring(318, 212, 114, 114, shade(WOOD, 1.15), 1.0, inner=0.93)

    # ---- headboard: planks + grain
    c.rect(52, 330, 972, 720, WOOD)
    for x in range(52, 973, 92):
        c.capsule(x, 336, x, 716, 5, WOOD_D, 0.8)
        for _ in range(7):
            gx = x + rng.uniform(10, 82)
            gy = rng.uniform(350, 640)
            c.capsule(gx, gy, gx + rng.uniform(-6, 6), gy + rng.uniform(40, 110),
                      2.5, shade(WOOD, rng.uniform(0.78, 1.18)), 0.5)
    c.rect(40, 308, 984, 348, shade(WOOD, 1.08))
    c.rect(40, 308, 984, 320, shade(WOOD, 1.28))
    for x in (92, 512, 932):
        c.circle(x, 328, 9, WOOD_D)
        c.circle(x - 3, 325, 3, shade(WOOD, 1.4), 0.8)

    # ---- pillows
    c.ellipse(238, 606, 222, 102, shade(PILLOW, 0.92), 1.0, angle=-0.06)
    c.ellipse(238, 596, 214, 94, PILLOW, 1.0, angle=-0.06)
    c.ring(238, 596, 200, 82, shade(PILLOW, 0.82), 0.7, inner=0.95, angle=-0.06)
    c.ellipse(782, 612, 228, 104, shade(PILLOW_B, 0.9), 1.0, angle=0.05)
    c.ellipse(782, 602, 220, 96, PILLOW_B, 1.0, angle=0.05)
    c.ring(782, 602, 206, 84, shade(PILLOW_B, 0.8), 0.7, inner=0.95, angle=0.05)
    for (px, py) in ((120, 560), (360, 640), (660, 650), (900, 560)):
        c.arc(px, py, 34, 0.3, 2.4, 4, (0, 0, 0), 0.08, ry=16)

    # soft shadows where the sleepers lie
    c.ellipse(410, 742, 300, 62, (20, 40, 44), 0.30)
    c.ellipse(765, 748, 225, 56, (20, 40, 44), 0.30)

    # ============================================================ the cat
    # ears (behind head)
    c.poly([(118, 500), (96, 392), (196, 440)], CAT_D)
    c.poly([(128, 482), (116, 416), (178, 448)], PINK)
    c.poly([(268, 448), (322, 356), (344, 472)], CAT_D)
    c.poly([(282, 446), (318, 386), (330, 458)], PINK)
    # body + belly
    c.ellipse(408, 662, 258, 168, CAT, 1.0, angle=-0.10)
    c.ellipse(408, 646, 246, 154, CAT_L, 0.55, angle=-0.10)
    c.ellipse(424, 682, 168, 112, BELLY, 1.0, angle=-0.08)
    c.ellipse(424, 668, 150, 96, (255, 240, 212), 0.8, angle=-0.08)
    # body stripes along the sides
    for i, (sx, sy, ang) in enumerate(((196, 600, 0.9), (214, 668, 1.1),
                                       (600, 596, -0.9), (622, 664, -1.1),
                                       (300, 540, 0.4), (520, 536, -0.4))):
        c.capsule(sx, sy, sx + 54 * math.cos(ang + 1.57), sy + 54 * math.sin(ang + 1.57),
                  13, CAT_D, 0.75)
    # head
    c.circle(212, 552, 132, CAT)
    c.circle(196, 530, 116, CAT_L, 0.45)
    for sx in (168, 212, 256):  # forehead stripes
        c.capsule(sx, 436, sx + (sx - 212) * 0.25, 478, 11, CAT_D, 0.8)
    c.ellipse(160, 596, 58, 42, BELLY, 0.95, angle=0.25)   # muzzle cheeks
    c.ellipse(262, 596, 58, 42, BELLY, 0.95, angle=-0.25)
    c.ellipse(112, 578, 30, 20, PINK, 0.55)                  # blush
    c.ellipse(314, 578, 30, 20, PINK, 0.55)
    # closed sleeping eyes (downward curves) + brows
    c.arc(152, 540, 30, 0.25, math.pi - 0.25, 8, INK, 0.9, ry=20)
    c.arc(274, 540, 30, 0.25, math.pi - 0.25, 8, INK, 0.9, ry=20)
    c.capsule(122, 498, 182, 508, 7, CAT_D, 0.7)
    c.capsule(244, 508, 304, 498, 7, CAT_D, 0.7)
    # nose + tiny open snore mouth
    c.poly([(196, 578), (228, 578), (212, 598)], (214, 96, 104))
    c.ellipse(212, 626, 17, 21, (120, 52, 52))
    c.ellipse(212, 636, 12, 10, PINK)
    c.arc(196, 606, 16, 0.2, math.pi - 0.4, 5, INK, 0.8, ry=11)
    c.arc(228, 606, 16, 0.6, math.pi - 0.2, 5, INK, 0.8, ry=11)
    # whiskers
    for (x1, y1, x2, y2) in ((120, 592, 34, 574), (122, 610, 40, 616),
                             (126, 626, 56, 650), (304, 592, 390, 574),
                             (302, 610, 384, 616), (298, 626, 368, 650)):
        c.capsule(x1, y1, x2, y2, 4, WHITE, 0.75)
    # raised front paw with toe beans
    c.capsule(306, 574, 262, 462, 62, CAT)
    c.ellipse(256, 446, 46, 52, CAT, 1.0, angle=0.25)
    c.ellipse(256, 458, 20, 16, PINK)
    for (tx, ty) in ((226, 420), (252, 408), (280, 418)):
        c.ellipse(tx, ty, 10, 13, PINK)
    c.capsule(292, 520, 268, 486, 10, CAT_D, 0.6)

    # fur texture: thousands of short strokes on head + body (not belly)
    fur_colors = (CAT_D, CAT_L, shade(CAT, 0.88), shade(CAT, 1.12))
    placed = 0
    while placed < 2400:
        if rng.random() < 0.42:
            a = rng.uniform(0, math.tau); rr = math.sqrt(rng.random()) * 122
            x = 212 + rr * math.cos(a); y = 552 + rr * math.sin(a)
            if math.hypot(x - 212, y - 600) < 78:   # keep muzzle clean
                continue
        else:
            a = rng.uniform(0, math.tau); rr = math.sqrt(rng.random())
            x = 408 + rr * 246 * math.cos(a); y = 662 + rr * 156 * math.sin(a)
            bx = (x - 424) / 172.0; by = (y - 682) / 116.0
            if bx * bx + by * by < 1.0:             # keep belly clean
                continue
        ang = rng.uniform(0, math.tau); ln = rng.uniform(7, 17)
        c.capsule(x, y, x + ln * math.cos(ang), y + ln * math.sin(ang),
                  rng.uniform(2.2, 3.6), rng.choice(fur_colors),
                  rng.uniform(0.16, 0.34))
        placed += 1

    # ====================================================== the alarm clock
    CX, CY, CR = 762, 552, 188
    # surrender flag on a drooping pole (behind right bell)
    c.capsule(896, 392, 946, 214, 9, WOOD_D)
    c.poly([(946, 214), (852, 238), (866, 302), (946, 282)], WHITE)
    c.poly([(946, 214), (900, 226), (906, 292), (946, 282)], (226, 224, 214))
    c.capsule(946, 214, 852, 238, 4, (190, 188, 176), 0.8)
    c.capsule(866, 302, 946, 282, 4, (190, 188, 176), 0.8)
    c.circle(946, 210, 10, GOLD)
    # bells + stems
    c.capsule(CX - 108, CY - 138, CX - 142, CY - 178, 20, CLOCK_D)
    c.capsule(CX + 108, CY - 138, CX + 142, CY - 178, 20, CLOCK_D)
    c.ellipse(CX - 150, CY - 182, 82, 56, GOLD, 1.0, angle=-0.62)
    c.ellipse(CX - 162, CY - 196, 62, 38, shade(GOLD, 1.16), 0.8, angle=-0.62)
    c.ellipse(CX + 150, CY - 182, 82, 56, GOLD, 1.0, angle=0.62)
    c.ellipse(CX + 162, CY - 196, 62, 38, shade(GOLD, 1.16), 0.8, angle=0.62)
    c.ring(CX - 150, CY - 182, 82, 56, shade(GOLD, 0.72), 0.85, inner=0.9, angle=-0.62)
    c.ring(CX + 150, CY - 182, 82, 56, shade(GOLD, 0.72), 0.85, inner=0.9, angle=0.62)
    # striped sock muffling the left bell
    c.ellipse(CX - 178, CY - 206, 58, 40, (240, 234, 220), 1.0, angle=-0.62)
    for i, t in enumerate((-30, -8, 14)):
        px = CX - 178 + t * 0.81; py = CY - 206 + t * 0.58
        c.capsule(px - 20, py + 26, px + 20, py - 26, 13,
                  CLOCK_RED if i % 2 == 0 else (70, 130, 140), 0.9)
    c.ring(CX - 178, CY - 206, 58, 40, (196, 186, 164), 0.9, inner=0.9, angle=-0.62)
    # drooping hammer between the bells
    c.capsule(CX, CY - 196, CX + 26, CY - 168, 10, CLOCK_D)
    c.circle(CX + 32, CY - 164, 15, CLOCK_D)
    # snooze button on top
    c.capsule(CX, CY - CR + 6, CX, CY - CR - 22, 18, CLOCK_D)
    c.ellipse(CX, CY - CR - 30, 46, 19, shade(CLOCK_RED, 1.12))
    c.ellipse(CX, CY - CR - 36, 38, 13, shade(CLOCK_RED, 1.3), 0.9)
    # body + face
    c.circle(CX, CY, CR, CLOCK_RED)
    c.circle(CX - 34, CY - 44, CR - 34, shade(CLOCK_RED, 1.13), 0.55)
    c.ring(CX, CY, CR - 4, CR - 4, CLOCK_D, 0.9, inner=0.965)
    c.circle(CX, CY, 156, CREAM)
    c.circle(CX - 26, CY - 34, 132, (255, 250, 232), 0.7)
    c.ring(CX, CY, 156, 156, shade(CREAM, 0.84), 0.9, inner=0.965)
    # tick marks only -- no numerals
    for i in range(12):
        a = i * math.pi / 6
        big = (i % 3 == 0)
        r1 = 126 if big else 134
        c.capsule(CX + r1 * math.cos(a), CY + r1 * math.sin(a),
                  CX + 146 * math.cos(a), CY + 146 * math.sin(a),
                  10 if big else 6, INK, 0.85)
    # droopy brows + closed sleeping eyes
    c.capsule(CX - 92, CY - 78, CX - 34, CY - 62, 9, CLOCK_D, 0.85)
    c.capsule(CX + 34, CY - 62, CX + 92, CY - 78, 9, CLOCK_D, 0.85)
    c.arc(CX - 62, CY - 44, 30, 0.25, math.pi - 0.25, 9, INK, 0.92, ry=20)
    c.arc(CX + 62, CY - 44, 30, 0.25, math.pi - 0.25, 9, INK, 0.92, ry=20)
    c.ellipse(CX - 104, CY + 26, 30, 19, PINK, 0.6)   # blush
    c.ellipse(CX + 104, CY + 26, 30, 19, PINK, 0.6)
    # hands drooping downward like a tired moustache
    c.capsule(CX, CY + 6, CX - 58, CY + 92, 17, INK, 0.92)
    c.capsule(CX, CY + 6, CX + 66, CY + 86, 13, INK, 0.92)
    c.circle(CX - 58, CY + 92, 11, INK, 0.92)
    c.circle(CX + 66, CY + 86, 9, INK, 0.92)
    # open snoring mouth below the hub
    c.ellipse(CX, CY + 52, 24, 31, (120, 52, 52))
    c.ellipse(CX, CY + 68, 16, 12, PINK)
    c.circle(CX, CY + 6, 15, CLOCK_RED)
    c.circle(CX - 4, CY + 1, 5, shade(CLOCK_RED, 1.35), 0.9)
    # glass highlight
    c.ellipse(CX - 84, CY - 92, 52, 26, WHITE, 0.20, angle=-0.7)

    # cat's other paw resting on the snooze button, in its sleep
    c.capsule(566, 572, 716, 402, 58, CAT)
    c.capsule(600, 540, 628, 508, 10, CAT_D, 0.55)
    c.capsule(646, 496, 674, 464, 10, CAT_D, 0.55)
    c.ellipse(738, 386, 52, 42, CAT, 1.0, angle=-0.35)
    for (tx, ty) in ((712, 362), (742, 354), (770, 364)):
        c.capsule(tx, ty, tx - 4, ty + 20, 5, CAT_D, 0.65)
    for _ in range(260):
        t = rng.random()
        x = 566 + (716 - 566) * t + rng.uniform(-22, 22)
        y = 572 + (402 - 572) * t + rng.uniform(-22, 22)
        ang = rng.uniform(0, math.tau); ln = rng.uniform(6, 14)
        c.capsule(x, y, x + ln * math.cos(ang), y + ln * math.sin(ang),
                  2.8, rng.choice(fur_colors), rng.uniform(0.15, 0.3))

    # ==================================================== foreground quilt
    patches = [(196, 84, 74), (222, 164, 74), (74, 138, 140), (240, 226, 196),
               (172, 96, 116), (96, 116, 160)]
    for y in range(724, H):
        for x in range(W):
            top = 756 + 17 * math.sin(x / 128.0) + 9 * math.sin(x / 47.0 + 1.0)
            if y < top:
                continue
            col = x // 128; row = (y - 724) // 104
            base = patches[(col + row * 2) % len(patches)]
            # woven dot pattern
            dx = (x % 36) - 18; dy = (y % 36) - 18
            f = 1.0
            if dx * dx + dy * dy < 26:
                f = 1.13
            # stitched seams (dashed)
            if (x % 128 < 3 and y % 18 < 9) or ((y - 724) % 104 < 3 and x % 18 < 9):
                f = 0.78
            # fold shading near the wavy top edge + darker skirt
            depth = y - top
            if depth < 26:
                f *= 0.86 + depth / 26.0 * 0.14
            if y > 948:
                f *= 0.82
            noise = (((x * 73856093) ^ (y * 19349663)) & 15) - 8
            c.blend(x, y, tuple(max(0, min(255, int(v * f) + noise)) for v in base), 1.0)
    # folded top band of the quilt
    band = []
    for x in range(0, W + 1, 16):
        band.append((x, 756 + 17 * math.sin(x / 128.0) + 9 * math.sin(x / 47.0 + 1.0)))
    band += [(W, 806), (0, 806)]
    # (band shading drawn as soft strokes along the fold instead of a fill)
    for i in range(len(band) - 3):
        x1, y1 = band[i]; x2, y2 = band[i + 1]
        c.capsule(x1, y1 + 4, x2, y2 + 4, 7, WHITE, 0.20)
        c.capsule(x1, y1 + 34, x2, y2 + 34, 6, (0, 0, 0), 0.13)

    # hind paws on top of the quilt, toe beans up (right paw shifted left
    # so the clock's feet get their own clear space on the quilt)
    for (px, py, ang) in ((252, 856, -0.35), (540, 868, 0.3)):
        c.ellipse(px, py + 14, 92, 52, (30, 30, 40), 0.20, angle=ang)
        c.ellipse(px, py, 90, 56, CAT, 1.0, angle=ang)
        c.ellipse(px, py + 8, 34, 24, PINK, 0.95, angle=ang)
        for k in (-1, 0, 1):
            tx = px + k * 44 * math.cos(ang) + 30 * math.sin(ang)
            ty = py + k * 44 * math.sin(ang) - 34 * math.cos(ang)
            c.ellipse(tx, ty, 14, 17, PINK, 0.95, angle=ang)
        for _ in range(150):
            a = rng.uniform(0, math.tau); rr = math.sqrt(rng.random())
            x = px + rr * 84 * math.cos(a); y = py + rr * 50 * math.sin(a)
            if math.hypot((x - px) / 40.0, (y - py - 8) / 30.0) < 1.0:
                continue
            ang2 = rng.uniform(0, math.tau); ln = rng.uniform(6, 13)
            c.capsule(x, y, x + ln * math.cos(ang2), y + ln * math.sin(ang2),
                      2.8, rng.choice(fur_colors), rng.uniform(0.15, 0.3))

    # striped tail: a smooth sampled curve (not straight segments) curling
    # over the quilt, bands drawn across the curve direction, cream tip
    def tail_point(t):
        # quadratic bezier from under the cat, sweeping left along the quilt
        p0 = (618, 818); p1 = (470, 972); p2 = (228, 918)
        return ((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
                (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1])
    tail_pts = [tail_point(i / 28.0) for i in range(29)]
    for i in range(len(tail_pts) - 1):
        c.capsule(tail_pts[i][0], tail_pts[i][1] + 11,
                  tail_pts[i + 1][0], tail_pts[i + 1][1] + 11,
                  40, (30, 30, 40), 0.16)
    for i in range(len(tail_pts) - 1):
        wdt = 42 - 12 * (i / len(tail_pts))          # taper toward the tip
        c.capsule(tail_pts[i][0], tail_pts[i][1],
                  tail_pts[i + 1][0], tail_pts[i + 1][1], wdt, CAT)
    for t in (0.22, 0.45, 0.68, 0.88):
        tx, ty = tail_point(t)
        nx, ny = tail_point(min(1.0, t + 0.03))
        dx, dy = nx - tx, ny - ty
        dl = math.hypot(dx, dy) or 1.0
        pxn, pyn = -dy / dl, dx / dl                  # perpendicular to curve
        c.capsule(tx - pxn * 17, ty - pyn * 17, tx + pxn * 17, ty + pyn * 17,
                  14, CAT_D, 0.65)
    tip_x, tip_y = tail_point(1.0)
    c.circle(tip_x, tip_y, 17, BELLY)

    # clock feet: thin wire legs emerging from under the quilt fold with
    # flat oval feet planted on the quilt (splayed, exhausted) + shadows
    for (lx, fx, ang) in ((700, 668, -0.28), (824, 856, 0.28)):
        c.ellipse(fx, 856, 52, 15, (30, 30, 40), 0.22, angle=ang)
        c.capsule(lx, 772, fx, 832, 13, CLOCK_D)
        c.capsule(lx, 772, fx, 832, 5, shade(CLOCK_RED, 1.25), 0.7)
        c.ellipse(fx, 842, 47, 18, CLOCK_D, 1.0, angle=ang)
        c.ellipse(fx, 836, 36, 11, shade(CLOCK_RED, 1.08), 0.95, angle=ang)

    # snore bubbles (no letters): cat's rise left, clock's rise right
    for (bx, by, br) in ((336, 452, 15), (382, 392, 23), (444, 318, 33),
                         (922, 520, 14), (952, 462, 20)):
        c.circle(bx, by, br, (205, 232, 244), 0.30)
        c.ring(bx, by, br, br, (225, 244, 252), 0.85, inner=0.88)
        c.circle(bx - br * 0.35, by - br * 0.35, max(3, br * 0.22), WHITE, 0.85)

    # gentle bottom vignette rows
    for i in range(70):
        c.rect(0, H - 70 + i, W, H - 69 + i, (12, 22, 30), 0.012 * (i / 70.0) * 8)

    return c


# ---------------------------------------------------------------- PNG out
def write_png(canvas, path):
    raw = bytearray()
    stride = canvas.w * 3
    for y in range(canvas.h):
        raw.append(0)
        raw += canvas.buf[y * stride:(y + 1) * stride]
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", canvas.w, canvas.h, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 6))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    canvas = draw()
    written = []
    try:
        os.makedirs("/output", exist_ok=True)
        written.append(("/output/entry.png", write_png(canvas, "/output/entry.png")))
    except OSError:
        pass
    local_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
    try:
        os.makedirs(local_dir, exist_ok=True)
        local = os.path.join(local_dir, "entry.png")
        written.append((local, write_png(canvas, local)))
    except OSError:
        pass
    for path, size in written:
        print(f"wrote {path} ({size} bytes, {W}x{H})")
    if not written:
        raise SystemExit("could not write entry.png anywhere")


if __name__ == "__main__":
    main()
