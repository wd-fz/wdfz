"""Sounds that belong to one moment of a cutscene, and the machines they show."""
import numpy as np

import dsp
import space
import speech
from dsp import db, n_of
from material import clip, level, pick, voice
from recipes.common import Scene, buzz, cloth, low_thud, made, ring, seg, sub_hit, warp
from recipes.event import chime, tower
from recipes.threat import beat
from registry import sfx


@sfx("scene.engine", "scene", 1, vary=(0, .02))
def engine(gen, take):
    """An old saloon: the starter drags, catches, and settles; heard from the driver's seat."""
    x = clip(123022, 1.42, 7.9, 32, 9000)
    sec = len(x) / dsp.SR
    x = level(dsp.shape(x, dsp.env([(0, 0), (.02, 1), (sec - 2.2, 1), (sec, 0)], sec, "cos")))
    low = dsp.lp(x, 180)
    s = Scene(sec, "cabin", .5)
    s.at(x, 0, 0, 1.2, -12, .8)
    s.add(dsp.stereo(level(low)), 0, .35)
    return s.done(.3)


@sfx("scene.hum", "scene", 1, vary=(0, .02))
def charge(gen, take):
    """The machine draws current. Coils first, then the air, then glass that has begun to sing."""
    sec = 7.4
    s = Scene(sec, "server", .8)
    e = dsp.env([(0, 0), (.6, .10), (1.5, .3), (2.6, .9), (4.8, 1), (6.6, .9), (sec, 0)], sec, "cos")
    drift_ = 1 + .004 * dsp.slow(sec, gen, .8, -1, 1)
    for az, f0 in ((-50, 50.0), (55, 50.6)):
        f = f0 * drift_
        x = sum(dsp.osc(f * k) * a for k, a in ((1, .7), (2, 1), (3, .4), (4, .7), (6, .45), (8, .3), (12, .22), (17, .12), (24, .08)))
        x = dsp.sweep_filter(np.tanh(x * .9), "low", dsp.env([(0, 160), (2.6, 1600), (6.6, 4200), (sec, 500)], sec, "exp"), .8)
        s.at(level(dsp.shape(x, e)), 0, az, 1.6, 0, .5)
    up = np.linspace(0, 1, n_of(sec)) ** 1.4
    for i, r in enumerate((1.0, 1.335, 1.782, 2.39)):
        g = dsp.osc(np.interp(up, [0, 1], [430 * r, 660 * r]) * (1 + .002 * dsp.slow(sec, gen, 5, -1, 1))) * dsp.slow(sec, gen, 1.6, .15, 1, 1.5)
        s.at(level(dsp.shape(g, dsp.env([(0, 0), (2.0, 0), (4.6, .8), (6.7, 1), (sec, 0)], sec, "cos"))), 0, [-100, 95, -20, 150][i], 1.4, 25, .07)
    air = dsp.sweep_filter(dsp.pink(sec, gen, .5), "band", dsp.env([(0, 200), (3, 600), (6.8, 1900), (sec, 700)], sec, "exp"), 1.2)
    s.add(space.wash(level(dsp.shape(air, e)), "server", .8), 0, .16)
    s.add(level(dsp.shape(dsp.soften(dsp.osc(dsp.env([(0, 31), (sec, 43)], sec)) * 1.6, 1.3), e)), 0, .36)
    for t in np.sort(gen.uniform(2.2, 6.8, 26)):
        a = [.745, 1.043, 1.532, 1.612, 1.795, 2.862, 3.066][int(gen.integers(0, 7))]
        s.at(level(dsp.fade(clip(396240, a, a + .05, 900), .0005, .02)), t, gen.uniform(-90, 90), 1.2, gen.uniform(-20, 40), gen.uniform(.08, .26))
    return s.done(.5)


