"""The anomalies. Each is one moment staged around the listener's head: where a thing stands, how far,
and what of it is only the building. The timing of the parts follows the scenes they accompany."""
import numpy as np

import dsp
import space
import speech
from dsp import db, n_of
from material import clip, level, pick, voice
from recipes.common import Scene, buzz, cloth, far, join, low_thud, made, ring, seg, sheet_metal, strokes, sub_hit, warp
from recipes.event import chime, pa, tower
from registry import sfx


@sfx("anomaly.base", "event", 3, level=-2, vary=(.02, .05))
def base(gen, take):
    """Something is no longer as it was: the air goes out of the place, and it sinks."""
    sec = 3.2
    s = Scene(sec, "void", 1.0)
    f = dsp.env([(0, 58), (.5, 41), (sec, 29)], sec, "exp")
    low = dsp.soften((dsp.osc(f) + .42 * dsp.osc(f * 2.01) + .2 * dsp.osc(f * 3.03)) * 1.2, 1.3)
    s.add(level(dsp.shape(low, dsp.env([(0, 0), (.05, 1), (1.0, .6), (sec, 0)], sec, "cos"))), 0, .8)
    c, a, r = [(10358, 1.2, .30), (10343, 3.1, .34), (172407, 1.4, .24)][take]
    g = dsp.lp(dsp.resample(clip(c, a, a + 1.2, 110, 7000), r), 560)[:n_of(2.6)]
    g = level(dsp.shape(g, dsp.env([(0, 0), (.25, 1), (1.2, .5), (2.6, 0)], 2.6, "cos")))
    s.at(g, .02, [140, -150, 172][take], 9, 20, .55, wet=1.2)
    # the room tone leaves: what was not noticed before is suddenly missing
    air = np.stack([dsp.bp(dsp.pink(.7, gen, .5), 900, 9000) for _ in range(2)], 1)
    s.add(air / dsp.rms(air) * .05 * dsp.env([(0, .7), (.06, 1), (.34, .12), (.7, 0)], .7, "cos")[:, None], 0, .6)
    return s.done(.8)


@sfx("anomaly.end", "event", 3, level=-12, vary=(.02, .06))
def end(gen, take):
    """And then it is only a building again."""
    sec = 2.6
    s = Scene(sec, "hall", 1.0)
    x = dsp.sweep_filter(clip([407013, 407012, 407028][take], 1, 1 + sec, 90), "low", dsp.env([(0, 1500), (sec, 240)], sec, "exp"))
    s.add(space.wash(dsp.shape(level(x), dsp.env([(0, 0), (.5, 1), (1.3, .5), (sec, 0)], sec, "cos")), "hall", 1.4, seed=take), 0, .60)
    f = dsp.env([(0, 331), (sec, 319)], sec)
    warm = ring([(110, 1, 2.6), (165, .5, 2.2), (220.5, .25, 1.8)], sec, gen, .004, .05) + dsp.osc(f) * .05 * dsp.env([(0, 0), (.4, 1), (sec, 0)], sec, "cos")
    s.at(dsp.fade(level(warm), .15, .8), 0, -30, 6, 10, .30)
    return s.done(.7)


@sfx("anomaly.rain", "event", 2, vary=(.02, .05))
def rain(gen, take):
    """It does not fall, it is poured out, a tub at a time, from very high up."""
    sec = 4.4
    s = Scene(sec, "out", 1.0)
    src = [414393, 405460, 134956, 396483]
    for i, az in enumerate((-50, 55, 130, -140)):
        x = dsp.flat(clip(src[(i + take) % 4], 2, 2 + sec, 140), .8, .7)
        x = level(dsp.pad_to(x, sec))
        e = np.zeros(n_of(sec))
        for k in range(3):
            j = .4 + .9 * k + gen.uniform(-.04, .04)
            e = np.maximum(e, dsp.env([(0, 0), (max(0, j - .16), 0), (j, 1), (j + .5, .45), (min(sec, j + 1.4), .1), (sec, 0)], sec, "cos") * (.72 + .14 * k))
        e = np.maximum(e, dsp.env([(0, 0), (.4, .2), (3.2, .4), (sec, 0)], sec, "cos"))
        s._put(space.head(dsp.shape(x, e), az, 35), 0, .55)
    for k in range(3):
        t = .4 + .9 * k
        slam = level(dsp.resample(seg([166953, 166970, 166963][k], 0, .3, 60), .5))
        s.at(slam, t, [40, -60, 8][(k + take) % 3], 5, -10, .8)
        s.at(dsp.mix(.5, [(low_thud(gen, 58, .5), 0, 5)]), t, [40, -60, 8][(k + take) % 3], 5, -10, .5)
    return s.done(1.0)


