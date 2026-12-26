"""The building on its own, and what may or may not be somebody: single far sounds that fill the
silence. Each far one is baked as (source, building), see common.far."""
import numpy as np

import dsp
import speech
from dsp import db, n_of
from material import clip, level, pick, voice
from recipes.common import buzz, cloth, far, join, low_thud, seg, sheet_metal, sparks, strokes, sub_hit, warp
from registry import sfx


def hits(cid, times, length=.3, low=50, high=None, clean=10):
    return [level(dsp.fade(clip(cid, t - .006, t + length, low, high, clean), .002, length * .5)) for t in times]


# ---- somebody, perhaps ----

@sfx("dread.knock", "distant", 4, vary=(.03, .1), level=3)
def knock(gen, take):
    """Three on a door, down the corridor."""
    h = [hits(412855, (1.57, 1.82, 2.05), .2), hits(151088, (.25, .57, .87), .26), hits(209221, (.78, 1.05, 1.27), .2), hits(412855, (1.82, 2.05, 2.30), .2)][take]
    parts, t = [], 0.0
    for i in range(3):
        g = .9 ** i * gen.uniform(.85, 1)
        parts += [(warp(h[i], gen, .02), t, g), (low_thud(gen, 128, .2), t, g * .25)]
        t += gen.uniform(.30, .36)
    return far(dsp.mix(1.25, parts), "hall", 13, blocked=.25)


@sfx("dread.steps", "distant", 4, vary=(.03, .1), level=12)
def walk_past(gen, take):
    """Leather soles going away along the corridor. The tap of the heel is what carries."""
    s = [dsp.shelf(dsp.shelf(x, 1000, 11), 380, -4, high=False)
         for x in hits(118985, (3.30, 3.94, 4.50, 5.09, 5.71, 2.14, 1.56), .20, 60, 9000)]
    n, t, parts = 5 + take % 3, 0.0, []
    for i in range(n):
        x = level(warp(s[(i * 2 + take) % 7], gen, .04))
        tap = dsp.modal([(1240, 1, .011), (1980, .8, .008), (3150, .5, .006)], .06, gen, spread=.05)
        x = dsp.mix(.24, [(x, 0, 1), (level(tap), .004, .22)])
        parts.append((far(x, "hall", 7 + 1.4 * i, blocked=.03 + .03 * i), t, gen.uniform(.8, 1)))
        t += gen.uniform(.41, .46)
    return join(t + .5, parts)


@sfx("dread.chair", "distant", 3, vary=(.05, .1), level=7)
def chair_above(gen, take):
    """A chair dragged across the floor above, then set down."""
    a, b = [(3.9, 4.62), (15.75, 16.5), (17.9, 18.65)][take]
    drag = level(dsp.fade(clip(188204, a, b, 70, 2600, 8), .1, .06))
    foot = hits(137080, (.24,), .16, 60)[0]
    x = dsp.mix(1.1, [(drag, 0, 1), (foot, .74, 1.1), (low_thud(gen, 74, .25), .74, 1.4), (foot * .5, .84, 1)])
    x = dsp.lp(dsp.shelf(x, 500, -8), 1500, 1)
    return far(x, "room", 3.0, el=62, blocked=.35)


@sfx("dread.whisper", "distant", 4, vary=(.05, .15), level=1, tails=("hall", "room"), tail_takes=2)
def whisper_scrap(gen, take):
    """Someone is saying something. Not a word of it can be made out."""
    w = speech.whisper(voice(["scrap_a", "scrap_c", "scrap_b", "scrap_a"][take]), gen)
    s = [x for x in speech.syllables(w, .06) if len(x) > n_of(.08)]
    t, parts = 0.0, []
    for i in range(6 + take % 3):
        x = pick(s, int(gen.integers(0, len(s))))
        x = x[::-1] if gen.random() < .5 else x
        x = dsp.fade(level(x[:n_of(.3)]), .03, .05)
        parts.append((warp(x, gen, .06), t, gen.uniform(.5, 1)))
        t += gen.uniform(.12, .22)
    return dsp.mix(t + .35, parts)


