"""Bells, chimes, thunder. All of them are heard through the building: a bell on every floor, a
loudspeaker at every other door, a storm that rolls along the façades."""
import numpy as np
from scipy import signal

import dsp
import registry
import space
from dsp import db, n_of
from material import clip, level, pick
from recipes.common import Scene, ring, seg, sub_hit
from registry import sfx


# ---- the clock tower ----

STRIKES = [(394657, 1.13, 3.66), (394657, 3.69, 5.85), (394657, 5.88, 7.92)]
STRIKE_HZ = 414.6


def church(take, hz, sec):
    """A recorded church bell brought down until its strike note is `hz`."""
    c, a, b = STRIKES[take % 3]
    x = dsp.fade(clip(c, a, b, 150, None, 12), .0004, .5)
    return dsp.pad_to(dsp.resample(x, hz / STRIKE_HZ), sec)


def tower(gen, take, hz, sec, hum=.5):
    """A great bell: the recording for the blow and the shimmer, long modes under it for the weight."""
    x = level(church(take, hz, sec))
    # hum, strike, tierce, quint, nominal, and the two above
    low = ring([(hz * .5, .9, sec * 1.1), (hz, 1, sec * .85), (hz * 1.2, .55, sec * .7), (hz * 1.51, .28, sec * .45), (hz * 2.0, .7, sec * .5),
                (hz * 2.53, .3, sec * .3), (hz * 3.02, .3, sec * .28), (hz * 4.1, .18, sec * .2)], sec, gen, .004, .003)
    clap = level(dsp.resample(seg(369088, .02, .42, 90, 9000), .7))
    bright = dsp.shape(level(church(take + 1, hz * 2.0, sec)), dsp.env([(0, 1), (.5, .5), (3, .12), (sec, 0)], sec))      # the upper partials speak first
    return dsp.mix(sec, [(x, 0, 1), (bright, 0, .55), (level(low), 0, hum), (dsp.fade(clap, 0, .2), 0, .3)])


@sfx("event.bigBell", "event", 3, level=6, vary=(.004, .04), q=5)
def big_bell(gen, take):
    """The clock tower. It comes from above the roofs and the whole campus answers."""
    sec = 9.0
    x = dsp.shape(tower(gen, take, 98, sec), dsp.env([(0, 1), (sec * .7, 1), (sec, 0)], sec, "cos"))
    s = Scene(sec, "out", 1.0)
    s.at(x, 0, 24, 30, 0, 1.0)
    s.add(space.wash(x, "out", 3.2, seed=take), .02, .30)
    s.add(space.wash(dsp.lp(x, 700), "stair", 3.0, seed=take), .03, .10)      # it carries through the walls
    return s.done(1.5)


@sfx("event.bell", "event", 3, vary=(.008, .06))
def small_bell(gen, take):
    """A small one, rung once by hand."""
    x = tower(gen, take, 220, 4.4, .3)
    s = Scene(4.4, "hall", 1.0)
    s.at(x, 0, 18, 7, 6, 1.0)
    return s.done(.9)


# ---- lessons ----

def electric(gen, sec, ratio, run, early=0.0):
    """A real trembler bell: twenty blows a second on a steel gong, a long finger on the button. It ends
    with the end of the recording, so that the last blow is left to ring."""
    stop = 19.57 if not early else 14.36
    x = dsp.resample(clip(383976, stop - run * ratio, stop + .42, 190, None, 8), ratio)
    x = dsp.fade(dsp.hp(level(x), 380, 3), .006, .1)      # the button and the wall are not part of it
    first = ring([(598 * ratio, 1, 1.3), (748 * ratio, .5, 1.1), (1796 * ratio, .5, .9), (2243 * ratio, .5, .8), (3900 * ratio, .3, .5), (6100 * ratio, .2, .3)], 2.4, gen, .004, .0003)
    return dsp.mix(sec, [(x, 0, 1), (level(first), run - .03, .16)])


