"""Death. Every one is the last moment of a particular scene, staged around the head; the pictures are cut
to the times written here. One low blow (`base`) lies under all of them."""
import numpy as np

import dsp
import space
import speech
from dsp import db, n_of
from material import clip, level, pick, voice
from recipes.anomaly import bones, flutter
from recipes.common import Scene, buzz, cloth, low_thud, made, ring, seg, sheet_metal, sub_hit, warp
from recipes.event import tower
from recipes.threat import beat, exhale, gasp
from registry import sfx


def drop(gen, f0, f1, sec, drive=1.3):
    """A pressure that sinks out of hearing, with enough grit to be there on small speakers."""
    f = dsp.env([(0, f0), (sec * .4, f0 * .62 + f1 * .38), (sec, f1)], sec, "exp")
    x = dsp.osc(f) + .45 * dsp.osc(f * 2.01) + .24 * dsp.osc(f * 3.02) + .1 * dsp.osc(f * 5.05)
    return level(dsp.shape(dsp.soften(x * 1.2, drive), dsp.env([(0, 0), (.006, 1), (sec * .5, .45), (sec, 0)], sec, "cos")))


def room_air(gen, sec, g, low=60, high=900, beta=1.2):
    a = np.stack([dsp.bp(dsp.pink(sec, gen, beta), low, high) for _ in range(2)], 1)
    return a / dsp.rms(a) * .1 * g


@sfx("death.base", "death", 2, level=-3, vary=(.02, .04))
def base(gen, take):
    """The blow under every death: a wall struck far below, two strings of metal letting go."""
    sec = 3.0
    s = Scene(sec, "void", .9)
    c, a = [(369075, .02), (369073, .02)][take]
    s.add(level(dsp.resample(dsp.fade(clip(c, a, a + .7, 30, 2400), .0008, .3), .5)), 0, .75)
    s.add(drop(gen, 58, 23, 2.6), 0, .8)
    m = level(clip([10358, 172407][take], [.5, 1.0][take], [2.4, 2.9][take], 300, 8000))
    for r0, r1, az, g in ((1.25, .74, -70, .30), (1.33, .79, 75, .26)):
        v = dsp.varispeed(m, np.linspace(r0, r1, n_of(1.5)))[:n_of(1.4)]
        s.at(dsp.shape(v, dsp.env([(0, 0), (.02, 1), (.5, .5), (1.4, 0)], 1.4, "cos")[:len(v)]), .01, az, 4, 5, g, wet=1.4)
    s.add(room_air(gen, 2.6, .14) * dsp.env([(0, 0), (.05, 1), (2.6, 0)], 2.6, "cos")[:, None], 0)
    return s.done(1.0)


@sfx("death.generic", "death", 2, vary=(.03, .05))
def generic(gen, take):
    s = Scene(2.6, "hall", .7)
    s.add(gasp(gen, take), 0, .5)
    s.add(drop(gen, 74, 25, 2.0), .04, .9)
    s.add(level(dsp.resample(seg(133282, .22, .7, 30, 2000), .7)), .05, .8)
    s.add(beat(gen, 1, .7, .17, .5), .85, .5)
    return s.done(.7)


# ---- water ----

def deep_water(gen, sec):
    """Heard from under the surface: everything high is gone, the rest is inside the skull."""
    x = np.stack([dsp.lp(dsp.texture(clip(55246, 2 + 7 * i, 8 + 7 * i, 50, 3000), sec, .5, gen, 3), 700, 3) for i in range(2)], 1)
    return x / dsp.rms(x) * .1


@sfx("death.drown", "death", 1, vary=(.02, .04))
def drown(gen, take):
    """Under. The rain goes on up there, the last air comes out past the ears."""
    sec = 3.6
    s = Scene(sec, "tiles", .4)
    plunge = level(dsp.resample(clip([166953, 166959][take], 0, .5, 60), .62))
    s.add(plunge, 0, .85)
    s.add(low_thud(gen, 60, .4) * 5, 0, .7)
    w = deep_water(gen, sec)
    s.add(w * dsp.env([(0, 0), (.25, 1), (2.6, .8), (sec, 0)], sec, "cos")[:, None], 0, .55)
    c, a = [(411761, 7.6), (420869, 1.6)][take]
    air = dsp.lp(dsp.resample(clip(c, a, a + 3, 120, 5000), .72), 1500, 2)
    n = len(air) / dsp.SR
    s.path(level(dsp.shape(air, dsp.env([(0, 0), (.1, 1), (1.4, .8), (2.4, .35), (n, 0)], n, "cos"))), .12, [(0, -40), (n, 50)], [(0, .3), (n, .8)], [(0, -20), (n, 70)], .5, 0)
    for i in range(12):
        t = .3 + 2.4 * (i / 12) ** .8
        s.ear(level(dsp.lp(dsp.bubble(gen, gen.uniform(220, 620), 1.6), 1200)), t, gen.choice([-1, 1]) * gen.uniform(30, 120), .16, 20 + 40 * i / 12, gen.uniform(.2, .5) * (1 - i / 18), 0)
    s.add(beat(gen, 1, .75, .17), .9, .45)
    s.add(beat(gen, .9, .6, .19), 1.9, .35)
    return s.done(1.0)


@sfx("death.water", "death", 1, vary=(.02, .04))
def water(gen, take):
    """Drops, then more drops, then there is no more between them."""
    s = Scene(3.6, "tiles", .9)
    for i in range(16):
        t = 2.0 * (i / 16) ** .6
        s.at(made("world.drip", (i + take) % 5), t, gen.uniform(-70, 70), 2.4 - 1.6 * i / 16, gen.uniform(-40, 30), .35 + .03 * i)
    x = level(dsp.resample(clip([166959, 166953][take], 0, .5, 60), .6))
    s.add(x, 1.9, 1.0)
    s.add(deep_water(gen, 1.7) * dsp.env([(0, 0), (.15, 1), (1.7, 0)], 1.7, "cos")[:, None], 1.9, .6)
    return s.done(.8)


