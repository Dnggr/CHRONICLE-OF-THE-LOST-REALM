"""Finds what should move in each picture, so the app can bring it to life.

  python3 tool/find_lights.py  ->  assets/images/illustrations/life.json

For every picture: its fires and lamps (where the second frame gutters),
its stars (lone bright pixels in a dark sky) and the air it has (dust in a
room, birds by day, fireflies at night, mist on a grey day), which comes
from the hour its set was built for.
"""
import json
import pathlib
import re

import numpy as np
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
ART = ROOT / 'assets/images/illustrations'
W, H = 240, 135
UNIT = W / 160  # the app places its lights and stars on a grid of 160x90


def airs():
    """Scene id -> air, read off the Blender sets."""
    src = (ROOT / 'tool/blender_art.py').read_text()
    body = {m[1]: m[2] for m in re.finditer(r'^def (\w+)\(s[^)]*\):\n(.*?)(?=^def |^[A-Z]|\Z)', src, re.S | re.M)}
    air = {'day': 'birds', 'gold': 'birds', 'predawn': 'birds', 'grey': 'mist', 'night': 'fireflies',
           'dusk': 'fireflies', 'rain_dusk': 'none', 'red': 'none', 'raid': 'none', 'last': 'none'}
    out = {}
    for name, fn in re.findall(r"^    '(\w+)': (?:lambda s: )?(\w+)", src[src.index('\nSETS = {'):], re.M):
        b = body.get(fn, '')
        hour = re.search(r"(?:countryside|wellside|land)\(s, '(\w+)'", b)
        out[name] = air[hour[1]] if hour else 'dust' if 'room(' in b or '0.003, 0.003' in b else 'none'
    inside = {'inn', 'barn', 'stable', 'kitchen', 'cottage', 'chapel', 'tent', 'study', 'workshop', 'hall',
              'corridor', 'chamber', 'warehouse', 'vault', 'infirmary', 'cellar', 'cave', 'library', 'still'}
    for line in (ROOT / 'tool/stages.txt').read_text().splitlines():
        if '|' in line and line[0] != '#':
            name, place, hour = (c.strip() for c in line.split('|')[:3])
            kind = place.split()[0]
            # Birds would cross the walls of an alley or a gate.
            walled = kind in ('alley', 'gate', 'wall', 'courtyard', 'belfry') and air.get(hour) == 'birds'
            out[name] = 'dust' if kind in inside else 'none' if walled else air.get(hour, 'none')
    return out


def lights(a, b):
    """Up to four places where warm light changes between the frames."""
    warm = a[..., 0].astype(int) - a[..., 2]
    bright = a.max(axis=2).astype(int)
    change = np.abs(a.astype(int) - b).sum(axis=2)
    score = np.where((warm > 70) & (bright > 200), bright + change, 0).astype(float)
    found = []
    while len(found) < 4 and score.max() > 0:
        y, x = np.unravel_index(score.argmax(), score.shape)
        y0, y1, x0, x1 = max(0, y - 9), y + 10, max(0, x - 9), x + 10
        near = score[y0:y1, x0:x1]
        n = int((near > 0).sum())
        if n >= 6 and change[y0:y1, x0:x1].max() > 40:
            ys, xs = np.nonzero(near)
            found.append([int((xs.mean() + x0) / UNIT), int((ys.mean() + y0) / UNIT), min(4, 1 + n // 27)])
        score[max(0, y - 16):y + 17, max(0, x - 16):x + 17] = 0
    return found


def stars(a):
    g = a.sum(axis=2).astype(int)
    if g[:H // 4].mean() > 270:
        return []  # a sky too light for stars
    out = []
    for y in range(1, H // 2):
        for x in range(1, W - 1):
            ring = [g[y + i, x + j] for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j]
            if g[y, x] > max(ring) + 30 and np.mean(ring) < 330 and a[y, x].min() > 90:
                out.append([int(x / UNIT), int(y / UNIT)])
    return out[:: max(1, len(out) // 24)]


def main():
    air, life = airs(), {}
    for p in sorted(ART.glob('*.png')):
        im = np.array(Image.open(p).convert('RGB'))
        a, b = im[:, :W], im[:, W:2 * W]
        life[p.stem] = {'air': air.get(p.stem, 'none'), 'lights': lights(a, b), 'stars': stars(a)}
    (ART / 'life.json').write_text(json.dumps(life, separators=(',', ':')).replace('},"', '},\n"'))
    from collections import Counter
    print(len(life), Counter(v['air'] for v in life.values()),
          'lights', sum(bool(v['lights']) for v in life.values()), 'stars', sum(len(v['stars']) > 5 for v in life.values()))


main()