def flutter(gen, sec, rate=17.0):
    """One big moth: soft papery strokes that overlap, every second one weaker, never even, and now and
    then it stops to climb."""
    src = [clip(382654, a, a + .5, 220, 8500, 6) for a in (.02, .30, 1.50, 2.25, 4.0, 5.0)]
    out, t, k = np.zeros(n_of(sec + .2)), 0.0, 0
    drift = dsp.slow(sec + .2, gen, 2.5, .8, 1.25)
    while t < sec:
        q = src[int(gen.integers(0, len(src)))]
        n = n_of(gen.uniform(.75, 1.05) / rate)
        i = int(gen.integers(0, max(1, len(q) - n)))
        w = level(q[i:i + n]) * np.sin(np.pi * np.linspace(0, 1, n) ** .7) ** 1.6
        j = n_of(t)
        w = w * gen.uniform(.5, 1) * (.6 if k % 2 else 1)
        out[j:j + n] += w[:len(out) - j]
        t += gen.normal(1, .12) / (rate * drift[min(j, len(drift) - 1)])
        k += 1
        if gen.uniform() < .03:
            t += gen.uniform(.05, .14)
    # the air a wing that size pushes
    low = dsp.bp(dsp.pink(len(out) / dsp.SR, gen, 1.0), 70, 240)[:len(out)] * dsp.follower(out, .004, .03)
    return level(dsp.fade(out + level(low) * .16, .02, .06)[:n_of(sec)])


@sfx("anomaly.moth", "event", 2, vary=(.03, .06))
def moth(gen, take):
    """Not a cluster: a wall of them, and it comes this way."""
    sec = 3.6
    s = Scene(sec, "hall", .5)
    for i in range(15):                                       # the far side of it
        t = gen.uniform(0, 2.4)
        s.at(flutter(gen, gen.uniform(.35, .9), gen.uniform(13, 24)), t, (i % 7 - 3) * 14, [6, 3.5][int(t > 1.2)], [8, 26][i % 2], gen.uniform(.05, .12) * (.5 + .3 * t))
    for i in range(9):                                        # and those that already are here
        t = .7 + 2.1 * (i / 9) ** .8
        n = gen.uniform(.45, .9)
        a = gen.choice([-1, 1]) * gen.uniform(60, 170)
        s.path(flutter(gen, n, gen.uniform(12, 20)), t, [(0, a), (n, a * -gen.uniform(.1, .8))], [(0, .5), (n * .5, gen.uniform(.14, .3)), (n, .6)], [(0, -10), (n, 40)], gen.uniform(.07, .13), .1)
    for i in range(5):
        s.ear(low_thud(gen, 170, .1) * .3, 1.1 + .42 * i + gen.uniform(0, .2), gen.choice([-1, 1]) * gen.uniform(30, 150), .2, 20, .6, .1)
    return s.done(.6)


@sfx("anomaly.turn", "event", 3, level=-6, vary=(.03, .08))
def turn(gen, take):
    """A tap on the shoulder. The fingers are wet."""
    s = Scene(1.2, "hall", .4)
    side = [150, -150, 158][take]
    tap = dsp.fade(seg(264653, .125, .24, 60, 3500, 8), .001, .05)
    wetness = dsp.fade(level(dsp.resample(clip([166963, 166970, 166971][take], .0, .1, 900, 11000, 6), 1.3)), .001, .03)
    drop = level(dsp.bubble(gen, 1700, .8))
    for t, g in ((0, 1), (.165, .8)):
        s.ear(dsp.mix(.3, [(tap, 0, 1), (low_thud(gen, 135, .14), 0, .8), (wetness, .004, .5), (cloth(.12, gen, -10), 0, 1)]), t + .01, side, .16, -28, g, .2)
    s.ear(cloth(.6, gen, -7), .18, side, .15, -35, 1, .2)
    s.ear(drop, .52, side, .3, -60, .3, .3)
    return s.done(.2)


def corridor_speakers(x, sec, g=1.0):
    s = Scene(sec, "hall", .5)
    s.at(x, 0, -24, 2.6, 38, g)
    s.at(x, .036, 168, 14, 10, .20 * g)
    s.at(dsp.lp(x, 2400), .075, 8, 18, 4, .13 * g)
    return s


@sfx("anomaly.broad", "event", 1, vary=(0, .03))
def broad(gen, take):
    """The school radio: two notes, and a class asked to stay where it is."""
    v = dsp.trim(voice("broad"), -42)
    v = dsp.pitch(v, -1.2)
    # an old amplifier: the pitch leans, words sink into the noise
    n = len(v) / dsp.SR
    v = dsp.varispeed(v, 1 + .012 * dsp.slow(n * 1.05, gen, .9, -1, 1) + .004 * dsp.osc(5.3, n * 1.05))
    n = len(v) / dsp.SR
    v = speech.speaker(v, 330, 3600, 2.6)
    v = dsp.shape(v / dsp.rms(v) * .1, .55 + .45 * dsp.slow(n, gen, 2.2, 0, 1) ** .5)
    sec = 1.0 + n + 1.6
    hiss = speech.static(n + .5, gen, 1.3)
    hiss = dsp.shape(hiss / dsp.rms(hiss) * .012, dsp.env([(0, 0), (.02, 1), (n + .42, 1), (n + .44, 0)], n + .5))
    burst = speech.static(.5, gen, 6)
    bell = pa(chime(784, 1.5, "ding")) + 0
    x = dsp.mix(sec, [(bell, 0, .9), (pa(chime(622.25, 2.2, "dong")), .45, .9), (hiss, .9, 1), (burst / dsp.rms(burst) * .035 * dsp.env([(0, 0), (.03, 1), (.3, .4), (.5, 0)], .5), .92, 1),
                      (v, 1.0, 1), (seg(262510, 7.12, 7.17, 300, g=-9), 1.0 + n + .42, 1), (dsp.osc(100, n + .5) * .0022, .9, 1)])
    return corridor_speakers(x, sec).done(.8)


