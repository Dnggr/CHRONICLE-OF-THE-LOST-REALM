#!/usr/bin/env python3
"""Writes docs/art_prompts.md: one image-generator prompt for every
portrait and story picture the game shows, in one shared style, with the
file name each image must be saved under.

    python3 tool/anime_portraits.py --dump tool/cast.json
    python3 tool/art_prompts.py
"""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
CAST = json.load(open(ROOT / 'tool/cast.json'))
ART = (ROOT / 'tool/blender_art.py').read_text()

PORTRAIT_STYLE = ('high-quality anime pixel art portrait, 64x64 pixel sprite scaled up, crisp hard pixels, '
                  'limited palette, clean dark outlines, cel shading, big expressive anime eyes with a white '
                  'catch-light, head and shoulders bust, three-quarter view, dark dithered gradient background, '
                  'dark fantasy RPG character, no text, no border')
SCENE_STYLE = ('detailed pixel art landscape, 16:9, crisp hard pixels, dithered sky gradient, painterly pixel '
               'clouds, limited moody palette, dark silhouetted foliage framing the foreground, glowing warm '
               'windows, atmospheric depth, dark fantasy RPG, no text, no characters in close-up')

HEROINES = {
    'vesper': ('Sister Vesper Ashdown, 27-year-old woman, battle-nun of a burned sun temple: black nun\'s veil '
               'with a white forehead band, long straight black hair, pale skin, smoked amber-tinted round '
               'spectacles with glare stripes hiding her eyes, deadpan expression, white scapular with small '
               'black crosses over a dark habit, gold chain, one heavy iron gauntlet raised to adjust her glasses'),
    'rhosyn': ('Rhosyn Vale, 24-year-old woman, hedge-witch fire-caller: crimson red bob haircut with a stray '
               'ahoge strand, bright red eyes, proud flustered pout with a faint blush, head tilted, white '
               'collared shirt with a dark tie, small embers floating around her'),
    'mira': ('Mira Talbot, 26-year-old farm woman, the hero\'s childhood friend: messy chestnut hair in a '
             'ponytail, green eyes, freckles, wry warm smile, rolled sleeves, rust-red work dress with an apron, '
             'warm golden-hour light'),
    'karr': ('Captain Isolde Karr, woman about forty, mercenary captain: black hair in a high ponytail, '
             'tan skin, a thin scar on one cheek, teasing confident smirk, chin raised, crimson and gold '
             'tabard over steel pauldrons'),
    'corenna': ('Lady Corenna Marrow, 22-year-old noblewoman: very long straight black hair with blunt bangs, '
                'violet-blue eyes, pale skin, a thin gold circlet, earnest careful expression, purple court '
                'robe with gold trim'),
}

