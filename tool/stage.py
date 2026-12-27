"""The stage: pictures built from one line each, for the pages that have no
set of their own in blender_art.py (which runs this file in its own
namespace, so every helper there is at hand here).

tool/stages.txt holds the lines:

    page_id | place variant | hour | people | props | shot

    people  name@x,y:pose;  ...   a name from cast.json, a kind (man, guard,
                                  child...) or a crowd (crowd8@0,9)
    props   name#hex@x,y,z*scale~yaw;  ...

x runs left to right (-5..5), y away from us (2 near, 14 far), z up.
See PLACES, KINDS, POSES and PROPS below for what there is.
"""
import re

HEX = lambda h: tuple((int(h[i:i + 2], 16) / 255) ** 1.6 for i in (0, 2, 4))
CASTING = {c['slug']: c for c in json.load(open(pathlib.Path(__file__).with_name('cast.json')))}
KINDS = {  # cloth, height, skirt, tool
    'man': (None, 1.72, False, None), 'woman': (None, 1.62, True, None), 'child': ((0.6, 0.36, 0.2), 1.1, False, None),
    'girl': ((0.62, 0.26, 0.26), 1.15, True, None), 'boy': ((0.3, 0.42, 0.5), 1.15, False, None),
    'oldman': ((0.34, 0.32, 0.3), 1.62, False, 1.5), 'oldwoman': ((0.32, 0.26, 0.34), 1.5, True, None),
    'guard': ((0.3, 0.2, 0.2), 1.78, False, 2.4), 'soldier': ((0.18, 0.27, 0.54), 1.75, False, 2.4),
    'reach': ((0.44, 0.4, 0.38), 1.78, False, 2.4), 'legion': ((0.06, 0.06, 0.09), 1.82, False, 2.6),
    'noble': ((0.45, 0.1, 0.2), 1.74, False, None), 'lady': ((0.36, 0.12, 0.3), 1.66, True, None),
    'clerk': ((0.14, 0.14, 0.18), 1.68, False, None), 'smith': ((0.32, 0.18, 0.1), 1.8, False, None),
    'farmer': ((0.44, 0.34, 0.18), 1.72, False, None), 'carter': ((0.42, 0.28, 0.14), 1.76, False, None),
    'monk': ((0.6, 0.42, 0.16), 1.7, True, None), 'ash': ((0.42, 0.42, 0.44), 1.68, True, None),
    'sailor': ((0.2, 0.32, 0.38), 1.74, False, None), 'raider': ((0.4, 0.1, 0.1), 1.8, False, 2.0),
    'lance': ((0.36, 0.24, 0.16), 1.8, False, 2.6), 'elf': ((0.24, 0.42, 0.3), 1.8, True, None),
    'dwarf': ((0.4, 0.24, 0.14), 1.25, False, None), 'orc': ((0.3, 0.22, 0.14), 1.95, False, None),
    'rider': ((0.34, 0.2, 0.14), 1.78, False, None), 'servant': ((0.5, 0.48, 0.44), 1.62, True, None),
}
GREEN = (0.24, 0.36, 0.2)
POSES = 'stand back sit chair kneel lie bed ride hood arm carry spear far'.split()
WOOD = lambda k=1.0: shades(tone((0.33, 0.21, 0.12), k), grain=0.4)
ROCK = lambda k=1.0: shades(tone((0.48, 0.46, 0.47), k), grain=0.35)
IRON = (0.14, 0.14, 0.17)
GOLD = (0.95, 0.74, 0.28)


# --- props: each is drawn at the origin, then set down where it is asked

def _box(size, color, z=None, emit=0.0, bevel=0.02, rot=(0, 0, 0), at=(0, 0)):
    return box((at[0], at[1], size[2] / 2 if z is None else z), size, [mat(color, grain=0.2, emit=emit)], rot=rot, bevel=bevel)


def p_chair(c):
    w = WOOD()
    box((0, 0, 0.46), (0.5, 0.46, 0.07), w)
    box((0, 0.22, 0.85), (0.5, 0.06, 0.8), w)
    for a in (-0.2, 0.2):
        for b in (-0.18, 0.18):
            box((a, b, 0.23), (0.06, 0.06, 0.46), w, bevel=0)


def p_bench(c):
    w = WOOD()
    box((0, 0, 0.46), (2.0, 0.42, 0.09), w)
    for a in (-0.8, 0.8):
        box((a, 0, 0.22), (0.1, 0.36, 0.44), w, bevel=0)


def p_barrel(c):
    m = mat(c or (0.36, 0.22, 0.11), grain=0.4)
    cone((0, 0, 0.22), 0.3, 0.37, 0.44, m, verts=14)
    cone((0, 0, 0.66), 0.37, 0.3, 0.44, m, verts=14)
    for z in (0.12, 0.44, 0.76):
        cone((0, 0, z), 0.38 if z == 0.44 else 0.345, 0.38 if z == 0.44 else 0.345, 0.05, mat(IRON), verts=14)


def p_crate(c):
    w = WOOD() if not c else shades(c, grain=0.3)
    box((0, 0, 0.36), (0.8, 0.7, 0.72), w)
    for z in (0.12, 0.6):
        box((0, -0.36, z), (0.82, 0.03, 0.09), WOOD(0.6), bevel=0)


def p_sack(c):
    m = mat(c or (0.6, 0.5, 0.32), grain=0.4)
    ball((0, 0, 0.28), 0.32, m, scale=(1, 0.85, 1.0))
    cone((0, 0, 0.64), 0.12, 0.17, 0.16, m)


def p_basket(c):
    cone((0, 0, 0.16), 0.22, 0.3, 0.32, mat((0.55, 0.38, 0.18), grain=0.6), verts=12)
    for i in range(6):
        ball((math.cos(i) * 0.15, math.sin(i) * 0.15, 0.34), 0.09, mat(c or (0.75, 0.6, 0.35)))


def p_bucket(c):
    cone((0, 0, 0.18), 0.16, 0.22, 0.36, WOOD()[0], verts=12)
    cone((0, 0, 0.35), 0.2, 0.2, 0.02, mat((0.4, 0.55, 0.66), rough=0.1), verts=12)


def p_cauldron(c):
    for a in (0, 2.1, 4.2):
        box((math.cos(a) * 0.5, math.sin(a) * 0.5, 0.9), (0.06, 0.06, 1.9), [mat(IRON)], rot=(math.sin(a) * -0.28, math.cos(a) * -0.28, 0), bevel=0)
    ball((0, 0, 0.72), 0.36, mat((0.07, 0.07, 0.08)), scale=(1, 1, 0.8))
    cone((0, 0, 0.94), 0.3, 0.3, 0.03, mat(c or (0.7, 0.5, 0.24)), verts=14)
    fire(0, 0, 0.26, 180)


def p_jug(c):
    m = mat(c or (0.6, 0.34, 0.2))
    ball((0, 0, 0.14), 0.13, m)
    cone((0, 0, 0.29), 0.06, 0.08, 0.14, m)


def p_cup(c):
    cone((0, 0, 0.09), 0.055, 0.075, 0.18, mat(c or (0.66, 0.6, 0.5)), verts=12)


def p_goblet(c):
    m = mat(c or GOLD, rough=0.3)
    cone((0, 0, 0.02), 0.08, 0.03, 0.04, m, verts=12)
    cone((0, 0, 0.09), 0.02, 0.02, 0.12, m)
    cone((0, 0, 0.21), 0.05, 0.1, 0.14, m, verts=12)


def p_bowl(c):
    cone((0, 0, 0.06), 0.09, 0.17, 0.12, mat(c or (0.62, 0.5, 0.36)), verts=14)
    cone((0, 0, 0.115), 0.14, 0.14, 0.01, mat((0.7, 0.45, 0.2)), verts=14)


def p_bread(c):
    ball((0, 0, 0.1), 0.17, mat(c or (0.74, 0.44, 0.18), grain=0.3), scale=(1.5, 1, 0.7))
    for k in (-0.1, 0, 0.1):
        box((k, -0.02, 0.215), (0.02, 0.16, 0.02), [mat((0.92, 0.76, 0.5))], bevel=0)


def p_spoon(c):
    m = mat(c or (0.66, 0.5, 0.3))
    ball((0, 0.2, 0.03), 0.07, m, scale=(0.8, 1.2, 0.35))
    box((0, -0.08, 0.03), (0.03, 0.44, 0.02), [m], bevel=0)


def p_hammer(c):
    box((0, 0, 0.3), (0.06, 0.06, 0.6), WOOD(), bevel=0)
    box((0, 0, 0.62), (0.34, 0.14, 0.15), [mat(c or (0.5, 0.52, 0.56), rough=0.4)])


def p_book(c):
    box((0, 0, 0.05), (0.42, 0.54, 0.1), [mat(c or (0.44, 0.12, 0.1))])
    box((0.02, -0.01, 0.05), (0.4, 0.54, 0.07), [mat((0.92, 0.88, 0.76))], bevel=0)
    box((0, 0, 0.105), (0.16, 0.2, 0.01), [mat(GOLD)], bevel=0)


def p_openbook(c):
    for k in (-1, 1):
        box((k * 0.21, 0, 0.05), (0.42, 0.56, 0.05), [mat((0.94, 0.9, 0.78))], rot=(0, k * -0.12, 0), bevel=0)
        for i in range(7):
            box((k * 0.2, 0.2 - i * 0.06, 0.082), (0.28, 0.018, 0.012), [mat((0.3, 0.22, 0.2))], rot=(0, k * -0.12, 0), bevel=0)
    box((0, 0, 0.01), (0.9, 0.6, 0.02), [mat(c or (0.4, 0.14, 0.1))], bevel=0)


def p_books(c):
    for i, k in enumerate(((0.5, 0.14, 0.1), (0.16, 0.28, 0.42), (0.6, 0.45, 0.2), (0.2, 0.34, 0.2))):
        box((0, 0, 0.05 + i * 0.1), (0.44, 0.34, 0.09), [mat(k)], rot=(0, 0, random.uniform(-0.4, 0.4)))


def p_paper(c):
    m = mat(c or (0.95, 0.91, 0.79))
    box((0, 0, 0.01), (0.34, 0.44, 0.015), [m], bevel=0, rot=(0, 0, 0.15))
    for i in range(6):
        box((0, 0.14 - i * 0.055, 0.022), (0.24, 0.014, 0.006), [mat((0.24, 0.2, 0.24))], bevel=0, rot=(0, 0, 0.15))


def p_letter(c):
    p_paper(None)
    ball((0.06, -0.15, 0.03), 0.05, mat(c or (0.7, 0.08, 0.08), rough=0.4), scale=(1, 1, 0.4))


def p_papers(c):
    for i in range(7):
        box((random.uniform(-0.35, 0.35), random.uniform(-0.22, 0.22), 0.01 + i * 0.012), (0.34, 0.44, 0.012), [mat((0.95 - i % 3 * 0.05, 0.9 - i % 3 * 0.05, 0.77))], rot=(0, 0, random.uniform(-0.8, 0.8)), bevel=0)


def p_map(c):
    box((0, 0, 0.01), (1.5, 0.85, 0.02), [mat((0.86, 0.76, 0.54), grain=0.3)], bevel=0)
    for i in range(9):
        box((-0.6 + i * 0.15, math.sin(i * 0.9) * 0.2, 0.024), (0.17, 0.03, 0.01), [mat((0.2, 0.34, 0.5))], rot=(0, 0, math.cos(i * 0.9) * 0.7), bevel=0)
    for x, y in ((-0.4, 0.25), (0.1, -0.22), (0.5, 0.2)):
        cone((x, y, 0.09), 0.04, 0.0, 0.14, mat((0.75, 0.12, 0.1)))


def p_ink(c):
    cone((0, 0, 0.06), 0.07, 0.05, 0.12, mat((0.05, 0.05, 0.08), rough=0.2), verts=10)
    box((0.03, 0, 0.27), (0.03, 0.01, 0.42), [mat((0.95, 0.95, 0.92))], rot=(0, 0.35, 0), bevel=0)


def p_shelf(c):
    w = WOOD()
    for z in (0.1, 0.75, 1.4, 2.05):
        box((0, 0, z), (2.0, 0.4, 0.07), w, bevel=0)
    for k in (-1, 1):
        box((k, 0, 1.05), (0.08, 0.42, 2.1), w, bevel=0)
    for z in (0.14, 0.79, 1.44):
        x = -0.9
        while x < 0.88:
            t = random.uniform(0.07, 0.16)
            box((x, -0.02, z + 0.2), (t * 0.9, 0.28, random.uniform(0.28, 0.46)), [mat(random.choice(((0.5, 0.16, 0.12), (0.2, 0.32, 0.44), (0.66, 0.52, 0.28), (0.26, 0.38, 0.24), (0.8, 0.74, 0.6))))], bevel=0)
            x += t


def p_jars(c):
    box((0, 0, 1.5), (2.2, 0.35, 0.07), WOOD(), bevel=0)
    for i in range(7):
        h = random.uniform(0.18, 0.4)
        cone((-0.9 + i * 0.3, 0, 1.54 + h / 2), 0.1, 0.09, h, mat(random.choice(((0.3, 0.5, 0.42), (0.6, 0.34, 0.16), (0.34, 0.42, 0.6), (0.74, 0.68, 0.5)))), verts=10)


def p_chest(c):
    w = shades(c, grain=0.3) if c else WOOD()
    box((0, 0, 0.26), (1.0, 0.6, 0.52), w)
    cone((0, 0, 0.52), 0.3, 0.3, 1.0, w[0], rot=(0, math.pi / 2, 0), verts=14)
    for k in (-0.36, 0.36):
        box((k, -0.02, 0.4), (0.08, 0.64, 0.84), [mat(IRON)], bevel=0)
    box((0, -0.32, 0.46), (0.16, 0.05, 0.18), [mat(GOLD)], bevel=0)