@sfx("scene.fanStop", "scene", 2, level=-2, vary=(.03, .08))
def fan_stop(gen, take):
    """One rack loses its fans."""
    x = clip(395881, [5.5, 6.7][take], [8.9, 9.6][take], 110, 9000)
    x = dsp.resample(x, [2.5, 2.2][take])
    n = len(x) / dsp.SR
    whine = dsp.osc(dsp.env([(0, 640), (n, 90)], n, "exp")) * dsp.env([(0, .9), (n * .7, .2), (n, 0)], n)
    x = dsp.shape(level(x), dsp.env([(0, .9), (.05, 1), (n * .6, .35), (n, 0)], n, "cos"))
    return dsp.mix(n, [(x, 0, 1), (whine[:n_of(n)] * .012, 0, 1), (seg(262510, 7.11, 7.2, 200, None, 6, -4), 0, 1)])


RELAY = [(378680, 2.135), (378680, 2.555), (378680, 2.985), (378680, 3.405)]


@sfx("scene.relay", "scene", 4, vary=(.04, .1))
def relay(gen, take):
    """A contactor falls in: the armature, its spring, the box it sits in."""
    c, a = RELAY[take]
    box = dsp.modal([(310, 1, .035), (690, .6, .025), (1430, .4, .015)], .12, gen, .0006, .08) * .1
    return dsp.mix(.17, [(seg(c, a, a + .07, 160, None, 6), 0, 1), (level(box), .0005, .4), (seg(262510, 7.115, 7.16, 700, None, 6), .012, .3)])


@sfx("scene.gateBeep", "scene", 1, vary=(0, .02))
def gate_beep(gen, take):
    """A turnstile's piezo disc behind a plastic grille: one short note."""
    return piezo(gen, 1046, .20)


def piezo(gen, f, sec):
    n = sec + .06
    e = dsp.env([(0, 0), (.0015, 1), (sec, .94), (sec + .004, 0), (n, 0)], n)
    x = np.sign(dsp.osc(f, n)) * .6 + dsp.osc(f * 1.0, n) * .5
    x = dsp.shape(dsp.lp(x, 9500), e)
    # a thin disc: hardly anything below a kilohertz, one strong resonance, a buzz of the housing
    x = dsp.reson(x, 2 * f, 4) * .7 + dsp.hp(x, 900, 2) * .5 + dsp.reson(x, 3900, 6) * .5
    return level(dsp.fade(x + dsp.shape(dsp.bp(dsp.white(n, gen), 2000, 6000), e) * .006, .0005, .01))


@sfx("ui.beep", "foley", 1, level=-6, vary=(0, .03), tails=("out",), tail_takes=1)
def beep(gen, take):
    """The west gate answers a card."""
    return dsp.mix(.42, [(piezo(gen, 988, .09), 0, .9), (piezo(gen, 1319, .13), .12, 1)])


@sfx("scene.page", "scene", 4, vary=(.04, .1))
def page(gen, take):
    """One sheet of an exercise book goes over."""
    a = [(426224, .2, .62), (426224, 2.3, 2.75), (426224, 4.1, 4.55), (426224, 5.0, 5.42)][take]
    x = seg(*a, 220, None, 6)
    n = len(x) / dsp.SR
    land = dsp.modal([(190, 1, .05), (330, .5, .04)], .12, gen, .003, .08) * .1
    return dsp.mix(n + .14, [(dsp.shape(x, dsp.env([(0, 0), (n * .3, .8), (n * .75, 1), (n, 0)], n, "cos")), 0, 1), (level(land), n * .82, .22)])


@sfx("scene.tick", "scene", 2, vary=(.02, .06))
def tick(gen, take):
    """The wall clock."""
    a = [1.185, 2.185][take]
    return dsp.mix(.16, [(seg(418012, a, a + .1, 260, None, 10), 0, 1), (level(dsp.modal([(520, 1, .04), (1180, .5, .02)], .12, gen, .0004) * .1), 0, .3)])


