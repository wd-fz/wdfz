"""What is close, or already here. Recorded breath and voices placed at the ear with a measured head,
so that on headphones they are behind the player and not inside the picture."""
import numpy as np

import dsp
import space
import speech
from dsp import db, n_of
from material import clip, level, pick
from recipes.common import Scene, cloth, far, low_thud, seg, sub_hit, warp
from registry import sfx


def beat(gen, first=1.0, second=.7, gap=.155, hard=0.0, sec=.5):
    """One heartbeat as it is heard from inside: the two valves, and a little of the blood after the first."""
    def valve(f, t):
        m = [(f, 1, t), (f * 1.45, .8, t * .85), (f * 2.2, .55, t * .7), (f * 3.4, .3 + hard * .3, t * .5), (f * 5.6, .08 + hard * .2, t * .3)]
        return level(dsp.modal(m, .3, gen, .004 - .002 * hard, .05))
    rush = dsp.bp(dsp.pink(sec, gen, 1.0), 90, 330) * dsp.env([(0, 0), (.06, 1), (.15, .2), (.27, .45), (sec, 0)], sec, "cos")
    x = dsp.mix(sec, [(valve(46, .20), 0, first), (valve(58, .14), gap, second), (level(rush), .01, db(-19))])
    return dsp.soften(x * 2, 1.0) / 2


@sfx("threat.heartLow", "threat", 4, level=-4, vary=(.02, .08))
def heart_low(gen, take):
    return beat(gen, 1, .68, .16)


@sfx("threat.heartPat", "threat", 4, level=-2, vary=(.02, .08))
def heart_pat(gen, take):
    """The same heart, harder and quicker."""
    return beat(gen, 1.1, .85, .15, 1.0, .42)


# (recording, start, end, speed). Real exhales, only shifted: anything that bends their time takes
# the throat out of them and leaves a hiss.
BREATHS = [(426229, .18, 1.56, 1.0), (426229, 4.28, 5.70, .95), (399621, .86, 2.60, 1.0), (426229, 3.04, 4.30, 1.06), (430343, 1.96, 3.30, .93),
           (234335, .84, 1.32, .86), (422342, .86, 1.40, .84), (256519, .0, 1.62, 1.05)]


def exhale(gen, i, peak=.55, sec=1.5, semis=0.0):
    c, a, b, r = BREATHS[i % len(BREATHS)]
    x = dsp.resample(clip(c, a, b, 120, 10500, 9), r * 2 ** (semis / 12))
    x = dsp.fade(x, .06, .22)
    e = np.convolve(dsp.follower(x, .01, .05), np.hanning(n_of(.12)), "same")
    k = int(np.argmax(e)) - n_of(peak)
    x = x[k:] if k > 0 else np.concatenate([np.zeros(-k), x])
    return level(dsp.fade(dsp.pad_to(x, sec), .05, .25))


@sfx("threat.breath", "threat", 5, level=-12, vary=(.04, .12))
def breath(gen, take):
    """Somebody lets out a breath, close enough to feel. Its peak is at .55 s."""
    x = exhale(gen, take)
    return x + dsp.bp(x, 170, 480, 2) * .4


@sfx("threat.crowd", "threat", 2, level=-6, vary=(.02, .05))
def crowd(gen, take):
    """A lift full of people nobody saw get in. All of them breathe on the back of the neck."""
    s = Scene(6.2, "lift", .8)
    # five of them right behind the ears, one after the other; the rest a step further back
    t = .15
    for i in range(6):
        x = exhale(gen, [0, 5, 2, 1, 6, 3][(i + take) % 6], .42, 1.25, [0, -2.5, 1.5, -1, -3, 1][i])
        s.ear(x, t, [158, -120, -170, 96, 172, -142][(i + 2 * take) % 6], [.12, .16, .10, .2, .14, .1][i], [4, -4, 8, 0, -8, 2][i], .75 + .06 * i, .5)
        t += gen.uniform(.82, .98)
    for i in range(9):
        x = exhale(gen, i, .4, 1.3, gen.uniform(-3, 2))
        s.at(x, .3 + i * .55 + gen.uniform(-.1, .1), gen.choice([-1, 1]) * gen.uniform(60, 170), gen.uniform(.5, .75), gen.uniform(-10, 15), gen.uniform(.16, .28))
    for t in (1.1, 2.6, 3.9, 4.7):
        s.ear(cloth(gen.uniform(.5, .8), gen, -15), t + gen.uniform(-.2, .2), gen.choice([-1, 1]) * gen.uniform(60, 150), .3, -30, 1, .4)
    hum = dsp.stereo(dsp.lp(dsp.pink(6.2, gen, 1.5), 160)) * dsp.env([(0, 0), (2.5, 1), (5.2, 1), (6.2, 0)], 6.2, "cos")[:, None]
    s.add(hum / dsp.rms(hum) * .022)
    return s.done(.5)


