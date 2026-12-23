"""The interface and the two instruments. Nothing here comes from a synthesiser menu: chalk, paper,
rubber stamps, small steel. A schoolbag's worth of things, close to the listener and dry."""
import numpy as np

import dsp
import space
from dsp import db, n_of
from material import clip, level
from recipes.common import cloth, low_thud, ring, seg, warp
from recipes.event import tower
from registry import sfx


def bar(gen, f, sec=1.4, g=0.0, bright=1.0):
    """A small steel bar: the free-bar partials, each a pair a hair apart."""
    m = [(f, 1, sec * .8), (f * 2.756, .34 * bright, sec * .42), (f * 5.404, .16 * bright, sec * .2), (f * 8.93, .06 * bright, sec * .1)]
    return level(ring(m, sec, gen, .0016, .0005)) * db(g)


def glass(gen, f, sec=2.2, g=0.0):
    m = [(f, 1, sec * .9), (f * 2.32, .5, sec * .6), (f * 4.25, .28, sec * .35), (f * 6.63, .14, sec * .2)]
    return level(ring(m, sec, gen, .004, .012)) * db(g)


def small_room(x, g=-19, room="room"):
    y = dsp.stereo(x)
    w = space.wash(x, room)
    out = np.zeros((max(len(y), len(w)), 2))
    out[:len(y)] += y
    out[:len(w)] += w * db(g + 8)
    return out


def chalk_tap(gen, take=0, g=0.0):
    return seg(231453, [.0, .275, .56][take % 3], [.05, .32, .61][take % 3], 500, None, 6, g, .0005, .02)


@sfx("ui.click", "ui", 3, level=-4, vary=(.03, .08))
def click(gen, take):
    """A small switch."""
    a = [(128178, 1.225, 1.262), (128178, 3.852, 3.89), (267908, .056, .092)][take]
    return dsp.mix(.09, [(seg(*a, 350, None, 6, 0, .0005, .015), 0, 1), (low_thud(gen, 240, .04), 0, .25)])


@sfx("ui.blink", "ui", 3, level=-2, vary=(.04, .1))
def blink(gen, take):
    """The eyes shut and the world with them: a breath of air, drawn in."""
    air = dsp.sweep_filter(dsp.pink(.34, gen, .5), "band", dsp.env([(0, 300), (.17, 1500), (.34, 260)], .34, "exp"), 1.1)
    air = level(dsp.shape(air, dsp.env([(0, 0), (.16, 1), (.19, .5), (.34, 0)], .34, "cos")))
    return dsp.mix(.36, [(air, 0, 1), (low_thud(gen, 82, .16), .16, .8)])


@sfx("ui.pickup", "ui", 3, level=2, vary=(.03, .08))
def pickup(gen, take):
    """Into the bag: cloth, the thing itself, and two small notes that say it is kept."""
    x = dsp.mix(.95, [(cloth(.42, gen, -3), 0, 1), (seg(264653, .13, .30, 80, 8000, 6, -3), .17, 1), (low_thud(gen, 130, .14), .18, .4),
                      (bar(gen, 1568, .5, -13, .5), .26, 1), (bar(gen, 2093, .6, -14, .5), .335, 1)])
    return small_room(x, -22)


@sfx("ui.achieve.normal", "ui", 3, level=-2, vary=(.01, .05))
def achieve_normal(gen, take):
    """A tick in the margin."""
    x = dsp.mix(1.3, [(chalk_tap(gen, take, -5), 0, 1), (bar(gen, 1568, 1.2), .012, 1)])
    return small_room(x, -18)


@sfx("ui.achieve.elite", "ui", 3, level=0, vary=(.01, .05))
def achieve_elite(gen, take):
    x = dsp.mix(1.7, [(chalk_tap(gen, take, -6), 0, 1), (bar(gen, 987.8, 1.1, -2), .01, 1), (bar(gen, 1318.5, 1.5), .15, 1)])
    return small_room(x, -17)


@sfx("ui.achieve.epic", "ui", 3, level=2, vary=(.005, .04))
def achieve_epic(gen, take):
    """A chord of glasses that do not quite agree, with a bell a long way under it."""
    parts = [(glass(gen, f * r, 2.6, g), t, 1) for f, r, t, g in ((784, 1.0, 0, 0), (991, 1.003, .09, -1), (1176, .997, .20, -1), (1568, 1.004, .34, -8))]
    x = dsp.mix(3.0, parts + [(level(tower(gen, take, 196, 2.8, .3)), .0, .3)])
    return small_room(x, -13, "hall")[:n_of(3.4)]


@sfx("ui.achieve.hidden", "ui", 3, level=0, vary=(.005, .04))
def achieve_hidden(gen, take):
    """A bell going backwards: it grows out of nothing, and stops where it should have begun."""
    x = level(tower(gen, take, 196, 2.6, .5))[:n_of(1.15)][::-1].copy()
    x = dsp.shape(x, np.linspace(0, 1, len(x)) ** 1.8)
    y = small_room(dsp.fade(x, .02, .003), -40)[:n_of(1.153)]
    out = np.zeros((n_of(1.9), 2))
    out[:len(y)] = y
    t = space.wash(low_thud(gen, 98, .3), "hall", .7) * .8
    i = n_of(1.15)
    out[i:i + len(t)] += t[:len(out) - i]
    return out


