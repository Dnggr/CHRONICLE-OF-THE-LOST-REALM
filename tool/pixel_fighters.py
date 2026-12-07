#!/usr/bin/env python3
"""Draws the battle fighters and writes them as Dart sprites.

    python3 tool/pixel_fighters.py            # writes lib/ui/fighter_art.dart
    python3 tool/pixel_fighters.py --png DIR  # also a preview sheet in DIR

Figures are posed from a skeleton (head, shoulders, elbows, hands, hips,
knees, feet), so proportions hold in every frame: the person is about
4.3 heads tall, the hands reach the top of the thigh, the legs are half
the height and a hand is about three quarters of the face.

Each pixel is a letter, so one drawing serves many enemies (the game
recolours the letters). Lower-case letters are the shadow of the
upper-case one: H hair/helm, S skin, C coat, A trim, T trousers, X boots,
W blade, D grip; F fur, M dark fur, I eye, J mouth. 'k' is the outline.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'lib', 'ui', 'fighter_art.dart')

SHADOW = {'H': 'h', 'S': 'n', 'C': 'c', 'A': 'a', 'T': 't', 'X': 'x',
          'W': 'u', 'D': 'd', 'F': 'l'}


class Grid:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.c = [['.'] * w for _ in range(h)]

    def set(self, x, y, ch):
        x, y = math.floor(x + 0.5), math.floor(y + 0.5)  # not round(): it alternates on .5
        if 0 <= x < self.w and 0 <= y < self.h:
            self.c[y][x] = ch

    def get(self, x, y):
        if 0 <= x < self.w and 0 <= y < self.h:
            return self.c[y][x]
        return '.'

    def line(self, a, b, ch, width=1):
        """A limb from a to b, `width` pixels thick."""
        (x0, y0), (x1, y1) = a, b
        n = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
        for i in range(n + 1):
            t = i / n
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            if width == 1:
                self.set(x, y, ch)
            else:
                r = (width - 1) / 2
                for dy in range(-2, 3):
                    for dx in range(-2, 3):
                        if abs(dx) <= r + 0.01 and abs(dy) <= r + 0.01 and dx * dx + dy * dy <= r * r + 0.6:
                            self.set(math.floor(x + dx + 0.5), math.floor(y + dy + 0.5), ch)

    def block(self, x, y, w, h, ch):
        for j in range(h):
            for i in range(w):
                self.set(x + i, y + j, ch)

    def outline(self):
        out = [row[:] for row in self.c]
        for y in range(self.h):
            for x in range(self.w):
                if self.c[y][x] != '.':
                    continue
                if any(self.get(x + dx, y + dy) not in '.k' for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    out[y][x] = 'k'
        self.c = out

    def rows(self):
        return [''.join(r) for r in self.c]


# ------------------------------------------------------------------ person
# Canvas 32x32, facing right, feet on row 31. Measures in pixels:
# head 6x7, neck 1, shoulders 8 across, upper arm 5, forearm 4, hand 2x2
# (3 with the thumb), torso 8 rows, thigh 6, shin 6, foot 3 long.

PW, PH = 32, 32


def head(g, x, y, tilt=0):
    """Head 6 wide, 7 tall, top-left at (x, y), face to the right."""
    for j in range(7):
        for i in range(6):
            if (j in (0, 6) and i in (0, 5)) or (j == 6 and i == 1):
                continue  # round the skull and narrow the jaw
            g.set(x + i, y + j, 'S' if i > 1 or j > 4 else 'n')
    for i in range(6):  # hair: crown and back of the head
        g.set(x + i, y, 'H')
        if i < 5:
            g.set(x + i, y + 1, 'H' if i else 'h')
    for j in range(2, 6):
        g.set(x, y + j, 'h')
        if j < 5:
            g.set(x + 1, y + j, 'H')
    g.set(x + 2, y + 3, 'n')      # ear
    g.set(x + 2, y + 4, 'n')
    g.set(x + 4, y + 2 + tilt, 'h')  # brow
    g.set(x + 4, y + 3 + tilt, 'k')  # eye
    g.set(x + 6, y + 4, 'S')      # nose
    g.set(x + 5, y + 5, 'n')      # mouth
    g.set(x + 3, y + 6, 'n')      # under the jaw


def torso(g, top, bottom):
    """top/bottom are the centres of the shoulder line and the hips."""
    (tx, ty), (bx, by) = top, bottom
    rows = by - ty + 1
    for j in range(rows):
        t = j / max(1, rows - 1)
        cx = tx + (bx - tx) * t
        half = 4.0 if j < 2 else 3.4 if t < 0.75 else 3.6
        if j == 0:
            half = 3.2
        for x in range(int(math.floor(cx - half + 0.5)), int(math.floor(cx + half + 0.5))):
            dark = x >= cx + half - 1.5 or j >= rows - 1
            g.set(x, ty + j, 'c' if dark else 'C')
        if abs(j - (rows - 4)) < 0.5:  # belt
            for x in range(int(math.floor(cx - half + 0.5)), int(math.floor(cx + half + 0.5))):
                g.set(x, ty + j, 'A' if x < cx + half - 1.5 else 'a')
    # the collar's trim and the neck
    g.set(tx - 0.5, ty, 'A')
    g.set(tx + 0.5, ty, 'a')


def leg(g, hip, knee, ankle, front, toe=1):
    c = 'T' if front else 't'
    g.line(hip, knee, c, 3)
    g.line(knee, ankle, c, 2)
    boot = 'X' if front else 'x'
    ax, ay = ankle
    for y in range(int(ay) - 2, int(ay) + 1):  # boot shaft
        g.set(ax, y, boot); g.set(ax + 1, y, boot)
    for i in range(-1, 2 + toe):  # foot, toes forward
        g.set(ax + i, ay + 1, boot if i < 2 + toe - 1 else ('x' if front else 'x'))
        g.set(ax + i, ay + 2, boot)


def arm(g, shoulder, elbow, wrist, front, grip=None):
    sleeve = 'C' if front else 'c'
    g.line(shoulder, elbow, sleeve, 2)
    g.line(elbow, wrist, sleeve, 2)
    wx, wy = wrist
    # The hand: a 2x2 fist and a thumb on top of it.
    skin = 'S' if front else 'n'
    dx = 1 if grip is None or grip[0] >= 0 else -1
    hx, hy = wx + dx, wy
    g.block(hx, hy, 2, 2, skin)
    g.set(hx + (1 if dx > 0 else 0), hy - 1 if grip is not None else hy + 2, skin)
    g.set(hx + 1, hy + 1, 'n')
    return hx, hy


def sword(g, hand, direction, length=11, kind='sword'):
    """What the fist holds. sword: grip, crossguard, blade. dagger: the
    same, short. axe: a haft with a bearded head. spear: a long haft
    through the fist with a leaf tip."""
    hx, hy = hand
    ux, uy = direction
    n = math.hypot(ux, uy)
    ux, uy = ux / n, uy / n
    cx, cy = hx + 0.5, hy + 0.5
    px, py = -uy, ux                      # across the weapon
    if kind == 'spear':
        for i in range(-5, 14):
            g.set(cx + ux * i, cy + uy * i, 'D' if i < 11 else 'W')
        g.set(cx + ux * 14, cy + uy * 14, 'w')
        g.set(cx + ux * 12 + px, cy + uy * 12 + py, 'W')
        g.set(cx + ux * 12 - px, cy + uy * 12 - py, 'u')
        return
    if kind == 'axe':
        for i in range(-1, 9):
            g.set(cx + ux * i, cy + uy * i, 'D' if i < 8 else 'd')
        for i in range(6, 10):            # the head, bearded toward the edge
            for w in (1, 2, 3 if i in (7, 8) else 2):
                g.set(cx + ux * i - px * w, cy + uy * i - py * w, 'w' if w == 3 else 'W')
        return
    if kind == 'bow':
        # Held out at the fist, string toward the body; it keeps level
        # whatever the arm does, as a drawn bow would.
        aim = max(-0.45, min(0.45, uy / ux)) if ux > 0.2 else -0.45
        n = math.hypot(1, aim)
        ux, uy = 1 / n, aim / n
        px, py = -uy, ux
        for s_ in range(-7, 8):
            fwd = 2.4 * (1 - (s_ / 7) ** 2) - 1.2
            g.set(cx + ux * fwd + px * s_, cy + uy * fwd + py * s_, 'd' if abs(s_) == 7 else 'D')
        for s_ in range(-6, 7):
            if abs(s_) > 1:
                g.set(cx - ux * 1.6 + px * s_, cy - uy * 1.6 + py * s_, 'W')
        return
    if kind == 'staff':
        for i in range(-7, 11):
            g.set(cx + ux * i, cy + uy * i, 'D' if i % 5 else 'd')
        g.set(cx + ux * 11, cy + uy * 11, 'Y')
        g.set(cx + ux * 11 + px, cy + uy * 11 + py, 'y')
        g.set(cx + ux * 11 - px, cy + uy * 11 - py, 'y')
        g.set(cx + ux * 12, cy + uy * 12, 'w')
        return
    if kind == 'club':
        for i in range(-1, 9):
            g.set(cx + ux * i, cy + uy * i, 'D')
        for i2 in range(10, 20):           # a solid head, filled at half steps
            for w2 in range(-3, 4):
                i, w = i2 / 2, w2 / 2.6
                g.set(cx + ux * i + px * w, cy + uy * i + py * w, 'd' if w < -0.5 else 'D')
        g.set(cx + ux * 7 + px * 2, cy + uy * 7 + py * 2, 'E')   # an iron shoe
        return
    if kind == 'fist':
        return
    if kind == 'dagger':
        length = 4
    g.set(cx - ux * 2, cy - uy * 2, 'D')   # pommel end
    g.set(cx - ux * 1.2, cy - uy * 1.2, 'd')
    gx, gy = cx + ux * 1.8, cy + uy * 1.8
    for s_ in ((-1.4, -0.5, 0.5, 1.4) if kind == 'sword' else (-0.8, 0.8)):
        g.set(gx + px * s_, gy + py * s_, 'A')
    for i in range(3, 3 + length):  # one clean pixel line; the outline gives it body
        g.set(cx + ux * i, cy + uy * i, 'w' if i == 3 + length - 1 else 'W')


def headgear(g, x, y, gear):
    """Drawn over the head; recoloured through 'H' like hair."""
    if gear == 'helm':
        for j in range(0, 3):
            for i in range(-1 if j else 0, 7 if j == 2 else 6):
                g.set(x + i, y + j, 'H' if j < 2 or i < 5 else 'h')
        for j in range(3, 6):  # neck guard down the back of the head
            g.set(x, y + j, 'h'); g.set(x + 1, y + j, 'H')
        g.set(x + 5, y + 3, 'h')  # nasal
        g.set(x + 1, y, 'w')      # glint
    if gear == 'crown':
        for i in range(0, 6):
            g.set(x + i, y, 'y')
        for i in (0, 2, 4):
            g.set(x + i, y - 1, 'Y')
        g.set(x + 2, y, 'r')      # a stone
    if gear == 'horns':
        for (i, j) in ((1, -1), (0, -2), (0, -3), (4, -1), (5, -2), (6, -3)):
            g.set(x + i, y + j, 'E' if j > -3 else 's')
    if gear == 'hood':
        for i in range(1, 5):
            g.set(x + i, y - 1, 'H')
        for j in range(0, 2):
            for i in range(-1, 7):
                g.set(x + i, y + j, 'H' if i < 5 else 'h')
        g.set(x + 6, y + 2, 'h')  # the brow of the hood
        for j in range(2, 9):     # drape down the back to the shoulders
            for i in range(-1 - (j > 5), 2):
                g.set(x + i, y + j, 'h' if i < 0 else 'H')


def person(pose, weapon='sword', gear=None):
    g = Grid(PW, PH)
    P = POSES[pose]
    dx, dy = P.get('shift', (0, 0))

    def at(p):
        return (p[0] + dx, p[1] + dy)

    arm(g, at(P['bsh']), at(P['bel']), at(P['bwr']), False)
    leg(g, at(P['bhip']), at(P['bknee']), at(P['bank']), False, toe=P.get('btoe', 1))
    torso(g, at(P['neck']), at(P['pelvis']))
    leg(g, at(P['fhip']), at(P['fknee']), at(P['fank']), True, toe=P.get('ftoe', 1))
    hx, hy = at(P['head'])
    g.set(at(P['neck'])[0], at(P['neck'])[1] - 1, 'n')
    g.set(at(P['neck'])[0] + 1, at(P['neck'])[1] - 1, 'n')
    head(g, hx, hy, P.get('tilt', 0))
    if gear:
        headgear(g, hx, hy, gear)
    # The near arm goes on its own layer; where it crosses the body, the
    # body under its edge darkens so the arm reads as in front.
    near = Grid(PW, PH)
    hand = arm(near, at(P['fsh']), at(P['fel']), at(P['fwr']), True, grip=P['blade'])
    sword(near, hand, P['blade'], P.get('blen', 11), weapon)
    for y in range(PH):
        for x in range(PW):
            if near.c[y][x] == '.':
                continue
            for ddx, ddy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + ddx, y + ddy
                if near.get(nx, ny) == '.' and g.get(nx, ny) in ('C', 'c', 'A', 'a'):
                    g.set(nx, ny, 'k' if near.c[y][x] in 'Wwu' else 'c' if g.get(nx, ny) in 'Cc' else 'a')
    for y in range(PH):
        for x in range(PW):
            if near.c[y][x] != '.':
                g.c[y][x] = near.c[y][x]
    g.outline()
    return g.rows()


# Joints per pose: neck = centre of the shoulder line, pelvis = centre of
# the hips; b* = the far side (shadowed), f* = the near side.
STAND = dict(
    head=(10, 1), neck=(12.5, 9), pelvis=(12, 17),
    bsh=(9.5, 10), bel=(8.5, 14), bwr=(9, 17),
    fsh=(15, 10), fel=(15.5, 14), fwr=(17, 16),
    bhip=(10.5, 18), bknee=(9.5, 23), bank=(9, 28),
    fhip=(13.5, 18), fknee=(14.5, 23), fank=(15, 28),
    blade=(1, -1.6),
)
POSES = {
    'stand': STAND,
    # Breathing out: shoulders, arms and head settle one pixel.
    'breathe': {**STAND, 'head': (10, 2), 'neck': (12.5, 10),
                'bsh': (9.5, 11), 'bel': (8.5, 15), 'bwr': (9, 18),
                'fsh': (15, 11), 'fel': (15.5, 15), 'fwr': (17, 17)},
    # Wind-up: the sword goes back over the head, weight on the back foot.
    'windup': dict(
        head=(8, 3), neck=(11, 10), pelvis=(12, 17),
        bsh=(8, 11.5), bel=(9, 15), bwr=(11, 17),
        fsh=(13.5, 10.5), fel=(15.5, 6), fwr=(14.5, 2),
        bhip=(10.5, 18), bknee=(8, 23), bank=(6, 28),
        fhip=(13.5, 18), fknee=(16.5, 23), fank=(18, 28),
        blade=(-1, -0.12), blen=12, tilt=0,
    ),
    # Strike: a lunge, the arm and the blade level with the shoulder.
    'strike': dict(
        shift=(1, 0),
        head=(13, 2), neck=(14.5, 10), pelvis=(12.5, 18),
        bsh=(11.5, 11), bel=(8.5, 13), bwr=(6, 15),
        fsh=(16.5, 11), fel=(19.5, 12), fwr=(21, 12),
        bhip=(11, 19), bknee=(7, 23), bank=(4, 28), btoe=0,
        fhip=(14, 19), fknee=(18, 23), fank=(19, 28),
        blade=(1, 0), blen=9,
    ),
    # Hurt: thrown back, chin up, the near arm flung wide.
    'hurt': dict(
        shift=(-1, 0),
        head=(8, 2), neck=(11, 10), pelvis=(12.5, 17),
        bsh=(8.5, 11), bel=(6, 13), bwr=(4, 12),
        fsh=(13.5, 11), fel=(16, 8), fwr=(18, 6),
        bhip=(11, 18), bknee=(10, 23), bank=(9, 28),
        fhip=(14, 18), fknee=(16, 22), fank=(17, 27), ftoe=1,
        blade=(0.4, -1), blen=10, tilt=1,
    ),
}


# ------------------------------------------------------------------- beast
BW, BH = 32, 22


def ellipse(g, cx, cy, rx, ry, ch, under=None):
    for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
        for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
            d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
            if d <= 1:
                g.set(x, y, under if under and y > cy + ry * 0.35 else ch)


def beast(pose):
    g = Grid(BW, BH)
    B = BEAST[pose]
    bx, by = B['body']
    hx, hy = B['head']
    # Far legs, then tail, body, near legs, head.
    for hip, foot in B['far']:
        g.line((bx + hip[0], by + hip[1]), foot, 'l', 2)
    tx, ty = B['tail']
    g.line((bx - 7, by - 1), (tx, ty), 'F', 2)
    g.set(tx, ty, 'M')
    ellipse(g, bx, by, 8.5, 3.6, 'F', 'l')
    for i in range(-5, 5):  # the darker saddle along the back
        g.set(bx + i, by - 3, 'M')
        if i % 2 == 0:
            g.set(bx + i, by - 2, 'M')
    for hip, foot in B['near']:
        g.line((bx + hip[0], by + hip[1]), foot, 'F', 2)
        g.set(foot[0] + 1, foot[1], 'l')
    g.line((bx + 6, by - 1), (hx - 1, hy + 1), 'F', 3)   # neck
    ellipse(g, hx, hy, 3.2, 2.8, 'F', 'l')
    sx = hx + 2
    for i in range(4):  # muzzle
        g.set(sx + i, hy, 'F')
        g.set(sx + i, hy + 1, 'l' if not B.get('open') else 'k')
    g.set(sx + 3, hy - 1, 'M')        # nose
    if B.get('open'):
        for i in range(4):
            g.set(sx + i, hy + 2, 'l')
        g.set(sx + 1, hy + 1, 'J'); g.set(sx + 2, hy + 1, 'J')
        g.set(sx + 3, hy + 1, 'w')
    for ex, ey in ((hx - 1, hy - 3), (hx + 1, hy - 3)):  # ears
        g.set(ex, ey, 'F'); g.set(ex, ey - 1, 'M')
    g.set(hx + 1, hy - 1, 'I')        # eye
    g.outline()
    return g.rows()


def legs(bx, by, floor, reach=0, lift=0):
    return dict(
        far=[((-5, 2), (bx - 6 - reach, floor - lift)), ((5, 2), (bx + 5 + reach, floor))],
        near=[((-6, 2), (bx - 7 - reach, floor)), ((6, 2), (bx + 7 + reach, floor - lift))],
    )


BEAST = {
    'stand': dict(body=(14, 11), head=(24, 7), tail=(3, 6), **legs(14, 11, 20)),
    'breathe': dict(body=(14, 12), head=(24, 8), tail=(3, 7), **legs(14, 12, 20)),
    'windup': dict(body=(13, 14), head=(23, 12), tail=(2, 10), **legs(13, 14, 20, reach=1)),
    'strike': dict(body=(16, 8), head=(26, 6), tail=(4, 4), open=True, **legs(16, 8, 18, reach=3, lift=2)),
    'hurt': dict(body=(12, 11), head=(21, 5), tail=(2, 9), open=True, **legs(12, 11, 20, lift=1)),
}

FRAMES = ('stand', 'breathe', 'windup', 'strike', 'hurt')


def dart_sprite(name, rows):
    body = '\n'.join(f"  '{r}'," for r in rows)
    return f'const {name} = Sprite([\n{body}\n]);\n'


# Variants: (name, weapon, headgear). The game maps enemies onto these.
PEOPLE = [
    ('person', 'sword', None),
    ('dagger', 'dagger', 'hood'),
    ('axe', 'axe', None),
    ('spear', 'spear', 'helm'),
    ('helmed', 'sword', 'helm'),
    ('hooded', 'sword', 'hood'),
]


# The hero holds whatever is equipped and wears their origin's headgear.
HERO_WEAPONS = ('sword', 'dagger', 'axe', 'spear', 'bow', 'staff', 'club', 'fist')
HERO_GEAR = (None, 'helm', 'hood', 'crown', 'horns')


def main():
    people = {name: {f: person(f, w, g) for f in FRAMES} for name, w, g in PEOPLE}
    heroes = {(w, g): {f: person(f, w, g) for f in FRAMES}
              for w in HERO_WEAPONS for g in HERO_GEAR}
    beasts = {f: beast(f) for f in FRAMES}
    parts = ['// GENERATED by tool/pixel_fighters.py. Edit the tool, not this file.\n',
             "part of 'sprites.dart';\n"]
    for name in people:
        for f in FRAMES:
            parts.append(dart_sprite('_' + name + f.capitalize(), people[name][f]))
    for f in FRAMES:
        parts.append(dart_sprite('_beast' + f.capitalize(), beasts[f]))
    def hname(w, g, f):
        return '_hero' + w.capitalize() + (g or 'bare').capitalize() + f.capitalize()
    entries = []
    for (w, g), frames in heroes.items():
        for f in FRAMES:
            if not (w == 'bow' and f == 'windup'):
                parts.append(dart_sprite(hname(w, g, f), frames[f]))
        # A bow is not swung over the head: it is drawn level, then loosed.
        wind = 'strike' if w == 'bow' else 'windup'
        entries.append(f"  '{w}|{g or 'bare'}': Fighter({hname(w, g, 'stand')}, {hname(w, g, 'breathe')}, "
                       f"{hname(w, g, wind)}, {hname(w, g, 'strike')}, {hname(w, g, 'hurt')}),")
    parts.append('/// The hero by weapon and headgear: `weapon|gear`.\n'
                 'const _heroBodies = <String, Fighter>{\n' + '\n'.join(entries) + '\n};\n')
    open(OUT, 'w').write('\n'.join(parts))
    print('wrote', os.path.relpath(OUT))
    if '--png' in sys.argv:
        preview(list(people.values()) + [beasts] +
                [heroes[(w, g)] for w, g in (('bow', 'hood'), ('staff', 'horns'), ('club', 'crown'),
                                             ('fist', None), ('dagger', 'helm'))],
                sys.argv[sys.argv.index('--png') + 1])


PAL = {'y': 'C9A227', 'Y': 'EAD27A', 'r': '8C2F39', 'E': 'C2BEC6', 's': 'D3C59B', 'd': '4A3220', 'u': 'A09A90',
       'k': '1F1A24', 'H': '7A5230', 'S': 'D9A679', 'C': '3F7D6E', 'A': 'C9A227', 'T': '2B3350',
       'X': '4A3220', 'W': 'E8E4DC', 'D': '7A5230', 'w': 'F6F1E0', 'F': '8C8791', 'M': '2E2733',
       'I': 'C9A227', 'J': 'C4453A'}


def preview(sets, out):
    from PIL import Image

    def col(ch):
        if ch in PAL:
            return PAL[ch]
        for up, low in SHADOW.items():
            if ch == low:
                c = PAL[up]
                return ''.join(f'{int(int(c[i:i + 2], 16) * 0.68):02x}' for i in (0, 2, 4))
        return None

    s = 4
    img = Image.new('RGB', ((PW + 2) * len(FRAMES) * s, (PH + 2) * len(sets) * s), (92, 96, 120))
    for row, frames in enumerate(sets):
        for n, f in enumerate(FRAMES):
            for y, r in enumerate(frames[f]):
                for x, ch in enumerate(r):
                    c = col(ch)
                    if c:
                        img.paste(tuple(int(c[k:k + 2], 16) for k in (0, 2, 4)),
                                  ((n * (PW + 2) + x) * s, (row * (PH + 2) + y) * s,
                                   (n * (PW + 2) + x + 1) * s, (row * (PH + 2) + y + 1) * s))
    img.save(os.path.join(out, 'fighters.png'))


if __name__ == '__main__':
    main()
