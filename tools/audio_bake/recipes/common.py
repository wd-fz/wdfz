"""Building blocks shared by the recipes: cuts of recordings at a known loudness, and the few
modelled parts (thuds, sheet metal, cloth) that go under them."""
import functools

import numpy as np

import dsp
import space
from dsp import db, n_of
from material import clip, level, pick


def seg(cid, a, b, low=45, high=None, clean=8, g=0.0, fi=.003, fo=.03):
    """A cut of a recording with its loudest 100 ms at g dB (relative to the other parts)."""
    x = dsp.fade(clip(cid, a, b, low, high, clean), fi, min(fo, (b - a) * .5))
    return level(x) * db(g)


def strokes(cid, clean=8, gap=.16, length=.42, low=120, thr=9):
    s = dsp.split(clip(cid, low=low, clean=clean), length=length, thr_db=thr, rel_db=22, gap=gap)
    return [level(x) for x in s if len(x) > n_of(.07)]


def warp(x, gen, r=.03):
    return dsp.resample(x, 1 + gen.uniform(-r, r))


def low_thud(gen, f=92, sec=.22, g=1.0):
    return dsp.modal([(f, 1, .11), (f * 1.52, .6, .08), (f * 2.31, .35, .05), (f * 3.7, .2, .03)], sec, gen, .0012, .05) * .1 * g


def cloth(sec, gen, g=0.0, take=0):
    """Sleeves and jacket, from a jacket being put on."""
    src = clip(396429, .95, 1.32, 160, 11000, 6)
    alt = clip(396429, .36, .80, 160, 11000, 6)
    x = dsp.texture(np.concatenate([src, alt]), sec, .16, gen, 2.6, pitch_cents=120)
    e = dsp.env([(0, 0), (sec * gen.uniform(.2, .4), 1), (sec * .75, .5), (sec, 0)], sec, "cos")
    return level(dsp.shape(dsp.lp(x, 6500), e)) * db(g)


def sheet_metal(gen, sec=.5, f=118):
    """A thin steel door flexing."""
    m = [(f * k * gen.uniform(.97, 1.03), a, t) for k, a, t in ((1, 1, .30), (1.62, .8, .26), (2.4, .7, .22), (3.33, .55, .2), (4.71, .4, .16), (6.4, .3, .12), (9.1, .2, .08), (12.7, .12, .05))]
    return dsp.modal(m, sec, gen, .0015) * .1


def sub_hit(f0, f1, sec, g=1.0, attack=.004):
    """A pressure wave more felt than heard."""
    return dsp.osc(dsp.env([(0, f0), (sec * .35, (f0 + f1) / 2), (sec, f1)], sec, "exp")) * dsp.env([(0, 0), (attack, 1), (sec, 0)], sec, "cos") ** 1.5 * .25 * g


@functools.lru_cache(48)
def _split_ir(room, dist, el, blocked, early):
    h = space.ir_out(dist, 0.0, blocked=blocked) if room == "out" else space.ir(room, dist, 0.0, el, blocked=blocked)
    t = np.arange(len(h)) / dsp.SR - dist / space.C
    w = np.clip((t - early) / .02 + .5, 0, 1)[:, None]
    late = h * np.sin(np.pi / 2 * w)
    front = (h * np.cos(np.pi / 2 * w)).mean(1)
    n = n_of(dist / space.C + early + .02)
    skip = max(0, n_of(dist / space.C) - 64)
    return front[skip:n], late[skip:]


def far(x, room="hall", dist=16.0, el=0.0, blocked=0.0, early=.05, wet=1.0):
    """What reaches the listener from far away in a real place: (mono, stereo). The first is the direct
    sound with its first reflections and is played from where the source stands; the second is the
    building answering, from everywhere. `blocked` puts walls or a floor in between."""
    from scipy import signal
    a, b = _split_ir(room, dist, el, blocked, early)
    d = signal.fftconvolve(x, a)
    t = np.stack([signal.fftconvolve(x, b[:, c]) for c in range(2)], 1) * wet
    return d, t


def join(sec, parts, tail_sec=None):
    """Several far() results at their times: [((mono, stereo), at, gain)] → (mono, stereo)."""
    d = dsp.mix(sec, [(p[0], at, g) for p, at, g in parts])
    n = tail_sec or max(at + len(p[1]) / dsp.SR for p, at, g in parts)
    t = np.zeros((n_of(n), 2))
    for p, at, g in parts:
        i = n_of(at)
        m = min(len(p[1]), len(t) - i)
        t[i:i + m] += p[1][:m] * g
    return d, t


