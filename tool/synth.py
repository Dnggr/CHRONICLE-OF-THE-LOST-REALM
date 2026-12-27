"""Instruments, impacts and rooms for tool/make_audio.py. numpy only.

Every voice returns stereo float audio shaped (2, n) at SR. Nothing here
is sampled: strings are plucked by Karplus-Strong, bowed strings, horns,
flutes and voices are built from harmonics, steel and bells from the
inharmonic modes a struck bar rings with, and rooms are a decaying noise
impulse the dry sound is convolved with.
"""
import math

import numpy as np

SR = 44100
NOTE = {'C': 0, 'C#': 1, 'Db': 1, 'D': 2, 'D#': 3, 'Eb': 3, 'E': 4, 'F': 5, 'F#': 6,
        'Gb': 6, 'G': 7, 'G#': 8, 'Ab': 8, 'A': 9, 'A#': 10, 'Bb': 10, 'B': 11}
TAU = 2 * math.pi


def midi(name):
    return 12 * (int(name[-1]) + 1) + NOTE[name[:-1]]


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def ts(n):
    return np.arange(n) / SR


def rng(seed):
    return np.random.default_rng(int(seed) & 0x7fffffff)


def stereo(x, pan=0.0):
    """Mono to stereo at constant power; pan -1 left .. 1 right."""
    if x.ndim == 2:
        return x
    a = (pan + 1) * math.pi / 4
    return np.stack([x * math.cos(a) * 1.41, x * math.sin(a) * 1.41])


def adsr(n, a, d, s, r):
    """Attack and decay in seconds, sustain level, release at the end."""
    e = np.ones(n) * s
    an, dn, rn = (max(1, int(v * SR)) for v in (a, d, r))
    an = min(an, n)
    e[:an] = np.sin(np.linspace(0, math.pi / 2, an)) ** 2
    m = min(n, an + dn)
    if m > an:
        e[an:m] = s + (1 - s) * np.exp(-np.linspace(0, 5, m - an))
    rn = min(rn, n)
    e[-rn:] *= np.cos(np.linspace(0, math.pi / 2, rn)) ** 2
    return e


def filt(x, lo=None, hi=None, order=2):
    """High-pass at `lo` and low-pass at `hi`, Butterworth slopes, done on
    the spectrum so any length is quick."""
    n = x.shape[-1]
    f = np.fft.rfftfreq(n, 1 / SR)
    g = np.ones_like(f)
    if hi:
        g /= np.sqrt(1 + (f / hi) ** (2 * order))
    if lo:
        with np.errstate(divide='ignore'):
            g /= np.sqrt(1 + (lo / np.maximum(f, 1e-6)) ** (2 * order))
    return np.fft.irfft(np.fft.rfft(x) * g, n)


def peaks(x, bands):
    """Resonances: [(centre Hz, width Hz, gain)] added over the dry sound."""
    n = x.shape[-1]
    f = np.fft.rfftfreq(n, 1 / SR)
    g = np.zeros_like(f)
    for c, w, v in bands:
        g += v * np.exp(-0.5 * ((f - c) / w) ** 2)
    return np.fft.irfft(np.fft.rfft(x) * g, n)


def noise(n, seed):
    return rng(seed).standard_normal(n) * 0.35


# ------------------------------------------------------------- instruments

