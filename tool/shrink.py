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

from paint import paint

OUT = pathlib.Path(__file__).resolve().parent.parent / 'assets/images/illustrations'
W, H = 240, 135
COLOURS = 88


def grade(im, lum=None):
    """Even light first, then crisp: strong lamps are held back, dark
    corners lifted, and every edge drawn a little harder."""
    a = np.asarray(im, np.float32) / 255
    light = a.max(axis=2, keepdims=True)
    # Where a lamp has pushed a colour to the top, bring it down whole.
    a = a * np.where(light > 0.72, (0.72 + (light - 0.72) * 0.72) / np.maximum(light, 1e-4), 1)
    lum = float(np.median(a.mean(axis=2))) if lum is None else lum
    a = a ** (0.82 if lum < 0.14 else 0.92 if lum < 0.24 else 1.0)
    im = Image.fromarray((a.clip(0, 1) * 255).astype(np.uint8))
    im = ImageEnhance.Color(ImageEnhance.Contrast(im).enhance(1.16)).enhance(1.22)
    return im.filter(ImageFilter.UnsharpMask(radius=1.1, percent=85, threshold=2)), lum


def steady(first, second):
    """The second frame, with what the whole room does held back. A flame may
    gutter; a tent that goes dark and bright again twice a second is a
    strobe."""
    a, b = (np.asarray(im, np.float32) for im in (first, second))
    # Colour by colour: held back by brightness alone, an orange tent that
    # dims comes out grey.
    change = Image.fromarray((b - a + 128).clip(0, 255).astype(np.uint8))
    wide = np.asarray(change.filter(ImageFilter.BoxBlur(14)), np.float32) - 128
    b = b - wide * np.maximum(0, 1 - 7 / np.maximum(np.abs(wide), 1e-3))
    return Image.fromarray(b.clip(0, 255).astype(np.uint8))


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
    sheet = Image.new('RGB', (W * 2, H))
    first, second = (im.resize((W, H), Image.BOX) for im in paint(raw, name))
    first, lum = grade(first)
    sheet.paste(first, (0, 0))
    sheet.paste(steady(first, grade(second, lum)[0]), (W, 0))
    sheet.quantize(palette=palette(sheet), dither=Image.Dither.NONE).save(out / f'{name}.png', optimize=True)


if __name__ == '__main__':
    raw = pathlib.Path(sys.argv[1])
    for name in sys.argv[2:] or [p.stem for p in sorted(raw.glob('*.png')) if not p.stem.endswith(('_b', '_z'))]:
        cut(raw, name)
        print(name)