@sfx("scene.wiper", "scene", 2, vary=(.02, .05))
def wiper(gen, take):
    """One wipe over wet glass, .70 s: the motor takes the load, rubber, and the turn at the end."""
    a, b = [(.17, .95), (1.80, 2.58)][take]
    x = dsp.resample(clip(50904, a, b, 70, None, 6), (b - a) / .70)
    x = dsp.shape(level(x), dsp.env([(0, 0), (.04, .7), (.35, 1), (.62, 1), (.70, 0)], .70, "cos"))
    motor = dsp.bp(buzz(.7, gen, 92, .4), 80, 900) * dsp.env([(0, 0), (.08, 1), (.58, .9), (.7, 0)], .7, "cos")
    return dsp.pad_to(dsp.mix(.70, [(x, 0, 1), (level(motor), 0, .16)]), .70)


@sfx("scene.swallow", "scene", 2, level=2, vary=(.03, .08))
def swallow(gen, take):
    from recipes.foley import gulp
    return gulp(gen, take)


@sfx("scene.cyberEnd", "scene", 1, vary=(0, 0), q=4.5)
def cyber_end(gen, take):
    """The school shuts itself down. An announcement cut off in the middle, fans, breakers row by row, a
    lamp that signals, a slowing heart, one terminal still typing; then the morning outside."""
    sec = 17.6
    s = Scene(sec, "server", .8)
    pa_ = lambda x: speech.speaker(x, 380, 3800, 2.2)
    for f, t in ((784, .05), (622.25, .42)):
        s.at(level(pa_(chime(f, 1.4, "ding"))), t, -20, 2.6, 30, .30)
    v = dsp.trim(voice("station_a"), -40)[:n_of(.97)]
    v = level(speech.speaker(dsp.pitch(v, -1.5), 380, 3600, 3.0))
    s.at(dsp.fade(v, .01, .002), .98, -20, 2.6, 30, .75)
    st = speech.static(.5, gen, 5)
    s.at(dsp.shape(level(st), dsp.env([(0, 1), (.08, .5), (.5, 0)], .5)), 1.95, -20, 2.6, 30, .5)
    room = clip(256862, .5, 5.0, 60, 6000)
    s.add(space.wash(dsp.shape(level(room)[:n_of(3.4)], dsp.env([(0, 1), (1.2, .8), (3.0, .1), (3.4, 0)], 3.4, "cos")), "server", .7), 0, .3)
    fan = dsp.resample(clip(395881, 5.0, 9.9, 60, 8000), 1.45)
    n = len(fan) / dsp.SR
    for az, r, g in ((-95, 1.0, .5), (100, .94, .45)):
        y = dsp.resample(fan, r)
        s.at(dsp.shape(level(y), dsp.env([(0, .6), (.4, 1), (len(y) / dsp.SR, 0)], len(y) / dsp.SR, "cos")), 0, az, 2.2, 0, g)
    for i in range(10):
        s.at(made("scene.relay", i % 4), .55 + .22 * i, -80 + 16 * i, 4.5 - .3 * i, 5, .55)
        s.at(made("scene.fanStop", i % 2), .60 + .22 * i, -80 + 16 * i, 4.5 - .3 * i, 0, .16)
    for t, n_ in ((3.30, .07), (3.52, .07), (3.76, .36)):                  # two short, one long
        x = dsp.mix(n_ + .05, [(level(buzz(n_, gen, 100, 1.2)), 0, .5), (seg(262510, .797, .86, 300, None, 6), 0, .8), (seg(262510, 7.11, 7.16, 300, None, 6), n_, .6)])
        s.at(x, t, 12, 2.0, 60, .4)
    t, gap = 3.4, .86
    for i in range(6):
        s.add(beat(gen, 1, .7, .16 + .012 * i, .3), t, .62 - .07 * i)
        t += gap
        gap *= 1.16
    keys = keystrokes()
    t = 7.35
    for i in range(14):
        s.at(warp(pick(keys, i * 3), gen, .05), t, 18, 1.1, -20, gen.uniform(.22, .34))
        t += gen.uniform(.05, .10)
    for i in range(3):
        s.at(dsp.mix(.3, [(low_thud(gen, 132, .2) * 1.6, 0, 1), (made("scene.relay", i), 0, .3)]), 8.25 + .7 * i, 18, 1.1, -20, .6)
    s.add(sub_hit(46, 34, 3.4, 1, .4), 9.6, .8)
    w = clip(113175, 1.0, 6.6, 70, 3500)
    n = len(w) / dsp.SR
    s.add(space.wash(dsp.shape(level(w), dsp.env([(0, 0), (2.2, 1), (n - 1.5, .8), (n, 0)], n, "cos")), "out", 1.2), 11.0, .22)
    s.at(made("campus.bird", 1), 11.9, -48, 8, 10, .30, wet=1.2)
    s.at(made("campus.bird", 2), 14.6, 30, 12, 10, .20, wet=1.2)
    for f, t in ((523.25, 12.6), (659.26, 13.15), (587.33, 13.7), (392.0, 14.25)):
        x = pa_(chime(f, 2.4, "ding"))
        y = space.put(level(dsp.lp(x, 2600)), "out", 40, 22, 0, 1.6) * 40
        s.add(y, t - .1, .15)
    return s.done(1.8)