# ---- wings, circles, voices ----

@sfx("death.swarm", "death", 1, vary=(.02, .05))
def swarm(gen, take):
    """They land. Lids, ears, mouth."""
    sec = 3.0
    s = Scene(sec, "hall", .4)
    for i in range(26):
        t = gen.uniform(0, 1.9)
        s.at(flutter(gen, gen.uniform(.3, .8), gen.uniform(26, 48)), t, (i % 9 - 4) * 38, 1.6, [0, 30][i % 2], .07 + .07 * t)
    for i in range(14):
        t = 2.0 * (i / 14) ** .7
        n = gen.uniform(.35, .8)
        s.ear(flutter(gen, n, gen.uniform(28, 46)), t, gen.choice([-1, 1]) * gen.uniform(12, 110), gen.uniform(.095, .15), gen.uniform(-20, 40), .10 + .13 * t, .05)
        s.ear(low_thud(gen, 190, .08), t + .04, gen.choice([-1, 1]) * gen.uniform(20, 90), .12, 10, .5, 0)
    s.add(room_air(gen, 2.3, .4, 90, 420) * (np.linspace(.1, 1, n_of(2.3)) ** 2 * dsp.env([(0, 1), (2.24, 1), (2.3, 0)], 2.3))[:, None], 0)
    s.add(gasp(gen, take), 1.75, .4)
    return s.done(.5)


@sfx("death.ring", "death", 1, vary=(.01, .03))
def ritual(gen, take):
    """The circle closes: a bell at .40 s, and the voices on one breath around it."""
    sec = 5.0
    s = Scene(sec, "room", 1.2)
    e = dsp.env([(0, 0), (.25, .7), (.42, 1), (2.9, .85), (3.4, 0), (sec, 0)], sec, "cos")
    for i in range(8):
        v = speech.blur(voice(f"roll_{(i + take * 3) % 8}"), gen, sec, .36, 2.2, .35, 12)
        v = dsp.pitch(v, -7 - 1.8 * (i % 3) + gen.uniform(-.2, .2), 2048)[:n_of(sec)]
        v = dsp.lp(dsp.shape(dsp.hp(v, 80), (.6 + .4 * dsp.slow(sec, gen, 1.6, 0, 1)) * e), 2300, 1)
        s.at(level(v), 0, -157 + 45 * i, 1.7, -6, .30)
    s.at(tower(gen, take, 196, 4.4, .55), .403, 0, 2.0, 10, .95)
    s.add(sub_hit(49, 41, 2.4), .403, .5)
    return s.done(1.2)


@sfx("death.neck", "death", 1, vary=(.02, .05))
def neck(gen, take):
    """Joint after joint, closer and higher, over the bars of the fence."""
    sec = 3.6
    s = Scene(sec, "out", .8)
    b = bones()
    side = [1, -1][take]
    for i in range(10):
        t = .02 + .24 * i
        s.at(dsp.resample(pick(b, i * 2 + take), .52 + .035 * i), t, side * (30 - 3 * i), max(.4, 3.4 - .33 * i), 2 + 6 * i, .5 + .05 * i, wet=.6)
        s.at(low_thud(gen, 170 - 7 * i, .1), t, side * (30 - 3 * i), max(.4, 3.4 - .33 * i), 2 + 6 * i, .7)
    bars = dsp.varispeed(clip(172407, .5, 3.2, 90, 6000, 10), np.linspace(.42, .78, n_of(3.4)))[:n_of(2.8)]
    s.at(dsp.fade(level(bars), .4, .5), .3, side * 24, 3, 12, .42)
    s.ear(exhale(gen, 3 + take, .4, 1.2, -4), 2.35, side * 40, .16, 55, .55, .1)
    return s.done(.8)


@sfx("death.laugh", "death", 1, vary=(.02, .05))
def laugh(gen, take):
    """All of them laugh, higher and quicker; and all of them stop."""
    sec = 3.4
    s = Scene(sec, "room", .9)
    src = [level(dsp.denoise(clip(c, a, b, 170, 11000), 10)) for c, a, b in ((367493, 1.13, 1.80), (346903, 2.38, 3.00), (427718, .18, .72), (405613, .66, 1.9), (346903, 4.12, 4.88))]
    e_end = 2.18
    for i in range(9):
        t = .24 * i
        x = dsp.pitch(src[(i + take) % 5], -3 + .75 * i)
        x = x[:n_of(max(.08, e_end - t))]
        s.at(dsp.fade(x, .01, .012), t, [-60, 70, 160, -150, 30, -100, 110, -20, 180][i], [2.4, 2, 1.8, 1.6, 1.4, 1.2, 1.0, .9, .8][i], 0, .45 + .06 * i)
    low = dsp.pitch(src[(take + 2) % 5], -12)[:n_of(.9)]
    s.ear(dsp.fade(low, .1, .012), e_end - len(low) / dsp.SR, [150, -150][take], .11, 0, .7, .05)
    s.ear(exhale(gen, take, .3, 1.0, -1), 2.55, [152, -152][take], .10, 0, .3, .05)
    return s.done(.4)


@sfx("death.bell", "death", 1, vary=(.005, .03))
def bell(gen, take):
    """It has come down from the tower."""
    sec = 6.4
    s = Scene(sec, "hall", 1.0)
    a = dsp.fade(tower(gen, 0, 110, 5.2, .7), 0, 1.5)
    s.at(dsp.lp(a, 2600), 0, 20, 8, 25, .75, wet=1.3)
    s.add(a, 1.4, .85)
    s.add(dsp.fade(tower(dsp.rng("b", 1), 1, 110.7, 5.0, .7), 0, 1.5), 1.4, .5, .4)
    s.add(sub_hit(55, 33, 3.0), 1.4, .75)
    return s.done(1.8)


