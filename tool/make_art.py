#!/usr/bin/env python3
"""Renders the game's pixel art to PNG.

    python3 tool/make_art.py            # writes assets/images/...
    python3 tool/make_art.py --sheet D  # also writes contact sheets to D

Portraits are 32x32, two frames side by side (eyes open, blink).
Pictures are 160x90, two frames side by side (lights and water move).
Everything is drawn from the descriptions at the bottom of this file, so
a new face or place is one line. Hand-drawn PNGs with the same names and
sizes can replace any output.
"""
import colorsys
import math
import os
import random
import sys

import numpy as np
from PIL import Image

ROOT = os.path.join(os.path.dirname(__file__), '..', 'assets', 'images')
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0


def rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def shade(c, amount):
    """Darker is also bluer and richer, lighter is also warmer: flat
    darkening is what makes pixel art look muddy."""
    h, l, s = colorsys.rgb_to_hls(*(v / 255 for v in c))
    l = max(0.0, min(1.0, l + amount))
    target = 0.75 if amount < 0 else 0.13
    step = ((target - h + 0.5) % 1 - 0.5) * min(1, abs(amount) * 1.6) * 0.35
    h = (h + step) % 1
    s = max(0.0, min(1.0, s + (0.08 if amount < 0 else -0.05)))
    return tuple(int(v * 255) for v in colorsys.hls_to_rgb(h, l, s))


def ramp(c):
    return [shade(c, -0.22), shade(c, -0.11), c, shade(c, 0.10)]


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = np.zeros((h, w, 3), np.uint8)
        self.tag = np.zeros((h, w), np.uint8)  # 0 background, >0 subject

    def set(self, x, y, c, tag=None):
        x, y = int(x), int(y)
        if 0 <= x < self.w and 0 <= y < self.h:
            self.px[y, x] = c
            if tag is not None:
                self.tag[y, x] = tag

    def get(self, x, y):
        return tuple(int(v) for v in self.px[y, x])

    def rect(self, x, y, w, h, c, tag=None):
        for yy in range(int(y), int(y + h)):
            for xx in range(int(x), int(x + w)):
                self.set(xx, yy, c, tag)

    def dither_fill(self, y0, y1, top, low):
        """Vertical two-colour blend with an ordered dither."""
        # Eight solid bands, dithered only where one band meets the next:
        # smooth from a distance, crisp up close.
        bands = [mix(top, low, i / 7) for i in range(8)]
        for y in range(max(0, y0), min(self.h, y1)):
            t = (y - y0) / max(1, y1 - y0 - 1) * 7
            for x in range(self.w):
                i = int(t + (BAYER[y % 4, x % 4] - 0.5) * 0.9 + 0.5)
                self.px[y, x] = bands[max(0, min(7, i))]

    def glow(self, cx, cy, r, c, strength=1.0, only_bg=True):
        """Dithered disc of light, fading out with distance."""
        for y in range(int(cy - r), int(cy + r + 1)):
            for x in range(int(cx - r), int(cx + r + 1)):
                if not (0 <= x < self.w and 0 <= y < self.h):
                    continue
                if only_bg and self.tag[y, x]:
                    continue
                d = math.hypot(x - cx, y - cy) / r
                if d < 1:
                    # Light adds to what is there, in a few clean steps.
                    a = min(1.0, (1 - d) ** 1.6 * strength)
                    a = int(a * 6 + BAYER[y % 4, x % 4] * 0.8) / 6
                    self.px[y, x] = mix(self.get(x, y), c, min(1.0, a))


# ---------------------------------------------------------------- portraits

SKIN = {'fair': '#E8B796', 'warm': '#D9A074', 'tan': '#C08552', 'brown': '#8D5A3B',
        'deep': '#6B4030', 'pale': '#DCCFC8', 'ash': '#A9A3AE', 'orc': '#7C9A5E',
        'demon': '#B5544E'}
HAIR = {'black': '#2B2430', 'brown': '#5A3A28', 'chestnut': '#7A4A2A', 'red': '#A6452C',
        'blond': '#D2A650', 'grey': '#9A96A0', 'white': '#DDD8D0', 'iron': '#6E6A74',
        'straw': '#C7A66A', 'ink': '#1F1A24'}


