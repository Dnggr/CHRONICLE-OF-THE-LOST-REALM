"""Turns Blender renders into finished pixel-art pictures.

Blender renders the land with a clear sky (tool/blender_art.py writes a
<name>.json beside each render with the hour and where the sun or moon
sits). This script:
  1. shrinks the render to 256x144,
  2. grades the land into the hour's mood (moonlit teal, violet dusk,
     ember red...), keeping lit windows and fires warm,
  3. paints a sky behind it: banded gradient dithered at the joins,
     layered pixel clouds lit from the moon or sun, stars, a haloed disk,
  4. frames it with dark foliage silhouettes in the foreground,
  5. cuts the result to a small palette.
A render named <name>_b.png is the second animation frame (guttering
lights); clouds drift a pixel and stars twinkle between frames.

  python3 tool/pixelate.py RAW_DIR [SHEET.png]  ->  assets/images/illustrations/
"""
import json
import pathlib
import sys

import numpy as np
from PIL import Image

OUT = pathlib.Path(__import__('os').environ.get('PIXEL_OUT') or
                   pathlib.Path(__file__).resolve().parent.parent / 'assets/images/illustrations')
W, H = 256, 144


def hexes(*h):
    return np.array([[int(x[i:i + 2], 16) for i in (1, 3, 5)] for x in h], float)


# Each mood: sky ramp (zenith -> horizon), cloud ramp (shadow -> lit),
# land ramp (dark -> light), disk colour, how much of the render's own
# colour survives, and whether stars show.
MOODS = {
    'moon': dict(
        sky=hexes('#0b1f22', '#123236', '#1a4744', '#25605a', '#347a6c', '#4c9a82'),
        cloud=hexes('#0d2528', '#173b3b', '#2a5a52', '#4d8a76', '#86bfa0'),
        land=hexes('#0a0a12', '#141526', '#1f2236', '#2a3a44', '#3a5752', '#527a68', '#7fa88a'),
        disk=hexes('#e6f0b8', '#c6dca0'), keep=0.22, stars=True),
    'day': dict(
        sky=hexes('#3b2a6e', '#5a3d8e', '#8a55a8', '#b56aaa', '#d98aa8', '#f0b0a0'),
        cloud=hexes('#4a3a8a', '#7a5aa8', '#b97ab8', '#e8a0c0', '#ffd6c8'),
        land=hexes('#140f26', '#1f1a3a', '#22304a', '#1f5048', '#2e7046', '#5a9a44', '#9ccc5a'),
        disk=hexes('#fff6c0', '#ffe090'), keep=0.38, stars=False),
    'dusk': dict(
        sky=hexes('#1e1540', '#33205a', '#5a2c6e', '#8c3a6e', '#c8566a', '#f08a5a'),
        cloud=hexes('#2a1a48', '#4a2a62', '#8a3a6a', '#d06a6a', '#ffb070'),
        land=hexes('#0e0a1a', '#1c1430', '#2a2444', '#2c4448', '#3a6648', '#6a8e4e', '#e0a86a'),
        disk=hexes('#fff0b0', '#ffc070'), keep=0.4, stars=False),
    'storm': dict(
        sky=hexes('#141a26', '#1e2836', '#2a3646', '#3a4858', '#50606e', '#6c7c86'),
        cloud=hexes('#161c26', '#222c3a', '#36424e', '#56626c', '#8a96a0'),
        land=hexes('#08090e', '#12151e', '#1c222c', '#28323a', '#38484a', '#526460', '#7a8c84'),
        disk=hexes('#d8e0e0', '#b0bcc0'), keep=0.35, stars=False),
    'ember': dict(
        sky=hexes('#12060c', '#260a14', '#44101a', '#6e1a1c', '#a2301e', '#d8602a'),
        cloud=hexes('#1a080e', '#36101a', '#5e1a1e', '#9a3622', '#e2763a'),
        land=hexes('#070306', '#140810', '#22101a', '#361a20', '#562a26', '#844232', '#c06c40'),
        disk=hexes('#ffd890', '#ff9c50'), keep=0.25, stars=False),
    'hearth': dict(
        sky=hexes('#0a0608', '#0a0608'), cloud=hexes('#0a0608', '#0a0608'),
        land=hexes('#08050a', '#160c14', '#28161c', '#442622', '#6a3c2a', '#9a5e36', '#d89a58'),
        disk=hexes('#ffd890', '#ff9c50'), keep=0.35, stars=False),
}
HOUR_MOOD = {'night': 'moon', 'raid': 'moon', 'day': 'day', 'gold': 'dusk', 'dusk': 'dusk',
             'predawn': 'dusk', 'grey': 'storm', 'rain_dusk': 'storm', 'red': 'ember', 'last': 'ember'}
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], float) / 16


