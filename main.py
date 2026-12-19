#!/usr/bin/env python3
"""World's Worst Alarm Clock: Wake the Cat (v7).

Ringing failed, so the alarm clock brought in a construction crane and is
winching the cat's whole bed into the air. The cat dangles high above the
floor, fast asleep. A wordless 1024x1024 illustration drawn entirely with a
pure-stdlib scanline rasterizer at 2x supersampling, box-downsampled and
written with a hand-rolled PNG encoder. No text or numerals anywhere.
"""

import math
import os
import struct
import zlib
from pathlib import Path

S = 2                      # supersampling factor
W = H = 1024               # logical canvas
PW = PH = W * S            # physical pixels
px = bytearray(PW * PH * 3)

INK = (38, 48, 77)
CREAM = (255, 243, 214)
ORANGE = (244, 140, 52)
ORANGE_D = (203, 96, 28)
ORANGE_L = (255, 183, 102)
PINK = (244, 143, 160)
RED = (216, 54, 62)
RED_D = (164, 34, 48)
GOLD = (250, 193, 66)
YELLOW = (244, 183, 49)
TEAL = (38, 150, 150)
TEAL_D = (24, 105, 112)
WOOD = (146, 90, 58)
WOOD_D = (105, 61, 40)
GRAY = (112, 120, 140)
SKY = (255, 216, 158)
BLUE_L = (168, 216, 244)
WHITE = (255, 255, 255)


def span(y, x0, x1, color):
    if y < 0 or y >= PH:
        return
    x0 = max(0, int(math.ceil(x0)))
    x1 = min(PW - 1, int(math.floor(x1)))
    if x1 < x0:
        return
    i = (y * PW + x0) * 3
    px[i:i + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)


def poly(points, color):
    """Scanline polygon fill; points are logical coordinates."""
    pts = [(x * S, y * S) for x, y in points]
    ys = [p[1] for p in pts]
    y0, y1 = max(0, int(min(ys))), min(PH - 1, int(max(ys)))
    n = len(pts)
    for y in range(y0, y1 + 1):
        yc = y + 0.5
        nodes = []
        for i in range(n):
            x_a, y_a = pts[i]
            x_b, y_b = pts[(i + 1) % n]
            if (y_a <= yc < y_b) or (y_b <= yc < y_a):
                nodes.append(x_a + (yc - y_a) * (x_b - x_a) / (y_b - y_a))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            span(y, nodes[i], nodes[i + 1], color)


def ellipse(cx, cy, rx, ry, color, rot=0.0):
    """Filled (optionally rotated) ellipse, scanline by scanline."""
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    c, s = math.cos(rot), math.sin(rot)
    ext = math.sqrt((rx * c) ** 2 + (ry * s) ** 2)
    ext_y = math.sqrt((rx * s) ** 2 + (ry * c) ** 2)
    for y in range(max(0, int(cy - ext_y)), min(PH - 1, int(cy + ext_y)) + 1):
        dy = y + 0.5 - cy
        # ((dx*c + dy*s)/rx)^2 + ((-dx*s + dy*c)/ry)^2 <= 1, quadratic in dx
        a = (c / rx) ** 2 + (s / ry) ** 2
        b = 2 * dy * s * c * (1 / rx ** 2 - 1 / ry ** 2)
        cc = (dy * s / rx) ** 2 + (dy * c / ry) ** 2 - 1
        disc = b * b - 4 * a * cc
        if disc < 0:
            continue
        root = math.sqrt(disc)
        span(y, cx + (-b - root) / (2 * a), cx + (-b + root) / (2 * a), color)


def circle(cx, cy, r, color):
    ellipse(cx, cy, r, r, color)


def capsule(p1, p2, width, color):
    """Thick line with round caps: offset rectangle plus end circles."""
    x1, y1 = p1
    x2, y2 = p2
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / length * width / 2, dx / length * width / 2
    poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
          (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], color)
    circle(x1, y1, width / 2, color)
    circle(x2, y2, width / 2, color)


def polyline(points, width, color):
    for a, b in zip(points, points[1:]):
        capsule(a, b, width, color)