@sfx("dread.door", "distant", 4, vary=(.05, .1), level=5)
def slow_door(gen, take):
    """A door pushed open slowly, until it meets the wall."""
    c, a = [(214873, .42), (104096, .06), (273466, 1.0), (377814, .55)][take]
    creak = level(dsp.fade(clip(c, a, a + 1.42, 110, 8000, 14), .18, .1))
    stop = hits(137083, (.02,), .3, 50, 3000)[0]
    x = dsp.mix(1.75, [(creak, 0, .8), (stop, 1.36, .7), (low_thud(gen, 92, .25), 1.36, .7)])
    return far(x, "hall", 9, blocked=.15)


@sfx("dread.call", "distant", 3, vary=(.03, .1), level=1)
def far_call(gen, take):
    """Somebody calling out, too far away to tell whom."""
    v = dsp.trim(voice(["call_a", "call_b", "call_a"][take]), -38)
    v = dsp.pitch(dsp.pv(v, 1.45 if take != 1 else 1.7), [-1.0, -2.5, -4.0][take])
    v = dsp.lp(dsp.fade(v[:n_of(1.7)], .12, .5), 2600)
    return far(v, "stair", 9, el=20, blocked=.75, wet=1.3)


@sfx("dread.run", "distant", 3, vary=(.02, .1), level=6)
def run_across(gen, take):
    """Ten quick steps from one side to the other. The voice itself moves (index `path`)."""
    s = hits(235470, (.04, .45, 2.06, 2.43, 2.89, 3.56, 3.85, 4.26), .15, 60, 7000)
    t, parts = 0.0, []
    for i in range(10):
        x = warp(s[(i * 3 + take * 2) % len(s)], gen, .05) * (1.0 if i % 2 else .84)
        parts.append((x, t, gen.uniform(.8, 1)))
        t += gen.uniform(.163, .178)
    return far(dsp.mix(t + .25, parts), "hall", 6, blocked=.12)


@sfx("dread.desk", "distant", 4, vary=(.05, .1), level=2, tails=("hall", "room"), tail_takes=2)
def desk_bump(gen, take):
    """A desk nudged: the knock, then its legs finding the floor again."""
    c, t = [(137085, .07), (338181, .10), (427393, .19), (137085, .60)][take]
    x = hits(c, (t,), .26, 55, 6500)[0]
    rub = level(dsp.fade(clip(188204, 5.0 + take, 5.24 + take, 90, 3000, 8), .05, .12))
    return dsp.mix(.85, [(x, 0, 1), (low_thud(gen, 118), 0, .5), (rub, .1, .34), (x[:n_of(.12)] * .4, .33 + gen.uniform(0, .05), 1)])


@sfx("dread.hum", "distant", 2, vary=(.01, .05), level=-4)
def left_hum(gen, take):
    """The ballast goes on humming in the dark."""
    x = level(clip(433998, 1 + take * 4, 4.5 + take * 4, 70, 1400)) * .7 + level(buzz(3.5, gen, 100, .3)) * .6
    return dsp.shape(dsp.lp(x[:n_of(3.4)], 1300), dsp.env([(0, 0), (.5, 1), (1.6, .8), (3.4, 0)], 3.4, "cos"))


@sfx("dread.radio", "distant", 3, vary=(.03, .1), level=1, tails=("hall", "room"), tail_takes=1)
def radio(gen, take):
    """A set left on between stations: hiss, a drifting whistle, half a sentence."""
    sec = 2.1
    v = dsp.trim(voice(["station_a", "station_b", "station_c"][take]), -40)
    i = n_of([1.1, 1.0, .7][take])
    v = speech.speaker(v[i:i + n_of(1.75)], 420, 3000, 2.6)
    v = dsp.fade(v / dsp.rms(v), .02, .02) * dsp.shape(np.ones(len(v)), .35 + .65 * dsp.slow(len(v) / dsp.SR, gen, 7, 0, 1) ** .6)
    h = speech.static(sec, gen, .7)
    w = speech.heterodyne(sec, gen, 700, 1900)
    e = dsp.env([(0, 0), (.16, 1), (1.85, 1), (1.9, .1), (2.1, 0)], sec)
    x = dsp.mix(sec, [(h / dsp.rms(h) * .55, 0, 1), (v, .22, .8), (w * .28, 0, 1)])
    return speech.speaker(dsp.shape(x, e), 300, 4200, 1.0)