def through_radio(name, gen, g=1.0):
    v = dsp.trim(voice(name), -40)
    v = speech.speaker(v, 420, 3200, 3.2)
    return level(v) * db(g)


@sfx("death.voice", "death", 1, vary=(.01, .04))
def on_air(gen, take):
    """Between two stations, somebody."""
    sec = 3.6
    v = through_radio(["scrap_b", "scrap_c"][take], gen)[:n_of(2.6)]
    n = speech.static(sec, gen, 2.4)
    h = speech.heterodyne(sec, gen, 700, 1900)
    gate = dsp.env([(0, 0), (.004, 1), (1.6, .8), (2.2, .35), (2.9, .3), (2.92, 0), (sec, 0)], sec)
    s = Scene(sec, "room", .5)
    x = dsp.mix(sec, [(dsp.shape(level(n), gate), 0, .45), (dsp.shape(level(h), gate), 0, .12), (dsp.fade(v, .02, .02), .2, 1)])
    s.at(x, 0, -14, 1.0, -10, 1.0)
    s.at(low_thud(gen, 90, .3) * 2, 2.92, -14, 1.0, -10, .8)
    return s.done(.5)


@sfx("death.names", "death", 1, vary=(.01, .04))
def names(gen, take):
    """Twelve voices call the register at once, from the left row to the right."""
    s = Scene(3.4, "room", 1.0)
    for i in range(12):
        v = dsp.trim(voice(f"roll_{(i * 3 + take) % 8}"), -38)
        v = dsp.pitch(v, [-2, 1, -4, 2, 0, -5, 3, -1, -3, 1, -6, 0][i])
        s.at(level(v)[:n_of(1.6)], .12 * i, -75 + 150 * i / 11, 1.8 - .08 * i, 2, .34 + .02 * i)
    s.ear(level(speech.whisper(dsp.trim(voice(["call_a", "call_b"][take]), -40), gen)), 1.75, [150, -150][take], .09, 0, .8, .05)
    return s.done(.5)


@sfx("death.misread", "death", 1, vary=(.01, .03))
def misread(gen, take):
    """The microphone begins to ring; then the loudspeaker reads what was never on the sheet."""
    sec = 5.0
    v = level(speech.speaker(dsp.pitch(dsp.trim(voice("reader"), -40), -2.5), 260, 4200, 3.0))
    n = len(v) / dsp.SR
    fb = clip(249191, .2, 3.8, 300, 9000)
    fb = level(dsp.pad_to(fb, 3.4))
    s = Scene(sec, "room", 1.0)
    for az, d, g in ((-32, 2.6, 1.0), (150, 4.5, .35)):
        s.at(dsp.shape(fb, dsp.env([(0, 0), (.5, .35), (1.05, 1), (1.2, .30), (2.6, .2), (3.4, 0)], 3.4, "cos")), 0, az, d, 20, .45 * g)
        s.at(v, 1.4, az, d, 20, .95 * g)
    s.at(dsp.mix(.5, [(low_thud(gen, 70, .4) * 4, 0, 1), (seg(369078, .05, .4, 40, 2000), 0, .6)]), 1.1, -32, 2.6, 20, .9)
    st = speech.static(sec - 1.4, gen, 2.0)
    m = sec - 1.4
    s.at(dsp.shape(level(st), dsp.env([(0, 0), (.01, .8), (.3, .25), (n, .3), (n + .25, .9), (n + .5, .9), (n + .52, 0), (m, 0)], m)), 1.4, -32, 2.6, 20, .30)
    return s.done(.5)


# ---- steps ----

@sfx("death.follow", "death", 1, vary=(.0, .03))
def follow(gen, take):
    """Seven pairs of feet come down together, on every half second."""
    sec = 4.6
    s = Scene(sec, "out", .8)
    for i in range(8):
        for j in range(7):
            x = made(["step.road", "step.track", "step.grass"][(j + i) % 3], (i + j * 2 + take) % 8)
            s.at(dsp.resample(x, .86 + .045 * j), .5 * i + (0 if j == 0 else gen.uniform(0, .034)), 180 + (j - 3) * 26, 2.6 - .19 * i, -28, .42)
        s.at(cloth(.36, gen, -4), max(0, .5 * i - .14), 180, 2.6 - .19 * i, -5, .5)
        s.at(low_thud(gen, 72, .22) * 2, .5 * i, 180, 2.6 - .19 * i, -28, .22)
    return s.done(.6)


@sfx("death.loop", "death", 1, vary=(.0, .03))
def loop_(gen, take):
    """The same step, the same corridor, quicker and nearer."""
    sec = 3.6
    s = Scene(sec, "hall", 1.0)
    # a walk that turns into a run: two feet, the coat, and at the end the breath of whoever it is
    t = [0, .45, .81, 1.11, 1.37, 1.59, 1.79, 1.98]
    for i, at in enumerate(t):
        d = max(.8, 6.2 - .78 * i)
        s.at(made("step.tile", (i % 2) * 3 + take), at, 176 + 8 * (i % 2), d, -20, .5 + .07 * i)
        s.at(cloth(.3, gen, -8), max(0, at - .12), 180, d, -5, .3 + .06 * i)
    s.ear(exhale(gen, 1 + take, .12, .30), 1.80, [165, -165][take], .3, 0, .22, .1)
    s.at(made("foley.doorClose", take), 2.14, 0, 1.6, 0, .9)
    s.add(sub_hit(60, 32, 1.2), 2.256, .45)
    return s.done(.8)


