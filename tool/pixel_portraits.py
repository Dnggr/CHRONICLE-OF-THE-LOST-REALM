#!/usr/bin/env python3
"""Draws the character portraits as pixel art, from tool/cast.json.

    python3 tool/pixel_portraits.py               # writes assets/images/portraits
    python3 tool/pixel_portraits.py --sheet DIR   # also a contact sheet in DIR
    python3 tool/pixel_portraits.py --only mira,karr

Each portrait is a 48x48 bust drawn to life proportions: the eyes sit
halfway down the head, the eyes are one eye apart, the nose ends halfway
between eyes and chin, the neck is short and about half the head's width,
and the shoulders are a little over two heads across.

The bust is laid out on that small grid, then finished on one twice as fine
(96x96, see finish()): edges are rounded, and hair gets its strands, eyes
their irises, coats their seams and stitches.

A sheet holds six frames side by side (576x96) for each mood:
    0 rest   1 blink   2 talk        (breathing out)
    3 rest   4 blink   5 talk        (breathing in: the figure rises 1px)
The game picks eye/mouth state + 3 * breath. A hand-drawn PNG in the same
layout can replace any file.
"""
import colorsys
import json
import math
import os
import random
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get('FACES') or os.path.join(HERE, '..', 'assets', 'images', 'portraits')
N = 48
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0

SKIN = {'fair': '#E8B796', 'warm': '#D9A074', 'tan': '#C08552', 'brown': '#8D5A3B',
        'deep': '#6B4030', 'pale': '#DCCFC8', 'ash': '#A9A3AE', 'orc': '#7C9A5E',
        'demon': '#B5544E'}
HAIR = {'black': '#2B2430', 'brown': '#5A3A28', 'chestnut': '#7A4A2A', 'red': '#A6452C',
        'blond': '#D2A650', 'grey': '#9A96A0', 'white': '#DDD8D0', 'iron': '#6E6A74',
        'straw': '#C7A66A', 'ink': '#1F1A24', 'crimson': '#B8283A'}


def rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def shade(c, amount):
    """Shadows turn cooler, lights warmer: flat darkening looks muddy."""
    h, l, s = colorsys.rgb_to_hls(*(v / 255 for v in c))
    pale = l > 0.82
    if pale:  # HLS calls near-white 'saturated'; it is not
        s = min(s, 0.12)
    l = max(0.0, min(1.0, l + amount))
    target = 0.75 if amount < 0 else 0.13
    if s > 0.12 and not pale:  # greys and whites have no hue worth turning
        h = (h + ((target - h + 0.5) % 1 - 0.5) * min(1, abs(amount) * 1.6) * 0.35) % 1
    s = max(0.0, min(1.0, s + (0.08 if amount < 0 else -0.05)))
    return tuple(int(v * 255) for v in colorsys.hls_to_rgb(h, l, s))


def ramp(c):
    """Four steps, dark to light."""
    return [shade(c, -0.24), shade(c, -0.12), c, shade(c, 0.11)]


def flesh(c):
    """Skin's own ramp: its shadows turn to rose and brown, never orange."""
    deep = sum(c) < 330
    return [mix(shade(c, -0.1), rgb('#4A2230'), 0.42 if not deep else 0.3),
            mix(c, rgb('#8A4038'), 0.33 if not deep else 0.28), c, shade(c, 0.09)]


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


BG, SK, HR, CL, MT = 0, 1, 2, 3, 4  # tags: what each pixel belongs to


class Canvas:
    def __init__(self):
        self.px = np.zeros((N, N, 3), np.uint8)
        self.tag = np.zeros((N, N), np.uint8)

    def set(self, x, y, c, tag=None):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < N and 0 <= y < N:
            self.px[y, x] = c
            if tag is not None:
                self.tag[y, x] = tag

    def get(self, x, y):
        return tuple(int(v) for v in self.px[y, x])


# ------------------------------------------------------------------ geometry
# All numbers below are in the 48x48 frame. The head is 18 wide (x 15..32)
# and 25 tall from crown to chin (y 7..31); hair adds to the top.
CX = 23.5
TOP, CHIN = 7, 31
EYE_Y = 19          # halfway down the head
BROW_Y = 15
NOSE_Y = 24         # halfway between eyes and chin
MOUTH_Y = 27
EYES = (18, 26)     # left x of each 4-wide eye


def head_half_width(y, p):
    """Half the face's width at row y: a skull that narrows into the jaw."""
    young = p.get('age') == 'young'
    fem = p.get('fem')
    square = p.get('square')
    if y < TOP or y > CHIN:
        return -1
    if y <= 20:  # skull: an ellipse from the crown to the cheekbones
        ry = 20 - TOP + 0.5
        t = (20 - y) / ry
        return 9.0 * math.sqrt(max(0.0, 1 - t * t))
    # jaw: from the cheekbones (y 20) to the chin (y 31)
    t = (y - 20) / (CHIN - 20)
    chin = 3.0 if square else 2.0 if not fem else 1.6
    if young:
        chin += 0.6
    curve = t ** (1.6 if square else 1.25)
    return 9.0 - (9.0 - chin) * curve


def light(x, y, r):
    """Ramp step from a light high on the left."""
    n = -((x - CX) / 9) * 0.8 - ((y - 17) / 13) * 0.4
    return r[3] if n > 0.55 else r[2] if n > -0.2 else r[1] if n > -0.7 else r[0]


# ------------------------------------------------------------------ the bust