def portrait(p, blink=False):
    """p is a dict; see CAST below for the keys."""
    cv = Canvas(32, 32)
    bg_top, bg_low = rgb(p['bg'][0]), rgb(p['bg'][1])
    cv.dither_fill(0, 32, bg_top, bg_low)
    # A soft light behind the head lifts the face off the background.
    cv.glow(16, 13, 15, mix(bg_low, rgb(p.get('halo', '#F6E7B0')), 0.55), 0.75)
    rnd = random.Random(p['name'])
    if p.get('motif') == 'stars':
        for _ in range(9):
            cv.set(rnd.randrange(32), rnd.randrange(14), rgb('#F6F1E0'))
    if p.get('motif') == 'embers':
        for _ in range(9):
            cv.set(rnd.randrange(32), rnd.randrange(30), rgb('#E07B2E'))
    if p.get('motif') == 'rain':
        for _ in range(12):
            x, y = rnd.randrange(32), rnd.randrange(28)
            cv.set(x, y, shade(bg_low, 0.12)); cv.set(x, y + 1, shade(bg_low, 0.12))

    skin = ramp(rgb(SKIN[p.get('skin', 'warm')]))
    hair = ramp(rgb(HAIR[p.get('hair', 'brown')]))
    cloth = ramp(rgb(p.get('cloth', '#3F7D6E')))
    trim = rgb(p.get('trim', '#C9A227'))
    young = p.get('age', 'adult') == 'young'
    old = p.get('age', 'adult') == 'old'
    cx, cy = 15.5, 13.5
    rx, ry = (7.2, 8.0) if young else (7.6, 8.7)
    SK, HR, CL = 1, 2, 3

    def lit(x, y, r, base_tag):
        """Pick a ramp step from a light in the upper left."""
        n = -((x - cx) / rx) * 0.75 - ((y - cy) / ry) * 0.45
        return r[3] if n > 0.55 else r[2] if n > -0.25 else r[1] if n > -0.7 else r[0]

    # Shoulders and chest.
    for y in range(24, 32):
        half = 5 + 8.5 * math.sqrt((y - 23) / 8)
        for x in range(int(16 - half), int(16 + half)):
            edge = (x - 16) / half
            c = cloth[3] if edge < -0.55 and y < 28 else cloth[2] if edge < 0.2 else cloth[1] if edge < 0.7 else cloth[0]
            cv.set(x, y, c, CL)
    # Neck, with the chin's shadow across it.
    for y in range(20, 26):
        for x in range(13, 19):
            cv.set(x, y, skin[0] if y < 23 else skin[1] if x > 15 else skin[2], SK)
    style = p.get('wear', 'tunic')
    if style == 'tunic':
        for i in range(3):
            for x in range(14 - 0 + i, 18 - i):
                cv.set(x, 25 + i, skin[1], SK)
            cv.set(13 + i, 25 + i, trim); cv.set(18 - i, 25 + i, trim)
    if style == 'cloak':
        for x in range(8, 24):
            cv.set(x, 25 + abs(x - 16) // 4, cloth[0], CL)
        cv.rect(15, 25, 2, 2, trim, CL); cv.set(15, 25, shade(trim, 0.2))
    if style == 'armor':
        metal = ramp(rgb('#8C8791'))
        for y in range(24, 29):
            for x in range(4, 28):
                if cv.tag[y, x] == CL and abs(x - 16) > 6:
                    cv.set(x, y, metal[3] if x < 9 and y < 26 else metal[2] if x < 16 else metal[1], CL)
        for x in range(11, 21):
            cv.set(x, 25, metal[0], CL)
        cv.set(6, 25, rgb('#F6F1E0'))
    if style == 'fur':
        for x in range(6, 26):
            for y in range(24, 27):
                if rnd.random() < 0.75:
                    cv.set(x, y + abs(x - 16) // 5, shade(rgb('#B8A68C'), rnd.choice([-0.1, 0, 0.1])), CL)
    if style == 'robe':
        for y in range(22, 26):
            cv.set(12, y, cloth[1], CL); cv.set(19, y, cloth[0], CL)
        for x in range(12, 20):
            cv.set(x, 25, trim, CL)
    if style == 'apron':
        for y in range(27, 32):
            for x in range(11, 21):
                cv.set(x, y, rgb('#D3C59B') if x < 17 else rgb('#B8AA82'), CL)
        cv.set(11, 26, rgb('#D3C59B')); cv.set(20, 26, rgb('#B8AA82'))

    # Head.
    for y in range(4, 24):
        for x in range(6, 26):
            dx, dy = (x - cx) / rx, (y - cy) / ry
            # The jaw narrows below the cheekbones.
            if dy > 0.25:
                dx *= 1 + (dy - 0.25) * (0.55 if not p.get('square') else 0.25)
            if dx * dx + dy * dy <= 1:
                cv.set(x, y, lit(x, y, skin, SK), SK)
    for y in (13, 14, 15):  # ears
        if p.get('hairstyle') not in ('long', 'hood', 'helm', 'wild'):
            cv.set(7, y, skin[2], SK); cv.set(24, y, skin[0], SK)
    if p.get('skin') == 'orc':
        cv.set(7, 13, skin[2], SK); cv.set(24, 13, skin[0], SK)
        cv.set(7, 12, skin[3], SK); cv.set(24, 12, skin[1], SK)

    # Face.
    eye = rgb(p.get('eyes', '#3A2A20'))
    ey = 14
    brow = hair[0] if p.get('hairstyle') != 'bald' else skin[0]
    mood = p.get('mood', 'calm')
    for side, ex in ((-1, 12), (1, 18)):
        if blink:
            cv.set(ex, ey, skin[0]); cv.set(ex + 1, ey, skin[0])
        else:
            white = rgb('#F6F1E0') if not p.get('dim_eyes') else skin[3]
            iris = ex + (1 if side < 0 else 0)
            cv.set(ex, ey, white); cv.set(ex + 1, ey, white)
            cv.set(iris, ey, eye)
            lash = shade(hair[0], -0.05) if p.get('hairstyle') != 'bald' else skin[0]
            cv.set(ex, ey - 1, lash); cv.set(ex + 1, ey - 1, lash)  # lash line
            cv.set(ex, ey + 1, skin[1]); cv.set(ex + 1, ey + 1, skin[1])
        by = ey - 3
        inner, outer = (ex + 1, ex) if side < 0 else (ex, ex + 1)
        if mood == 'stern':
            cv.set(inner, by + 1, brow); cv.set(outer, by, brow)
        elif mood == 'sad':
            cv.set(inner, by, brow); cv.set(outer, by + 1, brow)
        else:
            cv.set(ex, by + (1 if young else 0), brow); cv.set(ex + 1, by + (1 if young else 0), brow)
    if p.get('odd_eye'):
        cv.set(19 if not blink else 18, ey, rgb(p['odd_eye'])) if not blink else None
    # Nose: a shadow down the far side and a light on the bridge.
    cv.set(16, 15, skin[1]); cv.set(16, 16, skin[1]); cv.set(16, 17, skin[0]); cv.set(15, 17, skin[1])
    cv.set(15, 15, skin[3])
    lip = mix(skin[1], rgb('#8C2F39'), 0.55 if p.get('lips') else 0.3)
    my = 19
    for x in range(14, 18):
        cv.set(x, my, lip)
    if mood in ('warm', 'wry'):
        cv.set(18, my - 1, lip)
        if mood == 'warm':
            cv.set(13, my - 1, lip)
    if mood in ('sad', 'stern'):
        cv.set(13, my + 1, skin[1]); cv.set(18, my + 1, skin[0])
    cv.set(15, my + 1, skin[1]); cv.set(16, my + 1, skin[1])  # under-lip shadow
    if young or p.get('blush'):
        blush = mix(skin[2], rgb('#C4453A'), 0.3)
        cv.set(11, 17, blush); cv.set(12, 17, blush); cv.set(19, 17, blush); cv.set(20, 17, blush)
    if old:
        for x, y in ((12, 16), (19, 16), (13, 18), (18, 18), (13, 10), (14, 10), (17, 10)):
            cv.set(x, y, skin[1])
    if p.get('freckles'):
        for x, y in ((11, 16), (13, 16), (18, 16), (20, 16), (15, 16)):
            cv.set(x, y, mix(skin[2], rgb('#8A5A2B'), 0.5))
    if p.get('scar'):
        sc = mix(skin[3], rgb('#F2C9C0'), 0.7)
        for i in range(8):
            cv.set(19 + (i // 3), 9 + i, sc)
    if p.get('stubble'):
        for y in range(18, 23):
            for x in range(10, 22):
                if cv.tag[y, x] == SK and (x + y) % 2 == 0 and not (14 <= x <= 17 and y == 19):
                    cv.set(x, y, mix(cv.get(x, y), hair[1], 0.45), SK)
    if p.get('beard'):
        long = p['beard'] == 'long'
        for y in range(18, 27 if long else 23):
            for x in range(9, 23):
                inside = cv.tag[y, x] == SK or (long and y >= 22 and abs(x - 16) < 6 - (y - 22))
                if inside and not (14 <= x <= 17 and y == 19) and (y > 19 or x < 13 or x > 18):
                    cv.set(x, y, hair[3] if x < 12 else hair[2] if x < 17 else hair[1], HR)
        for x in range(13, 19):
            cv.set(x, 18, hair[1], HR)
    if p.get('tusks'):
        cv.set(13, 19, rgb('#F6F1E0')); cv.set(18, 19, rgb('#F6F1E0'))
        cv.set(13, 18, rgb('#F6F1E0')); cv.set(18, 18, rgb('#DDD8D0'))
    if p.get('mask'):
        m = ramp(rgb(p['mask']))
        for y in range(6, 23):
            for x in range(8, 24):
                if cv.tag[y, x] == SK:
                    cv.set(x, y, m[3] if x < 13 else m[2] if x < 18 else m[1], SK)
        for ex in (12, 18):
            cv.set(ex, 14, rgb('#14121C')); cv.set(ex + 1, 14, rgb('#14121C'))
        for y in range(8, 22):
            cv.set(16, y, m[0])

    # Hair, on top of the head.
    hs = p.get('hairstyle', 'short')

    def hair_px(x, y):
        n = -((x - cx) / 9) * 0.8 - ((y - 8) / 9) * 0.5 + (0.18 if (x * 3 + y) % 5 == 0 else 0)
        cv.set(x, y, hair[3] if n > 0.5 else hair[2] if n > -0.1 else hair[1] if n > -0.6 else hair[0], HR)

    if hs in ('short', 'long', 'bun', 'braid', 'wild', 'crown', 'fringe', 'tied'):
        top = 4 if hs != 'wild' else 3
        for y in range(top - 1, 13):
            for x in range(5, 27):
                dx, dy = (x - cx) / (rx + 1.3), (y - cy) / (ry + 1.6)
                if dx * dx + dy * dy > 1:
                    continue
                hairline = 7 + (2 if abs(x - 15.5) > 5 else 0) + (1 if x > 17 and hs != 'fringe' else 0)
                if hs == 'fringe':
                    hairline = 6 if abs(x - 15.5) < 5 else 12
                if y <= hairline or abs(x - cx) > rx - 0.3:
                    hair_px(x, y)
        if hs == 'wild':
            for x in range(7, 25):  # tufts along the crown
                if x % 3 != 0:
                    hair_px(x, 3 + abs(x - 16) // 4)
            for y in range(8, 17):
                hair_px(6, y); hair_px(25, y)
                if y % 3 == 0:
                    hair_px(5, y); hair_px(26, y)
        if hs in ('long', 'braid'):
            for y in range(10, 28):
                w = 2 if y < 20 else 3
                for i in range(w):
                    hair_px(7 - i + (1 if y > 22 else 0), y)
                    if hs == 'long':
                        hair_px(24 + i - (1 if y > 22 else 0), y)
            if hs == 'braid':
                for y in range(12, 30):
                    hair_px(24 + (y % 2), y); hair_px(25, y)
                    if y % 3 == 0:
                        cv.set(24, y, hair[0], HR)
                cv.set(24, 30, trim, HR); cv.set(25, 30, trim, HR)
        if hs == 'bun':
            for y in range(1, 6):
                for x in range(13, 20):
                    if (x - 16) ** 2 / 9 + (y - 3.2) ** 2 / 5 <= 1:
                        hair_px(x, y)
        if hs == 'tied':
            for y in range(8, 14):
                hair_px(24, y); hair_px(25, y + 1)
        if hs == 'crown':
            gold = ramp(rgb('#C9A227'))
            for x in range(9, 23):
                cv.set(x, 6, gold[2], HR); cv.set(x, 5, gold[3] if x < 15 else gold[1], HR)
                if x % 3 == 0:
                    cv.set(x, 4, gold[3], HR); cv.set(x, 3, gold[2], HR)
            cv.set(15, 5, rgb('#C4453A')); cv.set(16, 5, rgb('#8C2F39'))
    if hs == 'hood':
        hood = cloth
        for y in range(2, 26):
            for x in range(4, 28):
                dx, dy = (x - cx) / (rx + 3.2), (y - cy - 1) / (ry + 4.2)
                inner = ((x - cx) / (rx + 0.2)) ** 2 + ((y - cy - 0.6) / (ry + 0.4)) ** 2
                if dx * dx + dy * dy <= 1 and (inner > 1 or y < 8):
                    cv.set(x, y, hood[3] if x < 9 and y < 12 else hood[2] if x < 15 else hood[1] if x < 22 else hood[0], CL)
        for x in range(9, 23):  # the hood shades the brow
            for y in (8, 9, 10):
                if cv.tag[y, x] == SK:
                    cv.set(x, y, skin[0], SK)
    if hs == 'helm':
        metal = ramp(rgb(p.get('helm', '#8C8791')))
        for y in range(3, 13):
            for x in range(6, 26):
                dx, dy = (x - cx) / (rx + 1.2), (y - cy) / (ry + 1.8)
                if dx * dx + dy * dy <= 1 and (y <= 10 or abs(x - cx) > rx - 1.2):
                    cv.set(x, y, metal[3] if x < 11 and y < 8 else metal[2] if x < 16 else metal[1] if x < 21 else metal[0], HR)
        for y in range(10, 17):
            cv.set(16, y, metal[1], HR); cv.set(15, y, metal[2], HR)
        for x in range(7, 25):
            cv.set(x, 10, metal[0], HR)
        cv.set(9, 5, rgb('#F6F1E0'))
    if p.get('horns'):
        h = ramp(rgb('#3A2A30'))
        for i in range(4):
            cv.set(9 - i // 2, 6 - i, h[2], HR); cv.set(22 + i // 2, 6 - i, h[1], HR)
            cv.set(10 - i // 2, 6 - i, h[3], HR); cv.set(23 + i // 2, 6 - i, h[0], HR)
    if p.get('pin'):
        cv.rect(10, 26, 2, 2, rgb(p['pin']), CL); cv.set(10, 26, shade(rgb(p['pin']), 0.2))

    # Outline the figure in a dark tint of what it touches, and catch a
    # rim of the background light down the far side.
    out = cv.px.copy()
    rim = mix(bg_low, rgb('#F6E7B0'), 0.6)
    for y in range(32):
        for x in range(32):
            if cv.tag[y, x]:
                if x + 1 < 32 and not cv.tag[y, x + 1] and y < 24:
                    out[y, x] = mix(cv.get(x, y), rim, 0.55)
                continue
            near = [(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
            for nx, ny in near:
                if 0 <= nx < 32 and 0 <= ny < 32 and cv.tag[ny, nx]:
                    out[y, x] = shade(cv.get(nx, ny), -0.32)
                    break
    cv.px = out
    return cv.px


# ----------------------------------------------------------------- pictures

W, H, HORIZON = 160, 90, 62


class Scene(Canvas):
    def __init__(self, frame, seed):
        super().__init__(W, H)
        self.frame = frame
        self.rnd = random.Random(seed)

    def sky(self, top, mid, low):
        half = HORIZON // 2
        self.dither_fill(0, half, rgb(top), rgb(mid))
        self.dither_fill(half, HORIZON + 2, rgb(mid), rgb(low))

    def stars(self, n=70):
        r = random.Random(5)
        for i in range(n):
            x, y = r.randrange(W), r.randrange(HORIZON - 14)
            bright = (i + self.frame) % 4 != 0
            self.set(x, y, rgb('#F6F1E0') if bright else rgb('#8C8791'))
            if i % 9 == 0 and bright:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    self.set(x + dx, y + dy, rgb('#8C8791'))

    def orb(self, x, y, r, c, halo):
        self.glow(x, y, r * 3.2, rgb(halo), 0.55, only_bg=False)
        self.glow(x, y, r * 1.7, rgb(halo), 1.1, only_bg=False)
        for yy in range(int(y - r), int(y + r + 1)):
            for xx in range(int(x - r), int(x + r + 1)):
                if math.hypot(xx - x, yy - y) <= r:
                    self.set(xx, yy, rgb(c))

    def clouds(self, n, c, lit, y0=6, y1=34):
        r = random.Random(self.rnd.random())
        for _ in range(n):
            cx, cy, w = r.randrange(W), r.randrange(y0, y1), r.randrange(14, 34)
            for i in range(w):
                h = int(1 + 3 * math.sin(math.pi * i / w) + r.random())
                for j in range(h):
                    self.set(cx + i, cy - j, rgb(lit) if j == h - 1 else rgb(c))

    def ridge(self, base, amp, c, seed, pines=0, pine_c=None):
        """A layer of hills. Returns the height at each x for placing things."""
        r = random.Random(seed)
        pts = [r.random() for _ in range(12)]
        top = []
        for x in range(W):
            f = x / W * 9
            i = int(f)
            a, b = pts[i], pts[i + 1]
            t = (1 - math.cos((f - i) * math.pi)) / 2
            top.append(int(base - (a + (b - a) * t) * amp))
        col = rgb(c)
        for x in range(W):
            for y in range(top[x], H):
                self.set(x, y, col)
        if pines:
            pc = rgb(pine_c or c)
            for _ in range(pines):
                x = r.randrange(W)
                h = r.randrange(5, 10)
                for j in range(h):
                    half = j * 0.42
                    for dx in range(int(-half), int(half) + 1):
                        self.set(x + dx, top[x] - h + j + 1, pc)
        return top

    def ground(self, y0, top, low):
        self.dither_fill(y0, H, rgb(top), rgb(low))
        dark = shade(rgb(low), -0.06)
        for _ in range(90):
            x, y = self.rnd.randrange(W), self.rnd.randrange(y0 + 1, H)
            self.set(x, y, dark); self.set(x + 1, y, dark)

    def water(self, y0, sky_low, deep):
        self.dither_fill(y0, H, rgb(sky_low), rgb(deep))
        light = mix(rgb(sky_low), rgb('#F6F1E0'), 0.5)
        r = random.Random(9)
        for _ in range(60):
            x, y = r.randrange(W), r.randrange(y0 + 1, H)
            w = 2 + (y - y0) // 6
            x = (x + self.frame * 3) % W
            for i in range(w):
                self.set(x + i, y, light)

    def fog(self, y, h, c, strength=0.5):
        col = rgb(c)
        for yy in range(y, y + h):
            t = 1 - abs((yy - y) / h * 2 - 1)
            for x in range(W):
                a = int(t * strength * 5 + BAYER[yy % 4, (x + self.frame) % 4]) / 5
                self.set(x, yy, mix(self.get(x, yy), col, min(1.0, a)))

    # Things. `c` is the silhouette colour; windows carry the warmth.
    def window(self, x, y, w=2, h=2, c='#EAD27A'):
        on = rgb(c) if self.frame == 0 else shade(rgb(c), -0.07)
        self.rect(x, y, w, h, on)
        self.glow(x + w / 2, y + h / 2, 7 + self.frame, mix(on, rgb('#E07B2E'), 0.4), 0.42, only_bg=False)
        self.rect(x, y, w, h, on)

    def house(self, x, y, c, w=16, lit=True, smoke=True):
        col, roof = rgb(c), shade(rgb(c), -0.06)
        self.rect(x, y - 7, w, 7, col)
        for i in range(6):
            self.rect(x - 2 + i, y - 8 - i, w + 4 - i * 2, 1, roof)
        self.rect(x + w - 5, y - 15, 2, 5, roof)
        self.rect(x + 2, y - 4, 3, 4, shade(col, -0.1))
        if lit:
            self.window(x + w - 6, y - 5)
        if smoke:
            sm = mix(col, rgb('#C2BEC6'), 0.5)
            for i in range(9):
                sx = x + w - 4 + int(math.sin(i * 0.8 + self.frame) * 2) + i // 2
                self.set(sx, y - 16 - i, sm)
                if i % 2:
                    self.set(sx + 1, y - 16 - i, sm)

    def tower(self, x, y, c, w=9, h=30, lit=True, flag=None):
        col = rgb(c)
        self.rect(x, y - h, w, h, col)
        for i in range(0, w + 2, 2):
            self.rect(x - 1 + i, y - h - 2, 1, 2, col)
        self.rect(x - 1, y - h, w + 2, 1, col)
        for i in range(w // 2 + 2):
            self.rect(x - 1 + i, y - h - 3 - i, w + 2 - i * 2, 1, col) if flag is None else None
        if lit:
            self.window(x + w // 2 - 1, y - h + 6, 2, 3)
        if flag:
            self.rect(x + w // 2, y - h - 10, 1, 9, col)
            for i in range(5):
                self.rect(x + w // 2 + 1, y - h - 10 + (i + self.frame) % 2 + 0, 5 - i // 2, 3, rgb(flag)) if i == 0 else None

    def pine(self, x, y, c, h=14):
        col = rgb(c)
        for j in range(h):
            half = (j % 5 + j * 0.25) * 0.7 + 0.5
            for dx in range(int(-half), int(half) + 1):
                self.set(x + dx, y - h + j, col)
        self.rect(x, y, 1, 2, col)

    def dead_tree(self, x, y, c, h=16):
        col = rgb(c)
        r = random.Random(x * 7 + y)

        def branch(bx, by, ang, ln, depth):
            for i in range(int(ln)):
                self.set(bx + math.cos(ang) * i, by - math.sin(ang) * i, col)
                if depth == 0:
                    self.set(bx + math.cos(ang) * i + 1, by - math.sin(ang) * i, col)
            ex, ey = bx + math.cos(ang) * ln, by - math.sin(ang) * ln
            if depth < 3:
                branch(ex, ey, ang + 0.5 + r.random() * 0.3, ln * 0.65, depth + 1)
                branch(ex, ey, ang - 0.5 - r.random() * 0.3, ln * 0.65, depth + 1)

        branch(x, y, math.pi / 2, h * 0.45, 0)

    def tree(self, x, y, c, lit):
        col, hi = rgb(c), rgb(lit)
        self.rect(x, y - 6, 2, 6, shade(col, -0.1))
        for dy in range(-16, -4):
            for dx in range(-7, 8):
                if (dx / 7) ** 2 + ((dy + 10) / 6) ** 2 <= 1:
                    self.set(x + dx, y + dy, hi if dx < -1 and dy < -10 and (dx + dy) % 2 == 0 else col)

    def tent(self, x, y, c, lit=True):
        col = rgb(c)
        for j in range(10):
            self.rect(x - j, y - 10 + j, j * 2 + 1, 1, col)
        self.rect(x, y - 13, 1, 3, col)
        if lit:
            warm = rgb('#E07B2E') if self.frame == 0 else rgb('#C9A227')
            for j in range(5):
                self.rect(x - j // 2, y - 5 + j, j + 1, 1, warm)
            self.glow(x, y - 2, 8, mix(warm, col, 0.3), 0.35, only_bg=False)

    def ship(self, x, y, c, sail):
        col, sl = rgb(c), rgb(sail)
        bob = self.frame
        y += bob
        for j in range(4):
            self.rect(x + j, y - 4 + j, 22 - j * 2, 1, col)
        self.rect(x + 10, y - 22, 1, 18, col)
        for j in range(14):
            w = int(3 + 6 * math.sin(math.pi * j / 14))
            self.rect(x + 11, y - 21 + j, w, 1, sl if j % 4 else shade(sl, -0.1))
            self.rect(x + 10 - w // 2, y - 21 + j, w // 2, 1, shade(sl, -0.12))
        for i in range(10):  # reflection
            if (i + self.frame) % 2 == 0:
                self.rect(x + 3 + i, y + 2 + i % 3, 3, 1, shade(col, 0.1))

    def pillar(self, x, y, h, c, broken=False):
        col = rgb(c)
        self.rect(x, y - h, 4, h, col)
        self.rect(x, y - h, 1, h, shade(col, 0.1))
        if not broken:
            self.rect(x - 1, y - h - 2, 6, 2, col)
        else:
            self.set(x + 3, y - h, self.get(x + 6, max(0, y - h - 3)))
            self.set(x + 2, y - h, self.get(x + 6, max(0, y - h - 3)))
        self.rect(x - 1, y - 1, 6, 1, col)

    def figure(self, x, y, c, cloak=None, kneel=False):
        col = rgb(c)
        if kneel:
            self.rect(x, y - 5, 2, 2, col); self.rect(x - 1, y - 3, 4, 3, col)
            return
        self.rect(x, y - 9, 2, 2, col)
        self.rect(x - 1, y - 7, 4, 4, rgb(cloak) if cloak else col)
        self.set(x - 2, y - 5 + self.frame, rgb(cloak) if cloak else col)
        self.rect(x, y - 3, 1, 3, col); self.rect(x + 1 + 0, y - 3, 1, 3, col)

    def door(self, x, y, c):
        col = rgb(c)
        self.rect(x - 2, y - 40, 20, 40, col)
        self.rect(x - 4, y - 42, 24, 3, col)
        self.rect(x + 7, y - 38, 3 + self.frame, 38, rgb('#0B0A10'))
        self.set(x + 5, y - 20, rgb('#C9A227'))
        for i in range(4):
            self.rect(x - 6 - i * 3, y - 1 - i, 28 + i * 6, 1, shade(col, -0.05 * i))

    def dragon(self, x, y, c):
        col = rgb(c)
        flap = self.frame * 2
        body = [(0, 0, 26, 3), (24, -2, 8, 3), (30, -4, 6, 3), (-10, 1, 12, 2), (-18, 2, 9, 1)]
        for dx, dy, w, h in body:
            self.rect(x + dx, y + dy, w, h, col)
        for i in range(16):
            self.rect(x + 4 + i, y - 2 - i + flap * i // 16, 14 - i * 0.8, 1, col)
            self.rect(x + 2 - i // 2, y - 1 - i // 2 + flap * i // 24, 6, 1, col)
        self.set(x + 34, y - 3, rgb('#E07B2E'))

    def wagon(self, x, y, c, cover='#D3C59B'):
        col = rgb(c)
        self.rect(x, y - 5, 16, 3, col)
        for j in range(6):
            w = int(6 + 8 * math.sin(math.pi * (j + 1) / 7))
            self.rect(x + 8 - w // 2, y - 6 - j, w, 1, rgb(cover) if j else shade(rgb(cover), -0.1))
        for wx in (x + 2, x + 11):
            self.rect(wx, y - 2, 3, 3, col); self.set(wx + 1, y - 1, shade(col, 0.2))

    def post(self, x, y, c):
        col = rgb(c)
        self.rect(x, y - 16, 2, 16, col)
        self.rect(x - 6, y - 15, 9, 3, col); self.rect(x, y - 10, 9, 3, col)

    def well(self, x, y, c):
        col = rgb(c)
        self.rect(x, y - 4, 9, 4, col); self.rect(x, y - 11, 1, 7, col); self.rect(x + 8, y - 11, 1, 7, col)
        for i in range(4):
            self.rect(x - 1 + i, y - 12 - i, 11 - i * 2, 1, col)

    def book(self, x, y):
        wood = rgb('#4A3220')
        self.rect(x + 6, y - 8, 4, 8, wood); self.rect(x + 3, y - 1, 10, 1, wood)
        self.rect(x - 1, y - 14, 18, 7, rgb('#1F1A24'))
        self.rect(x, y - 13, 7, 5, rgb('#E8DCB8')); self.rect(x + 9, y - 13, 7, 5, rgb('#D3C59B'))
        for i in range(4):
            self.rect(x + 1, y - 12 + i, 5 - i % 2, 1, rgb('#8C8791')) if i % 2 == 0 else None
        self.glow(x + 8, y - 12, 20 + self.frame * 2, rgb('#EAD27A'), 0.32)
        self.rect(x, y - 13, 7, 5, rgb('#F6F1E0')); self.rect(x + 9, y - 13, 7, 5, rgb('#E8DCB8'))
        self.rect(x + 1, y - 12, 5, 1, rgb('#8C8791')); self.rect(x + 1, y - 10, 4, 1, rgb('#8C8791'))
        self.rect(x + 10, y - 12, 5, 1, rgb('#8C8791'))


def picture(name, frame):
    s = Scene(frame, name)
    INK = '#14121C'
    if name == 'prologue_start':
        s.sky('#0B0A14', '#1B1830', '#3A2E58'); s.stars(90)
        s.orb(34, 18, 6, '#F6F1E0', '#5B6C8C')
        s.ridge(60, 16, '#1A1626', 1, pines=14)
        s.ground(HORIZON, '#16131E', '#0E0C14')
        s.book(72, 80)
        s.figure(104, 82, INK, cloak='#2B3350')
    elif name == 'chapter1_harvest_intro':
        s.sky('#7FB0CC', '#BFD8D8', '#F2E3B0'); s.clouds(6, '#E8E4D4', '#FFFFFF')
        s.orb(128, 20, 5, '#FFF6D8', '#F2E3B0')
        s.ridge(56, 14, '#8FB08A', 2); s.ridge(62, 9, '#6E9460', 3, pines=6, pine_c='#55784C')
        s.ground(HORIZON + 4, '#D6B84A', '#A8862C')
        for x in range(0, W, 3):  # the sick wheat, in rows, with gaps
            if (x * 7) % 11 > 2:
                s.rect(x, 70 + (x % 5), 1, 4, rgb('#8A7A2A'))
        s.house(24, 72, '#5A4632'); s.tree(56, 72, '#3F7D4A', '#7CB25E')
        s.dead_tree(118, 76, '#4A3A2A', 18); s.figure(96, 84, '#3A2A20', cloak='#8C2F39')
    elif name == 'event1_toll_trouble':
        s.sky('#4E5664', '#7A8088', '#B4B0A4'); s.clouds(9, '#5E6470', '#8A8E94', 2, 30)
        s.ridge(58, 12, '#5E6E62', 4); s.ground(HORIZON, '#5A4E3C', '#3A3024')
        s.rect(0, 74, W, 5, rgb('#4A3E2E'))  # the road
        s.tower(112, 76, '#2E2A30', 10, 34, flag='#8C2F39')
        s.rect(86, 60, 2, 16, rgb('#2E2A30')); s.rect(86, 62, 28, 2, rgb('#8C2F39'))
        s.wagon(40, 78, '#2E2620'); s.wagon(14, 79, '#2E2620', '#B8AA82')
        s.figure(74, 79, '#1F1A24', cloak='#3F7D6E'); s.figure(92, 78, '#1F1A24')
        s.fog(60, 10, '#8A8E94', 0.35)
    elif name == 'event2_envoy':
        s.sky('#2A2444', '#8C3F5A', '#F0A050'); s.orb(132, 54, 7, '#FFD890', '#F0A050')
        s.clouds(5, '#5C3A5E', '#F0A050', 10, 36)
        s.ridge(52, 20, '#3A2E48', 5, pines=18); s.ridge(64, 8, '#241C2C', 6)
        s.ground(HORIZON + 6, '#2A2228', '#18141C')
        for x, y in ((20, 80), (44, 76), (66, 82), (92, 77)):
            s.tent(x, y, '#18141C')
        s.rect(118, 52, 1, 26, rgb('#18141C')); s.rect(119, 52 + frame, 8, 5, rgb('#8C2F39'))
        s.figure(108, 82, '#0E0C12', cloak='#18141C')
    elif name == 'event3_empty_ground':
        s.sky('#8A8C90', '#C4BEB0', '#EADCB8'); s.clouds(5, '#A8A69E', '#D8D2C2')
        s.orb(80, 24, 6, '#F6F1E0', '#EADCB8')
        s.ridge(60, 10, '#9A9484', 7); s.ground(HORIZON, '#6E6658', '#4A443A')
        for i, (x, h, b) in enumerate(((30, 30, False), (48, 34, False), (66, 14, True), (86, 36, False), (104, 10, True), (122, 28, False))):
            s.pillar(x, 78 + i % 2, h, '#2A2428', b)
        for x in (58, 76, 96):
            s.set(x, 80, rgb('#8C2F39')); s.set(x + 1, 80, rgb('#C9A227'))  # offerings
        s.figure(78, 84, '#1F1A24', kneel=True); s.fog(66, 12, '#C4BEB0', 0.3)
    elif name == 'dragon_smoke':
        s.sky('#1E1620', '#6A2A30', '#F08A3A'); s.clouds(7, '#3A2228', '#8C3A30', 4, 30)
        s.glow(60, 58, 34, rgb('#FFC860'), 0.6, only_bg=False)
        top = s.ridge(50, 22, '#2A1C22', 8, pines=22); s.ridge(66, 8, '#160F14', 9, pines=8)
        for i in range(30):  # the high forest burning
            x = 30 + (i * 37) % 70
            s.set(x, top[x] - (i + frame) % 4, rgb('#FFC860')); s.set(x, top[x] + 1, rgb('#E07B2E'))
        s.dragon(84, 22 + frame, '#0E0A10')
        s.ground(74, '#160F14', '#0A070A'); s.house(18, 84, '#0A070A')
        s.figure(64, 86, '#0A070A', cloak='#0A070A')
    elif name == 'event4_cough':
        s.sky('#2E343C', '#4A525A', '#70767A'); s.clouds(10, '#3A4048', '#5A6068', 2, 34)
        s.ridge(60, 8, '#3E4844', 10); s.ground(HORIZON, '#343A30', '#1E221C')
        s.rect(0, 76, W, 4, rgb('#2A2C24'))
        s.house(60, 76, '#14161A', 26); s.window(66, 70)
        s.rect(88, 62, 1, 6, rgb('#14161A')); s.rect(89, 62, 4, 4, rgb('#0B0A10'))  # the black cloth
        s.wagon(100, 79, '#14161A'); s.dead_tree(26, 78, '#14161A', 20); s.dead_tree(140, 80, '#14161A', 16)
        s.fog(68, 12, '#70767A', 0.4)
    elif name == 'event5_kings_health':
        s.sky('#241E3C', '#6A3458', '#D8704A'); s.clouds(6, '#3E2A4A', '#C4603F', 8, 34)
        s.orb(26, 50, 6, '#FFD890', '#D8704A')
        s.ridge(58, 10, '#2E2440', 11); s.ground(HORIZON + 8, '#1A1420', '#100C14')
        for x, h in ((40, 30), (58, 44), (74, 52), (92, 40), (108, 28)):
            s.tower(x, 72, '#160F1C', 11, h, lit=(h != 44))
        s.rect(34, 62, 92, 12, rgb('#160F1C'))
        for x in range(36, 124, 9):
            s.window(x, 66, 1, 2)
        s.rect(78, 14, 3, 4, rgb('#0B0A10'))  # the felted bell
        for x in (8, 20, 132, 146):
            s.house(x, 82, '#100C14', 12, lit=(x % 3 == 0), smoke=False)
    elif name == 'event6_strange_sails':
        s.sky('#6A9CC0', '#B8D4D8', '#F2E8C8'); s.clouds(5, '#E4E8E0', '#FFFFFF')
        s.orb(30, 16, 5, '#FFFFFF', '#F2E8C8')
        s.ridge(60, 6, '#7E98AC', 12)
        s.water(HORIZON, '#B8D4D8', '#2B5578')
        s.ship(20, 72, '#1A1420', '#8C2F39'); s.ship(70, 68, '#1A1420', '#8C2F39'); s.ship(118, 76, '#1A1420', '#A63A3A')
        s.rect(0, 84, 30, 6, rgb('#C8B88A')); s.figure(12, 86, '#2A2228', cloak='#3F7D6E')
    elif name == 'event7_omens':
        s.sky('#07060C', '#14101E', '#2A1A30'); s.stars(40)
        s.ridge(58, 12, '#100C16', 13, pines=10); s.ground(HORIZON, '#0C0A10', '#060508')
        s.house(64, 78, '#060508', 22, smoke=False)
        s.dead_tree(30, 80, '#060508', 22); s.dead_tree(122, 80, '#060508', 18)
        for x in (10, 22, 138, 150):
            s.house(x, 84, '#060508', 10, lit=False, smoke=False)
        s.fog(64, 14, '#2A1A30', 0.45)
        s.figure(108, 84, '#060508')
    elif name == 'event8_revealed':
        s.sky('#07060C', '#3A1420', '#8C2F39'); s.clouds(6, '#1A0C14', '#5A1E2A', 4, 30)
        s.ridge(60, 6, '#120A10', 14)
        for x, h in ((10, 30), (28, 22), (124, 26), (142, 34)):
            s.tower(x + (h % 3), 70, '#120A10', 9, h, lit=False)
        s.ground(HORIZON + 6, '#1A1218', '#0A070A')
        s.door(71, 76, '#3A343C')
        for i in range(34):
            x = 4 + (i * 53) % 150
            if not 60 < x < 100:
                s.figure(x, 78 + (i * 7) % 10, '#07060C', kneel=True)
        s.figure(79, 88, '#07060C', cloak='#3F7D6E')
    elif name in ('event8_survived', 'event7_survival_coda'):
        s.sky('#5A8AB4', '#F0C890', '#FFE8B0'); s.clouds(6, '#F0D8C0', '#FFF4DC', 10, 40)
        s.orb(40 if name.endswith('coda') else 118, 54, 7, '#FFF8E0', '#FFE8B0')
        s.ridge(56, 14, '#8FAE8A', 15); s.ridge(64, 8, '#5E8A58', 16, pines=8, pine_c='#4A7448')
        s.ground(HORIZON + 6, '#6E9E50', '#4A7A3C')
        if name.endswith('coda'):
            s.house(78, 78, '#3A2E28', 20); s.tree(118, 80, '#3F7D4A', '#8CC46A'); s.well(50, 82, '#3A2E28')
        else:
            s.tower(30, 74, '#4A4450', 10, 26, lit=False); s.tree(70, 78, '#3F7D4A', '#8CC46A')
            s.rect(96, 76, 64, 3, rgb('#C8B88A'))
        s.figure(110, 84, '#2A2228', cloak='#3F7D6E')
    elif name == 'road_crossroads':
        s.sky('#78AACC', '#C0DCD8', '#F4E8C0'); s.clouds(5, '#EAE8DC', '#FFFFFF')
        s.orb(134, 16, 5, '#FFF8E0', '#F4E8C0')
        s.ridge(56, 12, '#8AAE86', 17); s.ridge(63, 7, '#64905A', 18, pines=7, pine_c='#4E7A4A')
        s.ground(HORIZON + 5, '#74A455', '#4E7E3E')
        s.rect(0, 80, W, 4, rgb('#C8B88A')); s.rect(76, 67, 5, 23, rgb('#C8B88A'))
        s.house(104, 76, '#4A3A2E', 22); s.tree(22, 78, '#3F7D4A', '#8CC46A'); s.tree(140, 80, '#356E42', '#7CB25E')
        s.well(48, 79, '#3A2E28'); s.post(84, 80, '#3A2A1E')
        s.figure(68, 86, '#2A2228', cloak='#3F7D6E')
    elif name.startswith('arena_'):
        kind = name[6:]
        if kind == 'road':
            s.sky('#78AACC', '#C0DCD8', '#F4E8C0'); s.clouds(4, '#EAE8DC', '#FFFFFF')
            s.ridge(52, 12, '#8AAE86', 21); s.ridge(60, 8, '#64905A', 22, pines=9, pine_c='#4E7A4A')
            s.ground(64, '#C8B88A', '#A89868')
        elif kind == 'wild':
            s.sky('#3A4458', '#6E7C84', '#B8B8A4'); s.clouds(6, '#4A5462', '#8A9098', 2, 28)
            s.ridge(48, 18, '#3E5244', 23, pines=20); s.ridge(60, 8, '#26362C', 24, pines=10)
            s.ground(64, '#3E4A36', '#262E22'); s.fog(56, 10, '#8A9098', 0.3)
        elif kind == 'coast':
            s.sky('#6A9CC0', '#B8D4D8', '#F2E8C8'); s.clouds(4, '#E4E8E0', '#FFFFFF')
            s.water(52, '#B8D4D8', '#2B5578'); s.ship(110, 58, '#1A1420', '#8C2F39')
            s.ground(64, '#D8C898', '#B8A474')
        else:  # night
            s.sky('#07060C', '#14101E', '#3A1A30'); s.stars(40)
            s.ridge(52, 12, '#100C16', 25, pines=12); s.dead_tree(20, 66, '#060508', 22); s.dead_tree(140, 66, '#060508', 18)
            s.ground(64, '#18121C', '#0A080C'); s.fog(56, 10, '#3A1A30', 0.35)
    return s.px


def sheet(frames):
    return Image.fromarray(np.concatenate(frames, axis=1), 'RGB')


def P(name, **k):
    k['name'] = name
    k.setdefault('bg', ('#2B3350', '#5B6C8C'))
    return k


WARM, COLD, HEARTH = ('#4A3220', '#C9862E'), ('#1F2A44', '#5B6C8C'), ('#3A1E1A', '#B5542E')
GREEN, DUSK, GREY = ('#1E3A34', '#5E9A7E'), ('#2A1E3C', '#8C4A6A'), ('#3A3A40', '#8C8791')
SEA, NIGHT, COURT = ('#1E3A5A', '#7EB0C8'), ('#0B0A14', '#2B2A4A'), ('#3A1420', '#A63A3A')

CAST = [
    # The people who speak most, by the name used on their dialogue lines.
    P('Hendrik', skin='tan', hair='white', hairstyle='fringe', beard='short', age='old', mood='warm', cloth='#7A5230', wear='apron', bg=HEARTH),
    P('Mira', skin='warm', hair='chestnut', hairstyle='tied', mood='wry', freckles=True, blush=True, cloth='#A6452C', wear='apron', eyes='#3A5A30', bg=WARM),
    P('Tovin', skin='warm', hair='chestnut', hairstyle='wild', age='young', mood='warm', freckles=True, cloth='#5E9A7E', bg=WARM),
    P('Aldous', skin='fair', hair='grey', hairstyle='short', beard='short', age='old', mood='stern', cloth='#5B6C8C', wear='armor', eyes='#4A5A70', bg=COLD),
    P('Once-Ser Aldous', skin='ash', hair='grey', hairstyle='short', beard='short', age='old', mood='sad', cloth='#2E2733', wear='armor', dim_eyes=True, bg=NIGHT, motif='stars'),
    P('Iska', skin='brown', hair='black', hairstyle='tied', mood='stern', scar=False, cloth='#55604A', wear='cloak', trim='#8C8791', bg=NIGHT, motif='stars'),
    P('Wren', skin='fair', hair='straw', hairstyle='braid', age='young', mood='calm', freckles=True, cloth='#6A5038', wear='cloak', trim='#8C2F39', eyes='#4A6A80', bg=GREEN),
    P('Pip', skin='fair', hair='straw', hairstyle='wild', age='young', mood='warm', cloth='#8C8060', bg=GREEN),
    P('Ilse', skin='fair', hair='straw', hairstyle='bun', age='old', mood='sad', cloth='#5E5E6E', bg=HEARTH),
    P('Dagna', skin='tan', hair='iron', hairstyle='bun', age='old', mood='stern', cloth='#4E6A4A', wear='cloak', pin='#3F9D6E', bg=GREEN),
    P('Joss', skin='warm', hair='brown', hairstyle='short', age='young', mood='sad', stubble=True, cloth='#6E6258', bg=GREY, motif='rain'),
    P('Karr', skin='tan', hair='black', hairstyle='tied', mood='wry', scar=True, lips=True, cloth='#8C2F39', wear='armor', trim='#C9A227', bg=WARM),
    P('Ruddock', skin='warm', hair='red', hairstyle='short', beard='short', mood='calm', cloth='#7A5230', wear='armor', square=True, bg=WARM),
    P('Quill', skin='pale', hair='brown', hairstyle='fringe', mood='calm', cloth='#6A5A8C', wear='robe', bg=DUSK),
    P('Halvern', skin='fair', hair='iron', hairstyle='short', mood='stern', square=True, stubble=True, cloth='#2E3A5A', wear='armor', bg=COURT),
    P('Ysolde', skin='pale', hair='black', hairstyle='bun', age='old', mood='stern', lips=True, cloth='#3A1E4A', wear='robe', trim='#C9A227', bg=COURT),
    P('Corenna', skin='pale', hair='black', hairstyle='long', mood='sad', lips=True, cloth='#5A3A6E', wear='robe', trim='#C9A227', eyes='#4A4A7A', bg=DUSK),
    P('King Aldric', skin='pale', hair='white', hairstyle='crown', beard='long', age='old', mood='sad', cloth='#8C2F39', wear='fur', bg=COURT),
    P('Elowen', skin='pale', hair='white', hairstyle='bun', age='old', mood='stern', cloth='#1F1A24', wear='robe', trim='#C2BEC6', bg=COURT),
    P('Tobias', skin='fair', hair='blond', hairstyle='short', mood='wry', cloth='#3F7D6E', wear='robe', bg=COURT),
    P('Wexler', skin='fair', hair='white', hairstyle='fringe', age='old', mood='calm', cloth='#8C2F39', wear='robe', bg=COURT),
    P('Maren', skin='tan', hair='grey', hairstyle='long', age='old', mood='stern', cloth='#2B5578', wear='cloak', trim='#C2BEC6', bg=SEA),
    P('Torvald', skin='warm', hair='blond', hairstyle='wild', beard='long', mood='warm', square=True, cloth='#7A5230', bg=SEA),
    P('Reyva', skin='deep', hair='black', hairstyle='helm', helm='#B08A3A', mood='sad', cloth='#8C2F39', wear='armor', bg=SEA),
    P('Yssa', skin='brown', hair='black', hairstyle='hood', mood='calm', cloth='#C2BEC6', bg=GREY, motif='rain'),
    P('Nella', skin='fair', hair='red', hairstyle='bun', mood='stern', cloth='#4A6A5A', wear='apron', bg=GREY),
    P('Fen', skin='tan', hair='iron', hairstyle='short', stubble=True, age='old', mood='sad', square=True, cloth='#4A443A', bg=GREY, motif='rain'),
    P('Orin', skin='brown', hair='black', hairstyle='short', stubble=True, mood='calm', cloth='#C2BEC6', wear='apron', bg=GREY),
    P('Threska', skin='pale', hair='white', hairstyle='braid', mood='stern', scar=True, cloth='#5B6C8C', wear='fur', eyes='#5A7A9A', bg=COLD),
    P('Mara', skin='warm', hair='grey', hairstyle='bun', age='old', mood='stern', cloth='#6A4A3A', bg=GREY),
    P('Yeva', skin='tan', hair='brown', hairstyle='braid', mood='stern', cloth='#8A5A2B', wear='cloak', bg=WARM),
    P('Petra', skin='fair', hair='blond', hairstyle='bun', mood='wry', lips=True, cloth='#3B5B8C', wear='robe', trim='#C9A227', bg=WARM),
    P('Tamsin', skin='warm', hair='red', hairstyle='wild', age='young', mood='warm', freckles=True, cloth='#8A5A2B', bg=WARM),
    P('Sorne', skin='ash', hair='grey', hairstyle='hood', mood='calm', cloth='#3A343C', bg=NIGHT),
    P('Tilde', skin='warm', hair='brown', hairstyle='braid', age='young', mood='sad', cloth='#5B6C8C', bg=HEARTH, motif='embers'),
    P('Saoirse', skin='fair', hair='red', hairstyle='long', mood='wry', lips=True, cloth='#3F7D6E', wear='cloak', eyes='#3A6A4A', bg=GREEN),
    P('Corwin', skin='warm', hair='brown', hairstyle='short', mood='sad', stubble=True, cloth='#5E5E6E', bg=GREY),
    P('Tollkeeper', skin='tan', hair='black', hairstyle='hood', mood='stern', stubble=True, cloth='#4A3220', bg=GREY),
    P('Ferrick', skin='warm', hair='white', hairstyle='fringe', age='old', mood='wry', stubble=True, cloth='#8C8060', bg=WARM),
    P('Bram', skin='warm', hair='brown', hairstyle='short', beard='short', mood='calm', square=True, cloth='#6A5038', wear='apron', bg=HEARTH),
    P('Nan', skin='fair', hair='white', hairstyle='bun', age='old', mood='warm', cloth='#3A343C', bg=COURT),
    P('Bettina', skin='warm', hair='chestnut', hairstyle='bun', mood='stern', cloth='#6E6258', wear='apron', bg=GREY),
    P('Herald Unbound', skin='ash', hairstyle='hood', mask='#C2BEC6', cloth='#14121C', bg=('#07060C', '#3A1420'), motif='embers', halo='#8C2F39'),
    P('Standard-Bearer', skin='ash', hair='black', hairstyle='short', age='young', mood='sad', cloth='#2E2733', wear='armor', bg=('#07060C', '#3A1420')),
    # Faces the player can choose for their own hero.
    P('p_swordsman', skin='warm', hair='brown', hairstyle='short', stubble=True, mood='stern', cloth='#5B6C8C', wear='armor', bg=COLD),
    P('p_archer', skin='tan', hair='black', hairstyle='tied', mood='calm', cloth='#3F7D6E', wear='cloak', bg=GREEN),
    P('p_mage', skin='pale', hair='white', hairstyle='long', mood='calm', cloth='#5A3A6E', wear='robe', eyes='#5A7A9A', bg=DUSK, motif='stars'),
    P('p_rogue', skin='brown', hair='black', hairstyle='hood', mood='wry', cloth='#2E2733', bg=NIGHT),
    P('p_noble', skin='fair', hair='blond', hairstyle='long', mood='calm', lips=True, cloth='#8C2F39', wear='robe', trim='#C9A227', bg=COURT),
    P('p_beast', skin='tan', hair='chestnut', hairstyle='wild', beard='short', mood='stern', square=True, cloth='#6A5038', wear='fur', bg=GREEN),
    P('p_mystic', skin='deep', hair='ink', hairstyle='bun', mood='calm', lips=True, cloth='#2B3350', wear='robe', trim='#C2BEC6', bg=NIGHT, motif='stars'),
    P('p_wanderer', skin='warm', hair='chestnut', hairstyle='tied', mood='warm', freckles=True, cloth='#3F7D6E', wear='cloak', bg=WARM),
    P('p_orc', skin='orc', hair='black', hairstyle='tied', tusks=True, mood='stern', square=True, cloth='#7A5230', wear='fur', eyes='#C9A227', bg=HEARTH),
    P('p_demon', skin='demon', hair='ink', hairstyle='long', horns=True, mood='wry', cloth='#2E2733', wear='cloak', trim='#E07B2E', eyes='#EAD27A', bg=('#14101E', '#6A2A30'), motif='embers', halo='#E07B2E'),
]

PICTURES = ['prologue_start', 'chapter1_harvest_intro', 'event1_toll_trouble', 'event2_envoy',
            'event3_empty_ground', 'dragon_smoke', 'event4_cough', 'event5_kings_health',
            'event6_strange_sails', 'event7_omens', 'event8_revealed', 'event8_survived',
            'event7_survival_coda', 'road_crossroads',
            'arena_road', 'arena_wild', 'arena_coast', 'arena_night']


def slug(name):
    return name.lower().replace(' ', '_').replace('-', '_')


def main():
    for sub in ('portraits', 'illustrations'):
        os.makedirs(os.path.join(ROOT, sub), exist_ok=True)
    faces = []
    for p in CAST:
        img = sheet([portrait(p), portrait(p, blink=True)])
        img.save(os.path.join(ROOT, 'portraits', slug(p['name']) + '.png'))
        faces.append(img.crop((0, 0, 32, 32)))
    scenes = []
    for name in PICTURES:
        img = sheet([picture(name, 0), picture(name, 1)])
        img.save(os.path.join(ROOT, 'illustrations', name + '.png'))
        scenes.append(img.crop((0, 0, W, H)))
    print(len(faces), 'portraits,', len(scenes), 'pictures')
    if '--sheet' in sys.argv:
        out = sys.argv[sys.argv.index('--sheet') + 1]
        cols = 8
        big = Image.new('RGB', (cols * 34 * 4, ((len(faces) + cols - 1) // cols) * 34 * 4), (20, 18, 28))
        for i, f in enumerate(faces):
            big.paste(f.resize((128, 128), Image.NEAREST), ((i % cols) * 136 + 4, (i // cols) * 136 + 4))
        big.save(os.path.join(out, 'faces.png'))
        for n in range(0, len(scenes), 6):
            big = Image.new('RGB', (2 * 484, 3 * 274), (20, 18, 28))
            for i, f in enumerate(scenes[n:n + 6]):
                big.paste(f.resize((480, 270), Image.NEAREST), ((i % 2) * 484 + 2, (i // 2) * 274 + 2))
            big.save(os.path.join(out, f'scenes{n // 6}.png'))


if __name__ == '__main__':
    main()