@sfx("death.twin", "death", 1, vary=(.0, .02))
def twin(gen, take):
    """Two people walk as one, .09 s apart. The second one is behind the skin."""
    sec = 3.6
    s = Scene(sec, "out", .7)
    for i in range(6):
        x = made("step.roof", (i + take) % 8)
        s.at(x, .5 * i, 0, 1.3, -70, .75)
        s.at(dsp.resample(x, .985), .5 * i + .09, 176, 1.5 - .16 * i, -50, .75 + .04 * i)
    s.ear(exhale(gen, take + 2, .3, 1.2), 1.7, [156, -156][take], .10, 0, .4, .05)
    return s.done(.6)


@sfx("death.shadow", "death", 1, vary=(.02, .04))
def shadow(gen, take):
    """Steps in the garage that do not limp until you listen; then a breath from above."""
    s = Scene(3.6, "garage", 1.0)
    t = .0
    for i in range(6):
        x = made("step.garage", (i + take * 2) % 8)
        s.at(x if i % 2 == 0 else dsp.lp(x, 1500), t, 170 - 6 * i, 6.0 - .85 * i, -15, .6 + .05 * i)
        t += .4 if i % 2 == 0 else .32
    s.ear(exhale(gen, 4 + take, .35, 1.4, -5), 1.62, [20, -20][take], .22, 75, .9, .4)
    s.at(dsp.fade(level(dsp.lp(dsp.resample(clip(172407, 1.0, 2.2, 60, 3000), .3), 420)), .3, .8), 1.5, 0, 2.2, 80, .55)
    return s.done(.8)


@sfx("death.lamps", "death", 1, vary=(.02, .04))
def lamps(gen, take):
    """The tubes burst one after the other, towards here. The last one falls."""
    s = Scene(3.6, "hall", 1.0)
    pops = [(378289, 1.43, 1.75), (171998, .27, .62), (51734, .55, .95), (126465, 1.05, 1.5)]
    for i in range(8):
        c, a, b = pops[(i + take) % 4]
        x = warp(seg(c, a, b, 120, None, 6), gen, .12)
        d = 14 - 1.75 * i
        s.at(x, .18 * i, -60 + 17 * i, max(1.2, d), 10 + 6 * i, .5 + .06 * i)
        s.at(low_thud(gen, 120, .1), .18 * i, -60 + 17 * i, max(1.2, d), 10 + 6 * i, .8)
    s.at(seg(401619, .04, 1.1, 60), 1.6, 20, 1.1, 10, 1.15)
    s.at(seg(405761, .15, .9, 90, 7000), 1.6, 20, 1.1, -30, .7)
    s.add(sub_hit(64, 30, 1.4), 1.6, .5)
    s.at(level(buzz(1.4, gen, 100, 1.0)) * dsp.env([(0, 1), (1.2, 1), (1.4, 0)], 1.4), .0, 8, 6, 30, .14)
    return s.done(.8)


# ---- looked at ----

def glass_note(gen, sec, f0, f1, take=0):
    """A wet finger on the rim: the pane begins to sing."""
    x = clip([256222, 202778][take % 2], .8, 3.6, 300, 9000, 8)
    return level(dsp.varispeed(x, np.linspace(f0, f1, n_of(sec * 1.2)))[:n_of(sec)])


@sfx("death.gaze", "death", 1, vary=(.02, .04))
def gaze(gen, take):
    """A palm on the pane, dragged down; the glass sings, and gives."""
    sec = 3.0
    s = Scene(sec, "room", .9)
    az = [18, -18][take]
    s.at(dsp.mix(.4, [(seg(376308, .0, .35, 50, 3000), 0, 1), (seg(166970, .0, .12, 300, None, 6), 0, .4)]), .0, az, .9, 0, .9)
    skin = level(dsp.stick_slip(1.1, gen, [430, 390, 410], np.interp(np.linspace(0, 1, n_of(1.1)), [0, .3, .8, 1], [.2, 1, .8, 0]), [(820, 1, 14), (1640, .8, 18), (2470, .6, 20), (4100, .3, 22)]))
    s.at(dsp.fade(skin, .05, .1), .18, az, .8, -10, .32)
    for r, a2, g in ((1.0, -30, .4), (1.06, 34, .36)):
        s.at(dsp.shape(glass_note(gen, 1.6, .8 * r, 1.5 * r, take), dsp.env([(0, 0), (1.1, 1), (1.4, 1), (1.42, 0), (1.6, 0)], 1.6, "cos")), 0, a2, 1.2, 0, g)
    s.at(seg(389793, .77, 1.15, 200, None, 4), 1.4, az, .7, 0, 1.0)
    s.add(sub_hit(66, 30, 1.3), 1.4, .5)
    s.ear(exhale(gen, take, .3, 1.0, -2), 1.75, az, .2, 0, .4, .1)
    return s.done(.5)


@sfx("death.stare", "death", 1, vary=(.02, .04))
def stare(gen, take):
    """Thirty people turn round. This time they stand up as well."""
    s = Scene(3.0, "room", .9)
    for i in range(30):
        row, col = divmod(i, 6)
        x, z = (col - 2.5) * 1.1, 1.2 + row * 1.1
        az, d = np.degrees(np.arctan2(x, z)), np.hypot(x, z)
        s.at(cloth(gen.uniform(.24, .4), gen, gen.uniform(-4, 0)), .10 + gen.uniform(0, .08), round(az / 8) * 8, round(d * 2) / 2, -6, .30)
    for i in range(7):
        a, b = [(3.92, 4.10), (15.72, 15.95), (17.92, 18.1), (.48, .75)][i % 4]
        s.at(dsp.fade(seg(188204, a, b, 120, 7000, 8), .01, .06), .60 + gen.uniform(0, .24), (i - 3) * 22, 2 + i % 3, -20, .5)
    s.add(drop(gen, 66, 40, 2.0), .8, .7)
    s.ear(exhale(gen, take + 1, .3, 1.2, -1), 1.3, [170, -170][take], .1, 0, .35, .05)
    return s.done(.7)


