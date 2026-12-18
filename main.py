#!/usr/bin/env python3
"""World's Worst Alarm Clock: Wake the Cat (v6) - blanket tug-of-war.

Pure-stdlib rasterizer: shapes are scanline-filled on a 2x supersampled
canvas, box-downsampled to 1024x1024, and written with a hand-rolled PNG
encoder. No text or numerals anywhere; the clock face uses dots and ticks.
"""
import math
import os
import struct
import zlib

SS = 2
W = H = 1024
CW = W * SS
CH = H * SS
canvas = bytearray(CW * CH * 3)


def C(hexstr):
    return (int(hexstr[0:2], 16), int(hexstr[2:4], 16), int(hexstr[4:6], 16))


def mix(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def span(y, x0, x1, col):
    if y < 0 or y >= CH:
        return
    x0 = max(0, int(x0))
    x1 = min(CW - 1, int(x1))
    if x1 < x0:
        return
    i = (y * CW + x0) * 3
    canvas[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)


def rect(x0, y0, x1, y1, col):
    for y in range(int(y0 * SS), int(y1 * SS) + 1):
        span(y, x0 * SS, x1 * SS, col)


def ellipse(cx, cy, rx, ry, col):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        span(y, cx - dx, cx + dx, col)


def polygon(pts, col):
    pts = [(x * SS, y * SS) for x, y in pts]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        n = len(pts)
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(y, xs[i], xs[i + 1], col)


def capsule(x0, y0, x1, y1, r, col):
    dx, dy = x1 - x0, y1 - y0
    ln = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / ln * r, dx / ln * r
    polygon([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
             (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], col)
    ellipse(x0, y0, r, r, col)
    ellipse(x1, y1, r, r, col)


def polyline(pts, r, col):
    for i in range(len(pts) - 1):
        capsule(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], r, col)


def arc(cx, cy, rx, ry, a0, a1, r, col, steps=28):
    pts = [(cx + rx * math.cos(a0 + (a1 - a0) * i / steps),
            cy + ry * math.sin(a0 + (a1 - a0) * i / steps))
           for i in range(steps + 1)]
    polyline(pts, r, col)


def rrect(x0, y0, x1, y1, r, col):
    rect(x0 + r, y0, x1 - r, y1, col)
    rect(x0, y0 + r, x1, y1 - r, col)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        ellipse(cx, cy, r, r, col)


def outline_ellipse(cx, cy, rx, ry, r, col):
    arc(cx, cy, rx, ry, 0, math.tau, r, col, steps=64)


# ---------- palette ----------
INK = C("3a2b3f")
WALL_T, WALL_B = C("f7d9b8"), C("e8a7a0")
FLOOR, FLOOR_D = C("b07a52"), C("96633f")
WOOD, WOOD_D = C("7c4f35"), C("5f3a26")
CREAM, SHEET = C("fff3dd"), C("f6e3c8")
BLANKET, BLANKET_D, BLANKET_L = C("3e7cb1"), C("2f6391"), C("6fa8cf")
CAT, CAT_D, CAT_L = C("f29b38"), C("d97a1f"), C("ffc27a")
CLOCK, CLOCK_D, FACE = C("e23b3b"), C("b92a2a"), C("fff6e3")
GOLD, TEAL = C("f2b33d"), C("2a9d8f")


def draw():
    # wall gradient + floor
    for y in range(0, 712):
        rect(0, y, W, y + 1, mix(WALL_T, WALL_B, y / 712))
    rect(0, 712, W, H, FLOOR)
    for i, y in enumerate(range(712, H, 52)):
        rect(0, y, W, y + 4, FLOOR_D)
        for x in range((i * 173) % 340, W, 340):
            rect(x, y, x + 4, y + 52, FLOOR_D)
    rect(0, 700, W, 716, C("c98a6b"))

    # window with dawn sky (left)
    rrect(58, 62, 348, 452, 26, WOOD_D)
    rrect(76, 80, 330, 434, 18, C("ffd9a0"))
    for y in range(80, 434):
        t = (y - 80) / 354
        col = mix(C("8ec9e8"), C("ffd9a0"), t)
        rect(84, y, 322, y + 1, col)
    ellipse(203, 356, 62, 62, C("ffb703"))          # rising sun
    ellipse(203, 356, 78, 78, C("ffd166"))          # halo ring behind sun
    ellipse(203, 356, 62, 62, C("ffb703"))
    polygon([(84, 434), (84, 372), (180, 330), (268, 386), (322, 360),
             (322, 434)], C("7fb069"))              # hills
    ellipse(140, 150, 44, 17, C("ffffff"))
    ellipse(176, 140, 34, 15, C("ffffff"))
    ellipse(272, 205, 38, 14, C("fff6e3"))
    rect(196, 80, 210, 434, WOOD_D)                 # mullions
    rect(76, 248, 330, 262, WOOD_D)
    # curtains
    polygon([(58, 62), (128, 62), (104, 300), (122, 452), (58, 452)], TEAL)
    polygon([(348, 62), (282, 62), (304, 300), (288, 452), (348, 452)], TEAL)
    for x in (82, 104):
        capsule(x, 84, x - 6, 430, 5, C("21867a"))
    for x in (306, 328):
        capsule(x, 84, x + 6, 430, 5, C("21867a"))
    rect(44, 48, 362, 66, WOOD_D)
    ellipse(44, 57, 13, 13, GOLD)
    ellipse(362, 57, 13, 13, GOLD)
    # sun rays spilling in
    for (x0, y0, x1, y1) in ((330, 300, 520, 470), (330, 380, 560, 560)):
        polyline([(x0, y0), (x1, y1)], 7, C("ffe3ae"))

    # picture frame (right wall): moon + stars, no text
    rrect(756, 84, 962, 272, 12, WOOD_D)
    rrect(772, 100, 946, 256, 8, C("2b3a67"))
    ellipse(884, 158, 34, 34, C("ffe8a3"))
    ellipse(902, 146, 30, 30, C("2b3a67"))
    for sx, sy, sr in ((812, 140, 6), (846, 206, 5), (920, 222, 6),
                       (800, 226, 4), (858, 126, 4)):
        ellipse(sx, sy, sr, sr, C("fff3b0"))
    # bunting across the top right
    arc(560, -150, 330, 300, math.radians(38), math.radians(88), 3, INK)
    for i, t in enumerate((0.12, 0.3, 0.48, 0.66, 0.84)):
        a = math.radians(38 + 50 * t)
        bx = 560 + 330 * math.cos(a)
        by = -150 + 300 * math.sin(a)
        col = (CLOCK, GOLD, TEAL, BLANKET, C("ef6f9c"))[i]
        polygon([(bx - 20, by), (bx + 20, by + 6), (bx - 2, by + 42)], col)

    # rug
    ellipse(512, 946, 430, 74, C("c65d4e"))
    ellipse(512, 946, 372, 58, C("e08a6d"))
    ellipse(512, 946, 300, 42, C("c65d4e"))

    # ---- bed ----
    rrect(118, 438, 906, 716, 34, WOOD)             # headboard
    rrect(142, 462, 882, 692, 26, WOOD_D)
    for x in range(196, 880, 96):                   # headboard slats
        rrect(x, 486, x + 34, 668, 14, WOOD)
    ellipse(512, 838, 430, 34, C("8a5a3a"))         # floor shadow
    rrect(84, 648, 944, 842, 30, SHEET)             # mattress
    rrect(84, 760, 944, 842, 30, C("ecd3ae"))
    rect(84, 812, 944, 842, WOOD)
    for x in (128, 862):                            # legs
        rrect(x, 836, x + 34, 918, 8, WOOD_D)
    rrect(138, 556, 452, 690, 44, CREAM)            # pillow
    rrect(158, 576, 432, 672, 36, C("fffaf0"))
    outline_ellipse(295, 624, 128, 40, 4, C("ecd9b8"))

    # ---- blanket, stretched taut in the tug-of-war ----
    # top edge runs from the cat's gripping paw (right) up to the clock's
    # hands; the body of the blanket covers the right half of the bed.
    blanket = [(470, 700), (540, 622), (648, 592), (752, 566),
               (806, 640), (824, 792), (780, 842), (470, 842), (438, 768)]
    polygon(blanket, BLANKET)
    polygon([(470, 700), (540, 622), (648, 592), (752, 566), (770, 606),
             (650, 634), (548, 664), (492, 736)], BLANKET_L)   # taut fold sheen
    polyline([(540, 622), (648, 592), (752, 566)], 7, BLANKET_D)  # taut edge
    polyline([(470, 700), (540, 622)], 7, BLANKET_D)
    for fx, fy in ((560, 700), (640, 672), (716, 648)):           # strain folds
        polyline([(fx, fy), (fx + 66, fy + 88)], 6, BLANKET_D)
        polyline([(fx + 22, fy - 8), (fx + 92, fy + 70)], 4, BLANKET_L)
    for dx, dy in ((540, 776), (640, 800), (736, 772), (600, 724),
                   (700, 716), (790, 700)):                        # dot pattern
        ellipse(dx, dy, 13, 13, C("ffd166"))
        ellipse(dx, dy, 6, 6, C("fff3b0"))
    polyline([(452, 800), (780, 826)], 8, GOLD)                    # trim
    # tension lines flying off the taut edge
    for (x0, y0, x1, y1) in ((596, 566, 576, 532), (668, 552, 656, 516),
                             (724, 534, 720, 498)):
        capsule(x0, y0, x1, y1, 5, INK)

    # ---- the cat: asleep, winning with one paw ----
    ellipse(368, 712, 196, 42, C("e8cfa5"))         # contact shadow
    # tail curled around the front
    arc(392, 668, 168, 66, math.radians(8), math.radians(168), 21, CAT)
    arc(392, 668, 168, 66, math.radians(8), math.radians(168), 21, CAT)
    for a in (30, 62, 94, 126):
        tx = 392 + 168 * math.cos(math.radians(a))
        ty = 668 + 66 * math.sin(math.radians(a))
        capsule(tx, ty - 16, tx + 6, ty + 16, 7, CAT_D)
    ellipse(388, 646, 188, 104, CAT)                # curled body
    ellipse(388, 672, 150, 76, CAT_L)               # belly light
    ellipse(388, 646, 188, 104, CAT)
    ellipse(410, 690, 128, 52, CAT_L)
    for sx in (420, 478, 532):                      # back stripes
        arc(sx, 618, 30, 58, math.radians(200), math.radians(330), 8, CAT_D)
    # gripping foreleg stretched to the blanket corner
    capsule(470, 648, 548, 624, 27, CAT)
    capsule(470, 648, 548, 624, 27, CAT)
    ellipse(552, 622, 34, 30, CAT)                  # paw over the blanket
    for tx in (534, 552, 570):                      # toe beans gripping
        ellipse(tx, 640, 10, 13, C("f7a8b8"))
        capsule(tx, 606, tx, 626, 4, CAT_D)
    ellipse(330, 706, 56, 26, CAT)                  # tucked hind paw
    for tx in (306, 330, 354):
        capsule(tx, 692, tx, 712, 4, CAT_D)
    # head resting on the pillow
    polygon([(196, 512), (222, 428), (282, 492)], CAT)     # ears
    polygon([(318, 486), (372, 414), (384, 506)], CAT)
    polygon([(214, 498), (230, 452), (262, 490)], C("f7a8b8"))
    polygon([(332, 482), (362, 442), (368, 494)], C("f7a8b8"))
    ellipse(292, 566, 108, 96, CAT)                 # head
    ellipse(292, 606, 66, 46, CAT_L)                # muzzle
    for sx in (258, 292, 326):                      # forehead stripes
        capsule(sx, 482, sx, 514, 7, CAT_D)
    arc(238, 566, 26, 18, math.radians(15), math.radians(165), 6, INK)
    arc(348, 566, 26, 18, math.radians(15), math.radians(165), 6, INK)
    polygon([(282, 596), (304, 596), (293, 610)], C("e56b8c"))  # nose
    arc(278, 610, 16, 12, math.radians(0), math.radians(140), 5, INK)
    arc(310, 610, 16, 12, math.radians(40), math.radians(180), 5, INK)
    ellipse(212, 606, 22, 13, C("f6a58e"))          # blush
    ellipse(374, 606, 22, 13, C("f6a58e"))
    for sgn in (-1, 1):                             # whiskers
        for dy in (-12, 2, 16):
            capsule(292 + sgn * 52, 600 + dy // 2,
                    292 + sgn * 128, 592 + dy, 3, C("fffaf0"))
    # sleep bubbles drifting up (no letters)
    for bx, by, br in ((196, 452, 13), (162, 406, 19), (118, 348, 26)):
        outline_ellipse(bx, by, br, br, 5, C("bfe3f2"))
        ellipse(bx - br // 3, by - br // 3, max(3, br // 4),
                max(3, br // 4), C("ffffff"))

    # ---- the alarm clock: hauling with everything it has ----
    ellipse(828, 806, 118, 24, BLANKET_D)           # shadow on blanket
    for (x0, y0, x1, y1) in ((664, 812, 606, 812), (672, 788, 626, 780),
                             (660, 764, 620, 748)):  # skid marks
        capsule(x0, y0, x1, y1, 5, C("fff3dd"))
    # bells seated close on the body, stems visible, + ringing arcs
    capsule(782, 472, 750, 424, 13, INK)
    capsule(874, 472, 906, 424, 13, INK)
    ellipse(738, 408, 48, 36, GOLD)
    ellipse(918, 408, 48, 36, GOLD)
    ellipse(724, 396, 17, 11, C("ffd97a"))
    ellipse(904, 396, 17, 11, C("ffd97a"))
    arc(700, 408, 64, 52, math.radians(120), math.radians(235), 6, GOLD)
    arc(956, 408, 64, 52, math.radians(-55), math.radians(60), 6, GOLD)
    capsule(828, 452, 828, 416, 12, INK)            # top button stem
    ellipse(828, 408, 27, 16, GOLD)                 # snooze button
    # body + face
    ellipse(828, 566, 122, 122, CLOCK)
    arc(828, 566, 104, 104, math.radians(120), math.radians(300), 10,
        C("f27070"))                                # rim highlight
    ellipse(828, 566, 94, 94, FACE)
    for i in range(12):                             # dot markers, no numerals
        a = i * math.tau / 12
        ellipse(828 + 76 * math.cos(a), 566 + 76 * math.sin(a),
                7 if i % 3 == 0 else 4, 7 if i % 3 == 0 else 4, INK)
    capsule(828, 566, 828, 508, 8, INK)             # hands near wake-up time
    capsule(828, 566, 884, 592, 8, INK)
    ellipse(828, 566, 11, 11, CLOCK)
    # straining face: squeezed-shut eyes, gritted teeth, sweat
    polyline([(776, 532), (798, 546), (776, 560)], 7, INK)
    polyline([(880, 532), (858, 546), (880, 560)], 7, INK)
    rrect(794, 614, 864, 646, 10, C("ffffff"))      # gritted teeth
    polyline([(794, 614), (864, 614), (864, 646), (794, 646), (794, 614)],
             5, INK)
    for tx in (812, 829, 846):
        capsule(tx, 617, tx, 643, 4, INK)
    capsule(797, 630, 861, 630, 4, INK)
    for sx, sy in ((706, 478), (684, 528), (950, 486), (970, 540)):
        polygon([(sx, sy - 26), (sx + 15, sy + 12), (sx - 15, sy + 12)],
                C("7fd4f7"))                        # sweat drops
        ellipse(sx, sy + 10, 15, 13, C("7fd4f7"))
        ellipse(sx - 5, sy + 4, 5, 5, C("dff6ff"))
    # braced, slipping legs drawn over the blanket
    capsule(792, 700, 726, 792, 17, CLOCK_D)        # front leg, foot sliding
    capsule(862, 700, 906, 786, 17, CLOCK_D)        # back leg braced
    ellipse(714, 800, 40, 17, INK)                  # shoes
    ellipse(914, 794, 40, 17, INK)
    # arms over the body, stretched left, hands gripping the blanket edge
    capsule(748, 606, 700, 580, 16, CLOCK_D)
    capsule(752, 652, 714, 616, 16, CLOCK_D)
    ellipse(694, 578, 25, 23, CREAM)                # gripping hands
    ellipse(710, 614, 25, 23, CREAM)
    for fx, fy in ((678, 562), (694, 558), (710, 564),
                   (694, 598), (710, 594), (726, 600)):
        capsule(fx, fy, fx + 4, fy + 20, 4, INK)    # fingers dug in
    # effort shake lines around the body
    for (x0, y0, x1, y1) in ((956, 640, 992, 664), (828, 706, 828, 740)):
        capsule(x0, y0, x1, y1, 6, INK)

    # floor props: slippers, yarn, fish toy, books, plant
    ellipse(238, 920, 58, 22, TEAL)
    ellipse(356, 936, 58, 22, TEAL)
    ellipse(212, 912, 26, 16, C("7fd4c7"))
    ellipse(330, 928, 26, 16, C("7fd4c7"))
    ellipse(648, 922, 40, 40, C("ef6f9c"))          # yarn ball
    arc(648, 922, 34, 20, 0, math.tau, 5, C("d94f7e"))
    arc(648, 922, 20, 34, 0, math.tau, 5, C("d94f7e"))
    polyline([(684, 946), (736, 962), (782, 946)], 5, C("d94f7e"))
    polygon([(468, 934), (528, 912), (528, 956)], GOLD)   # fish toy
    ellipse(452, 934, 30, 22, GOLD)
    ellipse(442, 928, 5, 5, INK)
    rrect(96, 862, 196, 888, 6, BLANKET)            # book stack
    rrect(108, 836, 202, 862, 6, CLOCK)
    rrect(120, 812, 196, 836, 6, TEAL)
    polygon([(918, 918), (986, 918), (972, 976), (932, 976)], C("c65d4e"))
    for a in (-50, -25, 0, 25, 50):                 # plant leaves
        lx = 952 + 56 * math.sin(math.radians(a))
        ly = 918 - 84 * math.cos(math.radians(a))
        capsule(952, 918, lx, ly, 11, C("4c956c"))


def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        r0 = (2 * y) * CW * 3
        r1 = (2 * y + 1) * CW * 3
        o = y * W * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            j = o + 3 * x
            out[j] = (canvas[i0] + canvas[i0 + 3] +
                      canvas[i1] + canvas[i1 + 3] + 2) >> 2
            out[j + 1] = (canvas[i0 + 1] + canvas[i0 + 4] +
                          canvas[i1 + 1] + canvas[i1 + 4] + 2) >> 2
            out[j + 2] = (canvas[i0 + 2] + canvas[i0 + 5] +
                          canvas[i1 + 2] + canvas[i1 + 5] + 2) >> 2
    return bytes(out)


def write_png(path, rgb):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    os.chmod(path, 0o644)


def main():
    draw()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or os.path.join(
        os.getcwd(), "output")
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"), downsample())


if __name__ == "__main__":
    main()
