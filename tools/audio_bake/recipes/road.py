"""The drive out of town: what the road does to the car, heard from the front seats. Doors and glass keep
most of the high half outside; what comes up through the floor arrives whole."""
import numpy as np

import dsp
from dsp import db, n_of
from material import clip, level, pick
from recipes.beds import splice
from recipes.common import Scene, low_thud, seg, sub_hit, warp
from registry import sfx

# A wet sole on a varnished floor sticks and slips the way a tyre does, only a few times faster.
SLIPS = [(6.135, 6.205, .40), (18.172, 18.246, .50), (4.075, 4.185, .47), (19.0, 19.075, .43)]


def inside(x, top=2800):
    """Through the doors and the glass."""
    return dsp.lp(x, top) * .8 + x * .2


def rubber(gen, sec, voice, bend):
    """One tyre that has let go: the slip held for as long as it slides, its pitch following the speed."""
    a, b, rate = SLIPS[voice % len(SLIPS)]
    x = splice(level(clip(218537, a, b, 380, None, 10)), sec * rate * 1.35 + .2, gen, (.022, .045), .008, .004)
    curve = dsp.env(bend, sec, "cos") * (1 + dsp.slow(sec, gen, 7, -.03, .03) + dsp.slow(sec, gen, 34, -.012, .012))
    y = dsp.varispeed(x, rate * curve)
    return level(dsp.pad_to(y, sec) * dsp.slow(sec, gen, 11, .45, 1))


@sfx("scene.skid", "scene", 3, level=-4, vary=(.03, .06), wet=.12)
def skid(gen, take):
    """Four tyres slide: two of them scream, the others tear at the wet asphalt."""
    sec = [1.35, 1.05, 1.6][take]
    bend = [[(0, 1.16), (.10, 1.0), (sec * .6, .95), (sec, .78)], [(0, .9), (.07, 1.08), (sec * .5, 1.0), (sec, .86)],
            [(0, 1.1), (.12, .97), (sec * .45, 1.03), (sec, .74)]][take]
    hold = dsp.env([(0, 0), (.035, 1), (sec * .62, .85), (sec, 0)], sec, "cos")
    tear = dsp.texture(np.concatenate([clip(128326, 1.18, 1.53, 60, None, 4), clip(128316, .95, 1.24, 60, None, 4)]), sec, .11, gen, 3.5, pitch_cents=160)
    y = dsp.mix(sec, [(rubber(gen, sec, take, bend), 0, .8), (rubber(gen, sec, take + 1, bend), .03, .55),
                      (level(dsp.resample(tear, 1.0)), 0, .8), (level(dsp.lp(tear, 240)), 0, .45)])
    return dsp.shape(inside(y, 3000), hold)


@sfx("scene.crash", "scene", 3, level=6, vary=(.03, .05), wet=.15)
def crash(gen, take):
    """The front of the car against a barrier: the blow through the floor, the bonnet folding, and what
    comes off it rattling away over the roof."""
    s = Scene(2.1, "cabin", .5)
    heavy = [(400866, 1.70, 2.35), (400866, 3.50, 4.10), (400866, 5.28, 5.85)][take]
    s.add(sub_hit(72, 34, .42), 0, 1.6)
    s.at(level(dsp.resample(seg(*heavy, 28, 5000), .62)), 0, 0, .9, -15, 1.35)
    s.at(level(dsp.resample(clip(414848, .02, .42, 60, 6000), [.8, .7, .9][take])), .002, [8, -12, 15][take], .9, -10, 1.15)
    fold = [(405647, 0, .42), (398984, 0, .5), (398983, 0, .26)]
    for i in range(3):
        x = dsp.resample(clip(*fold[(take + i) % 3], 200, None), gen.uniform(.30, .42))
        s.at(level(inside(x, 4200)), .006 + .075 * i, gen.uniform(-35, 35), .9, gen.uniform(-20, 5), .60 - .16 * i)
    glass = dsp.split(clip(430702, 0, None, 700, None, 6), length=.16, thr_db=8, rel_db=30, gap=.04)
    bits = dsp.split(clip(434333, .5, 9.6, 500, None, 6), length=.12, thr_db=10, rel_db=26, gap=.05)
    t = .10
    for i in range(15):
        x = pick(glass, i * 3 + take) if i % 3 else dsp.resample(pick(bits, i * 5 + take), .7)
        s.at(level(inside(warp(x, gen, .2), 5000)), t, gen.uniform(-80, 80), gen.uniform(.7, 1.3), gen.uniform(-30, 55), .30 * .88 ** i)
        t += gen.uniform(.03, .09) * (1 + .08 * i)
    s.at(level(low_thud(gen, 58, .3)), .19 + .03 * take, 0, .9, -40, .42)          # the nose comes down again
    return s.done(.5)


