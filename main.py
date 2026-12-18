#!/usr/bin/env python3
"""World's Worst Alarm Clock: Wake the Cat (v3).

Wordless gag: the twin-bell alarm clock has switched sides. It has unscrewed
its own bells, cradles them in one arm, presses a finger to its lips and
tiptoes away so the huge orange cat can keep sleeping through the dawn.

Pure stdlib. Draws a deterministic 1024x1024 PNG (entry.png) with a tiny
software rasterizer: gradients, rotated ellipses, polygons, thick strokes,
and a seeded speckle texture for a painterly feel. No text, no numerals —
only tick marks on the clock face.

Output: $MAKEFUN_OUTPUT_DIR/entry.png if set, else /output/entry.png,
falling back to ./output/entry.png beside this file.
"""

import math
import os
import random
import struct
import zlib

W = H = 1024

# ---------------------------------------------------------------- palette
INK = (74, 44, 32)          # warm dark-brown outline
WALL_TOP = (255, 219, 178)
WALL_BOT = (252, 183, 138)
FLOOR = (176, 112, 72)
FLOOR_DARK = (146, 88, 54)
RUG = (38, 122, 124)
RUG_LIGHT = (64, 152, 150)
TEAL = (34, 128, 134)
TEAL_LIGHT = (86, 178, 178)
TEAL_DARK = (22, 94, 102)
CAT = (246, 148, 62)
CAT_DARK = (214, 104, 38)
CAT_CREAM = (255, 233, 199)
PINK = (244, 150, 156)
RED = (216, 52, 56)
RED_DARK = (168, 34, 42)
FACE = (255, 246, 224)
GOLD = (250, 190, 64)
GOLD_DARK = (214, 144, 34)
WHITE = (255, 255, 255)
SWEAT = (110, 190, 235)
SUN = (255, 205, 84)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.buf = bytearray(w * h * 3)

    def px(self, x, y, color, alpha=1.0):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            if alpha >= 1.0:
                self.buf[i:i + 3] = bytes(color)
            else:
                for k in range(3):
                    self.buf[i + k] = int(
                        self.buf[i + k] * (1 - alpha) + color[k] * alpha)

    def vgradient(self, y0, y1, top, bot):
        for y in range(max(0, y0), min(self.h, y1)):
            c = lerp(top, bot, (y - y0) / max(1, y1 - y0))
            row = bytes(c) * self.w
            self.buf[y * self.w * 3:(y + 1) * self.w * 3] = row

    def ellipse(self, cx, cy, rx, ry, color, rot=0.0, alpha=1.0):
        r = math.radians(rot)
        cosr, sinr = math.cos(r), math.sin(r)
        ext = int(math.hypot(rx, ry)) + 2
        for y in range(int(cy - ext), int(cy + ext) + 1):
            for x in range(int(cx - ext), int(cx + ext) + 1):
                dx, dy = x - cx, y - cy
                u = dx * cosr + dy * sinr
                v = -dx * sinr + dy * cosr
                if (u / rx) ** 2 + (v / ry) ** 2 <= 1.0:
                    self.px(x, y, color, alpha)

    def circle(self, cx, cy, r, color, alpha=1.0):
        self.ellipse(cx, cy, r, r, color, alpha=alpha)

    def poly(self, pts, color, alpha=1.0):
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        n = len(pts)
        for y in range(int(min(ys)), int(max(ys)) + 1):
            for x in range(int(min(xs)), int(max(xs)) + 1):
                inside = False
                j = n - 1
                for i in range(n):
                    xi, yi = pts[i]
                    xj, yj = pts[j]
                    if (yi > y) != (yj > y):
                        if x < (xj - xi) * (y - yi) / (yj - yi) + xi:
                            inside = not inside
                    j = i
                if inside:
                    self.px(x, y, color, alpha)

    def thick_line(self, x0, y0, x1, y1, width, color, alpha=1.0):
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(dist / 2))
        for s in range(steps + 1):
            t = s / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                        width / 2, color, alpha)

    def polyline(self, pts, width, color, alpha=1.0):
        for a, b in zip(pts, pts[1:]):
            self.thick_line(a[0], a[1], b[0], b[1], width, color, alpha)

    def arc(self, cx, cy, rx, ry, a0, a1, width, color, alpha=1.0):
        steps = max(8, int(abs(a1 - a0) * max(rx, ry) / 3))
        pts = []
        for s in range(steps + 1):
            a = a0 + (a1 - a0) * s / steps
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        self.polyline(pts, width, color, alpha)

    def ellipse_outline(self, cx, cy, rx, ry, width, color, rot=0.0,
                        alpha=1.0):
        r = math.radians(rot)
        pts = []
        for s in range(73):
            a = 2 * math.pi * s / 72
            u, v = rx * math.cos(a), ry * math.sin(a)
            pts.append((cx + u * math.cos(r) - v * math.sin(r),
                        cy + u * math.sin(r) + v * math.cos(r)))
        self.polyline(pts, width, color, alpha)

    def rounded_rect(self, x0, y0, x1, y1, rad, color, alpha=1.0):
        for y in range(int(y0), int(y1) + 1):
            for x in range(int(x0), int(x1) + 1):
                dx = max(x0 + rad - x, 0, x - (x1 - rad))
                dy = max(y0 + rad - y, 0, y - (y1 - rad))
                if dx * dx + dy * dy <= rad * rad:
                    self.px(x, y, color, alpha)