# ---- lift, car, terminal, phone, radio ----

def keystrokes():
    x = dsp.split(clip(395239, .02, 6.0, 120, None, 6), length=.10, thr_db=8, rel_db=18, gap=.07)
    return [level(dsp.fade(k, .0008, .03)) for k in x if len(k) > n_of(.05)]


@sfx("foley.keyboard", "foley", 3, level=-6, vary=(.03, .1))
def keyboard(gen, take):
    """A few words on an old membrane keyboard, and the return key."""
    k = keystrokes()
    t, parts = .06, []
    for i in range(6):
        parts.append((warp(pick(k, take * 9 + i * 4), gen, .05), t, gen.uniform(.6, 1)))
        t += gen.uniform(.07, .14)
    parts += [(pick(k, take + 2), t + .09, 1.25), (low_thud(gen, 145, .1), t + .09, .5)]
    return dsp.mix(1.1, parts)


@sfx("foley.usb", "foley", 2, level=-4, vary=(.03, .08))
def usb(gen, take):
    """The stick finds the slot on the second try."""
    miss = seg(265755, .33, .39, 400, None, 6, -6)
    return dsp.mix(.95, [(cloth(.3, gen, -16), 0, 1), (miss, [.16, .20][take], 1), (seg(265755, .40, .53, 120, None, 4), .43, 1), (low_thud(gen, 160, .1), .45, .3)])


@sfx("foley.card", "foley", 3, level=-6, vary=(.03, .08))
def card(gen, take):
    """A plastic card drawn through a reader."""
    a, b = [(1.50, 1.90), (1.55, 1.92), (1.46, 1.88)][take]
    x = seg(412550, a, b, 700, None, 6, -3)
    n = len(x) / dsp.SR
    return dsp.mix(1.1, [(cloth(.35, gen, -15), .05, 1), (seg(412550, .285, .34, 300, None, 6, -5), .34, 1), (dsp.shape(x, dsp.env([(0, .2), (n * .8, 1), (n, .4)], n)), .36, 1),
                         (seg(412550, 1.945, 1.99, 300, None, 6, -2), .36 + n, 1)])


@sfx("foley.phone", "foley", 2, level=-8, vary=(.01, .05))
def phone(gen, take):
    """It buzzes against the palm, twice."""
    a = [.42, 2.42][take]
    x = seg(369839, a, a + 1.0, 90, 6000, 10)[:n_of(.42)]
    x = dsp.fade(dsp.shelf(x, 2500, -9), .008, .02)
    return dsp.mix(1.2, [(x, 0, 1), (x, .60, .95)])


@sfx("foley.phoneTap", "foley", 3, level=-14, vary=(.04, .12))
def phone_tap(gen, take):
    """A fingertip on glass."""
    a = [.26, .345, .435][take]
    return dsp.mix(.2, [(seg(406661, a, a + .05, 200, 9000, 8), 0, 1), (low_thud(gen, 210, .06), 0, .3)])