@sfx("distant.slam", "distant", 4, vary=(.03, .1), level=4)
def slam(gen, take):
    """A door thrown shut somewhere in the building. The stairwell keeps it for a while."""
    c, a, b = [(217796, .74, 1.3), (378918, .32, .75), (330276, 1.08, 1.5), (137083, .015, .5)][take]
    x = level(dsp.fade(clip(c, a, b, 35, 7000, 6), .001, .12))
    x = dsp.mix(.9, [(x, 0, 1), (sub_hit(74, 40, .5), 0, 1.6), (sheet_metal(gen, .5, 92) * 1.2, .004, .4)])
    return far(x, ["stair", "hall", "stair", "tower"][take], [9, 17, 8, 7][take], el=[25, 0, -30, 40][take], blocked=.6, wet=1.25)


@sfx("distant.tinnitus", "distant", 2, vary=(.01, .04), level=-2)
def tinnitus(gen, take):
    """Ringing in the ears: close high tones that beat, and the pressure under them."""
    sec = 2.6
    f = [3720, 4150][take]
    out = np.zeros((n_of(sec), 2))
    for k, (r, g) in enumerate(((1, 1), (1.0031, .7), (1.187, .35), (1.498, .22))):
        for c in range(2):
            out[:, c] += dsp.osc(f * r * (1 + .0007 * c) * (1 - .012 * np.linspace(0, 1, n_of(sec))), sec) * g * (.8 + .2 * dsp.slow(sec, gen, 1.2, 0, 1))
    pressure = np.stack([dsp.lp(dsp.pink(sec, gen, 1.6), 110) for _ in range(2)], 1)
    out = out / dsp.rms(out) * .1 + pressure / dsp.rms(pressure) * .3
    return dsp.shape(out, dsp.env([(0, 0), (.62, 1), (1.3, .8), (sec, 0)], sec, "cos"))


@sfx("distant.aah", "distant", 3, vary=(.03, .08), level=2)
def far_cry(gen, take):
    """A long cry, several floors away."""
    c, a, b, s, st = [(104031, .30, 3.2, -3.5, .62), (169811, .32, 1.7, -6.0, 1.25), (104028, .04, 2.0, -4.0, .95)][take]
    v = dsp.pitch(dsp.pv(clip(c, a, b, 200, 6000, 12), st), s)[:n_of(1.75)]
    v = dsp.lp(dsp.fade(v, .3, .55), 1900)
    return far(v, "stair", 10, el=35, blocked=.9, wet=1.5)


@sfx("distant.ball", "distant", 2, vary=(.02, .06), level=7)
def ball(gen, take):
    """A ball let go of: each bounce sooner and softer."""
    h = hits(88499, (1.82, 2.35, 3.35, 4.2) if take == 0 else (2.35, 5.0, 4.2, 1.82), .12, 50, 6000, 14)
    parts, t, dt, g = [], 0.0, .42, 1.0
    for i in range(12):
        parts += [(dsp.resample(h[i % 4], 1 + .012 * i), t, g), (low_thud(gen, 88 + 3 * i, .14), t, g * .5)]
        t += dt
        dt = max(.045, dt * .78)
        g *= .82
    return far(dsp.mix(t + .3, parts), "hall", 12, blocked=.2)


@sfx("distant.giggle", "distant", 4, vary=(.03, .1), level=1)
def giggle(gen, take):
    """A few notes of somebody laughing to themselves."""
    c, a, b = [(367493, 1.13, 1.80), (346903, 2.38, 3.0), (427718, .18, .72), (346903, 4.15, 4.85)][take]
    v = level(dsp.fade(clip(c, a, b, 200, 7000, 12), .02, .12))
    v = dsp.pitch(v, [-1.5, -1.0, 1.0, -2.0][take])
    return far(v, "hall", 11, blocked=.4, wet=1.2)


# ---- the building ----

