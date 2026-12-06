#!/usr/bin/env python3
"""Anime-style pixel portraits, 64x64, two frames side by side (eyes
open, blink). Replaces the 32x32 faces of tool/make_art.py and reads the
same cast list (CAST there; the heroines added here).

    python3 tool/anime_portraits.py [--sheet OUT.png] [name ...]

Style rules: big eyes with a dark lash line, a two-tone iris and a white
catch-light; cel shading in two steps lit from the upper left; hair in
pointed strands with a light band across the crown; outlines in a darker
shade of each part's own colour, never flat black; a dark dithered
backdrop so the face carries the colour.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(__file__))
from make_art import CAST, HAIR, SKIN, P, rgb, shade, mix  # noqa: E402
from make_art import WARM, COLD, HEARTH, GREEN, DUSK, GREY, SEA, NIGHT, COURT  # noqa: E402,F401

OUT = os.environ.get('PORTRAIT_OUT') or os.path.join(os.path.dirname(__file__), '..', 'assets', 'images', 'portraits')
S = 64
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0

FEMININE = {'Mira', 'Karr', 'Iska', 'Ilse', 'Dagna', 'Ysolde', 'Corenna', 'Elowen', 'Maren',
            'Reyva', 'Yssa', 'Nella', 'Threska', 'Mara', 'Yeva', 'Petra', 'Tamsin', 'Tilde',
            'Saoirse', 'Nan', 'Bettina', 'Wren', 'Vesper', 'Rhosyn', 'p_archer', 'p_noble',
            'p_mystic', 'p_mage'}

# The heroines of the romance, drawn here with their own features.
HEROINES = [
    P('Vesper', skin='pale', hair='ink', hairstyle='long', mood='calm', lips=True, cloth='#2A2730',
      wear='nun', trim='#D8D2C8', eyes='#E08A2E', glasses='#F0A040', veil='#E8E4DC', blush=True,
      bg=('#0C1418', '#2E3A44'), gauntlet=True),
    P('Rhosyn', skin='fair', hair='crimson', hairstyle='bob', mood='wry', lips=True, cloth='#F0ECE4',
      wear='shirt', trim='#2A2030', eyes='#D02838', blush=True, bg=('#141016', '#4A2A34'),
      motif='embers', tie=True),
]
HAIR.setdefault('crimson', '#B8283A')


# ------------------------------------------------------------------ helpers
# Shapes are designed on a 64-unit grid and drawn zoomed in by K, so the
# head fills the frame like a close-up bust.
K = 1.26


def T(pt):
    return ((pt[0] - 32) * K + 32, (pt[1] - 4) * K + 1)


PY, PX = np.mgrid[0:S, 0:S]          # pixel grid (for dither patterns)
YS, XS = (PY - 1) / K + 4, (PX - 32) / K + 32   # design grid

def poly(points):
    im = Image.new('1', (S, S), 0)
    ImageDraw.Draw(im).polygon([T(q) for q in points], fill=1)
    return np.array(im, bool)


def ellipse(box):
    im = Image.new('1', (S, S), 0)
    a, b = T(box[:2]), T(box[2:])
    ImageDraw.Draw(im).ellipse((a[0], a[1], b[0], b[1]), fill=1)
    return np.array(im, bool)


def line(points, width=1):
    im = Image.new('1', (S, S), 0)
    ImageDraw.Draw(im).line([T(q) for q in points], fill=1, width=max(1, round(width * K * 0.8)))
    return np.array(im, bool)


def shift(m, dx, dy):
    out = np.zeros_like(m)
    h, w = m.shape
    ys = slice(max(0, dy), h + min(0, dy))
    yd = slice(max(0, -dy), h + min(0, -dy))
    xs = slice(max(0, dx), w + min(0, dx))
    xd = slice(max(0, -dx), w + min(0, -dx))
    out[ys, xs] = m[yd, xd]
    return out


def tones(c):
    """dark outline, shadow, base, light. Outlines lean toward a deep
    plum so skin never gets a raw red edge."""
    return [mix(shade(c, -0.30), (58, 34, 52), 0.45), shade(c, -0.13), c, shade(c, 0.10)]


class Layered:
    def __init__(self, bg):
        self.px = np.zeros((S, S, 3), float)
        self.solid = np.zeros((S, S), bool)
        self.bg(bg)

    def bg(self, bg):
        top, low = rgb(bg[0]), rgb(bg[1])
        ys, xs = np.mgrid[0:S, 0:S]
        t = ys / (S - 1)
        # a soft light behind the head
        t = np.clip(t * 0.6 + np.clip(1 - np.hypot(xs - 40, ys - 20) / 40, 0, 1) * 0.5, 0, 1)
        bands = np.array([mix(top, low, i / 5) for i in range(6)], float)
        i = np.clip((t * 5 + (BAYER[ys % 4, xs % 4] - 0.5) * 0.9 + 0.5).astype(int), 0, 5)
        self.px = bands[i]

    def paint(self, mask, color, shade_dir=True, light=True, outline=True, depth=2):
        """Cel-shaded fill: shadow along the lower right edge, light on
        the upper left, and an outline in the part's darkest tone."""
        if not mask.any():
            return
        dark, shadow, base, lit = [np.array(c, float) for c in tones(color)]
        self.px[mask] = base
        if shade_dir:
            sh = mask & ~shift(mask, -depth, -depth)
            self.px[sh] = shadow
        if light:
            li = mask & ~shift(mask, 1, 1) & ~(mask & ~shift(mask, -depth, -depth))
            self.px[li] = lit
        if outline:
            edge = mask & ~(shift(mask, 1, 0) & shift(mask, -1, 0) & shift(mask, 0, 1) & shift(mask, 0, -1))
            self.px[edge] = dark
        self.solid |= mask

    def flat(self, mask, color):
        self.px[mask] = np.array(color, float)
        self.solid |= mask

    def dot(self, x, y, color, size=1):
        """A dot at design coordinates; grows with the zoom."""
        px, py = T((x, y))
        for dy in range(max(1, round(size * K * 0.75))):
            for dx in range(max(1, round(size * K * 0.75))):
                self.raw(int(px) + dx, int(py) + dy, color)

    def raw(self, x, y, color):
        if 0 <= x < S and 0 <= y < S:
            self.px[y, x] = color