def stamp(gen, g=0.0):
    """A rubber stamp on a pad of paper on a desk."""
    return dsp.mix(.5, [(seg(320456, .055, .22, 45, 3000, 6), 0, .9), (low_thud(gen, 104, .2), 0, 1.2), (seg(426224, .30, .36, 500, None, 6, -10), .0, 1), (seg(426224, 2.35, 2.42, 500, None, 6, -13), .10, 1)]) * db(g)


@sfx("ui.grade.low", "ui", 3, level=2, vary=(.02, .05))
def grade_low(gen, take):
    """The paper is put face down."""
    x = dsp.mix(.75, [(seg(426224, [.2, 2.3, 4.1][take], [.5, 2.6, 4.4][take], 200, None, 6, -8), 0, 1), (low_thud(gen, 78, .4) * 1.6, .16, 1), (seg(320456, .055, .3, 40, 900, 6, -3), .16, 1)])
    return small_room(x, -22)


@sfx("ui.grade.mid", "ui", 3, level=-2, vary=(.02, .05))
def grade_mid(gen, take):
    """A sheet turned, a mark written."""
    pen = level(dsp.pv(clip(428338, .17, .50, 260, None, 4), 1.1, 1024))
    x = dsp.mix(1.05, [(seg(426224, [2.3, 4.1, 5.0][take], [2.75, 4.55, 5.42][take], 200, None, 6, -2), 0, 1), (dsp.fade(pen, .01, .04)[:n_of(.36)], .50, .9), (low_thud(gen, 210, .08), .84, .35)])
    return small_room(x, -21)


@sfx("ui.grade.high", "ui", 3, level=4, vary=(.02, .05))
def grade_high(gen, take):
    return small_room(dsp.mix(.7, [(stamp(gen), .02, 1)]), -18)


@sfx("ui.grade.top", "ui", 2, level=4, vary=(.01, .04))
def grade_top(gen, take):
    """The stamp, and a long clear note over it."""
    x = dsp.mix(2.8, [(stamp(gen), .02, 1), (bar(gen, 1318.5, 2.4, -5), .10, 1), (bar(gen, 1975.5, 2.0, -9), .16, 1)])
    return small_room(x, -15, "hall")[:n_of(3.0)]


@sfx("ui.alarm", "ui", 3, level=6, vary=(.01, .04))
def alarm(gen, take):
    """A cheap buzzer whose supply gives way."""
    sec = .82
    f = dsp.env([(0, 520), (.12, 505), (sec, 180)], sec, "exp") * (1 + .01 * dsp.slow(sec, gen, 14, -1, 1))
    x = np.sign(dsp.osc(f)) + .7 * np.sign(dsp.osc(f * 1.5 + 3))
    x = dsp.bp(np.tanh(x), 320, 5200)
    x = dsp.reson(x, 1250, 3) * .5 + dsp.reson(x, 2700, 4) * .5 + x * .6
    x = dsp.shape(level(x), dsp.env([(0, 0), (.003, 1), (.6, .9), (sec, 0)], sec))
    return small_room(x, -16, "hall")[:n_of(1.7)]


# ---- instruments ----

@sfx("music.box", "music", 3, level=-10, vary=(.002, .08))
def box(gen, take):
    """One tooth of a comb, A4: the pin lets go of it, and the lid answers."""
    x = clip(157263, .02, 2.95, 330)
    x = dsp.resample(x, 440 / 670.0 * [1, 1.0015, .9988][take])[:n_of(3.2)]
    pin = seg(336606, [.268, .488, .728][take], [.285, .505, .745][take], 1500, None, 6, -9, .0003, .008)
    lid = level(dsp.modal([(410, 1, .06), (760, .7, .05), (1240, .5, .04)], .2, gen, .0008, .1) * .1)
    upper = level(ring([(440 * 6.27, 1, .35), (440 * 17.5, .3, .1)], .6, gen, .001, .0003))      # the first overtone of a clamped reed
    y = dsp.mix(3.2, [(dsp.fade(level(x), .0006, .8), .004, 1), (pin, 0, 1), (lid, .004, .16), (upper, .004, .10)])
    return small_room(y, -15)[:n_of(3.4)]


@sfx("music.piano", "music", 3, vary=(.002, .06))
def piano(gen, take):
    """A4 on the upright in the music room. Nobody has tuned it for years."""
    x = clip(83118, .012, 7.0, 90)
    a = dsp.resample(x, 440 / 882.0)
    two = dsp.resample(x, 440 / 882.0 * [1.0045, .9958, 1.006][take])              # the second string of the choir has slipped
    n = min(len(a), len(two), n_of(4.4))
    knock = level(dsp.modal([(118, 1, .07), (205, .7, .05), (390, .4, .03)], .2, gen, .0015, .08) * .1)
    y = dsp.mix(n / dsp.SR, [(level(a[:n]), 0, .8), (level(two[:n]), .0012, .5), (knock, 0, .3)])
    y = dsp.shape(y, dsp.env([(0, 1), (n / dsp.SR - 1.6, .7), (n / dsp.SR, 0)], n / dsp.SR, "cos"))
    return small_room(y, -13)[:n_of(4.6)]