@sfx("anomaly.bell13", "event", 1, vary=(0, .03), q=4)
def bell13(gen, take):
    """Twelve. And one more, which is not from up there."""
    sec = 20.6
    s = Scene(sec, "out", 1.0)
    for i in range(13):
        last = i == 12
        x = tower(dsp.rng("b13", i % 3), i % 3, 98 * (.965 if last else 1.0), 7.0 if last else 5.0, .8 if last else .45)
        x = dsp.fade(x, 0, 2.4)
        at = i * 1.12 + (.16 if last else 0)
        if last:
            s.add(dsp.stereo(dsp.lp(x, 1400)), at, .62)                            # right here
            s.add(space.wash(x, "hall", 2.0), at, .10)
            s.add(sub_hit(52, 31, 2.4), at, .5)
        else:
            s.at(x, at, 24, 30, 0, .55 + .02 * i)
    return s.done(2.5)


EXERCISE = [523, 392, 440, 392, 523, 587, 523, 392]


@sfx("anomaly.exercise", "event", 1, vary=(0, .03))
def exercise(gen, take):
    """Morning exercises on the empty field. The record is old, and nobody stands at the turntable."""
    beat = .55
    sec = 17 * beat + 1.9
    x = np.zeros(n_of(sec))
    for i in range(16):
        f = EXERCISE[i % 8] * (1 if i < 8 else .985)
        n = beat * .92
        t = np.arange(n_of(n)) / dsp.SR
        ph = dsp.TAU * f * t + .02 * np.sin(dsp.TAU * 5.4 * t)
        brass = sum(np.sin(k * ph) * (1 - np.exp(-t * (26 / k ** .5))) / k ** 1.05 for k in range(1, 11))
        bass = sum(np.sin(k * dsp.TAU * f / 4 * t) / k ** 1.4 for k in range(1, 6))
        dsp.place(x, dsp.fade(brass * .08 + bass * .06 * (i % 2 == 0), .012, .07), i * beat)
        dsp.place(x, dsp.fade(dsp.bp(dsp.white(.12, gen), 180 if i % 2 == 0 else 1800, 700 if i % 2 == 0 else 7000), .001, .1) * (.5 if i % 2 == 0 else .14), i * beat)
        c = dsp.trim(voice(f"count_{i % 8 + 1}"), -30)
        c = dsp.resample(c, 1.0 if i < 8 else .90)
        dsp.place(x, level(c)[:n_of(.5)] * 1.15, max(0, i * beat - .03))
    # the last two beats run down
    k = np.ones(n_of(sec))
    a, b = n_of(14.6 * beat), n_of(17 * beat)
    k[a:b] = np.linspace(1, .32, b - a)
    k[b:] = .0
    wow = 1 + .012 * dsp.osc(.56, sec) + .006 * dsp.slow(sec, gen, 3, -1, 1)
    x = dsp.pad_to(dsp.varispeed(x, np.maximum(k * wow, .02)), sec)
    x = dsp.shape(x, np.where(np.arange(len(x)) < b, 1, np.maximum(0, 1 - (np.arange(len(x)) - b) / n_of(.05))))
    crackle = dsp.mono(dsp.grains(sec, gen, 24, lambda g: g.standard_normal(int(g.integers(4, 30))) * g.uniform(.05, .5) ** 2))
    x = speech.speaker(x + crackle * .5 + dsp.white(sec, gen)[:len(x)] * .006, 380, 3400, 3.2, horn=((700, 7, 5), (1350, 8, 4), (2400, 7, 3), (3200, 4, 3)))
    x = level(x)
    s = Scene(sec, "out", 1.4)
    s.at(x, 0, -32, 34, 0, 1.0)
    s.at(dsp.lp(x, 2200), .19, 48, 62, 0, .38)                                     # the second horn, across the field
    s.add(space.wash(x, "out", 3.0), .1, .07)
    return s.done(.9)


def bike_bells():
    r = [(364806, 1.695, 2.6), (364806, 4.37, 5.4), (364806, 6.82, 7.9), (417076, 1.40, 2.6), (417076, 2.72, 4.0), (156064, .035, .54), (323130, .07, 1.7), (323122, .02, 1.1), (364805, .60, 1.6), (364805, 2.25, 3.4)]
    return [level(dsp.fade(clip(c, a, b, 900, None, 10), .001, .25)) for c, a, b in r]