def ramp(colors, t, dither=True, ys=None, xs=None, seam=0.3):
    """Map t in [0,1] onto a list of solid colours. Dithered only in the
    narrow seam between two bands, so gradients read as bands."""
    n = len(colors) - 1
    f = np.clip(t, 0, 1) * n
    i = np.floor(f).astype(int)
    frac = f - i
    if dither:
        th = BAYER[ys % 4, xs % 4]
        # squeeze the dither into the last third of each band
        frac = np.clip((frac - (1 - seam)) / seam, 0, 1)
        i = i + (frac > th)
    else:
        i = i + (frac > 0.5)
    return colors[np.clip(i, 0, n)]


def noise(shape, scale, seed, octaves=4):
    rng = np.random.default_rng(seed)
    h, w = shape
    out = np.zeros(shape)
    amp = 1.0
    for o in range(octaves):
        sy, sx = max(2, int(h / scale * 2 ** o) + 2), max(2, int(w / scale * 2 ** o * 0.35) + 2)
        g = rng.random((sy, sx))
        im = Image.fromarray((g * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
        out += np.asarray(im, float) / 255 * amp
        amp *= 0.5
    return out / (2 - 2 ** (1 - octaves))


def paint_sky(mood, info, seed, shift):
    m = MOODS[mood]
    ys, xs = np.mgrid[0:H, 0:W]
    t = (ys / (H * 0.78)) ** 1.15
    img = ramp(m['sky'], t, ys=ys, xs=xs)
    suns = [s for s in info.get('suns', []) if -0.2 < s[0] < 1.2]
    if suns:
        sx, sy = suns[0][0] * W, (1 - min(suns[0][1], 0.92)) * H
    else:
        sx, sy = W * (0.28 if seed % 2 else 0.72), H * 0.24
    if mood == 'hearth':
        return img, (sx, sy)
    # glow around the disk: concentric dithered rings
    d = np.hypot(xs - sx, (ys - sy) * 1.15)
    glow = np.round(np.clip(1 - d / 70, 0, 1) ** 1.6 * 4) / 4
    ring = ramp(m['sky'], np.clip(t + glow * 0.55, 0, 1), dither=False)
    img = np.where((glow > 0.02)[..., None], ring, img)
    if m['stars'] or info.get('stars'):
        rng = np.random.default_rng(seed + shift)
        for _ in range(70):
            x, y = rng.integers(0, W), rng.integers(0, int(H * 0.6))
            img[y, x] = m['cloud'][-1] if rng.random() < 0.7 else m['disk'][0]
    # clouds: two layers of stretched noise, lit from the disk side
    for layer, (scale, lo, hi, base) in enumerate(((26, 0.56, 0.70, 0.0), (18, 0.6, 0.72, 0.18))):
        n = noise((H, W + 8), scale, seed * 7 + layer)[:, shift + layer: shift + layer + W]
        band = np.exp(-((ys / H - (0.22 + layer * 0.2 + (seed % 3) * 0.05)) / 0.16) ** 2)
        dens = n * (0.55 + 0.6 * band) - base * 0.2
        mask = dens > lo
        # light: denser cores and the side facing the disk are brighter
        up = np.roll(dens, 2, axis=0)
        lit = np.clip((dens - lo) / (hi - lo + 0.12), 0, 1) * 0.6 + (dens > up) * 0.3
        lit += np.clip(1 - np.hypot(xs - sx, ys - sy) / 120, 0, 1) * 0.35
        col = ramp(m['cloud'], np.clip(lit, 0, 1), ys=ys, xs=xs)
        img = np.where(mask[..., None], col, img)
    # the disk itself, with a hard pixel edge and a darker mottle (like a moon)
    r = 9 if mood == 'moon' else 8
    dd = np.hypot(xs - sx, ys - sy)
    disk = dd <= r
    mott = noise((H, W), 4, seed + 99, 2) > 0.58
    img = np.where((disk & ~mott)[..., None], m['disk'][0], img)
    img = np.where((disk & mott)[..., None], m['disk'][1], img)
    return img, (sx, sy)


def aerial(land, depth, mood):
    """Far things take the colour of the sky near the horizon."""
    if depth is None or mood == 'hearth':
        return land
    ys, xs = np.mgrid[0:H, 0:W]
    k = np.clip((depth - 0.12) / 0.6, 0, 1) ** 1.2 * 0.75
    k = np.round(k * 4) / 4  # in steps, like painted planes
    far = MOODS[mood]['sky'][-2]
    return land * (1 - k[..., None]) + far * k[..., None]


def grade(rgb, alpha, mood, raw_rgb):
    m = MOODS[mood]
    ys, xs = np.mgrid[0:H, 0:W]
    lum = (rgb @ np.array([0.3, 0.55, 0.15])) / 255
    lum = np.clip((lum - 0.03) / 0.75, 0, 1) ** 0.85
    mapped = ramp(m['land'], lum, ys=ys, xs=xs, seam=0.12)
    # keep some of the render's own hue so grass stays green, roofs red
    gray = rgb.mean(axis=2, keepdims=True)
    chroma = (rgb - gray) / np.maximum(gray, 8) * mapped.mean(axis=2, keepdims=True) * 1.6
    out = mapped + chroma * m['keep']
    # lit windows and fires stay hot
    r, g, b = raw_rgb[..., 0], raw_rgb[..., 1], raw_rgb[..., 2]
    hot = (r > 215) & (r > b + 130) & (g > 80)
    out[hot] = np.where((g[hot] > 170)[:, None], [[255, 224, 140]], [[240, 120, 60]])
    return out


def foreground(img, mood, seed, sun):
    """Dark leaf clumps and grass in the bottom corners, rim-lit."""
    m = MOODS[mood]
    rng = np.random.default_rng(seed)
    dark, rim = m['land'][0], m['land'][3]
    mask = np.zeros((H, W), bool)
    ys, xs = np.mgrid[0:H, 0:W]
    for side in (0, 1):
        if rng.random() < 0.25:
            continue  # sometimes only one side
        cx0 = -6 if side == 0 else W + 6
        reach = rng.uniform(30, 60)  # how far the bush comes into frame
        lump = noise((H, W), 3, int(rng.integers(1e6)), 2) * 5
        for _ in range(int(rng.integers(18, 30))):
            u = rng.random()  # 0 at the corner, 1 at the tip of the bush
            cx = cx0 + (1 if side == 0 else -1) * u * reach
            cy = H + 4 - (1 - u) * rng.uniform(10, 46) - rng.uniform(0, 8)
            rad = 4 + (1 - u) * rng.uniform(4, 10)
            mask |= np.hypot(xs - cx, (ys - cy) * 1.15) < rad + lump - 2.5
    # grass blades along the bottom edge
    for x in range(W):
        if rng.random() < 0.55:
            h = int(abs(rng.normal(0, 5)) + (6 if (x < 50 or x > W - 50) else 1))
            lean = rng.choice((-1, 0, 1))
            for k in range(h):
                xx = x + (lean * k) // 4
                if 0 <= xx < W:
                    mask[H - 1 - k, xx] = True
    edge = mask & ~np.roll(mask, 1, axis=0)  # top edges catch the light
    facing = edge & ((xs < sun[0]) if sun[0] > W / 2 else (xs > sun[0]))
    img = np.where(mask[..., None], dark, img)
    img = np.where((facing & (rng.random((H, W)) < 0.7))[..., None], rim, img)
    return img


def outline(img, alpha):
    """A dark line where land meets sky: the hard silhouette of the refs."""
    a = alpha > 0.5
    edge = a & ~(np.roll(a, 1, 0) & np.roll(a, -1, 0) & np.roll(a, 1, 1) & np.roll(a, -1, 1))
    img = img.copy()
    img[edge] = img[edge] * 0.55
    return img


def frame(path, info, seed, shift):
    raw = Image.open(path).convert('RGBA')
    small = raw.resize((W, H), Image.BOX)
    arr = np.asarray(small, float)
    rgb, alpha = arr[..., :3], arr[..., 3] / 255
    hot = np.asarray(raw.convert('RGB').resize((W, H), Image.LANCZOS), float)
    mood = 'hearth' if info.get('interior') else HOUR_MOOD.get(info.get('hour', 'day'), 'day')
    sky, sun = paint_sky(mood, info, seed, shift)
    land = grade(rgb, alpha, mood, hot)
    zp = path.with_name(path.stem.replace('_b', '') + '_z.png')
    depth = (np.asarray(Image.open(zp).convert('L').resize((W, H), Image.BOX), float) / 255
             if zp.exists() else None)
    land = aerial(land, depth, mood)
    a = (alpha > 0.5)[..., None]
    img = np.where(a, land, sky)
    img = outline(img, alpha)
    if mood != 'hearth':
        img = foreground(img, mood, seed, sun)
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)), mood