@sfx("death.face", "death", 1, vary=(.02, .04))
def face(gen, take):
    """An inhalation that does not end, right in front; and then nothing is let out."""
    s = Scene(2.8, "hall", .6)
    x = gasp(gen, take + 1)
    s.ear(x, max(0, .35 - .1), 0, .16, 0, 1.0, .2)
    s.ear(dsp.pitch(x, -5), max(0, .35 - .1), 8, .14, 0, .7, .1)
    s.add(drop(gen, 64, 36, 2.0), .6, .9)
    m = dsp.lp(dsp.resample(clip(10358, 1.0, 2.2, 150, 5000), .7), 1400)
    s.at(dsp.fade(level(m), .008, .9)[:n_of(1.6)], .6, 180, 1.6, 10, .16)
    return s.done(.8)


@sfx("death.vignette", "death", 1, vary=(.02, .04))
def vignette(gen, take):
    """Breath behind the back, five times, each one nearer, until it is one's own."""
    s = Scene(3.4, "hall", .6)
    for i in range(5):
        s.ear(exhale(gen, i + take, .2, .7, -1.5 + .4 * i), .42 * i, [170, -165, 150, -140, 0][i], [.7, .5, .34, .2, .11][i], 0, .30 + .13 * i, .4 - .07 * i)
    s.add(room_air(gen, 3.2, .4, 40, 260) * dsp.env([(0, 0), (1.9, 1), (3.2, 0)], 3.2, "cos")[:, None], 0)
    s.add(beat(gen, 1, .7, .16, .6), 1.95, .6)
    s.add(beat(gen, .8, .5, .2, .3), 2.75, .4)
    return s.done(.6)


# ---- hands ----

@sfx("death.grip", "death", 1, vary=(.02, .04))
def grip(gen, take):
    """An arm from behind. The jacket, the shoes on the floor, the breath that cannot."""
    s = Scene(3.0, "hall", .7)
    grab = dsp.mix(.5, [(seg(326954, .0, .25, 70, 6000), 0, .8), (low_thud(gen, 105, .25) * 1.5, 0, 1), (cloth(.35, gen, 0), 0, 1)])
    s.ear(grab, 0, [140, -140][take], .18, -25, 1.0, .3)
    s.add(sub_hit(80, 40, .7), 0, .4)
    for i in range(6):
        t = .3 + .2 * i + gen.uniform(-.03, .03)
        s.ear(cloth(.26, gen, 0), t, gen.choice([-1, 1]) * gen.uniform(60, 150), .22, -40, .7, .2)
        if i % 2:
            s.at(dsp.fade(made("step.squeak", i % 5), .002, .03), t + .05, gen.uniform(-30, 30), 1.4, -70, .4)
            s.at(made("step.tile", i), t + .04, gen.uniform(-30, 30), 1.4, -70, .45)
    for i in range(3):
        g = gasp(gen, i + take)[:n_of(.24)]
        s.add(dsp.fade(g, .01, .02), .4 + .4 * i, .6 - .1 * i)
    s.add(beat(gen, 1.1, .85, .14, 1), 1.55, .6)
    s.add(beat(gen, 1.1, .85, .14, 1), 2.0, .5)
    return s.done(.7)


@sfx("death.hand", "death", 1, vary=(.02, .04))
def hand(gen, take):
    """It drags itself up; the palm comes down beside the head."""
    s = Scene(2.8, "cabin", .8)
    az = [150, -150][take]
    drag = dsp.scrape(.7, gen, [.1, .6, 1, .7, .3], [(410, 1, 5), (960, .8, 7), (2300, .5, 8)], 1.1, .4)
    s.path(dsp.fade(level(drag), .05, .1), .15, [(0, az), (.7, az * .8)], [(0, 1.0), (.7, .35)], [(0, -40), (.7, -10)], .5, .4)
    slap = dsp.mix(.6, [(level(dsp.resample(clip([166970, 166963][take], 0, .25, 60), .75)), 0, 1), (seg(133282, .22, .45, 40, 1500), 0, .8), (level(sheet_metal(gen, .5, 92)), 0, .5)])
    s.ear(slap, .9, az * .75, .3, 0, 1.0, .5)
    s.add(drop(gen, 70, 34, 1.6), 1.05, .55)
    for i in range(3):
        s.ear(dsp.fade(level(dsp.scrape(.22, gen, [.2, .9, .3], [(2600, 1, 9), (4300, .7, 10)], 1, .2)), .01, .05), 1.35 + .16 * i, az * .7, .22, 5, .28, .2)
    return s.done(.6)


@sfx("death.slit", "death", 1, vary=(.02, .04))
def slit(gen, take):
    """The door opens the width of an eye."""
    sec = 3.4
    s = Scene(sec, "hall", 1.0)
    c, a, b = [(214873, .5, 1.3), (104098, .6, 1.7)][take]
    x = clip(c, a, b, 120, 9000, 12)
    x = dsp.varispeed(x, dsp.env([(0, .75), (.6, .35), (1.4, .55), (2.2, .28)], 2.4))[:n_of(2.2)]
    s.at(dsp.fade(level(x), .02, .15), 0, [28, -28][take], 1.5, 5, .8)
    s.at(seg(72676, .04, .3, 200, None, 6), 0, [28, -28][take], 1.5, -5, .5)
    draught = clip(361414, 2.0, 5.2, 200, 7000)
    s.at(dsp.shape(level(draught), dsp.env([(0, 0), (1.6, .8), (2.3, 1), (3.2, 0)], 3.2, "cos")), .1, [28, -28][take], 1.4, 0, .35)
    s.ear(exhale(gen, 2 + take, .4, 1.3, -3), 1.9, [24, -24][take], .3, 5, .55, .3)
    return s.done(.7)