@sfx("anomaly.bells", "event", 2, vary=(.01, .05))
def bells(gen, take):
    """Every bell in the bicycle shed, at once. There is no wind."""
    sec = 4.0
    s = Scene(sec, "out", .8)
    b = bike_bells()
    t = 0.0
    for i in range(24):
        x = dsp.resample(b[(i * 7 + take) % len(b)], gen.uniform(.84, 1.2))
        s.at(x, t, -80 + 160 * ((i * 5) % 12) / 11, [1.6, 3.2, 5.5][i % 3], -18, gen.uniform(.3, .6))
        t += gen.uniform(.015, .10)
    for i in range(10):
        x = dsp.resample(b[(i * 3 + 1) % len(b)], gen.uniform(.84, 1.2))
        s.at(x, .75 + i * .12 + gen.uniform(0, .05), -80 + 160 * ((i * 7) % 12) / 11, [1.6, 3.2, 5.5][i % 3], -18, gen.uniform(.25, .5) * .9 ** i)
    s.ear(dsp.resample(b[6], .94), 2.55, [138, -135][take], .5, -25, .55, .3)         # the one behind, by itself
    return s.done(.7)


@sfx("anomaly.hand", "event", 3, level=-4, vary=(.03, .06))
def hand(gen, take):
    """A wet palm on the tiles, under the partition; then the nails."""
    s = Scene(2.4, "tiles", .45)
    az = [38, -42, 30][take]
    c = [166963, 166970, 166971][take]
    palm = dsp.mix(.5, [(dsp.fade(level(dsp.resample(clip(c, 0, .22, 90), .82)), .0006, .1), 0, 1), (dsp.fade(seg(133282, .225, .36, 50, 1200, 6), .001, .08), 0, .55)])
    s.at(palm, .2, az, .7, -42, 1.3)
    for i in range(4):                                       # four nails, never quite together
        n = gen.uniform(.38, .5)
        x = dsp.scrape(n, gen, [.1, .5, .8, .7, .25, .5, .1], [(2650 + 330 * i, 1, 9), (4300 + 410 * i, .8, 11), (7100, .4, 8)], 1.0, .25)
        tick = level(dsp.fade(clip(406661, [.262, .345, .435, .262][i], [.30, .385, .475, .30][i], 700, None, 8), .0005, .02))
        s.at(tick, .50 + .028 * i, az, .85, -42, .5)
        s.at(dsp.fade(level(dsp.hp(x, 900)), .02, .1), .53 + .03 * i, az - 8 * i / 3, .8 - .05 * i, -42, .30)
    s.at(level(dsp.bubble(gen, 980)), 1.35, az, 1.0, -40, .3)
    return s.done(.4)


@sfx("anomaly.repeat", "event", 3, level=-6, vary=(.01, .04))
def repeat(gen, take):
    """The desk behind, right against the back of the head."""
    v = dsp.trim(voice(["homework_m", "homework_f", "homework_m"][take]), -40)
    v = dsp.pv(v, [1.12, 1.18, 1.3][take])
    w = level(speech.whisper(v, gen, shift=[1.0, 1.03, .96][take]))
    s = Scene(len(w) / dsp.SR + 1.0, "room", .3)
    s.ear(w, .12, [-142, 146, -158][take], .085, 2, 1.0, .10)
    low = dsp.lp(v, 300)
    s.ear(level(low) * db(-19), .12, [-142, 146, -158][take], .10, 0, 1.0, 0)
    b = clip(426229, 4.28, 5.0, 300, 8000, 10)
    s.ear(dsp.fade(level(b), .2, .3) * db(-15), len(w) / dsp.SR + .1, [-150, 150, -160][take], .10, 0, 1.0, .1)
    return s.done(.3)


@sfx("anomaly.chalk", "event", 3, level=-4, vary=(.03, .06))
def chalk(gen, take):
    """The chalk writes by itself, unhurried."""
    s = Scene(2.6, "room", 1.0)
    from recipes.foley import chalk_strokes
    c = [x for x in chalk_strokes() if len(x) > n_of(.12)]
    t = .05
    for i in range(5 + take):
        x = warp(pick(c, take * 7 + i * 3), gen, .05)
        s.at(x, t, -14 + 5 * i, 3.6, 6, gen.uniform(.7, 1))
        t += min(.33, len(x) / dsp.SR * .85 + gen.uniform(.02, .10))
    s.at(level(dsp.fade(clip(231453, .0, .06, 900, None, 6), .0004, .02)), t + .12, -14 + 5 * i, 3.6, 6, .8)      # a full stop
    return s.done(.4)


@sfx("anomaly.loop", "event", 2, vary=(0, .03))
def loop_(gen, take):
    """Four steps, a shoe that squeaks on the third; and then the same four again, to the grain."""
    sec = 8 * .45 + 1.0
    s = Scene(sec, "hall", 1.0)
    one = []
    for i, t in enumerate((0, .47, .89, 1.37)):
        one += [(made("step.tile", (i * 3 + take) % 8), t, 5 - 10 * (i % 2), gen.uniform(.85, 1.05)), (cloth(.32, gen, -11), max(0, t - .16), 0, .5)]
    one.append((made("step.squeak", take), .95, 5, .16))
    for lap in (0, 1.8):
        for x, t, az, g in one:
            s.at(x, t + lap, az, 3.0, -28, g)
    return s.done(.5)


