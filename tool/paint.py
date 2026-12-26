"""Paints over a raw render before it is cut down to pixels: what a 3D set
does not give by itself.

The depth picture (NAME_z.png) says how far off everything is, so this can
tell the sky from the hills and a person from the wall behind them:

  sky     big lit clouds, a sun with a glow or a moon with a face
  air     far things fade towards the colour of the horizon
  edges   a dark line round what stands in front, a bright one on the side
          that faces the light
  light   lamps and fires spill, low suns throw shafts through trees
  colour  shadows go to blue, light goes to gold
  frame   tufts of grass, close and dark, where the ground is green
"""
import json
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 480, 270
FAR = 195.0


def mix(a, b, t):
    return a + (b - a) * t


def soft(a, r):
    """Blur of one plane or of three."""
    if a.ndim == 3:
        return np.stack([soft(a[..., i], r) for i in range(a.shape[2])], axis=2)
    small = Image.fromarray(a.astype(np.float32)).resize((W // 2, H // 2), Image.BOX)
    k = np.exp(-0.5 * (np.arange(-int(r * 1.5), int(r * 1.5) + 1) / (r / 2)) ** 2)
    k /= k.sum()
    b = np.pad(np.asarray(small), len(k) // 2, mode='edge')
    b = np.apply_along_axis(np.convolve, 1, b, k, 'valid')
    b = np.apply_along_axis(np.convolve, 0, b, k, 'valid')
    return np.asarray(Image.fromarray(b.astype(np.float32)).resize((W, H), Image.BILINEAR))


def moved(a, dx, dy):
    """[a] as seen from a pixel (dx, dy) away, edges held."""
    ys = np.clip(np.arange(H) + dy, 0, H - 1)
    xs = np.clip(np.arange(W) + dx, 0, W - 1)
    return a[ys][:, xs]


def heap(r, cx, base, w, h):
    """Circles of one cumulus: broad below, towers above."""
    out = []
    for _ in range(int(16 + w / 5)):
        t = r.uniform(-1, 1)
        tall = h * (1 - abs(t) ** 1.7) * r.uniform(0.25, 1)
        size = max(3, h * r.uniform(0.17, 0.4) * (1.15 - abs(t) * 0.6))
        out.append((cx + t * w, base - tall + size * 0.3, size))
    return out


def clouds(r, sky, horizon, light, bright, heavy):
    """Colour and cover of the clouds, on the grid of final pixels."""
    w, h = W // 2, H // 2
    top, low = sky[2].mean(axis=0), sky[max(3, int(horizon) - 6)].mean(axis=0)
    glow = np.clip(low * 1.3 + 0.05, 0, 1)
    lit = mix(glow, np.array([1.0, 0.98, 0.93]), (0.42 if heavy else 0.9) if bright else 0.2)
    mid, dark = mix(top, low, 0.72), mix(top, low, 0.3) * (0.95 if bright else 0.82)
    if bright:
        mid, dark = mix(mid, lit, 0.62), mix(dark, np.array([0.7, 0.76, 0.94]), 0.6)
    tones = np.stack([dark, mix(dark, mid, 0.6), mid, mix(mid, lit, 0.6), lit])
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    colour, cover = np.zeros((h, w, 3)), np.zeros((h, w))
    hz = horizon / 2
    banks = [(r.uniform(0, w), hz * r.uniform(0.92, 1.02), r.uniform(30, 70), hz * r.uniform(0.14, 0.26), 0.6) for _ in range(6)]
    side = r.choice((0.2, 0.8))
    banks += [(w * side, hz * 0.84, w * 0.27, hz * 0.68, 1.0), (w * (1 - side) + r.uniform(-20, 20), hz * 0.5, w * 0.17, hz * 0.3, 0.9)]
    if heavy:
        banks += [(w * r.uniform(0, 1), hz * r.uniform(0.2, 0.5), w * 0.3, hz * 0.3, 0.9) for _ in range(4)]
    lx, ly = light
    for cx, base, cw, ch, full in banks:
        best = np.full((h, w), -1e9, np.float32)
        shade = np.zeros((h, w), np.float32)
        for x, y, s in heap(r, cx, base, cw, ch):
            d2 = (xx - x) ** 2 + ((yy - y) * 1.12) ** 2
            inside = d2 < s * s
            up = np.sqrt(np.maximum(0, s * s - d2)) + (y - base + ch) * 0.35
            win = inside & (up > best)
            best[win] = up[win]
            vx, vy = lx * w - x, ly * h - y
            n = max(1.0, math.hypot(vx, vy))
            lean = ((xx - x) * vx + (yy - y) * vy) / (n * s) * 0.42 + (y - yy) / s * 0.32
            shade[win] = lean[win]
        rough = np.random.default_rng(int(cx * 7 + base)).normal(0, 1, (h // 3 + 1, w // 3 + 1))
        shade += np.repeat(np.repeat(rough, 3, axis=0), 3, axis=1)[:h, :w] * 0.07  # not so many soap bubbles
        on = (best > -1e8) & (yy < base + 1)
        fade = np.clip((base - yy) / max(3, ch * 0.45), 0, 1)
        level = np.clip((shade * 0.8 + 0.66) * 4 * (0.4 + 0.6 * fade), 0, 4).round().astype(int)
        k = full * np.clip(0.25 + fade * 1.3, 0, 1)[..., None] * on[..., None]
        colour = colour * (1 - k) + tones[level] * k
        cover = cover * (1 - k[..., 0]) + k[..., 0]
    big = lambda a: np.repeat(np.repeat(a, 2, axis=0), 2, axis=1)
    return big(colour), big(cover)[..., None]


def orb(img, sky, sun, bright):
    """A sun with a glow, or a moon with seas and a halo."""
    x, y, size, *c = sun
    x, y, s = x * W, (1 - y) * H, max(9.0, size * W)
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.hypot(xx // 2 * 2 - x, yy // 2 * 2 - y)
    c = np.array(c) / max(c) if c else np.ones(3)
    blue = c[2] > 0.72
    halo = np.exp(-d / (s * 1.8)) * (0.35 if blue or bright else 0.75) + np.exp(-d / (s * 7)) * (0.06 if bright else 0.16 if blue else 0.4)
    warm = mix(c, np.array([1, 0.95, 0.85]), 0.35)
    img = 1 - (1 - img) * (1 - np.clip(halo, 0, 1)[..., None] * warm * sky)
    face = np.ones((H, W, 3)) * (mix(warm, np.ones(3), 0.6))
    if blue and not bright:
        for dx, dy, q in ((-0.3, -0.2, 0.34), (0.28, 0.1, 0.26), (-0.05, 0.42, 0.22), (0.35, -0.4, 0.15), (-0.5, 0.25, 0.14)):
            face[np.hypot(xx - x - dx * s, yy - y - dy * s) < q * s] *= (0.84, 0.86, 0.92)
        face[(xx - x) * 0.7 + (yy - y) * 0.7 > s * 0.62] *= (0.8, 0.83, 0.92)
    return np.where((d < s)[..., None] & (sky > 0.5), face, img)


def shafts(img, sky, sun, strength):
    """Light smeared away from the sun, seen where something stands in it."""
    x, y = sun[0] * W, (1 - sun[1]) * H
    src = (img.mean(axis=2) * sky[..., 0])[::2, ::2]
    h, w = src.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    total = np.zeros_like(src)
    for i in range(28):
        k = 1 - i / 28 * 0.75
        u = np.clip(x / 2 + (xx - x / 2) * k, 0, w - 1).astype(int)
        v = np.clip(y / 2 + (yy - y / 2) * k, 0, h - 1).astype(int)
        total += src[v, u] * (1 - i / 40)
    total /= 28
    near = np.exp(-np.hypot(xx - x / 2, yy - y / 2) / (w * 0.55))
    ray = np.repeat(np.repeat(total * near, 2, axis=0), 2, axis=1)[..., None]
    c = np.array(sun[3:6]) / max(sun[3:6]) if len(sun) > 3 else np.ones(3)
    return 1 - (1 - img) * (1 - np.clip(ray * strength * (1 - sky * 0.8), 0, 0.6) * mix(c, np.ones(3), 0.2))


def frame(img, r, ink):
    """Tufts of grass along the foot of the picture, dark, as if we stood
    behind them. None where the ground is not green."""
    foot = img[int(H * 0.8):].reshape(-1, 3)
    green = float(((foot[:, 1] > foot[:, 0] * 1.04) & (foot[:, 1] > foot[:, 2] * 1.12)).mean())
    if green < 0.35:
        return img
    lay = Image.new('L', (W // 2, H // 2), 0)
    d = ImageDraw.Draw(lay)
    w, h = lay.size
    for side in (0, 0, 0, 1, 1, 1, None, None):  # tufts, tall towards the corners
        cx = r.uniform(0.2, 0.8) * w if side is None else abs(side * w - r.uniform(-4, 34))
        high = r.uniform(3, 6) if side is None else r.uniform(9, 19)
        for _ in range(9 if side is None else 15):
            x = cx + r.gauss(0, 5)
            tall = high * r.uniform(0.45, 1.1)
            lean = (x - cx) * 0.55 + r.uniform(-1, 1)
            d.polygon([(x - 1, h), (x + 1, h), (x + lean, h - tall)], fill=255)
            if r.random() < 0.16 and side is not None:
                d.ellipse([x + lean - 1, h - tall - 2, x + lean + 1, h - tall + 1], fill=255)
    m = np.asarray(lay.resize((W, H), Image.NEAREST), np.float32)[..., None] / 255
    return img * (1 - m * 0.94) + ink * m * 0.94


def paint(raw, name):
    """The two frames, painted, as pictures 480 wide."""
    first, second = raw / f'{name}.png', raw / f'{name}_b.png'
    deep = np.asarray(Image.open(raw / f'{name}_z.png').convert('I;16'), np.float32) / 65535 * FAR
    info = json.loads((raw / f'{name}.json').read_text())
    inside = info['interior']
    out = []
    skyish = (deep > FAR * 0.995) & (not inside)
    sky = skyish.astype(np.float32)[..., None]
    logs = np.log(np.maximum(deep, 0.5))
    # Without single blades of grass, or every one would get an outline.
    v = np.stack([moved(logs, dx, dy) for dx in (-2, 0, 2) for dy in (-2, 0, 2)])
    logs = np.median(v, axis=0)
    # What is decided about a picture (is it bright? where is the lamp?) is
    # decided once, by its first frame. A frame that chose for itself could
    # tip over a limit, and white clouds went purple with every flicker.
    once = {}
    for path in (first, second if second.exists() else first):
        r = random.Random(name)
        img = np.asarray(Image.open(path).convert('RGB').resize((W, H)), np.float32) / 255
        suns = [s for s in info['suns'] if s[2] > 0]
        horizon = 0
        if sky.mean() > 0.03:
            cols = np.where(skyish.any(axis=0), H - 1 - skyish[::-1].argmax(axis=0), 0)
            horizon = float(np.percentile(cols[cols > 0], 70))
            tint = img[max(0, int(horizon) - 8):int(horizon) + 1][skyish[max(0, int(horizon) - 8):int(horizon) + 1]]
            tint = tint.mean(axis=0) if len(tint) else img[skyish].mean(axis=0)
            bright = once.setdefault('bright', float(img[skyish].mean()) > 0.42)
            tint = once.setdefault('tint', tint)
            far = np.clip((deep - 18) / 140, 0, 1)[..., None] ** 0.8 * (1 - sky)
            img = mix(img, np.broadcast_to(tint, img.shape), far * 0.36)
            sun = suns[0] if suns else [0.2, 1.2]
            colour, cover = clouds(r, img, max(40.0, horizon), (sun[0], 1 - sun[1]), bright, info['hour'] in ('grey', 'rain_dusk'))
            if suns:
                img = orb(img, sky, sun, bright)
            img = mix(img, colour, cover * sky * (0.95 if bright else 0.8))
            if suns and -0.2 < sun[0] < 1.2 and sun[1] > 0.3:
                img = shafts(img, sky, sun, 1.0 if bright else 0.55)
        # Where the light comes from: the lamps if any, else the sun.
        hot = np.clip((img[..., 0] - img[..., 2] - 0.3) * 2, 0, 1) * np.clip((img.max(axis=2) - 0.72) * 4, 0, 1) * (1 - sky[..., 0])
        lamps = once.setdefault('lamps', bool(hot.sum() > 25))
        cx = once['cx'] if 'cx' in once else float((hot.sum(axis=0) * np.arange(W)).sum() / hot.sum()) if lamps else (suns[0][0] * W if suns else W * 0.2)
        gold = np.array([1.0, 0.78, 0.45]) if lamps else mix(np.array(suns[0][3:6]), np.ones(3), 0.3) if suns and len(suns[0]) > 5 else np.array([1.0, 0.95, 0.85])
        # Edges of what stands in front.
        near = (deep < 34)[..., None]
        ahead = lambda dx, dy: np.clip((moved(logs, dx, dy) - logs - 0.1) * 6, 0, 1)
        line = np.maximum.reduce([ahead(2, 0), ahead(-2, 0), ahead(0, -2)])[..., None] * near
        img = img * (1 - 0.42 * line)
        to = np.where(np.arange(W)[None, :] < cx, 1.0, 0.0)
        rim = (to * ahead(2, 0) + (1 - to) * ahead(-2, 0)) + 0.6 * ahead(0, -2)
        once['cx'] = cx
        lum = once.setdefault('lum', float(np.median(img)))
        img = img + np.clip(rim, 0, 1)[..., None] * near * gold * (0.34 if lum < 0.4 else 0.24)
        # A lit room is bright by its lamp and dim in its corners.
        if lamps and lum < 0.5:
            pool = np.zeros((H, W))
            for s in (30, 80):
                k = soft(hot, s)
                pool += k / max(k.max(), 1e-4) / 2
            img = img * (0.6 + 0.62 * pool[..., None] ** 0.6 if inside else 0.9 + 0.28 * pool[..., None] ** 0.6)
        # Lamps spill.
        spill = img * hot[..., None]
        img = 1 - (1 - np.clip(img, 0, 1)) * (1 - np.clip(soft(spill, 6) * 0.55 + soft(spill, 24) * 0.9, 0, 0.75))
        # Blue shadow, gold light.
        g = img.mean(axis=2, keepdims=True)
        dark, lit = np.clip(1 - g * 2.4, 0, 1), np.clip(g * 1.7 - 0.7, 0, 1)
        k = 1.0 if inside or lum < 0.3 else 0.6
        img = img * (1 + k * dark * np.array([-0.16, -0.04, 0.3])) + k * dark * np.array([0.006, 0.008, 0.04])
        img = img * (1 + (1 - sky) * lit * np.array([0.06, 0.02, -0.08]))
        g = img.mean(axis=2, keepdims=True)
        img = np.clip(g + (img - g) * 1.16, 0, 1)
        yy, xx = np.mgrid[-1:1:H * 1j, -1:1:W * 1j]
        edge = np.clip((xx ** 2 * 0.8 + yy ** 2 * 0.7) - 0.5, 0, 1)[..., None]
        img = img * (1 - edge * (0.5 if inside else 0.26))
        if not inside:
            ink = img[int(H * 0.8):].mean(axis=(0, 1)) * np.array([0.36, 0.5, 0.62]) + np.array([0.02, 0.045, 0.06])
            img = frame(img, r, ink)
        out.append(Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)))
    return out