@sfx("death.trash", "death", 1, vary=(.02, .04))
def trash(gen, take):
    """From inside the bin: the lid, the wheels over the edge, the lid again, held."""
    s = Scene(3.6, "locker", .9)
    def lid(k, f=.62):
        x = dsp.mix(.8, [(seg([405761, 389685][(take + k) % 2], .15 if (take + k) % 2 == 0 else .0, .75, 60, 6000), 0, .7), (level(sheet_metal(gen, .6, 86)), 0, .7), (low_thud(gen, 74, .3) * 1.6, 0, 1)])
        return dsp.lp(dsp.resample(x, f + .1 * k), 3800, 1)
    s.at(lid(0), .3, 0, .5, 70, .9)
    bag = clip(178846, 6.0, 8.8, 120, 9000)
    for i in range(6):
        a = gen.uniform(0, 2.2)
        s.ear(dsp.fade(level(cut_(bag, a, .4)), .03, .12), .5 + .4 * i, gen.choice([-1, 1]) * gen.uniform(40, 150), .16, gen.uniform(-40, 20), .3, 0)
    s.add(dsp.mix(.7, [(low_thud(gen, 62, .5) * 3, 0, 1), (seg(369088, .02, .4, 50, 1600), 0, .6)]), 1.35, .8)
    s.at(lid(1), 2.0, 0, .45, 75, 1.1)
    s.at(lid(2, .8), 2.35, 0, .45, 75, .8)
    s.add(room_air(gen, 1.2, .3, 40, 200) * dsp.env([(0, 0), (.1, 1), (1.2, 0)], 1.2, "cos")[:, None], 2.36)
    return s.done(.5)


def cut_(x, a, n):
    i = n_of(a)
    return x[i:i + n_of(n)]


# ---- things that break ----

@sfx("death.shatter", "death", 1, vary=(.02, .04))
def shatter(gen, take):
    """The windscreen: one crack, the whole sheet, and crumbs for a long time."""
    s = Scene(3.4, "cabin", .7)
    c, a = [(389793, .12), (173611, .04)][take]
    s.at(seg(c, a, a + .5, 60), 0, 0, .8, 5, 1.0)
    s.at(level(dsp.resample(seg(133282, .22, .8, 30, 3000), .6)), 0, 0, .8, 0, .9)
    s.add(sub_hit(74, 28, 1.3), 0, .7)
    glass = dsp.split(clip(430702, 0, None, 700, None, 6), length=.16, thr_db=8, rel_db=30, gap=.04) or [seg(401619, .3, .5, 900)]
    t = .06
    for i in range(34):
        s.at(level(warp(pick(glass, i * 5 + take), gen, .2)), t, gen.uniform(-70, 70), gen.uniform(.5, 1.1), gen.uniform(-50, 10), .34 * .93 ** i)
        t += gen.uniform(.015, .05) * (1 + i * .10)
    return s.done(.6)


@sfx("death.freeze", "death", 1, vary=(.02, .04))
def freeze(gen, take):
    """Frost goes over everything at once, and then the ice carries weight."""
    sec = 3.2
    s = Scene(sec, "cold", 1.0)
    ice = dsp.split(clip(263931, .15, 3.0, 900, None, 6), length=.09, thr_db=7, rel_db=28, gap=.04)
    for i in range(30):
        t = 1.5 * (i / 30) ** 1.2
        s.at(level(warp(pick(ice, i * 3 + take), gen, .2)), t, gen.uniform(-170, 170), gen.uniform(.3, 1.6), gen.uniform(-40, 40), .16 + .012 * i)
    crack = level(dsp.resample(seg(263931, .17, .9, 60), .33))
    s.at(crack, 1.45, 10, 1.4, -40, .95)
    s.add(drop(gen, 60, 34, 1.6), 1.45, .55)
    v = clip(407028, 3.0, 6.2, 250, 6000)
    s.add(space.wash(dsp.shape(level(v), dsp.env([(0, 0), (1.3, 1), (sec, 0)], sec, "cos")), "cold", 1.2), 0, .3)
    s.add(gasp(gen, take), 1.0, .35)
    return s.done(.8)


@sfx("death.squeeze", "death", 1, vary=(.02, .04))
def squeeze(gen, take):
    """The brick walls take the last hand's breadth."""
    sec = 3.6
    s = Scene(sec, "locker", 1.0)
    for az, r in ((-85, .30), (85, .27)):
        g = dsp.resample(clip(188204, 1.4 + take, 3.4 + take, 60, 7000, 6), r)
        g = dsp.lp(dsp.flat(dsp.pad_to(g, 2.7), .5, .7), 1100)[:n_of(2.7)]
        s.at(dsp.shape(level(g), dsp.env([(0, 0), (.4, .7), (2.5, 1), (2.7, 0)], 2.7, "cos")), 0, az, .5, 0, .62)
    s.add(level(dsp.shape(dsp.soften(dsp.osc(dsp.env([(0, 34), (2.7, 47)], 2.7)) * 1.8, 1.4), dsp.env([(0, 0), (1.0, .7), (2.6, 1), (2.7, 0)], 2.7, "cos"))), 0, .45)
    for i in range(5):
        c, a = [(367622, .0), (366086, .7), (367622, .64), (378292, .69), (160828, .40)][(i + take) % 5]
        s.at(dsp.fade(level(dsp.resample(clip(c, a, a + .4, 60, 7000), .6)), .003, .2), .8 + .35 * i, [-80, 80, -60, 70, 0][i], .4, 0, .5 + .08 * i)
    s.add(exhale(gen, 5 + take, .3, .9), 1.9, .5)
    s.add(low_thud(gen, 50, .6) * 5, 2.68, .9)
    return s.done(.6)


