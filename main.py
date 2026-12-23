#!/usr/bin/env python3
"""Cat Crime Scene: wordless comedy illustration.

Pure standard library. Draws a proud, halo-wearing orange tabby sitting
beside an overturned flowerpot (soil paw-prints lead straight to its
raised, soil-dusted paw) and a tipped coffee mug, then writes a
1024x1024 PNG to /output/entry.png. No text anywhere in the picture.

Rendered at 2x supersampling with scanline fills, downsampled, given a
fine paper grain, and encoded with a hand-written PNG encoder.
"""
import math
import os
import struct
import zlib

SS = 2
W = 1024
SW = W * SS
SH = W * SS
buf = bytearray(SW * SH * 3)


def _set_span(y, x0, x1, rgb):
    if y < 0 or y >= SH:
        return
    x0 = max(0, x0)
    x1 = min(SW - 1, x1)
    if x1 < x0:
        return
    i = (y * SW + x0) * 3
    n = x1 - x0 + 1
    buf[i:i + n * 3] = bytes(rgb) * n


def rect(x, y, w, h, rgb):
    x0, x1 = int(x * SS), int((x + w) * SS) - 1
    for yy in range(int(y * SS), int((y + h) * SS)):
        _set_span(yy, x0, x1, rgb)


def ellipse(cx, cy, rx, ry, rgb, rot=0.0):
    """Filled ellipse, optionally rotated (radians)."""
    if rot == 0.0:
        y0, y1 = int((cy - ry) * SS), int((cy + ry) * SS)
        for yy in range(y0, y1 + 1):
            dy = (yy / SS - cy) / ry
            if abs(dy) >= 1.0:
                continue
            dx = rx * math.sqrt(1.0 - dy * dy)
            _set_span(yy, int((cx - dx) * SS), int((cx + dx) * SS), rgb)
        return
    r = max(rx, ry)
    c, s = math.cos(rot), math.sin(rot)
    y0, y1 = int((cy - r) * SS), int((cy + r) * SS)
    for yy in range(y0, y1 + 1):
        py = yy / SS - cy
        # solve for x range: ((x c + py s)/rx)^2 + ((-x s + py c)/ry)^2 = 1
        a = (c / rx) ** 2 + (s / ry) ** 2
        b = 2.0 * py * (c * s / rx ** 2 - s * c / ry ** 2)
        cc = (py * s / rx) ** 2 + (py * c / ry) ** 2 - 1.0
        disc = b * b - 4.0 * a * cc
        if disc < 0:
            continue
        sq = math.sqrt(disc)
        xa = (-b - sq) / (2.0 * a)
        xb = (-b + sq) / (2.0 * a)
        _set_span(yy, int((cx + xa) * SS), int((cx + xb) * SS), rgb)


def circle(cx, cy, r, rgb):
    ellipse(cx, cy, r, r, rgb)