@sfx("world.creak", "world", 4, vary=(.06, .15), level=0, tails=("hall", "room"), tail_takes=2)
def tick(gen, take):
    """A radiator or a pipe letting go of a little heat."""
    f = [1840, 2310, 1520, 2760][take]
    ping = dsp.modal([(f, 1, .09), (f * 1.63, .6, .06), (f * 2.41, .35, .04), (f * .31, .6, .05), (f * 3.7, .15, .02)], .3, gen, .0002, .03) * .1
    parts = [(level(ping), 0, 1), (low_thud(gen, 170, .1), 0, .25)]
    if take % 2:
        parts.append((level(ping) * .35, .11 + gen.uniform(0, .08), 1))
    return dsp.mix(.45, parts)


@sfx("world.pipe", "world", 4, vary=(.05, .15), level=1)
def pipe(gen, take):
    """Something in the pipework knocks, two floors down, and the riser carries it up."""
    c, a, b = [(369081, .02, 1.3), (369111, .17, 1.3), (369119, .03, 1.2), (369082, .06, 1.6)][take]
    h = level(dsp.fade(clip(c, a, b, 45, 2200, 6), .001, .4))
    n = [2, 3, 1, 2][take]
    parts = [(warp(h, gen, .03), i * gen.uniform(.46, .7), .8 ** i) for i in range(n)]
    return far(dsp.lp(dsp.mix(n * .7 + 1.0, parts), 900, 1), "stair", 7, el=-50, blocked=.3, wet=1.2)


@sfx("world.settle", "world", 4, vary=(.05, .15), level=0)
def settle(gen, take):
    """The floor above takes weight, or the building does."""
    c, a, b = [(248258, .30, .62), (248258, .72, 1.05), (265754, 2.50, 3.05), (248258, 1.78, 2.35)][take]
    x = level(dsp.fade(clip(c, a, b, 90, 5000, 12), .02, .12))
    x = dsp.pv(x, 1.5, 1024)
    x = dsp.lp(dsp.pitch(x, -5), 1900)
    return far(x, "room", 3.4, el=65, blocked=.3)


@sfx("world.window", "world", 3, vary=(.04, .12), level=1, tails=("hall", "room"), tail_takes=1)
def window(gen, take):
    """A gust leans on the panes and a loose casement chatters in its frame."""
    sec = 2.4
    a = 1 + take * 4.5
    gust = level(clip(182921, a, a + sec, 70, 5000))
    gust = dsp.shape(gust, dsp.env([(0, 0), (.8, 1), (1.3, .8), (sec, 0)], sec, "cos"))
    knock_ = hits(137080, (.24, .02), .09, 160, 4500)
    pane = dsp.modal([(212, .8, .06), (388, .7, .05), (655, .5, .04), (1190, .3, .03)], .15, gen, .0008) * .1
    parts = [(gust, 0, .75)]
    t, dt = .55 + gen.uniform(0, .2), .075
    while t < 1.75:
        g = np.exp(-((t - 1.05) / .38) ** 2)
        parts += [(warp(knock_[int(gen.integers(0, 2))], gen, .12), t, .5 * g * gen.uniform(.4, 1)), (pane, t, 1.3 * g * gen.uniform(.4, 1))]
        t += dt * gen.uniform(.7, 1.7)
    return dsp.mix(sec, parts)


@sfx("world.duct", "world", 3, vary=(.06, .15), level=0)
def duct(gen, take):
    """Sheet metal of a ventilation duct flexing as the air in it changes its mind."""
    s = sheet_metal(gen, 1.0, [64, 78, 55][take])
    s2 = sheet_metal(gen, .8, [71, 88, 60][take])
    rub = level(dsp.fade(clip(172407, 1 + take, 2.2 + take, 200, 1800, 6), .4, .5)) * db(-15)
    return far(dsp.mix(1.7, [(level(s), 0, 1), (rub, .02, 1), (level(s2) * .5, .32 + gen.uniform(0, .2), 1)]), "hall", 8, el=20, blocked=.35)


