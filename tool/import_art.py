#!/usr/bin/env python3
"""Brings generated images into the game as true pixel art.

    python3 tool/import_art.py art_in [--size 64] [--colors 32]

For every <name>.(png|jpg|jpeg|webp) in the folder:
- a portrait name (a file already in assets/images/portraits/) is cropped
  to a centred square, shrunk to 64x64 and saved as a two-frame sheet
  (eyes open, then <name>_blink if given, else the same frame again);
- any other name is a story picture: cropped to 16:9, shrunk to 256x144,
  saved as a two-frame sheet (<name>_b if given, else the same again).
Shrinking averages each block of pixels and then cuts the result to a
small palette, which turns smooth or fake-pixel images into clean pixels.
"""
import pathlib
import sys

from PIL import Image, ImageEnhance

ROOT = pathlib.Path(__file__).resolve().parent.parent / 'assets/images'
EXTS = ('.png', '.jpg', '.jpeg', '.webp')


def arg(flag, default):
    return int(sys.argv[sys.argv.index(flag) + 1]) if flag in sys.argv else default


def crop(im, aspect):
    w, h = im.size
    if w / h > aspect:
        nw = int(h * aspect)
        return im.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
    nh = int(w / aspect)
    top = 0 if aspect == 1 else (h - nh) // 2  # portraits keep the head
    return im.crop((0, top, w, top + nh))


def shrink(path, size, aspect):
    im = crop(Image.open(path).convert('RGB'), aspect)
    im = im.resize(size, Image.BOX)
    im = ImageEnhance.Contrast(im).enhance(1.08)
    return ImageEnhance.Color(im).enhance(1.1)


def main():
    src = pathlib.Path(sys.argv[1])
    psize = arg('--size', 64)
    colors = arg('--colors', 32)
    portraits = {p.stem for p in (ROOT / 'portraits').glob('*.png')}
    done = 0
    for path in sorted(p for p in src.iterdir() if p.suffix.lower() in EXTS):
        name = path.stem
        if name.endswith(('_blink', '_b')):
            continue
        portrait = name in portraits or name in ('vesper', 'rhosyn')
        size, aspect = ((psize, psize), 1.0) if portrait else ((256, 144), 16 / 9)
        second = next((path.with_name(name + ('_blink' if portrait else '_b') + e)
                       for e in EXTS if path.with_name(name + ('_blink' if portrait else '_b') + e).exists()), None)
        frames = [shrink(path, size, aspect), shrink(second, size, aspect) if second else None]
        frames[1] = frames[1] or frames[0]
        sheet = Image.new('RGB', (size[0] * 2, size[1]))
        sheet.paste(frames[0], (0, 0))
        sheet.paste(frames[1], (size[0], 0))
        sheet = sheet.quantize(colors=colors if portrait else colors + 16, method=Image.MEDIANCUT,
                               dither=Image.Dither.NONE)
        out = ROOT / ('portraits' if portrait else 'illustrations') / f'{name}.png'
        sheet.save(out, optimize=True)
        print(('portrait ' if portrait else 'picture  ') + str(out.relative_to(ROOT.parent.parent)))
        done += 1
    print(done, 'images imported')


if __name__ == '__main__':
    main()