def p_coffin(c):
    box((0, 0, 0.5), (0.8, 2.0, 0.44), WOOD(1.15))
    box((0, 0, 0.75), (0.9, 2.1, 0.07), WOOD(0.9))
    for y in (-0.7, 0.7):
        box((0, y, 0.14), (1.1, 0.12, 0.28), WOOD(0.7), bevel=0)


def p_smallbox(c):
    box((0, 0, 0.12), (0.44, 0.34, 0.24), shades(c or (0.56, 0.4, 0.22), grain=0.3))
    for r in ((0.46, 0.03, 0.26), (0.03, 0.36, 0.26)):
        box((0, 0, 0.125), r, [mat((0.8, 0.74, 0.56))], bevel=0)


def p_wagon(c):
    wagon(0, 0, WOOD(), shades(c or (0.78, 0.72, 0.6), grain=0.2))


def p_cart(c):
    wagon(0, 0, WOOD(), None)
    if c:
        for i in range(9):
            ball((random.uniform(-1, 1), random.uniform(-0.3, 0.3), 1.25), 0.26, mat(c, grain=0.3))


def p_banner(c):
    box((0, 0, 1.9), (0.07, 0.07, 3.8), WOOD(), bevel=0)
    box((0.52, 0, 3.0), (1.0, 0.04, 1.4), [mat(c or (0.5, 0.1, 0.14))], bevel=0)
    box((0.52, -0.03, 3.05), (0.36, 0.02, 0.36), [mat(GOLD)], rot=(0, 0.78, 0), bevel=0)


def p_hanging(c):
    box((0, 0, 3.0), (1.2, 0.05, 2.6), [mat(c or (0.46, 0.1, 0.14), grain=0.2)], bevel=0)
    box((0, -0.03, 3.2), (0.42, 0.02, 0.42), [mat(GOLD)], rot=(0, 0.78, 0), bevel=0)
    box((0, 0, 4.32), (1.4, 0.08, 0.08), [mat(GOLD)], bevel=0)


def p_spears(c):
    for i in range(5):
        box((-0.3 + i * 0.15, 0, 1.15), (0.04, 0.04, 2.3), WOOD(), rot=(0, -0.24 + i * 0.12, 0), bevel=0)
        cone((-0.3 + i * 0.15 + math.sin(-0.24 + i * 0.12) * 1.2, 0, 2.38), 0.06, 0, 0.26, mat((0.66, 0.68, 0.74), rough=0.3))


def p_sword(c):
    steel = mat((0.76, 0.8, 0.86), rough=0.25)
    box((0, 0.2, 0.03), (0.09, 1.0, 0.03), [steel], bevel=0)
    box((0, -0.32, 0.04), (0.36, 0.07, 0.05), [mat(c or GOLD)], bevel=0)
    box((0, -0.47, 0.04), (0.055, 0.26, 0.05), [mat((0.26, 0.14, 0.08))], bevel=0)
    ball((0, -0.62, 0.04), 0.05, mat(c or GOLD))


def p_swordup(c):
    box((0, 0, 0.75), (0.1, 0.04, 1.3), [mat((0.76, 0.8, 0.86), rough=0.25)], bevel=0)
    box((0, 0, 1.4), (0.42, 0.07, 0.07), [mat(c or GOLD)], bevel=0)
    box((0, 0, 1.6), (0.06, 0.06, 0.32), [mat((0.26, 0.14, 0.08))], bevel=0)


def p_knife(c):
    box((0, 0.12, 0.02), (0.05, 0.3, 0.02), [mat((0.76, 0.8, 0.86), rough=0.25)], bevel=0)
    box((0, -0.1, 0.025), (0.05, 0.18, 0.04), [mat((0.3, 0.17, 0.09))], bevel=0)


def p_shield(c):
    cone((0, 0, 0.5), 0.5, 0.5, 0.08, mat(c or (0.2, 0.3, 0.56)), rot=(math.pi / 2 - 0.25, 0, 0), verts=18)
    ball((0, -0.08, 0.5), 0.13, mat((0.7, 0.68, 0.66), rough=0.3))


def p_helm(c):
    m = mat(c or (0.5, 0.52, 0.58), rough=0.35)
    ball((0, 0, 0.16), 0.17, m, scale=(1, 1.1, 1.1))
    box((0, -0.17, 0.15), (0.2, 0.05, 0.05), [mat((0.02, 0.02, 0.03))], bevel=0)


def p_armour(c):
    m = mat(c or (0.55, 0.57, 0.63), rough=0.3)
    box((0, 0, 0.5), (0.08, 0.08, 1.0), WOOD(), bevel=0)
    ball((0, 0, 1.15), 0.32, m, scale=(1, 0.7, 1.2))
    for k in (-1, 1):
        ball((k * 0.36, 0, 1.38), 0.16, m)
    ball((0, 0, 1.75), 0.17, m, scale=(1, 1, 1.2))


def p_anvil(c):
    box((0, 0, 0.25), (0.5, 0.5, 0.5), WOOD(), bevel=0.04)
    box((0, 0, 0.6), (0.3, 0.24, 0.24), [mat(IRON)])
    box((0.05, 0, 0.78), (0.9, 0.3, 0.16), [mat(IRON)])
    box((0.2, 0, 0.88), (0.5, 0.08, 0.05), [mat((1.0, 0.42, 0.1), emit=4)], bevel=0)


def p_bell(c):
    w = WOOD()
    for k in (-1, 1):
        box((k * 1.0, 0, 1.3), (0.16, 0.16, 2.6), w)
    box((0, 0, 2.6), (2.4, 0.2, 0.2), w)
    bell_shape(0, 0, 1.3, 0.62, mat(c or (0.66, 0.46, 0.2), rough=0.35))
    box((0, 0, 0.7), (0.04, 0.04, 1.3), [mat((0.75, 0.62, 0.4))], bevel=0)


def p_bigbell(c):
    bell_shape(0, 0, 0, 1.2, mat(c or (0.62, 0.44, 0.2), rough=0.35))


def p_rope(c):
    m = mat(c or (0.74, 0.6, 0.38), grain=0.5)
    for i in range(4):
        cone((0, 0, 0.05 + i * 0.08), 0.32 - i * 0.03, 0.32 - i * 0.03, 0.07, m, verts=14)


def p_bellrope(c):
    box((0, 0, 2.4), (0.06, 0.06, 3.4), [mat((0.78, 0.64, 0.42))], bevel=0)
    box((0, 0, 1.2), (0.12, 0.12, 0.6), [mat(c or (0.7, 0.16, 0.14))])


def p_rail(c):
    box((0, 0, 0.95), (5.0, 0.07, 0.07), [mat((0.78, 0.64, 0.42))], bevel=0)
    for k in (-2.4, 0, 2.4):
        box((k, 0, 0.55), (0.1, 0.1, 1.1), WOOD(), bevel=0)


def p_net(c):
    m = mat(c or (0.7, 0.62, 0.44))
    for k in (-1, 1):
        box((k * 1.7, 0, 1.0), (0.1, 0.1, 2.0), WOOD(), bevel=0)
    for i in range(17):
        box((-1.6 + i * 0.2, 0, 1.1), (0.025, 0.02, 2.0), [m], rot=(0, 0.6, 0), bevel=0)
        box((-1.6 + i * 0.2, 0.02, 1.1), (0.025, 0.02, 2.0), [m], rot=(0, -0.6, 0), bevel=0)


def p_boat(c):
    m = mat(c or (0.3, 0.36, 0.4), grain=0.3)
    ball((0, 0, 0.3), 1.0, m, scale=(1.9, 0.62, 0.45))
    box((0, 0, 0.62), (3.0, 0.8, 0.1), [mat((0.1, 0.08, 0.07))], bevel=0.05)
    for k in (-0.6, 0.5):
        box((k, 0, 0.7), (0.2, 1.0, 0.07), WOOD(), bevel=0)
    box((0.2, -0.5, 0.85), (2.6, 0.06, 0.06), WOOD(1.4), rot=(0, 0.14, 0.2), bevel=0)


def p_ship(c):
    ship(0, 0, shades((0.12, 0.08, 0.07)), mat(c or (0.62, 0.1, 0.12), grain=0.2, scale=2))


def p_oar(c):
    box((0, 0, 1.1), (0.06, 0.06, 2.2), WOOD(1.4), rot=(0, 0.15, 0), bevel=0)
    box((0.18, 0, 2.2), (0.2, 0.05, 0.6), WOOD(1.4), rot=(0, 0.15, 0), bevel=0)


def p_signpost(c):
    w = WOOD()
    box((0, 0, 1.2), (0.14, 0.14, 2.4), w)
    box((0.5, -0.04, 2.1), (1.1, 0.08, 0.28), w, rot=(0, 0.05, 0))
    box((-0.45, -0.04, 1.7), (1.0, 0.08, 0.26), w, rot=(0, -0.08, 0))


def p_marker(c):
    box((0, 0, 0.8), (0.55, 0.36, 1.6), ROCK(), rot=(0, 0.05, 0), bevel=0.06)
    box((0, 0, 0.12), (1.0, 0.7, 0.26), ROCK(), bevel=0.05)
    if c:
        box((0, 0, 0.5), (0.6, 0.41, 0.07), [mat(c)], rot=(0, 0.05, 0), bevel=0)


def p_well(c):
    st, w = ROCK(), WOOD()
    for r in range(3):
        for i in range(12):
            a = i / 12 * math.tau
            box((math.cos(a) * 0.9, math.sin(a) * 0.9, 0.16 + r * 0.3), (0.5, 0.3, 0.29), st, rot=(0, 0, a + math.pi / 2), bevel=0.05)
    for k in (-1, 1):
        box((k * 1.0, 0, 1.4), (0.13, 0.13, 2.6), w)
    cone((0, 0, 2.2), 0.09, 0.09, 2.0, w[0], rot=(0, math.pi / 2, 0))
    for k in (-1, 1):
        box((0, k * 0.4, 2.9), (2.6, 1.0, 0.09), shades((0.5, 0.36, 0.17), grain=0.3), rot=(-k * 0.6, 0, 0))


def p_gate(c):
    w = WOOD()
    for k in (-1, 1):
        box((k * 1.9, 0, 1.6), (0.34, 0.34, 3.2), w)
    box((0, 0, 3.2), (4.6, 0.3, 0.3), w)
    for k in (-1, 1):
        for i in range(4):
            box((k * (0.35 + i * 0.4), 0.1, 1.1), (0.34, 0.1, 2.0), w)
        box((k * 0.95, 0.03, 1.5), (1.6, 0.08, 0.16), WOOD(0.7), bevel=0)


def p_barrier(c):
    w = WOOD()
    for k in (-1.8, 1.8):
        box((k, 0, 0.6), (0.2, 0.2, 1.2), w)
    box((0, -0.05, 1.05), (4.0, 0.14, 0.16), [mat(c or (0.68, 0.16, 0.12))])
    for i in range(4):
        box((-1.35 + i * 0.9, -0.06, 1.05), (0.4, 0.15, 0.17), [mat((0.88, 0.84, 0.74))], bevel=0)


def p_door(c):
    w = WOOD()
    for k in (-1, 1):
        box((k * 0.68, 0, 1.15), (0.16, 0.24, 2.3), w)
    box((0, 0, 2.35), (1.6, 0.26, 0.18), w)
    box((0, 0.02, 1.12), (1.2, 0.1, 2.24), [mat(c or (0.36, 0.2, 0.12), grain=0.4)])
    for z in (0.5, 1.8):
        box((-0.2, -0.05, z), (0.8, 0.03, 0.09), [mat(IRON)], bevel=0)
    ball((0.44, -0.08, 1.1), 0.06, mat(GOLD))


def p_opendoor(c):
    w = WOOD()
    for k in (-1, 1):
        box((k * 0.68, 0, 1.15), (0.16, 0.24, 2.3), w)
    box((0, 0, 2.35), (1.6, 0.26, 0.18), w)
    light = c or (1.0, 0.76, 0.42)
    dim = lambda k: [mat(tuple(v * k for v in light[:3]), emit=1.0)]
    box((0, 0.1, 1.12), (1.2, 0.05, 2.24), dim(0.8), bevel=0)
    # A room, not a lit sheet: floor, a table with a jug, a shelf.
    box((0, 0.06, 0.25), (1.2, 0.04, 0.5), dim(0.42), bevel=0)
    box((0.22, 0.04, 0.72), (0.6, 0.03, 0.07), dim(0.2), bevel=0)
    box((0.4, 0.04, 0.48), (0.07, 0.03, 0.46), dim(0.2), bevel=0)
    box((0.12, 0.04, 0.84), (0.13, 0.03, 0.2), dim(0.2), bevel=0)
    box((-0.2, 0.04, 1.62), (0.6, 0.03, 0.06), dim(0.3), bevel=0)
    for x in (-0.36, -0.2, -0.02):
        box((x, 0.04, 1.72), (0.09, 0.03, 0.16), dim(0.3), bevel=0)
    box((-1.1, -0.35, 1.12), (0.1, 1.0, 2.2), w, rot=(0, 0, 0.7))
    lamp((0, -0.8, 1.4), c or (1.0, 0.74, 0.42), 90, radius=0.6)