# The event openings, described by hand: they matter most.
SCENES = {
    'prologue_start': 'a great old leather book lying open on a stone plinth on a hilltop, pages glowing faintly, moonlit night, teal-green sky, full pale moon, stars',
    'chapter1_harvest_intro': 'a wide wheat valley at harvest, a lone farmhouse and stooks of grain, a small cloaked traveller on the path, golden afternoon, lavender and pink clouds',
    'event1_toll_trouble': 'a stone toll gate and guard tower across a muddy salt road, carts queued in the rain, a lantern in the tower window, overcast storm-grey sky',
    'event2_envoy': 'a northern war camp of tents and banners in a mountain valley, campfires, an envoy riding in under a white flag, violet dusk with the last orange light',
    'event3_empty_ground': 'the burnt shell of a great sun temple in a capital city, blackened columns and an empty courtyard, ash drifting, cold grey sky',
    'event3_preacher': 'a crowd gathered in the ash before the burnt sun temple, a preacher standing on rubble, grey sky, ash falling',
    'dragon_smoke': 'a dark mountain ridge with smoke rising from a hidden valley, the silhouette of a huge dragon wheeling in a red ember sky',
    'event4_cough': 'a lonely plague farmhouse in wet fields, shutters closed, one lit window, a cart by the gate, cold rain, grey-blue dusk',
    'event5_kings_health': 'a gothic royal capital on a hill seen from below, spires and towers with lit windows, a huge pale moon behind it, dark trees framing the view',
    'event5_mourning': 'the royal capital in mourning at night, black banners on every tower, candles in windows, teal moonlit sky',
    'royal_birthright': 'the royal capital under a storm, lightning over the spires, rain, a lone rider on the road below',
    'event6_strange_sails': 'a fishing harbour between two rocky headlands, strange dark-sailed warships on the horizon, villagers watching from the quay, bright afternoon',
    'event7_omens': 'a sleeping village of crooked houses under a moonlit teal-green sky, one lit window, strange birds circling the moon',
    'event8_revealed': 'a vast ancient stone door standing alone on a burnt plain, red light leaking from its cracks, ember sky',
    'event8_survived': 'dawn over a quiet valley after the war, mist on the fields, the sun rising through pink and violet clouds',
    'event7_survival_coda': 'a small rebuilt cottage at dawn, smoke from the chimney, a garden, pink and gold sky',
    'road_crossroads': 'a crossroads inn at sunset with a well, a signpost and a covered wagon, a campfire, purple and pink clouds, green meadow',
    'dragon_lowfold': 'a sheep village of low stone walls and a squat bell tower under a high ridge, sheep in the fields, soft afternoon light',
    'arena_road': 'an open dirt road through a meadow at sunset, pink and violet sky',
    'arena_wild': 'a dark pine forest clearing, moss and stones, dusky light',
    'arena_coast': 'a pale sand beach with rocks and a wrecked boat, grey sea, overcast sky',
    'arena_night': 'a moonlit field near dark pines, teal-green night sky, full moon',
}

HAIRSTYLE = {'short': 'short hair', 'long': 'long straight hair', 'bun': 'hair in a bun', 'braid': 'a long braid',
             'tied': 'hair tied back', 'wild': 'wild untamed hair', 'fringe': 'hair with a heavy fringe',
             'hood': 'a deep hood', 'helm': 'an open-faced helmet', 'crown': 'a gold crown'}
WEAR = {'apron': 'work clothes and an apron', 'armor': 'worn armour', 'cloak': 'a travelling cloak',
        'fur': 'a fur-collared coat', 'robe': 'a robe'}
MOOD = {'calm': 'calm expression', 'sad': 'sad, tired eyes', 'stern': 'stern expression',
        'warm': 'warm smile', 'wry': 'wry half-smile'}
AGE = {'old': 'elderly', 'young': 'teenage'}
HOUR = {'day': 'soft afternoon light, lavender and pink sky', 'gold': 'golden sunset, pink and violet clouds',
        'dusk': 'violet dusk, last orange light on the horizon', 'grey': 'overcast storm-grey sky, cold blue light',
        'night': 'moonlit night, teal-green sky, full pale moon, stars',
        'red': 'sky lit red by fire, ember glow, smoke', 'rain_dusk': 'rainy blue dusk, wet reflections',
        'raid': 'night sky glowing red at the horizon from fires', 'predawn': 'cold pre-dawn, pale pink horizon',
        'last': 'dark red last light, ash in the air'}


def colour(name):
    return name.replace('_', ' ')