# ------------------------------------------------------------------ the face

def build(p, blink=False):
    name = p['name']
    fem = name in FEMININE
    old = p.get('age') == 'old'
    young = p.get('age') == 'young'
    mood = p.get('mood', 'calm')
    skin = rgb(SKIN.get(p.get('skin', 'fair'), '#E8B796'))
    hair = rgb(HAIR.get(p.get('hair', 'brown'), '#5A3A28'))
    cloth = rgb(p.get('cloth', '#5B6C8C'))
    trim = rgb(p.get('trim', '#C2BEC6'))
    eye_c = rgb(p.get('eyes', '#5A3A2A' if p.get('skin') in ('brown', 'deep', 'tan') else '#4A5A7A'))
    style = p.get('hairstyle', 'short')
    square = p.get('square', False)
    c = Layered(p['bg'])

    # motifs in the backdrop
    rng = np.random.default_rng(sum(map(ord, name)))
    motif = p.get('motif')
    if p.get('halo'):
        d = np.hypot(XS - 32, YS - 22)
        ring = (d > 22) & (d < 25) & (BAYER[PY % 4, PX % 4] < 0.6)
        c.px[ring] = rgb(p['halo'])
    for _ in range(18 if motif else 0):
        x, y = int(rng.integers(0, S)), int(rng.integers(0, 40))
        if motif == 'stars':
            c.raw(x, y, (230, 226, 200))
        elif motif == 'embers':
            c.raw(x, y, (240, 140, 60) if rng.random() < 0.6 else (255, 210, 120))
        elif motif == 'rain':
            for k in range(3):
                c.raw(x - k, y + k * 2, (150, 170, 190))

    cx = 32
    jaw = 3 if square else 0
    # --- hair behind the head
    back = np.zeros((S, S), bool)
    if style in ('long',):
        back = poly([(15, 12), (49, 12), (52, 40), (50, 60), (14, 60), (12, 40)])
    elif style == 'bob':
        back = poly([(14, 12), (50, 12), (51, 38), (46, 44), (18, 44), (13, 38)])
    elif style == 'braid':
        back = ellipse((16, 6, 48, 34))
        for k in range(6):
            back |= ellipse((41 + (k % 2), 30 + k * 5, 47 + (k % 2), 36 + k * 5))
    elif style == 'tied':
        back = ellipse((16, 6, 48, 34)) | poly([(44, 14), (52, 20), (54, 36), (50, 46), (47, 30)])
    elif style == 'bun':
        back = ellipse((16, 6, 48, 34)) | ellipse((25, 0, 39, 11))
    elif style == 'wild':
        back = ellipse((13, 3, 51, 34))
        for k in range(9):
            a = np.pi * (0.95 + k * 0.14)
            tip = (cx + np.cos(a) * 22, 20 + np.sin(a) * 19)
            back |= poly([(cx + np.cos(a - 0.2) * 14, 20 + np.sin(a - 0.2) * 13), tip,
                          (cx + np.cos(a + 0.2) * 14, 20 + np.sin(a + 0.2) * 13)])
    elif style not in ('hood', 'helm'):
        back = ellipse((16, 5, 48, 33))

    # --- body
    body = poly([(4, 64), (8, 54), (18, 48), (27, 46), (37, 46), (46, 48), (56, 54), (60, 64)])
    neck = poly([(28, 36), (36, 36), (36, 48), (28, 48)])
    if style in ('hood',) or p.get('wear') == 'nun' or p.get('veil'):
        hood = poly([(12, 64), (13, 30), (18, 10), (32, 3), (46, 10), (51, 30), (52, 64)])
        c.paint(hood, cloth if not p.get('veil') else rgb('#1E1C24'))
    if back.any():
        c.paint(back, hair)
    c.paint(neck, skin, light=False)
    c.px[neck & (YS < 42)] = tones(skin)[1]  # chin shadow
    wear = p.get('wear')
    c.paint(body, cloth)
    ys, xs = YS, XS
    if wear == 'robe':
        v = poly([(26, 46), (38, 46), (32, 58)])
        c.paint(v, skin, light=False)
        c.flat(line([(25, 46), (32, 59), (39, 46)], 2), trim)
    elif wear == 'armor':
        for x0 in (4, 44):
            c.paint(ellipse((x0, 47, x0 + 16, 60)), mix(cloth, (160, 165, 175), 0.5))
        c.flat(line([(22, 50), (42, 50)], 1), trim)
    elif wear == 'cloak':
        c.paint(poly([(4, 64), (10, 52), (24, 47), (32, 56), (40, 47), (54, 52), (60, 64)]), cloth)
        c.paint(ellipse((29, 53, 35, 59)), trim, shade_dir=False)
    elif wear == 'apron':
        c.paint(poly([(24, 50), (40, 50), (42, 64), (22, 64)]), mix(cloth, (230, 220, 200), 0.6))
        c.flat(line([(24, 50), (27, 46)], 1) | line([(40, 50), (37, 46)], 1), (90, 70, 60))
    elif wear == 'fur':
        fur = np.zeros((S, S), bool)
        for k in range(12):
            fur |= ellipse((4 + k * 5, 45 + (k % 3), 12 + k * 5, 55 + (k % 2) * 2))
        c.paint(fur & (ys > 44), mix(cloth, (200, 190, 170), 0.35))
    elif wear == 'nun':
        c.paint(poly([(20, 48), (44, 48), (46, 64), (18, 64)]), trim)  # the white scapular
        c.flat(line([(32, 49), (32, 63)], 1), cloth)
        for x0 in (24, 37):  # crosses stitched on it, like the reference sister
            c.flat(line([(x0, 55), (x0 + 3, 58)]) | line([(x0 + 3, 55), (x0, 58)]), (30, 28, 36))
        c.flat(line([(27, 47), (32, 52), (37, 47)], 1), (230, 150, 60))  # gold chain
    elif wear == 'shirt':
        c.paint(poly([(26, 46), (32, 50), (38, 46), (40, 50), (32, 54), (24, 50)]), mix(cloth, (255, 255, 255), 0.3))
        if p.get('tie'):
            c.paint(poly([(31, 50), (33, 50), (34, 60), (32, 62), (30, 60)]), trim)
    else:
        c.flat(line([(26, 46), (32, 50), (38, 46)], 2), shade(cloth, -0.2))
    if p.get('gauntlet'):
        g = poly([(44, 30), (52, 28), (58, 34), (58, 50), (50, 56), (44, 50)])
        c.paint(g, (70, 80, 92))
        for k in range(3):
            c.flat(line([(46, 36 + k * 5), (56, 35 + k * 5)]), (40, 46, 56))

    # --- face
    face = poly([(19, 14), (45, 14), (45, 24), (44, 30), (40 + jaw, 36), (35 + jaw, 40), (32, 41),
                 (29 - jaw, 40), (24 - jaw, 36), (20, 30), (19, 24)])
    ears = ellipse((16, 23, 21, 31)) | ellipse((43, 23, 48, 31))
    if style not in ('long', 'hood', 'bob') and not p.get('veil'):
        c.paint(ears, skin, light=False)
    if p.get('skin') == 'orc' or p.get('horns'):
        pass
    c.paint(face, skin, light=False, depth=2)
    if p.get('mask'):
        c.paint(face, rgb(p['mask']))

    # --- hair in front: the cap and pointed bangs
    cap = ellipse((17, 4, 47, 30)) & (ys < 20)
    bangs_pts = [(17, 24), (17, 12)]
    tips = 6 if fem else 5
    for k in range(tips + 1):
        x = 18 + k * (28 / tips)
        bangs_pts.append((x, 10 if k % 2 == 0 else 9))
    bangs_pts += [(47, 12), (47, 24)]
    fringe = cap.copy()
    hl = 20 if style != 'fringe' else 23
    for k in range(tips):
        x0 = 18 + k * (28 / tips)
        x1 = x0 + 28 / tips
        drop = hl + [0, 3, 1, 4, 0, 2, 3][k % 7] - (2 if k in (0, tips - 1) else 0)
        fringe |= poly([(x0, 14), (x1 + 1, 14), ((x0 + x1) / 2 + (1 if k < tips / 2 else -1), drop)])
    if style in ('long', 'bob', 'tied', 'braid') or fem:
        # side locks framing the cheeks
        fringe |= poly([(16, 14), (21, 14), (21, 30), (18, 38 if style in ('long', 'bob') else 32)])
        fringe |= poly([(43, 14), (48, 14), (46, 38 if style in ('long', 'bob') else 32), (43, 30)])
    if style == 'short' and not fem:
        fringe = (ellipse((17, 4, 47, 26)) & (ys < 17)) | poly([(18, 16), (46, 16), (40, 19), (32, 17), (24, 20)])
    if style == 'wild':
        fringe |= poly([(20, 14), (26, 22), (28, 14), (34, 21), (36, 14), (42, 22), (44, 14)])
    if style not in ('hood', 'helm') and not p.get('veil'):
        c.paint(fringe, hair, depth=1)
        # the crown's light band, broken like strands
        band = ellipse((20, 6, 44, 16)) & ~ellipse((21, 8, 43, 18)) & fringe
        band &= (PX % 4 != 0)
        # strands: darker lines running down from the crown
        rs = np.random.default_rng(len(name))
        cols = {x for x in range(S) if rs.random() < 0.28}
        strands = fringe & np.isin(PX, list(cols)) & (YS > 13) & (YS < 22) & ~band
        c.px[strands] = np.array(tones(hair)[1], float)
        c.px[band] = np.array(shade(hair, 0.22), float)
        # hair throws a shadow on the forehead
        fs = face & shift(fringe, 0, 2) & ~fringe
        c.px[fs] = np.array(tones(skin)[1], float)
    if style == 'hood':
        c.px[face & (ys < 24)] = np.array(tones(skin)[1], float)
        c.paint(poly([(16, 26), (18, 10), (32, 4), (46, 10), (48, 26), (44, 16), (32, 12), (20, 16)]), cloth)
    if style == 'helm':
        c.paint(ellipse((16, 3, 48, 30)) & (ys < 20), rgb(p.get('helm', '#8C8791')))
        c.paint(poly([(31, 16), (33, 16), (33, 30), (31, 30)]), rgb(p.get('helm', '#8C8791')))
    if style == 'crown':
        c.paint(ellipse((17, 4, 47, 26)) & (ys < 17), hair, depth=1)
        crown = poly([(19, 10), (45, 10), (45, 3), (40, 7), (36, 1), (32, 6), (28, 1), (24, 7), (19, 3)])
        c.paint(crown, (210, 170, 60))
    if p.get('veil'):
        c.paint(poly([(18, 12), (46, 12), (47, 18), (17, 18)]), rgb(p['veil']))  # the white band
        c.paint(poly([(19, 18), (45, 18), (44, 22), (36, 20), (32, 23), (27, 20), (20, 22)]), hair, depth=1)
        c.paint(poly([(17, 18), (21, 18), (21, 34), (18, 40)]), hair, depth=1)
        c.paint(poly([(43, 18), (47, 18), (46, 40), (43, 34)]), hair, depth=1)
    if p.get('horns'):
        for sgn in (-1, 1):
            hx = cx + sgn * 12
            c.paint(poly([(hx - 2, 10), (hx + 2, 10), (hx + sgn * 8, 0), (hx + sgn * 5, 4)]), (40, 30, 36))

    # --- eyes
    eyes_y = 26
    ew = 7 if fem else 6
    eh = (7 if fem else 5) - (2 if old else 0) + (1 if young else 0)
    if mood == 'stern':
        eh -= 1
    lash = np.array((34, 22, 30), float) if not p.get('mask') else np.array((10, 8, 12), float)
    iris_dark, iris_base, iris_lit = shade(eye_c, -0.22), eye_c, shade(eye_c, 0.18)
    for side, ex in ((-1, cx - 7), (1, cx + 7)):
        x0, x1 = ex - ew // 2, ex + ew // 2
        y0, y1 = eyes_y - eh // 2 + (1 if mood == 'sad' else 0), eyes_y + (eh + 1) // 2
        if p.get('mask'):
            c.flat(line([(x0, eyes_y), (x1, eyes_y)], 1), (10, 8, 12))
            continue
        if blink:
            arc = line([(x0, eyes_y), (ex, eyes_y + 1), (x1, eyes_y)], 1)
            c.flat(arc, lash)
            if fem:
                c.dot(x1 + 1 if side > 0 else x0 - 1, eyes_y - 1, lash)
            continue
        white = ellipse((x0, y0, x1, y1))
        c.flat(white, (244, 240, 236))
        iris = ellipse((ex - ew // 2 + 1, y0, ex + ew // 2 - 1, y1 + 1)) & white
        c.flat(iris, iris_base)
        c.flat(iris & (ys <= y0 + 1), iris_dark)
        c.flat(iris & (ys >= y1 - 1), iris_lit)
        if not p.get('dim_eyes'):
            c.flat(ellipse((ex - 1, y0 + 1, ex, y0 + 2 + (1 if fem else 0))), (24, 18, 26))
            c.dot(ex - 2, y0 + 1, (255, 255, 255))
            c.dot(ex - 1 if fem else ex - 2, y0 + 1 if fem else y0 + 2, (255, 255, 255))
            c.dot(ex + 1, y1 - 1, (250, 240, 230))
        else:
            c.flat(iris, (150, 150, 160))
        # upper lash, thick, with a wing at the outer corner
        top = [(x0 - (1 if side < 0 and fem else 0), y0 + (1 if side < 0 else 0)), (ex, y0 - 1),
               (x1 + (1 if side > 0 and fem else 0), y0 + (1 if side > 0 else 0))]
        c.flat(line(top, 2 if fem else 1), lash)
        if fem:
            wing = (x1 + 2, y0 + 2) if side > 0 else (x0 - 2, y0 + 2)
            c.flat(line([top[-1] if side > 0 else top[0], wing], 1), lash)
        # lower lid, faint
        c.flat(line([(x0 + 1, y1), (x1 - 1, y1)], 1), tones(skin)[1])
        if old:
            c.flat(line([(x0, y1 + 2), (x1 - 1, y1 + 2)], 1), tones(skin)[1])
    if p.get('glasses'):
        g = rgb(p['glasses'])
        for ex in (cx - 7, cx + 7):
            lens = poly([(ex - 5, 22), (ex + 5, 22), (ex + 4, 30), (ex - 4, 30)])
            tint = c.px[lens] * 0.45 + np.array(g, float) * 0.55
            c.px[lens] = tint
            for k in range(2):  # the slanted glare stripes
                c.flat(lens & line([(ex - 5, 25 + k * 3), (ex + 5, 23 + k * 3)], 1), shade(g, 0.25))
            c.flat(poly([(ex - 5, 22), (ex + 5, 22), (ex + 5, 22), (ex - 5, 22)]) | line([(ex - 5, 22), (ex + 5, 22)]), (60, 40, 30))
        c.flat(line([(cx - 2, 24), (cx + 2, 24)]), (60, 40, 30))

    # --- brows
    by = eyes_y - eh // 2 - 3
    bw = 1 if fem else 2
    for side, ex in ((-1, cx - 7), (1, cx + 7)):
        inner, outer = (ex + 3 * -side, ex - 3 * -side)
        if mood == 'stern':
            pts = [(outer, by - 1), (inner, by + 1)]
        elif mood == 'sad':
            pts = [(outer, by + 1), (inner, by - 1)]
        elif mood == 'wry' and side > 0:
            pts = [(outer, by - 1), (inner, by - 2)]
        else:
            pts = [(outer, by), (inner, by)]
        if style not in ('hood',) and not p.get('mask'):
            c.flat(line(pts, bw), shade(hair, -0.25))

    if p.get('mask'):
        return c
    # --- nose, mouth, cheeks
    c.dot(cx + 1, 32, tones(skin)[1])
    c.dot(cx, 33, tones(skin)[1])
    lip = shade(skin, -0.28)
    my = 37
    if mood in ('warm',):
        c.flat(line([(cx - 3, my - 1), (cx - 1, my), (cx + 1, my), (cx + 3, my - 1)], 1), lip)
        if fem or young:
            c.dot(cx, my + 1, (200, 90, 100))
    elif mood == 'wry':
        c.flat(line([(cx - 2, my), (cx + 1, my), (cx + 3, my - 1)], 1), lip)
    elif mood == 'sad':
        c.flat(line([(cx - 2, my), (cx + 2, my)], 1), lip)
        c.dot(cx - 3, my + 1, lip)
        c.dot(cx + 3, my + 1, lip)
    elif mood == 'stern':
        c.flat(line([(cx - 3, my), (cx + 3, my)], 1), lip)
    else:
        c.flat(line([(cx - 1, my), (cx + 1, my)], 1), lip)
    if p.get('lips'):
        c.dot(cx, my + 1, shade(skin, -0.14) if not fem else (196, 110, 120))
    if p.get('blush') or (fem and mood == 'warm'):
        for ex in (cx - 9, cx + 7):
            for k in range(3):
                c.dot(ex + k, 32 - (k % 2), (232, 140, 150))
    if p.get('freckles'):
        for x, y in ((24, 32), (26, 33), (38, 32), (40, 33), (25, 34), (39, 34)):
            c.dot(x, y, shade(skin, -0.18))
    if p.get('scar'):
        c.flat(line([(38, 29), (42, 35)], 1), shade(skin, -0.2))
    if p.get('stubble'):
        st = face & (ys > 33) & (BAYER[PY % 4, PX % 4] < 0.35)
        c.px[st] = np.array(shade(skin, -0.16), float)
    if p.get('beard'):
        bd = face & (ys > 34) & ~ellipse((cx - 4, 35, cx + 4, 39))
        if p['beard'] == 'long':
            bd |= poly([(22, 34), (42, 34), (40, 52), (32, 58), (24, 52)])
        c.paint(bd, hair, depth=1)
        c.flat(line([(cx - 2, 37), (cx + 2, 37)]), shade(hair, -0.3))
    if p.get('tusks'):
        c.dot(cx - 3, my, (240, 236, 220))
        c.dot(cx + 3, my, (240, 236, 220))
    if old:
        c.flat(line([(25, 34), (27, 37)]) | line([(39, 34), (37, 37)]), tones(skin)[1])
    if p.get('pin'):
        c.paint(ellipse((40, 50, 44, 54)), rgb(p['pin']), shade_dir=False)
    return c


def sheet(p):
    a = build(p).px
    b = build(p, blink=True).px
    img = np.concatenate([a, b], axis=1)
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


def slug(name):
    return name.lower().replace(' ', '_').replace('-', '_')


def main():
    if '--dump' in sys.argv:  # the cast as JSON, for tool/blender_portraits.py
        import json
        cast = []
        for p in CAST + HEROINES:
            q = dict(p)
            q['fem'] = p['name'] in FEMININE
            q['skin_rgb'] = rgb(SKIN.get(p.get('skin', 'fair'), '#E8B796'))
            q['hair_rgb'] = rgb(HAIR.get(p.get('hair', 'brown'), '#5A3A28'))
            q['slug'] = slug(p['name'])
            cast.append(q)
        with open(sys.argv[sys.argv.index('--dump') + 1], 'w') as f:
            json.dump(cast, f, indent=0)
        return
    names = [a for a in sys.argv[1:] if not a.startswith('--') and not a.endswith('.png')]
    cast = [p for p in CAST + HEROINES if not names or p['name'] in names]
    faces = []
    for p in cast:
        img = sheet(p)
        img.save(os.path.join(OUT, slug(p['name']) + '.png'), optimize=True)
        faces.append(img.crop((0, 0, S, S)))
    print(len(faces), 'portraits')
    if '--sheet' in sys.argv:
        out = sys.argv[sys.argv.index('--sheet') + 1]
        cols = 8
        big = Image.new('RGB', (cols * 196, -(-len(faces) // cols) * 196), (20, 18, 28))
        for i, f in enumerate(faces):
            big.paste(f.resize((192, 192), Image.NEAREST), (i % cols * 196, i // cols * 196))
        big.save(out)


if __name__ == '__main__':
    main()