def rail(gen, sec):
    """A long strip of thin steel that rings where it is touched."""
    m = [(f * gen.uniform(.97, 1.03), a, t) for f, a, t in ((94, .8, .5), (171, 1, .5), (263, .8, .42), (418, .7, .36), (655, .5, .3), (1040, .35, .24), (1630, .22, .18), (2580, .12, .12))]
    return dsp.modal(m, sec, gen, .0008) * .1


@sfx("scene.scrape", "scene", 3, level=1, vary=(.03, .05), wet=.12)
def scrape(gen, take):
    """A door along the guardrail: steel on steel, and every post it passes."""
    sec = [1.25, 1.05, 1.45][take]
    src = [clip(391752, .15, 1.75, 90, None, 3), clip(391752, 3.0, 4.2, 90, None, 3), np.concatenate([clip(340510, .12, .75, 90), clip(340512, .13, .7, 90)])][take]
    drag = dsp.texture(dsp.resample(src, .55), sec, .14, gen, 3, pitch_cents=80)
    cry = dsp.texture(dsp.resample(clip(392055, 1.1, 2.8, 900, None, 6), [.42, .5, .37][take]), sec, .3, gen, 3)
    touch = dsp.env([(0, 0), (.012, 1), (sec * .55, .75), (sec, 0)], sec, "cos")
    y = dsp.mix(sec + .4, [(dsp.shape(level(inside(drag, 3400)), touch), 0, .85), (dsp.shape(level(inside(cry, 4200)), touch ** 1.5), .02, .34),
                           (level(sub_hit(80, 46, .22)), 0, .8), (level(rail(gen, .8)), .002, .7)])
    t, gap = .075, .085
    while t < sec * .85:
        k = 1 - .7 * t / sec
        y = dsp.mix(sec + .4, [(y, 0, 1), (level(rail(gen, .5)), t, .5 * k * gen.uniform(.6, 1)), (level(low_thud(gen, 78, .16)), t, .42 * k * gen.uniform(.6, 1))])
        t += gap * gen.uniform(.86, 1.14)
        gap *= 1.09
    return dsp.fade(y, 0, .3)


@sfx("scene.spray", "scene", 2, level=-7, vary=(.03, .06), wet=.1)
def spray(gen, take):
    """Standing water: the road goes quiet, and it all comes up against the wheel arches."""
    sec = [2.9, 2.6][take]
    sheet = dsp.texture(clip(414393, .4, 13.8, 90), sec, .5, gen, 3, pitch_cents=120)
    burst = dsp.texture(clip(249930, .62, 3.25, 120, None, 3), sec, .13, gen, 4.5, pitch_cents=250)
    arch = dsp.texture(dsp.resample(clip(414393, 2.0, 12.0, 60), .42), sec, .22, gen, 3.5, pitch_cents=160)
    e = dsp.env([(0, 0), (.06, 1), (.35, .8), (sec * .72, .66), (sec, 0)], sec, "cos") * dsp.slow(sec, gen, 4, .66, 1)
    return dsp.mix(sec, [(dsp.shape(level(inside(sheet, 2400)), e), 0, .75), (dsp.shape(level(dsp.bp(arch, 80, 800)), e), 0, .85),
                         (dsp.shape(level(inside(burst, 2600)), e), 0, .30), (level(dsp.bp(dsp.pink(.35, gen, 1.4), 45, 190) * dsp.env([(0, 0), (.02, 1), (.35, 0)], .35, "cos")), 0, .5)])


