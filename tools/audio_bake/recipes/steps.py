"""Footsteps. Single steps are cut from close, dry recordings of sneakers and matched in level and
length; the place comes from the baked tail, so the corridor answers every stride."""
import functools

import numpy as np

import dsp
from material import level, pick, stack, steps
from registry import sfx

TAKES = 8
VARY = (.035, .10)


def cloth(gen, k=1.0):
    """School uniform moving with the stride."""
    x = dsp.pink(.24, gen, .6)
    e = dsp.env([(0, 0), (.05, .6), (.11, 1), (.24, 0)], curve="cos")
    return dsp.bp(dsp.shape(x, e), 900, 7000) * .035 * k


def _like(x):
    """What an ear tells steps apart by: how hard they start, how bright they are, how much is scuff."""
    e = dsp.follower(x, .001, .012)
    f = np.abs(np.fft.rfft(x, 16384))
    hz = np.fft.rfftfreq(16384, 1 / dsp.SR)
    k = int(np.argmax(e))
    return np.array([np.log2((f * hz).sum() / f.sum()), np.log10(e.max() / (dsp.rms(x[min(k + dsp.n_of(.05), len(x) - 99):]) + 1e-9)), k / dsp.SR * 8])


@functools.lru_cache(None)
def _walk(cid, length, clean, thr):
    s = [x for x in steps(cid, length=length, clean=clean, thr_db=thr, rel_db=24, gap=.2) if len(x) > dsp.n_of(.18)]
    # one pair of shoes on one floor: the takes nearest to the usual step, not the hardest ones
    q = np.array([_like(x) for x in s])
    d = np.abs((q - np.median(q, 0)) / (np.std(q, 0) + 1e-9)).sum(1)
    return [s[i] for i in np.argsort(d)]


def one(cid, take, gen, length=.44, low=45, high=15000, clean=3, thr=10):
    s = _walk(cid, length, clean, thr)
    x = pick(s[:max(TAKES + 2, len(s) * 2 // 3)], take)
    return dsp.fade(level(dsp.lp(dsp.hp(x, low), high)), .002, .10)


@sfx("step.tile", "step", TAKES, vary=VARY, tails=("hall", "room"), tail_takes=2)
def tile(gen, take):
    """Sneaker on terrazzo: heel, the flat of the sole, and a little grit under it."""
    x = one(50725, take, gen)
    heel = dsp.modal([(420, .7, .04), (168, .9, .05), (1850, .3, .012)], .12, gen, spread=.06)
    return stack(x, heel * .018, cloth(gen, .5))


@sfx("step.stair", "step", TAKES, vary=VARY, tails=("stair",), tail_takes=2)
def stair(gen, take):
    """Concrete tread with a metal nosing, the stair well around it."""
    x = one(365544, take, gen, low=60)
    nose = dsp.modal([(2350, .6, .05), (3870, .4, .035), (5200, .2, .02), (760, .4, .03)], .16, gen, spread=.05)
    return stack(x, nose * .016 * gen.uniform(.2, 1), cloth(gen, .5))


@sfx("step.garage", "step", TAKES, vary=VARY, tails=("garage",), tail_takes=2)
def garage(gen, take):
    """Rough concrete with sand on it, and a hall of pillars behind."""
    return stack(one(321543, take, gen, clean=5), cloth(gen, .4))


@sfx("step.road", "step", TAKES, vary=VARY, tails=("out",), tail_takes=1)
def road(gen, take):
    """Cement path outdoors: dull and dry."""
    return stack(dsp.shelf(one(219673, take, gen, clean=5), 6000, -2), cloth(gen, .6))


@sfx("step.roof", "step", TAKES, vary=VARY, tails=("out",), tail_takes=1)
def roof(gen, take):
    """Gravel over roofing felt."""
    x = one(398778, take, gen, .5, low=70)
    body = dsp.modal([(92, 1, .07), (141, .6, .05)], .2, gen, spread=.08)
    return stack(x, body * .03, cloth(gen, .5))


@sfx("step.grass", "step", TAKES, vary=VARY)
def grass(gen, take):
    return stack(one(395562, take, gen, .46, low=60, clean=4), cloth(gen, .8))


@sfx("step.track", "step", TAKES, vary=VARY)
def track(gen, take):
    """Rubber track: a soft low bounce and a scuff."""
    x = dsp.lp(one(272549, take, gen, low=60), 4800)
    body = dsp.modal([(74, 1, .08), (118, .7, .06), (196, .3, .04)], .22, gen, spread=.06)
    return stack(x, body * .05, cloth(gen, .6))


@sfx("step.court", "step", TAKES, vary=VARY, tails=("out",), tail_takes=1)
def court(gen, take):
    """Hard painted court: a clean slap."""
    x = one(272549, take + 8, gen, low=60)
    return stack(x, dsp.modal([(310, .8, .05), (540, .5, .035)], .16, gen, spread=.05) * .02, cloth(gen, .5))


@sfx("step.squeak", "step", 5, vary=(.06, .15), level=-3)
def squeak(gen, take):
    s = steps(71224, length=.30, clean=16, thr_db=8, rel_db=16, gap=.12)
    s = [x for x in s if len(x) > dsp.n_of(.09)] or s
    s.sort(key=lambda x: -np.abs(dsp.bp(x, 1500, 7000)).mean())
    return dsp.fade(dsp.hp(pick(s, take), 700), .004, .05)


@sfx("step.wet", "step", 6, vary=(.06, .15), level=1)
def wet(gen, take):
    """The splash laid over a step in the rain."""
    x = dsp.hp(one([404472, 249930][take % 2], take // 2 + take, gen, .5, clean=10, thr=8), 160)
    drops = dsp.mono(dsp.grains(.42, gen, [0, 60, 18, 0], lambda g: dsp.bubble(g, g.uniform(1400, 5200)) * g.uniform(.1, .5)))
    return stack(x, drops * .02)


@sfx("step.void", "step", TAKES, vary=VARY, level=1, tails=("void",), tail_takes=2)
def void(gen, take):
    """A hard shell with nothing under it."""
    x = one(50725, take + 3, gen, .34, low=120)
    shell = dsp.modal([(196, 1, .16), (331, .7, .13), (523, .5, .10), (871, .35, .07), (1410, .2, .05)], .42, gen, spread=.04)
    return stack(x * .75, shell * .06)