def outlined_ellipse(cv, cx, cy, rx, ry, color, rot=0.0, ow=7):
    cv.ellipse(cx, cy, rx + ow, ry + ow, INK, rot)
    cv.ellipse(cx, cy, rx, ry, color, rot)


def outlined_circle(cv, cx, cy, r, color, ow=7):
    cv.circle(cx, cy, r + ow, INK)
    cv.circle(cx, cy, r, color)


# ---------------------------------------------------------------- scene
def draw_room(cv):
    cv.vgradient(0, 812, WALL_TOP, WALL_BOT)
    # dawn window, top right behind the cat
    cv.rounded_rect(598, 52, 958, 452, 46, INK)
    cv.rounded_rect(614, 68, 942, 436, 38, (255, 196, 128))
    for y in range(68, 437):                      # sunrise gradient in glass
        t = (y - 68) / 368
        c = lerp((255, 226, 160), (255, 158, 104), t)
        for x in range(614, 943):
            dx = max(614 + 38 - x, 0, x - (942 - 38))
            dy = max(68 + 38 - y, 0, y - (436 - 38))
            if dx * dx + dy * dy <= 38 * 38:
                cv.px(x, y, c)
    cv.circle(778, 330, 74, SUN)                  # rising sun
    cv.circle(778, 330, 74, (255, 224, 130), alpha=0.55)
    # hills, clipped to the window glass so they never spill onto the wall
    for hx, hy, hrx, hry, hc in ((668, 452, 190, 62, (226, 128, 92)),
                                 (905, 458, 185, 70, (206, 108, 82))):
        for yy in range(68, 437):
            for xx in range(614, 943):
                if ((xx - hx) / hrx) ** 2 + ((yy - hy) / hry) ** 2 <= 1.0:
                    cv.px(xx, yy, hc)
    cv.thick_line(778, 68, 778, 436, 12, INK)       # mullions
    cv.thick_line(614, 252, 942, 252, 12, INK)
    # short, wide curtains tied back at the top corners
    for x0, flip in ((584, 1), (972, -1)):
        pts = [(x0, 40), (x0 + 118 * flip, 40), (x0 + 96 * flip, 190),
               (x0 + 112 * flip, 330), (x0 + 30 * flip, 330),
               (x0 + 44 * flip, 190)]
        cv.poly(pts, TEAL_DARK)
        cv.poly([(x + 10 * flip, y) for x, y in pts], TEAL)
        cv.thick_line(x0 + 34 * flip, 322, x0 + 106 * flip, 322, 12, GOLD)
    # floor + planks
    cv.vgradient(812, H, FLOOR, FLOOR_DARK)
    for i, y in enumerate(range(812, H, 52)):
        cv.thick_line(0, y, W, y, 4, FLOOR_DARK, alpha=0.7)
    for x in range(60, W, 210):
        cv.thick_line(x, 812, x - 46, H, 4, FLOOR_DARK, alpha=0.45)
    cv.thick_line(0, 812, W, 812, 7, INK)
    # rug
    outlined_ellipse(cv, 545, 902, 478, 104, RUG, ow=6)
    cv.ellipse_outline(545, 902, 410, 80, 9, RUG_LIGHT)
    cv.ellipse_outline(545, 902, 320, 56, 7, RUG_LIGHT, alpha=0.8)