@sfx("scene.rumble", "scene", 2, level=-5, vary=(.03, .06), wet=.1)
def rumble(gen, take):
    """Broken asphalt at speed: the wheels hammer, the dashboard and whatever is in the door pockets answer."""
    sec = [3.1, 2.8][take]
    load = clip(406883, 4.3, 7.6, 45, None, 4)
    bed = dsp.texture(load, sec, .4, gen, 3, pitch_cents=60)
    e = dsp.env([(0, 0), (.09, 1), (sec * .82, .9), (sec, 0)], sec, "cos")
    trim = dsp.texture(clip(152661, 9.5, 14.0, 900, 6000), sec, .25, gen, 3)
    parts = [(dsp.shape(level(inside(bed, 1500)), e), 0, .6), (dsp.shape(level(trim), e), 0, .16)]
    bits = dsp.split(clip(434333, .5, 9.6, 500, None, 6), length=.12, thr_db=10, rel_db=26, gap=.05)
    t, i = .02, 0
    while t < sec - .25:
        k = float(np.interp(t, [0, .1, sec * .82, sec], [.7, 1, .9, .3])) * gen.uniform(.35, 1)
        parts.append((level(low_thud(gen, gen.uniform(52, 84), .2)), t, .72 * k))
        if gen.uniform() < .45:
            parts.append((level(inside(warp(pick(bits, i * 3 + take), gen, .15), 4000)), t + gen.uniform(.004, .03), .17 * k))
        t += gen.uniform(.05, .13)
        i += 1
    return dsp.mix(sec, parts)


@sfx("scene.hump", "scene", 2, level=-1, vary=(.03, .06), wet=.12)
def hump(gen, take):
    """A speed bump taken too fast: the front axle, then the back, and the springs after each."""
    gap = [.17, .21][take]
    y = []
    bits = dsp.split(clip(434333, .5, 9.6, 500, None, 6), length=.12, thr_db=10, rel_db=26, gap=.05)
    for i, (t, g) in enumerate(((0, 1.0), (gap, .82))):
        y += [(sub_hit(66, 38, .24), t, g * .9), (level(low_thud(gen, 61, .26)), t, g * .9),
              (level(inside(seg(406883, 5.02 + .31 * i + .4 * take, 5.2 + .31 * i + .4 * take, 60, 5000), 1800)), t + .004, g * .5),
              (level(low_thud(gen, 48, .3)), t + .115, g * .4)]
        for j in range(3):
            y.append((level(inside(warp(pick(bits, i * 5 + j * 2 + take), gen, .15), 4200)), t + .02 + .05 * j * gen.uniform(.7, 1.3), g * .2 * .7 ** j))
    return dsp.mix(.95, y)


@sfx("scene.passing", "scene", 2, level=1, vary=(.04, .06), wet=.08)
def passing(gen, take):
    """A car the other way, an arm's length from the door: nothing, the whole of it, nothing. It is level
    with the ear at .85 s; the direction comes from the player."""
    sec, at, d, v = 1.75, .85, 2.3, [33.0, 29.0][take]
    t = np.arange(n_of(sec)) / dsp.SR - at
    r = np.sqrt(d * d + (v * t) ** 2)
    speed = 1 / (1 + v * v * t / r / 343)
    c, a, b, top = [(275164, 4.9, 5.7, 9000), (371200, 7.2, 8.1, 6000)][take]
    tyres = dsp.varispeed(dsp.texture(clip(c, a, b, 90, top, 6), sec * 1.3, .16, gen, 3.5, pitch_cents=60), speed)
    motor = dsp.varispeed(splice(clip(401550, .05, 3.08, 40, 3000), sec * 2.8, gen), speed * [1.9, 1.7][take])
    near = (d / r) ** 1.15
    shove = dsp.bp(dsp.pink(sec, gen, 1.6), 24, 95) * np.exp(-((t - .02) / .10) ** 2)
    return dsp.mix(sec, [(level(inside(dsp.pad_to(tyres, sec), 3600) * near), 0, 1), (level(dsp.lp(dsp.pad_to(motor, sec), 1200) * near), 0, .5),
                         (level(shove), 0, .85), (sub_hit(58, 36, .3), at - .03, .5)])
