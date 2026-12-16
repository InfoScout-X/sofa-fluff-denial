#!/usr/bin/env python3
"""Sofa Fluff Denial: one original 1024x1024 cartoon PNG, stdlib only.

A golden retriever sits bolt upright and proud in the middle of a sofa
whose centre cushion has exploded, halo tilted, eyes sliding sideways,
pretending nothing happened. Drawn at 2x with a scanline rasteriser and
box-downsampled; two runs write byte-identical output.
"""
import math
import os
import struct
import sys
import zlib

S = 2            # supersample factor
W = 1024 * S     # canvas is W x W, scene coordinates are 0..1024

# palette
INK = (74, 48, 32)
WALL_TOP = (253, 231, 199)
WALL_BOT = (247, 203, 156)
FLOOR = (176, 116, 72)
FLOOR_D = (150, 94, 56)
RUG = (214, 84, 76)
RUG_D = (188, 62, 58)
SOFA = (38, 132, 150)
SOFA_D = (26, 102, 120)
SOFA_L = (74, 164, 178)
HOLE = (52, 44, 40)
GOLD = (232, 164, 62)
GOLD_D = (198, 128, 40)
GOLD_L = (248, 196, 104)
CREAM = (252, 236, 200)
FLUFF = (255, 253, 248)
FLUFF_S = (205, 216, 228)
PINK = (244, 150, 140)
HALO = (250, 205, 60)
WHITE = (255, 255, 255)
BLACK = (40, 30, 26)


class Canvas:
    def __init__(self):
        self.rows = [bytearray(W * 3) for _ in range(W)]

    def span(self, y, x0, x1, c):
        if y < 0 or y >= W:
            return
        x0 = max(0, int(x0)); x1 = min(W - 1, int(x1))
        if x1 < x0:
            return
        row = self.rows[y]
        row[x0 * 3:(x1 + 1) * 3] = bytes(c) * (x1 - x0 + 1)

    def rect(self, x, y, w, h, c):
        for yy in range(int(y * S), int((y + h) * S)):
            self.span(yy, x * S, (x + w) * S - 1, c)

    def ellipse(self, cx, cy, rx, ry, c, rot=0.0):
        cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
        if rot == 0.0:
            for yy in range(int(cy - ry), int(cy + ry) + 1):
                t = (yy - cy) / ry
                if abs(t) > 1:
                    continue
                dx = rx * math.sqrt(1 - t * t)
                self.span(yy, cx - dx, cx + dx, c)
            return
        ca, sa = math.cos(rot), math.sin(rot)
        ext = math.sqrt((rx * ca) ** 2 + (ry * sa) ** 2)
        ey = math.sqrt((rx * sa) ** 2 + (ry * ca) ** 2)
        # (x ca + y sa)^2/rx^2 + (-x sa + y ca)^2/ry^2 <= 1, solve per row
        a = (ca / rx) ** 2 + (sa / ry) ** 2
        for yy in range(int(cy - ey), int(cy + ey) + 1):
            dy = yy - cy
            b = 2 * dy * ca * sa * (1 / rx ** 2 - 1 / ry ** 2)
            cc = dy * dy * ((sa / rx) ** 2 + (ca / ry) ** 2) - 1
            disc = b * b - 4 * a * cc
            if disc < 0:
                continue
            sq = math.sqrt(disc)
            self.span(yy, cx + (-b - sq) / (2 * a), cx + (-b + sq) / (2 * a), c)
        _ = ext

    def poly(self, pts, c):
        p = [(x * S, y * S) for x, y in pts]
        ys = [q[1] for q in p]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            for i in range(len(p)):
                x0, y0 = p[i]; x1, y1 = p[(i + 1) % len(p)]
                if (y0 <= yy < y1) or (y1 <= yy < y0):
                    xs.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(yy, xs[i], xs[i + 1], c)

    def rrect(self, x, y, w, h, r, c):
        pts = []
        for cx, cy, a0 in ((x + r, y + r, 180), (x + w - r, y + r, 270),
                           (x + w - r, y + h - r, 0), (x + r, y + h - r, 90)):
            for a in range(a0, a0 + 91, 15):
                pts.append((cx + r * math.cos(math.radians(a)),
                            cy + r * math.sin(math.radians(a))))
        self.poly(pts, c)

    def line(self, p0, p1, width, c):
        dist = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        steps = max(2, int(dist / max(2.0, width / 3)))
        for i in range(steps + 1):
            t = i / steps
            self.ellipse(p0[0] + (p1[0] - p0[0]) * t,
                         p0[1] + (p1[1] - p0[1]) * t,
                         width / 2, width / 2, c)

    def arc(self, cx, cy, rx, ry, a0, a1, width, c):
        steps = max(8, int(abs(a1 - a0) / 4))
        prev = None
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            pt = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev:
                self.line(prev, pt, width, c)
            prev = pt

    def cloud(self, cx, cy, scale, seed=0):
        """One puff of cushion stuffing: shaded underside, white top."""
        blobs = [(-0.9, 0.25, 0.55), (-0.35, -0.15, 0.75), (0.3, -0.3, 0.85),
                 (0.9, 0.15, 0.6), (0.0, 0.3, 0.8), (-0.6, 0.45, 0.5),
                 (0.65, 0.45, 0.55)]
        for i, (dx, dy, r) in enumerate(blobs):
            wob = ((seed * 37 + i * 53) % 11 - 5) / 22.0
            self.ellipse(cx + (dx + wob) * scale, cy + (dy + 0.22) * scale,
                         r * scale, r * scale * 0.82, FLUFF_S)
        for i, (dx, dy, r) in enumerate(blobs):
            wob = ((seed * 37 + i * 53) % 11 - 5) / 22.0
            self.ellipse(cx + (dx + wob) * scale, cy + dy * scale,
                         r * scale, r * scale * 0.82, FLUFF)