def p_rift(c):
    """The Tenebrous Door: tall, black, a hand's breadth open on white."""
    m = mat((0.015, 0.012, 0.03), rough=0.5)
    for k in (-1, 1):
        box((k * 1.45, 0, 4.0), (2.5, 0.5, 8.0), [m], bevel=0.05)
        for z in range(5):
            box((k * 1.45, -0.27, 1.0 + z * 1.5), (1.9, 0.05, 0.12), [mat((0.14, 0.09, 0.22))], bevel=0)
    box((0, 0.1, 4.0), (0.4, 0.2, 8.0), [mat(c or (0.9, 0.9, 1.0), emit=5)], bevel=0)
    lamp((0, -1.6, 3.0), c or (0.8, 0.8, 1.0), 700, radius=1.0)


def p_ladder(c):
    w = WOOD(1.2)
    for k in (-0.28, 0.28):
        box((k, 0, 1.8), (0.07, 0.07, 3.6), w, bevel=0)
    for i in range(10):
        box((0, 0, 0.3 + i * 0.35), (0.6, 0.05, 0.06), w, bevel=0)


def p_stairs(c):
    st = shades(c, grain=0.3) if c else ROCK()
    for i in range(9):
        box((0, i * 0.34, 0.12 + i * 0.24), (2.2, 0.4, 0.26), st, bevel=0)


def p_window(c):
    box((0, 0, 2.2), (1.3, 0.12, 1.7), [mat(c or (0.72, 0.84, 1.0), emit=1.5)], bevel=0)
    panes(0, -0.06, 2.2, 1.3, 1.7)


def p_tree(c):
    tree(0, 0, 6.5, shades(BARK, grain=0.4), shades(c or (0.1, 0.28, 0.08), n=8, spread=0.45))


def p_pine(c):
    pine(0, 0, 7.5, shades(BARK, grain=0.4), shades(c or (0.07, 0.2, 0.1), n=8, spread=0.45))


def p_baretree(c):
    bare_tree(0, 0, 4.6, shades((0.14, 0.11, 0.1), grain=0.4))


def p_rock(c):
    ball((0, 0, 0.3), 0.6, mat(c or (0.42, 0.41, 0.42), grain=0.5), scale=(1.3, 0.9, 0.8), rot=(0.2, 0.3, 0.4))


def p_crag(c):
    crag(0, 0, 4.5, 2.2, shades(c or (0.38, 0.37, 0.4), grain=0.5))


def p_logs(c):
    m = mat((0.4, 0.27, 0.15), grain=0.4)
    for x, z in ((-0.36, 0.17), (0, 0.17), (0.36, 0.17), (-0.18, 0.46), (0.18, 0.46), (0, 0.75)):
        cone((x, 0, z), 0.17, 0.17, 1.3, m, rot=(math.pi / 2, 0, 0), verts=10)
        cone((x, -0.655, z), 0.14, 0.14, 0.02, mat((0.76, 0.58, 0.34)), rot=(math.pi / 2, 0, 0), verts=10)


def p_log(c):
    cone((0, 0, 0.24), 0.24, 0.22, 2.0, mat((0.3, 0.2, 0.12), grain=0.5), rot=(0, math.pi / 2, 0), verts=12)


def p_stump(c):
    cone((0, 0, 0.24), 0.36, 0.3, 0.48, mat((0.3, 0.2, 0.12), grain=0.5), verts=12)
    cone((0, 0, 0.485), 0.27, 0.27, 0.02, mat((0.74, 0.56, 0.34)), verts=12)


def p_fence(c):
    fence(-2.7, 2.7, 0, WOOD())


def p_wall(c):
    wall(-3, 3, 0, 0, 1.3, shades(c, grain=0.3) if c else ROCK(), bw=0.7, bh=0.36, depth=0.5, ruin=0.2)


def p_column(c):
    column(0, 0, 5.0, shades(c, grain=0.3) if c else ROCK())


def p_brokencolumn(c):
    column(0, 0, 2.2, shades(c, grain=0.3) if c else ROCK(), broken=True)


def p_statue(c):
    m = c or (0.6, 0.58, 0.56)
    box((0, 0, 0.5), (1.2, 1.2, 1.0), ROCK(), bevel=0.05)
    body(0, 0, 2.4, m, hair=m, skirt=True, z=1.0, skin=m)


def p_throne(c):
    g = shades((0.72, 0.52, 0.2), grain=0.2)
    for i in range(3):
        box((0, 0.2 - i * 0.1, 0.13 + i * 0.2), (3.6 - i * 0.7, 2.6 - i * 0.6, 0.22), ROCK(), bevel=0)
    box((0, 0.1, 1.05), (1.1, 0.9, 0.24), g)
    box((0, 0.5, 2.1), (1.2, 0.2, 2.4), g)
    box((0, 0.39, 2.0), (0.86, 0.04, 1.8), [mat(c or (0.52, 0.08, 0.12))], bevel=0)
    for k in (-1, 1):
        box((k * 0.56, 0.05, 1.35), (0.16, 0.8, 0.5), g)
        ball((k * 0.52, 0.5, 3.4), 0.13, mat(GOLD))


def p_altar(c):
    box((0, 0, 0.5), (2.0, 0.8, 1.0), ROCK(), bevel=0.04)
    box((0, 0, 1.03), (2.3, 1.0, 0.1), ROCK(1.2), bevel=0.02)
    box((0, -0.42, 0.72), (0.8, 0.03, 0.6), [mat(c or (0.75, 0.58, 0.2))], bevel=0)


def p_stove(c):
    box((0, 0, 0.6), (1.1, 0.8, 1.2), [mat((0.12, 0.11, 0.12))])
    box((0, -0.41, 0.5), (0.5, 0.04, 0.36), [mat((1.0, 0.45, 0.12), emit=4)], bevel=0)
    cone((0.3, 0, 2.3), 0.12, 0.12, 2.4, mat((0.1, 0.1, 0.11)))
    ball((-0.2, 0, 1.34), 0.2, mat((0.5, 0.28, 0.16)), scale=(1, 1, 0.8))
    lamp((0, -1.0, 0.7), (1.0, 0.5, 0.2), 90)


def p_wheel(c):
    wheel(0, 0, 0.62, 0.6, mat(c or (0.4, 0.26, 0.14)))


def p_hay(c):
    m = mat(c or (0.8, 0.6, 0.24), grain=0.6)
    ball((0, 0, 0.3), 0.9, m, scale=(1.3, 0.9, 0.9))
    b = Bits('hay', 1)
    for i in range(80):
        a = b.r.uniform(0, 3.14)
        q = b.r.uniform(0, 1.1)
        b.block((math.cos(a) * 1.05 * (1 - q * 0.5), -0.75 * (1 - q * 0.6), q), (0.3, 0.03, 0.03), tone((0.86, 0.66, 0.28), b.r.uniform(0.6, 1.3)), rot=(0, b.r.uniform(-1, 1), 0))
    b.done()


def p_sheaves(c):
    for x in (-0.6, 0, 0.6):
        m = mat(c or (0.86, 0.64, 0.24), grain=0.6)
        cone((x, 0, 0.35), 0.3, 0.12, 0.7, m, verts=12)
        cone((x, 0, 0.9), 0.12, 0.32, 0.45, m, verts=12)


def p_flowers(c):
    for i in range(16):
        x, y = random.uniform(-0.8, 0.8), random.uniform(-0.4, 0.4)
        h = random.uniform(0.2, 0.42)
        box((x, y, h / 2), (0.02, 0.02, h), [mat((0.18, 0.4, 0.14))], bevel=0)
        ball((x, y, h), 0.06, mat(c or random.choice(((0.9, 0.3, 0.35), (0.95, 0.8, 0.3), (0.6, 0.45, 0.85)))))


def p_roses(c):
    blob((0, 0, 0.7), 0.9, shades((0.1, 0.26, 0.09)), squash=0.9)
    for i in range(18):
        a, t = random.uniform(3.3, 6.1), random.uniform(0.2, 1.3)
        ball((math.cos(a) * 0.9, math.sin(a) * 0.85, t), 0.09, mat(c or (0.82, 0.1, 0.16)))


def p_grave(c):
    ball((0, 0, 0.05), 0.6, mat((0.26, 0.2, 0.14), grain=0.5), scale=(0.7, 1.4, 0.35))
    box((0, 0.9, 0.5), (0.6, 0.14, 1.0), ROCK(), bevel=0.05)


def p_woodgrave(c):
    ball((0, 0, 0.05), 0.6, mat((0.26, 0.2, 0.14), grain=0.5), scale=(0.7, 1.4, 0.35))
    box((0, 0.9, 0.55), (0.1, 0.07, 1.1), WOOD(), bevel=0)
    box((0, 0.88, 0.8), (0.55, 0.06, 0.1), WOOD(), bevel=0)


def p_cairn(c):
    for i, (x, z, r) in enumerate(((-0.4, 0.2, 0.36), (0.38, 0.2, 0.34), (0, 0.22, 0.4), (-0.18, 0.6, 0.28), (0.2, 0.6, 0.27), (0, 0.95, 0.24), (0, 1.25, 0.16))):
        ball((x, -0.05 * (i % 2), z), r, mat(tone((0.46, 0.45, 0.46), 0.8 + i * 0.06), grain=0.5), scale=(1.1, 0.9, 0.75))


def p_dragon(c):
    dragon(0, 0, 2.2, 1.0, c or (0.5, 0.16, 0.12))


def p_dragonleft(c):
    dragon(0, 0, 2.2, 1.0, c or (0.5, 0.16, 0.12), flip=True)


def p_ballista(c):
    engine(0, 0, 1.0)


def p_house(c):
    house(0, 0, 5.0, 4.0, 2.7, shades(c or (0.7, 0.6, 0.46), grain=0.25), shades((0.44, 0.26, 0.16), grain=0.3), lit=INFO['hour'] in ('night', 'dusk', 'raid'))


def p_burnthouse(c):
    w = shades((0.13, 0.11, 0.11), grain=0.5)
    wall(-2.4, 2.4, 0, 0, 2.2, shades((0.2, 0.18, 0.18), grain=0.4), ruin=0.8)
    for i in range(5):
        box((-2 + i, 0.6, 1.6), (0.16, 0.16, 3.2), w, rot=(random.uniform(-0.3, 0.3), random.uniform(-0.4, 0.4), 0), bevel=0)
    cloud(0, 3, 4, 0.8, (0.2, 0.19, 0.2))


def p_tent(c):
    tent(0, 0, shades(c or (0.66, 0.58, 0.44), grain=0.2))


def p_tower(c):
    tower(0, 0, 1.6, 9, ROCK(), roof=shades(c or (0.34, 0.18, 0.18)), lit=INFO['hour'] in ('night', 'dusk', 'raid'))


def p_broom(c):
    box((0, 0, 0.95), (0.05, 0.05, 1.7), WOOD(1.3), rot=(0, 0.2, 0), bevel=0)
    cone((-0.18, 0, 0.18), 0.2, 0.06, 0.4, mat((0.74, 0.56, 0.26), grain=0.6), rot=(0, 0.2, 0))


def p_spade(c):
    box((0, 0, 0.85), (0.05, 0.05, 1.3), WOOD(1.3), bevel=0)
    box((0, 0, 0.2), (0.24, 0.04, 0.4), [mat((0.5, 0.52, 0.56), rough=0.4)], bevel=0)


def p_tools(c):
    for i in range(5):
        box((-0.8 + i * 0.4, 0, 1.7), (0.05, 0.05, 0.6), WOOD(1.2), bevel=0)
        box((-0.8 + i * 0.4, -0.02, 2.0), (0.24, 0.07, 0.14), [mat((0.5, 0.52, 0.57), rough=0.35)], bevel=0)
    box((0, 0.04, 2.1), (2.2, 0.06, 0.12), WOOD(), bevel=0)


def p_crown(c):
    m = mat(c or GOLD, rough=0.25)
    cone((0, 0, 0.1), 0.2, 0.21, 0.12, m, verts=18)
    for i in range(8):
        a = i / 8 * math.tau
        cone((math.cos(a) * 0.19, math.sin(a) * 0.19, 0.24), 0.05, 0, 0.18, m, verts=4)
        ball((math.cos(a) * 0.21, math.sin(a) * 0.21, 0.1), 0.03, mat(random.choice(((0.8, 0.1, 0.14), (0.14, 0.3, 0.8)))))


def p_ring(c):
    bpy.ops.mesh.primitive_torus_add(major_radius=0.12, minor_radius=0.022, location=(0, 0, 0.13), rotation=(math.pi / 2 - 0.3, 0, 0.3))
    bpy.context.object.data.materials.append(mat(c or GOLD, rough=0.2))


def p_pendant(c):
    box((0, 0.1, 0.01), (0.02, 0.5, 0.015), [mat((0.7, 0.6, 0.36))], rot=(0, 0, 0.4), bevel=0)
    ball((0.05, -0.15, 0.05), 0.1, mat(c or (0.9, 0.24, 0.1), emit=1.6), scale=(0.8, 1.1, 0.5))


def p_coins(c):
    for i in range(16):
        cone((random.uniform(-0.24, 0.24), random.uniform(-0.16, 0.16), 0.02 + (i % 4) * 0.025), 0.06, 0.06, 0.02, mat(c or (0.76, 0.76, 0.8), rough=0.25), verts=12)


def p_scales(c):
    g = mat(c or (0.8, 0.62, 0.26), rough=0.3)
    cone((0, 0, 0.03), 0.16, 0.12, 0.06, g, verts=12)
    box((0, 0, 0.36), (0.035, 0.035, 0.66), [g], bevel=0)
    box((0, 0, 0.68), (0.7, 0.03, 0.03), [g], rot=(0, 0.12, 0), bevel=0)
    for k in (-1, 1):
        cone((k * 0.34, 0, 0.4 - k * 0.04), 0.03, 0.14, 0.05, g, verts=12)
        for q in (-0.08, 0.08):
            box((k * 0.34 + q, 0, 0.54 - k * 0.04), (0.01, 0.01, 0.26), [g], bevel=0)