def body(cv, p, cloth, trim, skin, rnd):
    wear = p.get('wear', 'tunic')
    # Neck: half the head's width, short, in the chin's shadow at the top.
    for y in range(28, 38):
        for x in range(20, 28):
            c = skin[0] if y < 32 else skin[1] if x >= 25 else skin[2]
            cv.set(x, y, c, SK)
    # Trapezius slope, then the shoulders and the chest to the bottom edge.
    for y in range(33, N):
        if y < 38:
            half = 4 + (y - 33) * 3.2
        else:
            half = min(21.5, 20 + (y - 38) * 0.4)
        for x in range(int(CX - half + 0.5), int(CX + half + 0.5)):
            if 20 <= x < 28 and y < 36:
                continue  # leave the neck showing above the collar
            edge = (x - CX) / half
            c = cloth[3] if edge < -0.6 and y < 41 else cloth[2] if edge < 0.15 else cloth[1] if edge < 0.65 else cloth[0]
            cv.set(x, y, c, CL)
    # The arms hang at the sides: a shadow fold where they meet the chest.
    for y in range(41, N):
        cv.set(CX - 13.5, y, cloth[1], CL)
        cv.set(CX + 13.5, y, cloth[0], CL)

    if wear in ('tunic', 'apron'):
        for i in range(4):  # a V neckline
            for x in range(21 + i, 27 - i):
                cv.set(x, 36 + i, skin[1] if i < 3 else skin[0], SK)
            cv.set(20 + i, 36 + i, trim, CL)
            cv.set(27 - i, 36 + i, shade(trim, -0.15), CL)
    if wear == 'apron':
        a = ramp(rgb('#D3C59B'))
        for y in range(42, N):
            for x in range(16, 32):
                cv.set(x, y, a[2] if x < 26 else a[1], CL)
        for y in range(36, 42):  # straps
            cv.set(17, y, a[2], CL); cv.set(30, y, a[1], CL)
    if wear == 'shirt':
        w = ramp(cloth[2])
        for i in range(5):  # open collar
            cv.set(21 + i // 2, 35 + i, w[3], CL); cv.set(26 - i // 2, 35 + i, w[1], CL)
        if p.get('tie'):
            t = ramp(trim)
            for y in range(37, N):
                hw = 0 if y < 39 else 1
                for x in range(23 - hw, 25 + hw):
                    cv.set(x, y, t[2] if x < 24 else t[1], CL)
            cv.set(23, 37, t[3], CL)
    if wear == 'cloak':
        dark = cloth[0]
        for x in range(4, 44):  # the cloak's edge across the chest
            y = 39 + abs(x - CX) // 5
            cv.set(x, y, dark, CL)
        for y in range(36, N):  # its opening, with a shirt under it
            for x in range(21, 27):
                cv.set(x, y, mix(cloth[1], rgb('#3A3040'), 0.4), CL)
        for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):  # clasp
            cv.set(23 + dx, 38 + dy, trim, CL)
        cv.set(23, 38, shade(trim, 0.2), CL)
    if wear == 'armor':
        metal = ramp(rgb('#8C8791'))
        for y in range(35, 44):  # pauldrons
            for x in range(N):
                if cv.tag[y, x] == CL and abs(x - CX) > 9:
                    d = (abs(x - CX) - 9) / 12
                    side = x < CX
                    c = metal[3] if side and y < 39 else metal[2] if side else metal[1] if y < 40 else metal[0]
                    if (x - CX) ** 2 / 400 + (y - 41) ** 2 / 50 < 1.6 or d > 0.2:
                        cv.set(x, y, c, MT)
        for x in range(4, 44):  # rim of the pauldrons
            if cv.tag[43, x] == MT:
                cv.set(x, 43, metal[0], MT)
        cv.set(9, 37, rgb('#F6F1E0'), MT)
        for y in range(36, N):  # gorget and breastplate line
            cv.set(CX - 0.5, y, cloth[0], CL)
    if wear == 'fur':
        fur = rgb('#B8A68C')
        for x in range(3, 45):
            for y in range(34, 42):
                if cv.tag[y, x] == CL and y < 37 + abs(x - CX) // 6 + rnd.randrange(3):
                    cv.set(x, y, shade(fur, rnd.choice([-0.12, -0.04, 0.04, 0.1])), CL)
    if wear == 'robe':
        for y in range(34, N):
            cv.set(20 + (y - 34) // 4, y, trim, CL)
            cv.set(27 - (y - 34) // 4, y, shade(trim, -0.15), CL)
    if wear == 'nun':
        col = ramp(trim)
        for y in range(35, 40):  # white wimple collar
            hw = 7 + (y - 35)
            for x in range(int(CX - hw), int(CX + hw) + 1):
                if cv.tag[y, x] in (CL, SK):
                    cv.set(x, y, col[3] if x < CX - 2 else col[2] if x < CX + 3 else col[1], CL)
        g = ramp(rgb('#C9A227'))
        for y in range(41, 46):  # a small sun at the breast
            cv.set(23, y, g[2], CL); cv.set(24, y, g[1], CL)
        for x in range(21, 27):
            cv.set(x, 43, g[2], CL)
    if p.get('pin'):
        c = rgb(p['pin'])
        for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
            cv.set(14 + dx, 40 + dy, c, CL)
        cv.set(14, 40, shade(c, 0.2), CL)


def hand(cv, p, skin):
    """A hand raised before the chest, for those who carry themselves by it.
    Hand length is about three quarters of the face: 7px, 5 wide."""
    g = p.get('gauntlet')
    r = ramp(rgb('#8C8791')) if g else skin
    x0, y0 = 30, 40  # fist, knuckles up, thumb on the left
    shape = [
        '.###.',
        '#####',
        '#####',
        '#####',
        '#####',
        '.###.',
        '.###.',
        '.###.',
    ]
    for j, row in enumerate(shape):
        for i, ch in enumerate(row):
            if ch == '#':
                c = r[3] if i == 0 and j < 3 else r[2] if i < 3 else r[1]
                if j == 4:
                    c = r[1]
                cv.set(x0 + i, y0 + j, c, MT if g else SK)
    for i in range(1, 5):  # knuckle creases
        cv.set(x0 + i, y0 + 1, r[1] if i % 2 else r[2], MT if g else SK)
    cv.set(x0, y0 + 3, r[0], MT if g else SK)  # thumb line


def head(cv, p, skin, hair, frame):
    blink, talk = frame == 1, frame == 2
    fem = p.get('fem')
    old = p.get('age') == 'old'
    young = p.get('age') == 'young'
    mood = p.get('mood', 'calm')

    # Ears, level from brow to nose.
    if p.get('hairstyle') not in ('long', 'hood', 'helm', 'bob') and not p.get('veil'):
        for y in range(18, 24):
            cv.set(14, y, skin[2] if y < 22 else skin[1], SK)
            cv.set(33, y, skin[0], SK)
        cv.set(15, 20, skin[1], SK)
        if p.get('skin') in ('orc',) or p.get('elf'):
            cv.set(13, 17, skin[3], SK); cv.set(34, 17, skin[1], SK)
    # The face.
    for y in range(TOP, CHIN + 1):
        hw = head_half_width(y, p)
        for x in range(int(CX - hw + 0.5), int(CX + hw + 0.5)):
            cv.set(x, y, light(x, y, skin), SK)
    # Shadow under the jaw on the neck.
    for x in range(20, 28):
        cv.set(x, CHIN + 1, skin[0], SK)
    # Cheekbone light on the lit side, temple shadow on the far side.
    for y in (21, 22):
        cv.set(17, y, skin[3], SK)
    for y in range(17, 25):
        cv.set(31, y, skin[0], SK)

    eye = rgb(p.get('eyes', '#3A2A20'))
    lash = shade(hair[0], -0.1) if p.get('hairstyle') != 'bald' else skin[0]
    lash = mix(lash, rgb('#1F1A24'), 0.5)
    white = rgb('#F2EDE0') if not p.get('dim_eyes') else skin[3]
    for n, ex in enumerate(EYES):
        if blink:
            for i in range(4):
                cv.set(ex + i, EYE_Y + 1, lash)
            cv.set(ex + (0 if n == 0 else 3), EYE_Y + 1, skin[0])
            continue
        # 4x2 eye: lash line on top, white, iris 2 wide looking slightly right.
        for i in range(4):
            cv.set(ex + i, EYE_Y - 1, lash)
            cv.set(ex + i, EYE_Y, white)
            cv.set(ex + i, EYE_Y + 1, white if 0 < i < 3 else skin[1])
        # Iris 2x2: pupil-dark on top, the eye's colour lit from below,
        # and a catchlight; the lash line arches up at the outer end.
        for i in (1, 2):
            cv.set(ex + i, EYE_Y, shade(eye, -0.28))
            cv.set(ex + i, EYE_Y + 1, shade(eye, 0.1))
        cv.set(ex + (2 if n == 0 else 1), EYE_Y, rgb('#FFFFFF') if not p.get('dim_eyes') else eye)
        cv.set(ex + (3 if n == 0 else 0), EYE_Y - 1, skin[1])
        cv.set(ex + (0 if n == 0 else 3), EYE_Y - 2, lash)
        felt = p.get('felt')
        if felt == 'warm':  # cheeks push the lower lids up
            for i in range(4):
                cv.set(ex + i, EYE_Y + 1, skin[1] if i in (0, 3) else shade(eye, -0.1))
                cv.set(ex + i, EYE_Y + 2, skin[3])
        elif felt == 'sad':  # lids heavy, looking down, one eye wet
            for i in range(4):
                cv.set(ex + i, EYE_Y - 1, skin[1])
                cv.set(ex + i, EYE_Y, lash)
                cv.set(ex + i, EYE_Y + 1, shade(eye, -0.1) if 0 < i < 3 else white)
            cv.set(ex + (0 if n == 0 else 3), EYE_Y - 2, skin[2])
            if n == 0:
                cv.set(ex + 1, EYE_Y + 3, rgb('#DCEBF5'))
        elif felt == 'stern':  # lids pressed flat under the brow
            for i in range(4):
                cv.set(ex + i, EYE_Y - 1, lash)
            cv.set(ex + (3 if n == 0 else 0), EYE_Y, lash)
        elif felt == 'shock':  # wide: white shows above the iris
            for i in range(4):
                cv.set(ex + i, EYE_Y - 2, lash if 0 < i < 3 else skin[2])
                cv.set(ex + i, EYE_Y - 1, white if 0 < i < 3 else lash)
        if fem:  # a flick of lash at the outer corner
            cv.set(ex - 1 if n == 0 else ex + 4, EYE_Y - 1, lash)
        if old:
            cv.set(ex + (0 if n == 0 else 3), EYE_Y + 2, skin[1])
    # Brows: angle tells the mood.
    brow = hair[0] if p.get('hairstyle') != 'bald' else skin[0]
    if p.get('hair') in ('white', 'grey', 'blond', 'straw'):
        brow = hair[1]
    for n, ex in enumerate(EYES):
        inner = (ex + 3, ex + 2) if n == 0 else (ex, ex + 1)
        outer = (ex, ex + 1) if n == 0 else (ex + 3, ex + 2)
        if mood == 'stern':
            ys = (BROW_Y + 1, BROW_Y + 1, BROW_Y, BROW_Y)
        elif mood == 'sad':
            ys = (BROW_Y - 1, BROW_Y, BROW_Y, BROW_Y + 1)
        elif mood == 'shock':
            ys = (BROW_Y - 2, BROW_Y - 2, BROW_Y - 2, BROW_Y - 1)
        elif mood == 'wry' and n == 1:
            ys = (BROW_Y - 1, BROW_Y - 1, BROW_Y - 1, BROW_Y)
        else:
            ys = (BROW_Y, BROW_Y, BROW_Y, BROW_Y)
        xs = (inner[0], inner[1], outer[1], outer[0])
        for x, y in zip(xs, ys):
            cv.set(x, y, brow)
            if not fem and young is False and p.get('square'):
                cv.set(x, y + 1, mix(brow, skin[1], 0.5))
    # Nose: bridge light, a shadow on the far side, and the nostril line.
    for y in range(20, NOSE_Y):
        cv.set(24, y, skin[1])
    cv.set(23, 21, skin[3]); cv.set(23, 22, skin[3])
    cv.set(22, NOSE_Y, skin[1]); cv.set(23, NOSE_Y, skin[0]); cv.set(24, NOSE_Y, skin[0]); cv.set(25, NOSE_Y, skin[1])
    cv.set(24, NOSE_Y + 1, skin[1])
    # Mouth.
    lipc = mix(skin[1], rgb('#8C2F39'), 0.6 if (p.get('lips') or fem) else 0.35)
    dark = rgb('#3A1A24')
    if talk:
        for x in range(22, 26):
            cv.set(x, MOUTH_Y, dark)
            cv.set(x, MOUTH_Y + 1, dark if 22 < x < 25 else lipc)
        cv.set(23, MOUTH_Y + 1, mix(dark, rgb('#C4453A'), 0.5))  # tongue
        cv.set(21, MOUTH_Y, lipc); cv.set(26, MOUTH_Y, lipc)
        for x in range(22, 26):
            cv.set(x, MOUTH_Y + 2, lipc if (p.get('lips') or fem) else skin[0])
    else:
        for x in range(21, 27):
            cv.set(x, MOUTH_Y, lipc if 21 < x < 26 else skin[1])
        if p.get('lips') or fem:
            for x in range(22, 26):
                cv.set(x, MOUTH_Y + 1, mix(lipc, skin[2], 0.45))
        if mood in ('warm', 'wry'):
            cv.set(26, MOUTH_Y - 1, lipc)
            if mood == 'warm':
                cv.set(21, MOUTH_Y - 1, lipc)
        if mood in ('sad', 'stern'):
            cv.set(21, MOUTH_Y + 1, skin[1]); cv.set(26, MOUTH_Y + 1, skin[0])
        if p.get('felt') == 'warm':
            smile = mix(lipc, dark, 0.45)
            for x, y in ((20, -1), (21, 0), (26, 0), (27, -1)):
                cv.set(x, MOUTH_Y + y, smile)
            cv.set(21, MOUTH_Y - 1, skin[2]); cv.set(26, MOUTH_Y - 1, skin[1])
            for x in range(22, 26):
                cv.set(x, MOUTH_Y, rgb('#F2EDE0') if x < 25 else mix(rgb('#F2EDE0'), skin[1], 0.4))
                cv.set(x, MOUTH_Y + 1, smile)
        if p.get('felt') == 'sad':
            cv.set(21, MOUTH_Y, skin[2]); cv.set(26, MOUTH_Y, skin[1])
            cv.set(21, MOUTH_Y + 1, lipc); cv.set(26, MOUTH_Y + 1, lipc)
        if p.get('felt') == 'shock':
            for x in range(21, 27):
                cv.set(x, MOUTH_Y, skin[2])
            for x in (23, 24):
                cv.set(x, MOUTH_Y, dark); cv.set(x, MOUTH_Y + 1, dark)
            cv.set(22, MOUTH_Y, lipc); cv.set(25, MOUTH_Y, lipc)
        cv.set(23, MOUTH_Y + 2, skin[1]); cv.set(24, MOUTH_Y + 2, skin[1])
    # Details.
    if young or p.get('blush') or p.get('felt') == 'warm':
        b = mix(skin[2], rgb('#D0505A'), 0.35)
        for x in (17, 18, 29, 30):
            cv.set(x, 23, b)
    if old:
        for x, y in ((19, 13), (20, 13), (27, 13), (28, 13), (20, 26), (27, 26), (21, 28)):
            cv.set(x, y, skin[1])
    if p.get('freckles'):
        for x, y in ((18, 22), (20, 23), (27, 22), (29, 23), (19, 24), (28, 24)):
            cv.set(x, y, mix(skin[2], rgb('#8A5A2B'), 0.45))
    if p.get('scar'):
        sc = mix(skin[3], rgb('#F2C9C0'), 0.7)
        for i in range(10):
            cv.set(28 + i // 4, 14 + i, sc)
    if p.get('stubble'):
        for y in range(25, CHIN + 1):
            for x in range(14, 34):
                if cv.tag[y, x] == SK and (x + y) % 2 == 0 and not (21 <= x <= 26 and MOUTH_Y - 1 <= y <= MOUTH_Y + 1):
                    cv.set(x, y, mix(cv.get(x, y), hair[0], 0.4), SK)
    if p.get('beard'):
        long = p['beard'] == 'long'
        bottom = 42 if long else CHIN + 2
        for y in range(24, bottom + 1):
            for x in range(13, 35):
                inside = cv.tag[y, x] == SK and y >= 25
                if long and y > CHIN:
                    hw = 7 - (y - CHIN) * 0.55
                    inside = abs(x - CX) < hw
                if y == 24 or y == 25:  # moustache
                    inside = 20 <= x <= 27 and not (y == 24 and 22 < x < 25)
                if inside and not (21 <= x <= 26 and y in (MOUTH_Y, MOUTH_Y + 1)) and not (y < 26 and abs(x - CX) > 4):
                    c = hair[3] if x < 19 else hair[2] if x < 25 else hair[1]
                    if (x * 7 + y * 3) % 5 == 0:
                        c = hair[1]
                    cv.set(x, y, c, HR)
        if talk:
            for x in range(22, 26):
                cv.set(x, MOUTH_Y, dark)
    if p.get('tusks'):
        t = rgb('#F2EDE0')
        for x in (21, 26):
            cv.set(x, MOUTH_Y, t); cv.set(x, MOUTH_Y - 1, t)
    if p.get('mask'):
        m = ramp(rgb(p['mask']))
        for y in range(TOP + 3, CHIN + 1):
            for x in range(N):
                if cv.tag[y, x] == SK and abs(x - CX) < 10:
                    cv.set(x, y, m[3] if x < 20 else m[2] if x < 27 else m[1], SK)
        for ex in EYES:
            for i in range(4):
                cv.set(ex + i, EYE_Y, rgb('#14121C'))
                cv.set(ex + i, EYE_Y + 1, rgb('#14121C') if 0 < i < 3 else m[1])
            if not blink:
                cv.set(ex + 1, EYE_Y, rgb('#E07B2E'))
        for y in range(TOP + 4, CHIN):
            cv.set(24, y, m[0])
        if talk:
            for x in range(22, 26):
                cv.set(x, MOUTH_Y, m[0])
    if p.get('glasses'):
        g = rgb(p['glasses'])
        lens = mix(g, rgb('#F6F1E0'), 0.45)
        for ex in EYES:
            for i in range(-1, 5):
                cv.set(ex + i, EYE_Y - 2, g)
                cv.set(ex + i, EYE_Y + 2, shade(g, -0.15))
            for y in range(EYE_Y - 1, EYE_Y + 2):
                cv.set(ex - 1, y, g); cv.set(ex + 4, y, shade(g, -0.15))
            cv.set(ex, EYE_Y - 1, lens)
        cv.set(22, EYE_Y - 1, g); cv.set(23, EYE_Y - 1, g); cv.set(24, EYE_Y - 1, g); cv.set(25, EYE_Y - 1, g)


def hair_layer(cv, p, skin, hair, cloth, trim, rnd, back):
    """back=True draws what falls behind the shoulders, before the body."""
    hs = p.get('hairstyle', 'short')

    def hp(x, y, tag=HR):
        n = -((x - CX) / 11) * 0.85 - ((y - 10) / 12) * 0.5 + (0.22 if (x * 5 + y * 3) % 7 == 0 else 0)
        c = hair[3] if n > 0.55 else hair[2] if n > -0.05 else hair[1] if n > -0.6 else hair[0]
        cv.set(x, y, c, tag)

    def skull_cap(hairline, side_to, extra=1.6):
        for y in range(TOP - 3, side_to + 1):
            for x in range(10, 38):
                dx = (x - CX) / (9 + extra)
                dy = (y - 19) / (12 + extra + 1)
                if dx * dx + dy * dy > 1:
                    continue
                face = cv.tag[y, x] == SK and abs(x - CX) < head_half_width(y, p) - 0.6
                if y <= hairline(x) or not face:
                    hp(x, y)

    if back:
        if hs in ('long', 'bob') or p.get('veil'):
            length = N if hs == 'long' else 33
            for y in range(12, length):
                hw = 11.5 if y < 30 else 11.5 + (y - 30) * 0.15
                if hs == 'bob':
                    hw = 11.5
                for x in range(int(CX - hw), int(CX + hw) + 1):
                    hp(x, y)
        if hs == 'tied':
            for y in range(14, 36):  # tail over the far shoulder, behind
                x = 34 + (y - 14) // 6
                hp(x, y); hp(x + 1, y); hp(x + 2, y)
        if hs == 'braid':
            for y in range(24, N):
                x = 31 + (1 if y % 3 else 0)
                hp(x, y); hp(x + 1, y); hp(x + 2, y)
                if y % 3 == 0:
                    cv.set(x + 1, y, hair[0], HR)
        if p.get('veil'):
            v = ramp(rgb(p['veil']))
            for y in range(TOP - 3, N):
                hw = 12.5 + max(0, y - 28) * 0.35
                for x in range(int(CX - hw), int(CX + hw) + 1):
                    cv.set(x, y, v[2] if x < CX - 4 else v[1] if x < CX + 6 else v[0], CL)
        return

    if hs in ('short', 'long', 'bun', 'braid', 'wild', 'crown', 'fringe', 'tied', 'bob'):
        def hairline(x):
            d = abs(x - CX)
            if hs == 'fringe':
                return 15 if d < 7 else 21
            if hs == 'bob':
                return 13 + (1 if x > CX else 0) if d < 8 else 26
            if hs in ('long',):
                return 11 + (1 if (x // 2) % 2 else 0) if d < 7 else 22
            base = 11 if not p.get('fem') else 12
            return base + (2 if d > 6 else 0) + (1 if x > CX + 2 and hs != 'wild' else 0)
        skull_cap(hairline, 22 if hs != 'short' else 19, extra=2.3 if hs != 'wild' else 3.2)
        if hs == 'fringe':
            for x in range(16, 32, 3):  # strands breaking the fringe line
                cv.set(x, 16, hair[0], HR)
        if hs == 'bob':
            for y in range(14, 32):  # side curtains framing the cheeks
                for x in (14, 15, 16, 31, 32, 33):
                    if y > 18 or abs(x - CX) > 8.5:
                        hp(x, y)
        if hs == 'long':
            for y in range(14, 40):  # locks over the shoulders in front
                for x in (13, 14, 15, 32, 33, 34):
                    if y > 20 or abs(x - CX) > 8.5:
                        hp(x, y)
        if hs == 'wild':
            for x in range(13, 35):
                if (x * 7) % 3:
                    hp(x, TOP - 4 + abs(x - 24) // 4 + rnd.randrange(2))
            for y in range(12, 25):
                hp(12, y); hp(35, y)
                if y % 3 == 0:
                    hp(11, y); hp(36, y)
        if hs == 'bun':
            for y in range(TOP - 8, TOP - 1):
                for x in range(18, 30):
                    if (x - CX) ** 2 / 25 + (y - (TOP - 4.5)) ** 2 / 10 <= 1:
                        hp(x, y)
            for x in range(19, 29):
                cv.set(x, TOP - 2, hair[0], HR)
        if hs == 'tied':
            for x in range(32, 36):
                cv.set(x, 14, trim, HR)
        if hs == 'crown':
            gold = ramp(rgb('#C9A227'))
            for x in range(15, 33):
                cv.set(x, TOP + 1, gold[2], HR)
                cv.set(x, TOP, gold[3] if x < 24 else gold[1], HR)
                if x % 4 == 1:
                    for y in range(TOP - 3, TOP):
                        cv.set(x, y, gold[3] if x < 24 else gold[2], HR)
            cv.set(23, TOP, rgb('#C4453A')); cv.set(24, TOP, rgb('#8C2F39'))
    if hs == 'hood':
        for y in range(TOP - 5, 40):
            for x in range(6, 42):
                dx, dy = (x - CX) / 14, (y - 20) / 19
                inner = ((x - CX) / 9.8) ** 2 + ((y - 21) / 13.5) ** 2
                if dx * dx + dy * dy <= 1 and (inner > 1 or y < 12):
                    c = cloth[3] if x < 14 and y < 20 else cloth[2] if x < 22 else cloth[1] if x < 32 else cloth[0]
                    cv.set(x, y, c, CL)
        for x in range(14, 34):  # the hood shades the brow
            for y in (12, 13, 14):
                if cv.tag[y, x] == SK:
                    cv.set(x, y, skin[0], SK)
    if hs == 'helm':
        metal = ramp(rgb(p.get('helm', '#8C8791')))
        for y in range(TOP - 4, 24):
            for x in range(10, 38):
                dx, dy = (x - CX) / 11, (y - 18) / 15
                if dx * dx + dy * dy <= 1 and (y <= 15 or abs(x - CX) > 7.5):
                    c = metal[3] if x < 18 and y < 11 else metal[2] if x < 24 else metal[1] if x < 31 else metal[0]
                    cv.set(x, y, c, MT)
        for x in range(13, 35):
            cv.set(x, 15, metal[0], MT)
        for y in range(15, 24):  # nasal guard
            cv.set(23, y, metal[2], MT); cv.set(24, y, metal[1], MT)
        cv.set(16, 8, rgb('#F6F1E0'))
    if p.get('veil'):
        v = ramp(rgb(p['veil']))
        for y in range(TOP - 3, 15):  # the veil's band across the brow
            for x in range(N):
                dx, dy = (x - CX) / 12, (y - 19) / 16
                if dx * dx + dy * dy <= 1:
                    cv.set(x, y, v[3] if x < 20 else v[2] if x < 28 else v[1], CL)
        for x in range(13, 35):
            cv.set(x, 14, shade(rgb(p.get('trim', '#2A2730')), -0.1), CL)
        for y in range(15, 34):  # frame down both cheeks
            cv.set(13, y, v[2], CL); cv.set(14, y, v[2], CL)
            cv.set(33, y, v[0], CL); cv.set(34, y, v[0], CL)
    if p.get('horns'):
        h = ramp(rgb('#3A2A30'))
        for i in range(7):
            x1, x2 = 16 - i // 2, 31 + i // 2
            y = TOP + 1 - i
            cv.set(x1, y, h[2], HR); cv.set(x1 + 1, y, h[3], HR)
            cv.set(x2, y, h[1], HR); cv.set(x2 - 1, y, h[0], HR)


F = N * 2  # the finished size


def backdrop(p):
    """Bands of colour, a soft light behind the head, and what falls there."""
    bg_top, bg_low = rgb(p['bg'][0]), rgb(p['bg'][1])
    y, x = np.mgrid[0:F, 0:F]
    bayer = BAYER[y % 4, x % 4]
    steps = np.array([mix(bg_top, bg_low, i / 6) for i in range(7)], float)
    t = y / (F - 1) * 6
    i = t.astype(int)
    f = t - i
    i = np.minimum(6, i + ((f > 0.6) & (bayer < (f - 0.6) * 2.5)))
    px = steps[i]
    halo = np.array(mix(bg_low, rgb(p.get('halo', '#F6E7B0')), 0.5), float)
    d = np.hypot(x / 2 - CX, (y / 2 - 20) * 1.1) / 22
    lit = (d < 1) & (bayer < (1 - d) * 0.8)
    k = np.where(lit, 0.42 * (1 - d) + 0.1, 0)[..., None]
    px = px + (halo - px) * k
    r = random.Random(p['name'] + 'motif')
    motif = p.get('motif')
    for _ in range({'stars': 26, 'embers': 24, 'rain': 30}.get(motif, 0)):
        a, b = r.randrange(F), r.randrange(F // 2 if motif == 'stars' else F - 10)
        if motif == 'stars':
            px[b, a] = rgb('#F6F1E0')
            if r.random() < 0.3 and 0 < a < F - 1 and b:
                for u, v in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    px[b + v, a + u] = mix(tuple(px[b + v, a + u]), rgb('#F6F1E0'), 0.4)
        elif motif == 'embers':
            px[b, a] = rgb(r.choice(('#E07B2E', '#F2B04A', '#B5442E')))
        else:
            px[b:b + 5, a] = shade(bg_low, 0.12)
    return px


def finer(px, tag):
    """Scale2x: twice the pixels, with the stairs on every slope filled."""
    key = (px.astype(int) * (1, 256, 65536)).sum(axis=2)
    pad = np.pad(key, 1, mode='edge')
    up, down, left, right = pad[:-2, 1:-1], pad[2:, 1:-1], pad[1:-1, :-2], pad[1:-1, 2:]
    y, x = np.mgrid[0:N, 0:N]
    src = np.zeros((F, F, 2), int)
    for (dy, dx), a, b, c, d, (sy, sx) in (
            ((0, 0), left, up, down, right, (-1, 0)), ((0, 1), up, right, left, down, (-1, 0)),
            ((1, 0), down, left, right, up, (1, 0)), ((1, 1), right, down, up, left, (1, 0))):
        take = (a == b) & (a != c) & (b != d)
        src[dy::2, dx::2, 0] = np.where(take, np.clip(y + sy, 0, N - 1), y)
        src[dy::2, dx::2, 1] = np.where(take, np.clip(x + sx, 0, N - 1), x)
    return px[src[..., 0], src[..., 1]].astype(float), tag[src[..., 0], src[..., 1]]


def finish(p, cv, frame):
    """The bust on the fine grid, with everything the small one cannot hold."""
    px, tag = finer(cv.px, cv.tag)
    r = random.Random(p['name'] + 'fine')
    y, x = np.mgrid[0:F, 0:F]
    skin = flesh(rgb(SKIN[p.get('skin', 'warm')]))
    hair = ramp(rgb(HAIR[p.get('hair', 'brown')]))
    trim = rgb(p.get('trim', '#C9A227'))
    old, fem, wear, hs = p.get('age') == 'old', p.get('fem'), p.get('wear', 'tunic'), p.get('hairstyle', 'short')

    def dot(a, b, c, k=1.0, on=None):
        a, b = int(a), int(b)
        if 0 <= a < F and 0 <= b < F and tag[b, a] and (on is None or tag[b, a] == on):
            px[b, a] = px[b, a] * (1 - k) + np.array(c, float) * k

    # Skin and cloth: a half tone wherever two tones of one thing meet.
    for part in (SK, CL, MT):
        me = tag == part
        total, count = np.zeros_like(px), np.zeros((F, F))
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            near, there = np.roll(px, (dy, dx), (0, 1)), np.roll(me, (dy, dx), (0, 1))
            close = there & (np.abs(near - px).sum(axis=2) < 130)
            total += near * close[..., None]
            count += close
        soft = me & (count > 0)
        px[soft] = px[soft] * 0.55 + (total[soft] / count[soft][:, None]) * 0.45

    # Hair: strands from the crown down, and a band of shine.
    me = tag == HR
    crown = (CX * 2 + 3, TOP * 2 - 2)
    angle = np.arctan2(x - crown[0], y - crown[1] + 26)
    cap = y < 2 * EYE_Y
    lane = np.where(cap, (angle * 21).round(), ((x + np.sin(y / 5.0 + r.random() * 6) * 1.3) / 1.6).round()).astype(int)
    beard = me & (y > 2 * 24) & (np.abs(x - CX * 2) < 17) & bool(p.get('beard'))
    lane = np.where(beard, ((x + np.sin(y / 2.5) * 1.1) / 1.4).round(), lane).astype(int)
    luck = np.array([r.uniform(-1, 1) for _ in range(509)])
    k = luck[(lane * 7 + np.where(cap, 0, y // 11)) % 509]
    amount = np.where(k > 0.45, 0.24, np.where(k < -0.35, -0.3, 0.0))
    amount = amount + np.where(cap & (np.abs(np.hypot(x - crown[0], (y - crown[1]) * 1.05) - 13) < 2.6) & (x < CX * 2 + 4) & (k > -0.35), 0.2, 0)
    light_, dark_ = np.array(shade(hair[3], 0.09), float), np.array(shade(hair[0], -0.05), float)
    a = np.clip(amount, 0, 1)[..., None], np.clip(-amount, 0, 1)[..., None]
    px[me] = (px + (light_ - px) * a[0] + (dark_ - px) * a[1])[me]
    if hs not in ('bald', 'hood', 'helm') and not p.get('veil'):  # stray hairs on the brow
        for _ in range(5):
            a0, b0 = r.randint(34, 60), r.randint(24, 28)
            for q in range(r.randint(3, 6)):
                dot(a0 + q // 2 * (1 if a0 > 47 else -1), b0 + q, hair[1], 0.55, SK)

    # Eyes, unless something hides them.
    masked = p.get('mask')
    eye = rgb(p.get('eyes', '#3A2A20'))
    felt = p.get('felt')
    ey = EYE_Y * 2
    if frame != 1 and not masked and felt not in ('sad', 'warm') and not p.get('dim_eyes'):
        for n, ex in enumerate(EYES):
            x0 = ex * 2 + 2
            for j in range(4):
                for i in range(4):
                    if (i in (0, 3)) and j == 3:
                        c = shade(eye, -0.06)
                    elif i in (1, 2) and j in (1, 2):
                        c = rgb('#120E16')
                    else:
                        c = shade(eye, (-0.2, -0.04, 0.12, 0.2)[j])
                    dot(x0 + i, ey + j, c)
            dot(x0 + 1, ey, rgb('#FFFFFF')); dot(x0 + 1, ey + 1, rgb('#FFFFFF')); dot(x0 + 3, ey + 3, shade(eye, 0.3), 0.7)
            for i in (-2, -1, 4, 5):  # the lid's shadow on the white
                dot(x0 + i, ey, mix(rgb('#F2EDE0'), skin[0], 0.45))
            dot(x0 + (5 if n == 0 else -2), ey + 1, mix(skin[2], rgb('#C4605A'), 0.5))  # inner corner
    if not masked:
        for n, ex in enumerate(EYES):
            for i in range(8):
                dot(ex * 2 + i, ey - 5 if 1 < i < 6 else ey - 4, skin[1], 0.55, SK)  # the fold above the lid
                if 0 < i < 7:
                    dot(ex * 2 + i, ey + 4, skin[1], 0.6, SK)
            if fem and frame != 1:
                s = -1 if n == 0 else 1
                x1 = ex * 2 - 1 if n == 0 else ex * 2 + 8
                dot(x1, ey - 2, hair[0], 0.8); dot(x1 + s, ey - 3, hair[0], 0.8)
        # Brows are hairs, not bars.
        for n, ex in enumerate(EYES):
            for i in range(0, 8, 2):
                for j in range(-3, 4):
                    yy, xx = BROW_Y * 2 + j, ex * 2 + i + (n ^ (j & 1))
                    if tag[yy, xx] == SK and px[yy, xx].sum() < sum(skin[1]) - 60:
                        px[yy, xx] = px[yy, xx] * 0.72 + np.array(skin[1], float) * 0.28
        # Nose: a lit tip, and two nostrils.
        ny = NOSE_Y * 2
        dot(46, ny - 2, skin[3], 0.8, SK); dot(47, ny - 2, skin[3], 0.8, SK); dot(46, ny - 3, skin[3], 0.6, SK)
        dot(45, ny + 1, shade(skin[0], -0.1), 0.8, SK); dot(50, ny + 1, shade(skin[0], -0.12), 0.8, SK)
        # Lips: light on the lower one, the groove above the upper.
        my = MOUTH_Y * 2
        if frame != 2 and felt in (None, 'stern', 'sad') and not p.get('beard'):
            line = mix(skin[0], rgb('#3A1A24'), 0.45)
            for i in range(43, 52):
                dot(i, my + 1, line, 0.75, SK)
            if p.get('lips') or fem:
                for i in (45, 46, 47):
                    dot(i, my + 3, mix(skin[3], rgb('#E08A86'), 0.5), 0.6, SK)
            dot(47, my - 3, skin[1], 0.5, SK); dot(47, my - 2, skin[1], 0.5, SK)
        if old:
            ink = skin[0]
            for i in range(38, 58):  # the brow
                dot(i, 25 + (i % 7 == 0), ink, 0.4, SK)
                if 41 < i < 55:
                    dot(i, 22 + (i % 5 == 0), ink, 0.32, SK)
            for s, x1 in ((-1, 35), (1, 60)):  # corners of the eyes, and cheeks
                for i in range(3):
                    dot(x1 + s * i, ey - i, ink, 0.45, SK); dot(x1 + s * i, ey + 2 + i, ink, 0.45, SK)
                for i in range(7):
                    dot(47.5 + s * (6 + i * 0.6), ny + 1 + i, ink, 0.42, SK)
        else:
            for i in range(9):  # colour in the cheek
                for x1 in (35, 57):
                    if (i + i // 3) % 2 == 0:
                        dot(x1 + i % 3, 45 + i // 3, mix(skin[2], rgb('#D0605A'), 0.5), 0.28, SK)
    if tag[46, 28] == SK and fem and hs not in ('long', 'hood', 'helm', 'bob') and not p.get('veil'):
        dot(28, 47, trim); dot(29, 47, shade(trim, 0.2)); dot(28, 48, shade(trim, -0.15)); dot(29, 48, trim)

    # Clothes.
    def line(points, c, k, every=1, on=CL):
        n = 0
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            m = int(max(abs(x1 - x0), abs(y1 - y0), 1))
            for i in range(m):
                if n % (every + 1) != every or every == 1 and n % 2 == 0:
                    dot(x0 + (x1 - x0) * i / m, y0 + (y1 - y0) * i / m, c, k, on)
                n += 1

    cloth = ramp(rgb(p.get('cloth', '#3F7D6E')))
    for s in (-1, 1):  # folds falling from the shoulder
        for i in range(4):
            a0 = CX * 2 + s * (17 + i * 6 + r.randint(-1, 1))
            line([(a0, 78 + r.randint(-3, 3)), (a0 - s * 2, 87), (a0 - s * r.randint(2, 5), F)], cloth[0], 0.35, every=9)
            line([(a0 + 1, 80), (a0 - s * 2 + 1, 88), (a0 - s * 3 + 1, F)], cloth[3], 0.22, every=9)
        if wear not in ('armor', 'fur', 'cloak', 'nun'):  # the seam of the sleeve
            line([(CX * 2 + s * 29, 72), (CX * 2 + s * 27, 84), (CX * 2 + s * 27, F)], cloth[0], 0.6, every=9)
            line([(CX * 2 + s * 31, 73), (CX * 2 + s * 29, 84), (CX * 2 + s * 29, F)], mix(cloth[3], trim, 0.35), 0.6)
    me = tag == CL
    weave = ((x // 2 + y) % 3 == 0) & (np.abs(x - CX * 2) > 14) & me
    px[weave] *= 0.955
    if wear in ('tunic', 'apron'):  # an embroidered edge to the neck, and laces
        for i in range(9):
            for s in (-1, 1):
                dot(47.5 + s * (9.5 - i), 72 + i, trim if i % 2 else shade(trim, 0.18), 0.85, CL)
        if wear == 'tunic':
            for i in range(3):
                dot(46 + i % 2, 82 + i * 4, trim); dot(48 - i % 2, 82 + i * 4, trim); dot(47, 83 + i * 4, shade(trim, -0.2))
            line([(47, 80), (47, F)], cloth[0], 0.7, every=9)
    if wear == 'apron':
        a = ramp(rgb('#D3C59B'))
        line([(33, 86), (62, 86)], a[0], 0.7)
        line([(34, 84), (34, F)], a[1], 0.8, every=9)
        for a0, b0 in ((35, 77), (60, 77)):
            dot(a0, b0, rgb('#6E5A3A')); dot(a0, b0 + 1, rgb('#4A3A26'))
        if r.random() < 0.6:  # a mended place
            for i in range(6):
                for j in range(5):
                    dot(52 + i, 89 + j, mix(a[2], cloth[2], 0.45), 1, CL)
            line([(51, 88), (58, 88)], a[0], 0.9); line([(58, 88), (58, F)], a[0], 0.9)
    if wear in ('shirt', 'robe'):
        line([(47, 80), (47, F)], cloth[0], 0.8, every=9)
        if not p.get('tie'):
            for i in range(3):
                dot(48, 80 + i * 6, shade(trim, 0.15), 1, CL); dot(48, 81 + i * 6, shade(trim, -0.2), 1, CL)
    if wear == 'robe':
        for i in range(12):
            dot(41 + i // 2, 70 + i * 2, shade(trim, 0.2), 0.8, CL); dot(54 - i // 2, 70 + i * 2, shade(trim, 0.1), 0.8, CL)
    if wear == 'armor':
        for s in (-1, 1):  # rivets, a second plate, and a scratch or two
            for i in range(5):
                a0 = CX * 2 + s * (22 + i * 4)
                dot(a0, 84, rgb('#E9E4DA'), 0.8, MT); dot(a0, 85, rgb('#3A3642'), 0.7, MT)
            line([(CX * 2 + s * 21, 79), (CX * 2 + s * 40, 81)], rgb('#4A4652'), 0.55, every=9, on=MT)
            line([(CX * 2 + s * 21, 80), (CX * 2 + s * 40, 82)], rgb('#D8D3DC'), 0.35, every=9, on=MT)
            a0 = CX * 2 + s * r.randint(24, 34)
            line([(a0, 74), (a0 + 4, 78)], rgb('#D8D3DC'), 0.6, every=9, on=MT)
        for i in range(3):
            dot(44, 80 + i * 6, trim, 0.9, CL); dot(51, 80 + i * 6, shade(trim, -0.1), 0.9, CL)
    if wear == 'fur':
        for _ in range(260):
            a0, b0 = r.randrange(6, 90), r.randrange(68, 84)
            c = shade(rgb('#B8A68C'), r.choice((-0.2, -0.1, 0.12, 0.18)))
            if tag[b0, a0] == CL and np.abs(px[b0, a0] - np.array(rgb('#B8A68C'))).sum() < 120:
                dot(a0, b0, c, 0.8); dot(a0 + (1 if a0 > 47 else -1), b0 + 1, c, 0.6)
    if wear == 'cloak':
        for i in range(8, 88):  # stitching along the hem
            if i % 3 and not 41 < i < 54:
                dot(i, 76 + int(abs(i / 2 - CX)) // 5 * 2, mix(cloth[3], trim, 0.5), 0.7, CL)
    if hs == 'hood':
        for q in range(0, 64):
            th = q / 63 * math.pi * 1.24 - math.pi * 0.12
            dot(CX * 2 + math.cos(th) * 22.5, 42 - math.sin(th) * 30, mix(cloth[3], trim, 0.4), 0.55 if q % 3 else 0, CL)
    if hs == 'helm':
        for i in range(28, 68, 5):
            dot(i, 31, rgb('#E9E4DA'), 0.8, MT); dot(i, 32, rgb('#3A3642'), 0.7, MT)
    return px, tag


def portrait(p, frame, breath, done={}):
    key = (p['name'], p.get('felt'), frame)
    if key not in done:
        done.clear()
        rnd = random.Random(p['name'])
        cv = Canvas()
        skin = flesh(rgb(SKIN[p.get('skin', 'warm')]))
        hair = ramp(rgb(HAIR[p.get('hair', 'brown')]))
        cloth = ramp(rgb(p.get('cloth', '#3F7D6E')))
        trim = rgb(p.get('trim', '#C9A227'))
        hair_layer(cv, p, skin, hair, cloth, trim, rnd, back=True)
        body(cv, p, cloth, trim, skin, rnd)
        head(cv, p, skin, hair, frame)
        hair_layer(cv, p, skin, hair, cloth, trim, rnd, back=False)
        if p.get('gauntlet') or p.get('hand'):
            hand(cv, p, skin)
        done[key] = finish(p, cv, frame)
    px, tag = done[key]
    out = backdrop(p)
    fig = tag > 0
    y, x = np.mgrid[0:F, 0:F]
    # The far edge catches the light behind; the outline is a dark tint of
    # whatever it goes round.
    px = px.copy()
    rim = np.array(mix(rgb(p['bg'][1]), rgb('#F6E7B0'), 0.55), float)
    edge = fig & ~np.roll(fig, -1, 1) & (y < 72) & (x < F - 1)
    px[edge] = px[edge] * 0.5 + rim * 0.5
    ink = np.array(rgb('#1F1A24'), float)
    line = np.zeros((F, F), bool)
    tint = np.zeros((F, F, 3))
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        by = np.roll(fig, (dy, dx), (0, 1)) & ~fig & ~line
        tint[by] = np.roll(px, (dy, dx), (0, 1))[by]
        line |= by
    line[0] &= fig[1]  # np.roll comes round again at the edges
    px[line] = tint[line] * 0.3 + ink * 0.55
    mask = fig | line
    # Breathing in: the figure rises over the same background, and the
    # bottom rows keep the body to the frame's edge.
    lift = 2 if breath else 0
    if lift:
        out[:-lift][mask[lift:]] = px[lift:][mask[lift:]]
        out[-lift:][mask[-lift:]] = px[-lift:][mask[-lift:]]
    else:
        out[mask] = px[mask]
    return out.clip(0, 255).astype(np.uint8)


# What a face can do besides its own look, in the order the app counts.
MOODS = [None, 'warm', 'sad', 'stern', 'shock']


def sheet(p):
    """Six frames for each mood, in one long row."""
    frames = {}
    for i, m in enumerate(MOODS):
        for f in (0, 1, 2):
            for b in (0, 1):
                frames[i, b, f] = portrait({**p, 'mood': m or p.get('mood', 'calm'), 'felt': m}, f, b)
    im = Image.fromarray(np.concatenate([frames[k] for k in sorted(frames)], axis=1), 'RGB')
    return im.quantize(160, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)


def main():
    cast = json.load(open(os.path.join(HERE, 'cast.json')))
    only = None
    if '--only' in sys.argv:
        only = set(sys.argv[sys.argv.index('--only') + 1].split(','))
    os.makedirs(OUT, exist_ok=True)
    faces = []
    for p in cast:
        if only and p['slug'] not in only:
            continue
        img = sheet(p)
        img.save(os.path.join(OUT, p['slug'] + '.png'), optimize=True)
        faces.append((p['slug'], img))
    print(len(faces), 'portraits')
    if '--sheet' in sys.argv:
        out = sys.argv[sys.argv.index('--sheet') + 1]
        cols, s = 8, 2
        rows = (len(faces) + cols - 1) // cols
        big = Image.new('RGB', (cols * (F * s + 4), rows * (F * s + 4)), (20, 18, 28))
        for i, (_, f) in enumerate(faces):
            big.paste(f.crop((0, 0, F, F)).resize((F * s, F * s), Image.NEAREST),
                      ((i % cols) * (F * s + 4), (i // cols) * (F * s + 4)))
        big.save(os.path.join(out, 'faces.png'))
        strip = Image.new('RGB', (30 * F, min(4, len(faces)) * F))
        for i, (_, f) in enumerate(faces[:4]):
            strip.paste(f, (0, i * F))
        strip.save(os.path.join(out, 'frames.png'))


if __name__ == '__main__':
    main()