def arc(cx, cy, r, a0, a1, width, color, ry=None):
    ry = r if ry is None else ry
    steps = max(8, int(abs(a1 - a0) * r / 6))
    pts = [(cx + r * math.cos(a0 + (a1 - a0) * i / steps),
            cy + ry * math.sin(a0 + (a1 - a0) * i / steps))
           for i in range(steps + 1)]
    polyline(pts, width, color)


def rounded_rect(x0, y0, x1, y1, r, color):
    poly([(x0 + r, y0), (x1 - r, y0), (x1, y0 + r), (x1, y1 - r),
          (x1 - r, y1), (x0 + r, y1), (x0, y1 - r), (x0, y0 + r)], color)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, color)


def outlined_ellipse(cx, cy, rx, ry, color, rot=0.0, ow=6):
    ellipse(cx, cy, rx + ow, ry + ow, INK, rot)
    ellipse(cx, cy, rx, ry, color, rot)


def outlined_poly(points, color, ow=7):
    poly(points, color)
    polyline(points + [points[0]], ow, INK)


def background():
    top, bottom = (43, 54, 102), (238, 160, 98)
    for y in range(0, 838 * S):
        t = y / (838 * S)
        color = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        span(y, 0, PW - 1, color)
    # subtle wallpaper dots on the left wall
    for gy in range(70, 800, 92):
        for gx in range(45, 560, 92):
            circle(gx + (46 if (gy // 92) % 2 else 0), gy, 5, (86, 92, 140))
    # dawn window, upper right
    rounded_rect(578, 68, 972, 452, 36, INK)
    rounded_rect(592, 82, 958, 438, 28, SKY)
    circle(848, 188, 58, (255, 190, 84))
    circle(848, 188, 44, (255, 214, 110))
    for cx, cy, rx in ((680, 150, 62), (735, 138, 44), (905, 300, 54)):
        ellipse(cx, cy, rx, 24, (255, 240, 216))
    poly([(592, 438), (592, 372), (700, 330), (800, 382), (890, 348),
          (958, 392), (958, 438)], (128, 92, 128))          # rooftops/hills
    capsule((775, 82), (775, 438), 12, INK)                  # window mullion
    # curtains
    poly([(592, 82), (652, 82), (638, 250), (650, 438), (592, 438)], TEAL_D)
    poly([(958, 82), (900, 82), (914, 250), (902, 438), (958, 438)], TEAL_D)
    # floor
    for y in range(838 * S, PH):
        t = (y - 838 * S) / (PH - 838 * S)
        color = tuple(int(a + (b - a) * t)
                      for a, b in zip((128, 82, 58), (82, 50, 38)))
        span(y, 0, PW - 1, color)
    poly([(0, 820), (1024, 820), (1024, 842), (0, 842)], (70, 52, 66))
    for x in range(60, 1024, 150):
        capsule((x, 858), (x - 46, 1024), 5, (96, 60, 44))
    # rug with the empty spot where the bed used to be
    outlined_ellipse(640, 928, 335, 58, TEAL_D, ow=6)
    ellipse(640, 928, 292, 42, TEAL)
    ellipse(660, 922, 238, 30, (28, 82, 96))                 # bed's shadow


def crane():
    # counter-jib and counterweight
    capsule((185, 190), (72, 222), 30, INK)
    capsule((185, 190), (72, 222), 19, YELLOW)
    for i in range(3):
        y = 238 + i * 40
        outlined_poly([(48, y), (138, y), (138, y + 34), (48, y + 34)], GRAY, 6)
    capsule((93, 222), (93, 240), 10, INK)
    # mast truss
    for x in (152, 218):
        capsule((x, 182), (x, 818), 30, INK)
        capsule((x, 182), (x, 818), 19, YELLOW)
    y = 215
    flip = False
    while y < 790:
        a, b = ((152, y), (218, y + 62)) if not flip else ((218, y), (152, y + 62))
        capsule(a, b, 17, INK)
        capsule(a, b, 10, YELLOW)
        y += 62
        flip = not flip
    # apex and tie bars
    capsule((185, 182), (185, 132), 26, INK)
    capsule((185, 182), (185, 132), 16, YELLOW)
    capsule((185, 138), (878, 106), 9, INK)
    capsule((185, 138), (80, 214), 9, INK)
    # jib: main chord, lower chord, braces
    capsule((185, 188), (888, 112), 52, INK)
    capsule((185, 188), (888, 112), 39, YELLOW)
    capsule((205, 258), (858, 168), 32, INK)
    capsule((205, 258), (858, 168), 21, YELLOW)
    for i in range(7):
        t0, t1 = i / 7, (i + 1) / 7
        top = (205 + 653 * t0, 258 - 90 * t0)
        bot = (205 + 653 * t1, 258 - 90 * t1)
        main = (185 + 703 * t1, 188 - 76 * t1)
        capsule(top, main, 16, INK)
        capsule(top, main, 9, YELLOW)
        capsule(top, (top[0] + 8, top[1] - 62), 13, INK)
        capsule(top, (top[0] + 8, top[1] - 62), 7, YELLOW)
        _ = bot
    circle(888, 112, 22, INK)
    circle(888, 112, 14, YELLOW)
    # base platform and wheels
    outlined_poly([(88, 812), (302, 812), (336, 852), (62, 852)], (74, 80, 100), 7)
    for cx in (128, 262):
        circle(cx, 862, 27, INK)
        circle(cx, 862, 15, GRAY)
    # trolley, cable, hook block
    outlined_poly([(652, 104), (728, 98), (728, 140), (652, 146)], RED, 7)
    capsule((690, 140), (690, 262), 9, INK)
    outlined_poly([(662, 258), (718, 258), (718, 312), (662, 312)], YELLOW, 7)
    circle(690, 285, 13, INK)
    arc(690, 330, 22, math.radians(200), math.radians(520), 13, INK)
    # harness straps are drawn in bed_and_cat(), over the body but under
    # the head, so the crane-to-bed connection stays visible


def bed_and_cat():
    # dangling bed legs
    for x, y in ((438, 566), (858, 600)):
        capsule((x, y), (x - 6, y + 62), 22, INK)
        capsule((x, y), (x - 6, y + 62), 13, WOOD_D)
    # headboard and footboard
    outlined_poly([(378, 392), (446, 402), (440, 580), (384, 570)], WOOD, 8)
    for i in range(3):
        capsule((398 + i * 17, 424), (396 + i * 17, 548), 7, WOOD_D)
    circle(410, 382, 20, INK)
    circle(410, 382, 13, WOOD)
    outlined_poly([(884, 462), (942, 472), (928, 628), (880, 618)], WOOD, 8)
    circle(914, 454, 18, INK)
    circle(914, 454, 11, WOOD)
    # mattress
    outlined_poly([(398, 508), (926, 550), (916, 614), (408, 572)], CREAM, 8)
    poly([(408, 552), (920, 592), (916, 614), (408, 572)], (240, 214, 178))
    # pillow under the cat's head
    outlined_ellipse(516, 492, 122, 50, WHITE, rot=0.10, ow=6)
    ellipse(516, 484, 104, 38, (255, 250, 238), rot=0.10)
    # tail hanging over the footboard, drawn before the body root
    tail = [(856, 492), (918, 540), (936, 622), (908, 698), (866, 716)]
    polyline(tail, 54, INK)
    polyline(tail, 41, ORANGE)
    for a, b in (((922, 578), (894, 592)), ((924, 646), (896, 652))):
        capsule(a, b, 15, ORANGE_D)
    circle(866, 716, 21, ORANGE_L)
    # body, curled and serene
    outlined_ellipse(688, 472, 222, 94, ORANGE, rot=0.07, ow=7)
    ellipse(700, 502, 178, 58, ORANGE_L, rot=0.07)
    for x, y in ((640, 398), (716, 392), (790, 404)):
        capsule((x, y), (x - 12, y + 42), 17, ORANGE_D)
    # blanket over the lower body, wavy top edge, cream dots
    blanket = [(596, 512), (660, 486), (724, 508), (788, 492), (852, 518),
               (908, 540), (902, 602), (612, 568)]
    outlined_poly(blanket, TEAL, 7)
    for cx, cy in ((660, 532), (736, 524), (812, 542), (700, 556), (850, 572)):
        circle(cx, cy, 10, (190, 232, 222))
    for a, b in (((640, 512), (652, 562)), ((764, 506), (778, 566)),
                 ((862, 528), (866, 584))):
        capsule(a, b, 7, TEAL_D)               # blanket folds
    # harness straps from the hook to the headboard and footboard tops,
    # over the blanket so the lift reads at a glance
    capsule((690, 348), (414, 398), 15, INK)
    capsule((690, 348), (910, 468), 15, INK)
    capsule((690, 348), (414, 398), 6, (86, 74, 104))
    capsule((690, 348), (910, 468), 6, (86, 74, 104))
    # ears
    for ear, inner in (
            ([(452, 392), (464, 306), (528, 362)], [(474, 368), (480, 330), (508, 358)]),
            ([(548, 362), (604, 296), (616, 388)], [(568, 358), (596, 326), (602, 372)])):
        outlined_poly(ear, ORANGE, 7)
        poly(inner, PINK)
    # head
    outlined_ellipse(522, 448, 94, 88, ORANGE, ow=7)
    ellipse(522, 492, 58, 40, ORANGE_L)
    for x in (492, 522, 552):
        capsule((x, 372), (x, 402), 13, ORANGE_D)
    # closed, contented eyes; nose; small mouth; whiskers
    arc(482, 448, 21, math.radians(15), math.radians(165), 8, INK, ry=15)
    arc(562, 448, 21, math.radians(15), math.radians(165), 8, INK, ry=15)
    poly([(510, 478), (534, 478), (522, 494)], (214, 84, 110))
    arc(510, 494, 13, math.radians(10), math.radians(150), 6, INK, ry=10)
    arc(534, 494, 13, math.radians(30), math.radians(170), 6, INK, ry=10)
    for a, b in (((452, 478), (392, 462)), ((452, 496), (396, 498)),
                 ((592, 478), (650, 460)), ((592, 496), (646, 500))):
        capsule(a, b, 5, (255, 240, 220))
    ellipse(462, 500, 20, 12, PINK)
    ellipse(582, 500, 20, 12, PINK)
    # one paw draped over the mattress edge, toe beans showing
    capsule((626, 530), (616, 622), 58, INK)
    capsule((626, 530), (616, 622), 45, ORANGE)
    outlined_ellipse(614, 640, 36, 30, ORANGE, ow=6)
    ellipse(614, 646, 15, 11, PINK)
    for dx in (-20, 0, 20):
        ellipse(614 + dx, 622, 8, 10, PINK)
    # sleep bubbles rising from the nose (no letters, just bubbles)
    for cx, cy, r in ((442, 398, 11), (412, 356, 16), (374, 304, 23)):
        circle(cx, cy, r, INK)
        circle(cx, cy, r - 5, (214, 236, 250))
        circle(cx - r // 3, cy - r // 3, max(3, r // 4), WHITE)
    # gold connector rings where the straps meet the bed frame
    for cx, cy in ((414, 398), (910, 468)):
        circle(cx, cy, 15, INK)
        circle(cx, cy, 9, GOLD)
    # sway arcs by the bed corners
    arc(392, 640, 52, math.radians(35), math.radians(120), 8, (255, 226, 190))
    arc(940, 668, 52, math.radians(55), math.radians(145), 8, (255, 226, 190))


def falling_bits():
    # a slipper and a fish toy tumbling from the lifted bed
    for x, y in ((668, 700), (792, 700)):
        capsule((x, y - 44), (x, y - 18), 7, (255, 226, 190))
    outlined_ellipse(668, 728, 44, 20, PINK, rot=0.5, ow=6)
    ellipse(652, 714, 26, 13, (255, 196, 208), rot=0.5)
    arc(656, 716, 24, math.radians(200), math.radians(340), 9,
        (214, 84, 110), ry=16)                 # slipper strap
    fish = [(756, 724), (806, 700), (838, 724), (806, 750)]
    outlined_poly(fish, BLUE_L, 6)
    poly([(756, 724), (724, 700), (728, 748)], (110, 178, 220))
    circle(816, 720, 6, INK)


def clock_operator():
    # control box with a bent lever
    outlined_poly([(468, 748), (574, 748), (590, 848), (452, 848)],
                  (74, 80, 100), 8)
    rounded_rect(488, 776, 556, 812, 10, (52, 58, 82))
    circle(508, 794, 11, GOLD)
    circle(540, 794, 11, RED)
    capsule((524, 752), (512, 700), 20, INK)
    capsule((512, 700), (492, 668), 20, INK)
    capsule((524, 752), (512, 700), 11, GRAY)
    capsule((512, 700), (492, 668), 11, GRAY)
    # legs braced wide, shoes dug in
    capsule((306, 792), (258, 872), 34, INK)
    capsule((306, 792), (258, 872), 22, RED_D)
    capsule((392, 792), (448, 866), 34, INK)
    capsule((392, 792), (448, 866), 22, RED_D)
    outlined_ellipse(248, 884, 42, 19, INK, ow=4)
    outlined_ellipse(462, 878, 42, 19, INK, ow=4)
    # bells, shaking with effort
    capsule((292, 628), (262, 592), 18, INK)
    capsule((404, 628), (434, 592), 18, INK)
    outlined_ellipse(252, 578, 60, 40, GOLD, rot=-0.6, ow=7)
    outlined_ellipse(444, 578, 60, 40, GOLD, rot=0.6, ow=7)
    circle(348, 592, 15, INK)
    capsule((348, 592), (348, 622), 12, INK)
    # one ring arc by the left bell only; the right bell sits too close
    # to the cat's chin for an arc to read cleanly
    arc(196, 540, 42, math.radians(140), math.radians(235), 8, GOLD)
    # body and face
    outlined_ellipse(348, 708, 110, 106, RED, ow=8)
    outlined_ellipse(348, 708, 88, 84, CREAM, ow=5)
    for i in range(12):                       # tick dots only, no numerals
        a = i * math.pi / 6
        circle(348 + 74 * math.cos(a), 708 + 70 * math.sin(a),
               6 if i % 3 == 0 else 4, INK)
    # straining brows, eyes locked upward on the cat
    capsule((292, 656), (330, 672), 11, INK)
    capsule((404, 656), (366, 672), 11, INK)
    outlined_ellipse(314, 692, 19, 23, WHITE, ow=4)
    outlined_ellipse(382, 692, 19, 23, WHITE, ow=4)
    circle(322, 680, 8, INK)
    circle(390, 680, 8, INK)
    # gritted teeth
    rounded_rect(312, 736, 384, 774, 12, INK)
    rounded_rect(318, 742, 378, 768, 9, WHITE)
    for x in (333, 348, 363):
        capsule((x, 744), (x, 766), 5, INK)
    capsule((318, 755), (378, 755), 5, INK)
    ellipse(288, 730, 17, 11, PINK)
    ellipse(408, 730, 17, 11, PINK)
    # both arms hauling the lever knob
    capsule((438, 712), (498, 676), 36, INK)
    capsule((438, 712), (498, 676), 24, RED)
    capsule((442, 756), (506, 700), 36, INK)
    capsule((442, 756), (506, 700), 24, RED_D)
    circle(492, 668, 24, INK)
    circle(492, 668, 17, RED)
    outlined_ellipse(486, 660, 17, 14, WHITE, ow=4)
    outlined_ellipse(510, 686, 17, 14, WHITE, ow=4)
    # sweat flying
    for cx, cy, r in ((222, 648, 13), (196, 706, 11), (238, 596, 10),
                      (470, 620, 10)):
        poly([(cx, cy - r * 2), (cx - r, cy + r), (cx + r, cy + r)], BLUE_L)
        circle(cx, cy + r // 2, r, BLUE_L)


def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        r0 = (2 * y) * PW * 3
        r1 = (2 * y + 1) * PW * 3
        o = y * W * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            j = o + 3 * x
            out[j] = (px[i0] + px[i0 + 3] + px[i1] + px[i1 + 3]) // 4
            out[j + 1] = (px[i0 + 1] + px[i0 + 4] + px[i1 + 1] + px[i1 + 4]) // 4
            out[j + 2] = (px[i0 + 2] + px[i0 + 5] + px[i1 + 2] + px[i1 + 5]) // 4
    return bytes(out)


def write_png(path, rgb):
    raw = b"".join(b"\x00" + rgb[y * W * 3:(y + 1) * W * 3] for y in range(H))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png)
    return len(png)


def main():
    background()
    crane()
    bed_and_cat()
    falling_bits()
    clock_operator()
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR")
                   or Path(__file__).resolve().parent / "output")
    size = write_png(out_dir / "entry.png", downsample())
    print(f"wrote {out_dir / 'entry.png'} ({W}x{H}, {size} bytes)")


if __name__ == "__main__":
    main()
