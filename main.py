#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M.

A deterministic, stdlib-only procedural illustration: inside a glowing
fridge at 3 a.m., the leftovers are playing poker. The pizza slice is the
smug boss, the milk carton is losing, the cake slice is sweating (someone
already took a bite), and the pickle in front is holding four aces.

Writes a 1024x1024 PNG to /output/entry.png (ENTRY_OUT overrides for tests).
Rendered at 2x and box-downsampled for anti-aliasing.
"""
import math
import os
import struct
import zlib

S = 2                 # supersample factor
W = H = 1024
CW = W * S

# palette
INK = (38, 34, 52)
BG_TOP = (10, 13, 34)
BG_BOT = (26, 32, 64)
STEEL = (58, 92, 104)
STEEL_D = (34, 58, 70)
CAV_TOP = (238, 250, 240)
CAV_BOT = (178, 222, 214)
SHELF = (150, 205, 200)
CREAM = (255, 248, 225)
CHEESE = (255, 196, 64)
CHEESE_D = (232, 154, 40)
CRUST = (214, 138, 66)
PEP = (198, 52, 52)
FELT = (24, 128, 84)
FELT_D = (16, 96, 62)
MILK_BLUE = (64, 140, 220)
PINK = (255, 150, 178)
PINK_D = (232, 100, 140)
PICKLE = (96, 176, 72)
PICKLE_D = (62, 132, 48)
RED = (214, 48, 48)
WHITE = (255, 255, 255)


class Canvas:
    def __init__(self):
        self.px = bytearray(CW * CW * 3)

    def _span(self, y, x0, x1, col, alpha=255):
        if y < 0 or y >= CW:
            return
        x0 = max(0, int(x0)); x1 = min(CW - 1, int(x1))
        if x1 < x0:
            return
        row = y * CW * 3
        r, g, b = col
        if alpha >= 255:
            seg = bytes((r, g, b)) * (x1 - x0 + 1)
            self.px[row + x0 * 3: row + (x1 + 1) * 3] = seg
        else:
            a = alpha / 255.0
            ia = 1.0 - a
            for x in range(x0, x1 + 1):
                i = row + x * 3
                self.px[i] = int(r * a + self.px[i] * ia)
                self.px[i + 1] = int(g * a + self.px[i + 1] * ia)
                self.px[i + 2] = int(b * a + self.px[i + 2] * ia)

    def rect(self, x, y, w, h, col, alpha=255):
        for yy in range(int(y * S), int((y + h) * S)):
            self._span(yy, x * S, (x + w) * S - 1, col, alpha)

    def vgrad(self, x, y, w, h, top, bot):
        for j in range(int(h * S)):
            t = j / max(1, h * S - 1)
            col = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
            self._span(int(y * S) + j, x * S, (x + w) * S - 1, col)

    def ellipse(self, cx, cy, rx, ry, col, alpha=255):
        for yy in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
            dy = (yy / S - cy) / ry
            if abs(dy) > 1:
                continue
            dx = rx * math.sqrt(1 - dy * dy)
            self._span(yy, (cx - dx) * S, (cx + dx) * S, col, alpha)

    def circle(self, cx, cy, r, col, alpha=255):
        self.ellipse(cx, cy, r, r, col, alpha)

    def ring(self, cx, cy, r, width, col, alpha=255):
        self.circle(cx, cy, r, col, alpha)

    def poly(self, pts, col, alpha=255):
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys) * S), int(max(ys) * S) + 1):
            y = yy / S
            xs = []
            n = len(pts)
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._span(yy, xs[i] * S, xs[i + 1] * S, col, alpha)

    def rrect(self, x, y, w, h, r, col, alpha=255):
        for yy in range(int(y * S), int((y + h) * S)):
            yv = yy / S
            inset = 0.0
            if yv < y + r:
                d = y + r - yv
                inset = r - math.sqrt(max(0.0, r * r - d * d))
            elif yv > y + h - r:
                d = yv - (y + h - r)
                inset = r - math.sqrt(max(0.0, r * r - d * d))
            self._span(yy, (x + inset) * S, (x + w - inset) * S, col, alpha)

    def line(self, x1, y1, x2, y2, width, col, alpha=255):
        dist = math.hypot(x2 - x1, y2 - y1)
        steps = max(2, int(dist / max(1.0, width * 0.35)))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2, col, alpha)

    def polyline(self, pts, width, col, alpha=255):
        for i in range(len(pts) - 1):
            self.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], width, col, alpha)

    def arc(self, cx, cy, r, a0, a1, width, col, alpha=255):
        steps = max(8, int(abs(a1 - a0) * r / 4))
        prev = None
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            p = (cx + r * math.cos(a), cy + r * math.sin(a))
            if prev:
                self.line(prev[0], prev[1], p[0], p[1], width, col, alpha)
            prev = p


FONT = {
    'A': ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    'C': ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    'D': ["11100", "10010", "10001", "10001", "10001", "10010", "11100"],
    'E': ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    'G': ["01110", "10001", "10000", "10111", "10001", "10001", "01111"],
    'H': ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    'I': ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    'K': ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    'L': ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    'M': ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    'N': ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    'O': ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    'P': ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    'R': ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    'S': ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    'T': ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    'Y': ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    'Z': ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    '2': ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    '3': ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    '4': ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    '7': ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    '9': ["01110", "10001", "10001", "01111", "00001", "00001", "01110"],
    '!': ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
    ' ': ["00000"] * 7,
}


def text(c, s, x, y, scale, col, align_center=False):
    w = len(s) * 6 * scale - scale
    if align_center:
        x -= w / 2
    for ch in s.upper():
        glyph = FONT.get(ch, FONT[' '])
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == '1':
                    c.rect(x + gx * scale, y + gy * scale, scale, scale, col)
        x += 6 * scale
    return w


def outline_ellipse(c, cx, cy, rx, ry, col, fill, lw=7):
    c.ellipse(cx, cy, rx, ry, INK)
    c.ellipse(cx, cy, rx - lw, ry - lw, fill)


def eye(c, cx, cy, r, look_x=0, look_y=0, lid=0.0):
    c.circle(cx, cy, r, INK)
    c.circle(cx, cy, r - 3, WHITE)
    c.circle(cx + look_x, cy + look_y, r * 0.45, INK)
    c.circle(cx + look_x + r * 0.18, cy + look_y - r * 0.2, r * 0.16, WHITE)
    if lid > 0:
        c.rect(cx - r, cy - r, 2 * r, 2 * r * lid, (0, 0, 0), alpha=0)


def card(c, cx, cy, ang, label, col=INK, w=54, h=76):
    ca, sa = math.cos(ang), math.sin(ang)
    pts = []
    for dx, dy in [(-w/2, -h/2), (w/2, -h/2), (w/2, h/2), (-w/2, h/2)]:
        pts.append((cx + dx * ca - dy * sa, cy + dx * sa + dy * ca))
    c.poly([(x + 3, y + 4) for x, y in pts], (0, 0, 0), alpha=70)
    c.poly(pts, INK)
    inner = []
    for dx, dy in [(-w/2+4, -h/2+4), (w/2-4, -h/2+4), (w/2-4, h/2-4), (-w/2+4, h/2-4)]:
        inner.append((cx + dx * ca - dy * sa, cy + dx * sa + dy * ca))
    c.poly(inner, WHITE)
    if label:
        text(c, label, cx, cy - 24, 4, col, align_center=True)
        c.circle(cx, cy + 18, 8, col)


def chips(c, cx, cy, col, n=4):
    for i in range(n):
        c.ellipse(cx, cy - i * 9, 26, 10, INK)
        c.ellipse(cx, cy - i * 9 - 2, 23, 8, col)
        c.ellipse(cx, cy - i * 9 - 2, 10, 4, WHITE)


def draw():
    c = Canvas()
    # ---- dark kitchen around the fridge
    c.vgrad(0, 0, W, H, BG_TOP, BG_BOT)
    for i in range(46):  # faint stars / dust in the dark
        x = (i * 197 + 61) % W
        y = (i * 131 + 37) % 300
        c.circle(x, y, 2.2, (180, 200, 255), alpha=90)
    c.rect(0, 952, W, 72, (14, 16, 38))
    c.ellipse(512, 972, 470, 42, (255, 240, 190), alpha=46)  # light spill

    # ---- fridge body + open door sliver on the right
    c.poly([(884, 92), (986, 168), (986, 884), (884, 956)], STEEL_D)
    c.poly([(896, 128), (966, 186), (966, 852), (896, 914)], (96, 140, 150))
    for i, yy in enumerate((300, 520, 730)):  # door shelves w/ bottles
        c.poly([(900, yy), (962, yy - 34), (962, yy - 22), (900, yy + 12)], STEEL_D)
        c.rrect(918, yy - 96, 30, 66, 9, (255, 120, 90) if i != 1 else (120, 220, 160))
        c.rect(927, yy - 112, 12, 20, INK)
    c.rrect(84, 30, 816, 964, 42, STEEL_D)
    c.rrect(96, 42, 792, 940, 36, STEEL)
    c.rrect(126, 72, 732, 880, 26, INK)
    # cavity
    for j in range(880 * S):
        t = j / (880 * S)
        col = tuple(int(CAV_TOP[i] + (CAV_BOT[i] - CAV_TOP[i]) * t) for i in range(3))
        c._span(72 * S + j, 134 * S, 850 * S, col)
    c.rrect(126, 72, 732, 26, 13, (255, 255, 255), alpha=120)

    # bulb glow
    for r, a in [(300, 18), (225, 26), (155, 36), (100, 52), (60, 80)]:
        c.circle(492, 140, r, (255, 244, 190), alpha=a)
    c.rrect(448, 84, 88, 26, 12, INK)
    c.circle(492, 128, 30, INK)
    c.circle(492, 128, 24, (255, 246, 200))
    c.circle(484, 120, 8, WHITE)
    for ang in (-0.9, -0.45, 0.45, 0.9):  # rays
        c.line(492 + 44 * math.sin(ang), 128 + 40 * math.cos(ang),
               492 + 86 * math.sin(ang), 128 + 80 * math.cos(ang), 7, (255, 226, 140), alpha=200)

    # clock: 3:00 sharp
    c.circle(206, 170, 56, INK)
    c.circle(206, 170, 48, CREAM)
    for k in range(12):
        a = k * math.pi / 6
        c.line(206 + 37 * math.sin(a), 170 - 37 * math.cos(a),
               206 + 44 * math.sin(a), 170 - 44 * math.cos(a), 5, INK)
    c.line(206, 170, 206, 138, 8, INK)          # minute hand up
    c.line(206, 170, 238, 170, 9, RED)          # hour hand at 3
    c.circle(206, 170, 8, INK)

    # sticky note
    c.poly([(706, 118), (824, 104), (832, 212), (714, 226)], (0, 0, 0), alpha=60)
    c.poly([(700, 112), (818, 98), (826, 206), (708, 220)], (255, 226, 92))
    text(c, "DO NOT", 764, 118, 4, (120, 70, 20), align_center=True)
    text(c, "EAT!!", 764, 154, 4, (120, 70, 20), align_center=True)
    c.line(712, 140, 816, 130, 6, RED)

    # ---- top shelf: sleepy supporting cast
    c.rect(140, 318, 704, 14, SHELF)
    c.rect(140, 318, 704, 5, WHITE)
    # egg carton, eggs peeking
    c.rrect(168, 272, 168, 48, 12, (196, 164, 120))
    c.rrect(168, 272, 168, 16, 8, (170, 138, 96))
    for i, ex in enumerate((202, 252, 302)):
        c.ellipse(ex, 262, 24, 30, INK)
        c.ellipse(ex, 262, 20, 26, (255, 244, 222))
        if i == 1:
            eye(c, ex - 8, 258, 6, 2, 0); eye(c, ex + 9, 258, 6, 2, 0)
        else:
            c.arc(ex, 260, 9, 0.15 * math.pi, 0.85 * math.pi, 4, INK)
    text(c, "Z", 348, 216, 5, (90, 120, 170))
    text(c, "Z", 376, 190, 4, (90, 120, 170))
    # jam jar asleep, pickle jar watching
    for jx, fill, lid in [(452, (220, 70, 90), (255, 210, 90)), (566, (140, 200, 110), (90, 160, 90))]:
        c.rrect(jx, 226, 78, 94, 16, INK)
        c.rrect(jx + 5, 231, 68, 84, 13, fill)
        c.rrect(jx - 3, 212, 84, 24, 9, lid)
        c.rect(jx + 12, 242, 12, 56, WHITE, alpha=110)
    c.arc(478, 272, 11, 0.1 * math.pi, 0.9 * math.pi, 5, INK)
    c.arc(512, 272, 11, 0.1 * math.pi, 0.9 * math.pi, 5, INK)
    eye(c, 592, 270, 9, -3, 2); eye(c, 620, 270, 9, -3, 2)
    # yogurt cup with sleep mask
    c.poly([(692, 244), (786, 244), (772, 320), (706, 320)], INK)
    c.poly([(698, 250), (780, 250), (768, 314), (710, 314)], (170, 200, 255))
    c.rrect(690, 232, 98, 20, 9, WHITE)
    c.rrect(704, 266, 70, 24, 12, (70, 70, 140))
    text(c, "Z", 800, 214, 5, (90, 120, 170))

    # shadows on the main shelf
    c.ellipse(492, 812, 392, 40, (60, 110, 105), alpha=120)

    # ================= PIZZA BOSS (back centre) =================
    # arms first (behind table later)
    c.line(430, 540, 352, 640, 22, CHEESE_D)
    c.line(560, 540, 640, 640, 22, CHEESE_D)
    # slice: crust arc top, point down
    c.poly([(368, 392), (624, 392), (496, 668)], INK)
    c.poly([(382, 400), (610, 400), (496, 646)], CHEESE)
    c.poly([(382, 400), (610, 400), (496, 646)], (255, 214, 110), alpha=0)
    # dripping cheese
    for dx, dl in [(430, 46), (496, 64), (562, 40)]:
        c.rrect(dx - 13, 400, 26, dl, 13, (255, 214, 110))
    # crust
    c.rrect(352, 336, 288, 74, 37, INK)
    c.rrect(360, 344, 272, 58, 29, CRUST)
    for gx in (404, 466, 528, 584):
        c.ellipse(gx, 368, 20, 10, (236, 168, 96))
    # pepperoni cheeks
    for px, py, pr in [(414, 512, 27), (578, 512, 27)]:
        c.circle(px, py, pr, INK)
        c.circle(px, py, pr - 5, PEP)
        c.circle(px - 8, py - 8, 6, (232, 110, 100))
    # sunglasses + smug grin
    c.rrect(408, 416, 176, 44, 20, INK)
    c.line(428, 424, 470, 452, 9, (140, 200, 240))
    c.line(512, 424, 554, 452, 9, (140, 200, 240))
    c.arc(496, 476, 36, 0.12 * math.pi, 0.78 * math.pi, 9, INK)
    c.rrect(470, 506, 24, 15, 5, WHITE)  # one gold-tooth grin
    c.rrect(470, 506, 24, 6, 3, (255, 210, 60))
    # gold chain with olive pendant
    for k in range(9):
        a = (0.3 + 0.4 * k / 8) * math.pi
        c.circle(496 + 70 * math.cos(a), 486 + 70 * math.sin(a), 7, (255, 210, 60))
    c.circle(496, 562, 17, INK); c.circle(496, 562, 13, (110, 160, 60))
    c.circle(496, 562, 6, RED)

    # ================= MILK CARTON (left, losing) =================
    c.line(330, 600, 402, 668, 20, MILK_BLUE)   # arm to table
    c.poly([(196, 500), (262, 440), (352, 500), (352, 762), (196, 762)], INK)
    c.poly([(206, 504), (262, 452), (342, 504), (342, 752), (206, 752)], WHITE)
    c.poly([(206, 504), (262, 452), (342, 504)], (210, 232, 255))
    c.rect(206, 618, 136, 134, MILK_BLUE)
    c.ellipse(246, 644, 40, 25, WHITE)
    text(c, "MILK", 246, 632, 4, MILK_BLUE, align_center=True)
    c.line(262, 452, 262, 504, 6, INK)
    # worried face: raised brows, side-eye, wavy mouth
    c.line(224, 540, 252, 530, 7, INK)
    c.line(296, 530, 324, 540, 7, INK)
    eye(c, 240, 566, 17, 6, 3)
    eye(c, 308, 566, 17, 6, 3)
    c.polyline([(252, 606), (266, 596), (280, 606), (294, 596)], 6, INK)
    c.circle(222, 592, 11, PINK, alpha=170)
    c.circle(330, 592, 11, PINK, alpha=170)
    # sweat drop
    c.poly([(356, 520), (372, 552), (340, 552)], (120, 200, 255))
    c.circle(356, 552, 16, (120, 200, 255))
    # (his cards are drawn after the table so they stay visible)

    # ================= CAKE SLICE (right, sweating) =================
    c.line(668, 612, 606, 676, 20, PINK_D)
    # wedge body
    c.poly([(646, 540), (812, 470), (812, 752), (646, 752)], INK)
    c.poly([(656, 548), (802, 484), (802, 742), (656, 742)], (255, 236, 200))
    c.poly([(656, 548), (802, 484), (802, 560), (656, 624)], PINK)       # frosting top
    c.rect(656, 646, 146, 22, PINK)                                       # layer
    for dx in (676, 724, 772):                                            # drips
        c.rrect(dx, 560, 20, 34, 10, PINK)
    # bite taken out of the top corner (small scallops)
    for bx, by, br in [(810, 472, 19), (786, 464, 15), (822, 494, 15)]:
        c.circle(bx, by, br, (206, 236, 229))
    c.arc(802, 486, 17, 0.6 * math.pi, 1.25 * math.pi, 5, INK)
    # cherry on top, tilted like a hat
    c.line(712, 500, 736, 452, 7, (90, 60, 40))
    c.circle(706, 512, 26, INK); c.circle(706, 512, 21, RED)
    c.circle(698, 504, 7, (255, 160, 160))
    # nervous face
    eye(c, 706, 600, 16, -6, -2)
    eye(c, 766, 592, 16, -6, -2)
    c.line(688, 572, 722, 580, 7, INK)
    c.line(750, 564, 782, 572, 7, INK)
    c.ellipse(736, 640, 13, 17, INK)          # little "o" mouth
    c.circle(676, 628, 11, PINK, alpha=200)
    for sx, sy in [(640, 540), (828, 580), (646, 640)]:  # sweat
        c.poly([(sx, sy - 18), (sx + 11, sy + 8), (sx - 11, sy + 8)], (120, 200, 255))
        c.circle(sx, sy + 8, 11, (120, 200, 255))
    # (her cards are drawn after the table so they stay visible)

    # ================= POKER TABLE (cheese wheel) =================
    c.ellipse(492, 734, 312, 104, INK)
    c.ellipse(492, 726, 312, 104, CHEESE_D)
    c.ellipse(492, 716, 294, 94, CHEESE)
    c.ellipse(492, 712, 262, 80, FELT_D)
    c.ellipse(492, 708, 250, 74, FELT)
    for hx, hy, hr in [(292, 752, 17), (692, 752, 14), (492, 792, 12)]:  # cheese holes
        c.ellipse(hx, hy, hr, hr * 0.55, CHEESE_D)
    # community cards face-up
    card(c, 458, 674, -0.14, "A", RED, 46, 64)
    card(c, 514, 666, 0.05, "K", INK, 46, 64)
    card(c, 570, 674, 0.16, "A", INK, 46, 64)
    # pot: a cheese wedge everyone is playing for
    c.poly([(566, 748), (646, 748), (606, 700)], INK)
    c.poly([(574, 742), (638, 742), (606, 708)], (255, 220, 110))
    c.circle(598, 730, 8, CHEESE_D); c.circle(618, 736, 6, CHEESE_D)
    chips(c, 292, 730, RED, 5)
    chips(c, 706, 730, MILK_BLUE, 4)
    chips(c, 486, 756, (255, 210, 60), 3)
    for px, py in [(420, 742), (548, 748), (452, 758)]:  # peas as chips
        c.circle(px, py, 11, INK); c.circle(px, py, 8, (110, 210, 90))
    # pizza's hands on the table edge
    c.circle(352, 646, 20, INK); c.circle(352, 646, 15, CHEESE)
    c.circle(640, 646, 20, INK); c.circle(640, 646, 15, CHEESE)
    # milk's losing hand + cake's nervous hand, held over the felt
    card(c, 330, 676, -0.3, "2", RED, 50, 70)
    card(c, 368, 668, 0.1, "7", INK, 50, 70)
    card(c, 622, 664, -0.12, "9", RED, 50, 70)
    card(c, 660, 672, 0.28, "4", INK, 50, 70)

    # ---- main shelf + crisper (behind the foreground players)
    c.rect(140, 826, 704, 14, SHELF)
    c.rect(140, 826, 704, 5, WHITE)
    c.rrect(150, 856, 320, 84, 16, (140, 200, 195), alpha=200)
    c.rrect(150, 856, 320, 84, 16, (255, 255, 255), alpha=60)
    for i, cx in enumerate((216, 286, 356)):  # carrots asleep in the crisper
        c.poly([(cx - 20, 884), (cx + 20, 884), (cx, 936)], (244, 140, 50))
        c.line(cx, 884, cx - 14, 860, 8, PICKLE_D)
        c.line(cx, 884, cx + 4, 856, 8, PICKLE_D)
        c.line(cx, 884, cx + 18, 862, 8, PICKLE_D)
        c.arc(cx, 900, 9, 0.15 * math.pi, 0.85 * math.pi, 4, INK)
    text(c, "Z", 424, 866, 4, (90, 120, 170))

    # ================= PICKLE (front, four aces) =================
    # body seen from behind, foreground bottom-left of centre
    c.ellipse(368, 864, 84, 96, INK)
    c.ellipse(368, 864, 74, 86, PICKLE)
    c.ellipse(338, 846, 24, 56, PICKLE_D, alpha=140)
    c.ellipse(398, 850, 14, 48, (170, 225, 130), alpha=160)
    for bx, by in [(336, 824), (404, 852), (352, 908), (412, 920), (322, 876)]:
        c.circle(bx, by, 7, (190, 230, 150))
    # dealer visor: strap + brim seen from behind
    c.rrect(298, 782, 140, 26, 13, INK)
    c.rrect(304, 786, 128, 18, 9, RED)
    c.ellipse(368, 812, 62, 16, INK)
    c.ellipse(368, 810, 62, 14, (240, 90, 90))
    # arms up holding the fan of aces toward the viewer
    c.line(296, 876, 248, 772, 24, PICKLE_D)
    c.line(440, 876, 488, 772, 24, PICKLE_D)
    for i, ang in enumerate((-0.42, -0.14, 0.14, 0.42)):
        cx = 368 + (i - 1.5) * 54
        card(c, cx, 722, ang, "A", RED if i % 2 else INK, 60, 84)
    c.circle(248, 772, 19, INK); c.circle(248, 772, 14, CREAM)
    c.circle(488, 772, 19, INK); c.circle(488, 772, 14, CREAM)

    # ketchup bottle front-right, cheering with a foam finger
    c.rrect(648, 796, 92, 148, 26, INK)
    c.rrect(656, 804, 76, 132, 20, RED)
    c.poly([(668, 804), (720, 804), (706, 760), (682, 760)], INK)
    c.poly([(674, 802), (714, 802), (703, 768), (685, 768)], (240, 80, 70))
    c.rrect(678, 736, 32, 30, 8, (255, 210, 90))
    c.rrect(664, 856, 60, 52, 10, CREAM)
    text(c, "HOT", 694, 872, 3, RED, align_center=True)
    eye(c, 682, 830, 10, -3, -3); eye(c, 708, 830, 10, -3, -3)
    c.arc(695, 834, 14, 0.1 * math.pi, 0.9 * math.pi, 5, INK)
    c.line(736, 868, 788, 812, 18, (240, 80, 70))
    c.poly([(788, 812), (788, 748), (806, 748), (806, 780), (824, 780), (824, 832), (788, 832)], INK)
    c.poly([(793, 812), (793, 754), (801, 754), (801, 785), (819, 785), (819, 827), (793, 827)], (255, 210, 90))

    # cool rim light on the cavity edges + soft vignette inside
    c.rect(134, 72, 10, 880, WHITE, alpha=90)
    c.rect(840, 72, 10, 880, (90, 140, 140), alpha=90)
    return c


def encode_png(c):
    # box downsample 2x
    raw = bytearray()
    px = c.px
    stride = CW * 3
    for y in range(H):
        raw.append(0)
        r0 = (2 * y) * stride
        r1 = r0 + stride
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            raw.append((px[i0] + px[i0 + 3] + px[i1] + px[i1 + 3]) // 4)
            raw.append((px[i0 + 1] + px[i0 + 4] + px[i1 + 1] + px[i1 + 4]) // 4)
            raw.append((px[i0 + 2] + px[i0 + 5] + px[i1 + 2] + px[i1 + 5]) // 4)
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", comp) + chunk(b"IEND", b""))


def main():
    out = os.environ.get("ENTRY_OUT", "/output/entry.png")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    data = encode_png(draw())
    with open(out, "wb") as f:
        f.write(data)
    print(f"wrote {out} ({len(data)} bytes)")


if __name__ == "__main__":
    main()