@sfx("anomaly.roster", "event", 3, level=-4, vary=(.03, .06))
def roster(gen, take):
    """New paper on an old wall, and a pen drawn through a name."""
    s = Scene(2.2, "hall", .8)
    az = [35, -38, 28][take]
    for i in range(4):
        a = [.2, 2.3, 4.1, 5.0][(i + take) % 4]
        x = level(dsp.fade(clip(426224, a, a + .26, 260, None, 8), .02, .08))
        s.at(x, .25 * i + gen.uniform(0, .03), az, 1.3, 5, gen.uniform(.45, .7))
    line = level(dsp.pv(clip(428338, .17, .50, 260, None, 4), 1.5, 1024))[:n_of(.5)]
    s.at(dsp.fade(line, .02, .05), 1.1, az, 1.1, 2, 1.0)
    s.at(level(dsp.modal([(310, 1, .03), (720, .6, .02)], .1, gen, .002, .1)), 1.58, az, 1.1, 2, .22)
    return s.done(.4)


@sfx("anomaly.leak", "event", 2, level=-6, vary=(.03, .06))
def leak(gen, take):
    """The ceiling drips, and is in more and more of a hurry."""
    s = Scene(4.0, "hall", 1.0)
    t, dt = .05, .5
    az = [30, -34][take]
    for i in range(10):
        x = made("world.drip", (i * 2 + take) % 5)
        s.at(dsp.resample(x, gen.uniform(.9, 1.12)), t, az * (1 - i / 14), 2.6 - .16 * i, -35, .6 + .04 * i)
        t += dt
        dt *= .85
    s.ear(dsp.mix(.2, [(level(dsp.bubble(gen, 1250)), 0, 1), (level(dsp.fade(clip(166970, 0, .05, 1200, None, 4), .0004, .02)), 0, .5)]), t + .05, [120, -125][take], .16, 30, .8, .15)
    return s.done(.8)


@sfx("anomaly.rite", "event", 2, vary=(.01, .04))
def rite(gen, take):
    """Low voices on one breath around a chalk circle, a small bell, four candles. They stop together."""
    sec = 5.2
    s = Scene(sec, "room", 1.2)
    stop = 3.35
    e = dsp.env([(0, 0), (.8, 1), (2.6, .9), (stop - .02, 1), (stop + .02, 0), (sec, 0)], sec, "cos")
    for i in range(8):
        v = speech.blur(voice(f"roll_{(i + take * 3) % 8}"), gen, sec, .36, 2.2, .35, 12)
        v = dsp.pitch(v, -6 - 1.8 * (i % 3) + gen.uniform(-.2, .2), 2048)[:n_of(sec)]
        v = dsp.lp(dsp.shape(dsp.hp(v, 85), (.6 + .4 * dsp.slow(sec, gen, 1.3, 0, 1)) * e), 2600, 1)
        s.at(level(v), 0, -160 + 45 * i, 2.4, -6, .32)
    bowl = clip([389522, 417116][take], .0, 4, 200)
    bowl = dsp.resample(bowl, 1568 / [2180, 1880][take])[:n_of(3.4)]
    s.at(level(dsp.fade(bowl, .0004, 1.2)), 1.5, 12, 1.6, -20, .42)
    for i in range(4):
        n = dsp.mono(dsp.grains(sec, gen, [9, 12, 4, 0], lambda g: dsp.bp(g.standard_normal(int(g.integers(20, 160))), 700, 6000) * g.uniform(.1, 1) ** 2))
        fl = dsp.shape(dsp.lp(dsp.pink(sec, gen, 1.0), 380), .3 + .7 * dsp.slow(sec, gen, 7, 0, 1) ** 2) * dsp.env([(0, 1), (stop, 1), (stop + .15, 0), (sec, 0)], sec)
        s.at(n * .25 + fl * .12, 0, -135 + 90 * i, 1.5, -30, .5)
    s.at(dsp.fade(level(clip(407012, 1.0, 1.35, 300, 5000)), .05, .25), stop - .06, 0, 1.4, -20, .22)          # and the flames go out
    return s.done(.9)


@sfx("anomaly.cold", "event", 2, vary=(.02, .05))
def cold(gen, take):
    """A compressor behind a steel door; and in the gap, something knocking softly."""
    sec = 4.0
    s = Scene(sec, "hall", .8)
    az = [22, -26][take]
    hum = level(clip([413566, 434344][take], 1.0, 1.0 + sec, 45, 1500)) * .7 + level(buzz(sec, gen, 60, .1)) * .5
    s.at(dsp.lp(dsp.shape(hum[:n_of(sec)], dsp.env([(0, 0), (.5, 1), (3.0, 1), (sec, 0)], sec, "cos")), 900), 0, az, 2.2, 0, .26, blocked=.4)
    t = .4
    for i in range(5):
        k = dsp.mix(.5, [(seg(369111, .175, .42, 70, 3200, 6), 0, .7), (level(sheet_metal(gen, .4, 104)), 0, .45), (low_thud(gen, 150, .12), 0, .4)])
        s.at(dsp.fade(k, .0008, .2), t, az, 2.0, -12, [1.0, .9, 1.05, .7, 1.2][i], blocked=.2)
        t += gen.uniform(.5, .66)
    ice = dsp.split(clip(263931, .15, 2.6, 1500, None, 6), length=.07, thr_db=8, rel_db=26, gap=.05)
    for i in range(9):
        s.at(level(pick(ice, i * 3 + take)), gen.uniform(.2, 3.3), az + gen.uniform(-25, 25), 1.2, gen.uniform(-40, 20), gen.uniform(.12, .3))
    breath_ = clip(407028, 2.0, 2.0 + sec, 400, 7000)
    s.at(dsp.shape(level(breath_), dsp.env([(0, 0), (1.2, 1), (3, .7), (sec, 0)], sec, "cos")), 0, az, 1.8, -30, .14)
    return s.done(.6)