@sfx("death.floor", "death", 1, vary=(.02, .04))
def floor(gen, take):
    """Something small, from four floors up. It is heard coming."""
    sec = 3.4
    s = Scene(sec, "out", .9)
    x = made("foley.cupFall", take)[:n_of(1.12)]
    s.path(dsp.fade(x, .02, .006), 0, 6, [(0, 9), (1.12, .4)], 82, .18, 0)
    s.at(made("foley.cupHit", take), 1.15, 6, .7, 40, 1.0)
    s.add(level(dsp.resample(seg(133282, .22, .7, 30, 2600), .7)), 1.15, .8)
    s.add(sub_hit(82, 30, 1.2), 1.15, .55)
    tin = made("distant.tinnitus", 0)[:n_of(2.2)]
    s.add(dsp.fade(tin, .1, 1.4), 1.2, .16)
    for i in range(5):
        s.at(dsp.fade(seg([401619, 389793][i % 2], [.17, .29][i % 2], [.28, .42][i % 2], 900), .001, .04), 1.2 + .06 * i, gen.uniform(-60, 60), 1.2, -50, .35)
    return s.done(1.0)


@sfx("death.chalk", "death", 1, vary=(.02, .04))
def chalk(gen, take):
    """Four strokes through a name; the chalk breaks on the last."""
    from recipes.foley import chalk_strokes
    s = Scene(3.2, "room", 1.0)
    c = [x for x in chalk_strokes() if len(x) > n_of(.2)]
    for i in range(4):
        x = dsp.resample(pick(c, take * 3 + i * 5), .82 - .04 * i)
        s.at(x, .5 * i, [-10, 6, -4, 2][i], 2.2 - .4 * i, 5, .75 + .1 * i)
        s.at(low_thud(gen, 118, .14), .5 * i, 0, 2.2 - .4 * i, 5, .7)
    sq = dsp.fade(level(clip(202778, .45, .95, 900, 11000, 6)), .02, .05)
    s.at(sq, 1.5, 0, .9, 5, .26)
    s.at(seg(231453, .0, .12, 500, None, 4), 1.97, 0, .9, 5, 1.0)
    s.add(sub_hit(60, 34, 1.1), 1.97, .4)
    return s.done(.7)


@sfx("death.deep", "death", 1, vary=(.02, .04))
def deep(gen, take):
    """The draught under the tables rises, and the whole table comes down."""
    sec = 3.8
    s = Scene(sec, "canteen", 1.0)
    w = clip([113173, 113176][take], 3.0, 3.0 + 2.0, 60, 5000)
    w = dsp.shape(dsp.sweep_filter(w, "low", np.linspace(400, 3200, len(w)), .8), dsp.env([(0, 0), (1.6, 1), (1.9, .5), (2.0, 0)], 2.0, "cos"))
    s.at(level(w), 0, -30, 3, 0, .55)
    s.at(level(w[::-1].copy()) * np.linspace(0, 1, len(w)), 0, 140, 3, 0, .3)
    for i in range(6):
        c, a = [(419969, 1.075), (316643, .42), (418520, 2.03), (406717, .41), (419969, 2.1), (316643, 1.665)][(i + take) % 6]
        s.at(dsp.fade(seg(c, a, a + .3, 250, None, 8), .001, .1), .5 + .23 * i, -60 + 24 * i, 2.4, -15, .22 + .05 * i)
    s.add(level(dsp.resample(dsp.fade(clip([332668, 389665][take], [.0, .52][take], [.8, 1.3][take], 28, 3000), .001, .3), .6)), 2.0, 1.0)
    s.at(seg(33919, .0, .9, 120, 8000), 2.0, 20, 2, -10, .55)
    s.add(sub_hit(56, 26, 1.6), 2.0, .7)
    return s.done(1.0)


# ---- the lift and the maze: whole little scenes ----

def door_motor(gen, sec, closing=True):
    """Two steel leaves on a chain."""
    x = clip(413451, 1.3, 1.3 + min(sec, 2.0), 60, 8000) if closing else clip(413450, .85, .85 + min(sec, 2.6), 60, 8000)
    return dsp.fade(level(dsp.pad_to(x, sec)), .03, .08)


def ding(gen, take=0, g=1.0):
    x = dsp.fade(clip(371782, .04, .50, 300, None, 6), .0005, .1)
    y = level(ring([(1318, 1, 1.5), (3630, .35, .7), (7100, .15, .3)], 1.8, gen, .003, .0004))
    return dsp.mix(1.8, [(level(dsp.resample(x, 1318 / 844)), 0, .5), (y, 0, .7)]) * g


@sfx("death.liftdoor", "death", 1, vary=(.005, .02))
def liftdoor(gen, take):
    """The doors come together, somebody runs; fingers. The doors give way. A floor that is not there."""
    sec = 6.2
    s = Scene(sec, "lift", 1.0)
    s.at(door_motor(gen, 1.15), 0, 0, 1.2, 5, .55)
    t = 0.0
    for i in range(5):
        s.at(made("step.tile", i), t, 6, 9.5 - 1.8 * i, -10, .30 + .13 * i, blocked=.5 - .08 * i)
        t += [.30, .26, .22, .18, 0][i]
    s.at(dsp.mix(.5, [(seg(369088, .02, .3, 80, 5000), 0, .7), (level(sheet_metal(gen, .5, 128)), 0, .8), (seg(166963, .0, .12, 300, None, 6), 0, .4)]), 1.17, 0, .9, 5, 1.0)
    for k, tt in enumerate((1.72, 2.17)):
        x = dsp.fade(level(dsp.resample(clip([232896, 334683][k], [1.40, .2][k], [2.0, .8][k], 50, 7000), .72)), .02, .15)
        s.at(x, tt, 0, .8, 0, .85)
        s.at(level(sheet_metal(gen, .5, 96)), tt, 0, .8, 0, .6)
    for tt in (2.9, 2.98, 3.12):
        s.at(made("world.lampFlicker", int(tt * 10) % 4), tt, 0, .9, 85, .6)
    s.add(room_air(gen, 3.0, .3, 40, 240) * dsp.env([(0, 0), (.02, 1), (1.5, .5), (3.0, 0)], 3.0, "cos")[:, None], 3.13)
    s.at(ding(gen), 3.65, 20, .9, 40, .6)
    s.at(door_motor(gen, 1.0), 4.15, 0, 1.2, 5, .55)
    s.at(dsp.mix(.6, [(low_thud(gen, 74, .4) * 2.2, 0, 1), (level(sheet_metal(gen, .5, 110)), 0, .6), (seg(413451, 3.36, 3.7, 60, 7000), 0, .8)]), 5.05, 0, 1.0, 0, .9)
    return s.done(.7)