@sfx("foley.radio", "foley", 2, level=-5, vary=(.02, .08))
def radio_knob(gen, take):
    """The knob clicks over, and the speaker wakes up with nothing on it."""
    sec = 1.5
    st = speech.speaker(speech.static(sec, gen, 1.6), 300, 4200, 2)
    e = dsp.env([(0, 0), (.02, 1), (.5, .5), (sec, 0)], sec, "cos")
    return dsp.mix(1.75, [(seg(262510, 7.11, 7.17, 400, None, 6), .06, .8), (low_thud(gen, 190, .08), .06, .5), (dsp.shape(level(st), e), .12, .5),
                          (dsp.shape(level(speech.speaker(speech.heterodyne(sec, gen, 500, 1500), 300, 4200, 1.5)), e), .12, .10)])


@sfx("lift.button", "foley", 2, level=-7, vary=(.02, .06))
def lift_button(gen, take):
    """A steel button with some travel, and the lamp behind it."""
    return dsp.mix(.36, [(seg(262510, 7.11, 7.17, 250, None, 6), .0, 1), (low_thud(gen, 175, .1), .0, .7), (seg(262510, 9.765, 9.80, 500, None, 6, -8), .13, 1)])


@sfx("lift.ding", "foley", 1, level=-4, vary=(0, .04), tails=("hall",), tail_takes=1)
def lift_ding(gen, take):
    """The car is here. A struck bar in a steel box, a little below its note by now."""
    x = dsp.fade(clip(371782, .04, .50, 300, None, 6), .0005, .1)
    y = level(ring([(1244, 1, 1.5), (3424, .35, .7), (6700, .15, .3)], 1.9, gen, .003, .0004))
    return dsp.mix(1.9, [(level(dsp.resample(x, 1244 / 844)), 0, .5), (y, 0, .7), (level(dsp.modal([(210, 1, .1), (460, .5, .07)], .3, gen) * .1), 0, .15)])


@sfx("lift.doors", "foley", 2, level=-3, vary=(.02, .06), tails=("hall",), tail_takes=1)
def lift_doors(gen, take):
    """The leaves run apart; the last hand's breadth rattles."""
    x = [(413450, .75, 3.7), (257905, 1.05, 3.75)][take]
    y = seg(*x, 50, 11000, 5, 0, .05, .4)
    return dsp.mix(3.0, [(y, 0, 1), (low_thud(gen, 72, .3), .14, .6)])


@sfx("lift.doorsClose", "foley", 2, level=-3, vary=(.02, .06), tails=("hall",), tail_takes=1)
def lift_doors_close(gen, take):
    """And together again: the chain, the rubber lips, the lock."""
    if take == 0:
        x = clip(413451, 1.30, 4.0, 50, 11000, 5)
    else:
        x = clip(257900, 1.0, 4.2, 50, 11000, 5)
    x = dsp.fade(level(x), .05, .3)
    k = np.argmax(dsp.follower(x[n_of(1.0):], .001, .02)) / dsp.SR + 1.0
    return dsp.mix(len(x) / dsp.SR, [(x, 0, 1), (low_thud(gen, 64, .35) * 1.4, k, 1)])


CAR_OPEN = [(387983, .38, .80), (387983, .86, 1.25), (118248, .03, .60)]
CAR_SHUT = [(387983, 2.76, 3.2), (369051, .0, .6), (411526, 4.36, 4.9)]


@sfx("car.doorOpen", "foley", 3, level=-3, vary=(.03, .08))
def car_open(gen, take):
    """The latch, and a heavy leaf that comes with it."""
    return dsp.mix(.9, [(warp(seg(*CAR_OPEN[take], 45, None, 6), gen, .03), 0, 1), (low_thud(gen, 96, .2), .02, .4), (cloth(.4, gen, -14), .25, 1)])


@sfx("car.doorShut", "foley", 3, level=1, vary=(.03, .08))
def car_shut(gen, take):
    """Thin steel, a rubber seal, and the air inside pressed against the ears."""
    x = warp(seg(*CAR_SHUT[take], 32, None, 6), gen, .03)
    return dsp.mix(1.0, [(x, 0, 1), (sub_hit(88, 42, .3), 0, .5)])