@sfx("anomaly.shifting", "event", 2, vary=(.02, .05), q=4)
def shifting(gen, take):
    """A building is being moved, and then the next one. Seen through a window, felt through the floor."""
    sec = 7.4
    s = Scene(sec, "out", 1.0)
    f = dsp.env([(0, 37), (sec, 31)], sec)
    low = dsp.soften((dsp.osc(f) + .5 * dsp.osc(f * 2.02) + .3 * dsp.osc(f * 3.05)) * (1 + .35 * dsp.slow(sec, gen, 3, -1, 1)), 1.6)
    s.add(level(dsp.shape(low, dsp.env([(0, 0), (1.2, 1), (5.6, .9), (sec, 0)], sec, "cos"))), 0, .5)
    drag = dsp.resample(clip(188204, 1.5 + take, 3.2 + take, 90, 9000, 6), .17)
    drag = dsp.lp(dsp.flat(drag, .6, .8), 520)[:n_of(sec)]
    s.path(level(dsp.shape(dsp.pad_to(drag, sec), dsp.env([(0, 0), (1.0, 1), (5.8, .8), (sec, 0)], sec, "cos"))), 0, [(0, -80 + 30 * take), (sec, 65)], [(0, 1.0), (sec, 1.0)], 4, .6, .5)
    t = .8
    for i in range(4):
        c, a = [(367622, .0), (366086, .7), (367622, .64), (366086, 1.5)][(i + take) % 4]
        x = dsp.lp(dsp.resample(dsp.fade(clip(c, a, a + .7, 40, 5000), .02, .4), .42), 1300)
        s.at(level(x), t, [-60, 10, 70, -20][(i + take) % 4], 38, 6, .5)
        t += gen.uniform(.95, 1.55)
    glass = dsp.shape(dsp.bp(dsp.white(sec, gen), 1500, 6000), np.maximum(0, dsp.osc(f * .5)) ** 6) * dsp.env([(0, 0), (1.5, 1), (5.5, .8), (sec, 0)], sec, "cos")
    s.at(level(glass), 0, -20, 1.6, 5, .10)                                                                         # the pane in front of the player
    return s.done(1.5)


@sfx("anomaly.stare", "event", 2, vary=(.02, .05))
def stare(gen, take):
    """Two dozen people turn round in the same instant. Then nobody so much as breathes."""
    s = Scene(2.0, "room", .9)
    for i in range(24):
        row, col = divmod(i, 6)
        x, z = (col - 2.5) * 1.1, 1.3 + row * 1.15
        az, d = np.degrees(np.arctan2(x, z)), np.hypot(x, z)
        s.at(cloth(gen.uniform(.22, .34), gen, gen.uniform(-4, 0)), .04 + gen.uniform(0, .07), round(az / 8) * 8, round(d * 2) / 2, -8, .34)
    for i, (a, b) in enumerate(((3.92, 4.10), (15.72, 15.92), (17.92, 18.08), (5.35, 5.5))):
        x = seg(188204 if i < 3 else 159645, a, b, 200, 7000, 8)
        s.at(dsp.fade(x, .01, .05), .40 + gen.uniform(0, .05), [-35, 20, 48, -10][(i + take) % 4], [2.5, 4, 3, 1.5][i], -20, .42)
    s.at(low_thud(gen, 84, .3) * 1.2, .42, 0, 3, -30, 1.0)
    p = np.stack([dsp.lp(dsp.pink(1.6, gen, 1.6), 95) for _ in range(2)], 1)
    s.add(p / dsp.rms(p) * .05 * dsp.env([(0, 0), (.25, 1), (1.6, 0)], 1.6, "cos")[:, None], .42)
    return s.done(.4)


@sfx("anomaly.lamps", "event", 2, vary=(.01, .04))
def lamps(gen, take):
    """One after another the corridor lights come on, and the last one is overhead."""
    sec = 3.8
    s = Scene(sec, "hall", 1.0)
    for i, (d, az, el) in enumerate(((17, -10, 6), (13, 6, 9), (9, -8, 14), (5, 10, 26), (1.8, 20, 70))):
        t = .5 * i + .02
        x = dsp.fade(made("world.lampFlicker", (i + take) % 4), .0004, .1)
        s.at(x, t, az, d, el, .5 + .12 * i)
        s.at(dsp.fade(seg(262510, 7.11, 7.3, 80, 7000, 6), .0006, .08), t + .05, az, d, el, .45 + .08 * i)
        n = sec - t - .1
        h = dsp.shape(buzz(n, gen, 100, .9), dsp.env([(0, 0), (.02, 1), (.3, .55), (n - .9, .5), (n, 0)], n))
        s.at(level(h), t + .06, az, d, el, .10 + .03 * i)
    return s.done(.7)