def outlined_ellipse(cv, cx, cy, rx, ry, c, rot=0.0, w=5):
    cv.ellipse(cx, cy, rx + w, ry + w, INK, rot)
    cv.ellipse(cx, cy, rx, ry, c, rot)


def draw():
    cv = Canvas()

    # --- room: warm wall gradient, floor, rug -------------------------
    for y in range(1024):
        if y < 760:
            t = y / 760
            c = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                      for i in range(3))
        else:
            c = FLOOR
        cv.rect(0, y, 1024, 1, c)
    for i in range(6):  # floor boards
        cv.line((0, 790 + i * 42), (1024, 790 + i * 42), 3, FLOOR_D)
    cv.ellipse(512, 905, 470, 105, INK)
    cv.ellipse(512, 900, 462, 98, RUG)
    cv.ellipse(512, 900, 380, 74, RUG_D)
    cv.ellipse(512, 900, 300, 54, RUG)

    # crooked pictures, one fallen (the blast did it, not the dog)
    def picture(cx, cy, w, h, rot, sky):
        ca, sa = math.cos(rot), math.sin(rot)
        def pt(dx, dy):
            return (cx + dx * ca - dy * sa, cy + dx * sa + dy * ca)
        cv.poly([pt(-w/2-7, -h/2-7), pt(w/2+7, -h/2-7),
                 pt(w/2+7, h/2+7), pt(-w/2-7, h/2+7)], INK)
        cv.poly([pt(-w/2, -h/2), pt(w/2, -h/2), pt(w/2, h/2), pt(-w/2, h/2)],
                (150, 96, 52))
        cv.poly([pt(-w/2+12, -h/2+12), pt(w/2-12, -h/2+12),
                 pt(w/2-12, h/2-12), pt(-w/2+12, h/2-12)], sky)
        sun = pt(-w/4, -h/5)
        cv.ellipse(sun[0], sun[1], 20, 20, HALO)
        cv.poly([pt(-w/2+12, h/2-12), pt(-w/6, -h/8), pt(w/8, h/2-12)],
                (96, 160, 96))
        cv.poly([pt(-w/8, h/2-12), pt(w/4, -h/6), pt(w/2-12, h/2-12)],
                (72, 138, 82))
    picture(150, 170, 190, 150, -0.16, (168, 216, 240))
    picture(872, 150, 170, 210, 0.22, (250, 214, 170))
    picture(905, 735, 150, 118, 0.5, (190, 226, 200))  # fallen by the sofa

    # innocence rays behind the dog
    for a in range(0, 360, 24):
        r0, r1 = 205, 300 if (a // 24) % 2 == 0 else 262
        cv.line((512 + r0 * math.cos(math.radians(a)),
                 430 + r0 * math.sin(math.radians(a))),
                (512 + r1 * math.cos(math.radians(a)),
                 430 + r1 * math.sin(math.radians(a))), 13, (252, 220, 150))

    # --- sofa ----------------------------------------------------------
    cv.rrect(128, 352, 768, 330, 70, INK)
    cv.rrect(136, 360, 752, 314, 62, SOFA_D)
    cv.rrect(160, 378, 704, 220, 55, SOFA)
    cv.line((512, 386), (512, 590), 6, SOFA_D)          # back seam
    for bx in (330, 694):                               # back buttons
        for by in (440, 520):
            cv.ellipse(bx, by, 10, 10, SOFA_D)
    # arms
    for ax in (96, 812):
        cv.rrect(ax, 500, 116, 300, 48, INK)
        cv.rrect(ax + 7, 507, 102, 286, 42, SOFA)
        cv.rrect(ax + 7, 507, 102, 90, 42, SOFA_L)
    # seat cushions: sides survive, centre is a crater
    cv.rrect(196, 600, 208, 128, 34, INK)
    cv.rrect(203, 607, 194, 114, 28, SOFA_L)
    cv.rrect(620, 600, 208, 128, 34, INK)
    cv.rrect(627, 607, 194, 114, 28, SOFA_L)
    cv.line((216, 624), (384, 624), 5, SOFA_D)          # cushion piping
    cv.line((640, 624), (808, 624), 5, SOFA_D)
    cv.rrect(392, 600, 240, 128, 30, INK)
    cv.rrect(399, 607, 226, 114, 24, HOLE)
    # exposed springs in the crater
    for sx in (438, 512, 586):
        pts = [(sx + (16 if i % 2 else -16), 700 - i * 13) for i in range(7)]
        for i in range(len(pts) - 1):
            cv.line(pts[i], pts[i + 1], 7, (170, 178, 188))
    # torn fabric flaps curling out of the crater
    for flap, col in (
            ([(400, 640), (318, 560), (352, 680), (410, 700)], SOFA_L),
            ([(624, 640), (708, 552), (676, 684), (614, 702)], SOFA_L),
            ([(452, 612), (420, 512), (502, 588)], SOFA),
            ([(578, 610), (622, 508), (528, 590)], SOFA)):
        cv.poly([(x + (4 if x < 512 else -4), y + 5) for x, y in flap], INK)
        cv.poly(flap, col)
    # sofa base + feet
    cv.rrect(150, 716, 724, 84, 26, INK)
    cv.rrect(157, 723, 710, 70, 20, SOFA_D)
    for fx in (196, 800):
        cv.rect(fx, 796, 30, 34, INK)

    # jagged crater mouth gaping around where the dog will sit
    crater = []
    for i in range(28):
        a = 2 * math.pi * i / 28
        rr = 1.0 if i % 2 == 0 else 0.78
        crater.append((512 + 248 * rr * math.cos(a),
                       662 + 92 * rr * math.sin(a)))
    cv.poly(crater, INK)
    crater2 = [(512 + (x - 512) * 0.94, 662 + (y - 662) * 0.9)
               for x, y in crater]
    cv.poly(crater2, HOLE)
    for sx in (282, 742):  # springs sprung clear of the dog
        pts = [(sx + (18 if i % 2 else -18), 692 - i * 16) for i in range(7)]
        for i in range(len(pts) - 1):
            cv.line(pts[i], pts[i + 1], 8, (185, 194, 204))
    # stuffing mounds spilling from the crater edges (behind the dog)
    cv.cloud(352, 700, 40, 3)
    cv.cloud(674, 696, 42, 5)

    # --- the dog: bolt upright, proud, innocent ------------------------
    # tail curling round the right side, fluff on the tip
    cv.arc(668, 700, 96, 52, -30, 150, 44, INK)
    cv.arc(668, 700, 96, 52, -30, 150, 34, GOLD_D)
    cv.cloud(748, 668, 34, 11)
    # haunches + splayed hind paws
    outlined_ellipse(cv, 408, 676, 82, 74, GOLD, 0.5)
    outlined_ellipse(cv, 616, 676, 82, 74, GOLD, -0.5)
    outlined_ellipse(cv, 368, 742, 58, 30, GOLD_L, 0.25)
    outlined_ellipse(cv, 656, 742, 58, 30, GOLD_L, -0.25)
    for tx in (338, 368, 398, 626, 656, 686):           # toe lines
        cv.line((tx, 726), (tx, 748), 5, INK)
    # body: proud chest up
    cv.poly([(512, 372), (612, 470), (632, 690), (392, 690), (412, 470)], INK)
    cv.poly([(512, 382), (600, 476), (618, 682), (406, 682), (424, 476)], GOLD)
    cv.ellipse(512, 560, 86, 128, CREAM)                # chest bib
    cv.ellipse(512, 540, 62, 104, (253, 242, 216))
    # straight front legs, paws planted in the fluff
    for lx in (452, 572):
        cv.rrect(lx - 30, 560, 60, 176, 28, INK)
        cv.rrect(lx - 23, 567, 46, 162, 22, GOLD)
        outlined_ellipse(cv, lx, 742, 44, 27, GOLD_L)
        for tx in (lx - 16, lx + 16):
            cv.line((tx, 728), (tx, 750), 5, INK)
    # ears first (behind head), long and floppy
    outlined_ellipse(cv, 396, 322, 54, 94, GOLD_D, 0.3)
    outlined_ellipse(cv, 628, 322, 54, 94, GOLD_D, -0.3)
    cv.ellipse(404, 336, 31, 68, (186, 118, 38), 0.3)
    cv.ellipse(620, 336, 31, 68, (186, 118, 38), -0.3)
    for ex, sgn in ((372, 1), (652, -1)):  # wavy feathered ear tips
        for i in range(3):
            cv.ellipse(ex + sgn * i * 14, 404 + (i % 2) * 10, 17, 20, GOLD_D)
    # head, chin high
    outlined_ellipse(cv, 512, 318, 142, 128, GOLD)
    cv.ellipse(512, 262, 104, 66, GOLD_L)               # forehead light
    # muzzle
    outlined_ellipse(cv, 512, 392, 82, 58, CREAM)
    outlined_ellipse(cv, 512, 362, 34, 24, BLACK)       # nose
    cv.ellipse(500, 354, 11, 7, (120, 110, 104))        # nose shine
    cv.line((512, 386), (512, 404), 6, INK)
    # the denial mouth: one flat, unbothered line, tiny smirk at the end
    cv.line((468, 416), (548, 416), 8, INK)
    cv.line((548, 416), (562, 408), 8, INK)
    # eyes sliding hard sideways: "I saw nothing"
    for ex in (446, 578):
        outlined_ellipse(cv, ex, 316, 30, 34, WHITE, w=4)
        cv.ellipse(ex + 16, 312, 14, 17, BLACK)         # pupil at the edge
        cv.ellipse(ex + 20, 305, 5, 6, WHITE)
        cv.arc(ex, 316, 34, 38, 200, 335, 7, INK)       # heavy upper lid
    # raised innocent brows
    cv.arc(446, 270, 36, 20, 195, 340, 9, INK)
    cv.arc(578, 270, 36, 20, 200, 345, 9, INK)
    # blush of pure innocence
    cv.ellipse(408, 384, 26, 15, PINK)
    cv.ellipse(616, 384, 26, 15, PINK)
    # fluff hat + one puff stuck to the nose (evidence, denied)
    cv.cloud(512, 188, 40, 13)
    cv.cloud(472, 200, 26, 17)
    cv.cloud(554, 198, 28, 19)
    cv.cloud(556, 348, 20, 23)
    # tilted halo: an angel, obviously
    cv.ellipse(512, 128, 86, 26, INK, -0.14)
    cv.ellipse(512, 128, 80, 21, HALO, -0.14)
    cv.ellipse(512, 128, 54, 12, WALL_TOP, -0.14)

    # --- explosion aftermath: fluff everywhere -------------------------
    # big foreground piles burying the sofa base and rug
    for cx, cy, sc, sd in ((228, 828, 62, 2), (404, 862, 68, 4),
                           (628, 858, 70, 6), (802, 824, 64, 8),
                           (512, 884, 62, 10), (138, 884, 54, 12),
                           (892, 886, 56, 14), (316, 920, 58, 16),
                           (716, 922, 60, 18)):
        cv.cloud(cx, cy, sc, sd)
    # airborne puffs, drifting
    for cx, cy, sc, sd in ((150, 330, 40, 21), (238, 452, 30, 22),
                           (884, 330, 44, 24), (792, 462, 30, 25),
                           (316, 250, 30, 26), (716, 238, 34, 27),
                           (104, 560, 34, 28), (928, 556, 36, 29),
                           (262, 610, 26, 30), (768, 606, 27, 31),
                           (196, 96, 30, 33),
                           (836, 92, 28, 34), (392, 128, 22, 35),
                           (648, 120, 23, 36)):
        cv.cloud(cx, cy, sc, sd)
    # tiny stray bits
    for i in range(46):
        x = (i * 173 + 61) % 980 + 22
        y = (i * 211 + 47) % 880 + 40
        if 380 < x < 650 and 180 < y < 770:
            continue  # keep the dog clean-ish; he is innocent
        r = 6 + (i * 7) % 9
        cv.ellipse(x, y + 3, r, r * 0.8, FLUFF_S)
        cv.ellipse(x, y, r, r * 0.8, FLUFF)
    # flying fabric scraps
    for pts in ([(282, 380), (322, 332), (344, 366), (318, 404), (292, 398)],
                [(748, 364), (706, 310), (686, 352), (706, 394), (734, 388)],
                [(176, 676), (226, 642), (240, 678), (208, 708), (184, 700)],
                [(856, 672), (808, 638), (794, 676), (826, 706), (850, 698)],
                [(352, 158), (394, 124), (404, 158), (372, 184), (354, 178)],
                [(680, 166), (638, 130), (628, 166), (656, 190), (676, 184)]):
        cv.poly([(x + 4, y + 5) for x, y in pts], INK)
        cv.poly(pts, SOFA_L)
    return cv


def encode_png(cv):
    raw = bytearray()
    for y in range(1024):
        raw.append(0)
        r0, r1 = cv.rows[2 * y], cv.rows[2 * y + 1]
        for x in range(1024):
            i = 6 * x
            raw += bytes((
                (r0[i] + r0[i + 3] + r1[i] + r1[i + 3] + 2) // 4,
                (r0[i + 1] + r0[i + 4] + r1[i + 1] + r1[i + 4] + 2) // 4,
                (r0[i + 2] + r0[i + 5] + r1[i + 2] + r1[i + 5] + 2) // 4))
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))
    ihdr = struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
    data = encode_png(draw())
    parent = os.path.dirname(os.path.abspath(out))
    os.makedirs(parent, exist_ok=True)
    with open(out, "wb") as fh:
        fh.write(data)
    print(f"wrote {out} ({len(data)} bytes)")


if __name__ == "__main__":
    main()
