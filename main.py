#!/usr/bin/env python3
"""World's Worst Alarm Clock: Wake the Cat (v5).

One wordless gag, drawn entirely in code with the Python standard library:
the alarm clock has upgraded to screaming through a huge megaphone, bells
ringing, eyes squeezed shut, sweat flying -- and the orange cat sleeps on
regardless, because it has wrapped its own tail over its ears like a pair
of earmuffs. The sound arcs bounce off the tail. Worst alarm clock ever.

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

    def rect(self, x0, y0, x1, y1, rgb):
        x0, x1 = max(0, int(x0)), min(self.w, int(x1))
        for y in range(max(0, int(y0)), min(self.h, int(y1))):
            i = (y * self.w + x0) * 3
            row = bytes(rgb) * (x1 - x0)
            self.px[i:i + len(row)] = row

    def vgrad(self, x0, y0, x1, y1, top, bottom):
        for y in range(y0, y1):
            t = (y - y0) / max(1, y1 - y0)
            rgb = tuple(int(top[k] + (bottom[k] - top[k]) * t)
                        for k in range(3))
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
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                        width / 2, rgb)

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

    def teardrop(self, cx, cy, r, rgb):
        self.circle(cx, cy + r * 0.35, r * 0.72, rgb)
        self.polygon([(cx - r * 0.62, cy + r * 0.3),
                      (cx + r * 0.62, cy + r * 0.3),
                      (cx, cy - r)], rgb)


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
WALL_TOP, WALL_BOT = (34, 46, 88), (70, 70, 118)
FLOOR, FLOOR_D = (118, 80, 56), (96, 64, 44)
CREAM = (255, 243, 214)
TEAL, TEAL_D = (22, 148, 150), (14, 102, 110)
RED, RED_D, RED_L = (228, 72, 66), (172, 40, 46), (244, 110, 96)
ORANGE, ORANGE_D, ORANGE_L = (245, 146, 52), (212, 102, 28), (255, 198, 112)
PINK = (248, 150, 160)
GOLD = (255, 205, 84)
PURPLE, PURPLE_D = (128, 92, 188), (98, 66, 152)
SKY = (150, 205, 245)


def draw():
    c = Canvas(W, H)

    # ---- room: dawn bedroom -------------------------------------------
    c.vgrad(0, 0, W, 792, WALL_TOP, WALL_BOT)
    c.rect(0, 792, W, H, FLOOR)
    for i, y in enumerate(range(792, H, 58)):          # floor boards
        c.rect(0, y, W, y + 5, FLOOR_D)
        c.rect((i * 311) % W, y, (i * 311) % W + 5, y + 58, FLOOR_D)
    c.rect(0, 778, W, 798, (52, 42, 76))               # skirting

    # picture frame with crescent moon (top-left, no text)
    c.rounded_rect(64, 64, 268, 268, 14, (52, 40, 74))
    c.rect(82, 82, 250, 250, (28, 38, 82))
    c.circle(166, 162, 52, GOLD)
    c.circle(194, 146, 45, (28, 38, 82))
    for sx, sy, sr in ((112, 116, 12), (224, 222, 10), (112, 224, 9)):
        c.star(sx, sy, sr, CREAM)

    # window with sunrise (top-right, behind the cat)
    c.rounded_rect(694, 52, 968, 322, 24, (52, 40, 74))
    c.vgrad(714, 72, 948, 302, (255, 172, 90), (255, 226, 152))
    c.circle(831, 262, 76, (255, 214, 96))             # rising sun
    c.circle(831, 262, 60, (255, 234, 142))
    c.ellipse(772, 132, 54, 21, (255, 240, 210))       # clouds
    c.ellipse(900, 106, 44, 17, (255, 240, 210))
    c.polygon([(714, 302), (800, 232), (884, 302)], (196, 110, 92))
    c.polygon([(838, 302), (918, 246), (948, 302)], (168, 92, 84))
    c.rect(823, 72, 839, 302, (52, 40, 74))            # frame cross
    c.rect(714, 180, 948, 196, (52, 40, 74))
    for x0 in (672, 944):                              # curtains
        c.polygon([(x0, 36), (x0 + 58, 36), (x0 + 40, 348),
                   (x0 + 6, 348)], (150, 62, 96))
        for k in range(3):
            c.line(x0 + 14 + k * 16, 52, x0 + 12 + k * 12, 332, 6,
                   (122, 46, 78))
    c.rect(662, 28, 1010, 44, (52, 40, 74))            # curtain rod
    c.circle(662, 36, 14, GOLD)
    c.circle(1010, 36, 14, GOLD)

    # rug
    c.ellipse(512, 902, 468, 112, (146, 60, 94))
    c.ellipse(512, 902, 412, 92, (176, 82, 114))
    c.ellipse(512, 902, 344, 72, (202, 114, 138))
    for a in range(0, 360, 30):
        c.circle(512 + 378 * math.cos(math.radians(a)),
                 902 + 82 * math.sin(math.radians(a)), 9, CREAM)

    # slippers + yarn ball on the floor
    for cx in (104, 196):
        c.ellipse(cx, 958, 54, 24, TEAL)
        c.ellipse(cx - 14, 944, 32, 20, TEAL_D)
        c.circle(cx - 40, 936, 14, CREAM)
    c.circle(934, 952, 38, PURPLE)
    for a in (0.3, 1.2, 2.1, 3.0):
        c.ring(934, 952, 36, 14, 6, PURPLE_D, a, a + 2.4)
    c.curve([(904, 976), (836, 992), (778, 970), (724, 988)], 7, PURPLE)

    # ground shadows
    c.ellipse(258, 862, 190, 34, (88, 58, 40))
    c.ellipse(800, 884, 230, 36, (88, 58, 40))

    # ---- cat bed (behind the cat) --------------------------------------
    c.rounded_rect(578, 720, 1014, 884, 64, PURPLE_D)
    c.rounded_rect(578, 706, 1014, 856, 64, PURPLE)
    c.ellipse(796, 742, 196, 62, (150, 116, 208))      # cushion top
    for bx in (650, 730, 810, 890, 962):               # cushion buttons
        c.circle(bx, 826, 10, PURPLE_D)

    # ---- the alarm clock, screaming into a megaphone -------------------
    # legs, braced wide with the effort
    c.line(196, 690, 140, 828, 26, TEAL_D)
    c.line(322, 690, 392, 828, 26, TEAL_D)
    c.ellipse(128, 842, 46, 19, INK)
    c.ellipse(406, 842, 46, 19, INK)
    # left arm raised in a fist of determination
    c.curve([(118, 600), (66, 540), (62, 462)], 24, TEAL_D)
    c.circle(62, 448, 30, TEAL)
    c.ring(62, 448, 30, 30, 7, TEAL_D)
    # bells, ringing hard (motion arcs added later)
    c.line(196, 402, 156, 336, 20, INK)
    c.line(320, 402, 360, 336, 20, INK)
    for cx, flip in ((138, -1), (378, 1)):
        c.ellipse(cx, 300, 92, 68, RED)
        c.ellipse(cx, 286, 92, 58, RED_L)
        c.ellipse(cx + flip * 34, 322, 52, 30, RED_D)  # bell mouth
        c.ellipse(cx + flip * 34, 322, 34, 19, (118, 28, 38))
        c.circle(cx - flip * 44, 262, 14, (255, 196, 176))
        c.circle(cx + flip * 46, 362, 15, GOLD)         # clapper
    # hammer whacking between the bells
    c.line(258, 398, 258, 322, 14, INK)
    c.circle(258, 308, 25, GOLD)
    c.ring(258, 308, 25, 25, 7, (214, 160, 52))
    # body + face
    c.circle(258, 552, 178, TEAL_D)
    c.circle(258, 540, 178, TEAL)
    c.circle(258, 540, 146, CREAM)
    c.circle(258, 552, 146, (255, 238, 196))
    for a_deg in range(0, 360, 30):                    # plain dots, no digits
        a = math.radians(a_deg)
        c.circle(258 + 124 * math.cos(a), 540 + 124 * math.sin(a),
                 10 if a_deg % 90 == 0 else 6, INK)
    # strained brows + squeezed-shut eyes (><)
    c.line(168, 452, 228, 478, 13, INK)
    c.line(348, 452, 288, 478, 13, INK)
    c.line(176, 492, 222, 514, 13, INK)
    c.line(222, 514, 176, 536, 13, INK)
    c.line(340, 492, 294, 514, 13, INK)
    c.line(294, 514, 340, 536, 13, INK)
    # flushed cheeks
    c.ellipse(166, 580, 30, 19, (250, 158, 128))
    c.ellipse(350, 580, 30, 19, (250, 158, 128))
    # wide shouting mouth, aimed at the megaphone's small end
    c.ellipse(258, 618, 44, 54, (122, 32, 42))
    c.ellipse(258, 646, 30, 26, PINK)                  # tongue
    c.rect(228, 568, 288, 586, (255, 255, 255))        # top teeth
    # sweat drops flying off
    for sx, sy, sr in ((86, 420, 20), (430, 408, 22), (452, 500, 17),
                       (66, 522, 16)):
        c.teardrop(sx, sy, sr, SKY)
        c.circle(sx - sr // 4, sy + sr // 3, max(3, sr // 5),
                 (230, 246, 255))
    # ringing motion arcs around the bells
    for cx in (138, 378):
        for rr in (112, 140):
            c.ring(cx, 296, rr, rr * 0.78, 9, GOLD,
                   math.radians(195), math.radians(345))

    # ---- the megaphone --------------------------------------------------
    # handle first, gripped by the clock's right hand
    c.line(428, 668, 428, 742, 26, INK)
    c.rounded_rect(408, 724, 448, 758, 12, RED_D)
    c.curve([(420, 620), (452, 668), (440, 712)], 24, TEAL_D)  # right arm
    c.circle(436, 716, 27, TEAL)                       # gripping hand
    c.ring(436, 716, 27, 27, 7, TEAL_D)
    # cone: small end at the clock's mouth, huge mouth toward the cat
    c.polygon([(306, 576), (306, 660), (566, 492), (566, 744)], RED)
    c.polygon([(306, 576), (566, 492), (566, 560), (306, 612)], RED_L)
    c.polygon([(306, 660), (566, 744), (566, 680), (306, 628)], RED_D)
    # cream stripe near the mouth
    c.polygon([(492, 520), (532, 507), (532, 729), (492, 716)], CREAM)
    # mouth rim + dark throat
    c.ellipse(566, 618, 40, 128, RED_D)
    c.ellipse(566, 618, 30, 112, (118, 28, 38))
    c.ellipse(560, 618, 18, 82, (84, 18, 30))
    c.ring(566, 618, 40, 128, 9, (255, 196, 176),
           math.radians(-70), math.radians(70))
    # small end collar over the clock's mouth
    c.ellipse(306, 618, 20, 48, RED_D)
    c.ellipse(300, 618, 12, 38, (118, 28, 38))

    # ---- the cat, fast asleep, tail over its ears ----------------------
    # body: one blissful loaf on the cushion
    c.ellipse(800, 688, 208, 158, ORANGE)
    c.ellipse(800, 656, 208, 142, (250, 160, 66))
    c.ellipse(824, 724, 148, 88, ORANGE_L)             # belly glow
    for sx, sy, ln in ((712, 548, 52), (812, 532, 58), (906, 556, 50)):
        c.curve([(sx, sy), (sx + 7, sy + ln // 2), (sx, sy + ln)], 18,
                ORANGE_D)                              # back stripes
    # blanket tucked over the lower body
    c.ellipse(800, 788, 216, 78, TEAL)
    c.ellipse(800, 772, 216, 66, (36, 172, 168))
    for bx in (664, 744, 824, 904):
        c.star(bx, 782, 15, CREAM)                     # blanket stars
    # front paw draped over the blanket edge
    c.ellipse(668, 762, 64, 38, ORANGE)
    for k in range(3):
        c.line(696 + k * 20, 772, 696 + k * 20, 792, 6, ORANGE_D)
    c.ellipse(706, 794, 13, 10, PINK)                  # toe beans
    c.ellipse(734, 794, 13, 10, PINK)
    # ears: tall, tips peek ABOVE the tail band; bases covered by it
    c.polygon([(678, 432), (686, 264), (778, 384)], ORANGE)
    c.polygon([(832, 380), (920, 264), (918, 440)], ORANGE)
    c.polygon([(702, 398), (708, 312), (756, 382)], PINK)
    c.polygon([(856, 380), (902, 312), (900, 406)], PINK)
    # head
    c.circle(796, 498, 140, ORANGE)
    c.ellipse(796, 534, 124, 104, (250, 160, 66))
    c.ellipse(772, 576, 86, 56, ORANGE_L)              # muzzle / cheek
    # blissfully closed eyes (both), nose, smile, blush
    for ex in (732, 862):
        c.ring(ex, 498, 34, 26, 11, INK,
               math.radians(15), math.radians(165))
    c.polygon([(806, 540), (840, 540), (823, 562)], (232, 96, 110))
    c.curve([(823, 562), (823, 578), (800, 590), (780, 582)], 8, INK)
    c.curve([(823, 562), (823, 578), (846, 590), (866, 582)], 8, INK)
    c.ellipse(688, 562, 30, 18, (250, 170, 130))
    for wy, tilt in ((548, -12), (570, 0), (592, 12)):  # whiskers
        c.line(716, wy, 652, wy + tilt, 6, CREAM)
        c.line(888, wy, 954, wy + tilt, 6, CREAM)
    # THE TAIL: wrapped right over both ears like earmuffs. Drawn with a
    # dark-orange outline pass first so the band reads as a separate tail
    # against the same-coloured head, arcing high over the ear bases; its
    # tip is held down over the near ear -- where the sound is aimed.
    tail = [(966, 668), (984, 478), (934, 336), (802, 280),
            (676, 330), (640, 456)]
    c.curve(tail, 76, ORANGE_D)                        # outline pass
    c.curve(tail, 58, ORANGE)
    for tx, ty in ((976, 546), (952, 416), (868, 314), (742, 296),
                   (660, 386)):
        c.circle(tx, ty, 29, ORANGE_D)                 # tail stripes
    c.circle(640, 456, 30, ORANGE_L)                   # tail tip
    c.ring(640, 456, 30, 30, 6, ORANGE_D)
    # paw pinning the tail tip over the ear (outlined so it reads)
    c.ellipse(650, 512, 48, 38, ORANGE_D)
    c.ellipse(650, 512, 40, 30, ORANGE)
    for k in range(3):
        c.line(630 + k * 20, 520, 630 + k * 20, 538, 6, ORANGE_D)

    # ---- sound arcs: blasting out, bouncing off the tail ---------------
    for rx, ry in ((52, 76), (88, 112), (124, 148)):
        c.ring(572, 618, rx, ry, 15, GOLD,
               math.radians(-52), math.radians(52))
    for rx, ry in ((70, 94), (106, 130)):
        c.ring(572, 618, rx, ry, 7, (255, 236, 170),
               math.radians(-52), math.radians(52))
    # impact stars where the blast hits the tail earmuff
    for sx, sy, sr in ((660, 420, 20), (700, 640, 17), (636, 556, 14)):
        c.star(sx, sy, sr, GOLD)

    # sleep bubbles drifting from the cat's nose (no letters, just bubbles)
    for bx, by, br in ((884, 520, 15), (928, 462, 22), (958, 392, 30)):
        c.ring(bx, by, br, br, 7, (196, 226, 255))
        c.circle(bx - br // 3, by - br // 3, max(4, br // 5),
                 (235, 246, 255))
    # little dream stars
    for sx, sy, sr in ((470, 180, 16), (560, 110, 13), (380, 120, 12)):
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
