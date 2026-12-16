#!/usr/bin/env python3
"""The Sofa Did It to Itself.

Original 1024x1024 courtroom cartoon rendered with the Python standard
library only: a scanline rasterizer at 2x supersampling and a hand-rolled
PNG encoder. A golden retriever sits in exploded cushion fluff before the
bench, delivering its entire defence in one speech bubble.
"""
import math
import os
import struct
import zlib

SS = 2
DIM = 1024
PX = bytearray(DIM * SS * DIM * SS * 3)

INK = (52, 32, 22)
NAVY = (30, 44, 78)
NAVY_L = (44, 62, 104)
WOOD = (128, 78, 44)
WOOD_D = (94, 54, 30)
WOOD_L = (164, 108, 62)
SOFA = (176, 52, 84)
SOFA_D = (132, 34, 62)
SOFA_L = (208, 92, 118)
HOLE = (62, 20, 36)
GOLD = (238, 172, 70)
GOLD_D = (202, 124, 38)
GOLD_L = (252, 206, 118)
CREAM = (255, 242, 214)
FLUFF = (255, 250, 238)
FLUFF_SH = (234, 218, 192)
BRASS = (226, 178, 64)
WHITE = (255, 255, 255)
BLACK = (28, 22, 20)
PINK = (246, 158, 148)


def span(x0, x1, y, c):
    a = max(0, int(x0 * SS))
    b = min(DIM * SS, int(x1 * SS))
    if b > a:
        i = (y * DIM * SS + a) * 3
        PX[i:i + (b - a) * 3] = bytes(c) * (b - a)


def box(x0, y0, x1, y1, c):
    for y in range(max(0, int(y0 * SS)), min(DIM * SS, int(y1 * SS))):
        span(x0, x1, y, c)


def oval(cx, cy, rx, ry, c):
    for y in range(max(0, int((cy - ry) * SS)),
                   min(DIM * SS, int((cy + ry) * SS) + 1)):
        t = (y / SS - cy) / ry
        if abs(t) < 1:
            dx = rx * math.sqrt(1 - t * t)
            span(cx - dx, cx + dx, y, c)


def oval_o(cx, cy, rx, ry, c, w=7):
    oval(cx, cy, rx + w / 2, ry + w / 2, INK)
    oval(cx, cy, rx, ry, c)


def shape(points, c):
    ys = [p[1] for p in points]
    n = len(points)
    for y in range(max(0, int(min(ys) * SS)),
                   min(DIM * SS, int(max(ys) * SS) + 1)):
        fy = y / SS
        hits = []
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= fy < y2) or (y2 <= fy < y1):
                hits.append(x1 + (fy - y1) * (x2 - x1) / (y2 - y1))
        hits.sort()
        for i in range(0, len(hits) - 1, 2):
            span(hits[i], hits[i + 1], y, c)


def stroke(x1, y1, x2, y2, w, c):
    steps = max(1, int(math.hypot(x2 - x1, y2 - y1) * 2))
    for i in range(steps + 1):
        t = i / steps
        oval(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, w / 2, c)


def path(points, w, c, close=False):
    pts = list(points) + ([points[0]] if close else [])
    for a, b in zip(pts, pts[1:]):
        stroke(a[0], a[1], b[0], b[1], w, c)


def shape_o(points, c, w=7):
    shape(points, c)
    path(points, w, INK, close=True)


def round_box(x0, y0, x1, y1, r, c):
    box(x0 + r, y0, x1 - r, y1, c)
    box(x0, y0 + r, x1, y1 - r, c)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        oval(cx, cy, r, r, c)


def round_box_o(x0, y0, x1, y1, r, c, w=7):
    round_box(x0 - w / 2, y0 - w / 2, x1 + w / 2, y1 + w / 2, r + w / 2, INK)
    round_box(x0, y0, x1, y1, r, c)


def curve(cx, cy, rx, ry, a0, a1, w, c):
    steps = max(8, int(abs(a1 - a0) * 42))
    prev = None
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            stroke(prev[0], prev[1], p[0], p[1], w, c)
        prev = p


class Dice:
    def __init__(self, seed):
        self.v = seed

    def f(self):
        self.v = (1103515245 * self.v + 12345) % 2147483648
        return self.v / 2147483648.0

    def u(self, a, b):
        return a + (b - a) * self.f()