def portrait_prompt(p):
    if p['slug'] in HEROINES:
        return HEROINES[p['slug']]
    who = p['name'].replace('p_', 'player hero, ')
    bits = [AGE.get(p.get('age'), 'adult'), 'woman' if p.get('fem') else 'man']
    if p.get('skin') == 'orc':
        bits.append('half-orc with green skin and small tusks')
    elif p.get('skin') == 'demon':
        bits.append('demon-blooded with red skin, small horns, glowing gold eyes')
    elif p.get('skin'):
        bits.append(f"{p['skin']} skin")
    if p.get('hairstyle') not in ('hood', 'helm') and p.get('hair'):
        bits.append(f"{colour(p['hair'])} {HAIRSTYLE.get(p.get('hairstyle'), 'hair')}")
    else:
        bits.append(HAIRSTYLE.get(p.get('hairstyle'), ''))
    if p.get('beard'):
        bits.append(f"{p['beard']} beard")
    if p.get('stubble'):
        bits.append('stubble')
    if p.get('scar'):
        bits.append('a scar on the cheek')
    if p.get('freckles'):
        bits.append('freckles')
    if p.get('mask'):
        bits.append('a blank pale mask with no features, faceless')
    bits.append(MOOD.get(p.get('mood'), ''))
    bits.append(WEAR.get(p.get('wear'), 'plain tunic'))
    return f"{who}: " + ', '.join(b for b in bits if b)


def scene_table():
    sets = ART[ART.index('SETS = {'):ART.index('}', ART.index('SETS = {'))]
    out = []
    for sid, body in re.findall(r"'(\w+)': ([^\n]+),", sets):
        fn = re.search(r'(\w+)\(s', body) or re.search(r'^(\w+)$', body.strip())
        fn = fn.group(1) if fn else body.strip()
        doc = re.search(rf"^def {fn}\(s[^)]*\):\n    \"\"\"(.*?)\"\"\"", ART, re.S | re.M)
        hour = re.search(rf"^def {fn}\(.*?\n(?:.*\n)*?    countryside\(s, '(\w+)'\)", ART, re.M)
        out.append((sid, ' '.join(doc.group(1).split()) if doc else fn.replace('_', ' '),
                    hour.group(1) if hour else 'night', body))
    return out


lines = ['# Art prompts', '',
         'One prompt per image. Generate with any image model (Microsoft Designer / Bing Image Creator, ',
         'Gemini, ChatGPT, Leonardo). Paste the style line first, then the subject line.', '',
         'Save each image as `art_in/<file name>.png` (jpg or webp also fine) in the project folder, then run',
         '`python3 tool/import_art.py art_in`. The importer crops, shrinks to pixel size, cuts the palette and',
         'writes the game files. Optional second frames: `<name>_blink.png` for a portrait with eyes closed,',
         '`<name>_b.png` for a picture with lights dimmed.', '',
         'Keep every heroine looking the same across images: reuse her exact subject line.', '',
         '## Portrait style (paste before every portrait)', '', '> ' + PORTRAIT_STYLE, '',
         '## Portraits — heroines first', '']
order = sorted(CAST, key=lambda p: (p['slug'] not in HEROINES, list(HEROINES).index(p['slug'])
                                    if p['slug'] in HEROINES else 0, p['slug']))
for p in order:
    if p['slug'] == 'wren':
        lines += [f"- **`{p['slug']}`** — 16-year-old girl (a friend, not a romance): "
                  + portrait_prompt(p).split(': ', 1)[1], '']
        continue
    lines += [f"- **`{p['slug']}`** — {portrait_prompt(p)}", '']
lines += ['## Picture style (paste before every picture)', '', '> ' + SCENE_STYLE, '',
          '## Story pictures (wide, 16:9)', '']
for sid, doc, hour, body in scene_table():
    if sid in SCENES:
        doc, hour = SCENES[sid] + '.', None
    extra = ' Low empty ground across the bottom third, for two fighters to stand on.' if sid.startswith('arena') else ''
    if sid in SCENES:
        pass
    elif 'blight=True' in body:
        doc += ' The fields have gone yellow and dead.'
    if 'mourning=True' in body:
        doc += ' The city in mourning, black banners.'
    if 'storm=True' in body:
        doc += ' A storm over the capital.'
    light = f" {HOUR[hour]}." if hour in HOUR else ''
    lines += [f"- **`{sid}`** — {doc}{light}{extra}", '']
(ROOT / 'docs/art_prompts.md').write_text('\n'.join(lines))
print('docs/art_prompts.md:', len(CAST), 'portraits,', len(scene_table()), 'pictures')