@sfx("event.bellStart", "event", 2, level=-7, vary=(.004, .04), q=5)
def bell_start(gen, take):
    """Lessons begin. The bell at the end of this corridor, the one behind, and the ones on the other
    floors, each a little off; then the ringing goes on by itself in an empty building."""
    s = Scene(4.8, "hall", .3)
    s.at(electric(gen, 4.6, 1.12, 2.3), 0, 28, 1.7, 30, 1.0)
    s.at(electric(gen, 4.6, 1.112, 2.37, 1), .03, -165, 15, 6, .1, wet=.8)
    y = space.put(dsp.lp(electric(gen, 4.6, 1.13, 2.44), 2600), "stair", 9, -60, 40, 1.0, blocked=.7)
    s.add(y / dsp.rms(y) * .006, .05)
    return s.done(1.0)


TUNE = [523.25, 659.26, 587.33, 392.00, 392.00, 587.33, 659.26, 523.25]
AT = [0, .62, 1.24, 1.86, 2.96, 3.58, 4.20, 4.82]
NOTE = 2.4


def pa(x):
    """The school's loudspeaker chain, with nothing in it that depends on the rest of the signal."""
    y = dsp.bp(x, 300, 5200, 2)
    for f, g, q in ((640, 4, 3), (1250, 4, 3), (2500, 5, 3), (3600, 3, 4)):
        y = dsp.peak(y, f, g, q)
    return np.tanh(y * 2.2) / 2.2


def chime(f, length, key):
    """One stroke of the electronic chime: nearly a pure tone, with a tap of metal at the front."""
    gen = dsp.rng("chime", key)
    n = length + .35
    x = ring([(f, 1, length * 1.15)], n, gen, .0006, .0015) + ring([(f * 2.003, .17, length * .6), (f * 3.01, .09, length * .4), (f * 5.31, .16, length * .22), (f * 9.6, .05, length * .06)], n, gen, .003, .0005)
    return dsp.fade(x, 0, .3) * .2


def speakers(x, sec, near=1.0):
    """The corridor has a loudspeaker every fifteen metres; the far ones are late."""
    s = Scene(sec, "hall", .7)
    s.at(x, 0, -22, 4, 28, near)
    s.at(x, .032, 172, 13, 10, .30)
    s.at(dsp.lp(x, 2600), .070, 9, 18, 4, .20)
    return s.done(.33)


def end_bell(tail=None, length=1.0):
    """The eight notes after the lesson. Only the last can be another one."""
    sec = AT[7] + NOTE * length + .35
    x = np.zeros(n_of(sec))
    for i, (f, at) in enumerate(zip(TUNE, AT)):
        n = pa(chime(f if i < 7 or tail is None else f * tail, NOTE * (length if i == 7 else 1), i))
        dsp.place(x, n, at)
    hiss = dsp.bp(dsp.white(sec, dsp.rng("hiss")), 500, 4800)[:len(x)] * .0010
    return speakers(x + hiss, sec)


@sfx("event.bellEnd", "event", 1, level=-7, vary=(0, 0), q=6, fade=.02)
def bell_end(gen, take):
    return end_bell()


VARIANTS = [("day2", .9715319411536059, 1), ("day3", .9438743126816935, 1), ("night2", .8857675191023606, 1.8), ("night3", .86055143724433, 1.8)]


def bell_tails(out, encode, finish):
    """The same bell with another last note, at exactly the gain of the usual one."""
    r = registry.SFX["event.bellEnd"]
    base = dsp.loudest(finish(end_bell(), r["fade"]))
    target = registry.CATS["event"]["target"] + r["level"]
    rows = []
    for name, tail, length in VARIANTS:
        x = finish(end_bell(tail, length), r["fade"])
        g = dsp.norm(x, -1.0)
        k = dsp.to_db(np.abs(g).max() / np.abs(x).max())
        file = f"event.bellEnd.{name}.ogg"
        encode(g, f"{out}/sfx/{file}", r["q"])
        rows.append({"tail": tail, "tailLength": length, "len": round(len(x) / dsp.SR, 3), "files": [{"file": file, "db": round(target - base - k, 3)}]})
    return rows


registry.BELL_TAILS = bell_tails