@sfx("world.flagpole", "world", 4, vary=(.03, .15), level=-1)
def flagpole(gen, take):
    """The halyard against the empty flagpole."""
    t = [.845, 1.465, 2.275, .065][take]
    x = level(dsp.fade(clip(181936, t, t + .5, 180, None, 10), .001, .25))
    ring = dsp.modal([(642, 1, .7), (1391, .7, .5), (2214, .5, .35), (3480, .3, .2), (241, .4, .4)], 1.4, gen, .0006, .02) * .1
    parts = [(x, 0, 1), (level(ring) * db(-9), .001, 1)]
    if take in (1, 3):
        parts += [(x * .5, .19, 1), (level(ring) * db(-14), .19, 1)]
    return far(dsp.mix(1.6, parts), "out", 24)


@sfx("world.drip", "world", 5, vary=(.1, .15), level=1, tails=("garage", "hall", "room", "stair"), tail_takes=2)
def drip(gen, take):
    """One drop into a shallow puddle."""
    if take < 3:
        t, n = [(2.655, .55), (1.545, .2), (4.025, .2)][take]
        x = level(dsp.fade(clip(259499, t, t + n, 250, None, 10), .001, n * .5))
        b = level(dsp.bubble(gen, [880, 1450, 1180][take])) * db(-5)
        return dsp.mix(.5, [(x, 0, 1), (b, .012, 1)])
    b = dsp.bubble(gen, gen.uniform(700, 1050), 1.2)
    tick_ = dsp.hp(gen.standard_normal(n_of(.004)) * np.hanning(n_of(.004)), 2500)
    return dsp.mix(.3, [(level(tick_) * db(-9), 0, 1), (level(b), .004, 1), (level(dsp.bubble(gen, gen.uniform(1500, 2300), .7)) * db(-9), .05, 1)])


@sfx("world.patter", "world", 8, vary=(.12, .3), level=-6)
def patter(gen, take):
    """One heavy drop on the canopy."""
    s = dsp.split(clip(348024, low=300) if take < 4 else clip(396483, low=500), length=.05, thr_db=8, rel_db=20, gap=.03)
    x = level(pick(s, 5 + take * 7))
    skin = dsp.modal([(310, .8, .02), (640, .5, .014), (1240, .3, .01)], .05, gen, .0006, .1) * .1
    return dsp.mix(.08, [(dsp.fade(x, .0008, .025), 0, 1), (level(skin) * db(-6), .0005, 1)])


@sfx("world.crackle", "world", 5, vary=(.06, .15), level=2, tails=("hall", "room"), tail_takes=1)
def crackle(gen, take):
    """A tube failing to strike: two or three arcs and a moment of hum."""
    n = 2 + take % 3
    t = np.cumsum(np.concatenate([[0], gen.uniform(.02, .06, n - 1)]))
    s = sparks(gen, list(t), 1.0, .3)
    hum = level(buzz(.2, gen, 100, 1.0)) * dsp.env([(0, 0), (.008, 1), (.1, .6), (.2, 0)])
    return dsp.mix(.32, [(level(s), 0, 1), (hum, .004, .35)])


@sfx("world.lampFlicker", "world", 4, vary=(.03, .1), level=1, tails=("hall", "room"), tail_takes=1)
def lamp_flicker(gen, take):
    """Starter, glass, and the choke pulling in."""
    ping = level(dsp.fade(clip(379440, [.0, .082, .165, .26][take], [.075, .16, .25, .34][take], 900, None, 6), .0005, .03))
    pull = seg(262510, 7.12, 7.3, 70, 6000, 6, -8)
    hum = level(buzz(.42, gen, 100, 1.1)) * dsp.env([(0, 0), (.012, 1), (.16, .8), (.42, 0)], curve="cos")
    return dsp.mix(.55, [(ping, 0, .8), (ping * .5, .055 + gen.uniform(0, .03), 1), (pull, .05, 1), (hum, .05, .55), (level(sparks(gen, [.0], 1, .08)) * db(-10), .05, 1)])


@sfx("world.chalkScratch", "world", 6, vary=(.06, .15), level=0, tails=("room",), tail_takes=2)
def chalk_stroke(gen, take):
    """One stroke on the board, with nobody at it."""
    s = strokes(231453, 6, .22, .45, 180) + strokes(231452, 6, .22, .45, 180)
    s = [x for x in s if len(x) > n_of(.1)]
    x = pick(s, take * 4 + 1)
    return dsp.fade(warp(x, gen, .06), .002, .06)


