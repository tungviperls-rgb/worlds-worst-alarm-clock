#!/usr/bin/env python3
"""World's Worst Alarm Clock: Wake the Cat (v4).

One wordless gag, drawn entirely in code with the Python standard library:
a huge orange cat is fast asleep ON TOP of the alarm clock, which it has
flattened into a mattress. Bells splayed, legs kicked out, spiral dizzy
eyes, tongue out -- the alarm never stood a chance.

Deterministic: no randomness, no external assets. Same SHA every run.
Output: 1024x1024 PNG (entry.png) in $MAKEFUN_OUTPUT_DIR or /output.
"""

import math
import os
import struct
import zlib
from pathlib import Path

W = H = 1024

# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)

    def set(self, x, y, rgb):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(rgb)

    def blend(self, x, y, rgb, a):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            for k in range(3):
                self.px[i + k] = int(self.px[i + k] * (1 - a) + rgb[k] * a)

    def rect(self, x0, y0, x1, y1, rgb):
        for y in range(max(0, y0), min(self.h, y1)):
            i = (y * self.w + max(0, x0)) * 3
            row = bytes(rgb) * (min(self.w, x1) - max(0, x0))
            self.px[i:i + len(row)] = row

    def vgrad(self, x0, y0, x1, y1, top, bottom):
        for y in range(y0, y1):
            t = (y - y0) / max(1, y1 - y0)
            rgb = tuple(int(top[k] + (bottom[k] - top[k]) * t) for k in range(3))
            self.rect(x0, y, x1, y + 1, rgb)

    def ellipse(self, cx, cy, rx, ry, rgb):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            dy = (y - cy) / ry
            if abs(dy) > 1:
                continue
            dx = rx * math.sqrt(1 - dy * dy)
            self.rect(int(cx - dx), y, int(cx + dx) + 1, y + 1, rgb)

    def circle(self, cx, cy, r, rgb):
        self.ellipse(cx, cy, r, r, rgb)

    def ring(self, cx, cy, rx, ry, width, rgb, a0=0.0, a1=math.tau):
        steps = max(24, int(max(rx, ry) * 2.2))
        for s in range(steps + 1):
            a = a0 + (a1 - a0) * s / steps
            self.circle(cx + rx * math.cos(a), cy + ry * math.sin(a),
                        width / 2, rgb)

    def polygon(self, pts, rgb):
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                self.rect(int(xs[j]), y, int(xs[j + 1]) + 1, y + 1, rgb)

    def line(self, x1, y1, x2, y2, width, rgb):
        steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * 1.5))
        for s in range(steps + 1):
            t = s / steps
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2, rgb)

    def curve(self, pts, width, rgb):
        """Smooth polyline through pts (Catmull-Rom), stamped as circles."""
        p = [pts[0]] + list(pts) + [pts[-1]]
        for i in range(len(p) - 3):
            for s in range(41):
                t = s / 40
                t2, t3 = t * t, t * t * t
                xy = []
                for k in range(2):
                    xy.append(0.5 * ((2 * p[i + 1][k])
                                     + (-p[i][k] + p[i + 2][k]) * t
                                     + (2 * p[i][k] - 5 * p[i + 1][k]
                                        + 4 * p[i + 2][k] - p[i + 3][k]) * t2
                                     + (-p[i][k] + 3 * p[i + 1][k]
                                        - 3 * p[i + 2][k] + p[i + 3][k]) * t3))
                self.circle(xy[0], xy[1], width / 2, rgb)

    def spiral(self, cx, cy, rmax, width, rgb):
        steps = 140
        for s in range(steps + 1):
            t = s / steps
            a = t * math.tau * 2.2
            r = rmax * t
            self.circle(cx + r * math.cos(a), cy + r * math.sin(a),
                        width / 2, rgb)

    def star(self, cx, cy, r, rgb):
        pts = []
        for i in range(8):
            a = i * math.pi / 4 - math.pi / 2
            rr = r if i % 2 == 0 else r * 0.38
            pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
        self.polygon(pts, rgb)

    def rounded_rect(self, x0, y0, x1, y1, r, rgb):
        self.rect(x0 + r, y0, x1 - r, y1, rgb)
        self.rect(x0, y0 + r, x1, y1 - r, rgb)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.circle(cx, cy, r, rgb)