@sfx("anomaly.feast", "event", 2, vary=(.02, .05))
def feast(gen, take):
    """Bowls and chopsticks along a table laid for many. No voices."""
    sec = 4.4
    s = Scene(sec, "canteen", 1.0)
    dishes = [level(dsp.fade(clip(c, a, a + .3, 250, None, 8), .0008, .12)) for c, a in
              ((406717, .41), (406722, 1.20), (419969, 1.075), (419969, 1.65), (419969, 2.10), (316643, .42), (316643, 1.665), (418520, 2.03), (406717, 1.27), (214847, .1))]
    t = .1
    for i in range(12):
        x = dsp.resample(dishes[(i * 3 + take) % len(dishes)], gen.uniform(.88, 1.15))
        s.at(x, t, -70 + 140 * ((i * 5) % 9) / 8, [2.2, 3.5, 5.5, 8][i % 4], -16, gen.uniform(.35, .75))
        t += gen.uniform(.12, .42)
    steam = dsp.shape(dsp.bp(dsp.pink(sec, gen, .3), 1200, 7500), (.4 + .6 * dsp.slow(sec, gen, 1.4, 0, 1)) * dsp.env([(0, 0), (.8, 1), (3.2, .8), (sec, 0)], sec, "cos"))
    s.at(level(steam), 0, -15, 1.8, -18, .10)
    s.at(level(steam[::-1].copy()), 0, 40, 2.6, -18, .08)
    s.at(dsp.fade(seg(188204, 15.75, 16.1, 100, 4000, 8), .06, .1), 2.9, [150, -150][take], 4, -20, .4)               # a chair, behind
    return s.done(.9)


def bones():
    x = clip(160828, .30, 1.45, 180, None, 6)
    s = dsp.split(x, length=.09, thr_db=7, rel_db=24, gap=.05) + dsp.split(clip(378292, .3, 2.6, 300, None, 6), length=.07, thr_db=9, rel_db=20, gap=.1)
    return [level(dsp.fade(q, .0005, .03)) for q in s if len(q) > n_of(.03)]


@sfx("anomaly.necker", "event", 2, vary=(.02, .05))
def necker(gen, take):
    """Somebody keeps pace on the other side of the wall. Then the neck comes over it, joint by joint."""
    sec = 4.6
    s = Scene(sec, "out", 1.0)
    side = [1, -1][take]
    for i in range(6):
        t = .05 + .6 * i * (.62 if i > 3 else 1) if i <= 3 else 1.85 + .33 * (i - 4)
        s.at(made("step.road", (i + take) % 8), t, side * (62 - 4 * i), 7, -6, .8, blocked=.45)
    b = bones()
    for i in range(7):
        t = 2.35 + .075 * i + (.22 if i > 4 else 0)
        x = dsp.resample(pick(b, i * 2 + take), .62 + .03 * i)
        s.at(x, t, side * (44 - 3 * i), 5.0 - .45 * i, 4 + 7 * i, .7 + .08 * i)
        s.at(low_thud(gen, 190 - 8 * i, .08), t, side * (44 - 3 * i), 5.0 - .45 * i, 4 + 7 * i, .6)
    creak = dsp.fade(level(dsp.lp(dsp.resample(clip(214873, .55, 1.0, 140, 6000, 12), .5), 1800)), .2, .3)
    s.at(creak, 2.35, side * 38, 3.5, 25, .28)
    return s.done(.8)


@sfx("anomaly.shadow", "event", 2, vary=(.02, .05))
def shadow(gen, take):
    """My steps; and the same steps again, half a beat late, from under the floor."""
    sec = 2.9
    s = Scene(sec, "hall", 1.0)
    for i, t in enumerate((.3, .8, 1.3)):
        x = dsp.mix(.7, [(made("step.tile", (i + take * 3) % 8), .1, 1), (cloth(.34, gen, -9), 0, .6)])
        s.at(x, t - .1, 6 - 12 * (i % 2), 1.4, -75, .7)
        late = dsp.lp(dsp.resample(x, .86), 620)
        s.at(late, t + .25 + .03 * i, 178, 1.9, -45, .95, wet=1.5)
    s.at(dsp.lp(dsp.resample(made("step.tile", 5), .84), 620), 1.95, 178, 1.3, -40, 1.1, wet=1.5)                      # one more than I took
    w = clip(407013, 1.5, 1.5 + sec, 120, 1800)
    s.add(space.wash(dsp.shape(level(w), dsp.env([(0, 0), (.8, 1), (2, .6), (sec, 0)], sec, "cos")), "hall", 1.2, seed=take), 0, .07)
    return s.done(.7)


