#!/usr/bin/env python3
"""Turns the Blender busts of tool/blender_portraits.py into 64x64 anime
pixel portraits, two frames side by side (eyes open, blink).

  python3 tool/portrait_pixelate.py RAW_DIR [SHEET.png]

The render is shrunk, cut to a few tones per part (cel shading), outlined
along its silhouette and wherever two parts meet (from the _id render),
set on a painted, dithered backdrop, and then given its face: eyes with a
lash line, two-tone iris and catch-light; brows; mouth; blush. Eyes are
painted at the points Blender projected, the far eye narrower when the
head is turned.
"""
import json
import os
import pathlib
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
from anime_portraits import BAYER, Layered, mix, rgb, shade  # noqa: E402

OUT = pathlib.Path(os.environ.get('PORTRAIT_OUT') or
                   pathlib.Path(__file__).resolve().parent.parent / 'assets/images/portraits')
CAST = {p['slug']: p for p in json.load(open(pathlib.Path(__file__).parent / 'cast.json'))}
S = 64


def cel(rgb_arr, mask, ids, skin=None):
    """Two or three flat tones per part: each part's pixels are cut at
    fixed brightness steps, like a cel."""
    out = rgb_arr.copy()
    lum = rgb_arr @ np.array([0.3, 0.55, 0.15])
    for v in np.unique(ids[mask]):
        m = mask & (ids == v)
        if m.sum() < 3:
            continue
        cols = rgb_arr[m]
        l = lum[m]
        mean = cols.mean(axis=0)
        lo, hi = np.percentile(l, 25), np.percentile(l, 80)
        base = cols[(l >= lo) & (l <= hi)].mean(axis=0) if ((l >= lo) & (l <= hi)).any() else mean
        sh = np.array(shade(tuple(int(c) for c in np.clip(base, 0, 255)), -0.14), float)
        if skin is not None and np.abs(base - skin).sum() < 120:
            # skin: a soft rosy shadow, not a hard orange one
            sh = base * 0.82 + np.array((150, 90, 120)) * 0.18
        li = np.array(shade(tuple(int(c) for c in np.clip(base, 0, 255)), 0.12), float)
        t = np.where(l < lo + (hi - lo) * 0.1, 0, np.where(l > hi + 6, 2, 1))
        out[m] = np.choose(t[:, None], [sh, base, li]) if False else np.where(
            (t == 0)[:, None], sh, np.where((t == 2)[:, None], li, base))
    return out


def dot(img, x, y, c):
    x, y = int(round(x)), int(round(y))
    if 0 <= x < S and 0 <= y < S:
        img[y, x] = c