GLYPH = {
    'A': [[(0, 6), (2, 0), (4, 6)], [(0.9, 4), (3.1, 4)]],
    'C': [[(4, 1.2), (2.2, 0), (0.4, 1.6), (0.4, 4.4), (2.2, 6), (4, 4.8)]],
    'D': [[(0, 0), (0, 6)], [(0, 0), (2.4, 0), (4, 2), (4, 4), (2.4, 6), (0, 6)]],
    'E': [[(4, 0), (0, 0), (0, 6), (4, 6)], [(0, 3), (3, 3)]],
    'F': [[(4, 0), (0, 0), (0, 6)], [(0, 3), (3, 3)]],
    'H': [[(0, 0), (0, 6)], [(4, 0), (4, 6)], [(0, 3), (4, 3)]],
    'I': [[(2, 0), (2, 6)], [(0.6, 0), (3.4, 0)], [(0.6, 6), (3.4, 6)]],
    'L': [[(0, 0), (0, 6), (4, 6)]],
    'N': [[(0, 6), (0, 0), (4, 6), (4, 0)]],
    'O': [[(2, 0), (3.6, 1), (4, 3), (3.6, 5), (2, 6), (0.4, 5), (0, 3),
           (0.4, 1), (2, 0)]],
    'S': [[(4, 1.1), (2.2, 0), (0.4, 1.4), (1.2, 3), (3.2, 3.4), (4, 4.6),
           (2.2, 6), (0, 5)]],
    'T': [[(0, 0), (4, 0)], [(2, 0), (2, 6)]],
    'W': [[(0, 0), (1, 6), (2, 2.2), (3, 6), (4, 0)]],
    '0': [[(2, 0), (3.6, 1), (4, 3), (3.6, 5), (2, 6), (0.4, 5), (0, 3),
           (0.4, 1), (2, 0)], [(0.8, 5.2), (3.2, 0.8)]],
    '1': [[(1, 1.4), (2.2, 0), (2.2, 6)], [(0.8, 6), (3.6, 6)]],
    ':': [],
    '.': [],
    ' ': [],
}


def lettering(s, cx, cy, size, c, w=None):
    w = w or max(3.0, size * 0.16)
    unit = size / 6.0
    adv = size * 0.78
    total = adv * len(s) - (adv - 4 * unit)
    for i, ch in enumerate(s.upper()):
        ox = cx - total / 2 + i * adv
        oy = cy - size / 2
        if ch in '.:':
            oval(ox + 2 * unit, oy + 5.6 * unit, w * 0.6, w * 0.6, c)
            if ch == ':':
                oval(ox + 2 * unit, oy + 1.6 * unit, w * 0.6, w * 0.6, c)
            continue
        for seg in GLYPH.get(ch, []):
            path([(ox + gx * unit, oy + gy * unit) for gx, gy in seg], w, c)


def stuffing(cx, cy, scale, dice, n=9):
    blobs = []
    for _ in range(n):
        a = dice.u(0, math.tau)
        d = dice.u(0, scale * 0.85)
        blobs.append((cx + d * math.cos(a), cy + d * math.sin(a) * 0.6,
                      dice.u(scale * 0.34, scale * 0.62)))
    for x, y, r in blobs:
        oval(x, y + r * 0.22, r, r, FLUFF_SH)
    for x, y, r in blobs:
        oval(x, y, r, r, FLUFF)
    for x, y, r in blobs[::3]:
        curve(x, y, r * 0.6, r * 0.48, math.pi * 1.05, math.pi * 1.75, 3.5,
              FLUFF_SH)