@sfx("world.chant", "world", 3, vary=(.02, .06), level=3)
def chant(gen, take):
    """Many low voices on one breath, behind a wall. The syllables are there; the words are not."""
    sec = 3.6
    out = np.zeros((n_of(sec), 2))
    for i in range(7):
        v = voice(f"roll_{(i + take) % 8}")
        g = speech.blur(v, gen, sec, .26, 2.6, .6, 25)
        g = dsp.pitch(g, -9 - 2.4 * (i % 3) + gen.uniform(-.3, .3), 4096)[:n_of(sec)]
        g = dsp.shape(g, .45 + .55 * dsp.slow(sec, gen, 1.4, 0, 1))
        out += dsp.pan(level(g), -.8 + 1.6 * i / 6)[:n_of(sec)]
    out = dsp.lp(dsp.hp(out, 70), 900)
    import space
    w = space.wash(out, "hall", 1.6, seed=take)[:n_of(sec)]
    return dsp.shape(out + w / dsp.rms(w) * dsp.rms(out) * .9, dsp.env([(0, 0), (.9, 1), (2.3, .9), (sec, 0)], sec, "cos"))


@sfx("world.moth", "world", 6, vary=(.1, .25), level=-2)
def moth(gen, take):
    """Wings, close by."""
    from recipes.anomaly import flutter
    return dsp.fade(flutter(gen, [.42, .30, .52, .36, .46, .28][take], [15, 19, 13, 17, 21, 16][take]), .02, .08)


@sfx("world.mothThump", "world", 3, vary=(.06, .12), level=2)
def moth_thump(gen, take):
    """A handful of them running into you."""
    from recipes.anomaly import flutter
    parts = [(cloth(.16, gen, -3), .02, 1), (low_thud(gen, 66, .2), .02, .5)]
    for i in range(3):
        parts.append((flutter(gen, .34, gen.uniform(16, 24)), .10 * i + gen.uniform(0, .05), gen.uniform(.35, .6)))
    return dsp.fade(dsp.lp(dsp.mix(.62, parts), 3800), .001, .1)


@sfx("world.cricket", "world", 5, vary=(.05, .15), level=-3)
def cricket(gen, take):
    """One insect, answering another that has stopped."""
    t = [.15, 1.55, 3.1, 5.2, 6.7][take]
    x = dsp.bp(clip(146033, t, t + .55), 3300, 6500, 3)
    return dsp.fade(x, .02, .06)


# ---- the first day outside ----

@sfx("campus.bird", "world", 4, vary=(.06, .15), level=2)
def bird(gen, take):
    """A bird, a long way off."""
    c, a, b = [(397061, 3.2, 5.1), (397061, 8.2, 9.6), (94924, 2.45, 3.45), (397061, 6.3, 7.9)][take]
    x = level(dsp.fade(clip(c, a, b, 1300, 9000, 16), .05, .25))
    return far(x, "out", 38, wet=1.1)


@sfx("campus.car", "world", 2, vary=(.04, .12), level=2)
def car(gen, take):
    """A car on the road beyond the wall."""
    c, a, b = [(275164, 3.4, 7.8), (371200, 4.2, 9.2)][take]
    sec = b - a
    x = dsp.shape(level(clip(c, a, b, 45, 1500)), dsp.env([(0, 0), (sec * .42, 1), (sec * .6, .8), (sec, 0)], sec, "cos"))
    return far(dsp.lp(x, 620, 1), "out", 34, wet=.8)


def pea_whistle(gen, sec, f=2780):
    """A referee's whistle: two close tones, and the pea chopping the air."""
    pea = 1 - .55 * (.5 + .5 * dsp.osc(np.interp(np.linspace(0, 1, n_of(sec)), [0, .3, 1], [30, 44, 40]) * (1 + .04 * dsp.slow(sec, gen, 20, -1, 1))))
    e = dsp.env([(0, 0), (.018, 1), (sec - .03, .95), (sec, 0)], sec, "cos")
    f = f * dsp.env([(0, .93), (.03, 1), (sec, .99)], sec)
    x = dsp.osc(f) + .55 * dsp.osc(f * 1.071) + .16 * dsp.osc(f * 2.01) + .08 * dsp.osc(f * 3.02)
    air = dsp.bp(dsp.white(sec, gen), 2000, 7500) * .28
    return (x + air) * pea * e * .1


