#!/usr/bin/env python3
"""Scores the game's music and builds its sound effects and ambiences.

    python3 tool/make_audio.py                     # everything
    python3 tool/make_audio.py --only battle,air_cave,hit_blade

Needs numpy and ffmpeg. The instruments are in tool/synth.py. Music is
written note by note below: each track is a list of eight-bar sections,
and a section says which tune is played, by whom, over which layers.

Output: assets/audio/music/<track>.ogg, assets/audio/ambience/<place>.ogg
(both seamless loops) and assets/audio/sfx/<name>_<n>.ogg. Effects heard
often have several takes, so no two blows in a row sound the same.
"""
import math
import os
import subprocess
import sys
import tempfile
import wave
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import synth as S
from synth import SR, layer, stereo

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'assets', 'audio')

# =================================================================== music

CHORDS = {
    'Am': 'A C E', 'F': 'F A C', 'C': 'C E G', 'G': 'G B D', 'E': 'E G# B', 'Dm': 'D F A', 'Em': 'E G B',
    'D': 'D F# A', 'B': 'B D# F#', 'Cm': 'C Eb G', 'Ab': 'Ab C Eb', 'Fm': 'F Ab C', 'G7': 'G B F',
    'Db': 'Db F Ab', 'Bdim': 'B D F', 'Bb': 'Bb D F', 'A': 'A C# E', 'Gm': 'G Bb D', 'Eb': 'Eb G Bb',
}
CHORDS = {k: v.split() for k, v in CHORDS.items()}


def parse(line, total, where):
    out = [(None if n == 'r' else n, float(b)) for n, b in (tok.split(':') for tok in line.replace('|', ' ').split())]
    beats = sum(b for _, b in out)
    assert abs(beats - total) < 1e-6, f'{where}: melody is {beats} beats, wants {total}'
    return out


INSTR = {
    'lute': lambda f, d, v, s: S.pluck(f, max(d, 0.5) + 0.7, v, s, 0.62, 1.0),
    'harp': lambda f, d, v, s: S.pluck(f, max(d, 0.8) + 1.6, v, s, 0.35, 2.2),
    'bass': lambda f, d, v, s: S.pluck(f, d + 0.35, v, s, 0.28, 1.5) * 1.5,
    'strings': lambda f, d, v, s: S.bowed(f, d + 0.18, v, s, 5),
    'spicc': lambda f, d, v, s: S.bowed(f, 0.2, v, s, 4, attack=0.012, dark=0.8) * 1.3,
    'violin': lambda f, d, v, s: S.bowed(f, d + 0.1, v, s, 1, attack=0.06) * 0.9,
    'cello': lambda f, d, v, s: S.bowed(f, d + 0.15, v, s, 2, attack=0.08, dark=1.5) * 1.3,
    'flute': lambda f, d, v, s: S.flute(f, d + 0.06, v, s),
    'horn': lambda f, d, v, s: S.horn(f, d + 0.08, v, s),
    'choir': lambda f, d, v, s: S.choir(f, d + 0.35, v, s, 'ah'),
    'choir_oo': lambda f, d, v, s: S.choir(f, d + 0.45, v, s, 'oo') * 1.2,
    'monks': lambda f, d, v, s: S.choir(f, d + 0.2, v, s, 'oh', attack=0.09) * 1.3,
    'drone': lambda f, d, v, s: S.drone(f, d + 0.6, v, s),
    'bell': lambda f, d, v, s: S.bell(f, 4.5, v, s),
}
DRUMS = {
    'k': lambda v, s: S.small(S.taiko(v, s), .7) * .85, 'K': lambda v, s: S.small(S.taiko(v * 1.25, s, 50), .7) * .85,
    'd': lambda v, s: S.frame(v, s), 't': lambda v, s: S.frame(v, s, True),
    's': lambda v, s: S.snare(v, s), 'h': lambda v, s: S.shaker(v, s),
    'a': lambda v, s: stereo(S.steel([(1870, .5, .16), (2960, .35, .12), (4420, .25, .07)], 0.5, v * 0.25, s), 0.4),
}


def near(tone, around):
    """The octave of `tone` closest to a MIDI number."""
    m = S.midi(tone + '4')
    return m + 12 * round((around - m) / 12)