@sfx("event.dismissal", "event", 1, level=-5, vary=(0, .02), q=5)
def dismissal(gen, take):
    """School is over: the long bell, twelve seconds of it at a time, over grounds with nobody on them."""
    sec = 12.4
    x = np.zeros(n_of(sec))
    for i in range(3):
        dsp.place(x, pa(chime(523.25, 4.3, f"long{i}")), i * 4.0)
        dsp.place(x, pa(chime(261.63, 4.3, f"low{i}") * .4), i * 4.0)
    line = (dsp.bp(dsp.white(sec, gen), 500, 4800) * .0016 + dsp.osc(392, sec) * .0035 + dsp.osc(100, sec) * .003)[:len(x)]
    x = x + line * dsp.env([(0, 0), (.4, 1), (12.0, 1), (sec, 0)], sec, "cos")
    s = Scene(sec, "hall", .9)
    s.at(x, 0, -20, 5, 22, .8)
    s.at(x, .03, 170, 13, 10, .45, wet=1.2)
    o = space.put(dsp.lp(x, 3000), "out", 46, 60, 0, 1.6)
    s.add(o * 46, .13, .30)
    return s.done(.4)


@sfx("event.liftOverload", "event", 1, vary=(0, .03), q=5)
def lift_overload(gen, take):
    """Too many people. A piezo buzzer behind a pierced steel plate, half a metre from the ear."""
    s = Scene(1.35, "lift", .8)
    f = 2350.0
    n = n_of(.2)
    t = np.arange(n) / dsp.SR
    sq = sum(np.sin(dsp.TAU * f * k * t + k) / k for k in (1, 3, 5, 7)) * np.exp(-t * .8)
    sq = dsp.peak(dsp.peak(sq, 2350, 6, 6), 4700, 5, 4) + dsp.reson(dsp.white(.2, gen), 2380, 9) * .012
    sq = dsp.fade(sq, .0012, .004)
    for i in range(3):
        s.at(level(sq), .34 * i, 35, .55, 8, 1.0)
        s.at(seg(262510, 7.12, 7.16, 300, g=-14), .34 * i, 35, .55, 8, 1.0)      # the relay behind it
    return s.done(.2)


# ---- weather ----

@sfx("event.thunder", "event", 4, level=2, vary=(.02, .06), q=4.5)
def thunder(gen, take):
    """Right overhead: the sky splits, and then rolls away behind the buildings."""
    c, a, c2, a2 = [(347855, .28, 243778, 1.4), (347854, .94, 253953, 1.6), (253953, .84, 347855, 2.4), (243778, .72, 347854, 1.6)][take]
    sec = 8.0
    x = level(dsp.fade(clip(c, a, a + sec, 22, 15000), .0015, 2.5))
    y = level(dsp.fade(clip(c2, a2, a2 + sec - .6, 22, 900), .7, 2.5))
    s = Scene(sec, "out", 1.0)
    s._put(space.head(x, [-20, 25, 5, -35][take], 40), 0, .9)
    s.add(space.wash(x, "out", 3.0, seed=take), .06, .16)                   # façade after façade
    s._put(space.head(y, [120, -130, 160, -100][take], 10), .55, .8)
    s.add(dsp.stereo(dsp.lp(x, 90)), 0, .5)
    return s.done(2.5)


@sfx("event.thunderFar", "event", 4, level=-8, vary=(.03, .1), q=4)
def thunder_far(gen, take):
    """Beyond the hills. More a movement of the air than a sound."""
    c, a, b, d = [(414064, .3, 7.4, 60), (236996, 1.2, 8.4, -75), (159685, 9.6, 13.6, 130), (341945, 2.2, 8.4, -140)][take]
    x = level(dsp.fade(clip(c, a, b, 24, 700, 6 if c == 341945 else 0), .3, 2.0))
    sec = b - a + 1.2
    s = Scene(sec, "out", 1.0)
    s._put(space.head(x, d, 8), 0, .7)
    s.add(space.wash(dsp.lp(x, 400), "out", 3.2, seed=take), .15, .22)
    low = np.stack([dsp.lp(x, 110), np.concatenate([np.zeros(n_of(.021)), dsp.lp(x, 110)])[:len(x)]], 1)
    s.add(low, 0, .5)
    return s.done(1.8)
