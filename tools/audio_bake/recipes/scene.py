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
    for az, r, g in ((-100, 1.0, .05), (95, 1.061, .04)):              # two coils that whine against each other
        f = np.interp(up, [0, 1], [900 * r, 2350 * r]) * (1 + .003 * dsp.slow(sec, gen, 7, -1, 1))
        x = (dsp.osc(f) + .3 * dsp.osc(f * 2.01)) * dsp.slow(sec, gen, 3, .3, 1, 1.5)
        s.at(level(dsp.shape(x, dsp.env([(0, 0), (1.6, .1), (4.6, .8), (6.7, 1), (sec, 0)], sec, "cos"))), 0, az, 1.4, 25, g)
    air = dsp.sweep_filter(dsp.pink(sec, gen, .5), "band", dsp.env([(0, 200), (3, 600), (6.8, 1900), (sec, 700)], sec, "exp"), 1.2)
    s.add(space.wash(level(dsp.shape(air, e)), "server", .8), 0, .20)
    s.add(level(dsp.shape(dsp.soften(dsp.osc(dsp.env([(0, 31), (sec, 43)], sec)) * 1.6, 1.3), e)), 0, .36)
    for t in (3.1, 4.25, 4.33, 5.6, 6.35):                                  # it arcs, now and then
        a = [.745, 1.043, 1.532, 1.612, 1.795][int(gen.integers(0, 5))]
        s.at(level(dsp.fade(clip(396240, a, a + .05, 700), .0005, .02)), t, gen.uniform(-90, 90), 1.2, gen.uniform(-20, 40), gen.uniform(.05, .12))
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


@sfx("scene.relay", "scene", 4, level=-12, vary=(.04, .1))
def relay(gen, take):
    """A contactor falls in: the armature, its spring, the box it sits in."""
    c, a = RELAY[take]
    box = dsp.modal([(310, 1, .035), (690, .6, .025), (1430, .4, .015)], .12, gen, .0006, .08) * .1
    return dsp.mix(.17, [(seg(c, a, a + .07, 160, None, 6), 0, 1), (level(box), .0005, .4), (seg(262510, 7.115, 7.16, 700, None, 6), .012, .3)])


@sfx("scene.gateBeep", "scene", 1, level=-4, vary=(0, .02))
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


@sfx("scene.page", "scene", 4, level=-5, vary=(.04, .1))
def page(gen, take):
    """One sheet of an exercise book goes over."""
    c, a, b = [(426224, 2.24, 2.80), (405320, .02, .62), (426224, 4.02, 4.58), (332112, .46, 1.02)][take]
    x = clip(c, a, b, 70, None, 3)
    n = len(x) / dsp.SR
    x = dsp.shape(level(x), dsp.env([(0, 0), (.03, .8), (n * .7, 1), (n, 0)], n, "cos"))
    land = dsp.modal([(190, 1, .05), (330, .5, .04)], .12, gen, .003, .08) * .1
    return dsp.mix(n + .1, [(x, 0, 1), (level(land), n * .72, .12)])


@sfx("scene.tick", "scene", 2, level=-16, vary=(.02, .06))
def tick(gen, take):
    """The wall clock."""
    c, a = [(363623, .117), (370337, .095)][take]
    return dsp.mix(.2, [(seg(c, a, a + .14, 180, None, 4), 0, 1), (level(dsp.modal([(520, 1, .04), (1180, .5, .02)], .12, gen, .0004) * .1), 0, .3)])


@sfx("scene.wiper", "scene", 2, level=-9, vary=(.02, .05))
def wiper(gen, take):
    """One wipe over wet glass, .70 s: the motor takes the load, rubber, and the turn at the end."""
    c, a, b = [(50903, .62, 1.44), (50903, .56, 1.46)][take]
    x = dsp.resample(clip(c, a, b, 50, None, 3), (b - a) / .70)
    x = dsp.shape(level(x), dsp.env([(0, 0), (.03, .8), (.35, 1), (.64, 1), (.70, 0)], .70, "cos"))
    motor = dsp.lp(buzz(.7, gen, 46, .2), 500) * dsp.env([(0, 0), (.08, 1), (.58, .9), (.7, 0)], .7, "cos")
    return dsp.pad_to(dsp.mix(.70, [(x, 0, 1), (level(motor), 0, .10)]), .70)