def render_track(name, spec):
    per_bar = spec.get('meter', 4)
    beat = 60 / spec['bpm']
    bars = sum(len(s['ch'].split()) for s in spec['form'])
    n = int(round(bars * per_bar * beat * SR))
    dry, send = np.zeros((2, n)), np.zeros((2, n))
    r = S.rng(sum(map(ord, name)))
    cache = {}
    seed = [0]

    def place(sig, at, gain, wet):
        # Wrapped, not cut: a note that rings past the end rings into the
        # start, which is what makes the loop seamless.
        i = int(at * SR) % n
        sig = sig[:, :n]
        first = min(sig.shape[1], n - i)
        for bus, g in ((dry, gain * (1 - wet * 0.35)), (send, gain * wet)):
            bus[:, i:i + first] += sig[:, :first] * g
            if first < sig.shape[1]:
                bus[:, :sig.shape[1] - first] += sig[:, first:] * g

    def note(instr, m, at, dur, vel, gain, wet, human=0.008):
        seed[0] += 1
        key = (instr, m, round(dur, 3), round(vel, 1), seed[0] % 3)
        if key not in cache:
            cache[key] = INSTR[instr](S.hz(m), dur, max(0.2, round(vel, 1)), 7 + seed[0] % 3 + m)
        place(cache[key], max(0, at + r.normal(0, human)), gain, wet)

    start_bar = 0
    for si, sec in enumerate(spec['form']):
        chords = sec['ch'].split()
        t0 = start_bar * per_bar * beat
        beats = len(chords) * per_bar
        for part in sec['parts']:
            kind, instr, gain = part[0], part[1], part[2]
            o = part[3] if len(part) > 3 else {}
            wet = o.get('wet', 0.35)
            if kind in ('tune', 'under'):
                pos = 0.0
                for nm, b in parse(o['notes'], beats, f'{name} section {si}'):
                    if nm:
                        m = S.midi(nm) + 12 * o.get('oct', 0)
                        if kind == 'under':  # the chord tone just below: a second voice
                            ch = CHORDS[chords[int(pos // per_bar)]]
                            m = max(x for x in (near(c, m - 4) + d for c in ch for d in (-12, 0, 12)) if x <= m - 3)
                        accent = 1.0 if pos % per_bar == 0 else 0.88 if pos % 1 == 0 else 0.8
                        note(instr, m, t0 + pos * beat, b * beat * o.get('legato', 0.98), accent * o.get('vel', 0.9),
                             gain, wet)
                    pos += b
            elif kind == 'pad':
                centre = o.get('at', 60)
                for b, ch in enumerate(chords):
                    tones = CHORDS[ch]
                    span = o.get('every', 1)
                    if b % span:
                        continue
                    for i, tone in enumerate(tones):
                        m = near(tone, centre + (i - 1) * 4)
                        note(instr, m, t0 + b * per_bar * beat, span * per_bar * beat, o.get('vel', 0.7), gain, wet, 0.015)
            elif kind == 'arp':
                step, pat = o.get('step', 0.5), o.get('pat', [0, 1, 2, 1])
                for b, ch in enumerate(chords):
                    tones = sorted(near(c, o.get('at', 62)) for c in CHORDS[ch])
                    ladder = tones + [x + 12 for x in tones] + [x + 24 for x in tones]
                    for i in range(int(per_bar / step)):
                        p = pat[i % len(pat)]
                        if p is None:
                            continue
                        note(instr, ladder[p], t0 + (b * per_bar + i * step) * beat, step * beat * o.get('ring', 1.6),
                             (0.95 if i == 0 else 0.7) * o.get('vel', 0.9), gain, wet, 0.006)
            elif kind == 'low':
                pat = o.get('pat', [(0, per_bar)])
                for b, ch in enumerate(chords):
                    root = near(CHORDS[ch][0], o.get('at', 41))
                    fifth = near(CHORDS[ch][2], root + 6)
                    pos = 0
                    for deg, ln in pat:
                        if deg is not None:
                            m = {0: root, 5: fifth, 8: root + 12, 'b2': root + 1}[deg]
                            note(instr, m, t0 + (b * per_bar + pos) * beat, ln * beat * 0.95,
                                 0.95 if pos == 0 else 0.78, gain, wet)
                        pos += ln
            elif kind == 'drums':
                pats = o['pat'] if isinstance(o['pat'], list) else [o['pat']]
                step = o.get('step', 0.5)
                for b in range(len(chords)):
                    row = pats[b % len(pats)]
                    for i, c in enumerate(row):
                        if c == '.':
                            continue
                        seed[0] += 1
                        v = (1.0 if i * step % 2 == 0 else 0.78) * r.uniform(0.88, 1.05)
                        key = (c, round(v, 1), seed[0] % 4)
                        if key not in cache:
                            cache[key] = DRUMS[c](round(v, 1), seed[0] % 4 + 11)
                        place(cache[key], max(0, t0 + (b * per_bar + i * step) * beat + r.normal(0, 0.004)), gain, wet)
            elif kind == 'swell':
                dur = per_bar * beat
                place(S.cymbal(dur, 1, 5, swell=True), t0 + (len(chords) - 1) * per_bar * beat, gain, wet)
            elif kind == 'crash':
                place(S.cymbal(3.5, 1, 8), t0, gain, wet)
        start_bar += len(chords)

    wet = S.reverb(send, S.room(spec.get('room', 2.2), 7, spec.get('dark', 4200)), loop=True)
    mix = dry + wet * spec.get('wet', 0.9) * np.sqrt(np.mean(send ** 2) / max(1e-12, np.mean(wet ** 2)))
    if spec.get('wind'):
        w = S.noise(n + SR, 77)
        w = S.peaks(w, [(320, 140, 1.0), (640, 90, 0.5)])
        x = np.linspace(0, 1, SR)
        w[:SR] = w[:SR] * x + w[n:] * (1 - x)
        u = np.arange(n) / n
        gust = 0.55 + 0.45 * np.sin(S.TAU * 3 * u) * np.sin(S.TAU * 5 * u + 1)
        mix += np.stack([w[:n] * gust, np.roll(w[:n], 9001) * (1.1 - gust)]) * spec['wind']
    mix = S.filt(mix, 32, 14500)
    # A phone cannot play the bottom octave, and it eats the loudness.
    mix -= .3 * S.filt(mix, None, 110)
    # A little glue: the loudest moments lean on the ceiling, not through it.
    mix /= np.percentile(np.abs(mix), 99.7)
    # The loop point sits just before the first note, not on its attack.
    return np.roll(np.tanh(mix * 0.8) * 0.9, int(.05 * SR), axis=1)


# ---- The tunes. One eight-bar line per string, bars split by |.

MENU_A = ('E5:1.5 D5:.5 C5:1 B4:1 | A4:3 C5:1 | G4:1.5 A4:.5 G4:1 E4:1 | D4:2 G4:1 B4:1 |'
          'C5:1.5 D5:.5 E5:1 A5:1 | G5:1.5 F5:.5 E5:1 C5:1 | D5:1 B4:1 G#4:1 B4:1 | A4:4')
MENU_A2 = ('A5:1.5 G5:.5 E5:1 C5:1 | F5:3 E5:1 | E5:1.5 D5:.5 C5:1 G4:1 | B4:2 D5:1 G5:1 |'
           'E5:1.5 F5:.5 E5:1 C5:1 | A4:1.5 C5:.5 F5:1 A5:1 | G#5:1 E5:1 D5:1 B4:1 | A4:4')
MENU_B = ('A4:1 C5:1 F5:2 | G5:1.5 F5:.5 D5:2 | E5:1 G5:1 B5:2 | A5:3 r:1 |'
          'F5:1.5 E5:.5 D5:1 A4:1 | B4:1 D5:1 G5:1 F5:1 | E5:2 G5:1 C6:1 | B5:2 G#5:1 E5:1')
AM8, AMB = 'Am F C G Am F E Am', 'F G Em Am Dm G C E'
MENU = dict(bpm=70, room=3.2, form=[
    dict(ch=AM8, parts=[('tune', 'cello', .55, dict(notes=MENU_A, oct=-1, wet=.5)),
                        ('arp', 'harp', .30, dict(pat=[0, 1, 2, 3, 4, 3, 2, 1], at=54)),
                        ('low', 'drone', .5, dict(at=45)), ('pad', 'choir_oo', .16, dict(at=57, wet=.7))]),
    dict(ch=AM8, parts=[('tune', 'flute', .42, dict(notes=MENU_A2, wet=.5)),
                        ('under', 'violin', .2, dict(notes=MENU_A2, wet=.5)),
                        ('arp', 'harp', .30, dict(pat=[0, 1, 2, 3, 4, 3, 2, 1], at=54)),
                        ('low', 'cello', .34, dict(at=43)), ('pad', 'strings', .2, dict(at=57)),
                        ('drums', '', .3, dict(pat='K.......', wet=.6)), ('swell', '', .10)]),
    dict(ch=AMB, parts=[('tune', 'horn', .42, dict(notes=MENU_B, oct=-1, wet=.55)),
                        ('tune', 'strings', .3, dict(notes=MENU_B, wet=.5)),
                        ('pad', 'choir', .26, dict(at=60, wet=.7)), ('arp', 'harp', .22, dict(pat=[0, 2, 3, 4], at=54)),
                        ('low', 'cello', .4, dict(at=43)), ('drums', '', .42, dict(pat=['K...k...', 'K..kk.k.'], wet=.6))]),
    dict(ch=AM8, parts=[('tune', 'violin', .42, dict(notes=MENU_A, wet=.55)),
                        ('arp', 'lute', .28, dict(pat=[0, 1, 2, 3, 2, 1, 2, 1], at=57)),
                        ('low', 'drone', .5, dict(at=45)), ('pad', 'strings', .15, dict(at=55, wet=.6))]),
])

ROAD_A = ('D5:.5 F5:.5 A5:1 G5:.5 F5:.5 E5:1 | E5:.5 G5:.5 E5:1 D5:1 C5:1 | D5:1.5 E5:.5 F5:1 A5:1 | B5:1 A5:.5 G5:.5 F5:1 E5:1 |'
          'F5:1 A5:1 C6:1 A5:1 | G5:1.5 E5:.5 C5:2 | E5:1 A5:1 G5:1 E5:1 | D5:3 r:1')
ROAD_A2 = ('A4:.5 D5:.5 F5:1 E5:.5 D5:.5 C5:1 | C5:.5 E5:.5 G5:1 F5:1 E5:1 | F5:1.5 G5:.5 A5:1 D6:1 | B5:1.5 G5:.5 D5:1 B4:1 |'
           'C5:1 F5:1 A5:1 F5:1 | E5:1 G5:1 C6:2 | C6:1 B5:.5 A5:.5 G5:1 E5:1 | D5:3 r:1')
ROAD_B = ('A5:1 C6:1 A5:.5 G5:.5 F5:1 | E5:1 G5:1 C5:2 | D5:.5 E5:.5 G5:1 B5:1 A5:.5 G5:.5 | F5:1.5 E5:.5 D5:2 |'
          'D5:1 F5:1 Bb5:1 A5:.5 G5:.5 | A5:1.5 G5:.5 F5:1 C5:1 | B4:1 D5:1 G5:1 B5:1 | A5:1 E5:.5 C#5:.5 A4:1 r:1')
DM8, DMB = 'Dm C Dm G F C Am Dm', 'F C G Dm Bb F G A'
WALK = dict(pat=['d.t.d.tt', 'd.t.dtt.'], wet=.3)
ROAD = dict(bpm=98, room=1.8, form=[
    dict(ch=DM8, parts=[('tune', 'lute', .52, dict(notes=ROAD_A)), ('low', 'bass', .42, dict(pat=[(0, 2), (5, 2)], at=38)),
                        ('arp', 'harp', .15, dict(pat=[0, None, 2, None], at=57)), ('drums', '', .20, WALK)]),
    dict(ch=DM8, parts=[('tune', 'flute', .42, dict(notes=ROAD_A2, wet=.42)), ('arp', 'lute', .26, dict(pat=[0, 2, 1, 2], at=57)),
                        ('low', 'bass', .42, dict(pat=[(0, 1), (5, 1), (0, 1), (5, 1)], at=38)),
                        ('pad', 'strings', .10, dict(at=55, wet=.5)), ('drums', '', .24, WALK),
                        ('drums', '', .10, dict(pat='.h.h.h.h'))]),
    dict(ch=DMB, parts=[('tune', 'violin', .36, dict(notes=ROAD_B, wet=.42)), ('under', 'flute', .22, dict(notes=ROAD_B, wet=.42)),
                        ('arp', 'lute', .28, dict(pat=[0, 1, 2, 3], at=57)), ('pad', 'strings', .15, dict(at=57, wet=.5)),
                        ('low', 'bass', .42, dict(pat=[(0, 1), (8, 1), (5, 1), (8, 1)], at=38)), ('drums', '', .26, WALK),
                        ('drums', '', .10, dict(pat='.h.h.hhh'))]),
    dict(ch=DM8, parts=[('tune', 'lute', .46, dict(notes=ROAD_A)), ('tune', 'flute', .20, dict(notes=ROAD_A, wet=.5)),
                        ('low', 'drone', .34, dict(at=38)), ('drums', '', .16, dict(pat='d...d.t.'))]),
])

HEARTH_A = ('B4:1 D5:1 G5:1.5 F#5:.5 | E5:2 D5:1 B4:1 | C5:1 E5:1 G5:1 E5:1 | D5:3 A4:1 |'
            'B4:1 D5:1 G5:1 B5:1 | A5:1.5 G5:.5 E5:2 | C5:1 E5:1 D5:1 C5:1 | B4:2 A4:1 F#4:1')
HEARTH_A2 = ('G5:1.5 F#5:.5 E5:1 D5:1 | B4:2 G4:1 B4:1 | E5:1 D5:1 C5:1 E5:1 | F#5:3 r:1 |'
             'G5:1 B5:1 D6:1 B5:1 | G5:1.5 E5:.5 B4:2 | A4:1 C5:1 E5:1 A5:1 | F#5:2 D5:1 F#5:1')
HEARTH_B = ('E5:1 G5:1 C6:1.5 B5:.5 | A5:2 F#5:1 D5:1 | E5:1 G5:1 B5:1 G5:1 | E5:3 r:1 |'
            'C5:1 E5:1 G5:1 E5:1 | A5:1.5 G5:.5 E5:1 C5:1 | D5:1 F#5:1 A5:1 C6:1 | B5:1 A5:1 F#5:2')
GM8, GMB = 'G Em C D G Em Am D', 'C D Em Em C Am D D'
HEARTH = dict(bpm=80, room=1.6, dark=3400, form=[
    dict(ch=GM8, parts=[('tune', 'harp', .5, dict(notes=HEARTH_A, legato=1.6)), ('arp', 'lute', .22, dict(pat=[0, 1, 2, 1], at=55)),
                        ('low', 'bass', .34, dict(pat=[(0, 2), (5, 2)], at=43))]),
    dict(ch=GM8, parts=[('tune', 'violin', .36, dict(notes=HEARTH_A2, wet=.45)), ('arp', 'harp', .30, dict(pat=[0, 1, 2, 3, 2, 1, 2, 1], at=55)),
                        ('low', 'cello', .28, dict(at=43)), ('pad', 'strings', .10, dict(at=59))]),
    dict(ch=GMB, parts=[('tune', 'flute', .38, dict(notes=HEARTH_B, wet=.45)), ('under', 'violin', .2, dict(notes=HEARTH_B, wet=.45)),
                        ('arp', 'lute', .28, dict(pat=[0, 1, 2, 3], at=55)), ('low', 'cello', .32, dict(at=43)),
                        ('pad', 'choir_oo', .12, dict(at=59, wet=.6))]),
    dict(ch=GM8, parts=[('tune', 'lute', .46, dict(notes=HEARTH_A)), ('arp', 'harp', .24, dict(pat=[0, None, 2, None, 3, None, 2, None], at=55)),
                        ('low', 'bass', .34, dict(pat=[(0, 4)], at=43)), ('pad', 'strings', .09, dict(at=59, wet=.5))]),
])

DREAD_A = ('G4:2 r:1 Ab4:1 | G4:3 r:1 | F4:1 Ab4:1 B3:2 | C4:4 | Eb5:2 D5:1 C5:1 | Db5:3 r:1 | B4:1 D5:1 F5:2 | Eb5:1 D5:1 B4:2')
DREAD_B = ('C5:2 Eb5:1 C5:1 | Ab4:3 r:1 | G4:2 Eb4:1 G4:1 | F4:2 D4:2 | Eb5:2 r:1 C5:1 | Db5:3 F4:1 | G4:2 B3:1 D4:1 | F4:3 r:1')
CM8, CMB = 'Cm Ab Fm G7 Cm Db Bdim G7', 'Ab Fm Cm G7 Ab Db G7 G7'
DREAD = dict(bpm=54, room=4.5, dark=2600, wet=1.15, wind=.16, form=[
    dict(ch=CM8, parts=[('tune', 'cello', .5, dict(notes=DREAD_A, oct=-1, wet=.6)), ('low', 'drone', .8, dict(at=36)),
                        ('pad', 'monks', .22, dict(at=48, wet=.8)), ('drums', '', .6, dict(pat=['K.......', '........'], wet=.7))]),
    dict(ch=CMB, parts=[('tune', 'choir', .42, dict(notes=DREAD_B, wet=.75)), ('low', 'drone', .8, dict(at=36)),
                        ('pad', 'strings', .24, dict(at=51, wet=.6)), ('drums', '', .7, dict(pat=['K......k', 'K.......'], wet=.7)),
                        ('swell', '', .16)]),
    dict(ch=CM8, parts=[('tune', 'horn', .34, dict(notes=DREAD_A, oct=-1, wet=.7, vel=.7)), ('under', 'cello', .3, dict(notes=DREAD_A, oct=-1, wet=.6)),
                        ('low', 'drone', .8, dict(at=36)), ('pad', 'monks', .3, dict(at=48, wet=.8)),
                        ('arp', 'bell', .07, dict(pat=[2, None, None, None], step=1, at=72, wet=.8)),
                        ('drums', '', .7, dict(pat=['K...k...', 'K......k'], wet=.7))]),
])

BATTLE_A = ('E5:.5 E5:.5 G5:.5 E5:.5 B5:1 A5:.5 G5:.5 | G5:.5 E5:.5 C5:1 E5:.5 G5:.5 C6:1 | A5:.5 F#5:.5 D5:1 F#5:.5 A5:.5 D6:1 | D#6:1.5 B5:.5 F#5:1 D#5:1 |'
            'E5:.5 G5:.5 B5:.5 E6:.5 D6:.5 B5:.5 G5:1 | E6:1 C6:.5 G5:.5 E5:1 G5:1 | A5:.5 C6:.5 E6:1 D6:.5 C6:.5 A5:1 | B5:1 F#5:1 D#5:1 B4:1')
BATTLE_A2 = ('B4:.5 E5:.5 G5:.5 B5:.5 A5:1 G5:1 | E5:.5 G5:.5 C6:.5 E6:.5 D6:1 C6:1 | D6:.5 A5:.5 F#5:.5 D5:.5 E5:1 F#5:1 | B5:1 A5:.5 F#5:.5 D#5:2 |'
             'G5:1 F#5:.5 E5:.5 B5:2 | C6:1 B5:.5 A5:.5 G5:2 | E6:1 D6:.5 C6:.5 A5:1 C6:1 | B5:2 D#6:2')
BATTLE_B = ('A5:.5 A5:.5 C6:.5 A5:.5 E6:1 C6:1 | B5:.5 G5:.5 E5:.5 G5:.5 B5:2 | C6:.5 B5:.5 A5:.5 E5:.5 A5:1 C6:1 | B5:1 A5:.5 F#5:.5 D#5:2 |'
            'E5:.5 G5:.5 C6:.5 G5:.5 E6:1 D6:1 | F#5:.5 A5:.5 D6:.5 A5:.5 F#6:1 E6:1 | D#6:1 B5:1 F#5:1 B5:1 | D#6:.5 E6:.5 F#6:1 B5:2')
EM8, EMB = 'Em C D B Em C Am B', 'Am Em Am B C D B B'
CHARGE = [0, 0, 2, 0, 1, 0, 2, 1]
WAR = dict(pat=['k.tkd.k.', 'k.tkd.kk', 'k.tkd.k.', 'kktkdkks'], wet=.3)
BATTLE = dict(bpm=142, room=1.5, form=[
    dict(ch=EM8, parts=[('tune', 'violin', .36, dict(notes=BATTLE_A, oct=0, wet=.35)), ('tune', 'lute', .26, dict(notes=BATTLE_A, oct=-1)),
                        ('arp', 'spicc', .40, dict(pat=CHARGE, at=50, ring=.9)), ('low', 'cello', .42, dict(pat=[(0, 1.5), (0, 1.5), (5, 1)], at=40)),
                        ('drums', '', .62, WAR), ('crash', '', .10)]),
    dict(ch=EM8, parts=[('tune', 'horn', .44, dict(notes=BATTLE_A2, oct=-1, wet=.4)), ('tune', 'strings', .28, dict(notes=BATTLE_A2, wet=.35)),
                        ('arp', 'spicc', .40, dict(pat=CHARGE, at=50, ring=.9)), ('low', 'cello', .42, dict(pat=[(0, .5), (0, .5), (8, 1), (0, 1), (5, 1)], at=40)),
                        ('drums', '', .66, WAR), ('drums', '', .14, dict(pat='..a...a.')), ('swell', '', .12)]),
    dict(ch=EMB, parts=[('tune', 'strings', .36, dict(notes=BATTLE_B, wet=.4)), ('under', 'horn', .34, dict(notes=BATTLE_B, oct=-1, wet=.4)),
                        ('pad', 'choir', .24, dict(at=60, wet=.6)), ('arp', 'spicc', .34, dict(pat=[0, 1, 2, 1], at=50, ring=.9)),
                        ('low', 'cello', .44, dict(pat=[(0, 1)] * 4, at=40)), ('drums', '', .7, dict(pat=['k.k.k.kk', 'k.kkk.ks'], wet=.35)),
                        ('crash', '', .13)]),
    dict(ch=EM8, parts=[('tune', 'violin', .34, dict(notes=BATTLE_A, wet=.35)), ('under', 'violin', .24, dict(notes=BATTLE_A, wet=.35)),
                        ('arp', 'spicc', .42, dict(pat=CHARGE, at=50, ring=.9)), ('low', 'cello', .42, dict(pat=[(0, 1.5), (0, 1.5), (5, 1)], at=40)),
                        ('drums', '', .66, WAR), ('drums', '', .13, dict(pat='.h.h.h.h')), ('swell', '', .12)]),
])

BOSS_A = ('D4:1.5 D4:.5 F4:1 A4:1 | G4:1.5 F4:.5 E4:1 F4:1 | D5:2 Bb4:1 D5:1 | C5:2 G4:1 E4:1 |'
          'D4:1.5 D4:.5 F4:1 A4:1 | D5:1.5 C5:.5 A4:1 F4:1 | Bb4:1 D5:1 F5:1 D5:1 | C#5:2 E5:2')
BOSS_A2 = ('A4:1 D5:1 F5:1.5 E5:.5 | D5:1 C5:1 A4:2 | Bb4:1 D5:1 G5:1 F5:1 | E5:1.5 D5:.5 C5:2 |'
           'D5:1 F5:1 A5:1.5 G5:.5 | F5:1 E5:1 D5:2 | Bb5:1 A5:1 G5:1 F5:1 | E5:2 C#5:1 A4:1')
BOSS_B = ('G5:2 F5:1 Eb5:1 | D5:3 A4:1 | Bb4:1 Eb5:1 G5:1.5 F5:.5 | E5:2 C#5:2 |'
          'G5:1 Bb5:1 A5:1 G5:1 | F5:1.5 Eb5:.5 D5:2 | E5:1 F5:1 E5:1 C#5:1 | A4:3 r:1')
BM8, BMB = 'Dm Dm Bb C Dm Dm Bb A', 'Gm Dm Eb A Gm Bb A A'
OST = [0, 0, 0, 2, 0, 0, 3, 2]
SIEGE = dict(pat=['K..k..k.', 'K..k..kk', 'K..k..k.', 'K.kkk.kk'], wet=.5)
BOSS = dict(bpm=132, room=2.8, dark=3600, wet=1.05, form=[
    dict(ch=BM8, parts=[('tune', 'monks', .62, dict(notes=BOSS_A, oct=-1, wet=.6)), ('tune', 'horn', .32, dict(notes=BOSS_A, oct=-1, wet=.5)),
                        ('arp', 'spicc', .5, dict(pat=OST, at=44, ring=.9)), ('low', 'cello', .5, dict(pat=[(0, 1.5), (0, 1.5), ('b2', 1)], at=38)),
                        ('drums', '', .8, SIEGE), ('crash', '', .14)]),
    dict(ch=BM8, parts=[('tune', 'choir', .55, dict(notes=BOSS_A2, wet=.65)), ('tune', 'strings', .3, dict(notes=BOSS_A2, wet=.45)),
                        ('arp', 'spicc', .5, dict(pat=OST, at=44, ring=.9)), ('low', 'cello', .5, dict(pat=[(0, .5), (0, .5), (0, 1), (8, 1), (5, 1)], at=38)),
                        ('drums', '', .85, SIEGE), ('drums', '', .16, dict(pat='a...a.a.', wet=.5)), ('swell', '', .16)]),
    dict(ch=BMB, parts=[('tune', 'horn', .5, dict(notes=BOSS_B, oct=-1, wet=.5)), ('tune', 'violin', .3, dict(notes=BOSS_B, wet=.5)),
                        ('pad', 'monks', .34, dict(at=50, wet=.65)), ('arp', 'spicc', .42, dict(pat=[0, 1, 2, 3, 2, 1, 2, 1], at=50, ring=.9)),
                        ('low', 'cello', .5, dict(pat=[(0, 1)] * 4, at=38)), ('drums', '', .85, dict(pat=['K.k.k.k.', 'K.kkk.ks'], wet=.5)),
                        ('crash', '', .16), ('swell', '', .16)]),
])

ELEGY_A = ('A4:2 C5:1 B4:1 | B4:3 G4:1 | A4:1.5 G4:.5 F4:1 A4:1 | G4:3 E4:1 | F4:1 A4:1 D5:1.5 C5:.5 | C5:2 B4:1 A4:1 | G#4:2 B4:1 E5:1 | A4:3 r:1')
ELEGY_B = ('C5:1 F5:2 E5:1 | E5:2 D5:1 C5:1 | D5:1 G5:1.5 F5:.5 D5:1 | E5:3 r:1 | F5:1 E5:1 D5:1 A4:1 | C5:1.5 B4:.5 A4:2 | B4:2 D5:1 C5:1 | B4:3 r:1')
EL8, ELB = 'Am Em F C Dm Am E Am', 'F C G Am Dm Am E E'
ELEGY = dict(bpm=54, room=3.8, dark=3200, wet=1.1, form=[
    dict(ch=EL8, parts=[('tune', 'cello', .5, dict(notes=ELEGY_A, oct=-1, wet=.6)), ('arp', 'harp', .28, dict(pat=[0, 1, 2, 3], step=1, at=54, wet=.5)),
                        ('low', 'drone', .3, dict(at=45))]),
    dict(ch=ELB, parts=[('tune', 'violin', .36, dict(notes=ELEGY_B, wet=.6)), ('under', 'cello', .24, dict(notes=ELEGY_B, wet=.6)),
                        ('arp', 'harp', .26, dict(pat=[0, 2, 3, 2], step=1, at=54, wet=.5)), ('pad', 'choir_oo', .24, dict(at=57, wet=.75))]),
    dict(ch=EL8, parts=[('tune', 'choir', .34, dict(notes=ELEGY_A, wet=.75)), ('tune', 'cello', .3, dict(notes=ELEGY_A, oct=-1, wet=.6)),
                        ('pad', 'strings', .16, dict(at=55, wet=.6)), ('arp', 'bell', .05, dict(pat=[0, None, None, None], step=1, at=69, wet=.8)),
                        ('low', 'cello', .3, dict(at=41, wet=.5))]),
])

COURT_A = ('G4:1 A4:1 Bb4:1 G4:1 | A4:1.5 Bb4:.5 C5:1 A4:1 | Bb4:1 D5:1 C5:.5 Bb4:.5 A4:.5 G4:.5 | F#4:2 D4:1 F#4:1 |'
           'Bb4:1 C5:1 D5:1.5 Eb5:.5 | C5:1 A4:1 F4:1 A4:1 | A4:.5 G4:.5 F#4:1 A4:1 D5:1 | Bb4:1 A4:1 G4:2')
COURT_B = ('D5:1 F5:1 D5:1 Bb4:1 | C5:1.5 D5:.5 C5:1 A4:1 | G4:1 Bb4:1 Eb5:1 G5:1 | F5:3 D5:1 |'
           'Eb5:1 D5:.5 C5:.5 G4:1 C5:1 | D5:1 Bb4:1 G4:2 | A4:1 D5:1 F#5:1 E5:1 | D5:3 r:1')
CO8, COB = 'Gm F Gm D Bb F D Gm', 'Bb F Eb Bb Cm Gm D D'
PAVANE = dict(pat=['d...t.t.', 'd...t...'], wet=.45)
COURT = dict(bpm=84, room=2.6, form=[
    dict(ch=CO8, parts=[('tune', 'lute', .5, dict(notes=COURT_A, wet=.4)), ('low', 'bass', .36, dict(pat=[(0, 2), (5, 2)], at=43)),
                        ('drums', '', .20, PAVANE)]),
    dict(ch=CO8, parts=[('tune', 'flute', .38, dict(notes=COURT_A, oct=1, wet=.5)), ('under', 'violin', .22, dict(notes=COURT_A, oct=1, wet=.5)),
                        ('arp', 'lute', .28, dict(pat=[0, 1, 2, 3, 2, 1, 2, 1], at=55)), ('low', 'cello', .3, dict(pat=[(0, 2), (5, 2)], at=43)),
                        ('drums', '', .24, PAVANE)]),
    dict(ch=COB, parts=[('tune', 'strings', .34, dict(notes=COURT_B, wet=.5)), ('arp', 'harp', .28, dict(pat=[0, 1, 2, 3, 4, 3, 2, 1], at=55)),
                        ('pad', 'choir_oo', .15, dict(at=58, wet=.65)), ('low', 'cello', .34, dict(pat=[(0, 2), (5, 2)], at=43)),
                        ('drums', '', .2, PAVANE)]),
    dict(ch=CO8, parts=[('tune', 'violin', .36, dict(notes=COURT_A, oct=1, wet=.5)), ('arp', 'lute', .26, dict(pat=[0, 2, 1, 2], at=55)),
                        ('low', 'drone', .3, dict(at=43)), ('pad', 'strings', .1, dict(at=55))]),
])

LOVE_A = 'C5:1 F5:1 A5:1 | G5:2 E5:1 | F5:1 E5:1 D5:1 | D5:2 Bb4:1 | C5:1 F5:1 A5:1 | Bb5:1.5 A5:.5 G5:1 | G5:1 E5:1 D5:1 | C5:3'
LOVE_A2 = 'A5:1 C6:1 A5:1 | G5:1.5 F5:.5 E5:1 | D5:1 F5:1 A5:1 | Bb5:2 D5:1 | C5:1 A5:1 F5:1 | G5:1 Bb5:1 D5:1 | E5:1 G5:1 E5:1 | F5:3'
LOVE_B = 'A5:2 F5:1 | E5:1 C5:1 E5:1 | D5:1 F5:1 Bb5:1 | A5:3 | Bb5:1 A5:1 G5:1 | F5:1 A5:1 D5:1 | B4:1 D5:1 G5:1 | E5:2 C5:1'
FA, FA2, FB = 'F C Dm Bb F Gm C C', 'F C Dm Bb F Gm C F', 'Dm Am Bb F Gm Dm G C'
WALTZ = dict(pat=[0, 2, 3, 4, 3, 2], at=53, ring=2.2, wet=.45)
LOVE = dict(bpm=84, meter=3, room=2.6, dark=3600, form=[
    dict(ch=FA, parts=[('tune', 'harp', .5, dict(notes=LOVE_A, wet=.5, legato=1.5)), ('low', 'harp', .28, dict(at=41, wet=.4)),
                       ('arp', 'harp', .16, WALTZ)]),
    dict(ch=FA2, parts=[('tune', 'violin', .34, dict(notes=LOVE_A2, wet=.55)), ('arp', 'harp', .30, WALTZ), ('low', 'cello', .26, dict(at=41)),
                        ('pad', 'strings', .09, dict(at=57, wet=.6))]),
    dict(ch=FB, parts=[('tune', 'flute', .38, dict(notes=LOVE_B, wet=.55)), ('under', 'violin', .22, dict(notes=LOVE_B, wet=.55)),
                       ('arp', 'harp', .30, WALTZ), ('low', 'cello', .3, dict(at=41)), ('pad', 'choir_oo', .16, dict(at=57, wet=.7))]),
    dict(ch=FA2, parts=[('tune', 'violin', .32, dict(notes=LOVE_A2, wet=.55)), ('tune', 'cello', .24, dict(notes=LOVE_A2, oct=-1, wet=.5)),
                        ('arp', 'harp', .30, WALTZ), ('pad', 'strings', .15, dict(at=57, wet=.6)), ('low', 'cello', .28, dict(at=41))]),
])

# The Salt Road stops: a lute that will not settle, over four falling chords.
UNREST_A = ('A4:1 C5:.5 B4:.5 A4:1 E5:1 | D5:.5 C5:.5 B4:.5 C5:.5 A4:2 | G4:1 B4:.5 A4:.5 G4:1 D5:1 | C5:.5 B4:.5 A4:.5 B4:.5 G4:2 |'
            'F4:1 A4:.5 C5:.5 F5:1 E5:1 | D5:.5 C5:.5 A4:1 C5:2 | B4:1 E5:.5 D5:.5 C5:1 B4:1 | G#4:2 B4:1 r:1')
UNREST_B = ('F5:1.5 E5:.5 D5:1 A4:1 | C5:1.5 B4:.5 A4:2 | B4:1 E5:1 G#5:1 E5:1 | A5:3 r:1 |'
            'D5:1 F5:1 A5:1.5 G5:.5 | E5:1 C5:1 E5:2 | F5:1 E5:.5 D5:.5 C5:1 A4:1 | B4:2 E4:2')
UN8, UNB = 'Am Am G G F F E E', 'Dm Am E Am Dm Am F E'
CROWD = dict(pat=['d.td.t.t', 'd.td.tdt'], wet=.3)
UNREST = dict(bpm=92, room=1.6, form=[
    dict(ch=UN8, parts=[('tune', 'lute', .5, dict(notes=UNREST_A)), ('low', 'bass', .38, dict(pat=[(0, 1.5), (0, 1.5), (5, 1)], at=40)),
                        ('drums', '', .22, dict(pat='d..d..t.'))]),
    dict(ch=UN8, parts=[('tune', 'violin', .36, dict(notes=UNREST_A, wet=.4)), ('arp', 'lute', .28, dict(pat=[0, 2, 1, 2, 0, 2, 3, 2], at=57)),
                        ('low', 'cello', .36, dict(pat=[(0, 1.5), (0, 1.5), (5, 1)], at=40)), ('drums', '', .26, CROWD)]),
    dict(ch=UNB, parts=[('tune', 'flute', .4, dict(notes=UNREST_B, wet=.45)), ('under', 'violin', .24, dict(notes=UNREST_B, wet=.4)),
                        ('arp', 'lute', .26, dict(pat=[0, 1, 2, 3], at=57)), ('pad', 'strings', .14, dict(at=57, wet=.5)),
                        ('low', 'cello', .38, dict(pat=[(0, 2), (5, 2)], at=40)), ('drums', '', .28, CROWD), ('swell', '', .06)]),
    dict(ch=UN8, parts=[('tune', 'cello', .46, dict(notes=UNREST_A, oct=-1, wet=.4)), ('arp', 'lute', .26, dict(pat=[0, None, 2, None, 1, None, 2, None], at=57)),
                        ('low', 'drone', .3, dict(at=45)), ('drums', '', .2, dict(pat='d...t...'))]),
])

# The war in the north: a march for people who have been walking for days.
WAR_A = ('G4:1.5 A4:.5 Bb4:1 D5:1 | D5:2 C5:1 Bb4:1 | G4:1 Bb4:1 Eb5:1.5 D5:.5 | D5:1 C5:1 Bb4:2 |'
         'C5:1.5 D5:.5 Eb5:1 C5:1 | D5:1 Bb4:1 G4:2 | A4:1 D5:1 F#4:1 A4:1 | D4:3 r:1')
WAR_B = ('G5:2 F5:1 Eb5:1 | D5:1.5 F5:.5 Bb4:2 | A4:1 C5:1 F5:1 A5:1 | G5:3 r:1 |'
         'Eb5:1 G5:1 Bb5:1 G5:1 | Eb5:1 D5:1 C5:2 | D5:1 F#5:1 A5:1 F#5:1 | D5:3 r:1')
WA8, WAB = 'Gm Gm Eb Bb Cm Gm D D', 'Eb Bb F Gm Eb Cm D D'
MARCH = dict(pat=['s...s.ss', 's...s...'], wet=.45)
WARSONG = dict(bpm=74, room=3.0, dark=3400, wind=.07, form=[
    dict(ch=WA8, parts=[('tune', 'horn', .4, dict(notes=WAR_A, oct=-1, wet=.6, vel=.7)), ('low', 'drone', .4, dict(at=43)),
                        ('drums', '', .10, MARCH), ('drums', '', .36, dict(pat='K.......', wet=.6))]),
    dict(ch=WA8, parts=[('tune', 'cello', .46, dict(notes=WAR_A, oct=-1, wet=.5)), ('arp', 'harp', .24, dict(pat=[0, 2, 1, 2], step=1, at=55, wet=.5)),
                        ('pad', 'choir_oo', .2, dict(at=55, wet=.7)), ('low', 'cello', .3, dict(pat=[(0, 2), (5, 2)], at=38)), ('drums', '', .09, MARCH)]),
    dict(ch=WAB, parts=[('tune', 'strings', .36, dict(notes=WAR_B, wet=.55)), ('under', 'horn', .3, dict(notes=WAR_B, oct=-1, wet=.55)),
                        ('pad', 'choir', .2, dict(at=58, wet=.7)), ('low', 'cello', .4, dict(at=38)),
                        ('drums', '', .13, MARCH), ('drums', '', .44, dict(pat=['K...k...', 'K..k..k.'], wet=.6)), ('swell', '', .08)]),
    dict(ch=WA8, parts=[('tune', 'flute', .38, dict(notes=WAR_A, wet=.6)), ('low', 'drone', .4, dict(at=43)),
                        ('arp', 'harp', .18, dict(pat=[0, None, 2, None], step=1, at=55, wet=.5))]),
])

# The burned temple: plainchant, and later the people who sweep.
FAITH_A = ('D4:2 E4:1 F4:1 | G4:2 E4:1 C4:1 | D4:1 F4:1 A4:2 | A4:1 G4:1 E4:2 |'
           'F4:1 A4:1 C5:1.5 A4:.5 | G4:2 E4:1 G4:1 | B4:1 A4:1 G4:1 D4:1 | D4:3 r:1')
FAITH_B = ('A4:2 C5:1 F5:1 | E5:2 D5:1 C5:1 | D5:1 A4:1 F4:1 A4:1 | C5:1 B4:1 A4:2 |'
           'Bb4:1 D5:1 F5:1 D5:1 | C5:2 A4:2 | G4:1 C5:1 E5:1 C5:1 | D5:3 r:1')
FA8, FAB = 'Dm C Dm Am F C G Dm', 'F C Dm Am Bb F C Dm'
FAITH = dict(bpm=62, room=4.8, dark=3600, wet=1.15, form=[
    dict(ch=FA8, parts=[('tune', 'monks', .5, dict(notes=FAITH_A, wet=.75)), ('low', 'drone', .3, dict(at=38)),
                        ('arp', 'bell', .05, dict(pat=[0, None, None, None], step=1, at=74, wet=.8))]),
    dict(ch=FAB, parts=[('tune', 'violin', .36, dict(notes=FAITH_B, wet=.6)), ('arp', 'harp', .28, dict(pat=[0, 1, 2, 3, 4, 3, 2, 1], at=50, wet=.5)),
                        ('pad', 'choir_oo', .2, dict(at=57, wet=.75)), ('low', 'cello', .28, dict(at=38))]),
    dict(ch=FA8, parts=[('tune', 'choir', .4, dict(notes=FAITH_A, oct=1, wet=.75)), ('tune', 'monks', .34, dict(notes=FAITH_A, wet=.75)),
                        ('arp', 'harp', .22, dict(pat=[0, 2, 3, 2], step=1, at=50, wet=.5)), ('low', 'cello', .34, dict(at=38)),
                        ('pad', 'strings', .12, dict(at=57, wet=.6))]),
])

# Withy End: a cradle song for a house where somebody is coughing.
PLAGUE_A = 'B4:2 G4:1 | A4:1 F#4:1 D#4:1 | E4:1 G4:1 B4:1 | C5:2 B4:1 | A4:1 C5:1 E5:1 | D5:.5 C5:.5 B4:1 G4:1 | F#4:2 D#4:1 | E4:3'
PLAGUE_B = 'E5:2 D5:1 | D5:1 B4:1 G4:1 | C5:2 A4:1 | B4:3 | A4:1 C5:1 F5:1 | E5:2 B4:1 | D#5:1 B4:1 F#4:1 | A4:1 F#4:2'
PL8, PLB = 'Em B Em C Am Em B Em', 'C G Am Em F Em B B'
CRADLE = dict(pat=[0, 2, 3], step=1, at=52, ring=2.4, wet=.5)
PLAGUE = dict(bpm=66, meter=3, room=2.8, dark=3000, wind=.05, form=[
    dict(ch=PL8, parts=[('tune', 'harp', .5, dict(notes=PLAGUE_A, wet=.5, legato=1.8)), ('low', 'harp', .22, dict(at=40, wet=.4))]),
    dict(ch=PL8, parts=[('tune', 'violin', .36, dict(notes=PLAGUE_A, wet=.55)), ('arp', 'harp', .28, CRADLE), ('low', 'cello', .26, dict(at=40))]),
    dict(ch=PLB, parts=[('tune', 'flute', .38, dict(notes=PLAGUE_B, wet=.55)), ('under', 'cello', .26, dict(notes=PLAGUE_B, wet=.55)),
                        ('arp', 'harp', .26, CRADLE), ('pad', 'choir_oo', .2, dict(at=57, wet=.75)), ('low', 'cello', .28, dict(at=40))]),
    dict(ch=PL8, parts=[('tune', 'cello', .44, dict(notes=PLAGUE_A, oct=-1, wet=.55)), ('arp', 'harp', .24, CRADLE),
                        ('pad', 'strings', .12, dict(at=55, wet=.6)), ('arp', 'bell', .04, dict(pat=[0, None, None], step=1, at=76, wet=.8))]),
])

# The high pastures under the ridge, and what is asleep in it.
HILLS_A = ('D5:1.5 E5:.5 F#5:1 A5:1 | G5:1 E5:1 C5:2 | B4:1 D5:1 G5:1.5 F#5:.5 | F#5:1 E5:.5 D5:.5 D5:2 |'
           'A4:1 D5:1 F#5:1 A5:1 | G5:1.5 E5:.5 G5:2 | E5:1 C5:1 A4:1 C5:1 | D5:3 r:1')
HILLS_B = ('G5:2 E5:1 B4:1 | C5:1 E5:1 G5:2 | B5:1 A5:.5 G5:.5 D5:2 | F#5:3 r:1 |'
           'E5:1 G5:1 B5:1.5 A5:.5 | G5:1 E5:1 C5:1 E5:1 | C#5:1 E5:1 A5:1 G5:1 | E5:3 r:1')
HI8, HIB = 'D C G D D C Am D', 'Em C G D Em C A A'
HILLS = dict(bpm=76, room=3.4, wind=.06, form=[
    dict(ch=HI8, parts=[('tune', 'flute', .42, dict(notes=HILLS_A, wet=.55)), ('low', 'drone', .5, dict(at=38)),
                        ('drums', '', .3, dict(pat=['K.......', '........'], wet=.7))]),
    dict(ch=HI8, parts=[('tune', 'violin', .36, dict(notes=HILLS_A, wet=.5)), ('arp', 'harp', .28, dict(pat=[0, 1, 2, 3, 4, 3, 2, 1], at=50, wet=.45)),
                        ('low', 'cello', .32, dict(pat=[(0, 2), (5, 2)], at=38)), ('pad', 'strings', .12, dict(at=57, wet=.5)),
                        ('drums', '', .16, dict(pat='d..d..d.', wet=.4))]),
    dict(ch=HIB, parts=[('tune', 'horn', .4, dict(notes=HILLS_B, oct=-1, wet=.6)), ('tune', 'strings', .26, dict(notes=HILLS_B, wet=.5)),
                        ('pad', 'choir', .22, dict(at=59, wet=.7)), ('low', 'cello', .4, dict(at=40)),
                        ('drums', '', .5, dict(pat=['K...k...', 'K..kk...'], wet=.65)), ('swell', '', .1)]),
    dict(ch=HI8, parts=[('tune', 'lute', .44, dict(notes=HILLS_A, wet=.4)), ('tune', 'flute', .2, dict(notes=HILLS_A, wet=.6)),
                        ('low', 'drone', .5, dict(at=38)), ('arp', 'harp', .16, dict(pat=[0, None, 2, None], step=1, at=50))]),
])

# The Salt Sea coast: six to the bar, for hauling on something.
SEA_A = ('D5:2 D5:1 D5:1 E5:1 F5:1 | A5:3 F5:2 D5:1 | E5:2 E5:1 E5:1 D5:1 C5:1 | G4:3 C5:3 |'
         'D5:2 D5:1 D5:1 E5:1 F5:1 | A5:2 C6:1 A5:3 | G5:2 E5:1 C5:2 E5:1 | D5:5 r:1')
SEA_B = ('A5:3 C6:2 A5:1 | G5:3 E5:3 | F5:2 E5:1 D5:2 F5:1 | E5:3 A4:3 |'
         'F5:2 A5:1 C6:2 A5:1 | G5:2 E5:1 C5:3 | E5:2 D5:1 C5:2 A4:1 | D5:5 r:1')
SE8, SEB = 'Dm Dm C C Dm F C Dm', 'F C Dm Am F C Am Dm'
HAUL = dict(pat=['K..t.t', 'K..t.d'], step=1, wet=.35)
SEA = dict(bpm=150, meter=6, room=2.0, form=[
    dict(ch=SE8, parts=[('tune', 'violin', .4, dict(notes=SEA_A, wet=.35)), ('low', 'drone', .4, dict(at=38)), ('drums', '', .2, HAUL)]),
    dict(ch=SE8, parts=[('tune', 'flute', .4, dict(notes=SEA_A, wet=.42)), ('under', 'violin', .22, dict(notes=SEA_A, wet=.4)),
                        ('arp', 'lute', .28, dict(pat=[0, 2, 3, 1, 2, 3], step=1, at=57)), ('low', 'bass', .4, dict(pat=[(0, 3), (5, 3)], at=38)), ('drums', '', .24, HAUL)]),
    dict(ch=SEB, parts=[('tune', 'monks', .42, dict(notes=SEA_B, oct=-1, wet=.5)), ('tune', 'strings', .28, dict(notes=SEA_B, wet=.4)),
                        ('arp', 'lute', .26, dict(pat=[0, 2, 3, 1, 2, 3], step=1, at=57)), ('low', 'cello', .4, dict(pat=[(0, 3), (5, 3)], at=38)),
                        ('drums', '', .34, dict(pat=['K..k.k', 'K..kdk'], step=1, wet=.4)), ('pad', 'strings', .12, dict(at=57))]),
    dict(ch=SE8, parts=[('tune', 'lute', .46, dict(notes=SEA_A)), ('arp', 'harp', .2, dict(pat=[0, None, 2, 3, None, 2], step=1, at=57)),
                        ('low', 'bass', .36, dict(pat=[(0, 3), (5, 3)], at=38)), ('drums', '', .14, dict(pat='d..t..', step=1))]),
])

# Late on the road, when it is your own business that has come to find you.
WANDER_A = ('B4:1 E5:1 G5:1.5 F#5:.5 | F#5:1 D5:1 A4:2 | G4:1 B4:1 E5:2 | C#5:1.5 B4:.5 A4:2 |'
            'C5:1 E5:1 G5:1 E5:1 | D5:1.5 B4:.5 G4:2 | A4:1 D5:1 F#5:1 D5:1 | E5:3 r:1')
WANDER_B = ('D5:1 G5:1 B5:1.5 A5:.5 | A5:1 F#5:1 D5:2 | E5:1 G5:1 C6:1 G5:1 | B5:3 r:1 |'
            'C6:1 A5:1 E5:1 C5:1 | B4:1 E5:1 G5:2 | F#5:1 A5:1 D6:1 A5:1 | F#5:2 D#5:2')
WN8, WNB = 'Em D Em A C G D Em', 'G D C G Am Em D B'
WANDER = dict(bpm=78, room=2.2, dark=3600, form=[
    dict(ch=WN8, parts=[('tune', 'lute', .5, dict(notes=WANDER_A, wet=.4)), ('arp', 'harp', .18, dict(pat=[0, None, 2, None], at=52)),
                        ('low', 'bass', .34, dict(pat=[(0, 2), (5, 2)], at=40))]),
    dict(ch=WN8, parts=[('tune', 'cello', .46, dict(notes=WANDER_A, oct=-1, wet=.45)), ('arp', 'lute', .26, dict(pat=[0, 1, 2, 3, 2, 1, 2, 1], at=55)),
                        ('low', 'bass', .34, dict(pat=[(0, 2), (5, 2)], at=40)), ('drums', '', .14, dict(pat='d...t...'))]),
    dict(ch=WNB, parts=[('tune', 'violin', .36, dict(notes=WANDER_B, wet=.5)), ('under', 'flute', .22, dict(notes=WANDER_B, wet=.5)),
                        ('arp', 'lute', .28, dict(pat=[0, 1, 2, 3], at=55)), ('pad', 'strings', .14, dict(at=57, wet=.5)),
                        ('low', 'cello', .32, dict(at=40)), ('drums', '', .16, dict(pat='d..d.t..'))]),
    dict(ch=WN8, parts=[('tune', 'flute', .38, dict(notes=WANDER_A, wet=.5)), ('arp', 'harp', .28, dict(pat=[0, 1, 2, 3, 2, 1, 2, 1], at=52)),
                        ('low', 'drone', .26, dict(at=40))]),
])


def holes(notes, keep):
    """The same tune with some of its notes gone: `keep` says which stay."""
    out, k = [], 0
    for tok in notes.replace('|', ' ').split():
        n, b = tok.split(':')
        out.append(tok if n == 'r' or keep[k % len(keep)] == '1' else f'r:{b}')
        k += n != 'r'
    return ' '.join(out)


# The door eats names. This is the menu's own theme, which the player has
# known since the first screen, with notes missing; they come back in the
# last section, and whole when the door is shut.
DOOR = dict(bpm=62, room=4.6, dark=3000, wet=1.1, wind=.1, form=[
    dict(ch=AM8, parts=[('tune', 'harp', .5, dict(notes=holes(MENU_A, '1101001'), wet=.6, legato=1.8)), ('low', 'drone', .42, dict(at=45))]),
    dict(ch=AM8, parts=[('tune', 'harp', .46, dict(notes=holes(MENU_A2, '10100'), wet=.65, legato=1.8)), ('pad', 'choir_oo', .2, dict(at=57, wet=.8, every=2)),
                        ('low', 'drone', .5, dict(at=45)), ('drums', '', .4, dict(pat=['K.......', '........'], wet=.7))]),
    dict(ch=AMB, parts=[('tune', 'violin', .32, dict(notes=holes(MENU_B, '110101'), wet=.65)), ('pad', 'monks', .22, dict(at=50, wet=.8)),
                        ('low', 'cello', .34, dict(at=41)), ('drums', '', .5, dict(pat=['K.....k.', 'K.......'], wet=.7)), ('swell', '', .1)]),
    dict(ch=AM8, parts=[('tune', 'choir_oo', .4, dict(notes=MENU_A, wet=.7)), ('tune', 'harp', .4, dict(notes=holes(MENU_A, '1110110'), wet=.6, legato=1.8)),
                        ('low', 'drone', .42, dict(at=45))]),
])

# Something with teeth. Fights with beasts, and people who fight like them.
HUNT_A = ('D5:.5 D5:.5 A5:1 F5:.5 E5:.5 D5:1 | F5:.5 E5:.5 D5:.5 C5:.5 D5:2 | G5:.5 G5:.5 Bb5:1 A5:.5 G5:.5 D5:1 | E5:1 C#5:1 A4:2 |'
          'D5:.5 F5:.5 A5:.5 D6:.5 C6:1 A5:1 | Bb5:1 F5:.5 D5:.5 F5:2 | G5:.5 Bb5:.5 D6:1 Bb5:1 G5:1 | A5:2 C#5:1 E5:1')
HUNT_B = ('F5:1.5 D5:.5 Bb4:1 D5:1 | E5:1.5 G5:.5 C6:2 | A5:1 F5:1 D5:1 F5:1 | A5:3 r:1 |'
          'Bb5:1 G5:.5 D5:.5 G5:2 | F5:1 A5:1 D5:2 | E5:.5 A5:.5 C#6:1 A5:1 E5:1 | C#5:2 A4:2')
HU8, HUB = 'Dm Dm Gm A Dm Bb Gm A', 'Bb C Dm Dm Gm Dm A A'
CHASE = dict(pat=['kdtkdtkd', 'kdtkdtkk'], wet=.3)
HUNT = dict(bpm=136, room=1.7, form=[
    dict(ch=HU8, parts=[('tune', 'horn', .42, dict(notes=HUNT_A, oct=-1, wet=.4)), ('arp', 'spicc', .44, dict(pat=[0, 0, 1, 0, 0, 2, 0, 1], at=50, ring=.9)),
                        ('low', 'cello', .42, dict(pat=[(0, 1.5), (0, 1.5), (5, 1)], at=38)), ('drums', '', .6, CHASE), ('crash', '', .1)]),
    dict(ch=HU8, parts=[('tune', 'violin', .36, dict(notes=HUNT_A, wet=.35)), ('tune', 'lute', .26, dict(notes=HUNT_A, oct=-1)),
                        ('arp', 'spicc', .42, dict(pat=[0, 0, 1, 0, 0, 2, 0, 1], at=50, ring=.9)), ('low', 'cello', .42, dict(pat=[(0, 1)] * 4, at=38)),
                        ('drums', '', .64, CHASE), ('drums', '', .13, dict(pat='h.hh.hh.'))]),
    dict(ch=HUB, parts=[('tune', 'strings', .36, dict(notes=HUNT_B, wet=.4)), ('under', 'horn', .32, dict(notes=HUNT_B, oct=-1, wet=.4)),
                        ('pad', 'monks', .26, dict(at=50, wet=.6)), ('arp', 'spicc', .36, dict(pat=[0, 1, 2, 1], at=50, ring=.9)),
                        ('low', 'cello', .44, dict(pat=[(0, .5), (0, .5), (8, 1), (0, 1), (5, 1)], at=38)), ('drums', '', .68, dict(pat=['k.kdk.kd', 'k.kdkkks'], wet=.35)),
                        ('swell', '', .13)]),
])

TRACKS = {'menu': MENU, 'road': ROAD, 'hearth': HEARTH, 'dread': DREAD, 'battle': BATTLE, 'boss': BOSS,
          'elegy': ELEGY, 'court': COURT, 'love': LOVE, 'unrest': UNREST, 'war': WARSONG, 'faith': FAITH,
          'plague': PLAGUE, 'hills': HILLS, 'sea': SEA, 'wander': WANDER, 'door': DOOR, 'hunt': HUNT}
# Loudness each track is set to (LUFS), so moving from the road to a fight
# lifts a little and does not jump.
LOUDNESS = {'menu': -18, 'road': -19, 'hearth': -19, 'dread': -20, 'battle': -16.5, 'boss': -16, 'elegy': -20,
            'court': -19, 'love': -19, 'unrest': -19, 'war': -19.5, 'faith': -20, 'plague': -20, 'hills': -19.5, 'sea': -19,
            'wander': -19, 'door': -20.5, 'hunt': -16.5}


# ================================================================= effects

HALL = S.room(1.3, 21, 5200, 0.008)
YARD = S.room(0.45, 22, 5000, 0.004)
CAVE = S.room(2.8, 23, 3200, 0.02)


def wet(x, ir=YARD, amount=0.2):
    x = stereo(x)
    tail = S.reverb(x, ir)
    tail *= np.sqrt(np.sum(x ** 2) / max(1e-9, np.sum(tail ** 2)))
    out = tail * amount
    out[:, :x.shape[1]] += x
    return out


def bump(a=0.35, p=1.6):
    """Rises to its loudest at `a`, then falls: the shape of a swing."""
    return lambda u: np.where(u < a, (u / a) ** p, ((1 - u) / (1 - a)) ** p)


def whoosh(k, dur, lo, hi, gain=1.0):
    return S.moving(dur, lambda u: lo + (hi - lo) * np.sin(u * math.pi * 0.72) ** 1.5, 0.42, 40 + k, bump()) * 5 * gain


def thud(k, f=62, hard=0.5, dur=0.3):
    n = int(dur * SR)
    t = S.ts(n)
    x = S.sweep(f * 3.2, f, n, 42) * np.exp(-t * 15) * 1.1
    x += S.filt(S.noise(n, 60 + k), 120, 700 + 2200 * hard) * np.exp(-t * 48) * 3
    return np.tanh(x * 1.6)


def tear(k, dur=0.16, wetness=1.0):
    """Cloth and what is under it: grains of noise, close together."""
    n = int(dur * SR)
    r = S.rng(80 + k)
    x = np.zeros(n)
    for _ in range(26):
        at = int(r.uniform(0, 0.75) ** 1.4 * n)
        m = int(r.uniform(0.004, 0.02) * SR)
        g = S.peaks(r.standard_normal(m) * np.hanning(m), [(r.uniform(600, 3400), 420, 1)])
        end = min(n, at + m)
        x[at:end] += g[:end - at] * r.uniform(0.3, 1)
    return x * wetness * (1 - np.linspace(0, 1, n)) ** 0.7


def ring(k, base=1650, life=0.35, dur=0.9, vel=1.0, chirp=0.02):
    """Blade steel: the modes of a free bar (1 : 2.76 : 5.4 : 8.93)."""
    return S.steel([(base, .55, life), (base * 1.51, .45, life * .8), (base * 2.76, .5, life * .62),
                    (base * 3.9, .3, life * .4), (base * 5.40, .3, life * .3), (base * 7.1, .16, life * .16)],
                   dur, vel * 0.45, 100 + k, 1.0, chirp)


def knock(k, f=310, dur=0.2):
    return S.steel([(f, 1, .045), (f * 2.4, .6, .03), (f * 4.1, .3, .015)], dur, 0.7, 140 + k, 0.8)


MALE = dict(ah=[(680, 100, 1.2), (1150, 140, .8), (2500, 260, .3)], uh=[(520, 90, 1.2), (1000, 130, .7), (2400, 250, .2)],
            oh=[(430, 80, 1.2), (780, 110, .6), (2300, 250, .15)])
FEMALE = dict(ah=[(860, 120, 1.2), (1420, 170, .8), (2950, 300, .35)], uh=[(620, 110, 1.2), (1250, 160, .7), (2800, 300, .25)],
              oh=[(500, 90, 1.2), (950, 130, .6), (2700, 300, .2)])


def shout(k, sex, kind):
    F = MALE if sex == 'm' else FEMALE
    base = {'m': 138, 'f': 236, 'foe': 104}[sex if sex != 'foe' else 'foe'] * [1, 1.08, 0.94][k % 3]
    F = MALE if sex != 'f' else FEMALE
    if kind == 'attack':
        return S.voice([.24, .30, .21][k % 3], lambda u: base * (1.25 + 0.5 * np.sin(u * 2.6)), [F['uh'], F['ah'], F['ah']], 200 + k,
                       .28 if sex == 'foe' else .2, .3)
    if kind == 'hurt':
        return S.voice([.30, .24, .36][k % 3], lambda u: base * (1.9 - 0.95 * u ** .7), [F['ah'], F['uh'], F['oh']], 230 + k,
                       .34, .4)
    return S.voice(1.05, lambda u: base * (1.75 - 1.1 * u ** .8), [F['ah'], F['ah'], F['uh'], F['oh']], 260 + k, .42, .55,
                   shape=lambda u: np.minimum(1, u * 14) * (1 - u) ** 1.7)


MAW = [(420, 160, 1.3), (1100, 300, .8), (2300, 600, .35)]
MAW_SHUT = [(260, 90, 1.3), (700, 200, .4)]


def beast(k, kind):
    if kind == 'growl':
        return S.voice(.75, lambda u: 62 * (1 + .25 * np.sin(u * 3)) * (1 + .06 * k), [MAW_SHUT, MAW, MAW_SHUT], 300 + k, .8, .7, bump(.4, 1))
    if kind == 'bite':
        snarl = S.voice(.3, lambda u: 120 - 40 * u, [MAW, MAW, MAW_SHUT], 310 + k, .8, .9)
        return layer((snarl, 0, 1), (knock(k, 900, .08), .17, .7), (knock(k + 5, 1300, .06), .185, .5))
    if kind == 'hurt':
        return S.voice(.34, lambda u: 640 - 330 * u + 60 * k, [[(1100, 260, 1.2), (2300, 400, .6)]], 320 + k, .3, .4)
    return S.voice(1.2, lambda u: 480 - 330 * u, [[(1000, 260, 1.2), (2100, 400, .5)], MAW_SHUT], 330, .5, .6,
                   shape=lambda u: np.minimum(1, u * 12) * (1 - u) ** 1.5 * (0.7 + 0.3 * np.sin(u * 40)))


def wraith(k, kind):
    """The Legion: a throat that has not breathed for years."""
    dur, p = {'attack': (.5, lambda u: 58 + 12 * u), 'hurt': (.45, lambda u: 84 - 30 * u), 'die': (1.8, lambda u: 70 - 38 * u)}[kind]
    x = S.voice(dur, p, [MALE['oh'], MALE['ah'], MALE['oh']], 350 + k, .7, 1.1, bump(.3, 1))
    y = S.voice(dur, lambda u: p(u) * 1.49, [MALE['oh'], MALE['uh']], 360 + k, .7, .6, bump(.45, 1))
    return wet(layer((x, 0, .8), (y, .02, .5)), CAVE, .8)


def dragon(k, kind):
    """The same maw three times the size, with a yard to be loud in."""
    if kind == 'roar':
        x = S.voice(1.35, lambda u: 52 + 34 * np.sin(u * 3.0), [MAW_SHUT, MAW, MAW, MAW_SHUT], 380, .85, .9, bump(.35, .8))
        y = S.voice(1.35, lambda u: 104 + 60 * np.sin(u * 2.8), [MAW_SHUT, MAW, MAW], 381, .6, .8, bump(.4, .9))
        return wet(layer((x, 0, 1.2), (y, .03, .6), (thud(12, 30, .9, .5), 0, .9)), CAVE, .45)
    if kind == 'hurt':
        x = S.voice(.7, lambda u: 210 - 120 * u + 24 * k, [MAW, MAW, MAW_SHUT], 384 + k, .7, .9)
        return wet(layer((x, 0, 1), (thud(14 + k, 44, .3, .4), 0, .6)), CAVE, .35)
    if kind == 'breath':
        return wet(layer((S.moving(.8, lambda u: 260 + 1500 * u ** 1.6, .5, 388, bump(.85, 1.2)) * 5, 0, 1),
                         (S.voice(.8, lambda u: 44 + 20 * u, [MAW_SHUT, MAW_SHUT], 389, .8, .5, bump(.7, 1)), 0, .6)), CAVE, .3)
    x = S.voice(2.4, lambda u: 150 - 108 * u ** .7, [MAW, MAW, MAW_SHUT, MAW_SHUT], 387, .7, .9,
                shape=lambda u: np.minimum(1, u * 10) * (1 - u) ** 1.3)
    return wet(layer((x, 0, 1), (thud(16, 32, .8, .6), 1.2, 1.3)), CAVE, .5)


def coins(k, n=3):
    r = S.rng(400 + k)
    return layer(*[(S.steel([(r.uniform(3400, 4600), .5, .09), (r.uniform(6100, 7600), .4, .06), (r.uniform(9000, 11000), .2, .03)],
                            .35, .5, 410 + k * 7 + i, .4), i * r.uniform(.045, .075), 1 - i * .18, r.uniform(-.4, .4)) for i in range(n)])


def notes(seq, step, instr='harp', gain=.9, vel=.9, dur=.5):
    return layer(*[(INSTR[instr](S.hz(S.midi(x)), dur, vel, 9 + i), i * step, gain) for i, x in enumerate(seq.split())])


def chord(names, instr, dur, gain=.5, vel=.9):
    return layer(*[(INSTR[instr](S.hz(S.midi(x)), dur, vel, 5 + i), 0, gain) for i, x in enumerate(names.split())])


def crackle(dur, seed, density=60, lo=1200, hi=7000):
    n = int(dur * SR)
    r = S.rng(seed)
    x = np.zeros(n)
    for _ in range(int(density * dur)):
        m = int(r.uniform(.0008, .006) * SR)
        at = int(r.uniform(0, max(1, n - m)))
        x[at:at + m] += r.standard_normal(m) * np.hanning(m) * r.exponential(.5)
    return S.filt(x, lo, hi)


def flame(dur, seed, up=True):
    n = int(dur * SR)
    u = np.linspace(0, 1, n)
    roar = S.moving(dur, lambda u: 260 + (900 if up else 300) * u, .8, seed, bump(.3, 1.1)) * 6
    flutter = 1 + .4 * S.filt(S.rng(seed).standard_normal(n), 8, 40) / .06 * .1
    return roar * flutter + crackle(dur, seed + 1, 90) * 1.2 * (1 - u)


def sfx():
    """name -> list of takes, each built only when asked for."""
    fx = {}

    def add(name, takes, make, gain=1.0):
        fx[name] = (takes, make, gain)

    # ---- the page and its buttons: wood, paper, gut and coin
    add('tap', 3, lambda k: layer((knock(k, 520 + 60 * k, .07), 0, .7), (S.filt(S.noise(1800, k), 900, 4000) * np.hanning(1800), 0, .5)), .22)
    add('choice', 2, lambda k: wet(layer((knock(k, 240, .12), 0, .6), (notes(['D4 A4', 'D4 G4'][k], .055, 'lute'), .01, .8)), YARD, .2), .4)
    add('page', 3, lambda k: S.moving(.24 + .04 * k, lambda u: 2200 + 2600 * u, .8, 420 + k, bump(.55, 1.2)) * 3
        + S.filt(crackle(.24 + .04 * k, 425 + k, 160), 1500, 8000) * .35, .3)
    add('success', 1, lambda k: wet(notes('D5 F#5 A5 D6', .07, 'harp', dur=1.0), HALL, .35), .5)
    add('fail', 1, lambda k: wet(layer((notes('A3 G#3 D3', .13, 'cello', dur=.35), 0, 1), (thud(3, 55, .2), .27, .6)), HALL, .25), .55)
    add('dice', 2, lambda k: layer(*[(knock(k * 9 + i, 900 + 220 * ((i * 7) % 4), .07), at, .8 - i * .08, (-1) ** i * .3)
                                     for i, at in enumerate([0, .06, .11, .19, .25, .34, .385, .41])]), .4)
    add('coin', 2, lambda k: coins(k, 4), .4)
    add('coin_loss', 1, lambda k: layer((coins(5, 2), 0, .7), (thud(4, 90, .2, .15), .02, .4)), .4)
    add('rep_up', 1, lambda k: wet(notes('G4 D5 G5', .09, 'lute', dur=.7), HALL, .3), .42)
    add('rep_down', 1, lambda k: wet(notes('E4 Bb3', .13, 'lute', dur=.7), HALL, .3), .42)
    add('item', 1, lambda k: wet(layer((notes('A4 E5 A5 C#6', .055, 'harp', dur=.9), 0, .9), (knock(8, 330, .12), 0, .6)), HALL, .3), .45)
    add('heart', 1, lambda k: wet(layer((notes('F4 A4 C5 F5 A5', .1, 'harp', dur=1.3), 0, .9), (chord('F4 A4 C5', 'choir_oo', 1.2, .3), .1, 1)), HALL, .4), .6)
    add('arc', 1, lambda k: wet(layer((S.taiko(1, 2), 0, .9), (chord('D3 A3 D4', 'horn', 1.4, .6), .02, 1), (S.cymbal(1.8, 1, 3), 0, .3)), HALL, .5), .7)
    add('toll', 1, lambda k: wet(layer((S.bell(147, 5.5, 1, 3), 0, 1), (S.bell(147.6, 5.0, .6, 5), .015, .6)), CAVE, .5), .9)
    add('heal', 1, lambda k: wet(layer((notes('C5 E5 G5 B5', .08, 'harp', dur=1.1), 0, .7), (chord('C5 E5 G5', 'choir_oo', .8, .25), 0, 1),
                                       (S.moving(.5, lambda u: 700 + 1500 * u, .5, 77, bump(.5)) * 2, 0, .4)), HALL, .4), .55)
    add('heartbeat', 1, lambda k: layer((thud(1, 46, 0, .26), 0, 1), (thud(2, 42, 0, .26), .24, .8)), .7)

    # ---- things moving through air
    add('swing_blade', 3, lambda k: layer((whoosh(k, .22, 700, 3400 + 300 * k), 0, 1), (ring(k, 2500, .10, .25) * .10, .05, 1)), .55)
    add('swing_light', 3, lambda k: whoosh(k + 5, .15, 1100, 4800 + 300 * k), .45)
    add('swing_heavy', 3, lambda k: whoosh(k + 9, .36, 260, 1500 + 150 * k, 1.3), .7)
    add('bow_draw', 1, lambda k: layer((crackle(.4, 90, 70, 300, 1800) * np.linspace(.2, 1, int(.4 * SR)), 0, 1.2), (S.voice(.4, lambda u: 90 + 60 * u, [[(500, 200, 1)]], 91, .9, .2, lambda u: u ** 1.5 * .25), 0, .5)), .4)
    add('bow_loose', 2, lambda k: layer((S.pluck(98 + 12 * k, .35, 1, k, .8, .4), 0, 1.4), (knock(k, 420, .08), 0, .5), (whoosh(k + 20, .22, 1800, 5200, .7), .02, 1)), .75)
    add('wand', 2, lambda k: wet(layer((S.moving(.4, lambda u: 500 + 3800 * u ** 2, .3, 95 + k, bump(.6)) * 5, 0, 1),
                                       (S.steel([(990 + 80 * k, .4, .25), (1490, .35, .2), (2230, .3, .16), (3350, .2, .1)], .5, .5, 96 + k, .1, -.5), .02, .7)), HALL, .4), .6)
    # ---- what they land on
    add('hit_blade', 4, lambda k: layer((thud(k, 74, .6), 0, .9), (tear(k), .004, 1.4), (ring(k, 2100 + 150 * k, .07, .2), 0, .5)))
    add('hit_blunt', 4, lambda k: layer((thud(k + 10, 52, .35, .36), 0, 1.2), (knock(k, 230 + 30 * k, .12), .002, .7), (tear(k + 9, .08, .6), .01, .8)))
    add('hit_pierce', 3, lambda k: layer((thud(k + 20, 96, .8, .2), 0, .8), (tear(k + 20, .11, 1.2), 0, 1.4), (knock(k, 640, .07), 0, .5)), .95)
    add('hit_magic', 2, lambda k: wet(layer((thud(k + 30, 60, .8, .35), 0, .9), (crackle(.4, 130 + k, 220, 900, 9000) * np.linspace(1, 0, int(.4 * SR)), 0, 2),
                                            (S.steel([(740, .5, .3), (1175, .4, .22), (1760, .3, .16)], .6, .5, 131 + k, .2, -.8), 0, .7)), HALL, .35))
    add('hit_claw', 3, lambda k: layer((tear(k + 40, .2, 1.6), 0, 1.6), (thud(k + 40, 80, .5, .22), 0, .8), (whoosh(k + 40, .14, 1300, 4200, .7), 0, .6)))
    add('crit', 2, lambda k: wet(layer((thud(k + 50, 44, .7, .5), 0, 1.5), (ring(k + 50, 1480, .5, 1.1, 1.2), 0, 1), (tear(k + 50, .24, 1.7), .01, 1.7), (S.taiko(1.1, 4), 0, .8)), HALL, .3), 1.1)
    add('heavy', 2, lambda k: wet(layer((thud(k + 60, 38, .5, .55), 0, 1.6), (knock(k + 60, 150, .2), 0, 1), (crackle(.2, 160 + k, 200, 500, 4000), .01, 1.4), (S.taiko(1.1, 6, 48), 0, .9)), HALL, .25), 1.1)
    add('clang', 4, lambda k: wet(ring(k + 70, 1500 + 210 * k, .20, .7), YARD, .3), .7)
    add('parry', 3, lambda k: wet(layer((ring(k + 80, 2050 + 180 * k, .6, 1.5, 1.2, .05), 0, 1), (ring(k + 85, 3100, .4, 1, .7), .012, .7), (thud(k, 120, .8, .1), 0, .5)), HALL, .4), .85)
    add('block', 3, lambda k: wet(layer((knock(k + 90, 190 + 25 * k, .22), 0, 1.5), (thud(k + 70, 84, .4, .24), 0, .9), (ring(k + 90, 1200, .06, .2), 0, .35)), YARD, .3), .9)
    add('bleed', 1, lambda k: layer((tear(70, .3, 1), 0, 1.4), (thud(71, 60, 0, .2), 0, .4)), .5)
    # ---- bodies
    add('step', 4, lambda k: layer((thud(k + 80, 88, .15, .12), 0, .5), (crackle(.14, 180 + k, 330, 700, 4800) * np.hanning(int(.14 * SR)), 0, 1.6)), .32)
    add('fall', 2, lambda k: layer((thud(k + 85, 48, .3, .4), 0, 1), (crackle(.3, 190 + k, 260, 500, 3500) * np.linspace(1, 0, int(.3 * SR)), .01, 1.2), (thud(k + 87, 60, .2, .3), .16, .6),
                                  (S.steel([(2300, .3, .05), (3700, .3, .04), (5200, .2, .03)], .3, .4, 195 + k, 1), .18, .4)), .8)
    add('draw_steel', 1, lambda k: wet(layer((S.moving(.42, lambda u: 2600 + 3600 * u, .35, 97, bump(.75, 1.4)) * 4, 0, 1), (ring(97, 2750, .5, 1.1), .3, .8)), HALL, .3), .6)
    add('guard', 2, lambda k: layer((knock(k + 100, 280, .1), 0, .7), (crackle(.16, 198 + k, 180, 500, 3000), 0, .9), (ring(k, 2700, .05, .15), .05, .3)), .5)
    add('focus', 1, lambda k: wet(layer((S.steel([(1320, .5, .5), (1980, .4, .4), (2970, .25, .25)], .9, .5, 201, .05), 0, 1), (S.moving(.4, lambda u: 800 + 1800 * u, .4, 202, bump(.7)) * 2, 0, .5)), HALL, .5), .42)
    add('stagger', 1, lambda k: layer((crackle(.35, 210, 240, 500, 3600), 0, 1.4), (thud(90, 70, .2, .2), .05, .6), (thud(91, 64, .2, .2), .2, .5)), .55)
    add('flee', 1, lambda k: layer(*[(crackle(.1, 220 + i, 330, 700, 4800) * np.hanning(int(.1 * SR)), i * .115, 1.6 - i * .2) for i in range(7)],
                                   *[(thud(i, 88, .15, .1), i * .115, .5 - i * .05) for i in range(7)]), .5)
    # ---- throats
    for sex in ('m', 'f', 'foe'):
        for kind, takes, g in (('attack', 3, .42), ('hurt', 3, .6), ('die', 1, .7)):
            add(f'{sex}_{kind}', takes, lambda k, s=sex, d=kind: wet(shout(k, s, d), YARD, .25), g)
    for kind, takes, g in (('growl', 2, .6), ('bite', 2, .7), ('hurt', 2, .5), ('die', 1, .6)):
        add(f'beast_{kind}', takes, lambda k, d=kind: wet(beast(k, d), YARD, .2), g)
    for kind, takes, g in (('attack', 2, .55), ('hurt', 2, .55), ('die', 1, .7)):
        add(f'wraith_{kind}', takes, lambda k, d=kind: wraith(k, d), g)
    for kind, takes, g in (('roar', 1, .85), ('hurt', 2, .7), ('die', 1, .85), ('breath', 1, .7)):
        add(f'dragon_{kind}', takes, lambda k, d=kind: dragon(k, d), g)
    # ---- the origins' arts
    add('art_ready', 1, lambda k: wet(layer((notes('D4 A4 D5 A5', .06, 'harp', dur=1.2), 0, .8), (S.cymbal(.7, 1, 3, True), 0, .5), (chord('D4 A4', 'horn', .5, .3), .1, 1)), HALL, .4), .5)
    add('art_strike', 1, lambda k: wet(layer((S.moving(.5, lambda u: 300 + 3000 * u ** 2, .5, 230, bump(.8, 1.3)) * 6, 0, 1), (S.taiko(1.2, 3), .42, 1), (ring(23, 1300, .4, 1), .42, .7)), HALL, .4), 1)
    add('art_drain', 1, lambda k: wet(layer((S.moving(.9, lambda u: 2400 - 2000 * u, .4, 231, bump(.5)) * 5, 0, .8), (S.choir(110, .9, .9, 4, 'oh'), 0, 1.2), (tear(77, .3, 1.4), .3, 1.3), (thud(7, 50, .2, .3), .3, .8)), CAVE, .5), .9)
    add('art_fire', 1, lambda k: wet(layer((flame(1.2, 232), 0, 1), (thud(8, 36, .6, .6), .3, 1.4), (S.choir(82, .9, .8, 6, 'ah'), .05, .7)), HALL, .3), 1)
    add('art_roar', 1, lambda k: wet(layer((S.voice(1.0, lambda u: 118 + 50 * np.sin(u * 3.1), [MALE['uh'], MALE['ah'], MALE['ah'], MALE['oh']], 233, .75, .6, bump(.25, .9)), 0, 1), (S.taiko(1.2, 9, 46), 0, .9)), CAVE, .4), 1)
    add('art_command', 1, lambda k: wet(layer((chord('D3 A3 D4 F#4', 'horn', .8, .7, 1), 0, 1.3), (S.taiko(1, 5), 0, .8), (S.bell(587, 1.6, .5, 4), .02, .5)), HALL, .5), .9)
    add('art_stone', 1, lambda k: wet(layer((thud(9, 34, .3, .7), 0, 1.6), (crackle(.8, 234, 260, 200, 2200) * np.linspace(1, 0, int(.8 * SR)), 0, 2.4), (knock(120, 120, .3), 0, 1.4)), CAVE, .35), 1)
    add('art_flurry', 1, lambda k: layer(*[(whoosh(30 + i, .14, 1300, 5200), i * .09, .8, i * .3 - .3) for i in range(4)], (ring(31, 3000, .2, .5), .06, .3)), .7)
    add('art_dirt', 1, lambda k: layer((crackle(.35, 235, 500, 600, 6000) * np.linspace(1, 0, int(.35 * SR)), 0, 2), (whoosh(35, .2, 500, 2600), 0, .8), (thud(11, 80, .4, .2), .2, .9)), .8)
    add('burn', 1, lambda k: flame(.55, 236), .5)
    # ---- what the page says is heard, a little way off
    far = lambda x, top=2600, amount=.6: wet(S.filt(stereo(x), 90, top), CAVE, amount)
    add('cue_bell', 1, lambda k: far(layer((S.bell(262, 4.5, 1, 3), 0, 1), (S.bell(262, 4.5, .9, 5), 1.5, .9)), 3800))
    add('cue_felt', 1, lambda k: far(layer(*[(S.small(thud(i, 92, .1, .5), 1.2) + knock(i, 262, .5) * .3, i * 1.15, 1 - i * .12) for i in range(3)]), 900, .8))
    add('cue_knock', 1, lambda k: wet(layer(*[(S.small(thud(20 + i, 105, .5, .16), 1) + np.pad(knock(20 + i, 230, .14), (0, int(.02 * SR))), at, g) for i, (at, g) in enumerate(((0, .8), (.36, .9), (.72, 1)))]), HALL, .3))
    add('cue_latch', 1, lambda k: wet(layer((knock(31, 1250, .08), 0, .7), (knock(32, 820, .1), .11, .9), (thud(33, 120, .3, .16), .13, .5)), HALL, .35))
    add('cue_door', 1, lambda k: wet(layer((S.voice(.7, lambda u: 74 + 46 * np.sin(u * 2.4) + 12 * np.sin(u * 19), [[(640, 160, 1), (1500, 260, .6)]], 34, .5, .12, bump(.5, 1)), 0, .5),
                                         (S.small(thud(35, 70, .4, .4), 1), .74, 1), (knock(36, 900, .1), .8, .5)), HALL, .4))
    add('cue_thunder', 1, lambda k: far(S.small(S.filt(S.noise(int(3.2 * SR), 37), 34, 420) * 5 * (np.exp(-S.ts(int(3.2 * SR)) * 1.3) * (1 + .7 * np.sin(S.ts(int(3.2 * SR)) * 9) * np.sin(S.ts(int(3.2 * SR)) * 4.1)))
                                                * np.minimum(1, S.ts(int(3.2 * SR)) * 9), 1.2), 1500, .7))
    add('cue_hooves', 1, lambda k: far(layer(*[(S.small(thud(40 + i % 5, 118, .4, .12), 1), b * .42 + o, .5 + .5 * math.sin((b + 1) / 8 * math.pi), -.7 + b * .2) for b in range(7) for i, o in enumerate((0, .09, .2))]), 3000, .3))
    add('cue_crow', 1, lambda k: far(layer(*[(S.voice(.3, lambda u: 430 - 110 * u, [[(1150, 260, 1.2), (1900, 400, .7)]], 45 + i, .75, .5, bump(.2, .7)), i * .48, 1 - i * .2) for i in range(3)]), 5000, .4))
    add('cue_whistle', 1, lambda k: far(layer(*[(S.flute(f, .5, .9, 48 + i), i * .42, 1) for i, f in enumerate((1174.7, 987.8, 783.9))]), 6000, .7))
    add('cue_drum', 1, lambda k: far(layer(*[(S.small(S.taiko(.9, 50 + i, 66), .9), i * .86, 1) for i in range(4)]), 1600, .5))
    add('cue_egg', 1, lambda k: wet(layer(*[(knock(52 + i, 540, .12) + S.filt(S.noise(int(.12 * SR), i), 900, 2600) * np.exp(-S.ts(int(.12 * SR)) * 70) * .4, at, .9) for i, at in enumerate((0, .3, .9, 1.2))]), HALL, .25))
    add('cue_breath', 1, lambda k: wet(layer((S.moving(1.5, lambda u: 380 + 500 * np.sin(u * math.pi), .7, 56, bump(.45, 1.3)) * 4, 0, 1), (S.moving(1.6, lambda u: 700 - 380 * u, .7, 57, bump(.3, 1.2)) * 4, 1.6, .8)), CAVE, .6))
    # ---- how it ends
    add('victory', 1, lambda k: wet(layer((notes('D4 F#4 A4', .13, 'horn', .9, 1, .16), 0, 1), (chord('D4 F#4 A4 D5', 'horn', 1.5, .5, 1), .42, 1), (chord('D3 A3 D4', 'strings', 1.7, .4), .42, 1),
                                          (S.taiko(1, 1), 0, .6), (S.taiko(1.1, 2), .42, 1), (S.cymbal(2.4, 1, 4), .42, .35), (notes('D5 A5 D6 F#6', .07, 'harp', dur=1.4), .5, .5)), HALL, .4), .85)
    add('defeat', 1, lambda k: wet(layer((notes('D4 C4 Bb3 A3', .42, 'cello', 1.1, .9, .5), 0, 1), (chord('D3 F3 A3', 'monks', 2.0, .5), .5, 1), (S.bell(110, 3.5, .9, 6), 1.55, 1), (S.taiko(1, 7, 44), 1.55, .8)), CAVE, .5), .85)
    return fx


# ================================================================ ambience

def loop_noise(n, seed, lo, hi, order=2):
    """Noise whose end meets its start (a spectrum has no seam)."""
    r = S.rng(seed)
    f = np.fft.rfftfreq(n, 1 / SR)
    g = 1 / np.sqrt(1 + (f / hi) ** (2 * order)) / np.sqrt(1 + (lo / np.maximum(f, 1e-6)) ** (2 * order))
    x = np.fft.irfft(np.fft.rfft(r.standard_normal(n)) * g, n)
    return x / np.std(x)


def slow(n, seed, parts=5):
    """A slow drift 0..1 that loops."""
    r = S.rng(seed)
    u = np.arange(n) / n
    x = sum(np.sin(S.TAU * (k * u + r.uniform())) / k ** .5 for k in range(1, parts + 1))
    return (x - x.min()) / (x.max() - x.min())


def scatter(n, seed, count, make):
    out = np.zeros((2, n))
    r = S.rng(seed)
    for i in range(count):
        s = stereo(make(r, i), r.uniform(-.9, .9))
        at = int(r.uniform(0, n))
        idx = (at + np.arange(s.shape[1])) % n
        out[:, idx] += s * r.uniform(.3, 1)
    return out


AIRS = {'wind': -28, 'birds': -29, 'forest': -29, 'rain': -26, 'fire': -28, 'tavern': -28, 'night': -30, 'camp': -29, 'coast': -27,
        'river': -29, 'marsh': -30, 'town': -29, 'hall': -31, 'stone': -33, 'cave': -31, 'barn': -31, 'war': -29, 'void': -31}


def ambience(name):
    """Half a minute of a place, whose end runs into its start."""
    n = 28 * SR

    def pair(f):
        return np.stack([f(0), f(1)])

    def wind(seed, lo=140, hi=700):
        return pair(lambda c: loop_noise(n, seed + c, lo, hi, 2) * (.25 + .75 * slow(n, seed + c, 9) ** 1.6)
                    + loop_noise(n, seed + 5 + c, 520, 760, 5) * slow(n, seed + 3 + c, 11) ** 3 * .35)

    def leaves(seed):
        return pair(lambda c: loop_noise(n, seed + c, 1800, 7500, 1) * slow(n, seed + c, 9) ** 2 * .3)

    def far(x, lo=120, hi=2400, amount=.7):
        x = S.filt(x, lo, hi)
        w = S.reverb(x, CAVE, True)
        return x * .5 + w * amount * np.std(x) / max(1e-9, np.std(w))

    def song(r, i):
        """One bird, saying its own thing a few times."""
        f, kind = r.uniform(2300, 4600), i % 4
        parts, at = [], 0.0
        for k in range(int(r.integers(2, 6))):
            d = r.uniform(.05, .16)
            m = int(d * SR)
            u = np.linspace(0, 1, m)
            bend = [1 + .22 * np.sin(u * math.pi), 1.2 - .3 * u, .9 + .3 * u, 1 + .08 * np.sin(u * 60)][kind]
            parts.append((np.sin(S.TAU * np.cumsum(f * bend * (1 - .04 * k)) / SR) * np.hanning(m), at, .5))
            at += d + r.uniform(.03, .14)
        return layer(*parts)

    def cricket(r, i):
        m = int(.5 * SR)
        t = S.ts(m)
        return np.sin(S.TAU * r.uniform(3900, 4700) * t) * (np.sin(S.TAU * 19 * t) > .1) * np.hanning(m) * .5

    def owl(r, i):
        return layer(*[(S.flute(r.uniform(370, 390), d, .5, i) * 1.4, at, 1) for at, d in ((0, .35), (.6, .16), (.85, .5))])

    def frog(r, i):
        f = r.uniform(420, 760)
        return layer(*[(S.voice(.11, lambda u: f * .22 * (1 + .3 * u), [[(f, 90, 1.2), (f * 2.3, 200, .5)]], 700 + i, .5, .1, bump(.4, 1)), k * r.uniform(.17, .2), .6) for k in range(int(r.integers(2, 5)))])

    def pop(r, i):
        return S.filt(r.standard_normal(900), 700, 6500) * np.exp(-np.arange(900) / r.uniform(12, 150)) * r.exponential(1)

    def hearth(k=1.0):
        return pair(lambda c: loop_noise(n, 21 + c, 90, 380) * (.5 + .5 * slow(n, 22 + c, 40))) * .5 * k + scatter(n, 23, int(420 * k), pop) * 1.3

    def mutter(r, i):
        b = r.uniform(95, 210)
        words = [(S.voice(r.uniform(.12, .3), lambda u, p=b * r.uniform(.9, 1.15): p * (1.05 - .1 * u), [[MALE, FEMALE][i % 2][v] for v in r.choice(['oh', 'uh', 'ah'], 2)], 500 + i * 9 + k, .1, .12, bump(.35, 1)), 0, 1)
                 for k in range(int(r.integers(3, 8)))]
        at, out = 0.0, []
        for w, _, g in words:
            out.append((w, at, g))
            at += len(w) / SR * r.uniform(.75, 1.2)
        return layer(*out)

    def people(seed, count, hi):
        return S.filt(scatter(n, seed, count, mutter), 160, hi)

    def drip(r, i):
        m = int(.12 * SR)
        t = S.ts(m)
        return np.sin(S.TAU * np.cumsum(r.uniform(900, 1700) * (1 + 2.2 * t)) / SR) * np.exp(-t * 48)

    def creak(r, i):
        return S.voice(r.uniform(.25, .6), lambda u, b=r.uniform(60, 95): b * (1 + .4 * np.sin(u * 3)), [[(r.uniform(480, 900), 120, 1), (1700, 250, .4)]], 800 + i, .5, .08, bump(.5, 1)) * .5

    if name == 'wind':
        return wind(1)
    if name == 'birds':
        return wind(61) * .3 + leaves(62) + scatter(n, 63, 30, song) * .3
    if name == 'forest':
        tap = lambda r, i: layer(*[(knock(i, 780, .05), k * .055, .5) for k in range(9)])
        return wind(65, 110, 480) * .35 + leaves(66) * 2 + far(scatter(n, 67, 18, song), 1500, 6000) * .45 + far(scatter(n, 68, 2, tap), 300, 3000) * .5
    if name == 'rain':
        drop = lambda r, i: S.filt(r.standard_normal(700), 1400, 9000) * np.exp(-np.arange(700) / r.uniform(40, 180))
        return pair(lambda c: loop_noise(n, 11 + c, 700, 7000, 1) * (.32 + .12 * slow(n, 15 + c, 7))) + scatter(n, 12, 1800, drop) * .7 + wind(13) * .25
    if name == 'fire':
        return hearth()
    if name == 'tavern':
        mug = lambda r, i: layer((knock(i, r.uniform(500, 900), .1), 0, .6), (knock(i + 3, 210, .12), .01, .5))
        return hearth(.6) * .7 + people(71, 90, 1500) * .8 + scatter(n, 72, 14, mug) * .35
    if name == 'night':
        return wind(31, 90, 420) * .4 + scatter(n, 32, 52, cricket) * .5 + S.reverb(scatter(n, 34, 2, owl), CAVE, True) * .5
    if name == 'camp':
        snort = lambda r, i: S.moving(.35, lambda u: 700 - 300 * u, .6, 740 + i, bump(.2, .8)) * 3
        return hearth(.6) * .8 + scatter(n, 32, 30, cricket) * .3 + people(74, 22, 1000) * .4 + scatter(n, 75, 4, snort) * .3 + wind(76, 90, 380) * .3
    if name == 'coast':
        u = np.arange(n) / n
        surf = lambda c: loop_noise(n, 41 + c, 200, 3800, 1) * (np.maximum(0, np.sin(S.TAU * (5 * u + c * .06))) ** 2.2 * (.6 + .4 * slow(n, 43, 4)) + .12)
        gull = lambda r, i: layer(*[(S.voice(.32, lambda u: 900 - 280 * u + 120 * np.sin(u * 5), [[(1900, 400, 1), (3100, 500, .5)]], 780 + i, .25, .15, bump(.25, .9)), k * .4, .8 - k * .15) for k in range(int(r.integers(2, 5)))])
        return pair(surf) + pair(lambda c: loop_noise(n, 45 + c, 60, 260)) * .3 + far(scatter(n, 47, 5, gull), 700, 4500) * .3
    if name == 'river':
        blub = lambda r, i: np.sin(S.TAU * np.cumsum(np.linspace(1, r.uniform(1.2, 1.7), 1800) * r.uniform(380, 1100)) / SR) * np.hanning(1800)
        return pair(lambda c: loop_noise(n, 81 + c, 350, 2600, 1) * (.6 + .4 * slow(n, 82 + c, 60))) * .5 + scatter(n, 83, 900, blub) * .28 + scatter(n, 84, 8, song) * .16
    if name == 'marsh':
        return wind(86, 90, 420) * .4 + scatter(n, 87, 34, frog) * .4 + scatter(n, 88, 26, cricket) * .3 + scatter(n, 89, 40, drip) * .1
    if name == 'town':
        ham = lambda r, i: layer(*[(S.steel([(1500, .4, .1), (2700, .3, .07)], .3, .4, i), k * .55, .6) for k in range(4)])
        cart = lambda r, i: crackle(2.6, 910 + i, 60, 200, 1400) * np.hanning(int(2.6 * SR)) * 1.4
        return people(91, 120, 1700) * .8 + far(scatter(n, 92, 3, ham), 400, 4000) * .4 + scatter(n, 93, 5, cart) * .4 + wind(94) * .25
    if name == 'hall':
        return far(people(51, 60, 900), 120, 900) * .9 + wind(52, 60, 240) * .4
    if name == 'stone':
        return wind(53, 70, 300) * .7 + far(scatter(n, 54, 5, creak), 150, 1500) * .35 + far(scatter(n, 55, 5, drip), 400, 4000) * .2
    if name == 'cave':
        return wind(56, 60, 260) * .6 + far(scatter(n, 57, 34, drip), 400, 5000, 1) * .6
    if name == 'barn':
        shuffle = lambda r, i: crackle(.5, 940 + i, 180, 500, 3500) * np.hanning(int(.5 * SR))
        snort = lambda r, i: S.moving(.35, lambda u: 700 - 300 * u, .6, 760 + i, bump(.2, .8)) * 3
        return wind(58, 100, 420) * .5 + scatter(n, 59, 7, creak) * .4 + scatter(n, 60, 12, shuffle) * .8 + scatter(n, 64, 5, snort) * .35
    if name == 'war':
        steel = lambda r, i: ring(i, r.uniform(1300, 2300), .12, .5)
        cry = lambda r, i: shout(i, ['m', 'foe', 'f'][i % 3], ['attack', 'hurt'][i % 2])
        drum = np.zeros((2, n))
        for k in range(28):
            d = S.small(S.taiko(.8, k % 5, 60), .8)
            idx = (int(k * SR) + np.arange(d.shape[1])) % n
            drum[:, idx] += d * (.7 if k % 4 else 1)
        return far(scatter(n, 95, 60, steel), 500, 3000) * .5 + far(scatter(n, 96, 30, cry), 250, 1800) * .6 + far(drum, 60, 1200) * .5 + wind(97) * .4
    # The far side of the door: nothing, and it is breathing.
    u = np.arange(n) / n
    breath = np.maximum(0, np.sin(S.TAU * 4 * u)) ** 2
    return pair(lambda c: loop_noise(n, 98 + c, 200, 620, 2) * (breath * .8 + .08)) + pair(lambda c: loop_noise(n, 99 + c, 60, 170)) * .35


def make_air(name):
    x = ambience(name)
    x = x / np.max(np.abs(x)) * .8
    encode(x, os.path.join(OUT, 'ambience', name + '.ogg'), 1, AIRS[name])
    return f'ambience {name}'


# =================================================================== write

def write_wav(path, x):
    pcm = (np.clip(x, -1, 1) * 32767).astype('<i2').T
    with wave.open(path, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def loudness(path):
    out = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-af', 'ebur128', '-f', 'null', '-'],
                         capture_output=True, text=True).stderr
    return float([l for l in out.splitlines() if l.strip().startswith('I:')][-1].split()[1])


def encode(x, out, quality, target=None):
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, 'x.wav')
        if target is not None:
            write_wav(wav, x * 0.5)
            x = x * 0.5 * 10 ** ((target - loudness(wav)) / 20)
            peak = np.max(np.abs(x))
            if peak > 0.9:  # round the few peaks over the ceiling
                x = np.where(np.abs(x) > .7, np.sign(x) * (.7 + .2 * np.tanh((np.abs(x) - .7) / .2)), x)
        write_wav(wav, x)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        # Ogg Vorbis, not MP3: MP3 pads the end with silence, which is a
        # gap every time a track loops.
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', wav, '-map_metadata', '-1', '-c:a', 'libvorbis',
                        '-q:a', str(quality), out], check=True)


