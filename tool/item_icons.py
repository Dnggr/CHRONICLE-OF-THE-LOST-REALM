"""Draws the picture of every item, one 24x24 square each.

    python tool/item_icons.py            writes assets/images/items/*.png

Every shape is filled flat, then lit from the upper left and outlined, so
two things drawn by different hands (a ring, a halberd) sit in one pack.
Needs Pillow. The file name is the item's name in lower case with
everything that is not a letter or a digit turned into one underscore,
the same rule as Item.asset in lib/data/items.dart.
"""
import os
import re

from PIL import Image, ImageDraw

N = 24
OUT = os.path.join(os.path.dirname(__file__), '..', 'assets', 'images', 'items')
INK = (27, 21, 24, 255)

STEEL, DARK, GOLD, BRASS = '#b9c2cc', '#4b5361', '#d9a441', '#b98a3e'
WOOD, PALE, LEATHER, BONE = '#8a5a34', '#c39a63', '#7a4a2e', '#e4dcc4'
RED, GREEN, BLUE, GREY = '#a8323a', '#5f8f5a', '#4f76b5', '#8c8791'
PAPER, INKY, EMBER, LINEN = '#e8dcbc', '#5a4a44', '#e07b2e', '#d8cfb8'


def rgb(c):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))


def mix(c, d, t):
    return tuple(round(a + (b - a) * t) for a, b in zip(c, d))