def draw_cat(cv):
    # cushion the cat sleeps on
    cv.ellipse(730, 852, 330, 88, INK, alpha=0.25)          # soft shadow
    outlined_ellipse(cv, 730, 822, 322, 96, TEAL, ow=7)
    cv.ellipse(730, 806, 286, 74, TEAL_LIGHT)
    cv.ellipse(730, 800, 240, 56, (112, 196, 194))
    for x in range(470, 1000, 88):                          # cushion buttons
        cv.circle(x, 838, 8, TEAL_DARK, alpha=0.8)
    # tail curling around the front of the cushion
    tail = [(985, 700), (1010, 790), (950, 858), (830, 884), (700, 880),
            (612, 856)]
    cv.polyline(tail, 58, INK)
    cv.polyline(tail, 44, CAT)
    for p in ((1002, 756), (972, 830), (882, 874), (762, 882)):
        cv.circle(p[0], p[1], 21, CAT_DARK, alpha=0.85)
    cv.circle(612, 856, 22, CAT_CREAM)                      # tail tip
    # body, sprawled sideways, belly toward viewer
    outlined_ellipse(cv, 778, 692, 262, 172, CAT, rot=-7, ow=8)
    cv.ellipse(772, 726, 172, 106, CAT_CREAM, rot=-7)       # belly
    for cx, cy, a0, a1 in ((930, 640, -1.2, 0.5), (962, 700, -1.0, 0.7),
                           (905, 585, -1.4, 0.2)):         # back stripes
        cv.arc(cx, cy, 58, 74, a0, a1, 17, CAT_DARK, alpha=0.9)
    # hind paw sticking out
    outlined_ellipse(cv, 948, 796, 74, 40, CAT, rot=18, ow=6)
    cv.ellipse(982, 812, 34, 22, CAT_CREAM, rot=18)
    for dx in (-16, 4, 24):
        cv.thick_line(972 + dx, 796, 978 + dx, 818, 5, INK)
    # head
    for pts, inner in ((((492, 512), (520, 402), (592, 478)),
                        ((516, 496), (532, 436), (570, 478))),
                       (((706, 478), (712, 398), (642, 500)),
                        ((688, 478), (690, 434), (656, 488)))):
        cv.poly([(x, y) for x, y in pts], INK)
        cv.poly([(x + (4 if x < 600 else -4), y + 8) for x, y in pts], CAT)
        cv.poly(inner, PINK)
    outlined_circle(cv, 600, 598, 152, CAT, ow=8)
    cv.ellipse(600, 668, 104, 66, CAT_CREAM)                # muzzle/chin
    for dx in (-38, 0, 38):                                 # forehead stripes
        cv.thick_line(600 + dx, 462, 600 + dx, 502, 13, CAT_DARK)
    # blissfully closed eyes (happy downward arcs)
    cv.arc(536, 588, 34, 26, math.radians(15), math.radians(165), 10, INK)
    cv.arc(664, 588, 34, 26, math.radians(15), math.radians(165), 10, INK)
    cv.ellipse(600, 642, 17, 12, PINK)                      # nose
    cv.arc(584, 652, 17, 14, math.radians(10), math.radians(160), 6, INK)
    cv.arc(617, 652, 17, 14, math.radians(20), math.radians(170), 6, INK)
    cv.ellipse(492, 648, 30, 17, PINK, alpha=0.55)          # blush
    cv.ellipse(708, 648, 30, 17, PINK, alpha=0.55)
    for sx, ex, y0, y1 in ((512, 420, 632, 618), (514, 424, 656, 662),
                           (688, 780, 632, 618), (686, 776, 656, 662)):
        cv.thick_line(sx, y0, ex, y1, 5, INK, alpha=0.75)   # whiskers
    # front paw draped over the cushion edge, limp with sleep
    outlined_ellipse(cv, 540, 772, 96, 44, CAT, rot=32, ow=7)
    cv.ellipse(486, 812, 40, 30, CAT_CREAM, rot=32)
    for dx in (-18, 2, 22):
        cv.thick_line(470 + dx, 792, 462 + dx, 820, 5, INK)