def polygon(pts, rgb):
    ys = [p[1] for p in pts]
    y0, y1 = int(min(ys) * SS), int(max(ys) * SS)
    n = len(pts)
    for yy in range(y0, y1 + 1):
        py = yy / SS
        xs = []
        for i in range(n):
            x1, yy1 = pts[i]
            x2, yy2 = pts[(i + 1) % n]
            if (yy1 <= py < yy2) or (yy2 <= py < yy1):
                xs.append(x1 + (py - yy1) * (x2 - x1) / (yy2 - yy1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _set_span(yy, int(xs[i] * SS), int(xs[i + 1] * SS), rgb)


def thick_line(x1, y1, x2, y2, w, rgb):
    dx, dy = x2 - x1, y2 - y1
    ln = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / ln * w / 2.0, dx / ln * w / 2.0
    polygon([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
             (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], rgb)
    circle(x1, y1, w / 2.0, rgb)
    circle(x2, y2, w / 2.0, rgb)


def polyline(pts, w, rgb):
    for i in range(len(pts) - 1):
        thick_line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], w, rgb)


def bezier(p0, p1, p2, p3, w, rgb, steps=48):
    prev = p0
    for i in range(1, steps + 1):
        t = i / steps
        mt = 1.0 - t
        x = (mt ** 3 * p0[0] + 3 * mt * mt * t * p1[0]
             + 3 * mt * t * t * p2[0] + t ** 3 * p3[0])
        y = (mt ** 3 * p0[1] + 3 * mt * mt * t * p1[1]
             + 3 * mt * t * t * p2[1] + t ** 3 * p3[1])
        thick_line(prev[0], prev[1], x, y, w, rgb)
        prev = (x, y)


def outlined_ellipse(cx, cy, rx, ry, fill, line, lw=5.0, rot=0.0):
    ellipse(cx, cy, rx + lw, ry + lw, line, rot)
    ellipse(cx, cy, rx, ry, fill, rot)


def outlined_polygon(pts, fill, line, lw=5.0):
    polygon(pts, line)
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    inner = []
    for x, y in pts:
        dx, dy = cx - x, cy - y
        ln = math.hypot(dx, dy) or 1.0
        inner.append((x + dx / ln * lw, y + dy / ln * lw))
    polygon(inner, fill)


def shade(rgb, f):
    return tuple(max(0, min(255, int(c * f))) for c in rgb)


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


# ---- palette -------------------------------------------------------------
INK = (74, 44, 32)
CREAM = (250, 238, 214)
WALL = (246, 226, 188)
WALL2 = (238, 211, 165)
TILE_LINE = (222, 190, 140)
WOOD = (176, 118, 72)
WOOD_D = (143, 90, 52)
WOOD_L = (203, 148, 96)
SKY = (150, 205, 235)
SKY2 = (205, 236, 248)
SUN = (252, 205, 84)
LEAF = (86, 158, 82)
LEAF_D = (55, 120, 58)
LEAF_L = (130, 196, 110)
TERRA = (196, 96, 58)
TERRA_D = (158, 70, 40)
TERRA_L = (224, 132, 84)
SOIL = (92, 60, 38)
SOIL_D = (64, 40, 24)
SOIL_L = (126, 88, 54)
CAT = (240, 150, 62)
CAT_D = (206, 110, 38)
CAT_L = (252, 186, 104)
BELLY = (255, 240, 216)
PINK = (244, 150, 156)
PINK_D = (226, 106, 118)
WHITE = (255, 253, 248)
COFFEE = (96, 54, 28)
COFFEE_L = (140, 88, 46)
MUG = (66, 140, 168)
MUG_D = (44, 104, 130)
GOLD = (250, 196, 66)
GOLD_D = (222, 158, 34)
RUG = (178, 74, 74)
RUG_D = (146, 54, 56)
RUG_L = (206, 108, 96)


def draw_background():
    # wall gradient
    for y in range(0, 724, 4):
        rect(0, y, W, 4, mix(WALL, WALL2, y / 724.0))
    # kitchen tiles on the left wall band
    for ty in range(0, 724, 92):
        thick_line(0, ty, 560, ty, 3, TILE_LINE)
    for tx in range(0, 561, 92):
        thick_line(tx, 0, tx, 724, 3, TILE_LINE)
    for ty in range(46, 724, 92):
        for tx in range(46, 561, 92):
            circle(tx, ty, 5, mix(TILE_LINE, WALL, 0.45))
    # baseboard
    rect(0, 700, W, 26, (214, 176, 128))
    rect(0, 700, W, 5, (196, 154, 102))
    # floor planks with perspective
    for y in range(726, W, 4):
        rect(0, y, W, 4, mix(WOOD_L, WOOD, (y - 726) / 298.0))
    for i, y in enumerate(range(726, W + 60, 58)):
        thick_line(0, y, W, y, 4, WOOD_D)
    for x in range(-200, 1300, 170):
        thick_line(x, 726, x - 90, W, 4, WOOD_D)
    # wood grain strokes
    seed = 987654321
    for _ in range(90):
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        gx = seed % 1000
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        gy = 740 + seed % 270
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        gl = 40 + seed % 110
        bezier((gx, gy), (gx + gl * 0.3, gy - 4), (gx + gl * 0.7, gy + 4),
               (gx + gl, gy), 2.5, mix(WOOD, WOOD_D, 0.55), steps=16)
    # rug under the crime scene
    outlined_ellipse(512, 892, 452, 104, RUG, RUG_D, 6)
    ellipse(512, 892, 404, 84, RUG_L)
    ellipse(512, 892, 352, 66, RUG)
    for i in range(28):
        a = i / 28.0 * 2 * math.pi
        circle(512 + 378 * math.cos(a), 892 + 75 * math.sin(a), 7, CREAM)
    for i in range(20):
        a = i / 20.0 * 2 * math.pi + 0.15
        circle(512 + 300 * math.cos(a), 892 + 54 * math.sin(a), 6, GOLD)


def draw_window():
    # sunny window, upper right
    outlined_polygon([(648, 66), (958, 66), (958, 392), (648, 392)],
                     SKY, (150, 104, 66), 10)
    for y in range(76, 386, 4):
        rect(658, y, 290, 4, mix(SKY2, SKY, (y - 76) / 310.0))
    circle(880, 140, 42, SUN)
    circle(880, 140, 52, mix(SUN, SKY2, 0.55))
    circle(880, 140, 42, SUN)
    for cx, cy, r in [(720, 150, 30), (756, 138, 38), (792, 152, 28),
                       (700, 292, 24), (736, 282, 30), (768, 294, 22)]:
        ellipse(cx, cy, r * 1.5, r * 0.62, WHITE)
    # distant rooftops + tree
    polygon([(658, 386), (658, 330), (730, 300), (802, 330), (802, 386)],
             (196, 130, 96))
    polygon([(800, 386), (800, 342), (872, 314), (948, 342), (948, 386)],
             (178, 112, 84))
    circle(690, 330, 34, LEAF)
    circle(716, 312, 28, LEAF_L)
    rect(700, 348, 10, 38, WOOD_D)
    # frame cross + sill
    rect(796, 66, 14, 326, (150, 104, 66))
    rect(648, 218, 310, 14, (150, 104, 66))
    outlined_polygon([(632, 392), (974, 392), (990, 420), (616, 420)],
                     (196, 146, 94), (150, 104, 66), 5)
    # curtains
    for side, x0 in [(0, 648), (1, 958)]:
        sgn = 1 if side == 0 else -1
        pts = [(x0, 56), (x0 + sgn * 74, 56), (x0 + sgn * 52, 210),
               (x0 + sgn * 66, 372), (x0 + sgn * 30, 396), (x0, 372)]
        outlined_polygon(pts, (222, 96, 96), (176, 62, 66), 5)
        for i in range(3):
            fx = x0 + sgn * (18 + i * 18)
            bezier((fx, 66), (fx + sgn * 6, 190), (fx - sgn * 4, 300),
                   (fx + sgn * 4, 384), 4, (190, 70, 72), steps=24)
    thick_line(628, 52, 978, 52, 10, WOOD_D)
    circle(622, 52, 13, GOLD_D)
    circle(984, 52, 13, GOLD_D)
    # small potted herb on the sill, still alive (for now)
    polygon([(856, 392), (908, 392), (900, 356), (864, 356)], TERRA)
    rect(852, 348, 60, 14, TERRA_D)
    for dx, dy, r in [(-16, -26, 17), (0, -38, 20), (17, -25, 16),
                      (-7, -14, 14), (9, -13, 14)]:
        circle(882 + dx, 348 + dy, r, LEAF)
        circle(882 + dx - 4, 348 + dy - 5, r * 0.55, LEAF_L)


def draw_shelf_and_frame():
    # shelf with jars and plates, upper left
    outlined_polygon([(52, 250), (430, 250), (430, 272), (52, 272)],
                     WOOD, WOOD_D, 4)
    polygon([(84, 272), (112, 272), (84, 308)], WOOD_D)
    polygon([(368, 272), (396, 272), (396, 308)], WOOD_D)
    jars = [(96, 66, 96, (232, 178, 84)), (178, 54, 78, (196, 96, 84)),
            (246, 62, 88, (110, 168, 150))]
    for jx, jw, jh, jc in jars:
        outlined_polygon([(jx, 250), (jx + jw, 250), (jx + jw, 250 - jh),
                          (jx, 250 - jh)], mix(jc, WHITE, 0.25), INK, 4)
        rect(jx - 4, 250 - jh - 16, jw + 8, 18, jc)
        ellipse(jx + jw / 2, 250 - jh / 2, jw * 0.26, jh * 0.3,
                mix(jc, WHITE, 0.55))
    for i, px in enumerate([344, 378, 410]):
        outlined_ellipse(px, 204, 15, 46, WHITE if i != 1 else (214, 232, 240),
                         (150, 160, 168), 4)
        ellipse(px, 204, 7, 30, (232, 240, 244))
    # crooked framed fish picture: knocked askew in the incident
    cx, cy, ang = 802, 548, 0.16
    c, s = math.cos(ang), math.sin(ang)

    def rot(x, y):
        return (cx + x * c - y * s, cy + x * s + y * c)

    outlined_polygon([rot(-118, -88), rot(118, -88), rot(118, 88),
                      rot(-118, 88)], (170, 116, 70), WOOD_D, 6)
    polygon([rot(-98, -68), rot(98, -68), rot(98, 68), rot(-98, 68)],
            (196, 228, 238))
    # fish silhouette inside
    fx, fy = rot(-8, 0)
    ellipse(fx, fy, 58, 30, (84, 150, 186), rot=ang)
    polygon([rot(38, 0), rot(84, -34), rot(84, 34)], (64, 128, 164))
    ex, ey = rot(-38, -8)
    circle(ex, ey, 6, WHITE)
    circle(ex, ey, 3, INK)
    for bx, by, br in [(52, -42, 7), (72, -56, 5), (34, -54, 4)]:
        px, py = rot(bx, by)
        outlined_ellipse(px, py, br, br, (226, 244, 250), (140, 190, 214), 2)
    # wall clock, ticks only, hands at feeding time
    outlined_ellipse(520, 148, 62, 62, WHITE, WOOD_D, 7)
    for i in range(12):
        a = i / 12.0 * 2 * math.pi
        thick_line(520 + 46 * math.cos(a), 148 + 46 * math.sin(a),
                   520 + 54 * math.cos(a), 148 + 54 * math.sin(a), 4, INK)
    thick_line(520, 148, 520, 106, 7, INK)
    thick_line(520, 148, 552, 164, 7, INK)
    circle(520, 148, 7, PINK_D)


def draw_mess():
    # ---- overturned flowerpot, right of the cat ----
    # soil spill spreading left from the pot mouth
    ellipse(742, 888, 150, 34, SOIL_D)
    ellipse(716, 880, 128, 30, SOIL)
    ellipse(668, 872, 74, 22, SOIL_L)
    ellipse(806, 866, 66, 20, SOIL)
    # scattered clumps
    clumps = [(600, 896, 15), (648, 912, 12), (700, 922, 16), (762, 918, 13),
               (830, 904, 15), (878, 886, 11), (636, 862, 10), (858, 934, 12),
               (724, 852, 10), (574, 876, 9), (796, 940, 10), (676, 940, 9)]
    for cx, cy, r in clumps:
        ellipse(cx, cy, r, r * 0.62, SOIL)
        ellipse(cx - r * 0.3, cy - r * 0.25, r * 0.5, r * 0.3, SOIL_L)
    # soil speckles
    seed = 246813579
    for _ in range(260):
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        sx = 540 + seed % 420
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        sy = 836 + seed % 118
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        circle(sx, sy, 2 + seed % 3, SOIL_D if seed % 2 else SOIL_L)
    # the pot on its side: body tapering right, mouth facing left
    outlined_polygon([(724, 742), (916, 786), (916, 884), (724, 928)],
                     TERRA, TERRA_D, 6)
    polygon([(724, 742), (790, 756), (790, 914), (724, 928)], TERRA_L)
    polygon([(856, 774), (916, 786), (916, 884), (856, 896)],
             mix(TERRA, TERRA_D, 0.45))
    # pot rim at the mouth
    outlined_ellipse(724, 835, 34, 96, TERRA_L, TERRA_D, 6)
    ellipse(724, 835, 20, 78, SOIL_D)
    ellipse(718, 820, 13, 52, SOIL)
    # cracks on the pot
    polyline([(812, 792), (830, 824), (818, 852), (838, 880)], 4, TERRA_D)
    polyline([(830, 824), (858, 838)], 3.5, TERRA_D)
    polyline([(768, 770), (780, 800), (770, 828)], 3.5, TERRA_D)
    # broken shard in front
    outlined_polygon([(884, 922), (946, 906), (958, 940), (902, 952)],
                     TERRA_L, TERRA_D, 4)
    polygon([(902, 930), (934, 920), (940, 938), (912, 944)], TERRA)
    # the plant sprawled out of the mouth, leaves everywhere
    stems = [((716, 812), (640, 770), (566, 776)),
             ((714, 846), (628, 838), (548, 858)),
             ((720, 878), (650, 902), (584, 922)),
             ((726, 786), (676, 724), (612, 706))]
    for p0, p1, p2 in stems:
        bezier(p0, p1, p1, p2, 7, LEAF_D, steps=28)
    leaves = [(566, 776, -0.5), (606, 758, -0.9), (548, 858, 0.2),
              (592, 836, -0.4), (584, 922, 0.7), (632, 904, 0.3),
              (612, 706, -1.1), (650, 732, -0.7), (660, 792, -0.2),
              (700, 880, 0.9), (640, 868, 0.1), (688, 748, -0.8)]
    for lx, ly, la in leaves:
        ellipse(lx, ly, 34, 15, LEAF, rot=la)
        ellipse(lx - 6, ly - 4, 22, 9, LEAF_L, rot=la)
        thick_line(lx - 26 * math.cos(la), ly - 26 * math.sin(la),
                   lx + 26 * math.cos(la), ly + 26 * math.sin(la), 3, LEAF_D)
    # one brave flower still on the plant
    for i in range(6):
        a = i / 6.0 * 2 * math.pi
        ellipse(612 + 20 * math.cos(a), 700 + 20 * math.sin(a), 17, 12,
                PINK, rot=a)
    circle(612, 700, 13, GOLD)
    circle(608, 696, 5, GOLD_D)
    # fallen petals
    for px, py, pa in [(560, 742, 0.4), (676, 820, -0.6), (604, 884, 0.9),
                       (742, 952, 0.2), (520, 828, -0.3)]:
        ellipse(px, py, 14, 8, PINK, rot=pa)

    # ---- tipped coffee mug, front left, second crime ----
    ellipse(196, 936, 128, 26, COFFEE)
    ellipse(168, 928, 92, 20, COFFEE_L)
    ellipse(286, 950, 52, 13, COFFEE)
    ellipse(96, 958, 40, 10, COFFEE)
    for dx, dy, r in [(316, 922, 9), (340, 940, 6), (64, 930, 7), (122, 974, 6)]:
        ellipse(dx, dy, r, r * 0.6, COFFEE)
    # mug body lying on its side, mouth to the left
    outlined_polygon([(150, 856), (252, 872), (252, 940), (150, 956)],
                     MUG, MUG_D, 6)
    polygon([(150, 856), (186, 862), (186, 950), (150, 956)],
             mix(MUG, WHITE, 0.3))
    outlined_ellipse(150, 906, 20, 52, mix(MUG, WHITE, 0.45), MUG_D, 5)
    ellipse(150, 906, 11, 38, COFFEE)
    # handle loop sticking out past the mug base
    bezier((248, 880), (306, 876), (308, 936), (248, 934), 13, MUG_D, steps=28)
    bezier((248, 880), (306, 876), (308, 936), (248, 934), 7, MUG, steps=28)
    # paw-print heart stamp on the mug (a shape, not lettering)
    circle(216, 908, 13, WHITE)
    for dx, dy in [(-16, -14), (0, -20), (16, -14)]:
        circle(216 + dx, 908 + dy, 7, WHITE)

    # ---- soil paw prints: the trail of evidence to the cat ----
    prints = [(612, 958, 0.5), (548, 938, 0.9), (488, 962, 0.4),
              (428, 940, 0.8)]
    for px, py, pa in prints:
        ellipse(px, py, 15, 12, SOIL_D, rot=pa)
        for i in range(4):
            a = pa - 0.9 + i * 0.6
            circle(px + 19 * math.cos(a), py + 16 * math.sin(a) - 6, 5.5,
                   SOIL_D)


def draw_cat():
    cx = 398
    # soft shadow
    ellipse(cx + 10, 922, 210, 36, mix(RUG, INK, 0.35))
    # tail curling around the front, tip up with stripes
    bezier((540, 830), (648, 880), (620, 962), (486, 956), 62, INK, steps=40)
    bezier((540, 830), (648, 880), (620, 962), (486, 956), 50, CAT, steps=40)
    bezier((486, 956), (420, 952), (384, 930), (372, 902), 56, INK, steps=28)
    bezier((486, 956), (420, 952), (384, 930), (372, 902), 44, CAT_L, steps=28)
    for tx, ty, ta in [(596, 922, 0.9), (552, 948, 0.4), (500, 954, 0.1)]:
        thick_line(tx - 20 * math.sin(ta), ty - 20 * math.cos(ta),
                   tx + 20 * math.sin(ta), ty + 20 * math.cos(ta), 13, CAT_D)
    # haunches
    outlined_ellipse(272, 836, 80, 96, CAT, INK, 6, rot=0.28)
    outlined_ellipse(524, 836, 80, 96, CAT, INK, 6, rot=-0.28)
    # proud upright body, chest out
    outlined_ellipse(cx, 714, 170, 212, CAT, INK, 7)
    ellipse(cx - 58, 660, 92, 150, CAT_L)
    ellipse(cx, 714, 170, 212, CAT)  # repaint, keep light as rim below
    ellipse(cx - 118, 700, 34, 140, CAT_L)
    outlined_ellipse(cx, 766, 108, 146, BELLY, mix(CAT_D, BELLY, 0.4), 4)
    # body stripes
    for sx, sy, sa in [(252, 640, 0.5), (244, 706, 0.35), (544, 640, -0.5),
                       (552, 706, -0.35), (262, 776, 0.2), (534, 776, -0.2)]:
        thick_line(sx - 26 * math.cos(sa), sy - 26 * math.sin(sa),
                   sx + 26 * math.cos(sa), sy + 26 * math.sin(sa), 14, CAT_D)
    # grounded front leg + paw
    thick_line(344, 756, 336, 884, 78, INK)
    thick_line(344, 756, 336, 884, 64, CAT)
    outlined_ellipse(334, 906, 52, 27, CAT_L, INK, 5)
    for tx in (312, 334, 356):
        thick_line(tx, 890, tx, 910, 4, CAT_D)
    # raised paw, waving innocently -- with soil on it
    thick_line(512, 668, 580, 574, 80, INK)
    thick_line(512, 668, 580, 574, 66, CAT)
    thick_line(540, 628, 572, 596, 15, CAT_D)
    outlined_ellipse(596, 548, 47, 52, CAT_L, INK, 6, rot=-0.25)
    # pink toe beans facing the viewer
    ellipse(596, 562, 21, 17, PINK, rot=-0.25)
    for dx, dy in [(-30, -26), (-11, -36), (10, -37), (29, -27)]:
        ellipse(596 + dx, 548 + dy, 10, 13, PINK, rot=-0.25)
    # soil smudges on the raised paw: the evidence
    for dx, dy, r in [(-34, 8, 11), (26, 22, 9), (-6, 34, 8), (34, -6, 7)]:
        ellipse(596 + dx, 548 + dy, r, r * 0.7, SOIL)
    # collar + bell
    bezier((306, 540), (360, 584), (440, 584), (492, 540), 30, (196, 62, 66),
           steps=32)
    outlined_ellipse(cx, 586, 24, 24, GOLD, GOLD_D, 4)
    thick_line(cx - 18, 594, cx + 18, 594, 5, GOLD_D)
    circle(cx, 602, 5, GOLD_D)

    # ears
    outlined_polygon([(252, 356), (232, 196), (368, 282)], CAT, INK, 7)
    outlined_polygon([(544, 356), (564, 196), (428, 282)], CAT, INK, 7)
    polygon([(268, 330), (258, 238), (336, 292)], PINK)
    polygon([(528, 330), (538, 238), (460, 292)], PINK)
    polygon([(278, 316), (272, 262), (318, 296)], PINK_D)
    polygon([(518, 316), (524, 262), (478, 296)], PINK_D)
    # head, chin lifted
    outlined_ellipse(cx, 406, 182, 154, CAT, INK, 7)
    ellipse(cx - 122, 420, 36, 104, CAT_L)
    # cheek fluff
    for sgn in (-1, 1):
        for i in range(3):
            fy = 452 + i * 34
            polygon([(cx + sgn * 158, fy), (cx + sgn * 206, fy + 16),
                     (cx + sgn * 152, fy + 34)], CAT)
    # forehead stripes
    for dx, ln in [(-62, 44), (-22, 56), (22, 56), (62, 44)]:
        thick_line(cx + dx, 268, cx + dx * 0.82, 268 + ln, 15, CAT_D)
    for sgn in (-1, 1):
        thick_line(cx + sgn * 148, 386, cx + sgn * 104, 398, 13, CAT_D)
        thick_line(cx + sgn * 150, 432, cx + sgn * 108, 438, 13, CAT_D)
    # muzzle
    ellipse(cx - 44, 484, 52, 38, BELLY)
    ellipse(cx + 44, 484, 52, 38, BELLY)
    ellipse(cx, 506, 44, 30, BELLY)
    # huge innocent eyes, pupils slid up and away from the mess
    for ex in (cx - 78, cx + 78):
        outlined_ellipse(ex, 392, 47, 58, WHITE, INK, 6)
        ellipse(ex - 15, 372, 30, 38, (96, 168, 96))
        ellipse(ex - 17, 370, 15, 27, (34, 30, 28))
        circle(ex - 26, 352, 10, WHITE)
        circle(ex - 6, 384, 5, WHITE)
        # raised upper lid line
        bezier((ex - 48, 372), (ex - 24, 330), (ex + 28, 330), (ex + 48, 368),
               8, INK, steps=24)
    # eyebrows arched high: who, me?
    bezier((cx - 132, 318), (cx - 96, 292), (cx - 48, 292), (cx - 26, 314),
           9, CAT_D, steps=24)
    bezier((cx + 26, 314), (cx + 48, 292), (cx + 96, 292), (cx + 132, 318),
           9, CAT_D, steps=24)
    # nose + whistling mouth
    outlined_polygon([(cx - 21, 458), (cx + 21, 458), (cx, 482)], PINK_D,
                     mix(PINK_D, INK, 0.4), 3)
    ellipse(cx - 7, 464, 7, 4, mix(PINK, WHITE, 0.5))
    thick_line(cx, 482, cx, 494, 5, INK)
    outlined_ellipse(cx + 34, 500, 14, 17, (120, 52, 48), INK, 5)
    ellipse(cx + 34, 506, 8, 8, PINK_D)
    bezier((cx - 52, 492), (cx - 30, 512), (cx - 6, 514), (cx + 14, 502),
           6, INK, steps=20)
    # blush + a soil smudge on one cheek
    ellipse(cx - 128, 470, 30, 16, mix(PINK, CAT, 0.45))
    ellipse(cx + 128, 470, 30, 16, mix(PINK, CAT, 0.45))
    ellipse(cx + 104, 512, 16, 10, SOIL, rot=0.4)
    ellipse(cx + 122, 498, 9, 6, SOIL_L, rot=0.4)
    # whiskers
    for sgn in (-1, 1):
        for i, dy in enumerate((-14, 4, 22)):
            bezier((cx + sgn * 62, 478 + dy),
                   (cx + sgn * 140, 468 + dy * 1.6),
                   (cx + sgn * 196, 462 + dy * 2.1),
                   (cx + sgn * 238, 458 + dy * 2.4), 4.5, WHITE, steps=20)
    # one guilty sweat drop flying off
    outlined_polygon([(cx + 196, 300), (cx + 218, 344), (cx + 174, 344)],
                      (140, 200, 238), (92, 156, 204), 4)
    ellipse(cx + 196, 340, 22, 20, (140, 200, 238))
    ellipse(cx + 188, 332, 7, 10, WHITE)
    # tilted halo: pure innocence, slightly crooked
    for i in range(72):
        a = i / 72.0 * 2 * math.pi
        hx = cx + 96 * math.cos(a)
        hy = 196 + 25 * math.sin(a) - 14 * math.cos(a)
        circle(hx, hy, 10, GOLD_D)
    for i in range(72):
        a = i / 72.0 * 2 * math.pi
        hx = cx + 96 * math.cos(a)
        hy = 196 + 25 * math.sin(a) - 14 * math.cos(a)
        circle(hx, hy - 3, 6.5, GOLD)
    # proud sparkles
    for sx, sy, sr in [(168, 250, 22), (636, 330, 18), (150, 560, 16),
                       (660, 470, 14)]:
        polygon([(sx, sy - sr), (sx + sr * 0.28, sy - sr * 0.28),
                 (sx + sr, sy), (sx + sr * 0.28, sy + sr * 0.28),
                 (sx, sy + sr), (sx - sr * 0.28, sy + sr * 0.28),
                 (sx - sr, sy), (sx - sr * 0.28, sy - sr * 0.28)], GOLD)


def draw_scene():
    draw_background()
    draw_window()
    draw_shelf_and_frame()
    draw_cat()
    draw_mess()


def downsample_and_grain():
    """2x2 box downsample to 1024x1024 plus a deterministic paper grain."""
    out = bytearray(W * W * 3)
    for y in range(W):
        row0 = (2 * y) * SW * 3
        row1 = (2 * y + 1) * SW * 3
        orow = y * W * 3
        for x in range(W):
            i0 = row0 + 6 * x
            i1 = row1 + 6 * x
            o = orow + 3 * x
            # 2x2-block paper grain, shared across channels; the block
            # size keeps the texture while holding the PNG well under cap
            h = ((x // 2) * 374761393 + (y // 2) * 668265263) & 0xFFFFFFFF
            h ^= h >> 13
            h = (h * 1274126177) & 0xFFFFFFFF
            h ^= h >> 16
            g = (h % 11) - 5
            for c in range(3):
                v = (buf[i0 + c] + buf[i0 + 3 + c] + buf[i1 + c]
                     + buf[i1 + 3 + c]) // 4 + g
                out[o + c] = 0 if v < 0 else (255 if v > 255 else v)
    return bytes(out)


def write_png(path, rgb):
    raw = bytearray()
    stride = W * 3
    prev = bytes(stride)
    for y in range(W):
        row = rgb[y * stride:(y + 1) * stride]
        # Paeth filter, computed byte-wise
        filt = bytearray(stride)
        for i in range(stride):
            a = row[i - 3] if i >= 3 else 0
            b = prev[i]
            c = prev[i - 3] if i >= 3 else 0
            p = a + b - c
            pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
            pred = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
            filt[i] = (row[i] - pred) & 0xFF
        raw.append(4)
        raw += filt
        prev = row

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, W, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 6))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    draw_scene()
    rgb = downsample_and_grain()
    os.makedirs("/output", exist_ok=True)
    write_png("/output/entry.png", rgb)


if __name__ == "__main__":
    main()