@sfx("threat.sting", "threat", 3, vary=(.02, .06))
def sting(gen, take):
    """The instant of noticing: a blow with nothing behind it, and metal that cannot agree on a note."""
    sec = 2.3
    s = Scene(sec, "hall", 1.0)
    c, a = [(369075, .02), (369073, .02), (369078, .05)][take]
    hit = level(dsp.resample(dsp.fade(clip(c, a, a + .7, 32, 2600), .0008, .3), .62))
    s.add(hit, 0, .9)
    s.add(sub_hit(60, 31, 1.3), 0, .62)
    c, a = [(10360, .35), (10358, .5), (172407, 1.0)][take]
    m = level(clip(c, a, a + 2.4, 300, 9000))
    e = dsp.env([(0, 0), (.006, 1), (.10, .7), (.45, .26), (1.1, .08), (1.7, 0)], 1.7, "cos")
    for st, az, g in ((0, -78, .8), (1.05, 84, .66), (-6.1, 172, .85)):
        v = dsp.varispeed(dsp.pitch(m, st), dsp.env([(0, 1.05), (.25, 1.0), (1.7, .88)], 1.7))
        s._put(space.head(dsp.shape(v, e), az), 0, g)
        s.add(space.wash(dsp.shape(v, e), "hall", 1.9, seed=take), 0, g * .16)
    return s.done(.5)


@sfx("threat.precursor", "threat", 3, level=-2, vary=(.02, .06))
def precursor(gen, take):
    """The air changes before anything happens. Mostly pressure; the ears are asked to swallow."""
    sec = 3.1
    e = dsp.env([(0, 0), (.6, .8), (1.7, 1), (2.6, .35), (sec, 0)], sec, "cos")
    out = np.zeros((n_of(sec), 2))
    for c, d in enumerate((0, 1.3)):
        f = dsp.env([(0, 42 + d), (sec, 35 + d)], sec)
        out[:, c] = dsp.soften((dsp.osc(f) + .3 * dsp.osc(f * 2.02) + .16 * dsp.osc(f * 3.01)) * 1.1, 1.4)
    low = np.stack([dsp.lp(dsp.pink(sec, gen, 1.4), 170) for _ in range(2)], 1)
    c, a = [(10343, 1.2), (10356, .5), (10343, 2.0)][take]
    far_ = dsp.lp(dsp.resample(clip(c, a, a + 1.9, 120, 6000), .6), 900, 1)[:n_of(sec)]
    far_ = space.wash(dsp.fade(level(far_), 1.0, .6), "void", 2.2, seed=take)[:n_of(sec)]
    out = out / dsp.rms(out) * .1 + low / dsp.rms(low) * .034
    out[:len(far_)] += far_ / dsp.rms(far_) * .012
    return dsp.shape(out, e)


@sfx("threat.smileBack", "threat", 3, level=-20, vary=(.03, .08))
def smile_back(gen, take):
    """Somebody right behind is trying not to laugh. It goes out through the nose."""
    c, a, b, st = [(405613, .66, 1.98, 1), (405613, 4.3, 5.7, -1), (346903, 4.12, 4.88, -4)][take]
    v = dsp.trim(dsp.pitch(clip(c, a, b, 130, 8000, 12), st), -34)
    w = speech.whisper(v, gen, shift=1.0)
    x = level(dsp.lp(dsp.hp(w, 500), 6500)) + level(dsp.lp(v, 520)) * db(-9)
    s = Scene(len(x) / dsp.SR + .4, "room", .5)
    s.ear(dsp.fade(x, .01, .08), 0, [156, -160, 148][take], .10, 4, 1, .3)
    return s.done(.2)