def p_doll(c):
    m = mat(c or (0.74, 0.56, 0.36))
    cone((0, 0, 0.12), 0.1, 0.05, 0.24, m)
    ball((0, 0, 0.29), 0.075, m)


def p_spoonhorse(c):
    m = mat(c or (0.62, 0.42, 0.22))
    ball((0, 0, 0.2), 0.12, m, scale=(1.5, 0.7, 0.8))
    ball((0.2, 0, 0.36), 0.07, m, scale=(1.4, 0.8, 0.9))
    for x in (-0.1, 0.1):
        box((x, 0, 0.08), (0.04, 0.1, 0.18), [m], bevel=0)


def p_thread(c):
    m = mat(c or (0.75, 0.12, 0.12))
    cone((0, 0, 0.1), 0.1, 0.1, 0.2, m, rot=(0, math.pi / 2, 0), verts=12)
    for i in range(9):
        box((0.1 + i * 0.07, -0.12 + math.sin(i) * 0.05, 0.012), (0.09, 0.016, 0.012), [m], rot=(0, 0, math.cos(i) * 0.6), bevel=0)


def p_glove(c):
    m = mat(c or (0.12, 0.1, 0.1))
    box((0, 0, 0.04), (0.2, 0.26, 0.07), [m])
    for f in range(4):
        box((-0.07 + f * 0.047, 0.2, 0.04), (0.04, 0.2, 0.05), [m], bevel=0)
    box((0.13, 0.05, 0.04), (0.04, 0.16, 0.05), [m], rot=(0, 0, -0.6), bevel=0)


def p_boots(c):
    for k in (-0.14, 0.14):
        box((k, 0, 0.2), (0.17, 0.2, 0.36), [mat(c or (0.26, 0.15, 0.08))])
        box((k, -0.1, 0.06), (0.17, 0.36, 0.12), [mat(c or (0.26, 0.15, 0.08))])


def p_egg(c):
    ball((0, 0, 0.3), 0.25, mat(c or (0.6, 0.3, 0.2), grain=0.6, rough=0.5), scale=(1, 1, 1.35))


def p_feather(c):
    box((0, 0, 0.02), (0.09, 0.5, 0.012), [mat(c or (0.07, 0.07, 0.1))], rot=(0, 0, 0.5), bevel=0)


def p_crow(c):
    m = mat((0.04, 0.04, 0.06), rough=0.5)
    ball((0, 0, 0.2), 0.14, m, scale=(1.5, 0.8, 0.9), rot=(0, -0.3, 0))
    ball((0.2, 0, 0.36), 0.085, m)
    cone((0.32, 0, 0.35), 0.035, 0, 0.14, mat((0.2, 0.18, 0.16)), rot=(0, math.pi / 2, 0))
    box((-0.26, 0, 0.13), (0.26, 0.08, 0.03), [m], rot=(0, 0.3, 0), bevel=0)


def p_hen(c):
    m = mat(c or (0.72, 0.4, 0.2))
    ball((0, 0, 0.24), 0.17, m, scale=(1.3, 0.8, 1))
    ball((0.2, 0, 0.44), 0.08, m)
    ball((0.2, 0, 0.54), 0.045, mat((0.8, 0.1, 0.1)))


def p_cat(c):
    m = mat(c or (0.12, 0.1, 0.11))
    ball((0, 0, 0.16), 0.13, m, scale=(1.7, 0.8, 1.0))
    ball((0.22, 0, 0.3), 0.09, m)
    for k in (-0.05, 0.05):
        cone((0.22 + k, 0, 0.4), 0.03, 0, 0.08, m, verts=4)
    box((-0.28, 0, 0.3), (0.04, 0.04, 0.34), [m], rot=(0, -0.3, 0), bevel=0)


def p_rubble(c):
    for i in range(16):
        s = random.uniform(0.15, 0.5)
        box((random.gauss(0, 0.8), random.gauss(0, 0.4), s * 0.35), (s * 1.3, s, s * 0.8), shades(c, grain=0.4) if c else ROCK(0.9), rot=(random.uniform(-0.4, 0.4), random.uniform(-0.4, 0.4), random.uniform(0, 3)))


def p_glow(c):
    lamp((0, -0.3, 0.6), c or (0.6, 0.5, 1.0), 260, radius=0.6)


def p_orb(c):
    ball((0, 0, 0.3), 0.16, mat(c or (0.6, 0.6, 1.0), emit=5))
    lamp((0, -0.5, 0.4), c or (0.6, 0.6, 1.0), 110, radius=0.3)


def p_smoke(c):
    m = mat(c or (0.3, 0.29, 0.31))
    for i in range(8):
        blob((i * 0.22 + random.uniform(-0.2, 0.2), 0, 0.8 + i * 0.75), 0.4 + i * 0.13, [m], squash=0.7)


def p_bigfire(c):
    fire(0, 0, 1.0, 900)


def p_shadow(c):
    shade(0, 0, mat(c or (0.012, 0.01, 0.025)), mat((0.9, 0.92, 1.0), emit=8))


def p_bridge(c):
    w = WOOD()
    for i in range(14):
        box((0, -3 + i * 0.5, 0.3 + math.sin(i / 13 * 3.14) * 0.5), (2.2, 0.44, 0.1), w, bevel=0)
    for k in (-1, 1):
        for i in range(5):
            box((k * 1.05, -3 + i * 1.6, 0.95), (0.1, 0.1, 1.2), w, bevel=0)
        box((k * 1.05, 0.2, 1.45), (0.08, 6.6, 0.08), w, bevel=0)


def p_stall(c):
    w = WOOD()
    for x in (-1.2, 1.2):
        for y in (-0.5, 0.5):
            box((x, y, 1.1), (0.09, 0.09, 2.2), w, bevel=0)
    for i in range(6):
        box((-1.1 + i * 0.44, -0.1, 2.3), (0.44, 1.7, 0.06), [mat((0.92, 0.88, 0.78) if i % 2 else (c or (0.72, 0.18, 0.14)))], rot=(0.35, 0, 0), bevel=0)
    box((0, -0.2, 0.85), (2.5, 0.9, 0.1), w)
    for i in range(12):
        ball((-1.0 + i % 6 * 0.4, -0.4 + i // 6 * 0.36, 0.99), 0.13, mat(random.choice(((0.8, 0.5, 0.2), (0.76, 0.2, 0.14), (0.4, 0.56, 0.24), (0.9, 0.78, 0.5)))))


def p_curtain(c):
    for i in range(7):
        box((-0.9 + i * 0.3, (i % 2) * 0.06, 1.7), (0.32, 0.1, 3.4), [mat(tone(c or (0.44, 0.1, 0.14), 0.85 + (i % 2) * 0.3))], bevel=0.04)


def p_rug(c):
    box((0, 0, 0.02), (3.2, 2.0, 0.03), [mat(c or (0.5, 0.12, 0.12), grain=0.3)], bevel=0)
    for k in (-1, 1):
        box((0, k * 0.85, 0.04), (3.0, 0.08, 0.02), [mat((0.86, 0.68, 0.34))], bevel=0)


def p_picture(c):
    box((0, 0, 2.3), (1.0, 0.07, 1.3), [mat(GOLD)], bevel=0.02)
    box((0, -0.04, 2.3), (0.82, 0.03, 1.1), [mat((0.12, 0.09, 0.09))], bevel=0)
    ball((0, -0.06, 2.46), 0.16, mat(SKINS[0]), scale=(0.9, 0.2, 1.1))
    box((0, -0.06, 2.0), (0.5, 0.02, 0.46), [mat(c or (0.4, 0.12, 0.16))], bevel=0.05)


def p_mirror(c):
    box((0, 0, 1.4), (1.0, 0.1, 2.2), [mat(GOLD)], bevel=0.03)
    box((0, -0.06, 1.4), (0.8, 0.02, 1.95), [mat(c or (0.62, 0.72, 0.82), rough=0.05, emit=0.2)], bevel=0)


def p_lute(c):
    m = mat(c or (0.62, 0.36, 0.16))
    ball((0, 0, 0.3), 0.26, m, scale=(1, 0.5, 1.25))
    box((0, 0, 0.9), (0.08, 0.06, 0.8), WOOD(), bevel=0)


def p_candles(c):
    for i in range(6):
        x, y, h = -0.4 + i * 0.16, (i % 2) * 0.16, 0.12 + (i * 7 % 4) * 0.05
        cone((x, y, h / 2), 0.035, 0.03, h, mat((0.93, 0.88, 0.74)))
        ball((x, y, h + 0.05), 0.035, mat((1.0, 0.8, 0.4), emit=14))
    lamp((0, -0.3, 0.5), (1.0, 0.7, 0.36), 90, radius=0.2)


def p_brazier(c):
    for a in (0.5, 2.6, 4.7):
        box((math.cos(a) * 0.2, math.sin(a) * 0.2, 0.4), (0.05, 0.05, 0.8), [mat(IRON)], bevel=0)
    cone((0, 0, 0.85), 0.2, 0.36, 0.24, mat(IRON), verts=12)
    fire(0, 0, 0.22, 200, z=0.95)


def p_cage(c):
    m = mat(IRON)
    for i in range(9):
        box((-1.0 + i * 0.25, 0, 1.1), (0.05, 0.05, 2.2), [m], bevel=0)
    for z in (0.05, 2.2):
        box((0, 0, z), (2.2, 0.08, 0.1), [m], bevel=0)


def p_loom(c):
    w = WOOD()
    for k in (-0.8, 0.8):
        box((k, 0, 1.0), (0.12, 0.6, 2.0), w)
    box((0, 0, 1.95), (1.8, 0.12, 0.12), w)
    for i in range(14):
        box((-0.65 + i * 0.1, -0.05, 1.2), (0.05, 0.02, 1.5), [mat((0.9, 0.86, 0.74))], bevel=0)
    box((0, -0.07, 0.75), (1.4, 0.03, 0.6), [mat(c or (0.3, 0.42, 0.6))], bevel=0)


def p_chain(c):
    for i in range(12):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.1, minor_radius=0.025, location=(-1.1 + i * 0.2, math.sin(i) * 0.05, 0.06), rotation=(0 if i % 2 else 1.2, 0, 0))
        bpy.context.object.data.materials.append(mat(c or (0.3, 0.3, 0.34), rough=0.35))


def p_cloth(c):
    ball((0, 0, 0.05), 0.4, mat(c or (0.6, 0.16, 0.16)), scale=(1.5, 1.0, 0.25))


def p_snowdrift(c):
    ball((0, 0, 0), 1.2, mat((0.86, 0.9, 0.97)), scale=(1.8, 1.0, 0.35))


def p_puddle(c):
    cone((0, 0, 0.03), 0.9, 0.9, 0.02, mat(c or (0.3, 0.38, 0.5), rough=0.05), verts=20)


def p_stalks(c):
    b = Bits('stalks', 2)
    for i in range(150):
        h = b.r.uniform(0.5, 1.0)
        b.block((b.r.uniform(-2, 2), b.r.uniform(-1, 1), h / 2), (0.035, 0.035, h), tone(c or (0.8, 0.62, 0.24), b.r.uniform(0.7, 1.3)), rot=(0, b.r.uniform(-0.15, 0.15), 0))
    b.done()


def p_lineofwash(c):
    for k in (-2.2, 2.2):
        box((k, 0, 1.1), (0.09, 0.09, 2.2), WOOD(), bevel=0)
    box((0, 0, 2.1), (4.4, 0.03, 0.03), [mat((0.8, 0.7, 0.5))], bevel=0)
    for i in range(5):
        box((-1.6 + i * 0.8, 0, 1.65), (0.6, 0.04, 0.85), [mat(((0.9, 0.88, 0.82), (0.3, 0.42, 0.56), (0.72, 0.26, 0.2))[i % 3])], rot=(0, random.uniform(-0.06, 0.06), 0), bevel=0)


PROPS = {n[2:]: f for n, f in list(globals().items()) if n.startswith('p_') and callable(f)}
PROPS.update({
    'table': lambda c: table(0, 0, 2.6, 1.2, WOOD()), 'longtable': lambda c: table(0, 0, 5.4, 1.3, WOOD()),
    'desk': lambda c: (table(0, 0, 2.0, 1.0, WOOD()), box((0, -0.4, 0.42), (1.9, 0.06, 0.7), WOOD(), bevel=0)),
    'bed': lambda c: bed(0, 0, WOOD(), c or (0.36, 0.3, 0.42)), 'cot': lambda c: bed(0, 0, WOOD(), c or (0.72, 0.7, 0.66), l=1.9, w=0.8, z=0.4),
    'hearth': lambda c: hearth(0, 0.8, ROCK(0.8), 380), 'candle': lambda c: candle(0, 0, 0, 55),
    'lantern': lambda c: lantern(0, 0, 0.2, watts=90), 'torch': lambda c: torch(0, 0, 2.2, 160),
    'fire': lambda c: fire(0, 0, 0.4, 360), 'horse': lambda c: horse(0, 0, c or (0.34, 0.2, 0.11)),
    'horseright': lambda c: horse(0, 0, c or (0.34, 0.2, 0.11), d=1), 'ox': lambda c: ox(0, 0),
    'sheep': lambda c: sheep(0, 0, shades(c or (0.86, 0.83, 0.76), spread=0.08)), 'lamb': lambda c: sheep(0, 0, shades((0.95, 0.93, 0.88), spread=0.05), s=0.55),
    'dog': lambda c: dog(0, 0, **({'color': c} if c else {})), 'jar': lambda c: jar(0, 0, shades(c or (0.6, 0.34, 0.2)), h=1.1),
    'doorway': PROPS['opendoor'],
})


CLOSE = [False]


def set_down(fn, x, y, z, s, yaw, color):
    from mathutils import Matrix
    old = set(bpy.data.objects)
    fn(color)
    bpy.context.view_layer.update()
    M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(yaw), 4, 'Z') @ Matrix.Scale(s, 4)
    for o in [o for o in bpy.data.objects if o not in old]:
        o.matrix_world = M @ o.matrix_world
        if CLOSE[0] and o.type == 'LIGHT':  # a candle a foot away
            o.data.energy *= 0.22