def make_track(name):
    x = render_track(name, TRACKS[name])
    encode(x, os.path.join(OUT, 'music', name + '.ogg'), 2, LOUDNESS[name])
    return f'music {name}: {x.shape[1] / SR:.1f}s'


# How loud the ear finds each one (dB, A-weighted, its loudest 50 ms). A
# peak meter had the heaviest blow quieter than a scratch.
WEIGH = {
    'hit_blade': -15.5, 'hit_blunt': -14.5, 'hit_pierce': -15.5, 'hit_claw': -15.5, 'hit_magic': -15.5, 'crit': -10.5, 'heavy': -11,
    'block': -15, 'clang': -14.5, 'fall': -18, 'stagger': -20, 'bleed': -19, 'guard': -21, 'step': -27, 'flee': -21, 'heartbeat': -19,
    'toll': -16, 'arc': -17, 'art_stone': -12, 'art_dirt': -14, 'fail': -19, 'bow_draw': -23, 'defeat': -16, 'coin_loss': -20,
    'cue_bell': -21, 'cue_felt': -21, 'cue_knock': -19, 'cue_latch': -23, 'cue_door': -21, 'cue_thunder': -20, 'cue_hooves': -22,
    'cue_crow': -23, 'cue_whistle': -22, 'cue_drum': -20, 'cue_egg': -21, 'cue_breath': -21,
}
# Blows and bodies whose weight is under what a phone can play.
DEEP = {'hit_blade': .8, 'hit_blunt': 1.2, 'hit_pierce': .6, 'crit': 1, 'heavy': 1.3, 'block': 1, 'fall': 1, 'heartbeat': 1.6, 'toll': 1.4,
        'bleed': .6, 'arc': .7, 'art_stone': 1, 'flee': .6, 'stagger': .6, 'step': .6, 'fail': .6, 'coin_loss': .5, 'defeat': .5, 'art_roar': .5}