def face(img, a, p, blink):
    fem = p.get('fem')
    old = p.get('age') == 'old'
    mood = p.get('mood', 'calm')
    skin = tuple(p['skin_rgb'])
    eye_c = rgb(p.get('eyes', '#5A3A2A' if p.get('skin') in ('brown', 'deep', 'tan') else '#4A5A7A'))
    lash = (34, 22, 30)
    (lx, ly), (rx, ry) = a['eye_l'], a['eye_r']
    gap = abs(rx - lx)
    far_right = a['yaw'] > 0
    for side, (ex, ey) in ((-1, (lx, ly)), (1, (rx, ry))):
        far = (side > 0) == far_right and abs(a['yaw']) > 8
        w = max(3, round(gap * (0.6 if fem else 0.5) * (0.75 if far else 1.0)))
        h = max(2, round(gap * (0.6 if fem else 0.42)) - (1 if old else 0) - (1 if mood == 'stern' else 0))
        x0, y0 = int(round(ex - w / 2)), int(round(ey - h / 2))
        if p.get('mask'):
            for x in range(x0, x0 + w):
                dot(img, x, ey, (10, 8, 12))
            continue
        if blink:
            for x in range(x0, x0 + w):
                dot(img, x, y0 + h // 2 + (1 if 0 < x - x0 < w - 1 else 0), lash)
            continue
        for y in range(y0, y0 + h):
            for x in range(x0, x0 + w):
                corner = (y == y0 + h - 1) and (x in (x0, x0 + w - 1))
                if corner:
                    continue
                t = (y - y0) / max(1, h - 1)
                iris = abs(x - (x0 + (w - 1) / 2)) <= max(1, w / 2 - 1 + (0 if fem else -0.5))
                if not iris:
                    dot(img, x, y, (240, 236, 232))
                else:
                    c = shade(eye_c, -0.22) if t < 0.34 else (shade(eye_c, 0.18) if t > 0.7 else eye_c)
                    dot(img, x, y, c)
        if not p.get('dim_eyes'):
            cx = x0 + (w - 1) / 2
            dot(img, cx, y0 + h * 0.45, (24, 18, 26))
            dot(img, cx - 1, y0 + 1, (255, 255, 255))
            if fem and h > 3:
                dot(img, cx - 1, y0 + 2, (255, 255, 255))
                dot(img, cx + 1, y0 + h - 2, (250, 240, 236))
        else:
            for y in range(y0, y0 + h):
                for x in range(x0 + 1, x0 + w - 1):
                    dot(img, x, y, (150, 150, 160))
        # lash line on top, winged at the outer corner
        for x in range(x0 - (1 if fem else 0), x0 + w + (1 if fem else 0)):
            dot(img, x, y0 - 1, lash)
            if fem:
                dot(img, x, y0, lash) if x in (x0, x0 + w - 1) else None
        if fem:
            dot(img, x0 + w + 1 if side > 0 else x0 - 2, y0, lash)
        # brow
        by = y0 - 3 - (1 if fem else 0)
        for k in range(w):
            x = x0 + k
            tilt = 0
            if mood == 'stern':
                tilt = (1 if (k > w / 2) == (side < 0) else 0)
            elif mood == 'sad':
                tilt = (-1 if (k > w / 2) == (side < 0) else 0)
            if p.get('hairstyle') != 'hood':
                dot(img, x, by + tilt, shade(tuple(p['hair_rgb']), -0.28))
    if p.get('glasses'):
        g = np.array(rgb(p['glasses']), float)
        for ex, ey in ((lx, ly), (rx, ry)):
            w = round(gap * 0.66)
            for y in range(int(ey - 3), int(ey + 3)):
                for x in range(int(ex - w / 2), int(ex + w / 2) + 1):
                    if 0 <= x < S and 0 <= y < S:
                        img[y, x] = img[y, x] * 0.4 + g * 0.6
                        if (x - y) % 4 == 0:
                            img[y, x] = shade(tuple(int(v) for v in g), 0.25)
            for x in range(int(ex - w / 2), int(ex + w / 2) + 1):
                dot(img, x, ey - 4, (60, 40, 30))
        for x in range(int(lx + gap * 0.31), int(rx - gap * 0.31) + 1):
            dot(img, x, (ly + ry) / 2 - 3, (60, 40, 30))
    if p.get('mask'):
        return
    lip = shade(skin, -0.3)
    mx, my = a['mouth']
    if mood == 'warm':
        for k, dy in ((-2, -1), (-1, 0), (0, 0), (1, 0), (2, -1)):
            dot(img, mx + k, my + dy, lip)
        if fem:
            dot(img, mx, my + 1, (200, 90, 100))
    elif mood == 'wry':
        for k, dy in ((-1, 0), (0, 0), (1, 0), (2, -1)):
            dot(img, mx + k, my + dy, lip)
    elif mood == 'sad':
        for k, dy in ((-2, 1), (-1, 0), (0, 0), (1, 0), (2, 1)):
            dot(img, mx + k, my + dy, lip)
    elif mood == 'stern':
        for k in range(-2, 3):
            dot(img, mx + k, my, lip)
    else:
        for k in range(-1, 2):
            dot(img, mx + k, my, lip)
    if p.get('blush') or (fem and mood in ('warm', 'wry')):
        for cx, cy in (a['cheek_l'], a['cheek_r']):
            for k in range(3):
                dot(img, cx - 1 + k, cy - (k % 2), (236, 140, 150))
    if p.get('freckles'):
        for cx, cy in (a['cheek_l'], a['cheek_r']):
            for dx, dy in ((-1, 1), (1, 1), (0, 2)):
                dot(img, cx + dx, cy + dy, shade(skin, -0.18))
    if p.get('scar'):
        cx, cy = a['cheek_r']
        for k in range(4):
            dot(img, cx - 1 + k, cy - 4 + k, shade(skin, -0.22))
    if p.get('tusks'):
        dot(img, mx - 2, my, (240, 236, 220))
        dot(img, mx + 2, my, (240, 236, 220))


def backdrop(p):
    c = Layered(p.get('bg', ('#2B3350', '#5B6C8C')))
    img = c.px
    rng = np.random.default_rng(sum(map(ord, p['name'])))
    ys, xs = np.mgrid[0:S, 0:S]
    if p.get('halo'):
        d = np.hypot(xs - 32, ys - 24)
        img[(d > 24) & (d < 27) & (BAYER[ys % 4, xs % 4] < 0.6)] = rgb(p['halo'])
    for _ in range(18 if p.get('motif') else 0):
        x, y = int(rng.integers(0, S)), int(rng.integers(0, 44))
        m = p['motif']
        if m == 'stars':
            img[y, x] = (230, 226, 200)
        elif m == 'embers':
            img[y, x] = (240, 140, 60) if rng.random() < 0.6 else (255, 210, 120)
        elif m == 'rain':
            for k in range(3):
                if 0 <= x - k < S and y + k * 2 < S:
                    img[y + k * 2, x - k] = (150, 170, 190)
    return img


def portrait(raw, slug, blink):
    p = CAST[slug]
    a = json.load(open(raw / f'{slug}.json'))
    src = Image.open(raw / f'{slug}.png').convert('RGBA')
    arr = np.asarray(src.resize((S, S), Image.BOX), float)
    rgb_arr, alpha = arr[..., :3], arr[..., 3] / 255
    ids_im = Image.open(raw / f'{slug}_id.png').convert('RGB').resize((S, S), Image.NEAREST)
    ids = (np.asarray(ids_im, int) // 16) @ np.array([256, 16, 1])
    mask = alpha > 0.5
    # un-premultiply the soft edge and lift the colour a little
    rgb_arr = np.clip(rgb_arr / np.maximum(alpha[..., None], 0.3), 0, 255)
    rgb_arr = np.clip((rgb_arr - 128) * 1.12 + 132, 0, 255)
    sub = cel(rgb_arr, mask, ids, np.array(p['skin_rgb'], float))
    img = backdrop(p)
    img[mask] = sub[mask]
    # inner lines where parts meet, drawn on the lower/right part
    for dx, dy in ((1, 0), (0, 1)):
        nb = np.roll(np.roll(ids, -dy, 0), -dx, 1)
        nm = np.roll(np.roll(mask, -dy, 0), -dx, 1)
        edge = mask & nm & (nb != ids)
        tgt = np.roll(np.roll(edge, dy, 0), dx, 1)
        img[tgt] = img[tgt] * 0.62 + np.array((40, 22, 40)) * 0.38
    # silhouette outline
    inside = mask & np.roll(mask, 1, 0) & np.roll(mask, -1, 0) & np.roll(mask, 1, 1) & np.roll(mask, -1, 1)
    sil = mask & ~inside
    img[sil] = img[sil] * 0.45 + np.array((30, 16, 34)) * 0.55
    face(img, a, p, blink)
    return np.clip(img, 0, 255).astype(np.uint8)


def main():
    raw = pathlib.Path(sys.argv[1])
    done = []
    for j in sorted(raw.glob('*.json')):
        slug = j.stem
        if slug not in CAST:
            continue
        sheet = np.concatenate([portrait(raw, slug, False), portrait(raw, slug, True)], axis=1)
        im = Image.fromarray(sheet).quantize(colors=40, method=Image.MEDIANCUT, dither=Image.Dither.NONE)
        im.save(OUT / f'{slug}.png', optimize=True)
        done.append((slug, im.convert('RGB').crop((0, 0, S, S))))
    print(len(done), 'portraits')
    if len(sys.argv) > 2:
        from PIL import ImageDraw
        cols = 8
        big = Image.new('RGB', (cols * 200, -(-len(done) // cols) * 224), (18, 16, 24))
        d = ImageDraw.Draw(big)
        for i, (slug, im) in enumerate(done):
            x, y = i % cols * 200 + 4, i // cols * 224 + 4
            big.paste(im.resize((192, 192), Image.NEAREST), (x, y))
            d.text((x + 2, y + 195), slug, fill=(230, 220, 200))
        big.save(sys.argv[2])


if __name__ == '__main__':
    main()