# --- people

def lying(x, y, z, cloth, h, hair, skin, covered):
    s = h / 1.7
    ball((x + 0.15 * s, y, z + 0.17), 0.3 * s, mat(cloth), scale=(2.5, 0.8, 0.55))
    ball((x - 0.78 * s, y - 0.03, z + 0.2), 0.15 * s, mat(skin))
    ball((x - 0.86 * s, y, z + 0.22), 0.155 * s, mat(hair))
    if covered:
        box((x + 0.3 * s, y, z + 0.2), (1.5 * s, 0.62 * s, 0.28), [mat((0.72, 0.68, 0.58), grain=0.2)], bevel=0.1)


def who(name):
    """(cloth, height, skirt, tool, hair, skin) for a name or a kind."""
    if name in CASTING:
        c = CASTING[name]
        lin = lambda v: tuple((q / 255) ** 1.7 for q in v)
        h = {'young': 1.62, 'child': 1.12}.get(c.get('age'), 1.64 if c.get('fem') else 1.76)
        if name in ('tob', 'fen', 'pip', 'mop', 'tibb', 'child', 'boy', 'girl', 'pim', 'wick', 'nan'):
            h = 1.2
        if name in ('sorne', 'dagna', 'torvald', 'brakka'):
            h = 1.35
        cloth = tuple(max(0.03, q) for q in HEX(c.get('cloth', '#5B6C8C').lstrip('#')))
        return cloth, h, c.get('fem') and c.get('wear') not in ('armor', 'armour', 'plate'), None, lin(c['hair_rgb']), lin(c['skin_rgb'])
    cl, h, sk, tool = KINDS[name]
    skin = {'orc': GREEN, 'legion': (0.5, 0.5, 0.56)}.get(name)
    hair = {'oldman': (0.7, 0.7, 0.7), 'oldwoman': (0.75, 0.74, 0.73), 'legion': (0.05, 0.05, 0.08), 'soldier': (0.42, 0.44, 0.5), 'reach': (0.36, 0.34, 0.34)}.get(name)
    return cl or random.choice(DRAB), h * random.uniform(0.97, 1.03), sk, tool, hair, skin


def put(name, x, y, z, poses, color):
    if name == 'hero':
        if 'sit' in poses or 'chair' in poses:
            if 'chair' in poses:
                set_down(p_stump if INFO['interior'] is False else p_bench, x, y, z, 0.8, 0, None)
            seated(x, y, color or HERO, h=1.75, z=z + (0.42 if 'chair' in poses else 0), back='face' not in poses)
        elif 'lie' in poses or 'bed' in poses:
            lying(x, y, z + (0.62 if 'bed' in poses else 0), HERO, 1.72, (0.3, 0.16, 0.07), SKINS[0], 'bed' in poses)
        elif 'kneel' in poses:  # one knee down: a head taller than somebody sitting
            seated(x, y, color or HERO, h=1.75, z=z + 0.2, back='face' not in poses)
        elif 'face' in poses:
            person(x, y, color or HERO, h=1.72, hair=(0.3, 0.16, 0.07), z=z)
        elif 'ride' in poses:
            horse(x, y, (0.42, 0.28, 0.16), d=1)
            seated(x, y, HERO, h=1.6, z=1.5, back=True)
        else:
            figure(x, y, color or HERO, h=1.75, staff=not INFO['interior'] and 'nostaff' not in poses, z=z)
        return
    if name == 'herald_unbound':  # a grey coat, a hood, and a mask as smooth as an egg
        h = 1.86
        body(x, y, h, (0.075, 0.07, 0.1), hood=True, cloak=True, skirt=True, z=z)
        ball((x, y - 0.17 * h / 1.8, z + h * 0.895), 0.135 * h, mat((0.86, 0.84, 0.9), emit=0.35), scale=(0.74, 0.62, 1.0))
        return
    cloth, h, skirt, tool, hair, skin = who(name)
    cloth = color or cloth
    skin = skin or random.choice(SKINS)
    hair = hair or random.choice(HAIRS)
    if 'ride' in poses:
        horse(x, y, random.choice(((0.3, 0.18, 0.1), (0.5, 0.42, 0.34), (0.12, 0.1, 0.1))), d=random.choice((-1, 1)))
        seated(x, y, cloth, h=h * 0.95, hair=hair, z=z + 1.5)
    elif 'sit' in poses or 'kneel' in poses:
        seated(x, y, cloth, h=h, hair=hair, z=z, back='back' in poses)
    elif 'chair' in poses:
        set_down(p_chair, x, y + (0.1 if 'back' not in poses else -0.1), z, 1, 180 if 'back' in poses else 0, None)
        seated(x, y, cloth, h=h, hair=hair, z=z + 0.46, back='back' in poses)
    elif 'lie' in poses or 'bed' in poses:
        lying(x, y, z + (0.62 if 'bed' in poses else 0.0), cloth, h, hair, skin, 'bed' in poses)
    elif 'back' in poses:
        body(x, y, h, cloth, back=True, hair=hair, skirt=skirt, z=z)
    elif 'hood' in poses:
        body(x, y, h, cloth, hood=True, cloak=True, z=z)
    else:
        person(x, y, cloth, h=h, hair=hair, skirt=skirt, z=z, skin=skin, tool=tool if tool and 'arm' not in poses else (h * 1.35 if 'spear' in poses else None))
        if 'arm' in poses:
            stroke(f'arm{x}{y}', [(x + h * 0.14, y, z + h * 0.74, h * 0.045), (x + h * 0.3, y - 0.12, z + h * 0.8, h * 0.036), (x + h * 0.42, y - 0.2, z + h * 0.98, h * 0.028)], cloth)
        if 'carry' in poses:
            box((x, y - h * 0.2, z + h * 0.56), (h * 0.34, h * 0.2, h * 0.18), [mat((0.7, 0.58, 0.36), grain=0.3)])


# --- places

def out(s, h, grass=(0.13, 0.28, 0.08), lane=True, trees=0, pines=0, r=None, leaf=(0.1, 0.3, 0.08), road=(0.44, 0.34, 0.22)):
    r = r or random
    side = lambda k, near: ((1 if k % 2 else -1) * r.uniform(5.5, 13), r.uniform(near, 22), r.uniform(6, 10))
    bend = r.uniform(-3, 3)
    return land(s, h if h in ('day', 'gold', 'dusk', 'grey', 'night', 'red', 'rain_dusk', 'raid', 'predawn', 'last') else 'day', grass=grass, road=road, leaf=leaf,
                lane=(0, -14, bend, 50, 1.5, 0.7) if lane else None, trees=[side(k, 5) for k in range(trees)], pines=[side(k, 5) for k in range(pines)], n=9000)


def inn(s, h, w, d, ht, walls, floor, warm=(1.0, 0.78, 0.54), window_at=(), dark=False):
    """A room at an hour: what the windows show, and a soft fill."""
    room(s, w, d, ht, shades(walls, n=1, grain=0.35), shades(floor, n=1, grain=0.4), y0=-9)
    night = h in ('night', 'raid')
    INFO['hour'] = h
    glass = {'day': (0.74, 0.86, 1.0), 'gold': (1.0, 0.78, 0.46), 'dusk': (1.0, 0.5, 0.32), 'grey': (0.66, 0.7, 0.78), 'predawn': (0.8, 0.66, 0.66), 'rain_dusk': (0.36, 0.38, 0.52)}.get(h, (0.05, 0.07, 0.2))
    for x in window_at:
        box((x, d - 0.22, ht * 0.56), (1.2, 0.1, ht * 0.34), [mat(glass, emit=0.5 if night else 1.4)], bevel=0)
        panes(x, d - 0.29, ht * 0.56, 1.2, ht * 0.34)
        if not night:
            lamp((x, d - 1.2, ht * 0.56), glass, 90, radius=0.6)
    fill = 0.45 if dark else 0.75 if night else 1.0
    lamp((0, -3.4, ht * 0.8), warm, 330 * fill, radius=1.0)
    lamp((0, d * 0.45, ht - 0.5), warm, 150 * fill, radius=0.8)
    haze(0.011, warm, size=40)


def w_road(s, h, r, v):
    out(s, h, trees=5, r=r)


def w_highroad(s, h, r, v):
    out(s, h, grass=(0.24, 0.26, 0.14), trees=2, r=r)
    for y in (6, 14, 24):
        set_down(p_marker, r.choice((-2.4, 2.4)), y, 0.2, 1, 0, None)


def w_meadow(s, h, r, v):
    out(s, h, lane=False, trees=4, r=r)


def w_forest(s, h, r, v):
    out(s, h, grass=(0.09, 0.2, 0.08), pines=11, trees=3, r=r)
    for i in range(12):
        pine(r.uniform(-22, 22), r.uniform(16, 32), r.uniform(9, 14), shades(BARK, grain=0.4), shades((0.06, 0.18, 0.09), n=6, spread=0.4))


def w_grove(s, h, r, v):
    out(s, h, grass=(0.1, 0.28, 0.16), lane=False, trees=8, leaf=(0.16, 0.38, 0.26), r=r)
    for i in range(14):
        ball((r.uniform(-9, 9), r.uniform(4, 16), r.uniform(1.5, 6)), 0.07, mat((0.7, 1.0, 0.8), emit=10))


def w_moor(s, h, r, v):
    out(s, h, grass=(0.26, 0.24, 0.16), r=r)
    rocks((-14, 14, 4, 22), 22, 0.8, ROCK(0.8))
    for i in range(3):
        bare_tree(r.choice((-1, 1)) * r.uniform(5, 11), r.uniform(8, 18), r.uniform(3, 5), shades((0.14, 0.11, 0.1)))


def w_ridge(s, h, r, v):
    countryside(s, h)
    meadow((0.24, 0.27, 0.17), area=(-30, 30, -13, 40), n=6000)
    for x, y, t, w in ((-10, 16, 9, 5), (10, 18, 11, 5.5), (-3, 34, 15, 9), (17, 30, 13, 8), (-20, 26, 12, 7)):
        crag(x + r.uniform(-1, 1), y, t, w, ROCK(0.8), mat((0.9, 0.93, 1.0)) if v == 'snow' else None)
    rocks((-9, 9, 2, 12), 14, 0.5, ROCK(0.85))
    if h == 'night':
        stars(150)
    haze(0.006, (0.75, 0.8, 0.95), size=260)


def w_snow(s, h, r, v):
    countryside(s, h if h in ('night', 'dusk') else 'grey')  # any warmer and it is sand
    ground(shades((0.8, 0.85, 0.94), n=1, grain=0.15), size=90, bumps=0.3)
    for i in range(9):
        pine(r.choice((-1, 1)) * r.uniform(5, 15), r.uniform(7, 24), r.uniform(6, 10), shades(BARK), shades((0.6, 0.7, 0.74), n=6, spread=0.3))
    strip(0, -14, r.uniform(-2, 2), 50, 1.3, 0.7, mat((0.58, 0.6, 0.68), grain=0.3), z=0.33)
    haze(0.008, (0.85, 0.9, 1.0), size=260)


def w_river(s, h, r, v):
    out(s, h, lane=False, trees=5, r=r)
    water(5, 12, (0.2, 0.36, 0.46) if h != 'night' else (0.05, 0.1, 0.22), level=0.42)
    rocks((-8, 8, 4.6, 6), 14, 0.35, ROCK())


def w_ford(s, h, r, v):
    out(s, h, trees=4, r=r)
    water(4.6, 9, (0.24, 0.38, 0.46), level=0.42)
    for i in range(7):
        ball((r.uniform(-0.7, 0.7), 4.8 + i * 0.62, 0.42), 0.36, random.choice(ROCK()), scale=(1.3, 0.9, 0.4))


def w_shore(s, h, r, v):
    countryside(s, h)
    ground(shades((0.56, 0.48, 0.36), n=1, grain=0.3), size=60, bumps=0.08)
    water(8, 300, (0.2, 0.36, 0.46) if h != 'night' else (0.04, 0.08, 0.18), level=0.12)
    rocks((-10, 10, 5, 9), 16, 0.5, ROCK(0.7))
    if h == 'night':
        stars(170)
    haze(0.004, (0.85, 0.88, 1.0), size=260)


def w_harbour(s, h, r, v):
    countryside(s, h)
    water(4.4, 300, (0.18, 0.32, 0.42) if h != 'night' else (0.03, 0.07, 0.16), level=0.0)
    q = ground(shades((0.4, 0.39, 0.42), n=1, grain=0.4), bumps=0.03)
    q.scale.y = 0.25
    q.location = (0, -6.9, 0.05)
    for x in (-4.6, -1.6, 1.8, 4.8):
        cone((x, 3.9, 0.35), 0.16, 0.14, 0.7, WOOD(0.7)[0])
    for x, y in ((-8, 9), (7, 12), (1, 19)):
        set_down(p_boat, x + r.uniform(-1, 1), y, 0.1, 1.2, r.uniform(-30, 30), r.choice(((0.3, 0.4, 0.5), (0.5, 0.2, 0.16), (0.3, 0.4, 0.26))))
    wl, rf = shades((0.6, 0.54, 0.46)), shades((0.26, 0.2, 0.22))
    for i in range(7):
        hut(-26 + i * 3.4, 26 + i * 0.6, 0.6, 3, 3, 2.2, wl, rf, lit=h in ('night', 'dusk', 'rain_dusk'))
    if h == 'night':
        stars(170)
    haze(0.005, (0.85, 0.88, 1.0), size=260)


