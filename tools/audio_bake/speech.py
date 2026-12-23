"""Voices (see voices.py) made into something else: a whisper, a loudspeaker, a radio, a crowd whose
words cannot be made out."""
import numpy as np
from scipy import signal
from scipy.linalg import solve_toeplitz

import dsp
from dsp import SR, db, n_of

W = 16000


def _rate(x, a, b):
    g = np.gcd(a, b)
    return signal.resample_poly(x, b // g, a // g)


def whisper(x, gen, order=20, shift=1.05, even=.55, floor=-46):
    """The voice taken out of speech: its vocal-tract filter, frame by frame, driven by turbulent air.
    shift > 1 moves the formants up a little, as they do when the folds stay open; even (0…1) brings
    vowels and sibilants to the same strength, which is what a whisper does."""
    v = _rate(x, SR, W)
    v = signal.lfilter([1, -.9], [1], np.concatenate([v, np.zeros(W // 10)]))
    n, h = 400, 100
    win = np.hanning(n)
    noise = gen.standard_normal(len(v) + 2 * n)
    out = np.zeros(len(v) + n)
    starts = range(0, len(v) - n, h)
    level = np.array([np.sqrt(np.mean((v[i:i + n] * win) ** 2)) for i in starts])
    top = np.percentile(level, 95)
    lag = np.exp(-.5 * (2 * np.pi * 50 / W * np.arange(order + 1)) ** 2)    # widen the formants a little
    for k, i in enumerate(starts):
        if level[k] < top * db(floor):
            continue
        f = v[i:i + n] * win
        r = np.correlate(f, f, "full")[n - 1:n + order] * lag
        r[0] *= 1.001
        a = np.concatenate([[1], -solve_toeplitz(r[:-1], r[1:])])
        if shift != 1:
            p = np.roots(a)
            w = np.angle(p)
            warp = w * np.where(np.abs(w) < 2.2, shift, 1 + (shift - 1) * np.clip((np.pi - np.abs(w)) / (np.pi - 2.2), 0, 1))
            p = np.minimum(np.abs(p), .975) * np.exp(1j * warp)
            a = np.real(np.poly(p))
        s = signal.lfilter([1], a, noise[i:i + n + 200])[200:]
        g = level[k] ** (1 - even) * top ** even * min(1, level[k] / (top * .12))
        out[i:i + n] += s / (np.sqrt(np.mean(s ** 2)) + 1e-12) * g * win
    y = signal.lfilter([1], [1, -.45], out[:len(x) * W // SR + 1])
    y = _rate(y, W, SR)[:len(x)]
    y = dsp.hp(y, 230, 1)
    # the band above the synthesis: breath noise following the sibilants
    e = dsp.follower(dsp.hp(y, 3500), .004, .03)
    air = dsp.lp(dsp.hp(dsp.white(len(y) / SR + .01, gen)[:len(y)], 7600, 3), 15000, 1)
    return dsp.shelf(y, 650, -4, high=False) + air / dsp.rms(air) * e * .18


def speaker(x, low=330, high=3900, drive=2.0, horn=((620, 5, 4), (1150, 7, 3), (2300, 6, 2.5), (3300, 5, 3))):
    """A cheap cone or horn: narrow, ringing at a few frequencies, driven too hard."""
    y = dsp.bp(x, low, high, 3)
    for f, g, q in horn:
        y = dsp.peak(y, f, g, q)
    y = y / (np.abs(y).max() + 1e-9)
    y = np.tanh(y * drive + .12) - np.tanh(.12)
    return dsp.bp(y, low * .8, high * 1.15, 2)


def static(sec, gen, density=1.0):
    """Between stations: hiss with crackle, breathing with the automatic gain."""
    h = dsp.bp(dsp.white(sec, gen), 350, 5200, 2) * (.55 + .45 * dsp.slow(sec, gen, 3.0, 0, 1))
    pops = dsp.mono(dsp.grains(sec, gen, 70 * density, lambda g: g.standard_normal(int(g.integers(12, 90))) * .5))
    pops = dsp.bp(pops, 500, 5200, 2)
    return h * .5 / (dsp.rms(h) + 1e-9) * .2 + pops / (np.abs(pops).max() + 1e-9) * .3


def heterodyne(sec, gen, f0=900, f1=1500):
    """The whistle of a carrier next door, drifting past."""
    f = np.interp(np.linspace(0, 1, n_of(sec)), np.linspace(0, 1, 6), gen.uniform(f0, f1, 6))
    return dsp.osc(f) * dsp.slow(sec, gen, 1.5, 0, 1) ** 2


def blur(x, gen, sec, grain=.11, density=3.2, back=.45, cents=60):
    """Speech in pieces out of order, some of them backwards: a voice, never a word."""
    n = n_of(sec)
    m = n_of(grain)
    act = dsp.follower(x, .005, .05)
    good = np.nonzero(act > act.max() * .12)[0]
    good = good[(good > m) & (good < len(x) - 2 * m)]
    out = np.zeros(n + 3 * m)
    step = m / density
    t = 0.0
    while t < n:
        q = int(m * gen.uniform(.7, 1.5))
        i = int(gen.choice(good)) - q // 2
        g = x[max(0, i):max(0, i) + q]
        if len(g) < q:
            g = np.pad(g, (0, q - len(g)))
        if gen.random() < back:
            g = g[::-1]
        g = dsp.resample(g, 2 ** (gen.normal(0, cents) / 1200))
        g = g * np.hanning(len(g))
        j = int(t)
        k = min(len(g), len(out) - j)
        out[j:j + k] += g[:k] * gen.uniform(.6, 1)
        t += step * gen.uniform(.6, 1.4)
    return out[:n]


def syllables(x, min_len=.07, thr=.18):
    """The loud parts of an utterance, each with its own edges."""
    e = dsp.follower(x, .006, .04)
    on = e > e.max() * thr
    d = np.diff(np.concatenate([[0], on.astype(int), [0]]))
    out = []
    for a, b in zip(np.nonzero(d > 0)[0], np.nonzero(d < 0)[0]):
        if b - a > n_of(min_len):
            out.append(dsp.fade(x[max(0, a - n_of(.012)):b + n_of(.03)], .01, .03))
    return out