@sfx("anomaly.twin", "event", 2, vary=(.02, .05))
def twin(gen, take):
    """Somebody at the far end of the roof walks as I walk."""
    sec = 4.4
    s = Scene(sec, "out", .8)
    for i in range(6):
        x = made("step.roof", (i + take) % 8)
        s.at(x, .05 + .5 * i, 0, 1.4, -75, .7)
        s.at(x, .05 + .5 * i + .25 - .035 * i, [12, -14][take], 11 - i, -4, .62)                                      # and is catching up
    w = clip([113173, 113175][take], 2, 2 + sec, 60, 4000)
    e = dsp.env([(0, .2), (1.6, 1), (3.2, .5), (sec, 0)], sec, "cos")
    s._put(space.head(dsp.shape(level(w), e), 75, 10), 0, .4)
    s._put(space.head(dsp.shape(level(clip([113176, 113173][take], 1, 1 + sec, 60, 4000)), e), -80, 10), 0, .4)
    return s.done(.9)


@sfx("anomaly.raindots", "event", 2, level=-6, vary=(.02, .05))
def raindots(gen, take):
    """Twelve drops at the same distance from one another, in a straight line, to the tips of the shoes."""
    s = Scene(4.0, "out", 1.0)
    side = [1, -1][take]
    for i in range(12):
        z, x = 7.0 - .55 * i, side * (3.3 - .26 * i)
        d = max(.8, np.hypot(x, z))
        drop = made("world.drip", i % 3)
        tap = level(dsp.fade(clip(396483, .0, .3, 700), .0005, .03)[:n_of(.05)])
        s.at(dsp.mix(.4, [(drop, 0, 1), (tap, 0, .4)]), .05 + .25 * i, np.degrees(np.arctan2(x, z)), d, -14 - 4 * i, .55 + .03 * i)
    return s.done(.6)


@sfx("anomaly.blackout", "event", 2, vary=(.01, .04))
def blackout(gen, take):
    """Breakers open one after another, nearer each time; the building runs down and is silent."""
    sec = 4.6
    s = Scene(sec, "hall", 1.0)
    t = .02
    where = [(-14, 18), (11, 14), (-16, 10), (14, 6), (24, 2.2)]
    for i, (az, d) in enumerate(where):
        clunk = dsp.mix(.4, [(dsp.fade(seg(262510, [.795, 9.765][i % 2], [1.02, 9.97][i % 2], 60, 9000, 6), .0006, .1), 0, 1), (dsp.fade(seg(262510, 7.11, 7.25, 500, 12000, 6), .0004, .05), .004, .7), (dsp.fade(seg(369111, .17, .4, 120, 3200, 6), .0008, .12), 0, .5), (low_thud(gen, 92, .16), 0, .35)])
        s.at(clunk, t, az, d, 18, .8 + .06 * i)
        t += gen.uniform(.30, .40)
    k = 2.4
    f = np.interp(np.linspace(0, 1, n_of(k)), [0, .35, 1], [100, 78, 38])
    hum = sum(dsp.osc(f * h) / h ** 1.1 for h in (1, 2, 3, 4, 6, 8))
    s.at(level(dsp.shape(np.tanh(hum), dsp.env([(0, .6), (.5, 1), (k, 0)], k, "cos"))), .3, 5, 5, 25, .45)
    fan = clip(395881, 7.0, 10.2, 70, 6000)
    fan = dsp.shape(level(fan), dsp.env([(0, 0), (.25, 1), (3.2, 0)], 3.2, "cos"))
    s.at(fan, .5, -120, 6, 20, .4)
    return s.done(1.0)


@sfx("anomaly.cola", "event", 2, level=-10, vary=(.02, .05))
def cola(gen, take):
    """Very high up, somebody kicks a can. It goes on rolling."""
    c, a, b = [(322430, .77, 1.02), (119460, .06, .32)][take]
    hit = seg(c, a, b, 260, None, 6)
    roll = made("foley.colaRattle", take)
    x = dsp.mix(2.0, [(hit, 0, 1), (level(dsp.modal([(890, 1, .12), (1730, .8, .1), (2950, .6, .08), (4700, .3, .05)], .3, gen)) * .5, 0, 1), (dsp.fade(roll, .05, .5), .28, .38)])
    d, t = far(x, "out", 17, el=0, blocked=.15, wet=1.6)
    s = Scene(3.4, "out", 0)
    s._put(space.head(d, [25, -30][take], 62), 0, 1)
    s.add(t, 0, 1)
    return s.done(.8)


@sfx("anomaly.cup", "event", 3, level=-4, vary=(.02, .05))
def cup(gen, take):
    """A steel cup rocking on a sill four floors up, lid against rim."""
    from recipes.foley import cup_ring
    s = Scene(2.2, "out", 1.2)
    t = .02
    for i in range(7):
        r = dsp.fade(level(cup_ring(gen, .6, gen.uniform(720, 760), 1.0)), 0, .3)
        tick = seg(406717 if i % 2 else 392070, .415 if i % 2 else [.845, 1.255, 1.55][i % 3], .5 if i % 2 else [.92, 1.33, 1.63][i % 3], 900, None, 6)
        x = dsp.mix(.7, [(tick, 0, .8), (r, .0008, .55)])
        s.at(x, t, [18, -20, 10][take], 13, 58, [1, .7, .85, .5, .7, .4, .55][i])
        t += .9 / 7 * gen.uniform(.7, 1.3)
    return s.done(.7)
