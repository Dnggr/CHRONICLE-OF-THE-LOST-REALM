#!/usr/bin/env python3
"""Measures what tool/make_audio.py wrote, since numbers can be checked
by a machine: tuning, clipping, loop seams, when an impact peaks, and
loudness. Exits 1 if anything is out of range.

    python3 tool/check_audio.py
"""
import glob
import os
import subprocess
import sys

import numpy as np

import make_audio as M
import synth as S

bad = []


def load(p):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-f', 'f32le', '-ac', '2', '-ar', str(S.SR), '-'],
                         capture_output=True).stdout
    return np.frombuffer(raw, '<f4').reshape(-1, 2).T


for name, make in M.INSTR.items():
    if name in ('spicc', 'drone'):
        continue
    for f in (110.0, 220.0, 440.0):
        x = make(f, 1.5, .9, 3).mean(0)
        spec = np.abs(np.fft.rfft(x * np.hanning(len(x)), 2 ** 18))
        fr = np.fft.rfftfreq(2 ** 18, 1 / S.SR)
        k = 2 if name.startswith(('choir', 'monks')) else 1
        band = (fr > f * k * .94) & (fr < f * k * 1.06)
        got = fr[band][np.argmax(spec[band])] / k
        cents = 1200 * np.log2(got / f)
        if abs(cents) > 12:
            bad.append(f'{name} at {f:.0f} Hz is {cents:+.0f} cents out')

for p in sorted(glob.glob(os.path.join(M.OUT, '*', '*.ogg'))):
    x = load(p)
    kind, name = p.split(os.sep)[-2:]
    peak, dur = np.max(np.abs(x)), x.shape[1] / S.SR
    clip = np.mean(np.abs(x) > .999)
    note = ''
    if clip > 1e-5:
        bad.append(f'{name} clips')
    if kind == 'sfx':
        e = np.convolve(np.max(np.abs(x), 0), np.ones(64) / 64, 'same')
        at = np.argmax(e > .5 * e.max()) / S.SR * 1000
        note = f'attack {at:.0f} ms'
        if name.split('_')[0] in ('hit', 'clang', 'parry', 'block', 'crit', 'heavy') and at > 25:
            bad.append(f'{name} lands late: {at:.0f} ms')
        if peak < .08:
            bad.append(f'{name} is nearly silent')
    else:
        jump = np.max(np.abs(x[:, 0] - x[:, -1]))
        typical = np.percentile(np.abs(np.diff(x)), 99.9)
        note = f'{M.loudness(p):.1f} LUFS seam {jump / typical:.2f} of a normal step'
        if jump > 2 * typical:
            bad.append(f'{name} clicks at its loop')
        win = x[:, :x.shape[1] // S.SR * S.SR].reshape(2, -1, S.SR)
        if np.sqrt((win ** 2).mean((0, 2))).min() < .003:
            bad.append(f'{name} falls silent somewhere')
    print(f'{kind:9} {name:20} {dur:6.2f}s peak {peak:.2f} {note}')
print('\n'.join(bad) or 'all in range')
sys.exit(bool(bad))