def scene():
    dice = Dice(16122026)
    # courtroom wall: navy panels with brass trim
    box(0, 0, 1024, 780, NAVY)
    for x in range(0, 1024, 170):
        box(x, 0, x + 64, 780, NAVY_L)
    box(0, 736, 1024, 752, BRASS)
    # wood floor
    box(0, 752, 1024, 1024, WOOD)
    for y in range(792, 1024, 42):
        box(0, y, 1024, y + 5, WOOD_D)
    for x in range(90, 1024, 190):
        box(x, 752, x + 5, 1024, WOOD_D)
    # round seal on the wall, top-left
    oval_o(140, 132, 84, 84, BRASS, 7)
    oval(140, 132, 64, 64, NAVY)
    curve(140, 140, 34, 30, math.pi, math.tau, 7, BRASS)
    stroke(140, 110, 140, 168, 7, BRASS)
    stroke(104, 128, 176, 128, 6, BRASS)
    for sx in (104, 176):
        shape_o([(sx - 26, 156), (sx + 26, 156), (sx, 182)], BRASS, 5)

    # the exhibit: torn sofa on the bench platform
    box(70, 690, 954, 752, WOOD_D)
    box(70, 690, 954, 706, WOOD_L)
    round_box_o(120, 330, 904, 640, 54, SOFA, 9)
    round_box(152, 360, 494, 552, 38, SOFA_L)
    round_box(530, 360, 872, 552, 38, SOFA_L)
    for bx in (246, 402, 626, 782):
        oval(bx, 456, 11, 11, SOFA_D)
    round_box_o(152, 560, 498, 660, 32, SOFA_D, 8)
    round_box_o(526, 560, 872, 660, 32, SOFA_D, 8)
    round_box_o(86, 458, 210, 694, 46, SOFA, 9)
    round_box_o(814, 458, 938, 694, 46, SOFA, 9)
    # jagged tears with dark holes, hanging flaps, coil springs
    shape_o([(204, 392), (272, 356), (308, 414), (374, 376), (404, 452),
             (456, 432), (434, 520), (362, 496), (324, 552), (258, 504),
             (212, 538), (228, 460)], HOLE, 7)
    shape_o([(646, 404), (706, 380), (738, 436), (796, 416), (780, 496),
             (708, 476), (668, 516), (640, 458)], HOLE, 7)
    shape_o([(258, 504), (324, 552), (292, 618), (242, 570)], SOFA_D, 6)
    shape_o([(708, 476), (780, 496), (752, 562), (702, 528)], SOFA_D, 6)
    for sx, sy in ((318, 456), (692, 448)):
        for i in range(4):
            curve(sx + i * 26, sy, 15, 22, 0, math.tau, 6, (168, 176, 186))
    stuffing(262, 384, 74, dice, 11)
    stuffing(440, 506, 50, dice, 8)
    stuffing(812, 484, 54, dice, 9)
    stuffing(188, 528, 58, dice, 8)
    stuffing(842, 552, 62, dice, 8)
    for cx, cy, sc in ((150, 292, 40), (330, 216, 32), (700, 228, 36),
                       (892, 330, 34), (96, 430, 30), (940, 452, 30)):
        stuffing(cx, cy, sc, dice, 7)

    # law books stacked left, gavel resting right
    for i, (bw, c) in enumerate(((150, (120, 44, 44)), (132, (44, 84, 120)),
                                 (116, (52, 110, 72)))):
        y = 872 - i * 44
        round_box_o(64, y - 40, 64 + bw, y, 8, c, 6)
        box(78, y - 30, 92, y - 10, BRASS)
    # gavel resting on its sound block, right of the defendant
    oval_o(880, 906, 96, 26, WOOD_D, 7)
    oval(880, 898, 84, 18, WOOD_L)
    stroke(880, 892, 880, 822, 30, WOOD_D)
    stroke(880, 892, 880, 822, 17, WOOD_L)
    round_box_o(800, 756, 960, 826, 30, WOOD, 7)
    box(832, 758, 850, 824, BRASS)
    box(910, 758, 928, 824, BRASS)
    oval(800, 791, 16, 32, WOOD_L)
    oval(960, 791, 16, 32, WOOD_L)

    # ---- defendant: big golden, sitting proud in the fluff -----------------
    shape_o([(362, 812), (244, 862), (200, 816), (272, 748), (372, 736)],
            GOLD_D, 8)                                    # tail
    stuffing(236, 828, 38, dice, 6)
    oval_o(372, 784, 116, 126, GOLD, 9)                   # haunches
    oval_o(652, 784, 116, 126, GOLD, 9)
    oval(348, 810, 64, 82, GOLD_L)
    oval(676, 810, 64, 82, GOLD_L)
    shape_o([(512, 456), (640, 562), (666, 802), (598, 886), (426, 886),
             (358, 802), (384, 562)], GOLD, 9)            # body
    shape([(512, 504), (594, 598), (604, 802), (554, 874), (470, 874),
           (420, 802), (430, 598)], CREAM)                # chest
    for i in range(5):
        y = 600 + i * 52
        path([(454, y), (512, y + 30), (570, y)], 6, (240, 216, 170))
    round_box_o(416, 642, 488, 878, 34, GOLD, 8)          # straight foreleg
    oval_o(452, 886, 58, 34, GOLD_L, 8)
    for tx in (426, 452, 478):
        stroke(tx, 868, tx, 894, 5, GOLD_D)
    shape_o([(586, 622), (700, 558), (748, 602), (646, 702), (592, 702)],
            GOLD, 8)                                      # raised paw arm
    oval(628, 666, 52, 46, GOLD)
    curve(628, 666, 52, 46, math.pi * 0.15, math.pi * 0.85, 7, INK)
    oval_o(738, 574, 56, 62, GOLD_L, 8)                   # raised paw
    oval(738, 590, 26, 20, PINK)
    for dx, dy in ((-34, -34), (-12, -46), (12, -46), (34, -34)):
        oval(738 + dx, 574 + dy, 11, 11, PINK)
    shape_o([(410, 302), (332, 332), (318, 502), (358, 598), (422, 562),
             (438, 422)], GOLD_D, 8)                      # ears
    shape_o([(614, 302), (692, 332), (706, 502), (666, 598), (602, 562),
             (586, 422)], GOLD_D, 8)
    path([(374, 382), (358, 502), (386, 558)], 6, (170, 96, 28))
    path([(650, 382), (666, 502), (638, 558)], 6, (170, 96, 28))
    oval_o(512, 404, 158, 146, GOLD, 9)                   # head
    oval(512, 332, 118, 66, GOLD_L)
    shape([(386, 454), (342, 522), (406, 514), (394, 568), (454, 522),
           (450, 454)], GOLD)                             # cheek fluff
    shape([(638, 454), (682, 522), (618, 514), (630, 568), (570, 522),
           (574, 454)], GOLD)
    oval_o(512, 480, 92, 66, CREAM, 7)                    # muzzle
    oval_o(512, 442, 40, 28, BLACK, 5)                    # nose
    oval(498, 432, 13, 8, (124, 114, 112))
    curve(512, 478, 58, 36, math.pi * 0.05, math.pi * 0.78, 9, INK)
    stroke(570, 492, 602, 470, 9, INK)                    # smug hook
    oval(602, 470, 6, 6, INK)
    for ex in (442, 582):                                 # half-lidded side-eye
        oval_o(ex, 388, 34, 30, WHITE, 6)
        oval(ex - 17, 394, 15, 15, BLACK)
        oval(ex - 22, 388, 5, 5, WHITE)
        shape([(ex - 36, 374), (ex + 36, 374), (ex + 30, 354),
               (ex - 30, 354)], GOLD)
        curve(ex, 384, 36, 30, math.pi * 1.08, math.pi * 1.92, 8, INK)
    curve(442, 346, 40, 20, math.pi * 1.1, math.pi * 1.9, 9, GOLD_D)
    curve(582, 326, 42, 24, math.pi * 1.08, math.pi * 1.92, 10, GOLD_D)
    oval(402, 464, 22, 11, (248, 194, 156))
    oval(622, 464, 22, 11, (248, 194, 156))
    stuffing(512, 264, 44, dice, 8)                       # fluff on head
    stuffing(552, 426, 20, dice, 5)                       # fluff on nose
    stuffing(700, 518, 24, dice, 5)                       # fluff on paw

    # fluff piles across the courtroom floor + fabric scraps
    for cx, cy, sc in ((300, 930, 92), (512, 948, 106), (724, 930, 92),
                       (512, 872, 60)):
        stuffing(cx, cy, sc, dice, 10)
    for _ in range(40):
        stuffing(dice.u(30, 994), dice.u(760, 986), dice.u(12, 28), dice, 5)
    for sx, sy, a in ((356, 954, -0.3), (668, 950, 0.2), (512, 904, 0.1),
                      (252, 902, 0.5), (776, 902, -0.4)):
        ca, sa = math.cos(a), math.sin(a)
        pts = [(sx + dx * ca - dy * sa, sy + dx * sa + dy * ca)
               for dx, dy in ((-34, 12), (0, -20), (36, 8), (12, 22),
                              (-14, 20))]
        shape_o(pts, SOFA, 5)

    # the entire defence
    shape_o([(664, 238), (618, 326), (712, 266)], WHITE, 6)
    oval_o(764, 138, 224, 108, WHITE, 8)
    lettering("THE SOFA DID", 764, 100, 42, BLACK, 9)
    lettering("IT TO ITSELF.", 764, 170, 40, SOFA_D, 9)

    # case plaque along the bottom
    round_box_o(212, 946, 812, 1010, 14, WOOD_D, 7)
    round_box(224, 954, 800, 1002, 10, (250, 240, 214))
    lettering("CASE NO 1: 0 WITNESSES", 512, 978, 30, BLACK, 7)


def png_bytes():
    raw = bytearray()
    stride = DIM * SS * 3
    for y in range(DIM):
        raw.append(0)
        r0 = 2 * y * stride
        r1 = (2 * y + 1) * stride
        for x in range(DIM):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            raw.append((PX[i0] + PX[i0 + 3] + PX[i1] + PX[i1 + 3]) >> 2)
            raw.append((PX[i0 + 1] + PX[i0 + 4] + PX[i1 + 1] +
                        PX[i1 + 4]) >> 2)
            raw.append((PX[i0 + 2] + PX[i0 + 5] + PX[i1 + 2] +
                        PX[i1 + 5]) >> 2)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", DIM, DIM, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            chunk(b"IEND", b""))


def main():
    scene()
    data = png_bytes()
    try:
        os.makedirs("/output", exist_ok=True)
        with open("/output/entry.png", "wb") as f:
            f.write(data)
    except OSError:
        with open("entry.png", "wb") as f:
            f.write(data)


if __name__ == "__main__":
    main()
