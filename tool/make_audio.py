#!/usr/bin/env python3
"""Composes the game's music and synthesises its sound effects.

    python3 tool/make_audio.py              # writes assets/audio/...
    python3 tool/make_audio.py --only battle,hit

Everything is chiptune made from four voices of an old console: two
pulse waves (lead and arpeggio), a triangle (bass) and a noise channel
(drums, wind, impacts). Music is written note by note below and rendered
as a seamless loop; effects are short envelopes and pitch sweeps.

Output: assets/audio/music/<track>.ogg (needs ffmpeg) and
assets/audio/sfx/<name>.wav. Hand-made files with the same names can
replace any of them.
"""
import math
import os
import subprocess
import sys
import tempfile
import wave

import numpy as np

SR = 22050
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'assets', 'audio')
NOTE_INDEX = {'C': 0, 'C#': 1, 'Db': 1, 'D': 2, 'D#': 3, 'Eb': 3, 'E': 4, 'F': 5, 'F#': 6,
              'Gb': 6, 'G': 7, 'G#': 8, 'Ab': 8, 'A': 9, 'A#': 10, 'Bb': 10, 'B': 11}


def freq(name):
    """'A4' -> 440.0"""
    pitch, octave = name[:-1], int(name[-1])
    midi = 12 * (octave + 1) + NOTE_INDEX[pitch]
    return 440.0 * 2 ** ((midi - 69) / 12)


# ------------------------------------------------------------- oscillators

def pulse(f, n, duty=0.5, vib=0.0, vib_rate=5.5, slide_to=None):
    t = np.arange(n) / SR
    fr = np.full(n, f, dtype=float)
    if slide_to:
        fr = f * (slide_to / f) ** (t / max(t[-1], 1e-9))
    if vib:
        fr = fr * (1 + vib * np.sin(2 * math.pi * vib_rate * t) * np.clip(t * 4 - 0.3, 0, 1))
    phase = np.cumsum(fr) / SR
    return np.where((phase % 1.0) < duty, 1.0, -1.0)


def triangle(f, n, slide_to=None):
    t = np.arange(n) / SR
    fr = np.full(n, f, dtype=float)
    if slide_to:
        fr = f * (slide_to / f) ** (t / max(t[-1], 1e-9))
    phase = np.cumsum(fr) / SR % 1.0
    tri = 4 * np.abs(phase - 0.5) - 1
    return np.round(tri * 7.5) / 7.5  # 4-bit steps, like the real chip