class Icon:
    def __init__(self):
        self.im = Image.new('RGBA', (N, N))

    def part(self, color, draw, shade=True):
        """One solid piece, lit on its own so it reads as a thing."""
        m = Image.new('1', (N, N))
        draw(ImageDraw.Draw(m))
        p, q, c = m.load(), self.im.load(), rgb(color)

        def on(x, y):
            return 0 <= x < N and 0 <= y < N and p[x, y]
        for y in range(N):
            for x in range(N):
                if not on(x, y):
                    continue
                k = c
                if shade:
                    if not on(x - 1, y) or not on(x, y - 1):
                        k = mix(c, (255, 246, 220), 0.38)
                    elif not on(x + 1, y) or not on(x, y + 1):
                        k = mix(c, (30, 20, 45), 0.4)
                q[x, y] = k + (255,)
        return self

    def line(self, color, pts, w=1, shade=True):
        return self.part(color, lambda d: d.line(pts, 1, w), shade)

    def poly(self, color, pts, shade=True):
        return self.part(color, lambda d: d.polygon(pts, 1), shade)

    def oval(self, color, box, shade=True):
        return self.part(color, lambda d: d.ellipse(box, 1), shade)

    def ring(self, color, box, w=2):
        return self.part(color, lambda d: d.ellipse(box, 0, 1, w))

    def box(self, color, box, shade=True):
        return self.part(color, lambda d: d.rectangle(box, 1), shade)

    def dots(self, color, pts):
        q = self.im.load()
        for x, y in pts:
            q[x, y] = rgb(color) + (255,)
        return self

    def done(self):
        p = self.im.load()
        out = self.im.copy()
        q = out.load()
        for y in range(N):
            for x in range(N):
                if p[x, y][3]:
                    continue
                if any(0 <= x + a < N and 0 <= y + b < N and p[x + a, y + b][3]
                       for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    q[x, y] = INK
        return out


# ------------------------------------------------------------- weapons

def sword(blade=STEEL, hilt=BRASS, grip=LEATHER, w=2, long=True, notch=False,
          glow=None):
    i = Icon()
    tip = (20, 3) if long else (17, 6)
    i.line(blade, [(8, 15), tip], w)
    i.dots('#f4f6f8', [(x, 22 - x) for x in range(10, tip[0], 3)])
    if notch:
        i.dots('#1b1518', [(13, 11), (16, 8), (17, 7)])
    if glow:
        i.dots(glow, [(11, 13), (13, 10), (16, 8), (18, 5), (12, 11)])
    i.line(hilt, [(5, 13), (10, 18)], 2)
    i.line(grip, [(6, 17), (4, 19)], 2)
    i.box(hilt, (2, 19, 4, 21))
    return i


def falchion():
    i = Icon()
    i.poly(STEEL, [(8, 14), (15, 4), (21, 2), (20, 8), (11, 16)])
    i.dots('#1b1518', [(17, 10), (14, 12)])
    i.line(DARK, [(6, 13), (11, 18)], 2)
    i.line(LEATHER, [(7, 17), (4, 20)], 2)
    return i


def knife(blade=STEEL, hilt=LEATHER, guard=BRASS, wide=False):
    i = Icon()
    i.poly(blade, [(9, 13), (18, 4), (19, 5), (12, 15 + (1 if wide else 0))])
    i.line(guard, [(7, 12), (12, 17)], 2)
    i.line(hilt, [(8, 16), (4, 20)], 3)
    return i


def twin():
    i = Icon()
    for s in (1, -1):
        f = (lambda x: x) if s == 1 else (lambda x: 23 - x)
        i.line(STEEL, [(f(9), 13), (f(18), 4)], 2)
        i.line(BRASS, [(f(7), 12), (f(11), 16)], 1)
        i.line(LEATHER, [(f(8), 15), (f(4), 19)], 2)
    return i


def bow(wood=WOOD, trim=PALE, string=LINEN):
    i = Icon()
    i.part(wood, lambda d: d.arc((-4, 2, 18, 22), -78, 78, 1, 2))
    i.line(string, [(9, 2), (9, 21)], 1, False)
    i.box(trim, (16, 10, 18, 14))
    i.line(PALE, [(3, 12), (20, 12)], 1, False)
    i.poly(STEEL, [(20, 10), (23, 12), (20, 14)])
    i.poly(RED, [(2, 10), (5, 12), (2, 14)])
    return i


def pole(head, wood=WOOD):
    i = Icon()
    i.line(wood, [(3, 21), (17, 7)], 2)
    head(i)
    return i


def staff():
    i = pole(lambda i: i.ring(WOOD, (14, 2, 21, 9), 2))
    return i.line(LEATHER, [(8, 14), (10, 16)], 2)


def spear():
    return pole(lambda i: i.poly(STEEL, [(15, 6), (21, 2), (22, 3), (18, 9)])
                .line(RED, [(14, 7), (17, 10)], 2))


def billhook():
    return pole(lambda i: i.poly(
        STEEL, [(13, 9), (15, 3), (20, 2), (22, 6), (19, 5), (18, 11), (15, 12)]))


def axe(blade=STEEL, wood=WOOD, big=True, salt=False):
    i = pole(lambda i: None, wood)
    pts = [(12, 5), (17, 2), (22, 7), (20, 13), (16, 9)] if big else \
        [(13, 6), (18, 3), (21, 8), (17, 10)]
    i.poly(blade, pts)
    if salt:
        i.dots('#7f8a86', [(15, 5), (17, 6), (19, 9), (18, 4)])
    else:
        i.dots(BRASS, [(16, 6), (17, 7), (18, 8)])
    return i


def cudgel():
    i = Icon()
    i.line(WOOD, [(4, 20), (12, 12)], 3)
    i.line(WOOD, [(12, 12), (19, 5)], 5)
    i.line(DARK, [(13, 7), (17, 11)], 2)
    return i.dots(STEEL, [(17, 4), (20, 7), (19, 5)])


def wand():
    i = Icon()
    i.line(WOOD, [(5, 19), (15, 9)], 2)
    i.oval('#ffe9a0', (14, 4, 19, 9))
    return i.dots('#fff6d0', [(21, 3), (12, 4), (20, 11), (17, 1)])


# -------------------------------------------------------------- armour

def coat(cloth, trim=None, collar=None, sleeves=True):
    i = Icon()
    if sleeves:
        i.poly(cloth, [(6, 4), (1, 12), (4, 14), (8, 9)])
        i.poly(cloth, [(17, 4), (22, 12), (19, 14), (15, 9)])
    i.poly(cloth, [(6, 3), (17, 3), (18, 21), (5, 21)])
    i.poly(collar or trim or cloth, [(9, 2), (14, 2), (12, 7), (11, 7)])
    if trim:
        i.line(trim, [(11, 7), (11, 20)], 1, False)
    return i


def cloak(cloth=GREEN):
    i = Icon()
    i.poly(cloth, [(8, 3), (15, 3), (21, 20), (16, 22), (12, 20), (7, 22), (2, 20)])
    i.oval(cloth, (7, 1, 16, 9))
    i.oval('#2b2126', (9, 3, 14, 8), False)
    i.box(BRASS, (11, 9, 12, 10))
    i.line('#3f6340', [(9, 11), (7, 19)], 1, False)
    return i.line('#3f6340', [(14, 11), (16, 19)], 1, False)


def mail(ring='#7d8794', hem=None):
    i = coat('#a9b3be', collar=LEATHER)
    p = i.im.load()
    for y in range(4, 21):
        for x in range(2, 22):
            if p[x, y][3] and (x + 2 * (y % 2)) % 4 == 0 and p[x, y][:3] != rgb(LEATHER):
                i.dots(ring, [(x, y)])
    if hem:
        i.box(hem, (5, 19, 18, 20))
    return i


def pelt():
    i = Icon()
    i.poly(GREY, [(4, 6), (20, 6), (22, 14), (18, 17), (17, 22), (12, 18),
                  (7, 22), (6, 17), (1, 14)])
    i.poly(GREY, [(8, 8), (9, 2), (12, 4), (15, 2), (16, 8), (12, 12)])
    i.dots('#1b1518', [(10, 6), (14, 6), (12, 10)])
    return i.dots('#d9d4dc', [(5, 13), (7, 15), (17, 14), (19, 12), (12, 14)])


# ------------------------------------------------------------ off-hand

def shield():
    i = Icon()
    i.oval(PALE, (3, 2, 20, 21))
    for x in (8, 12, 16):
        i.line(WOOD, [(x, 4), (x, 19)], 1, False)
    i.ring(DARK, (3, 2, 20, 21), 2)
    return i.oval(STEEL, (9, 8, 14, 14))


def symbol():
    i = Icon()
    i.line(LEATHER, [(6, 1), (12, 7), (17, 1)], 1, False)
    i.oval(GOLD, (7, 8, 16, 17))
    for a, b in (((12, 5), (12, 20)), ((4, 12), (19, 12))):
        i.line(GOLD, [a, b], 2)
    return i.oval('#fff0bf', (10, 11, 13, 14))


def finger(metal=GOLD, stone=RED, seal=None):
    i = Icon()
    i.ring(metal, (5, 8, 18, 21), 3)
    if seal:
        i.box(metal, (7, 3, 16, 10))
        return i.dots(seal, [(9, 5), (11, 5), (13, 5), (10, 7), (12, 7), (11, 6),
                             (11, 8), (14, 6), (9, 7)])
    return i.poly(stone, [(9, 4), (14, 4), (16, 7), (12, 11), (7, 7)])


def book(cover='#5a3f7a', page=PAPER, mark=GOLD):
    i = Icon()
    i.poly(page, [(5, 5), (18, 3), (20, 18), (7, 21)])
    i.poly(cover, [(3, 4), (16, 2), (18, 17), (5, 20)])
    i.oval(mark, (8, 8, 13, 13))
    return i.dots(cover, [(10, 10), (11, 11)])


def token():
    i = Icon()
    i.poly(BONE, [(9, 3), (15, 3), (17, 19), (12, 22), (7, 19)])
    i.poly('#3b3136', [(8, 16), (16, 16), (17, 19), (12, 22), (7, 19)])
    i.dots(RED, [(12, 7), (11, 8), (13, 8), (10, 9), (14, 9), (12, 9), (12, 11),
                 (12, 13)])
    return i.line(LEATHER, [(12, 3), (8, 0)], 1, False)


def pendant(stone=EMBER):
    i = Icon()
    i.part(BRASS, lambda d: d.arc((4, -8, 19, 12), 10, 170, 1, 1), False)
    i.poly(DARK, [(12, 9), (18, 14), (12, 22), (6, 14)])
    i.poly(stone, [(12, 11), (16, 14), (12, 20), (8, 14)])
    return i.dots('#fff0bf', [(11, 14), (12, 13), (12, 15)])


def fang():
    i = Icon()
    i.poly(BONE, [(6, 3), (14, 2), (18, 8), (17, 21), (12, 12), (7, 9)])
    i.poly('#6d7a5c', [(5, 2), (14, 1), (16, 5), (7, 8)])
    return i.dots('#9aa87c', [(13, 10), (15, 14)])


def hinge():
    i = Icon()
    i.poly(GOLD, [(2, 7), (10, 5), (10, 18), (2, 16)])
    i.poly(GOLD, [(21, 7), (13, 5), (13, 18), (21, 16)])
    i.box(BRASS, (10, 2, 13, 21))
    return i.dots('#3b2a18', [(5, 9), (5, 14), (18, 9), (18, 14), (8, 11), (15, 11)])


# ------------------------------------------------------------ supplies

def pot():
    i = Icon()
    i.oval('#8f6a4a', (4, 7, 19, 21))
    i.box('#8f6a4a', (7, 5, 16, 9))
    i.oval('#7fc8a4', (7, 4, 16, 8))
    i.line(LINEN, [(5, 11), (18, 11)], 2)
    return i.dots('#d6f2e2', [(9, 5), (10, 5), (13, 6)])


def flask(glass, fill, cork=PALE, tag=None):
    i = Icon()
    i.box(glass, (10, 3, 13, 9))
    i.oval(glass, (4, 7, 19, 21))
    i.part(fill, lambda d: d.chord((6, 9, 17, 19), 0, 180, 1))
    i.box(cork, (10, 1, 13, 4))
    i.dots('#ffffff', [(8, 11), (7, 13), (8, 10)])
    if tag:
        i.box(tag, (9, 13, 14, 17))
    return i


def pouch():
    i = Icon()
    i.oval(LINEN, (4, 8, 19, 21))
    i.poly(LINEN, [(7, 3), (16, 3), (14, 9), (9, 9)])
    i.line(RED, [(8, 9), (15, 9)], 2)
    return i.dots('#ffffff', [(20, 5), (18, 2), (21, 9), (3, 6), (2, 11), (12, 14),
                              (10, 16), (14, 17)])


def smoke():
    i = Icon()
    i.oval(DARK, (4, 9, 18, 22))
    i.box(DARK, (8, 7, 14, 10))
    i.line(LINEN, [(12, 7), (15, 4), (18, 4)], 1, False)
    i.dots('#ffe9a0', [(19, 3), (20, 4), (19, 5), (21, 2)])
    return i.dots(EMBER, [(19, 4), (20, 2)])


# ----------------------------------------------------------- keepsakes

def page(marks=INKY, seal=None, fold=False, lines=5):
    i = Icon()
    i.poly(PAPER, [(5, 2), (18, 3), (19, 21), (4, 20)])
    for n in range(lines):
        i.line(marks, [(7, 6 + n * 3), (15 - (n * 5) % 4, 6 + n * 3)], 1, False)
    if fold:
        i.poly('#c9b98f', [(18, 3), (18, 8), (13, 3)])
    if seal:
        i.oval(seal, (12, 14, 18, 20))
    return i


def pages():
    i = Icon()
    for k in (4, 2, 0):
        i.poly(PAPER, [(3 + k, 5 - k), (15 + k, 5 - k), (15 + k, 21 - k), (3 + k, 21 - k)])
    for n in range(4):
        i.line(INKY, [(5, 9 + n * 3), (12, 9 + n * 3)], 1, False)
    return i


def letter(seal=RED):
    i = Icon()
    i.box(PAPER, (2, 6, 21, 18))
    i.line('#b7a67c', [(2, 6), (12, 13), (21, 6)], 1, False)
    return i.oval(seal, (9, 10, 14, 15))


def stone():
    i = Icon()
    i.poly(GREY, [(2, 14), (15, 5), (21, 9), (8, 19)])
    i.poly('#6a6470', [(8, 19), (21, 9), (21, 12), (8, 22)], False)
    return i.line('#c8c4cc', [(7, 13), (15, 8)], 1, False)


def stone_old():
    i = Icon()
    i.poly('#9a8f86', [(2, 13), (8, 12), (12, 11), (16, 7), (21, 9), (8, 19)])
    i.poly('#6b625c', [(8, 19), (21, 9), (21, 12), (8, 22)], False)
    return i.dots('#d6cdc2', [(6, 14), (10, 13), (14, 10)])


def scarf(c, knit=None):
    i = Icon()
    i.part(c, lambda d: d.arc((4, 2, 19, 14), 0, 360, 1, 4))
    i.poly(c, [(12, 11), (18, 11), (19, 22), (14, 22)])
    if knit:
        i.dots(knit, [(6, 6), (9, 11), (15, 12), (16, 15), (17, 18), (15, 20), (17, 5)])
    return i


def band():
    i = Icon()
    i.part('#efe9dc', lambda d: (d.rectangle((3, 7, 20, 17), 1),
                                 d.ellipse((3, 13, 20, 21), 1),
                                 d.ellipse((3, 3, 20, 11), 1)))
    i.oval('#8c8791', (5, 4, 18, 9), False)
    i.box(RED, (11, 11, 12, 18), False)
    i.box(RED, (8, 14, 15, 15), False)
    return i.line('#b7a67c', [(4, 11), (4, 17)], 1, False)


def waterskin():
    i = Icon()
    i.oval(LEATHER, (4, 7, 18, 22))
    i.poly(LEATHER, [(11, 9), (16, 2), (19, 4), (17, 11)])
    i.box(PALE, (16, 1, 19, 3))
    i.line(PALE, [(6, 12), (15, 19)], 1, False)
    return i.dots('#7fb4d8', [(3, 20), (3, 22)])


def leaf():
    i = Icon()
    i.poly('#b7c9c4', [(5, 18), (6, 8), (19, 3), (17, 14), (9, 19)])
    i.line('#6f8f8a', [(3, 21), (17, 5)], 1, False)
    return i.dots('#e9f4f1', [(9, 9), (12, 7), (14, 11)])


def picks():
    i = Icon()
    i.ring(BRASS, (3, 2, 9, 8), 1)
    for k, c in enumerate((STEEL, '#97a1ad', STEEL)):
        i.line(c, [(7, 7), (9 + k * 5, 21 - k * 5)], 1)
        i.dots(STEEL, [(10 + k * 5, 20 - k * 5)])
    return i


def quiver():
    i = Icon()
    for x in (9, 12, 15):
        i.line(PALE, [(x, 9), (x + 3, 2)], 1, False)
        i.line(RED if x == 12 else '#efe9dc', [(x + 2, 1), (x + 3, 4)], 2)
    i.poly(LEATHER, [(6, 8), (17, 10), (13, 22), (7, 21)])
    return i.line(BRASS, [(7, 11), (16, 13)], 1, False)


def tag(metal=BRASS):
    i = Icon()
    i.line(LEATHER, [(4, 2), (12, 9)], 1, False)
    i.poly(metal, [(8, 7), (18, 7), (20, 10), (20, 20), (6, 20), (6, 10)])
    i.dots('#1b1518', [(13, 9), (12, 9)])
    return i.line('#6f5226', [(9, 13), (17, 13)], 1, False).line(
        '#6f5226', [(9, 16), (14, 16)], 1, False)


def splinter():
    i = Icon()
    i.poly(WOOD, [(8, 2), (13, 1), (16, 14), (14, 22), (9, 16)])
    i.line(PALE, [(11, 3), (12, 18)], 1, False)
    return i.dots('#5f8f5a', [(9, 6), (8, 7), (10, 7), (14, 11), (15, 12)])


def nail():
    i = Icon()
    i.line('#6a6470', [(8, 8), (18, 20)], 2)
    i.poly('#8c8791', [(3, 7), (8, 2), (12, 5), (7, 11)])
    return i.dots('#b8623a', [(11, 11), (14, 15), (6, 6)])


def tools():
    i = Icon()
    i.box(WOOD, (2, 11, 21, 20))
    i.part(WOOD, lambda d: d.arc((6, 3, 17, 17), 180, 360, 1, 2))
    i.line(STEEL, [(5, 10), (5, 5)], 2).line(STEEL, [(18, 10), (18, 6)], 2)
    return i.box(BRASS, (10, 14, 13, 16))


def spoon():
    i = Icon()
    i.line('#c9a877', [(8, 11), (18, 21)], 2)
    i.oval('#d9bd8e', (3, 2, 11, 12))
    return i.oval('#a78454', (5, 4, 9, 10), False)


def felt():
    i = Icon()
    i.poly(RED, [(4, 5), (8, 3), (12, 6), (16, 3), (20, 6), (19, 19), (15, 21),
                 (11, 18), (6, 21), (3, 18)])
    return i.dots('#d98a86', [(7, 8), (11, 11), (15, 9), (9, 15), (16, 15)])


def wool():
    i = Icon()
    i.line(RED, [(4, 3), (9, 8), (12, 12), (15, 16), (20, 21)], 2)
    for x, y in ((6, 5), (11, 10), (16, 16)):
        i.oval(RED, (x - 1, y - 1, x + 3, y + 3))
    return i.line('#d98a86', [(3, 6), (6, 9)], 1, False)


def vineyard():
    i = Icon()
    i.poly(PAPER, [(3, 3), (20, 2), (18, 7), (20, 12), (17, 16), (19, 21), (3, 20)])
    i.poly(RED, [(6, 8), (9, 5), (12, 8)], False)
    i.box(PALE, (7, 8, 11, 12), False)
    for y in (14, 17):
        i.line(GREEN, [(6, y), (16, y)], 1, False)
    return i.dots(INKY, [(14, 11), (15, 11), (15, 10)])


def ledger():
    return book('#6b2f33', PAPER, BRASS)


def countersign():
    i = Icon()
    i.line(RED, [(12, 9), (7, 1)], 1, False).line(RED, [(12, 9), (17, 1)], 1, False)
    i.oval('#8f2b33', (5, 8, 18, 21))
    return i.dots('#d98a86', [(11, 11), (12, 11), (9, 14), (14, 14), (11, 17),
                              (12, 17), (11, 14), (12, 14)])


def coal():
    i = Icon()
    i.oval(DARK, (3, 9, 20, 22))
    i.oval(EMBER, (6, 8, 17, 14))
    i.dots('#ffe9a0', [(10, 10), (12, 9), (14, 11)])
    return i.dots('#e07b2e', [(11, 5), (13, 3), (9, 3)])


def romance():
    i = book('#b04a6a', PAPER, '#f0c7cf')
    return i.dots('#b04a6a', [(9, 9), (12, 9)])


def articles():
    i = page(seal=GOLD, lines=4)
    return i.line('#4f76b5', [(7, 18), (10, 16), (11, 19)], 1, False)


def last_page():
    i = page('#7a5a2a', lines=3)
    i.line(GOLD, [(5, 2), (18, 3)], 1, False)
    return i.dots(GOLD, [(9, 17), (11, 15), (13, 17), (10, 18), (11, 18), (12, 18),
                         (9, 16), (13, 16)])


def clause():
    i = page(seal='#6b3a5a', fold=True, lines=3)
    return i


def poster():
    i = page(lines=0)
    i.oval('#b7a67c', (8, 5, 14, 12), False)
    i.dots(INKY, [(10, 8), (12, 8), (11, 10)])
    i.line(RED, [(7, 14), (15, 14)], 1, False)
    return i.line(INKY, [(8, 17), (14, 17)], 1, False)


def forged():
    i = Icon()
    i.poly(PAPER, [(2, 7), (18, 3), (21, 16), (6, 21)])
    i.line(INKY, [(5, 10), (15, 7)], 1, False).line(INKY, [(6, 13), (17, 10)], 1, False)
    return i.line(INKY, [(7, 17), (13, 15)], 1, False)


ITEMS = {
    'Iron Sword': sword(grip=WOOD, hilt=DARK),
    'Twin Daggers': twin(),
    'Hunting Bow': bow(),
    "Traveler's Staff": staff(),
    'Wooden Wand': wand(),
    'Notched Longsword': sword('#a3abb4', DARK, notch=True),
    'Travel-worn Spear': spear(),
    "Cutpurse's Knife": knife(guard=DARK),
    'Levy Billhook': billhook(),
    'Iron-Shod Cudgel': cudgel(),
    'Fine Steel Dagger': knife('#d5dde5', '#3b3148', GOLD, True),
    'Heirloom Longbow': bow('#6b3a2a', GOLD, '#fff0bf'),
    'Dwarven War-Axe': axe('#c5ced8', '#5a3a28'),
    'Steel Longsword': sword('#d5dde5', BRASS, RED),
    'Notched Falchion': falchion(),
    "Raider's Sea-Axe": axe('#aebfc0', '#a89878', False, True),
    'Legion Black Blade': sword('#4a4656', '#2e2a36', '#6a4a8a', glow='#7a4a9a'),
    "Reckoner's Ledger-Knife": knife('#c5ced8', '#5b2f33', '#8f2b33', True),
    'Scale-Edge of Skell Ridge': sword('#c4553a', GOLD, '#3b2126', 3, glow='#ffd27a'),
    "Traveler's Cloak": cloak(),
    'Boiled Leather Armor': coat(LEATHER, PALE),
    'Padded Jack': coat('#b7a888', '#8a7a5c'),
    'Wolf-Pelt Mantle': pelt(),
    "Guard's Mail Shirt": mail(hem=RED),
    'Riveted Mail Shirt': mail('#5f6975', BRASS),
    "Deserter's Brigandine": coat('#55607a', BRASS, '#a9b3be'),
    "The Carriers' Coat": coat('#8f2b33', GOLD, '#efe2c0'),
    'Wooden Shield': shield(),
    'Holy Symbol': symbol(),
    'Family Heirloom Ring': finger(),
    "Apprentice's Spellbook": book(),
    'Signet Ring of House Aldric': finger(seal=RED),
    'Ashbound Clan Token': token(),
    'Cold Iron Ring (sealed)': finger('#6f7a88', '#a9d4ea'),
    'Sealed Ember Pendant': pendant(),
    'Blight-Hound Fang': fang(),
    'The Temple Hinge': hinge(),
    'Pot of Comfrey Salve': pot(),
    'Flask of Lamp Oil': flask('#c9b06a', '#e0a83a'),
    'Pouch of Quicklime': pouch(),
    'Pitch Smoke-Pot': smoke(),
    'Bitterroot Draught': flask('#9ab8a0', '#5a7a3a', RED),
    "Orin's Hemmed White Band": band(),
    'Worn Waterskin': waterskin(),
    'Pressed Silverleaf': leaf(),
    'Lockpicks': picks(),
    'Quiver of Arrows': quiver(),
    'Token of a Borrowed Name': tag(),
    "Traveler's Whetstone": stone(),
    "Hendrik's Old Whetstone": stone_old(),
    "Mira's Bark Splinter": splinter(),
    "Corenna's Twelfth Clause": clause(),
    "Hendrik's Iron Nail": nail(),
    "Hendrik's Worn Toolkit": tools(),
    "Tibb's Horn Spoon": spoon(),
    'Strip of Bell-Felt': felt(),
    "Ilse's Grey Scarf": scarf('#a5a1a8', '#d9d4dc'),
    "Letter from a Glover's Apprentice": letter('#7a4a2e'),
    "Quill's List of Things to Look For": page(lines=5, fold=True),
    "Wren's Twist of Wool": wool(),
    'Half a Drawing of a Vineyard': vineyard(),
    "The King's Last Page": last_page(),
    'A Notice With Your Own Description': poster(),
    'A Forged Note, for Practice': forged(),
    "Halla Wend's Receipt": page(lines=3, seal='#8f2b33'),
    "Your Page, in Halla Wend's Hand": page('#8f2b33'),
    "A Sealed Page in Halla Wend's Hand": letter('#8f2b33'),
    "An Opened Page in Halla Wend's Hand": page('#8f2b33', '#8f2b33', True, 4),
    "Forty Pages in Halla Wend's Hand": pages(),
    "Halla Wend's Ledger": ledger(),
    "The Reckoner's List of the East": page('#4f76b5', '#8f2b33', False, 4),
    "Reckoner's Countersign": countersign(),
    'Ember of the Vale Barn': coal(),
    "The Corsair's Captive Heart, Part the Sixth": romance(),
    'Articles of Household, Signed': articles(),
}


def slug(name):
    return re.sub(r'[^a-z0-9]+', '_', name.lower()).strip('_')


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    for name, icon in ITEMS.items():
        icon.done().save(os.path.join(OUT, slug(name) + '.png'), optimize=True)
    print(len(ITEMS), 'items')