@sfx("scene.swallow", "scene", 2, level=-8, vary=(.03, .08))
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
    a = [1.02, 3.12, 5.30][take]
    k = keystrokes()
    x = dsp.fade(level(clip(395239, a, a + .74, 60, None, 3)), .004, .05)
    return dsp.mix(1.12, [(x, .03, 1), (pick(k, take + 2), .86, 1.1), (low_thud(gen, 145, .1), .86, .45)])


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
    x = level(clip(369839, a, a + .9, 70, None, 3)[:n_of(.44)])
    x = dsp.fade(dsp.shelf(x, 3000, -5), .012, .03)
    return dsp.mix(1.25, [(x, 0, 1), (x, .62, .95), (cloth(.3, gen, -20), .1, 1)])


@sfx("foley.phoneTap", "foley", 3, level=-14, vary=(.04, .12))
def phone_tap(gen, take):
    """A fingertip on glass."""
    a = [.26, .345, .435][take]
    return dsp.mix(.2, [(seg(406661, a, a + .05, 200, 9000, 8), 0, 1), (low_thud(gen, 210, .06), 0, .3)])


@sfx("foley.radio", "foley", 2, level=-5, vary=(.02, .08))
def radio_knob(gen, take):
    """The knob clicks over, the speaker thumps, and the set wakes up between two stations."""
    sec = 1.7
    st = speech.speaker(speech.static(sec, gen, 1.6), 300, 4200, 2)
    e = dsp.env([(0, 0), (.10, .5), (.32, 1), (1.0, .8), (sec, 0)], sec, "cos")
    het = speech.speaker(speech.heterodyne(sec, gen, 500, 1500), 300, 4200, 1.5)
    return dsp.mix(1.95, [(seg(262510, 7.11, 7.17, 250, None, 4, -4), .05, .7), (low_thud(gen, 150, .12), .055, .6), (dsp.shape(level(st), e), .10, .8),
                          (dsp.shape(level(het), e), .12, .16)])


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


def leaves(fsid, start, end, gen, thud):
    """A door that takes as long as the one in the game: how it starts, straight into how it arrives."""
    a, b = (level(clip(fsid, *t, 50, 11000, 5)) for t in (start, end))
    lap = n_of(.12)
    ramp = np.sqrt(np.linspace(0, 1, lap))
    y = np.concatenate([a[:-lap], a[-lap:] * ramp[::-1] + b[:lap] * ramp, b[lap:]])
    home = len(a) - lap + np.argmax(dsp.follower(b, .002, .03))
    return dsp.mix(len(y) / dsp.SR, [(dsp.fade(y, .02, .35), 0, 1), (low_thud(gen, thud, .3), max(0, home / dsp.SR - .01), .8)])


@sfx("lift.doors", "foley", 2, level=-3, vary=(.02, .04), tails=("hall",), tail_takes=1)
def lift_doors(gen, take):
    """The lock lets go, the leaves run apart and knock home. Nine tenths of a second, like the picture."""
    return leaves(*[(413450, (.80, 1.36), (2.74, 3.75)), (257905, (1.14, 1.66), (2.86, 3.85))][take], gen, 72)


@sfx("lift.doorsClose", "foley", 2, level=-3, vary=(.02, .04), tails=("hall",), tail_takes=1)
def lift_doors_close(gen, take):
    """And together again: the chain, the rubber lips, the lock, one second on."""
    return leaves(*[(413451, (1.44, 1.98), (2.86, 3.90)), (257900, (1.04, 1.60), (3.0, 4.30))][take], gen, 64)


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


@sfx("scene.carPass", "scene", 2, level=-7, vary=(.02, .06), wet=0)
def car_pass(gen, take):
    """A car goes by outside the west gate, loudest at 1.22 s; how far away it is comes from the scene."""
    c, a, b, top = [(275164, 4.08, 7.60, 9000), (371200, 6.38, 9.70, 3500)][take]
    sec = b - a
    x = level(clip(c, a, b, 55, top, 8))
    return dsp.shape(x, dsp.env([(0, 0), (.5, .7), (1.22, 1), (sec * .75, .7), (sec, 0)], sec, "cos"))


@sfx("scene.bikeBell", "scene", 1, level=-6, vary=(.01, .04), wet=.3)
def bike_bell(gen, take):
    """Two strikes on a handlebar bell."""
    from recipes.anomaly import bike_bells
    b = bike_bells()
    return dsp.mix(1.5, [(b[6], 0, .85), (b[7], .166, 1)])