def noise(n, period=1, seed=1):
    """LFSR noise; a longer period sounds lower."""
    rng = np.random.default_rng(seed)
    raw = rng.choice([-1.0, 1.0], size=n // period + 2)
    return np.repeat(raw, period)[:n]


def env(n, a=0.005, d=0.08, s=0.6, r=0.05):
    a_n, d_n, r_n = int(a * SR), int(d * SR), int(r * SR)
    e = np.full(n, float(s))
    e[:a_n] = np.linspace(0, 1, a_n) if a_n else e[:a_n]
    end = min(n, a_n + d_n)
    e[a_n:end] = np.linspace(1, s, end - a_n)
    if r_n and n > r_n:
        e[-r_n:] *= np.linspace(1, 0, r_n)
    return e


def lowpass(x, cutoff):
    """One-pole filter: takes the fizz off raw square waves."""
    a = math.exp(-2 * math.pi * cutoff / SR)
    y = np.empty_like(x)
    acc = 0.0
    for i, v in enumerate(x):
        acc = (1 - a) * v + a * acc
        y[i] = acc
    return y


# ------------------------------------------------------------------ music

CHORDS = {
    'Am': ['A', 'C', 'E'], 'F': ['F', 'A', 'C'], 'C': ['C', 'E', 'G'], 'G': ['G', 'B', 'D'],
    'E': ['E', 'G#', 'B'], 'Dm': ['D', 'F', 'A'], 'Em': ['E', 'G', 'B'], 'D': ['D', 'F#', 'A'],
    'B': ['B', 'D#', 'F#'], 'Cm': ['C', 'Eb', 'G'], 'Ab': ['Ab', 'C', 'Eb'], 'Fm': ['F', 'Ab', 'C'],
    'G7': ['G', 'B', 'F'], 'Db': ['Db', 'F', 'Ab'], 'Bdim': ['B', 'D', 'F'], 'Bb': ['Bb', 'D', 'F'],
    'A': ['A', 'C#', 'E'],
}


def parse(line):
    """'E5:1.5 D5:.5 r:1' -> [(name or None, beats)]"""
    out = []
    for tok in line.split():
        n, b = tok.split(':')
        out.append((None if n == 'r' else n, float(b)))
    return out


def render_track(spec):
    bpm = spec['bpm']
    beat = 60 / bpm
    bars = spec['chords']
    total_beats = 4 * len(bars)
    L = int(total_beats * beat * SR)
    tail = int(2.5 * SR)
    mix = np.zeros(L + tail)

    def place(sig, at):
        i = int(at * SR)
        mix[i:i + len(sig)] += sig[:len(mix) - i]

    # Lead: written melody, possibly two passes (second varied).
    for pass_i, lead in enumerate(spec['lead']):
        pos = pass_i * (total_beats // len(spec['lead'])) * beat
        for name, beats in parse(lead):
            dur = beats * beat
            if name:
                n = int(dur * SR * spec.get('legato', 0.92))
                sig = pulse(freq(name), n, spec.get('lead_duty', 0.25), vib=spec.get('vib', 0.006))
                sig *= env(n, d=0.12, s=0.55, r=min(0.08, dur * 0.3)) * spec.get('lead_vol', 0.22)
                place(sig, pos)
            pos += dur
    # Arpeggio and bass from the chord of each bar.
    arp_step = spec.get('arp', 0.5)
    for b, ch in enumerate(bars):
        tones = CHORDS[ch]
        octv = spec.get('arp_oct', 4)
        start = b * 4 * beat
        if arp_step:
            steps = int(4 / arp_step)
            pattern = spec.get('arp_pattern', [0, 1, 2, 1])
            for i in range(steps):
                tone = tones[pattern[i % len(pattern)] % 3]
                o = octv + (1 if pattern[i % len(pattern)] >= 3 else 0)
                n = int(arp_step * beat * SR * 0.85)
                sig = pulse(freq(f'{tone}{o}'), n, 0.125) * env(n, d=0.05, s=0.35, r=0.02)
                place(sig * spec.get('arp_vol', 0.07), start + i * arp_step * beat)
        bass_pat = spec.get('bass', [(0, 4)])
        pos = start
        for octave_up, beats in bass_pat:
            n = int(beats * beat * SR * 0.9)
            o = spec.get('bass_oct', 2) + octave_up
            sig = triangle(freq(f'{tones[0]}{o}'), n) * env(n, a=0.004, d=0.1, s=0.8, r=0.03)
            place(sig * spec.get('bass_vol', 0.3), pos)
            pos += beats * beat
    # Drums: k kick, s snare, h hat, '.' rest, one char per drum step.
    if spec.get('drums'):
        pat, step = spec['drums'], spec.get('drum_step', 0.5)
        for b in range(len(bars)):
            for i, ch in enumerate(pat):
                at = (b * 4 + i * step) * beat
                if ch == 'k':
                    n = int(0.12 * SR)
                    s = triangle(150, n, slide_to=45) * env(n, d=0.1, s=0.0, r=0.01) * 0.5
                    place(s, at)
                elif ch == 's':
                    n = int(0.14 * SR)
                    s = noise(n, 1, b * 31 + i) * env(n, d=0.12, s=0.0, r=0.01) * 0.22
                    place(s, at)
                elif ch == 'h':
                    n = int(0.04 * SR)
                    s = noise(n, 1, b * 7 + i) * env(n, d=0.03, s=0.0, r=0.005) * 0.07
                    place(s, at)
    if spec.get('wind'):
        n = L
        w = lowpass(noise(n, 3, 99), 500)
        swell = 0.5 + 0.5 * np.sin(np.arange(n) / SR * 2 * math.pi / (8 * 4 * beat))
        mix[:n] += w * swell * spec['wind']
    # Wrap the tail onto the start so the loop is seamless.
    mix[:tail] += mix[L:L + tail]
    mix = mix[:L]
    mix = lowpass(mix, spec.get('cutoff', 5200))
    # Pulse waves at narrow duty sit off centre; a constant shift keeps
    # the loop seamless and gives the headroom back.
    mix = mix - mix.mean()
    return mix / max(1e-9, np.max(np.abs(mix))) * 0.85


MENU = dict(  # The Chronicle: slow and grave, A minor.
    bpm=72, chords=['Am', 'F', 'C', 'G', 'Am', 'F', 'E', 'Am'] * 2,
    lead=['E5:1.5 D5:.5 C5:1 B4:1 A4:3 C5:1 G4:1.5 A4:.5 G4:1 E4:1 D4:2 G4:1 B4:1 '
          'C5:1.5 D5:.5 E5:1 A5:1 G5:1.5 F5:.5 E5:1 C5:1 D5:1 B4:1 G#4:1 B4:1 A4:4',
          'A5:1.5 G5:.5 E5:1 C5:1 F5:3 E5:1 E5:1.5 D5:.5 C5:1 G4:1 B4:2 D5:1 G5:1 '
          'E5:1.5 F5:.5 E5:1 C5:1 A4:1.5 C5:.5 F5:1 A5:1 G#5:1 E5:1 D5:1 B4:1 A4:4'],
    arp=0.5, arp_pattern=[0, 1, 2, 3, 2, 1], lead_duty=0.5, lead_vol=0.18, bass=[(0, 4)],
    cutoff=3600, vib=0.008,
)
ROAD = dict(  # The Salt Road: walking pace, D dorian.
    bpm=104, chords=['Dm', 'C', 'Dm', 'G', 'F', 'C', 'Am', 'Dm'] * 2,
    lead=['D5:.5 F5:.5 A5:1 G5:.5 F5:.5 E5:1 E5:.5 G5:.5 E5:1 D5:1 C5:1 '
          'D5:1.5 E5:.5 F5:1 A5:1 B5:1 A5:.5 G5:.5 F5:1 E5:1 '
          'F5:1 A5:1 C6:1 A5:1 G5:1.5 E5:.5 C5:2 E5:1 A5:1 G5:1 E5:1 D5:3 r:1',
          'A4:.5 D5:.5 F5:1 E5:.5 D5:.5 C5:1 C5:.5 E5:.5 G5:1 F5:1 E5:1 '
          'F5:1.5 G5:.5 A5:1 D6:1 B5:1.5 G5:.5 D5:1 B4:1 '
          'C5:1 F5:1 A5:1 F5:1 E5:1 G5:1 C6:2 C6:1 B5:.5 A5:.5 G5:1 E5:1 D5:3 r:1'],
    arp=0.5, arp_pattern=[0, 2, 1, 2], bass=[(0, 1), (1, 1), (0, 1), (1, 1)], bass_vol=0.26,
    drums='k.h.k.h.', lead_vol=0.2,
)
HEARTH = dict(  # Talbot Farm: warm, G major, for the crossroads and the people you love.
    bpm=86, chords=['G', 'Em', 'C', 'D', 'G', 'Em', 'Am', 'D'] * 2,
    lead=['B4:1 D5:1 G5:1.5 F#5:.5 E5:2 D5:1 B4:1 C5:1 E5:1 G5:1 E5:1 D5:3 A4:1 '
          'B4:1 D5:1 G5:1 B5:1 A5:1.5 G5:.5 E5:2 C5:1 E5:1 D5:1 C5:1 B4:2 A4:1 F#4:1',
          'G5:1.5 F#5:.5 E5:1 D5:1 B4:2 G4:1 B4:1 E5:1 D5:1 C5:1 E5:1 F#5:3 r:1 '
          'G5:1 B5:1 D6:1 B5:1 G5:1.5 E5:.5 B4:2 A4:1 C5:1 E5:1 A5:1 F#5:2 D5:1 F#5:1'],
    arp=0.5, arp_pattern=[0, 1, 2, 1], lead_duty=0.5, lead_vol=0.17, bass=[(0, 2), (0, 2)],
    cutoff=3200, vib=0.01,
)
DREAD = dict(  # Ash Wind: the Legion, the Demon Lord, the dragon's smoke.
    bpm=60, chords=['Cm', 'Ab', 'Fm', 'G7', 'Cm', 'Db', 'Bdim', 'G7'],
    lead=['G4:2 r:1 Ab4:1 G4:3 r:1 F4:1 Ab4:1 B3:2 C4:4 '
          'Eb5:2 D5:1 C5:1 Db5:3 r:1 B4:1 D5:1 F5:2 Eb5:1 D5:1 B4:2'],
    arp=1.0, arp_pattern=[0, 2, 1, 2], arp_oct=3, arp_vol=0.06, lead_duty=0.125,
    lead_vol=0.16, bass=[(0, 4)], bass_oct=1, bass_vol=0.4, drums='k...', drum_step=1.0,
    wind=0.05, cutoff=2400, vib=0.015, legato=0.98,
)
BATTLE = dict(  # Steel on the Road: E minor, fast.
    bpm=152, chords=['Em', 'C', 'D', 'B', 'Em', 'C', 'Am', 'B'] * 2,
    lead=['E5:.5 E5:.5 G5:.5 E5:.5 B5:1 A5:.5 G5:.5 G5:.5 E5:.5 C5:1 E5:.5 G5:.5 C6:1 '
          'A5:.5 F#5:.5 D5:1 F#5:.5 A5:.5 D6:1 D#6:1.5 B5:.5 F#5:1 D#5:1 '
          'E5:.5 G5:.5 B5:.5 E6:.5 D6:.5 B5:.5 G5:1 E6:1 C6:.5 G5:.5 E5:1 G5:1 '
          'A5:.5 C6:.5 E6:1 D6:.5 C6:.5 A5:1 B5:1 F#5:1 D#5:1 B4:1',
          'B4:.5 E5:.5 G5:.5 B5:.5 A5:1 G5:1 E5:.5 G5:.5 C6:.5 E6:.5 D6:1 C6:1 '
          'D6:.5 A5:.5 F#5:.5 D5:.5 E5:1 F#5:1 B5:1 A5:.5 F#5:.5 D#5:2 '
          'G5:1 F#5:.5 E5:.5 B5:2 C6:1 B5:.5 A5:.5 G5:2 '
          'E6:1 D6:.5 C6:.5 A5:1 C6:1 B5:2 D#6:2'],
    arp=0.25, arp_pattern=[0, 1, 2, 3], arp_vol=0.05, lead_duty=0.25, lead_vol=0.2,
    bass=[(0, .5), (1, .5)] * 4, bass_vol=0.28, drums='k.h.s.h.k.k.s.hh', drum_step=0.25,
    cutoff=6000, vib=0.004, legato=0.85,
)
# Second sections. Each loop was one tune played twice (25-53 s), which
# wears thin over an evening's reading; now most run A A' B A, with a
# B section that leaves the home chord and comes back to it.
B_SECTIONS = {
    'menu': (['F', 'G', 'Em', 'Am', 'Dm', 'G', 'C', 'E'],
             'A4:1 C5:1 F5:2 G5:1.5 F5:.5 D5:2 E5:1 G5:1 B5:2 A5:3 r:1 '
             'F5:1.5 E5:.5 D5:1 A4:1 B4:1 D5:1 G5:1 F5:1 E5:2 G5:1 C6:1 B5:2 G#5:1 E5:1'),
    'road': (['F', 'C', 'G', 'Dm', 'Bb', 'F', 'G', 'A'],
             'A5:1 C6:1 A5:.5 G5:.5 F5:1 E5:1 G5:1 C5:2 D5:.5 E5:.5 G5:1 B5:1 A5:.5 G5:.5 '
             'F5:1.5 E5:.5 D5:2 D5:1 F5:1 Bb5:1 A5:.5 G5:.5 A5:1.5 G5:.5 F5:1 C5:1 '
             'B4:1 D5:1 G5:1 B5:1 A5:1 E5:.5 C#5:.5 A4:1 r:1'),
    'hearth': (['C', 'D', 'Em', 'Em', 'C', 'Am', 'D', 'D'],
               'E5:1 G5:1 C6:1.5 B5:.5 A5:2 F#5:1 D5:1 E5:1 G5:1 B5:1 G5:1 E5:3 r:1 '
               'C5:1 E5:1 G5:1 E5:1 A5:1.5 G5:.5 E5:1 C5:1 D5:1 F#5:1 A5:1 C6:1 B5:1 A5:1 F#5:2'),
    'battle': (['Am', 'Em', 'Am', 'B', 'C', 'D', 'B', 'B'],
               'A5:.5 A5:.5 C6:.5 A5:.5 E6:1 C6:1 B5:.5 G5:.5 E5:.5 G5:.5 B5:2 '
               'C6:.5 B5:.5 A5:.5 E5:.5 A5:1 C6:1 B5:1 A5:.5 F#5:.5 D#5:2 '
               'E5:.5 G5:.5 C6:.5 G5:.5 E6:1 D6:1 F#5:.5 A5:.5 D6:.5 A5:.5 F#6:1 E6:1 '
               'D#6:1 B5:1 F#5:1 B5:1 D#6:.5 E6:.5 F#6:1 B5:2'),
    'dread': (['Ab', 'Fm', 'Cm', 'G7', 'Ab', 'Db', 'G7', 'G7'],
              'C5:2 Eb5:1 C5:1 Ab4:3 r:1 G4:2 Eb4:1 G4:1 F4:2 D4:2 '
              'Eb5:2 r:1 C5:1 Db5:3 F4:1 G4:2 B3:1 D4:1 F4:3 r:1'),
}


def with_b(spec, name):
    """A A' (+ B) (+ A again): the chord list and melody passes grow
    together, one 8-bar pass per melody line."""
    chords, melody = B_SECTIONS[name]
    first = spec['chords'][:8]
    leads = list(spec['lead'])
    if len(leads) == 1:  # dread: A then B
        return dict(spec, chords=spec['chords'] + chords, lead=leads + [melody])
    return dict(spec, chords=spec['chords'] + chords + first, lead=leads + [melody, leads[0]])


for _name, _spec in (('menu', MENU), ('road', ROAD), ('hearth', HEARTH), ('battle', BATTLE), ('dread', DREAD)):
    _spec.update(with_b(_spec, _name))

TRACKS = {'menu': MENU, 'road': ROAD, 'hearth': HEARTH, 'dread': DREAD, 'battle': BATTLE}


# ------------------------------------------------------------------ effects

def seq(notes, step, duty=0.5, vol=0.5, tri=False):
    out = []
    for name in notes:
        n = int(step * SR)
        s = (triangle(freq(name), n) if tri else pulse(freq(name), n, duty))
        out.append(s * env(n, d=0.04, s=0.5, r=0.02) * vol)
    return np.concatenate(out)


def sweep(f0, f1, dur, duty=0.5, vol=0.5, tri=False, shape=None):
    n = int(dur * SR)
    s = triangle(f0, n, slide_to=f1) if tri else pulse(f0, n, duty, slide_to=f1)
    return s * (shape if shape is not None else env(n, d=dur * 0.7, s=0.0, r=0.01)) * vol


def burst(dur, period=1, vol=0.5, seed=3, cutoff=None, decay=True):
    n = int(dur * SR)
    s = noise(n, period, seed)
    if cutoff:
        s = lowpass(s, cutoff) * 3
    e = np.linspace(1, 0, n) ** (2 if decay else 1)
    return s * e * vol


def pad(a, n):
    return np.pad(a, (0, max(0, n - len(a))))


def layer(*parts):
    n = max(len(p) for p in parts)
    return sum(pad(p, n) for p in parts)


def sfx():
    return {
        # Interface
        'tap': sweep(880, 1320, 0.04, 0.25, 0.35),
        'choice': layer(seq(['E5', 'A5'], 0.05, 0.25, 0.35)),
        'page': burst(0.12, 2, 0.18, cutoff=2500, decay=False) * np.hanning(int(0.12 * SR)),
        'success': seq(['C5', 'E5', 'G5', 'C6'], 0.06, 0.25, 0.4),
        'fail': layer(seq(['E4', 'D#4', 'D4'], 0.11, 0.5, 0.35), sweep(220, 110, 0.35, 0.5, 0.15)),
        'coin': seq(['B5', 'E6'], 0.06, 0.5, 0.35) * 1.0,
        'coin_loss': seq(['E5', 'B4'], 0.07, 0.5, 0.3),
        'rep_up': seq(['G4', 'C5', 'E5'], 0.07, 0.125, 0.35),
        'rep_down': seq(['E4', 'C4'], 0.1, 0.125, 0.35),
        'item': seq(['G5', 'B5', 'D6', 'G6'], 0.05, 0.25, 0.3),
        'heart': layer(seq(['E5', 'G#5', 'B5', 'E6'], 0.09, 0.5, 0.25), seq(['E4'], 0.36, tri=True, vol=0.3)),
        # Battle
        'swing': burst(0.16, 1, 0.35, cutoff=3500, decay=False) * np.sin(np.linspace(0, math.pi, int(0.16 * SR))),
        'hit': layer(burst(0.12, 2, 0.6), sweep(300, 60, 0.12, 0.5, 0.35, tri=True)),
        'crit': layer(burst(0.2, 1, 0.6), sweep(1200, 200, 0.18, 0.125, 0.3), seq(['C6', 'G6'], 0.05, 0.25, 0.2)),
        'clang': layer(pulse(1568, int(0.3 * SR), 0.5) * env(int(0.3 * SR), d=0.28, s=0, r=0.01) * 0.2,
                       pulse(2093, int(0.3 * SR), 0.5) * env(int(0.3 * SR), d=0.2, s=0, r=0.01) * 0.15,
                       burst(0.05, 1, 0.4)),
        'miss': burst(0.22, 1, 0.25, cutoff=1800, decay=False) * np.sin(np.linspace(0, math.pi, int(0.22 * SR))),
        'hurt': layer(sweep(520, 140, 0.22, 0.5, 0.4), burst(0.1, 3, 0.4)),
        'heavy': layer(burst(0.3, 4, 0.7), sweep(160, 40, 0.3, 0.5, 0.5, tri=True)),
        'guard': layer(sweep(400, 600, 0.08, 0.25, 0.25), burst(0.04, 1, 0.2)),
        'flee': seq(['C5', 'A4', 'F4', 'D4', 'C4'], 0.045, 0.25, 0.3),
        # Stings
        'victory': layer(seq(['C5', 'E5', 'G5', 'C6', 'G5', 'C6'], 0.11, 0.25, 0.35),
                         seq(['C3', 'G3', 'C4'], 0.22, tri=True, vol=0.4)),
        'defeat': layer(seq(['A4', 'G4', 'E4', 'D4', 'A3'], 0.22, 0.5, 0.3),
                        seq(['A2'], 1.1, tri=True, vol=0.4)),
        'toll': layer(*(pulse(f, int(2.2 * SR), 0.5) * env(int(2.2 * SR), a=0.002, d=2.1, s=0, r=0.05) * v
                        for f, v in ((220, 0.25), (440, 0.12), (523, 0.08), (660, 0.06)))),
        'arc': seq(['A4', 'E5', 'A5'], 0.14, 0.5, 0.3),
    }


# -------------------------------------------------------------------- write

def write_wav(path, data):
    pcm = np.clip(data, -1, 1)
    pcm = (pcm * 32767).astype('<i2')
    with wave.open(path, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


# Loudness each track is set to (LUFS), so moving from the road to a
# fight does not jump in volume. Dread sits a little under the rest.
LOUDNESS = {'menu': -18, 'road': -18, 'hearth': -18, 'dread': -20, 'battle': -17}

# Effects are levelled by kind: interface sounds play on every touch and
# must sit well under the fight; the tap is quietest of all.
SFX_GAIN = {'tap': 0.3, 'choice': 0.45, 'page': 0.5, 'success': 0.5, 'fail': 0.55,
            'coin': 0.45, 'coin_loss': 0.45, 'rep_up': 0.45, 'rep_down': 0.45,
            'item': 0.45, 'heart': 0.6, 'arc': 0.55, 'toll': 0.85,
            'victory': 0.75, 'defeat': 0.75, 'flee': 0.5, 'swing': 0.75}


def loudness(path):
    out = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-af', 'ebur128',
                          '-f', 'null', '-'], capture_output=True, text=True).stderr
    return float([l for l in out.splitlines() if l.strip().startswith('I:')][-1].split()[1])


def main():
    only = set(sys.argv[sys.argv.index('--only') + 1].split(',')) if '--only' in sys.argv else None
    os.makedirs(os.path.join(OUT, 'music'), exist_ok=True)
    os.makedirs(os.path.join(OUT, 'sfx'), exist_ok=True)
    for name, spec in TRACKS.items():
        if only and name not in only:
            continue
        data = render_track(spec)
        with tempfile.TemporaryDirectory() as tmp:
            wav = os.path.join(tmp, name + '.wav')
            write_wav(wav, data)
            gain = 10 ** ((LOUDNESS[name] - loudness(wav)) / 20)
            data = data * min(gain, 0.89 / np.max(np.abs(data)))  # peak under -1 dB
            write_wav(wav, data)
            # Ogg Vorbis, not MP3: MP3 pads the end with silence, which was
            # a gap of up to 60 ms every time a track looped.
            out = os.path.join(OUT, 'music', name + '.ogg')
            subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', wav, '-ac', '1',
                            '-c:a', 'libvorbis', '-q:a', '4', out], check=True)
        print(f'music {name}: {len(data) / SR:.1f}s')
    for name, data in sfx().items():
        if only and name not in only:
            continue
        data = data / max(1e-9, np.max(np.abs(data))) * 0.8 * SFX_GAIN.get(name, 1.0)
        fade = min(len(data), int(0.005 * SR))
        data[-fade:] *= np.linspace(1, 0, fade)
        # A hit that starts at half volume clicks; 2 ms of fade-in keeps
        # the attack sharp without the click.
        rise = min(len(data), int(0.002 * SR))
        data[:rise] *= np.linspace(0, 1, rise)
        write_wav(os.path.join(OUT, 'sfx', name + '.wav'), data)
    print('sfx written')


if __name__ == '__main__':
    main()
