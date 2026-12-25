"""Cuts renders that kept their own sky (SKY=1 tool/blender_art.py) down to
the 160x90 two-frame pictures the game ships.

  python3 tool/shrink.py RAW_DIR [name ...]  ->  assets/images/illustrations/
"""
import pathlib
import sys

from PIL import Image, ImageEnhance

OUT = pathlib.Path(__file__).resolve().parent.parent / 'assets/images/illustrations'
W, H = 160, 90

raw = pathlib.Path(sys.argv[1])
names = sys.argv[2:] or [p.stem for p in sorted(raw.glob('*.png')) if not p.stem.endswith(('_b', '_z'))]
for name in names:
    first = raw / f'{name}.png'
    second = raw / f'{name}_b.png'
    sheet = Image.new('RGB', (W * 2, H))
    for i, path in enumerate((first, second if second.exists() else first)):
        im = Image.open(path).convert('RGB').resize((W, H), Image.BOX)
        sheet.paste(ImageEnhance.Color(ImageEnhance.Contrast(im).enhance(1.3)).enhance(1.25), (i * W, 0))
    # Shipped as plain RGB, like the rest.
    sheet.quantize(colors=32, method=Image.MEDIANCUT, dither=Image.Dither.NONE).convert('RGB').save(
        OUT / f'{name}.png', optimize=True)
    print(name)
