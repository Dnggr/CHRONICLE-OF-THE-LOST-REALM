"""Cuts renders that kept their own sky (SKY=1 tool/blender_art.py) down to
the 240x135 two-frame pictures the game ships.

  python3 tool/shrink.py RAW_DIR [name ...]  ->  assets/images/illustrations/

They were 160x90 in 32 colours once. Too few of either: a face had no room
for eyes, and a room lit by a fire came out in one orange, blue window and
all. Now the palette is picked by how different colours look, not only by
how much of the picture they fill, so small things keep theirs.
"""
import pathlib
import sys

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

OUT = pathlib.Path(__file__).resolve().parent.parent / 'assets/images/illustrations'
W, H = 240, 135
COLOURS = 72


def grade(im):
    """Even light first, then crisp: strong lamps are held back, dark
    corners lifted, and every edge drawn a little harder."""
    a = np.asarray(im, np.float32) / 255
    light = a.max(axis=2, keepdims=True)
    # Where a lamp has pushed a colour to the top, bring it down whole.
    a = a * np.where(light > 0.72, (0.72 + (light - 0.72) * 0.72) / np.maximum(light, 1e-4), 1)
    lum = float(np.median(a.mean(axis=2)))
    a = a ** (0.82 if lum < 0.14 else 0.92 if lum < 0.24 else 1.0)
    im = Image.fromarray((a.clip(0, 1) * 255).astype(np.uint8))
    im = ImageEnhance.Color(ImageEnhance.Contrast(im).enhance(1.16)).enhance(1.22)
    return im.filter(ImageFilter.UnsharpMask(radius=1.1, percent=85, threshold=2))


def palette(sheet):
    """Half the colours by area, half by how far they are from those."""
    by_area = sheet.quantize(COLOURS // 2, method=Image.Quantize.MEDIANCUT, kmeans=1)
    chosen = np.array(by_area.getpalette()[:COLOURS // 2 * 3], np.float32).reshape(-1, 3)
    small = np.asarray(sheet.resize((W, H // 2), Image.BOX), np.float32).reshape(-1, 3)
    weigh = np.array([0.7, 1.0, 0.8], np.float32)
    near = np.min(((small[:, None] - chosen[None]) * weigh) ** 2 @ np.ones((3, 1), np.float32), axis=1)[:, 0]
    while len(chosen) < COLOURS:
        pick = small[near.argmax()]
        group = small[((small - pick) ** 2).sum(axis=1) < 500]
        new = group.mean(axis=0)
        chosen = np.vstack([chosen, new])
        near = np.minimum(near, (((small - new) * weigh) ** 2).sum(axis=1))
        near[((small - pick) ** 2).sum(axis=1) < 1] = 0
    p = Image.new('P', (1, 1))
    p.putpalette([int(v) for v in chosen.flatten()] + [0] * (768 - COLOURS * 3))
    return p


def cut(raw, name, out=OUT):
    first, second = raw / f'{name}.png', raw / f'{name}_b.png'
    sheet = Image.new('RGB', (W * 2, H))
    for i, path in enumerate((first, second if second.exists() else first)):
        im = Image.open(path).convert('RGB').resize((W, H), Image.BOX)
        sheet.paste(grade(im), (i * W, 0))
    # Shipped as plain RGB, like the rest.
    sheet.quantize(palette=palette(sheet), dither=Image.Dither.NONE).convert('RGB').save(out / f'{name}.png', optimize=True)


if __name__ == '__main__':
    raw = pathlib.Path(sys.argv[1])
    for name in sys.argv[2:] or [p.stem for p in sorted(raw.glob('*.png')) if not p.stem.endswith(('_b', '_z'))]:
        cut(raw, name)
        print(name)
