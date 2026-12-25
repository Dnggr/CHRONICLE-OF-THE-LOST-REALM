"""Draws the app icon and launch picture: a closed chronicle with a sword
laid down its cover, on a dusk sky. Pixel art, scaled up without blur.

    python3 tool/make_icon.py        (needs Pillow)
"""
import os

from PIL import Image

RES = 'android/app/src/main/res'
C = {
    '.': (0, 0, 0, 0), 'k': (31, 26, 36, 255), 'r': (140, 47, 57, 255),
    'R': (178, 70, 72, 255), 'd': (98, 32, 46, 255), 'g': (201, 162, 39, 255),
    'G': (242, 211, 106, 255), 'b': (138, 104, 24, 255),
    'p': (232, 220, 184, 255), 'P': (190, 174, 132, 255),
    's': (214, 222, 230, 255), 'S': (150, 162, 178, 255),
    'w': (250, 252, 255, 255), 't': (63, 125, 110, 255),
}


def book():
    """The emblem, 32 x 36."""
    w, h = 32, 36
    im = Image.new('RGBA', (w, h))
    px = im.load()

    def box(x0, y0, x1, y1, c):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                px[x, y] = C[c]

    box(2, 1, 29, 34, 'k')
    box(1, 2, 30, 33, 'k')
    # Pages at the foot and the fore edge.
    box(5, 30, 28, 32, 'p')
    box(5, 31, 28, 31, 'P')
    box(28, 4, 28, 31, 'P')
    # Cover, lit from the upper left, with a darker spine.
    box(3, 3, 26, 28, 'r')
    box(3, 3, 26, 3, 'R')
    box(7, 4, 7, 28, 'R')
    box(3, 3, 6, 28, 'd')
    box(3, 29, 27, 29, 'k')
    box(27, 3, 27, 29, 'k')
    for y in (8, 15, 22):
        box(3, y, 6, y, 'g')
    # Gold corners.
    for sx, sy, dx, dy in ((25, 4, -1, 1), (25, 27, -1, -1),
                           (9, 4, 1, 1), (9, 27, 1, -1)):
        for i in range(4):
            for j in range(4 - i):
                px[sx + dx * i, sy + dy * j] = C['g' if i + j < 3 else 'b']
    # The sword, point down.
    box(15, 6, 18, 8, 'k')
    box(16, 5, 17, 11, 'k')
    box(12, 10, 21, 13, 'k')
    box(15, 13, 18, 25, 'k')
    box(16, 26, 17, 26, 'k')
    box(16, 6, 17, 7, 'G')
    box(16, 8, 17, 10, 'b')
    box(13, 11, 20, 12, 'g')
    box(13, 11, 20, 11, 'G')
    box(16, 13, 16, 24, 'w')
    box(17, 13, 17, 24, 'S')
    px[16, 25] = C['s']
    return im


def sky(n):
    """Dusk in flat bands, with a few stars."""
    im = Image.new('RGBA', (n, n))
    px = im.load()
    bands = [(38, 32, 58), (48, 40, 74), (64, 50, 88), (92, 62, 96),
             (128, 76, 94), (164, 98, 88)]
    for y in range(n):
        t = y / n * len(bands)
        i = int(t)
        for x in range(n):
            up = (t - i) > 0.72 and (x + y) % 2 == 0
            px[x, y] = bands[min(i + up, len(bands) - 1)] + (255,)
    for x, y in ((18, 21), (52, 19), (44, 14), (16, 33), (54, 32), (30, 15),
                 (17, 44), (60, 24), (9, 12)):
        if x < n and y < n:
            px[x, y] = C['p']
    return im


def main():
    # Adaptive layers are 108dp, of which a round mask shows a 72dp circle:
    # 72 cells of 1.5dp, so the book's corners just stay inside it.
    fore = Image.new('RGBA', (72, 72))
    b = book()
    fore.alpha_composite(b, (20, 18))
    back = sky(72)
    flat = back.copy()
    flat.alpha_composite(fore)
    flat = flat.crop((16, 16, 56, 56))
    for name, scale in (('mdpi', 1), ('hdpi', 1.5), ('xhdpi', 2),
                        ('xxhdpi', 3), ('xxxhdpi', 4)):
        out = f'{RES}/mipmap-{name}'
        os.makedirs(out, exist_ok=True)

        def save(im, file, size):
            # Up without blur to a whole multiple, then down to size.
            k = -(-size // im.width)
            big = im.resize((im.width * k, im.height * k), Image.NEAREST)
            if big.width != size:
                big = big.resize((size, size), Image.LANCZOS)
            big.save(f'{out}/{file}.png', optimize=True)

        save(flat, 'ic_launcher', int(48 * scale))
        save(fore, 'ic_launcher_foreground', int(108 * scale))
        save(back, 'ic_launcher_background', int(108 * scale))
    os.makedirs(f'{RES}/drawable-nodpi', exist_ok=True)
    b.resize((b.width * 12, b.height * 12), Image.NEAREST).save(
        f'{RES}/drawable-nodpi/launch_book.png', optimize=True)
    os.makedirs('docs', exist_ok=True)
    flat.resize((400, 400), Image.NEAREST).save('docs/icon.png', optimize=True)


if __name__ == '__main__':
    main()
