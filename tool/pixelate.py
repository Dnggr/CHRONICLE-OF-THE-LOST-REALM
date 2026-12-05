"""Turns Blender renders into pixel art: shrink to 160x90, push the
contrast and colour, and cut each picture to a small palette. A render
named <name>_b.png becomes the second animation frame.
  python3 tool/pixelate.py RAW_DIR [SHEET.png]  ->  assets/images/illustrations/"""
import pathlib
import sys

from PIL import Image, ImageEnhance

OUT = pathlib.Path(__file__).resolve().parent.parent / 'assets/images/illustrations'
raw = pathlib.Path(sys.argv[1])
done = []
for path in sorted(raw.glob('*.png')):
    if path.stem.endswith('_b'):
        continue
    second = path.with_name(path.stem + '_b.png')
    sheet = Image.new('RGB', (320, 90))
    for i, src in enumerate((path, second if second.exists() else path)):
        sheet.paste(Image.open(src).convert('RGB').resize((160, 90), Image.BOX), (i * 160, 0))
    sheet = ImageEnhance.Contrast(sheet).enhance(1.3)
    sheet = ImageEnhance.Color(sheet).enhance(1.25)
    sheet = sheet.quantize(colors=32, method=Image.MEDIANCUT, dither=Image.Dither.NONE).convert('RGB')
    sheet.save(OUT / path.name)
    done.append(sheet.crop((0, 0, 160, 90)))
    print(path.name)
if len(sys.argv) > 2:  # contact sheet for looking them over
    cols = 3
    big = Image.new('RGB', (cols * 324, -(-len(done) // cols) * 184), (20, 16, 24))
    for i, im in enumerate(done):
        big.paste(im.resize((320, 180), Image.NEAREST), (i % cols * 324 + 2, i // cols * 184 + 2))
    big.save(sys.argv[2])