def w_boat(s, h, r, v):
    countryside(s, h)
    water(-20, 300, (0.12, 0.26, 0.36) if h != 'night' else (0.03, 0.06, 0.15), level=0.0)
    w = WOOD()
    box((0, 1.5, 0.35), (5.2, 9, 0.2), w, bevel=0)
    for k in (-1, 1):
        box((k * 2.6, 1.5, 0.8), (0.2, 9, 0.9), w)
    box((0, 6, 0.8), (5.2, 0.2, 0.9), w)
    box((0, 5.0, 3.4), (0.2, 0.2, 6.4), w)
    box((0.2, 4.9, 4.0), (4.2, 0.06, 3.2), [mat((0.8, 0.74, 0.6), grain=0.2)], bevel=0)
    if h == 'night':
        stars(170)
    haze(0.006, (0.85, 0.9, 1.0), size=260)


def w_marsh(s, h, r, v):
    out(s, h, grass=(0.24, 0.3, 0.16), lane=False, r=r)
    for y0, y1 in ((6, 9), (12, 17), (21, 30)):
        water(y0, y1, (0.3, 0.38, 0.4), level=0.4)
    for i in range(12):
        box((0, -5 + i * 1.6, 0.5), (1.9, 1.5, 0.1), WOOD(1.2), bevel=0.02)
    for i in range(7):
        set_down(p_stalks, r.choice((-1, 1)) * r.uniform(3.5, 9), r.uniform(4, 14), 0.2, 1, 0, (0.5, 0.52, 0.26))
    bare_tree(-8, 13, 4, shades((0.14, 0.11, 0.1)))


def w_field(s, h, r, v):
    c = {'blight': (0.42, 0.38, 0.14), 'bare': (0.3, 0.22, 0.14), 'green': (0.2, 0.38, 0.1)}.get(v, (0.8, 0.6, 0.2))
    out(s, h, trees=2, r=r)
    if v != 'bare':
        for k in (-1, 1):
            blades((k * 6 - 4, k * 6 + 4, 3.5, 22), 2600, 0.9, shades(c, n=5, spread=0.35), w=0.09)
    else:
        for i in range(12):
            box((0, 5 + i * 1.3, 0.3), (24, 0.5, 0.24), [mat((0.24, 0.17, 0.11), grain=0.5)])
    cottages([(-11, 24, 0.8), (9, 27, 0.8)], lit=h in ('dusk', 'night'))


def w_village(s, h, r, v):
    out(s, h, trees=3, r=r)
    lit = h in ('dusk', 'night', 'raid', 'rain_dusk', 'predawn')
    wl = shades(r.choice(((0.72, 0.62, 0.48), (0.66, 0.6, 0.54), (0.7, 0.54, 0.42))), grain=0.25)
    rf = shades((0.5, 0.38, 0.17) if v != 'slate' else (0.26, 0.27, 0.33), grain=0.3)
    for x, y, w in ((-8, 9, 5.4), (8, 10, 5), (-10, 17, 5), (10.5, 18, 5), (-4.5, 24, 4.4), (5.5, 26, 4.4)):
        house(x + r.uniform(-0.8, 0.8), y, w, 4.2, 2.6, wl, rf, lit=lit)
    if v == 'burnt':
        for x, y in ((-6, 7), (6.5, 8)):
            set_down(p_burnthouse, x, y - 2, 0, 1, 0, None)
        set_down(p_smoke, -5, 9, 1, 1.4, 0, None)


def w_yard(s, h, r, v):
    out(s, h, lane=False, trees=2, r=r)
    ground(shades((0.42, 0.33, 0.23), n=1, grain=0.35), size=22, bumps=0.3)
    house(-5, 10, 6.4, 4.6, 2.8, shades((0.7, 0.6, 0.46), grain=0.25), shades((0.5, 0.38, 0.17), grain=0.3), lit=h in ('dusk', 'night', 'raid', 'predawn'))
    w = shades((0.34, 0.2, 0.13), grain=0.4)
    house(6, 11, 7, 5, 3.6, w, shades((0.3, 0.24, 0.2), grain=0.3), lit=False, chimney=False)
    fence(-12, -3, 5.6, WOOD())


def _street(s, h, r, plaster, roof, wide=5.4):
    countryside(s, h)
    night = h in ('night', 'raid', 'rain_dusk')
    ground(shades((0.36, 0.34, 0.38) if night else (0.48, 0.44, 0.4), n=1, grain=0.4), size=50, bumps=0.05)
    for k in (-1, 1):
        for i in range(4):
            y = 4.5 + i * 5.4
            wl = shades(r.choice(plaster), grain=0.25)
            house(k * (wide + 2.4 + r.uniform(-0.3, 0.3)), y, 5.4, 4.6, r.uniform(3.6, 5.2), wl, shades(roof, grain=0.3), lit=night or h in ('dusk', 'predawn'))
    if night:
        stars(130)
        for k in (-1, 1):
            lantern(k * (wide - 0.6), 5.5, 2.5, watts=170)
    haze(0.006, (0.6, 0.62, 0.9) if night else (1.0, 0.88, 0.75), size=260)


def w_street(s, h, r, v):
    _street(s, h, r, ((0.7, 0.6, 0.48), (0.66, 0.52, 0.46), (0.6, 0.62, 0.6)), (0.42, 0.24, 0.18))
    tower(r.uniform(-2, 2), 30, 1.8, 14, ROCK(), lit=h in ('night', 'dusk'), roof=shades((0.3, 0.32, 0.44)))


def w_alley(s, h, r, v):
    _street(s, h, r, ((0.42, 0.38, 0.4), (0.46, 0.38, 0.34)), (0.26, 0.2, 0.22), wide=2.6)


def w_market(s, h, r, v):
    _street(s, h, r, ((0.74, 0.62, 0.46), (0.7, 0.54, 0.44), (0.64, 0.64, 0.56)), (0.46, 0.26, 0.18), wide=7)
    for x, y, c in ((-4.6, 6.5, (0.72, 0.18, 0.14)), (4.6, 7.5, (0.2, 0.34, 0.56)), (-4.4, 11, (0.3, 0.46, 0.22)), (4.4, 12.5, (0.76, 0.54, 0.16))):
        set_down(p_stall, x, y, 0, 1, 0, c)


def w_square(s, h, r, v):
    _street(s, h, r, ((0.7, 0.62, 0.52), (0.62, 0.56, 0.56)), (0.36, 0.24, 0.24), wide=8.5)
    box((0, 26, 4.5), (13, 4, 9), shades((0.62, 0.56, 0.52), n=2, grain=0.3), bevel=0)
    box((0, 23.9, 1.8), (2.6, 0.2, 3.6), WOOD())
    for x in (-4.5, -2.6, 2.6, 4.5):
        window(x, 23.9, 5, w=0.9, h=1.9, glow=0)
    tower(0, 27, 1.7, 15, ROCK(), roof=shades((0.3, 0.32, 0.46)), lit=False)


def w_gate(s, h, r, v):
    out(s, h, trees=2, r=r)
    st = ROCK(0.95)
    for k in (-1, 1):
        tower(k * 3.6, 12, 1.7, 7.5, st, lit=h in ('night', 'dusk', 'raid'), flag=(0.2, 0.3, 0.6))
        wall(min(k * 5, k * 26), max(k * 5, k * 26), 12.6, 0, 5, st, bw=1.3, bh=0.6, depth=1.2)
    box((0, 12.4, 5.4), (5.4, 1.4, 1.5), st)
    for i in range(6):
        box((-1.7 + i * 0.68, 12.2, 4.4), (0.1, 0.1, 1.0), [mat(IRON)], bevel=0)


def w_wall(s, h, r, v):
    """On top of a town wall, looking out."""
    countryside(s, h)
    st = ROCK(0.95)
    box((0, 0, -0.1), (30, 11, 0.2), shades((0.4, 0.38, 0.41), n=1, grain=0.35), bevel=0)
    for i in range(12):
        box((-13 + i * 2.4, 5.6, 0.8), (1.5, 0.8, 1.7), st)
    box((0, 5.7, 0.3), (32, 0.9, 0.9), st, bevel=0)
    meadow_z = mat(tone((0.2, 0.26, 0.14), 0.8), grain=0.3)
    mesh([(-90, 7, -6), (90, 7, -6), (90, 72, -3), (-90, 72, -3)], [(0, 1, 2, 3)], meadow_z)
    if h in ('night', 'raid'):
        stars(170)
    if v == 'siege':
        for i in range(60):
            ball((r.uniform(-40, 40), r.uniform(26, 60), -3.4), 0.22, mat((1.0, 0.55, 0.2), emit=9))
    haze(0.005, (0.7, 0.74, 0.95), size=260)


def w_courtyard(s, h, r, v):
    countryside(s, h)
    ground(shades((0.5, 0.48, 0.48), n=1, grain=0.35), size=44, bumps=0.03)
    st = shades((0.6, 0.55, 0.54), grain=0.3)
    box((0, 17, 4), (30, 2, 8), st, bevel=0)
    for k in (-1, 1):
        box((k * 11, 8, 3.2), (2, 20, 6.4), st, bevel=0)
        tower(k * 8.5, 16, 1.9, 12, st, lit=False, roof=shades((0.3, 0.32, 0.46)))
    for i in range(6):
        x = -6.5 + i * 2.6
        box((x, 15.9, 1.7), (1.5, 0.2, 3.4), [mat((0.07, 0.06, 0.08))], bevel=0)
        if h in ('night', 'dusk'):
            window(x, 15.9, 5.4, w=0.7, h=1.3, glow=0)
    tree(-6.5, 10, 6, shades(BARK), shades((0.12, 0.3, 0.1), n=8, spread=0.4))
    if h == 'night':
        stars(130)
    haze(0.005, (0.9, 0.88, 0.9), size=260)


def w_garden(s, h, r, v):
    w_courtyard(s, h, r, v)
    for k in (-1, 1):
        for i in range(4):
            blob((k * (2.6 + (i % 2) * 0.4), 4 + i * 2.6, 0.5), 0.9, shades((0.1, 0.28, 0.1)), squash=0.8)
            set_down(p_flowers, k * 2.6, 3.2 + i * 2.6, 0.7, 1.3, 0, r.choice(((0.9, 0.3, 0.35), (0.95, 0.9, 0.8), (0.7, 0.4, 0.8))))