def pluck(f, dur, vel=1.0, seed=1, bright=0.5, ring=1.0):
    """Gut or wire string: a burst of noise going round a delay line that
    loses its top a little on every pass."""
    n = int(dur * SR)
    period = max(8, int(round(SR / f)))
    r = rng(seed)
    line = r.uniform(-1, 1, period)
    # A softer finger takes the edge off before the string ever rings.
    for _ in range(int(1 + (1 - bright * vel) * 6)):
        line = 0.5 * (line + np.roll(line, 1))
    line -= line.mean()
    line /= max(1e-6, np.max(np.abs(line)))
    # Pluck near the bridge: a comb notch gives the lute its nasal edge.
    line = line - 0.6 * np.roll(line, max(1, period // 7))
    loss = 0.5 ** (period / SR / (0.35 * ring * (220 / f) ** 0.35 + 0.08))
    out = np.empty(int(n * period * f / SR) + period * 3)
    pos = 0
    blend = 0.5 - 0.42 * bright
    while pos < len(out):
        m = min(period, len(out) - pos)
        out[pos:pos + m] = line[:m]
        line = loss * ((1 - blend) * line + blend * np.roll(line, 1))
        pos += m
    # The delay line is a whole number of samples; reading it back at the
    # right speed puts the note in tune.
    x = np.interp(np.arange(n) * (period * f / SR), np.arange(len(out)), out)
    body = peaks(x, [(180, 70, 0.5), (420, 120, 0.35), (900, 300, 0.2)])
    x = (x + body) * vel
    rel = min(n, int(0.06 * SR))
    x[-rel:] *= np.linspace(1, 0, rel)
    return stereo(x * 0.5)


def harmonics(f, n, amps, vib=0.0, rate=5.2, drift=0.0, seed=1, bend=0.0):
    r = rng(seed)
    t = ts(n)
    fr = np.full(n, f)
    if vib:
        fr = fr * (1 + vib * np.sin(TAU * (rate + r.uniform(-.4, .4)) * t + r.uniform(0, 6))
                   * np.clip(t * 2.2 - 0.35, 0, 1))
    if drift:
        fr = fr * (1 + drift * np.sin(TAU * r.uniform(0.15, 0.5) * t + r.uniform(0, 6)))
    if bend:
        fr = fr * (1 - bend * np.exp(-t * 22))
    ph = TAU * np.cumsum(fr) / SR + r.uniform(0, 6)
    x = np.zeros(n)
    for k, a in enumerate(amps, 1):
        if a > 1e-4 and f * k < SR * 0.42:
            x += a * np.sin(k * ph)
    return x


def bowed(f, dur, vel=1.0, seed=1, players=4, attack=0.09, dark=1.0):
    """A string section, or one player when players=1."""
    n = int(dur * SR)
    out = np.zeros((2, n))
    top = 4200 / dark
    amps = [1 / k * math.exp(-f * k / top) * (1 + 0.8 * math.exp(-((f * k - 520) / 260) ** 2))
            for k in range(1, 26)]
    for p in range(players):
        cents = (p - (players - 1) / 2) * 7 / max(1, players - 1) if players > 1 else 0
        x = harmonics(f * 2 ** (cents / 1200), n, amps, vib=0.0055, drift=0.0012, seed=seed * 31 + p)
        pan = (p / max(1, players - 1) - 0.5) * 1.1 if players > 1 else 0
        out += stereo(x, pan)
    bow = filt(noise(n, seed + 9), 1800, 6500) * 0.03
    out += stereo(bow)
    return out * adsr(n, attack, 0.3, 0.82, min(0.28, dur * 0.4)) * vel * 0.32 / math.sqrt(players)


def flute(f, dur, vel=1.0, seed=1):
    n = int(dur * SR)
    x = harmonics(f, n, [1, 0.42, 0.16, 0.05, 0.03], vib=0.006, rate=4.8, seed=seed, bend=0.012)
    breath = peaks(noise(n, seed + 3), [(f * 1.0, f * 0.25, 0.9), (f * 2, f * 0.5, 0.3), (3200, 1500, 0.08)])
    chiff = filt(noise(n, seed + 5), 900, 5000) * np.exp(-ts(n) * 45) * 0.35
    return stereo((x + breath * 0.5 + chiff) * adsr(n, 0.045, 0.2, 0.8, min(0.12, dur * 0.35)) * vel * 0.33)


def horn(f, dur, vel=1.0, seed=1, players=2):
    """Brass: the louder it blows the brighter it gets."""
    n = int(dur * SR)
    e = adsr(n, 0.07, 0.35, 0.7, min(0.2, dur * 0.35))
    out = np.zeros((2, n))
    for p in range(players):
        ph = TAU * np.cumsum(np.full(n, f * (1 + (p - 0.5) * 0.0022)) *
                             (1 - 0.02 * np.exp(-ts(n) * 30))) / SR + p
        x = np.zeros(n)
        for k in range(1, 15):
            if f * k > 9000:
                break
            x += np.sin(k * ph) / k ** 0.7 * (e * vel) ** (0.7 + 0.28 * k)
        out += stereo(x, (p - 0.5) * 0.5)
    return out * 0.3 / players


VOWELS = {'ah': [(700, 90, 1.0), (1150, 110, 0.55), (2700, 200, 0.18)],
          'oh': [(450, 80, 1.0), (800, 90, 0.5), (2600, 200, 0.10)],
          'oo': [(320, 70, 1.0), (700, 100, 0.25), (2400, 200, 0.05)],
          'eh': [(530, 80, 1.0), (1750, 130, 0.5), (2500, 200, 0.2)]}


def choir(f, dur, vel=1.0, seed=1, vowel='ah', voices=6, attack=0.22):
    n = int(dur * SR)
    amps = []
    for k in range(1, 40):
        fk = f * k
        a = 0.03 + sum(g * math.exp(-0.5 * ((fk - c) / (w * 1.6)) ** 2) for c, w, g in VOWELS[vowel])
        amps.append(a / k ** 0.55 if fk < 5200 else 0)
    out = np.zeros((2, n))
    r = rng(seed)
    for v in range(voices):
        x = harmonics(f * 2 ** (r.uniform(-13, 13) / 1200), n, amps, vib=0.008, rate=5.4,
                      drift=0.003, seed=seed * 17 + v)
        late = int(r.uniform(0, 0.03) * SR)
        out += stereo(np.roll(x, late), v / (voices - 1) * 1.6 - 0.8)
    air = peaks(noise(n, seed + 2), [(1500, 800, 0.25)])
    return (out / math.sqrt(voices) + stereo(air) * 0.12) * adsr(n, attack, 0.3, 0.9, min(0.4, dur * 0.4)) * vel * 0.3


def drone(f, dur, vel=1.0, seed=1):
    """A hurdy-gurdy's low strings: reedy, never quite still."""
    n = int(dur * SR)
    amps = [1 / k ** 0.8 * math.exp(-f * k / 2600) for k in range(1, 30)]
    x = harmonics(f, n, amps, drift=0.002, seed=seed) + 0.6 * harmonics(f * 1.5, n, amps, drift=0.002, seed=seed + 1)
    buzz = 1 + 0.12 * np.sin(TAU * 6.1 * ts(n))
    return stereo(x * buzz * adsr(n, 0.4, 0.1, 1, 0.5) * vel * 0.16)


BELL = [(0.5, 1.0, 1.0), (1.0, 0.8, 0.8), (1.19, 0.6, 0.55), (1.5, 0.35, 0.5), (2.0, 0.55, 0.4),
        (2.74, 0.25, 0.25), (3.0, 0.18, 0.2), (3.76, 0.15, 0.15), (4.07, 0.1, 0.12)]


def bell(f, dur, vel=1.0, seed=1, modes=BELL):
    n = int(dur * SR)
    t = ts(n)
    r = rng(seed)
    x = np.zeros(n)
    for ratio, a, life in modes:
        beat = 1 + 0.0012 * r.uniform(-1, 1)
        for b in (1, beat):
            x += a * 0.5 * np.sin(TAU * f * ratio * b * t) * np.exp(-t / (dur * 0.42 * life))
    x += filt(noise(n, seed), 1500, 8000) * np.exp(-t * 90) * 0.5
    x[-int(0.03 * SR):] *= np.linspace(1, 0, int(0.03 * SR))
    return stereo(x * vel * 0.3)


def small(x, amount=1.0, under=190):
    """Makes a low sound carry on a phone, whose speaker plays nothing
    under about 250 Hz: the overtones of the low part are added above it,
    and the ear hears the missing note under them."""
    low = filt(x, 28, under)
    top = np.max(np.abs(low)) + 1e-9
    h = low / top
    over = filt(np.tanh(h * 11), 270, 1300) * 0.8
    # And the skin or the ribs of the thing, which answer a deep blow.
    env = np.maximum(0, filt(np.abs(h), None, 26)) ** 1.3
    t = ts(x.shape[-1])
    body = env * (np.sin(TAU * 292 * t) + 0.6 * np.sin(TAU * 437 * t + 1) + 0.35 * np.sin(TAU * 671 * t + 2))
    return x - 0.55 * low + (over + body * 0.45) * top * amount


# -------------------------------------------------------------- percussion

def sweep(f0, f1, n, k=18):
    fr = f1 + (f0 - f1) * np.exp(-ts(n) * k)
    return np.sin(TAU * np.cumsum(fr) / SR)


def taiko(vel=1.0, seed=1, f=62):
    n = int(0.95 * SR)
    t = ts(n)
    x = sweep(f * 2.4, f, n, 26) * np.exp(-t * 5.5)
    x += sweep(f * 4.1, f * 1.6, n, 30) * np.exp(-t * 11) * 0.45
    x += filt(noise(n, seed), 90, 900) * np.exp(-t * 34) * 2.0
    x += filt(noise(n, seed + 1), 1500, 5000) * np.exp(-t * 130) * 0.7
    return stereo(np.tanh(x * 1.5 * vel) * 0.62)


def frame(vel=1.0, seed=1, edge=False):
    """A frame drum: the open stroke, or the finger on the rim."""
    n = int(0.42 * SR)
    t = ts(n)
    if edge:
        x = peaks(noise(n, seed), [(780, 160, 1.2), (1900, 420, 0.9), (4200, 1200, 0.4)]) * np.exp(-t * 42) * 2.2
    else:
        x = sweep(190, 92, n, 34) * np.exp(-t * 11) + filt(noise(n, seed), 160, 1500) * np.exp(-t * 48)
    return stereo(x * vel * 0.5)


def snare(vel=1.0, seed=1):
    n = int(0.3 * SR)
    t = ts(n)
    x = sweep(260, 180, n, 40) * np.exp(-t * 26) * 0.7
    x += filt(noise(n, seed), 1200, 8500) * np.exp(-t * 19) * 1.0
    return stereo(x * vel * 0.4)


def shaker(vel=1.0, seed=1):
    n = int(0.09 * SR)
    e = np.sin(np.linspace(0, math.pi, n)) ** 1.5
    return stereo(filt(noise(n, seed), 5200, 11500) * e * vel * 0.5, 0.25)


def cymbal(dur, vel=1.0, seed=1, swell=False):
    n = int(dur * SR)
    t = ts(n)
    x = filt(noise(n, seed), 3500, 12000)
    e = (t / dur) ** 2.6 if swell else np.exp(-t * 4.2 / dur)
    y = filt(noise(n, seed + 4), 3500, 12000)
    return np.stack([x, y]) * e * vel * 0.4


def steel(modes, dur, vel=1.0, seed=1, strike=1.0, chirp=0.0):
    """Struck metal. modes: [(Hz, amplitude, decay seconds)]."""
    n = int(dur * SR)
    t = ts(n)
    r = rng(seed)
    x = np.zeros(n)
    for f, a, life in modes:
        f = f * (1 + r.uniform(-0.012, 0.012))
        ph = TAU * f * (t + chirp * (1 - np.exp(-t * 60)) / 60)
        x += a * np.sin(ph + r.uniform(0, 6)) * np.exp(-t / life)
        x += a * 0.5 * np.sin(ph * 1.0031 + r.uniform(0, 6)) * np.exp(-t / life)
    x += filt(noise(n, seed + 1), 2500, 12000) * np.exp(-t * 170) * 2.4 * strike
    return x * vel


# ------------------------------------------------------------------- noise

def moving(dur, path, width, seed, shape):
    """Noise through a band that slides: `path` maps 0..1 to a centre in Hz.
    What a blade does to air."""
    n = int(dur * SR)
    u = np.linspace(0, 1, n)
    centre = np.log2(path(u))
    bands = np.arange(math.floor(centre.min() * 3) / 3 - 0.67, centre.max() + 0.67, 1 / 3)
    src = noise(n * 1, seed)
    x = np.zeros(n)
    for b in bands:
        f = 2 ** b
        w = np.exp(-0.5 * ((centre - b) / width) ** 2)
        x += filt(src, f / 1.18, f * 1.18, 3) * w
    return x * shape(u)


def voice(dur, pitch, formants, seed, rough=0.2, breath=0.25, shape=None, vib=0.0):
    """A throat: a buzzing source with jitter, shaped by the mouth.
    `pitch` maps 0..1 to Hz; `formants` is a list of band lists it moves
    through."""
    n = int(dur * SR)
    u = np.linspace(0, 1, n)
    r = rng(seed)
    wobble = filt(r.standard_normal(n), None, 45)
    wobble = wobble / max(1e-9, np.max(np.abs(wobble)))
    fr = pitch(u) * (1 + rough * 0.45 * wobble)
    if vib:
        fr = fr * (1 + vib * np.sin(TAU * 6 * ts(n)))
    ph = np.cumsum(fr) / SR % 1.0
    glottal = (1 - ph) ** 2.2 - 0.31
    # A subharmonic is the difference between a shout and a snarl.
    sub = np.cumsum(fr / 2) / SR % 1.0
    glottal = glottal * (1 - rough * 0.6 * (sub > 0.5))
    src = glottal + filt(r.standard_normal(n), 400, 6000) * breath
    x = np.zeros(n)
    k = len(formants)
    for i, bands in enumerate(formants):
        w = np.clip(1 - np.abs(u * (k - 1) - i), 0, 1) if k > 1 else 1.0
        x += peaks(src, bands) * w
    e = shape(u) if shape else np.minimum(1, u * 18) * (1 - u) ** 1.3
    return np.tanh(x * e * 2.4)


# -------------------------------------------------------------------- room

def room(decay, seed=7, dark=4200, pre=0.018):
    n = int(decay * 1.25 * SR)
    t = ts(n)
    out = []
    for ch in range(2):
        r = rng(seed + ch)
        bright = filt(r.standard_normal(n), 180, dark) * np.exp(-t * 6.9 / (decay * 0.55))
        low = filt(r.standard_normal(n), 120, dark * 0.35) * np.exp(-t * 6.9 / decay)
        x = bright + low * 1.1
        for _ in range(7):  # the first walls
            at = int(r.uniform(0.006, 0.05) * SR)
            x[at] += r.uniform(-9, 9)
        x = np.concatenate([np.zeros(int(pre * SR)), x])
        out.append(x / math.sqrt(np.sum(x ** 2)))
    return np.stack(out)


def reverb(x, ir, loop=False):
    """Wet signal only. With loop=True the tail wraps to the start, so a
    looping track has no seam."""
    n = x.shape[-1]
    if loop:
        k = np.zeros((2, n))
        m = min(n, ir.shape[-1])
        k[:, :m] = ir[:, :m]
        return np.fft.irfft(np.fft.rfft(x) * np.fft.rfft(k), n)
    total = n + ir.shape[-1]
    return np.fft.irfft(np.fft.rfft(x, total) * np.fft.rfft(ir, total), total)


def layer(*parts):
    """Sum of (audio, start seconds, gain[, pan]) with different lengths."""
    n = max(int(p[1] * SR) + p[0].shape[-1] for p in parts)
    out = np.zeros((2, n))
    for p in parts:
        at = int(p[1] * SR)
        s = stereo(p[0], p[3] if len(p) > 3 else 0)
        out[:, at:at + s.shape[-1]] += s * p[2]
    return out