def draw_bell(cv, cx, cy, s=1.0, tilt=0):
    """One detached golden alarm bell, cradled in the clock's arm."""
    cv.ellipse(cx, cy, 56 * s + 6, 48 * s + 6, INK, rot=tilt)
    cv.ellipse(cx, cy, 56 * s, 48 * s, GOLD, rot=tilt)
    cv.ellipse(cx - 16 * s, cy - 16 * s, 26 * s, 18 * s,
               (255, 224, 140), rot=tilt)                   # highlight
    cv.ellipse(cx, cy + 38 * s, 58 * s, 15 * s, GOLD_DARK, rot=tilt)
    cv.ellipse_outline(cx, cy + 38 * s, 58 * s, 15 * s, 5, INK, rot=tilt)
    cv.circle(cx, cy + 56 * s, 11 * s, RED_DARK)            # clapper
    cv.circle(cx, cy - 50 * s, 10 * s, GOLD_DARK)           # top knob


def draw_clock(cv):
    cx, cy, r = 298, 548, 166
    cv.ellipse(cx, 872, 190, 34, INK, alpha=0.25)           # soft shadow
    # tiptoe legs: one planted on tiptoe, one raised mid-step
    cv.polyline([(248, 688), (228, 792), (214, 842)], 26, INK)
    cv.polyline([(248, 688), (228, 792), (214, 842)], 15, RED_DARK)
    cv.polyline([(360, 688), (428, 766), (452, 812)], 26, INK)
    cv.polyline([(360, 688), (428, 766), (452, 812)], 15, RED_DARK)
    outlined_ellipse(cv, 196, 856, 52, 24, INK, rot=-14, ow=0)   # planted shoe
    outlined_ellipse(cv, 466, 826, 50, 23, INK, rot=38, ow=0)    # raised shoe
    cv.arc(452, 852, 58, 30, math.radians(200), math.radians(330),
           6, INK, alpha=0.55)                              # step motion arc
    cv.arc(452, 852, 82, 44, math.radians(205), math.radians(325),
           6, INK, alpha=0.35)
    # empty bell mounts: bare springs where the bells used to be
    for mx in (208, 388):
        spring = [(mx, 404), (mx - 14, 382), (mx + 14, 364), (mx - 12, 346),
                  (mx + 6, 330)]
        cv.polyline(spring, 9, INK)
        cv.circle(mx + 6, 326, 11, GOLD_DARK)
        cv.circle(mx + 6, 326, 11, INK, alpha=0.0)
    cv.arc(cx, cy - r + 6, 118, 66, math.radians(200), math.radians(340),
           14, INK)                                         # handle remnant arc
    # body + face
    outlined_circle(cv, cx, cy, r, RED, ow=8)
    cv.circle(cx - 52, cy - 62, 92, (232, 88, 88), alpha=0.8)
    outlined_circle(cv, cx, cy, 136, FACE, ow=6)
    for k in range(12):                                     # tick marks only
        a = 2 * math.pi * k / 12
        big = k % 3 == 0
        r0 = 104 if big else 114
        cv.thick_line(cx + r0 * math.sin(a), cy - r0 * math.cos(a),
                      cx + 126 * math.sin(a), cy - 126 * math.cos(a),
                      11 if big else 7, INK)
    # anxious eyes glancing back at the cat (to the right)
    for ex in (252, 344):
        outlined_ellipse(cv, ex, cy - 66, 27, 34, WHITE, ow=5)
        cv.circle(ex + 13, cy - 56, 11, INK)                # pupils look right
        cv.circle(ex + 17, cy - 60, 4, WHITE)
        cv.arc(ex, cy - 108, 30, 16, math.radians(200),
               math.radians(330), 8, INK)                   # worried brows
    # clock hands: nearly seven, dawn, time it should have rung
    cv.thick_line(cx, cy + 6, cx, cy - 88, 13, INK)
    cv.thick_line(cx, cy + 6, cx - 58, cy + 52, 15, INK)
    outlined_circle(cv, cx, cy + 6, 13, GOLD, ow=4)
    # small round mouth, about to be hushed
    outlined_ellipse(cv, cx, cy + 94, 17, 21, (120, 40, 44), ow=5)
    # arm cradling the two detached bells against its side
    draw_bell(cv, 138, 676, 1.0, tilt=-12)
    draw_bell(cv, 226, 724, 0.92, tilt=10)
    arm = [(168, 606), (104, 676), (118, 756), (216, 788), (300, 772)]
    cv.polyline(arm, 34, INK)
    cv.polyline(arm, 21, RED)
    outlined_circle(cv, 306, 770, 25, WHITE, ow=5)          # glove hand
    # other arm: finger pressed to lips — "shhh"
    arm2 = [(442, 624), (500, 690), (452, 736), (372, 700), (338, 652)]
    cv.polyline(arm2, 34, INK)
    cv.polyline(arm2, 21, RED)
    outlined_circle(cv, 330, 648, 27, WHITE, ow=5)          # glove at mouth
    cv.thick_line(318, 640, 306, 592, 15, INK)              # raised finger
    cv.thick_line(318, 640, 306, 592, 9, WHITE)
    # nervous sweat drops flying off
    for sx, sy, s in ((118, 452, 1.0), (486, 448, 0.9), (92, 548, 0.75),
                      (512, 540, 0.7)):
        cv.poly([(sx, sy - 30 * s), (sx - 15 * s, sy + 12 * s),
                 (sx + 15 * s, sy + 12 * s)], SWEAT)
        cv.ellipse(sx, sy + 12 * s, 16 * s, 15 * s, SWEAT)
        cv.circle(sx - 5 * s, sy + 6 * s, 5 * s, WHITE, alpha=0.85)


def draw():
    cv = Canvas(W, H)
    draw_room(cv)
    draw_cat(cv)
    draw_clock(cv)
    # painterly speckle, seeded for determinism
    rng = random.Random(20261218)
    for _ in range(14000):
        x, y = rng.randrange(W), rng.randrange(H)
        tone = rng.choice(((255, 255, 255), (90, 50, 30), (255, 220, 180)))
        cv.px(x, y, tone, alpha=rng.uniform(0.04, 0.13))
        if rng.random() < 0.4:
            cv.px(x + 1, y, tone, alpha=0.06)
    return cv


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
           + chunk(b"IHDR", struct.pack(">IIBBBBB", canvas.w, canvas.h,
                                         8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 6))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    canvas = draw()
    targets = []
    env_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if env_dir:
        targets.append(os.path.join(env_dir, "entry.png"))
    else:
        targets.append("/output/entry.png")
    targets.append(os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "output", "entry.png"))
    written = []
    for path in targets:
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            written.append((path, write_png(canvas, path)))
        except OSError:
            pass
    for path, size in written:
        print(f"wrote {path} ({size} bytes, {W}x{H})")
    if not written:
        raise SystemExit("could not write entry.png anywhere")


if __name__ == "__main__":
    main()