@sfx("campus.whistle", "world", 3, vary=(.02, .12), level=2)
def whistle(gen, take):
    """Two blasts from the sports field."""
    f = [2780, 2850, 2710][take]
    return far(dsp.mix(.75, [(pea_whistle(gen, .18, f), 0, 1), (pea_whistle(gen, .27 + .04 * take, f * 1.004), .32, 1)]), "out", 42, wet=1.2)


@sfx("campus.cough", "world", 4, vary=(.03, .1), level=0)
def cough(gen, take):
    """Somebody at the back, during a test."""
    c, a, b, d = [(425777, 2.22, 3.12, 5), (51136, 2.52, 3.3, 7), (142604, 2.86, 3.36, 4), (98676, .56, 1.62, 6)][take]
    x = level(dsp.fade(clip(c, a, b, 130, 9000, 8), .01, .12))
    return far(dsp.lp(x, 5200, 1), "room", d, wet=1.0)


# ---- outside the wrong lift door ----

@sfx("void.gust", "void", 4, vary=(.06, .15), level=0, tails=("void",), tail_takes=2)
def gust(gen, take):
    """The howl climbs and falls with the wind that makes it."""
    c, a, b = [(113173, 1.6, 5.8), (361414, 2.6, 6.6), (422863, .6, 4.6), (113176, 3.4, 7.6)][take]
    sec = [3.2, 3.0, 3.0, 3.0][take]
    swell = dsp.env([(0, 0), (sec * .45, 1), (sec, 0)], sec, "cos")
    speed = .8 * (.80 + .38 * swell ** .8) * dsp.slow(sec, gen, 1.1, .94, 1.07)
    x = level(dsp.varispeed(clip(c, a, b, 50, 3500), speed)[:n_of(sec)])
    if take == 2:                          # nothing but the whistle of it: the air as well
        x = level(x + 1.6 * level(dsp.varispeed(clip(361414, 8.0, 12.0, 60, 2600), speed)[:n_of(sec)]))
    return dsp.shape(x, swell[:len(x)])


@sfx("void.moan", "void", 2, vary=(.03, .08), level=4, tails=("void",), tail_takes=2)
def moan(gen, take):
    """Something the size of a building, breathing out."""
    c, a, b = [(10358, 1.0, 6.0), (10343, 1.6, 5.2)][take]
    x = clip(c, a, b, 120, 6000)
    x = x if take == 0 else x[::-1]
    x = dsp.resample(x, .36)
    x = level(dsp.lp(dsp.hp(x, 38), 620))
    sec = min(6.4, len(x) / dsp.SR)
    return dsp.shape(x[:n_of(sec)], dsp.env([(0, 0), (1.7, 1), (3.6, .8), (sec, 0)], sec, "cos"))


@sfx("void.ping", "void", 2, vary=(.12, .1), level=-2, tails=("void",), tail_takes=1)
def star(gen, take):
    """A point of light, very far away."""
    sec = 6.0
    x = clip([389523, 389524][take], .02, 12, 500)
    x = dsp.resample(x, 2.05)[:n_of(sec)]
    x = dsp.pad_to(dsp.stretch(x, 2.2, .25, gen)[:n_of(sec)], sec)
    return dsp.shape(dsp.hp(level(x), 900), dsp.env([(0, 0), (2.0, 1), (3.0, .7), (sec, 0)], sec, "cos"))


@sfx("void.thud", "void", 3, vary=(.06, .12), level=18, tails=("void",), tail_takes=2)
def void_thud(gen, take):
    c, a = [(369075, .02), (369073, .02), (369078, .05)][take]
    x = level(dsp.fade(clip(c, a, a + .9, 30, 900), .001, .4))
    return dsp.mix(1.5, [(dsp.resample(x, .55), 0, 1), (sub_hit(52, 27, 1.2), 0, 1.3)])
