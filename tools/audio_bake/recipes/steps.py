"""Footsteps. Single steps are cut from close, dry recordings of sneakers and matched in level and
length; the place comes from the baked tail, so the corridor answers every stride."""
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


def one(cid, take, gen, length=.34, low=45, high=15000, clean=10, skip=0, thr=11):
    s = steps(cid, length=length, clean=clean, thr_db=thr, rel_db=24, gap=.16)
    s = [x for x in s if len(x) > dsp.n_of(.12)][skip:]
    # keep the clearest ones: strong attack against its own tail
    s.sort(key=lambda x: -(dsp.loudest(x) - dsp.loudest(x[len(x) // 2:])))
    x = pick(s[:max(TAKES + 4, len(s) // 2)], take)
    return level(dsp.lp(dsp.hp(x, low), high))


@sfx("step.tile", "step", TAKES, vary=VARY, tails=("hall",), tail_takes=2)
def tile(gen, take):
    """Sneaker on terrazzo: a hard heel tick, the flat slap, a little grit."""
    x = one(170501, take, gen, .30)
    heel = dsp.modal([(1850, .5, .018), (2900, .35, .012), (420, .7, .04), (168, .9, .05)], .12, gen, spread=.06)
    grit = dsp.bp(dsp.white(.11, gen), 2500, 9000) * dsp.env([(0, 0), (.02, .7), (.11, .0)], curve="cos") * .05
    return stack(x, heel * .035, grit * .5, cloth(gen, .5))


@sfx("step.stair", "step", TAKES, vary=VARY, tails=("stair",), tail_takes=2)
def stair(gen, take):
    """Concrete tread with a metal nosing: shorter, with the stair well around it."""
    x = one(273113, take, gen, .26, low=70)
    nose = dsp.modal([(2350, .6, .05), (3870, .4, .035), (5200, .2, .02), (760, .4, .03)], .16, gen, spread=.05)
    return stack(x, nose * .03 * gen.uniform(.4, 1), cloth(gen, .5))


@sfx("step.garage", "step", TAKES, vary=VARY, tails=("garage",), tail_takes=2)
def garage(gen, take):
    """Rough concrete: more scrape, and a hall of pillars behind it."""
    x = one(273115, take, gen, .32)
    grit = dsp.bp(dsp.white(.16, gen), 1400, 8000) * dsp.env([(0, 0), (.03, 1), (.16, 0)], curve="cos") * .05
    return stack(x, grit, cloth(gen, .4))


@sfx("step.road", "step", TAKES, vary=VARY, tails=("out",), tail_takes=1)
def road(gen, take):
    """Cement path outdoors: dull, dry, a few grains of sand."""
    x = dsp.shelf(one(273115, take + 9, gen, .28), 5000, -3)
    sand = dsp.bp(dsp.white(.14, gen), 3000, 11000) * dsp.env([(0, 0), (.02, 1), (.14, 0)], curve="cos") * .045
    return stack(x, sand, cloth(gen, .6))


@sfx("step.roof", "step", TAKES, vary=VARY, tails=("out",), tail_takes=1)
def roof(gen, take):
    """Gravel over roofing felt."""
    x = one(394859, take, gen, .36, low=90, clean=14)
    body = dsp.modal([(92, 1, .07), (141, .6, .05)], .2, gen, spread=.08)
    return stack(x, body * .05, cloth(gen, .5))


@sfx("step.grass", "step", TAKES, vary=VARY)
def grass(gen, take):
    x = one(426315, take, gen, .38, low=60, clean=8)
    return stack(x, cloth(gen, .8))


@sfx("step.track", "step", TAKES, vary=VARY)
def track(gen, take):
    """Rubber track: a soft low bounce and a scuff."""
    x = dsp.lp(one(272554, take, gen, .30, low=60), 5200)
    body = dsp.modal([(74, 1, .08), (118, .7, .06), (196, .3, .04)], .22, gen, spread=.06)
    scuff = dsp.bp(dsp.pink(.16, gen, .3), 700, 4200) * dsp.env([(0, 0), (.03, 1), (.16, 0)], curve="cos") * .05
    return stack(x * .8, body * .07, scuff, cloth(gen, .6))


@sfx("step.court", "step", TAKES, vary=VARY, tails=("out",), tail_takes=1)
def court(gen, take):
    """Hard painted court: a clean slap with a short ring."""
    x = one(272554, take + 14, gen, .28, low=60)
    return stack(x, dsp.modal([(310, .8, .05), (540, .5, .035), (1240, .2, .02)], .16, gen, spread=.05) * .04, cloth(gen, .5))


@sfx("step.squeak", "step", 5, vary=(.06, .15), level=-3)
def squeak(gen, take):
    s = steps(71224, length=.30, clean=16, thr_db=8, rel_db=16, gap=.12)
    s = [x for x in s if len(x) > dsp.n_of(.09)] or s
    s.sort(key=lambda x: -np.abs(dsp.bp(x, 1500, 7000)).mean())
    return dsp.fade(dsp.hp(pick(s, take), 700), .004, .05)


@sfx("step.wet", "step", 6, vary=(.06, .15), level=1)
def wet(gen, take):
    """The splash laid over a step in the rain."""
    s = steps(249930, length=.42, clean=12, thr_db=8, rel_db=20, gap=.14)
    s = [x for x in s if len(x) > dsp.n_of(.12)]
    x = level(dsp.hp(pick(s, take), 180))
    drops = dsp.mono(dsp.grains(.42, gen, [0, 60, 18, 0], lambda g: dsp.bubble(g, g.uniform(1400, 5200)) * g.uniform(.1, .5)))
    return stack(x, drops * .035)


@sfx("step.void", "step", TAKES, vary=VARY, level=1, tails=("void",), tail_takes=2)
def void(gen, take):
    """A hard shell with nothing under it."""
    x = one(170501, take + 3, gen, .24, low=120)
    shell = dsp.modal([(196, 1, .16), (331, .7, .13), (523, .5, .10), (871, .35, .07), (1410, .2, .05)], .42, gen, spread=.04)
    return stack(x * .75, shell * .06)