@sfx("threat.smileJump", "threat", 3, level=6, vary=(.02, .05))
def smile_jump(gen, take):
    """In the face, all at once, and then cut off."""
    c, a, b = [(395736, .665, 1.75), (110139, .30, 1.02), (169811, .36, 1.62)][take]
    v = level(dsp.pad_to(clip(c, a, b, 250, 13000, 6), 1.0))
    d = dsp.pitch(v, -8.0)[:len(v)]
    rasp = v * (1 + .8 * np.sign(dsp.osc(np.interp(np.linspace(0, 1, len(v)), [0, 1], [74, 58]))))
    metal = level(clip(335752, .12, 1.1, 500, 12000))
    e = dsp.env([(0, 0), (.003, 1), (.62, .92), (.86, .8), (.90, 0), (1, 0)], 1.0)
    s = Scene(2.5, "hall", 1.0)
    for x, az, g in ((v, -28, 1.0), (d, 34, 1.0), (rasp, 4, .5), (dsp.pitch(metal, -3), -150, .55)):
        y = dsp.shape(x[:n_of(1.0)], e)
        s._put(space.near(y, az, .10), 0, g)
        s.add(space.wash(y, "hall", 1.7, seed=take), 0, g * .11)
    c, a = [(369078, .05), (369075, .02), (369073, .02)][take]
    s.add(level(dsp.resample(dsp.fade(clip(c, a, a + .8, 30, 3000), .0008, .3), .55)), 0, .9)
    s.add(sub_hit(70, 29, 1.5), 0, .8)
    return dsp.soften(s.done(.5) * 1.6, 1.1)


@sfx("threat.deep", "threat", 2, level=-4, vary=(.02, .05), tails=("void",), tail_takes=1)
def deep(gen, take):
    """Falling out of the place itself: the floor of the sound drops away."""
    sec = 3.4
    f = dsp.env([(0, 88), (.7, 52), (sec, 24)], sec, "exp")
    x = dsp.soften((dsp.osc(f) + .5 * dsp.osc(f * 1.503) + .22 * dsp.osc(f * 2.98)) * 1.3, 1.3)
    wind = dsp.sweep_filter(clip([113173, 113176][take], 2.0, 2.0 + sec, 40), "low", dsp.env([(0, 2200), (.5, 900), (sec, 120)], sec, "exp"))
    e = dsp.env([(0, 0), (.05, 1), (1.2, .7), (sec, 0)], sec, "cos")
    return dsp.shape(level(x) + level(wind) * .5, e)


# ---- the player's own body ----

GASPS = [(188209, 17.98, 18.86, .84), (235586, 4.70, 5.12, .92), (188209, 14.40, 15.15, .80), (234335, .84, 1.32, .95)]


def gasp(gen, i):
    c, a, b, r = GASPS[i % len(GASPS)]
    return level(dsp.fade(dsp.trim(dsp.resample(clip(c, a, b, 150, 12000, 8), r), -40), .012, .06))


@sfx("foley.wake", "foley", 3, level=2, vary=(.03, .08))
def wake(gen, take):
    """Back in one's own body: the breath that had been held, then the heart catching up."""
    s = Scene(2.2, "room", .4)
    s.add(gasp(gen, take), 0, 1)
    s.add(sub_hit(105, 40, .8, 1, .2), 0, .22)
    s.add(cloth(.5, gen, -10), .30, 1, .25)
    s.add(beat(gen, 1, .75, .16, .7), .62, .8)
    s.add(beat(gen, .85, .6, .17, .5), 1.24, .7)
    s.add(exhale(gen, take + 1, .3, 1.0) * db(-7), 1.0, 1)
    return s.done(.25)