def save_png(canvas, path):
    raw = bytearray()
    stride = canvas.w * 3
    for y in range(canvas.h):
        raw.append(0)
        raw += canvas.px[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", canvas.w, canvas.h,
                                         8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png)
    os.chmod(path, 0o644)
    return path


# ---------------------------------------------------------------- palette
INK = (43, 34, 52)
WALL_TOP, WALL_BOT = (38, 52, 92), (74, 74, 120)
FLOOR, FLOOR_D = (122, 82, 58), (100, 66, 46)
CREAM = (255, 243, 214)
TEAL, TEAL_D = (24, 150, 150), (15, 105, 112)
RED, RED_D = (228, 72, 66), (178, 44, 48)
ORANGE, ORANGE_D, ORANGE_L = (245, 146, 52), (214, 104, 30), (255, 196, 110)
PINK = (248, 150, 160)
GOLD = (255, 205, 84)


def draw():
    c = Canvas(W, H)

    # ---- room: dawn bedroom -------------------------------------------
    c.vgrad(0, 0, W, 800, WALL_TOP, WALL_BOT)
    c.rect(0, 800, W, H, FLOOR)
    for i, y in enumerate(range(800, H, 56)):          # floor boards
        c.rect(0, y, W, y + 5, FLOOR_D)
        c.rect((i * 263) % W, y, (i * 263) % W + 5, y + 56, FLOOR_D)
    c.rect(0, 786, W, 806, (56, 44, 78))               # skirting

    # window with sunrise (right), curtains
    c.rounded_rect(636, 64, 956, 404, 26, (52, 40, 74))
    c.vgrad(656, 84, 936, 384, (255, 176, 92), (255, 224, 150))
    c.circle(796, 330, 92, (255, 214, 96))             # rising sun
    c.circle(796, 330, 74, (255, 232, 140))
    c.ellipse(712, 150, 62, 24, (255, 240, 210))       # clouds
    c.ellipse(884, 116, 54, 20, (255, 240, 210))
    c.polygon([(656, 384), (760, 300), (856, 384)], (196, 110, 92))  # hills
    c.polygon([(800, 384), (896, 316), (936, 384)], (168, 92, 84))
    c.rect(788, 84, 804, 384, (52, 40, 74))            # frame cross
    c.rect(656, 226, 936, 242, (52, 40, 74))
    for x0 in (612, 932):                              # curtains
        c.polygon([(x0, 44), (x0 + 66, 44), (x0 + 46, 430),
                   (x0 + 8, 430)], (150, 62, 96))
        for k in range(3):
            c.line(x0 + 16 + k * 18, 60, x0 + 14 + k * 14, 414, 7,
                   (122, 46, 78))
    c.rect(600, 36, 992, 54, (52, 40, 74))             # curtain rod
    c.circle(600, 45, 15, GOLD)
    c.circle(992, 45, 15, GOLD)

    # picture frame with crescent moon (left wall, no text)
    c.rounded_rect(76, 92, 300, 316, 14, (52, 40, 74))
    c.rect(94, 110, 282, 298, (30, 40, 84))
    c.circle(196, 196, 58, GOLD)
    c.circle(226, 178, 50, (30, 40, 84))
    for sx, sy, sr in ((126, 142, 13), (256, 262, 11), (130, 268, 9)):
        c.star(sx, sy, sr, CREAM)

    # shelf with plant + tiny spare clock silhouette
    c.rect(84, 438, 330, 456, (84, 58, 44))
    c.polygon([(132, 438), (196, 438), (186, 392), (142, 392)], RED)
    for a in (-0.9, -0.45, 0.0, 0.45, 0.9):
        c.line(164, 396, 164 + 58 * math.sin(a), 396 - 62 * math.cos(a),
               11, (64, 160, 96))
        c.circle(164 + 62 * math.sin(a), 392 - 66 * math.cos(a), 15,
                 (84, 186, 112))
    c.circle(268, 402, 34, TEAL)
    c.circle(268, 402, 26, CREAM)
    c.line(268, 402, 268, 384, 6, INK)
    c.line(268, 402, 282, 408, 6, INK)
    c.circle(240, 366, 13, RED)
    c.circle(296, 366, 13, RED)

    # rug
    c.ellipse(512, 884, 452, 118, (150, 62, 96))
    c.ellipse(512, 884, 398, 96, (178, 84, 116))
    c.ellipse(512, 884, 330, 74, (204, 116, 140))
    for a in range(0, 360, 30):
        c.circle(512 + 364 * math.cos(math.radians(a)),
                 884 + 85 * math.sin(math.radians(a)), 9, CREAM)

    # slippers + yarn ball on the floor
    for cx in (128, 224):
        c.ellipse(cx, 952, 58, 26, TEAL)
        c.ellipse(cx - 16, 938, 34, 22, TEAL_D)
        c.circle(cx - 44, 930, 15, CREAM)
    c.circle(906, 940, 42, (120, 92, 200))
    for a in (0.3, 1.2, 2.1, 3.0):
        c.ring(906, 940, 40, 16, 6, (92, 66, 168), a, a + 2.4)
    c.curve([(872, 968), (800, 986), (736, 962), (676, 982)], 7,
            (120, 92, 200))

    # ---- the flattened alarm clock (the mattress) ----------------------
    # splayed legs first (behind body)
    c.line(300, 800, 196, 896, 26, TEAL_D)
    c.line(724, 800, 828, 896, 26, TEAL_D)
    c.ellipse(186, 904, 42, 18, INK)
    c.ellipse(838, 904, 42, 18, INK)
    # squashed bells, flopped flat and splayed wide at both sides so the
    # twin-bell alarm silhouette reads instantly, even at thumbnail size
    for cx, flip in ((122, -1), (902, 1)):
        c.line(cx - flip * 74, 676, cx, 622, 22, INK)      # bent stem
        c.ellipse(cx, 626, 118, 72, RED)
        c.ellipse(cx, 612, 118, 62, (240, 96, 88))
        c.ellipse(cx + flip * 40, 644, 66, 36, RED_D)      # bell mouth
        c.ellipse(cx + flip * 40, 644, 46, 23, (120, 30, 40))
        c.circle(cx - flip * 58, 582, 15, (255, 190, 170))  # highlight
        c.line(cx + flip * 40, 656, cx + flip * 52, 700, 9, INK)
        c.circle(cx + flip * 54, 710, 17, GOLD)            # dangling clapper
        c.ring(cx + flip * 54, 710, 17, 17, 6, (214, 160, 52))
    # bent hammer poking out behind the cat, left
    c.line(252, 612, 206, 540, 14, INK)
    c.circle(200, 532, 24, GOLD)
    c.circle(200, 532, 24, GOLD)
    c.ring(200, 532, 24, 24, 7, (214, 160, 52))
    # squashed body: wide oval rim + cream face
    c.ellipse(512, 706, 378, 142, TEAL_D)
    c.ellipse(512, 694, 378, 142, TEAL)
    c.ellipse(512, 698, 332, 116, CREAM)
    c.ellipse(512, 712, 332, 102, (255, 238, 196))
    # face dots (plain dots only -- no numbers)
    for a_deg in range(0, 360, 30):
        a = math.radians(a_deg)
        c.circle(512 + 296 * math.cos(a), 698 + 96 * math.sin(a),
                 11 if a_deg % 90 == 0 else 7, INK)
    # squashed hands, drooping
    c.line(512, 716, 420, 762, 15, INK)
    c.line(512, 716, 612, 750, 11, RED)
    c.circle(512, 716, 17, INK)
    # dizzy spiral eyes + wavy mouth + tongue (visible lower face)
    c.spiral(408, 756, 30, 8, INK)
    c.spiral(616, 756, 30, 8, INK)
    c.curve([(462, 792), (492, 778), (522, 792), (552, 778)], 9, INK)
    c.ellipse(528, 806, 24, 30, PINK)                  # tongue lolling out
    c.line(528, 790, 528, 822, 5, (222, 110, 128))
    # strain / squash marks at the rim
    for sx, sy in ((176, 726), (848, 726), (232, 782), (792, 782)):
        c.star(sx, sy, 20, GOLD)

    # ---- the cat, asleep on top ----------------------------------------
    # tail curling round the right bell
    c.curve([(792, 560), (896, 560), (928, 650), (884, 724), (812, 720)],
            52, ORANGE)
    c.curve([(792, 560), (896, 560), (928, 650), (884, 724), (812, 720)],
            52, ORANGE)
    for tx, ty in ((902, 596), (918, 656), (882, 712)):
        c.circle(tx, ty, 27, ORANGE_D)
    c.circle(812, 720, 27, ORANGE_L)                   # tail tip
    # body: one huge blissful loaf
    c.ellipse(512, 548, 352, 196, ORANGE)
    c.ellipse(512, 516, 352, 180, (250, 160, 66))
    c.ellipse(540, 600, 250, 118, ORANGE_L)            # belly glow
    # back stripes
    for sx, sy, ln in ((430, 392, 66), (540, 374, 74), (650, 392, 66),
                       (742, 448, 56)):
        c.curve([(sx, sy), (sx + 8, sy + ln // 2), (sx, sy + ln)], 20,
                ORANGE_D)
    # hind paw draped over the front rim of the clock
    c.ellipse(688, 688, 76, 44, ORANGE)
    for k in range(3):
        c.line(724 + k * 20, 700, 724 + k * 20, 722, 6, ORANGE_D)
    c.ellipse(712, 714, 15, 11, PINK)                  # toe beans
    c.ellipse(742, 714, 15, 11, PINK)
    # head resting on the left, cheek squished on the clock
    c.polygon([(212, 452), (238, 332), (330, 404)], ORANGE)   # ears
    c.polygon([(392, 380), (478, 306), (486, 430)], ORANGE)
    c.polygon([(238, 428), (254, 366), (306, 406)], PINK)
    c.polygon([(414, 392), (462, 344), (468, 416)], PINK)
    c.circle(348, 500, 158, ORANGE)
    c.ellipse(348, 540, 140, 116, (250, 160, 66))
    c.ellipse(320, 584, 96, 62, ORANGE_L)              # muzzle / cheek
    for sx in (292, 348, 404):                         # forehead stripes
        c.curve([(sx, 368), (sx, 402), (sx, 428)], 15, ORANGE_D)
    # blissfully closed eye, nose, smile
    c.ring(282, 500, 40, 30, 11, INK, math.radians(15), math.radians(165))
    c.polygon([(352, 548), (388, 548), (370, 570)], (232, 96, 110))
    c.curve([(370, 570), (370, 588), (344, 600), (322, 590)], 8, INK)
    c.curve([(370, 570), (370, 588), (396, 600), (418, 590)], 8, INK)
    c.ellipse(238, 572, 34, 20, (250, 170, 130))       # blush
    for wy, tilt in ((556, -14), (580, 0), (604, 14)):  # whiskers
        c.line(268, wy, 158, wy + tilt, 6, CREAM)
        c.line(452, wy, 548, wy + tilt, 6, CREAM)
    # front paw tucked under the chin
    c.ellipse(420, 664, 82, 42, ORANGE)
    for k in range(3):
        c.line(452 + k * 22, 676, 452 + k * 22, 698, 6, ORANGE_D)

    # sleep bubbles drifting from the nose (no letters, just bubbles)
    for bx, by, br in ((452, 520, 16), (502, 472, 24), (566, 410, 34),
                       (646, 336, 46)):
        c.ring(bx, by, br, br, 7, (196, 226, 255))
        c.circle(bx - br // 3, by - br // 3, max(4, br // 5), (235, 246, 255))
    # little dream stars
    for sx, sy, sr in ((120, 560, 18), (700, 210, 16), (560, 150, 13)):
        c.star(sx, sy, sr, GOLD)

    return c


def main():
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output")
    try:
        out_dir.mkdir(parents=True, exist_ok=True)
    except OSError:
        out_dir = Path(__file__).resolve().parent / "output"
    path = save_png(draw(), out_dir / "entry.png")
    print(f"wrote {path} ({path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