def w_camp(s, h, r, v):
    c = {'reach': (0.5, 0.45, 0.4), 'legion': (0.1, 0.09, 0.13), 'crown': (0.28, 0.36, 0.58), 'lances': (0.5, 0.32, 0.2)}.get(v, (0.7, 0.62, 0.48))
    out(s, h, grass=(0.22, 0.24, 0.12), r=r)
    for i in range(11):
        k = 1 if i % 2 else -1
        x, y = k * r.uniform(3.6, 6) + k * (i // 2) * 1.2, 6 + i * 2.2
        set_down(p_tent, x, y, 0.1, r.uniform(1.1, 1.4), 0, c)
    set_down(p_banner, -3.0, 8, 0, 1.2, 0, tone(c, 0.7))
    for x, y in ((3.4, 9), (-4, 15), (2.4, 20)):
        fire(x, y, 0.3, 260, z=0.2)


def w_battle(s, h, r, v):
    out(s, h, grass=(0.2, 0.19, 0.12), lane=False, r=r)
    for i in range(20):
        x, y = r.uniform(-12, 12), r.uniform(6, 24)
        set_down(r.choice((p_spears, p_shield, p_swordup, p_helm)), x, y, 0.1, 1, r.uniform(-30, 30), None)
    for x, y in ((-9, 16), (8, 20)):
        set_down(p_smoke, x, y, 0.2, 1.6, 0, None)
        fire(x, y, 0.5, 300, z=0.2)
    set_down(p_banner, 6, 12, 0, 1.2, 0, (0.2, 0.3, 0.56))


def w_ruin(s, h, r, v):
    countryside(s, h)
    st = shades((0.34, 0.32, 0.34) if v == 'burnt' else (0.62, 0.58, 0.52), grain=0.4)
    ground(shades((0.34, 0.33, 0.35) if v == 'burnt' else (0.5, 0.47, 0.42), n=1, grain=0.35), size=44, bumps=0.06)
    for i in range(6):
        for k in (-1, 1):
            hgt = r.choice((1.6, 3, 5.2, 5.6))
            column(k * (4.6 + (i % 2) * 0.3), 5 + i * 3.4, hgt, st, r=0.5, broken=hgt < 5)
    wall(-9, 9, 27, 0, 6, st, ruin=0.7)
    for i in range(5):
        set_down(p_rubble, r.choice((-1, 1)) * r.uniform(2.6, 6), r.uniform(4, 16), 0, 0.8, 0, (0.4, 0.38, 0.38))
    if h == 'night':
        stars(150)
    haze(0.008, (0.8, 0.82, 0.92), size=260)


def w_graveyard(s, h, r, v):
    out(s, h, grass=(0.17, 0.25, 0.11), trees=2, r=r)
    for i in range(16):
        k = 1 if i % 2 else -1
        set_down(p_woodgrave if v == 'fresh' else r.choice((p_grave, p_woodgrave)), k * (2.6 + (i // 2 % 3) * 2.1), 5 + (i // 6) * 3.4, 0.1, 1, r.uniform(-6, 6), None)


def w_mine(s, h, r, v):
    countryside(s, h)
    ground(shades((0.36, 0.33, 0.31), n=1, grain=0.4), size=40, bumps=0.15)
    for x, y, t, w in ((-8, 15, 11, 7), (8, 15, 12, 7), (0, 21, 14, 9)):
        crag(x, y, t, w, ROCK(0.75))
    box((0, 11.4, 1.7), (3.4, 0.5, 3.4), [mat((0.01, 0.01, 0.015))], bevel=0)
    for k in (-1, 1):
        box((k * 1.7, 11.1, 1.8), (0.4, 0.4, 3.6), WOOD())
    box((0, 11.1, 3.7), (4.4, 0.4, 0.4), WOOD())
    haze(0.006, (0.8, 0.82, 0.9), size=260)


def w_cave(s, h, r, v):
    sky(s, (0.004, 0.004, 0.008))
    INFO['interior'] = True
    INFO['hour'] = 'night'
    c = {'ice': (0.4, 0.52, 0.66), 'forge': (0.34, 0.24, 0.22)}.get(v, (0.3, 0.28, 0.32))
    ground(shades(c, n=1, grain=0.4), size=40, bumps=0.15)
    m = shades(c, grain=0.5)
    for i in range(16):
        a = i / 15 * math.pi
        for y in (6, 11):
            ball((math.cos(a) * 7.4, y + r.uniform(-1, 1), math.sin(a) * 5.4), r.uniform(1.6, 2.4), random.choice(m))
    ball((0, 17, 3), 7, m[0], scale=(1.5, 0.5, 1.2))
    for i in range(12):
        cone((r.uniform(-5, 5), r.uniform(4, 11), 4.9), 0.25, 0.02, r.uniform(0.8, 1.8), random.choice(m), rot=(math.pi, 0, 0))
    lamp((0, -2.6, 3.4), (0.75, 0.8, 1.0) if v != 'forge' else (1.0, 0.6, 0.36), 420, radius=1.0)
    lamp((1, 9, 3.4), {'forge': (1.0, 0.42, 0.14), 'ice': (0.6, 0.85, 1.0)}.get(v, (0.6, 0.62, 0.9)), 380, radius=0.8)
    haze(0.02, (0.8, 0.82, 1.0), size=40)


def w_breath(s, h, r, v):
    """Where the Door stands: ground that ends, and a sky with nothing in it."""
    sky(s, (0.015, 0.01, 0.035), (0.16, 0.1, 0.24))
    INFO['hour'] = 'night'
    ground(shades((0.12, 0.1, 0.17), n=1, grain=0.35), size=40, bumps=0.12)
    m = shades((0.12, 0.1, 0.18), grain=0.4)
    for i in range(18):
        x, y = r.choice((-1, 1)) * r.uniform(3.5, 14), r.uniform(5, 26)
        crag(x, y, r.uniform(0.6, 3.4), r.uniform(0.3, 0.9), m)
    for i in range(16):
        box((r.uniform(-14, 14), r.uniform(8, 30), r.uniform(3, 14)), (r.uniform(0.3, 1.4),) * 3, m, rot=(r.random(), r.random(), r.random()))
    stars(120)
    sun((math.radians(50), 0, math.radians(-30)), (0.6, 0.56, 1.0), 1.5)
    lamp((0, -3, 4), (0.75, 0.72, 1.0), 420, radius=1.0)
    haze(0.012, (0.5, 0.44, 0.8), size=260)


def w_memory(s, h, r, v):
    """Somewhere remembered: the edges have gone to light."""
    sky(s, (0.95, 0.86, 0.7), (1.0, 0.94, 0.84), 1.1)
    INFO['hour'] = 'gold'
    ground(shades((0.8, 0.68, 0.5), n=1, grain=0.2), size=60, bumps=0.08)
    sun((math.radians(60), 0, math.radians(-30)), (1.0, 0.82, 0.55), 7)
    lamp((0, -3, 4), (1.0, 0.8, 0.5), 500, radius=1.0)
    disk((-20, 250, 40), 16, (1, 0.86, 0.55), 9)
    haze(0.006, (1.0, 0.85, 0.6), size=260)


def w_cottage(s, h, r, v):
    x = r.choice((-1, 1))
    inn(s, h, r.uniform(9, 10.5), 6.4, 3.7, r.choice(((0.5, 0.38, 0.25), (0.62, 0.54, 0.44), (0.42, 0.3, 0.2))), (0.36, 0.24, 0.14), window_at=(x * 3.0,))
    beams(10, 3.7, WOOD(0.8), (1.5, 4.5))
    if v != 'cold':
        hearth(-x * 2.3, 6.3, ROCK(0.8), 380)


def w_inn(s, h, r, v):
    inn(s, h, 13, 8.5, 4.2, (0.42, 0.29, 0.18), (0.34, 0.22, 0.13), window_at=(-4.4, 4.4))
    beams(13, 4.2, WOOD(0.8), (0.5, 4, 7))
    hearth(r.choice((-1.6, 1.6)), 8.4, ROCK(0.8), 480)
    for x, y in ((-3.9, 5.4), (3.9, 6.0)):
        table(x, y, 2.2, 1.1, WOOD())
        candle(x, y, 0.84, 60)
        for k in (-0.6, 0.6):
            if v != 'empty' and r.random() < 0.75:
                seated(x + k, y + 0.95, random.choice(DRAB), h=1.65, z=0.46)
    for i in range(3):
        set_down(p_barrel, 5.5, 3 + i * 0.85, 0, 1, 0, None)


def w_hall(s, h, r, v):
    inn(s, h, 16, 14, 8, (0.5, 0.46, 0.5), (0.44, 0.4, 0.42), window_at=(-4.5, 0, 4.5) if v != 'throne' else (-5, 5))
    st = ROCK(1.05)
    for k in (-1, 1):
        for y in (4, 8, 12):
            column(k * 5.4, y, 7.8, st, r=0.42)
            if h in ('night', 'dusk'):
                lamp((k * 4.4, y - 0.4, 3.0), (1.0, 0.65, 0.3), 90)
        for y in (6, 10):
            set_down(p_hanging, k * 7.6, y, 1.4, 1.2, k * 90, None)
    box((0, 3, 0.012), (2.4, 20, 0.02), [mat((0.5, 0.08, 0.12), grain=0.2)], bevel=0)
    if v == 'throne':
        set_down(p_throne, 0, 11.5, 0, 1.25, 0, None)
        lamp((0, 9, 5), (1.0, 0.86, 0.6), 420, radius=0.8)


def w_chamber(s, h, r, v):
    inn(s, h, 11, 7.5, 5, (0.42, 0.34, 0.42), (0.34, 0.24, 0.17), window_at=(r.choice((-3.4, 3.4)),))
    set_down(p_rug, 0.4, 2.8, 0, 1.2, 0, None)
    set_down(p_hanging, r.choice((-1.2, 1.2)), 7.2, 0.2, 0.9, 0, r.choice(((0.2, 0.26, 0.46), (0.46, 0.1, 0.16), (0.2, 0.34, 0.26))))


def w_study(s, h, r, v):
    inn(s, h, 10.5, 7, 4.6, (0.4, 0.29, 0.21), (0.32, 0.21, 0.13), window_at=(0,))
    for x in (-3.6, 3.6):
        set_down(p_shelf, x, 6.5, 0, 1.25, 0, None)


def w_library(s, h, r, v):
    inn(s, h, 12, 10, 5.4, (0.36, 0.32, 0.34), (0.3, 0.22, 0.17), window_at=(0,))
    for k in (-1, 1):
        for i in range(3):
            set_down(p_shelf, k * 5.3, 3.4 + i * 2.6, 0, 1.25, -k * 90, None)
        set_down(p_shelf, k * 3.0, 9.4, 0, 1.4, 0, None)


def w_kitchen(s, h, r, v):
    inn(s, h, 11, 7, 4, (0.56, 0.5, 0.45), (0.42, 0.38, 0.37), window_at=(3.6,))
    beams(11, 4, WOOD(0.8), (1.5, 4.8))
    hearth(-1.4, 6.9, ROCK(0.75), 460)
    set_down(p_jars, 1.6, 6.6, 0.4, 1, 0, None)


def open_door(h):
    """The big door standing open, and the country outside it."""
    sky, far, near = {
        'night': ((0.05, 0.07, 0.2), (0.04, 0.07, 0.15), (0.02, 0.04, 0.08)),
        'raid': ((0.5, 0.16, 0.06), (0.24, 0.07, 0.05), (0.1, 0.03, 0.03)),
        'red': ((0.55, 0.22, 0.12), (0.3, 0.12, 0.1), (0.14, 0.07, 0.06)),
        'dusk': ((0.62, 0.36, 0.26), (0.32, 0.22, 0.26), (0.14, 0.15, 0.12)),
        'rain_dusk': ((0.3, 0.32, 0.4), (0.19, 0.22, 0.28), (0.09, 0.13, 0.12)),
        'grey': ((0.5, 0.54, 0.56), (0.3, 0.37, 0.37), (0.15, 0.22, 0.15)),
    }.get(h, ((0.45, 0.62, 0.72), (0.24, 0.4, 0.4), (0.17, 0.3, 0.12)))
    box((0, 9.6, 2.0), (2.8, 0.1, 3.6), [mat(sky, emit=1.0)], bevel=0)
    for x, z, w, t in ((-0.6, 1.2, 0.75, 0.9), (0.6, 1.05, 0.75, 0.75)):
        ball((x, 9.53, z), 1, mat(far, emit=1.0), scale=(w, 0.02, t))
    box((0, 9.48, 0.6), (2.8, 0.04, 0.9), [mat(near, emit=1.0)], bevel=0)
    for k in (-1, 1):
        box((k * 1.5, 9.4, 2.0), (0.24, 0.3, 4.0), WOOD(0.7))
        box((k * 2.3, 9.3, 1.9), (1.3, 0.1, 3.6), WOOD(0.9))
        box((k * 2.3, 9.22, 1.9), (3.4, 0.08, 0.2), WOOD(0.6), rot=(0, k * math.radians(70), 0))
    box((0, 9.4, 3.95), (3.4, 0.3, 0.26), WOOD(0.7))


def w_barn(s, h, r, v):
    inn(s, h, 14, 10, 6, (0.36, 0.23, 0.14), (0.42, 0.33, 0.2), window_at=(), dark=h == 'night')
    beams(14, 6, WOOD(0.8), (1, 5, 9))
    for k in (-1, 1):
        for y in (3, 7):
            box((k * 4.6, y, 3), (0.34, 0.34, 6), WOOD())
        set_down(p_hay, k * 5.6, 7.6, 0, 1.5, 0, None)
    open_door(h)
    lantern(-2.6, 5, 2.8, watts=200)


def w_stable(s, h, r, v):
    w_barn(s, h, r, v)
    for k in (-1, 1):
        set_down(p_fence, k * 4.4, 5.4, 0, 0.7, 0, None)
        horse(k * 4.2, 6.3, r.choice(((0.34, 0.2, 0.11), (0.6, 0.52, 0.42), (0.14, 0.11, 0.1))), d=-k)


def w_cellar(s, h, r, v):
    inn(s, 'night', 10, 7.5, 3.6, (0.36, 0.34, 0.37), (0.33, 0.31, 0.33), warm=(1.0, 0.76, 0.5), dark=True)
    for k in (-1, 1):
        for i in range(3):
            set_down(r.choice((p_barrel, p_crate, p_sack)), k * 4.2, 3.4 + i * 1.3, 0, 1, 0, None)
    set_down(p_stairs, 3.2, 5, 0, 0.8, 0, None)
    lantern(-1.8, 5.6, 2.4, watts=200)


def w_vault(s, h, r, v):
    w_cellar(s, h, r, v)
    for x in (-3.0, -0.8, 1.4):
        set_down(p_shelf, x, 7.1, 0, 1.05, 0, None)


def w_cell(s, h, r, v):
    inn(s, 'night', 7, 5, 3.6, (0.33, 0.33, 0.37), (0.3, 0.29, 0.32), warm=(0.76, 0.8, 1.0), dark=True)
    box((0.9, 4.75, 2.7), (0.9, 0.1, 0.7), [mat((0.6, 0.72, 1.0), emit=2)], bevel=0)
    for i in range(4):
        box((0.6 + i * 0.2, 4.68, 2.7), (0.05, 0.05, 0.7), [mat(IRON)], bevel=0)
    lamp((0.9, 3.6, 2.5), (0.6, 0.7, 1.0), 190)
    set_down(PROPS['cot'], -2.1, 3.6, 0, 1, 0, (0.4, 0.38, 0.34))


def w_forge(s, h, r, v):
    inn(s, h, 11, 7.5, 4.6, (0.32, 0.27, 0.27), (0.28, 0.25, 0.26), warm=(1.0, 0.66, 0.4), window_at=(-3.8,))
    box((2.4, 6.6, 0.6), (2.6, 1.6, 1.2), ROCK(0.7))
    box((2.4, 6.8, 3.2), (2.4, 1.2, 2.8), ROCK(0.7))
    fire(2.4, 6.0, 0.42, 620, z=1.2)
    set_down(p_tools, -1.4, 7.2, 0.4, 1.2, 0, None)
    set_down(p_anvil, 0.6, 4.6, 0, 1.1, 0, None)
    set_down(p_barrel, 4.4, 4.6, 0, 1, 0, None)


def w_workshop(s, h, r, v):
    inn(s, h, 11, 7, 4, (0.46, 0.34, 0.22), (0.44, 0.32, 0.2), window_at=(3.2,))
    set_down(p_tools, -1.6, 6.7, 0.5, 1.4, 0, None)
    table(-1.4, 5.6, 3.2, 1.0, WOOD())
    set_down(p_wheel, 4.4, 5.8, 0, 1.3, 0, None)
    set_down(p_logs, -4.4, 4.6, 0, 1, 0, None)


def w_chapel(s, h, r, v):
    inn(s, h, 12, 12, 7.5, (0.6, 0.54, 0.46), (0.46, 0.42, 0.38), window_at=(-3.6, 3.6))
    cone((0, 11.7, 4.8), 1.3, 1.3, 0.1, mat((1.0, 0.8, 0.4), emit=1.6), rot=(math.pi / 2, 0, 0), verts=24)
    # A rose window: a ring of coloured panes and eight stone bars.
    for i in range(8):
        t = (i + 0.5) * math.pi / 4
        cone((math.cos(t) * 0.86, 11.62, 4.8 + math.sin(t) * 0.86), 0.24, 0.24, 0.06,
             mat(((0.8, 0.26, 0.14), (0.2, 0.36, 0.62))[i % 2], emit=1.2), rot=(math.pi / 2, 0, 0), verts=12)
        if i < 4:
            box((0, 11.58, 4.8), (2.6, 0.06, 0.08), ROCK(0.5), rot=(0, i * math.pi / 4, 0), bevel=0)
    cone((0, 11.56, 4.8), 0.32, 0.32, 0.06, mat((1.0, 0.86, 0.5), emit=1.6), rot=(math.pi / 2, 0, 0), verts=12)
    set_down(p_altar, 0, 10, 0, 1.2, 0, None)
    set_down(p_candles, 0, 9.8, 1.3, 1.6, 0, None)
    for k in (-1, 1):
        for y in (4.4, 6.2, 8):
            set_down(p_bench, k * 2.9, y, 0, 1.2, 0, None)


def w_infirmary(s, h, r, v):
    inn(s, h, 13, 9, 4.6, (0.58, 0.54, 0.5), (0.42, 0.33, 0.24), window_at=(-3.4, 0.4, 4.2))
    beams(13, 4.6, WOOD(0.8), (2, 6))
    for k in (-1, 1):
        for i in range(3):
            x, y = k * 4.6, 2.8 + i * 1.8
            bed(x, y, WOOD(), (0.7, 0.68, 0.64), l=2.0, w=0.9, z=0.45)
            if v != 'empty' and r.random() < 0.8:
                lying(x, y, 0.55, random.choice(DRAB), 1.65, random.choice(HAIRS), random.choice(SKINS), True)


def w_tent(s, h, r, v):
    c = {'reach': (0.5, 0.45, 0.4), 'crown': (0.3, 0.38, 0.58), 'legion': (0.12, 0.1, 0.16)}.get(v, (0.66, 0.56, 0.42))
    sky(s, (0.01, 0.01, 0.02))
    INFO.update(interior=True, hour=h)
    ground(shades((0.34, 0.27, 0.18), n=1, grain=0.35), size=30, bumps=0.03)
    m = mat(c, grain=0.2)
    mesh([(-6, -6, 0), (-6, 8, 0), (0, 8, 5.4), (0, -6, 5.4)], [(0, 1, 2, 3)], m)
    mesh([(6, -6, 0), (6, 8, 0), (0, 8, 5.4), (0, -6, 5.4)], [(0, 1, 2, 3)], m)
    mesh([(-6, 8, 0), (6, 8, 0), (0, 8, 5.4)], [(0, 1, 2)], mat(tone(c, 0.8), grain=0.2))
    mesh([(-0.8, 7.9, 0), (0.8, 7.9, 0), (0, 7.9, 3.0)], [(0, 1, 2)], mat({'night': (0.06, 0.08, 0.22)}.get(h, (0.86, 0.84, 0.8)), emit=0.8))
    box((0, 7, 2.7), (0.14, 0.14, 5.4), WOOD(), bevel=0)
    for k in (-1, 1):
        for y in (1, 4.5):
            box((k * 3.0, y, 2.72), (0.08, 0.08, 6.6), [mat(tone(c, 0.6))], rot=(0, -k * 0.84, 0), bevel=0)
    lantern(0, 5.6, 3.0, watts=170)
    lamp((0, -3, 3), (1.0, 0.8, 0.56), 330, radius=1.0)
    lamp((0, 3.4, 3.6), (1.0, 0.8, 0.56), 170, radius=0.8)
    haze(0.012, (1.0, 0.84, 0.62), size=40)


def w_belfry(s, h, r, v):
    countryside(s, h)
    st, w = belfry(s, h == 'night')
    bell_shape(0, 3.6, 3.7, 1.15, mat((0.62, 0.44, 0.2), rough=0.35))
    if h == 'night':
        stars(140)
    lamp((0, -3, 4), (1.0, 0.82, 0.6), 420, radius=1.0)
    lantern(-3.3, 3.4, 1.4, watts=150)
    haze(0.008, (0.8, 0.8, 0.95), size=200)


def w_warehouse(s, h, r, v):
    inn(s, h, 14, 10, 5.4, (0.4, 0.31, 0.24), (0.38, 0.29, 0.2), window_at=(-4.6, 4.6))
    beams(14, 5.4, WOOD(0.8), (1, 5, 9))
    for i in range(12):
        x = r.choice((-1, 1)) * r.uniform(3.8, 6.2)
        set_down(r.choice((p_crate, p_sack, p_barrel, p_crate)), x, 3.6 + i * 0.5, 0, r.uniform(0.9, 1.3), r.uniform(-20, 20), None)


def w_corridor(s, h, r, v):
    inn(s, h, 5.6, 18, 4.6, (0.46, 0.42, 0.46), (0.42, 0.38, 0.4), window_at=(0,))
    for k in (-1, 1):
        for y in (4, 8.5, 13):
            box((k * 2.55, y, 1.25), (0.1, 1.2, 2.5), WOOD(), bevel=0)
            ball((k * 2.45, y + 1.6, 2.4), 0.12, mat((1.0, 0.7, 0.36), emit=6))
            lamp((k * 2.0, y + 1.5, 2.5), (1.0, 0.66, 0.34), 60)


def w_still(s, h, r, v):
    """Close on small things: a tabletop, a stone, a cloth, the grass."""
    sky(s, (0.004, 0.004, 0.008))
    INFO.update(interior=True, hour=h)
    c = {'stone': (0.46, 0.45, 0.48), 'cloth': (0.44, 0.13, 0.16), 'grass': (0.14, 0.28, 0.1), 'dark': (0.1, 0.09, 0.12), 'white': (0.8, 0.77, 0.7), 'earth': (0.3, 0.22, 0.15)}.get(v)
    if c:
        box((0, 1, -0.05), (12, 9, 0.1), [mat(c, grain=0.4)], bevel=0)
        if v == 'grass':
            blades((-4, 4, -1, 5), 1500, 0.16, shades((0.16, 0.34, 0.1), n=5, spread=0.35))
    else:
        for i in range(12):
            box((0, -2 + i * 0.6, -0.05), (12, 0.58, 0.1), WOOD(random.uniform(0.85, 1.2)), bevel=0.01)
    warm = h not in ('day', 'grey', 'predawn')
    lamp((-1.6, -0.4, 2.4), (1.0, 0.72, 0.42) if warm else (0.84, 0.9, 1.0), 130, radius=0.35)
    lamp((2.4, 2.5, 2.2), (0.5, 0.56, 0.9) if warm else (1.0, 0.9, 0.7), 60, radius=0.8)
    lamp((0, -1.5, 3), (1.0, 0.86, 0.7), 60, radius=1.0)


PLACES = {n[2:]: f for n, f in list(globals().items()) if n.startswith('w_') and callable(f)}
OPEN = {'road', 'highroad', 'meadow', 'forest', 'grove', 'moor', 'ridge', 'river', 'ford', 'marsh', 'field', 'village', 'yard', 'gate', 'camp', 'battle', 'graveyard'}
VIEWS = {  # camera, what it looks at, lens
    'eye': ((0, -6.6, 2.1), (0, 4, 1.7), 28), 'near': ((0, -3.2, 1.7), (0, 4, 1.35), 32), 'face': ((0, -1.2, 1.6), (0, 4, 1.3), 34),
    'low': ((0.6, -5.4, 0.8), (0, 5, 2.4), 24), 'high': ((0, -5.6, 5.0), (0, 4.4, 0.9), 27), 'far': ((0, -10.5, 2.8), (0, 6, 2.6), 28),
    'left': ((-3.4, -4.8, 1.9), (0.7, 4, 1.5), 28), 'right': ((3.4, -4.8, 1.9), (-0.7, 4, 1.5), 28), 'sky': ((0, -7.6, 1.5), (0, 6, 4.2), 24),
}
TIGHT = {'cottage', 'cell', 'cellar', 'vault', 'kitchen', 'corridor', 'chamber', 'study', 'workshop', 'forge', 'tent'}


def parts(text):
    """name#hex@x,y,z*scale~yaw:pose -> pieces"""
    for t in filter(None, (q.strip() for q in text.split(';'))):
        m = re.fullmatch(r'([a-z_]+?)(\d*)(?:#([0-9a-fA-F]{6}))?(?:@(-?[\d.]+),(-?[\d.]+)(?:,(-?[\d.]+))?)?(?:\*([\d.]+))?(?:~(-?[\d.]+))?((?::[a-z]+)*)', t)
        if not m:
            raise ValueError(f'cannot read "{t}"')
        n, k, c, x, y, z, s, yaw, pose = m.groups()
        yield n, int(k or 0), HEX(c) if c else None, x and float(x), y and float(y), float(z or 0), float(s or 1), float(yaw or 0), [p for p in pose.split(':') if p]


def staged(s, line):
    place, hour, people, props, shot = line
    place, _, variant = place.partition(' ')
    r = random.Random(sum(map(ord, ''.join(line))))
    CLOSE[0] = place == 'still'
    PLACES[place](s, hour, r, variant)
    level = 0.3 if place in OPEN else 0.45 if place == 'boat' else 0.0
    if place == 'snow':
        level = 0.2
    if not INFO['interior'] and hour in ('night', 'dusk', 'raid', 'red', 'last', 'rain_dusk'):
        lamp((0, -4, 4.4), (1.0, 0.82, 0.7), 420, radius=1.0)
    for n, k, c, x, y, z, scale, yaw, _ in parts(props):
        set_down(PROPS[n], x or 0, (0.6 if CLOSE[0] else 4.4) if y is None else y, z + level, scale, yaw, c)
    cast = list(parts(people))
    free = [i for i, p in enumerate(cast) if p[3] is None and p[0] not in ('hero', 'nohero')]
    spots = {1: (0.9,), 2: (0.0, 1.8), 3: (-0.4, 1.1, 2.5)}.get(len(free), [-1.6 + i * 1.3 for i in range(len(free))])
    if not any(p[0] in ('hero', 'nohero') for p in cast) and place != 'still' and not shot.startswith('face'):
        cast.append(('hero', 0, None, None, None, 0, 1, 0, []))
    kinds = {'crowd': ('man', 'woman', 'farmer', 'carter', 'woman', 'oldman', 'girl'), 'guards': ('guard',), 'soldiers': ('soldier',), 'nobles': ('noble', 'lady'),
             'children': ('girl', 'boy', 'child'), 'sailors': ('sailor', 'woman'), 'farmers': ('farmer', 'woman'), 'monks': ('monk',), 'ashes': ('ash',), 'elves': ('elf',),
             'dwarves': ('dwarf',), 'orcs': ('orc',), 'lances': ('lance',), 'raiders': ('raider',), 'legionaries': ('legion',), 'reachmen': ('reach',), 'clerks': ('clerk',), 'shadows': None}
    for i, (n, k, c, x, y, z, scale, yaw, pose) in enumerate(cast):
        if n == 'nohero':
            continue
        if n == 'hero':
            put('hero', -1.5 if x is None else x, (1.0 if shot.startswith('near') else 0.2 if place in TIGHT else -0.4) if y is None else y, z + level, pose, c)
        elif n in kinds:
            k = k or 6
            cols = max(3, math.ceil(math.sqrt(k * 2.4)))
            for j in range(k):
                px = (x or 0) + (j % cols - (cols - 1) / 2) * 1.05 * scale + r.uniform(-0.2, 0.2)
                py = (7 if y is None else y) + (j // cols) * 1.1 + r.uniform(-0.25, 0.25)
                if n == 'shadows':
                    set_down(p_shadow, px, py, level + z, 1, 0, c)
                else:
                    put(kinds[n][(j * 5 + i) % len(kinds[n])], px, py, level + z, pose, c)
        else:
            put(n, spots[free.index(i)] if x is None else x, 3.4 if y is None else y, z + level, pose, c)
    if place == 'still':
        camera(s, (0, -1.9, 1.75), (0, 0.75, 0.05), lens=34)
        return
    shot, _, shift = (shot or 'eye').partition(' ')
    at, look, lens = VIEWS[shot]
    dx = float(shift or 0)
    if place in ('wall', 'belfry') and shot != 'near':
        at = (at[0], at[1] + 0.6, at[2] + 0.4)
    camera(s, (at[0] + dx, at[1], at[2] + level * 0.6), (look[0] + dx, look[1], look[2] + level * 0.6), lens=lens)


def _read_stages():
    f, all_ = pathlib.Path(__file__).with_name('stages.txt'), {}
    for n, row in enumerate(f.read_text().splitlines() if f.exists() else (), 1):
        if row.strip() and not row.startswith('#'):
            cells = [q.strip() for q in row.split('|')]
            if len(cells) != 6:
                raise ValueError(f'stages.txt line {n}: {len(cells)} cells, not 6')
            all_[cells[0]] = cells[1:]
    return all_


for _id, _line in _read_stages().items():
    SETS.setdefault(_id, lambda s, line=_line: staged(s, line))