@sfx("death.crowd", "death", 1, vary=(.005, .02))
def crowd(gen, take):
    """The buzzer is cut short. Nobody else is in here; all of them breathe out."""
    sec = 6.0
    s = Scene(sec, "lift", .9)
    s.at(made("event.liftOverload", 0)[:n_of(.12)], 0, 24, .9, 30, .75)
    for i in range(9):
        s.ear(exhale(gen, [0, 5, 2, 1, 6, 3, 4, 7, 0][i], .3, 1.0, [0, -3, 1, -1, -4, 2, -2, 0, -5][i]), max(0, .85 + .2 * i - .15),
              [158, -120, -170, 96, 172, -142, 120, -90, 180][i], [.4, .34, .3, .24, .2, .17, .14, .12, .1][i], 0, .34 + .05 * i, .3)
    for i in range(4):
        s.ear(cloth(.45, gen, -5), 1.1 + .36 * i, [-120, 100, 170, -160][i], .3, -30, .6, .3)
    for i in range(6):
        s.at(dsp.fade(seg(262510, 7.12, 7.2, 600, None, 6), .0005, .03), 2.2 + .17 * i, 0, 1.0, 45, .35)
    s.at(ding(gen), 3.45, 20, .9, 40, .55)
    s.at(door_motor(gen, 1.5, False), 3.3, 0, 1.2, 5, .6)
    hall = space.wash(level(clip(407013, 1.0, 4.0, 60, 3000)), "hall", 1.5)
    s.add(hall[:n_of(2.6)] * dsp.env([(0, 0), (1.4, 1), (2.6, .3)], 2.6, "cos")[:, None], 3.4, .16)
    return s.done(.7)


@sfx("death.void", "death", 1, vary=(.005, .02))
def void(gen, take):
    """Three steps to a door; it shuts, and the bell is on the other side. The lights go, one by one."""
    sec = 6.25
    s = Scene(sec, "void", 1.0)
    for i, t in enumerate((.08, .42, .86)):
        s.at(made("step.void", i), t, 0, 1.4, -70, .8)
    s.at(made("foley.doorClose", 1), .89, 172, 2.0, 0, 1.0)
    s.at(ding(gen, 0), 1.08, 82, 5, 5, .5, wet=1.5)
    s.at(ding(gen, 0), 1.9, -84, 3.4, 5, .55, wet=1.5)
    for i in range(6):
        s.at(dsp.mix(.3, [(seg(262510, 7.11, 7.2, 200, None, 6), 0, 1), (low_thud(gen, 86, .2), 0, .8)]), 2.2 + .15 * i, [-60, 50, -40, 30, -20, 10][i], 14 - 2.2 * i, 12, .45 + .06 * i)
    s.at(dsp.mix(.4, [(seg(262510, 9.76, 9.95, 60, None, 6), 0, 1), (low_thud(gen, 66, .3) * 2, 0, 1)]), 3.12, 0, 1.4, 60, 1.0)
    s.ear(ding(gen, 0), 3.3, 178, .5, 0, .7, .8)
    s.add(drop(gen, 52, 27, 2.6), 3.3, .5)
    return s.done(1.6)


@sfx("death.abyss", "death", 1, vary=(.005, .02))
def abyss(gen, take):
    """The wind comes up the shaft. Things go past. The torch goes on once. Then the bottom."""
    sec = 5.0
    s = Scene(sec, "void", .8)
    n = 3.06
    for az, c, a in ((-80, 113173, 2.0), (80, 113176, 1.0), (180, 422859, .6)):
        w = clip(c, a, a + n, 50, 9000)
        w = dsp.sweep_filter(level(w), "low", np.linspace(500, 7500, len(w)), .8)
        w = dsp.shape(level(w), dsp.env([(0, 0), (.6, .3), (2.2, .75), (n - .01, 1), (n, 0)], n))
        s._put(space.head(w, az, 0 if az != 180 else -40), 0, .42)
    for t, az in ((1.0, -70), (1.45, 75), (2.35, -60)):
        x = dsp.sweep_filter(dsp.pink(.5, gen, .5), "band", np.linspace(500, 1900, n_of(.5)), 1.1)
        s.path(dsp.shape(level(x), dsp.env([(0, 0), (.24, 1), (.5, 0)], .5, "cos")), t - .2, az, [(0, 1.6), (.24, .2), (.5, 1.8)], [(0, -70), (.24, 0), (.5, 75)], .16, 0)
    s.at(made("foley.torchOn", 0), 2.5, 25, .5, -30, .5)
    s.add(level(dsp.resample(dsp.fade(clip(369075, .02, .8, 30, 2600), .0008, .3), .5)), 3.12, 1.0)
    s.add(seg(133282, .22, .7, 30, 4000), 3.12, .7)
    s.add(sub_hit(58, 25, 1.7), 3.12, .8)
    x = space.wash(low_thud(gen, 60, .4) * 4, "void", 1.8)
    s.add(x, 3.14, .4)
    return s.done(1.0)