done = []
raw = pathlib.Path(sys.argv[1])
for path in sorted(raw.glob('*.png')):
    if path.stem.endswith(('_b', '_z')):
        continue
    meta = path.with_suffix('.json')
    info = json.loads(meta.read_text()) if meta.exists() else {}
    seed = sum(map(ord, path.stem))
    second = path.with_name(path.stem + '_b.png')
    a, mood = frame(path, info, seed, 0)
    b, _ = frame(second if second.exists() else path, info, seed, 1)
    sheet = Image.new('RGB', (W * 2, H))
    sheet.paste(a, (0, 0))
    sheet.paste(b, (W, 0))
    sheet = sheet.quantize(colors=48, method=Image.MEDIANCUT, dither=Image.Dither.NONE)
    sheet.save(OUT / path.name, optimize=True)
    done.append(sheet.convert('RGB').crop((0, 0, W, H)))
    print(path.name, mood)
if len(sys.argv) > 2:  # contact sheet for looking them over
    cols = 2
    big = Image.new('RGB', (cols * (W * 3 + 4), -(-len(done) // cols) * (H * 3 + 4)), (20, 16, 24))
    for i, im in enumerate(done):
        big.paste(im.resize((W * 3, H * 3), Image.NEAREST), (i % cols * (W * 3 + 4), i // cols * (H * 3 + 4)))
    big.save(sys.argv[2])