def heard(x):
    m = x.mean(0)
    f = np.fft.rfftfreq(len(m), 1 / SR)
    a = 12194 ** 2 * f ** 4 / ((f ** 2 + 20.6 ** 2) * np.sqrt((f ** 2 + 107.7 ** 2) * (f ** 2 + 737.9 ** 2)) * (f ** 2 + 12194 ** 2))
    e = np.fft.irfft(np.fft.rfft(m) * a, len(m))
    k = max(1, len(e) // 2205)
    return 20 * math.log10(max(math.sqrt((part ** 2).mean()) for part in np.array_split(e, k)) + 1e-9)


def weigh(x, to):
    """Turns a sound up or down until the ear finds it `to` loud. What
    would go over the top is rounded, never cut."""
    for _ in range(8):
        g = 10 ** ((to - heard(x)) / 20)
        if abs(g - 1) < .03:
            break
        x = np.tanh(x * min(g, 3) / .84) * .84 if g > 1 else x * g
    return x


def make_sfx(name):
    takes, make, gain = sfx()[name]
    for k in range(takes):
        x = stereo(np.asarray(make(k)))
        x = S.filt(np.pad(x, ((0, 0), (64, 2000))), 35, 15000)
        x = x / max(1e-9, np.max(np.abs(x)))
        x = np.tanh(x * 1.5) / math.tanh(1.5) * .85 * min(1, gain)
        if name in DEEP:
            x = S.small(x, DEEP[name])
        if name in WEIGH:
            x = weigh(x / max(1e-9, np.max(np.abs(x))) * .85, WEIGH[name])
        live = np.nonzero(np.max(np.abs(x), 0) > .003)[0]
        # Android's SoundPool cuts a sound at 1 MB decoded (5.9 s in stereo),
        # so long tails are faded out before it can.
        x = x[:, max(0, live[0] - 20):min(live[-1] + 1, int(5.4 * SR))].copy()
        rise, fall = 60, min(x.shape[1], int((1.2 if x.shape[1] > 5.3 * SR else .02) * SR))
        x[:, :rise] *= np.linspace(0, 1, rise)
        x[:, -fall:] *= np.linspace(1, 0, fall)
        encode(x, os.path.join(OUT, 'sfx', f'{name}_{k + 1}.ogg'), 4)
    return f'sfx {name} x{takes}'


def main():
    only = set(sys.argv[sys.argv.index('--only') + 1].split(',')) if '--only' in sys.argv else None
    want = lambda n: only is None or n in only
    with ProcessPoolExecutor() as pool:
        jobs = ([pool.submit(make_track, n) for n in TRACKS if want(n)] + [pool.submit(make_air, n) for n in AIRS if want('air_' + n)]
                + [pool.submit(make_sfx, n) for n in sfx() if want(n)])
        for j in jobs:
            print(j.result(), flush=True)


if __name__ == '__main__':
    main()