def buzz(sec, gen, f=100.0, bright=1.0):
    """A ballast: the 100 Hz family of a choke working against its core, never quite steady."""
    out = np.zeros(n_of(sec))
    ph = gen.uniform(0, 6.28)
    wob = dsp.slow(sec, gen, 9, .9, 1.1)
    for k in range(1, 38):
        a = (.9 if k % 2 == 0 else .55) / k ** (1.25 - .35 * bright) * (1.9 if k in (6, 7, 12, 13, 21) else 1)
        out += np.sin(k * (dsp.TAU * f * np.arange(len(out)) / dsp.SR + ph) + k * k * .7) * a
    clip_ = np.tanh(out * .8)
    return dsp.hp(clip_, 90) * wob * .1


def sparks(gen, times, g=1.0, sec=None):
    """Arcs from a welding recording, one click each."""
    s = [level(dsp.fade(clip(396240, a, a + .05, 700), .0005, .02)) for a in (.745, 1.043, 1.532, 1.612, 1.795, 2.862, 3.066)]
    parts = [(dsp.resample(pick(s, int(gen.integers(0, 7))), gen.uniform(.85, 1.35)), t, g * gen.uniform(.45, 1)) for t in times]
    return dsp.mix(sec or max(times) + .08, parts)


class Scene:
    """Sounds around the listener's head in one place, for the recipes that are a whole moment rather
    than one object. Every gain is the level at the ear, whatever the distance: a far sound is not
    quieter by itself, only more of it is the room."""

    def __init__(self, sec, room="hall", wet=1.0, over=0.0):
        self.sec, self.room, self.wet = sec, room, wet
        self.out = np.zeros((n_of(sec + over + 4), 2))

    def _put(self, y, at, g):
        i = max(0, n_of(at) if at > 0 else 0)
        m = min(len(y), len(self.out) - i)
        if m > 0:
            self.out[i:i + m] += y[:m] * g

    def at(self, x, t, az=0.0, dist=2.0, el=0.0, g=1.0, blocked=0.0, wet=None):
        """Standing somewhere in the place, heard with its reflections."""
        w = self.wet if wet is None else wet
        x = dsp.mono(x)
        if blocked:
            y = space.put(x, self.room, dist, float(round(az / 10) * 10), float(el), w, blocked=blocked)
            self._put(y[max(0, n_of(dist / space.C) - 32):], t, g * dist)
            return
        self._put(space.head(x, az, el), t, g)
        if w:
            self._put(space.around(x, self.room, dist, az, el), t, g * dist * w)

    def ear(self, x, t, az=150.0, dist=.12, el=0.0, g=1.0, wet=.35):
        """At the skin: almost only the near ear, and hardly any room."""
        self._put(space.near(x, az, dist, el), t, g)
        if wet:
            self._put(space.wash(x, self.room), t, g * wet * .25)

    def path(self, x, t, az, dist, el=0.0, g=1.0, wet=.5):
        """Moving past: az, el, dist as breakpoints [(seconds, value), …]; louder as it comes close."""
        self._put(space.head_move(x, az, el, dist), t, g)
        if wet:
            self._put(space.wash(x, self.room), t, g * wet * .3)

    def add(self, x, t=0.0, g=1.0, p=0.0):
        """Already stereo, or inside the head."""
        self._put(x if x.ndim == 2 else dsp.pan(x, p), t, g)

    def done(self, fade=.25):
        y = self.out[:n_of(self.sec)]
        return dsp.fade(y, 0, fade)


def ring(partials, sec, gen, beat=.0025, strike=.0006):
    """A bell or a bar: every mode is a pair a hair apart, so the sound breathes while it dies."""
    out = np.zeros(n_of(sec))
    for f, a, t in partials:
        d = f * beat * gen.uniform(.5, 1.5)
        out += dsp.modal([(f - d / 2, a * .56, t), (f + d / 2, a * .44, t * gen.uniform(.85, 1.1))], sec, None, strike)
    return out


def made(key, take=0, g=0.0):
    """Another recipe's sound as a part of this one: only what comes from the source."""
    import registry
    x = registry.SFX[key]["fn"](dsp.rng("part", key, take), take)
    return level(dsp.mono(x[0] if isinstance(x, tuple) else x)) * db(g)
