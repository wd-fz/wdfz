"""The crowds, the chairs and the ring of the endings. Every step, chair and turn of the head falls where the
picture has it: the numbers are the shots' own (ending_cut.gd, last_bell.gd, cut_classmate.gd)."""
import numpy as np

import dsp
import space
from dsp import db, n_of
from material import clip, level, pick
from recipes.common import Scene, cloth, low_thud, made, sub_hit, warp
from recipes.world import hits
from registry import sfx

CYCLE = .98                          # one walking cycle of the figures


def ease(a, b, x):
    k = np.clip((x - a) / (b - a), 0, 1)
    return k * k * (3 - 2 * k)


def when(a, b, share):
    """The moment at which `ease(a, b, …)` has come this far."""
    return a + (b - a) * (.5 - np.sin(np.arcsin(1 - 2 * share) / 3))


def heels(rate, phase, end):
    """Seconds at which a figure's shoes land, its walk running at `rate` from `phase`, and how many that makes.
    In the clip the left heel lands after a quarter of the cycle, the right one half a cycle later."""
    n = int(np.ceil((phase / CYCLE - .25) * 2))
    while (t := ((n / 2 + .25) * CYCLE - phase) / rate) < end:
        yield t, n
        n += 1


def seen(eye, to, at):
    """Where the camera has a point: degrees to its right, metres, degrees up."""
    eye, at = np.asarray(eye, float), np.asarray(at, float)
    look, d = np.asarray(to, float) - eye, at - eye
    fx, fz = look[[0, 2]] / np.hypot(look[0], look[2])
    side, ahead = d[2] * fx - d[0] * fz, d[0] * fx + d[2] * fz
    return np.degrees(np.arctan2(side, ahead)), float(np.linalg.norm(d)), np.degrees(np.arctan2(d[1], np.hypot(side, ahead)))


SHOES = (1.0, .93, 1.07, .88, 1.03, .97, 1.11, .91, 1.05, .95)


def shoe(key, who, n, gen, short=None):
    """Everybody walks in a pair of their own. `short`: what a crowd leaves of a step, in seconds."""
    x = dsp.resample(made(key, (n * 3 + who * 5) % 8), SHOES[who % 10] * (1 + gen.uniform(-.015, .015)))
    if short:
        top = np.argmax(dsp.follower(x, .001, .01))
        x = level(dsp.fade(x * np.exp(-np.maximum(0, np.arange(len(x)) - top) / (short * dsp.SR)), 0, .03))
    return dsp.shelf(dsp.hp(x, 95), 2600, (-3, 1, -5, 0, 2)[who % 5]) * gen.uniform(.82, 1.0)      # the low end of ten recordings adds up to a rumble


# ---- the visitors ----

FRENCH, GERMAN = (346960, 244947)    # a street market in Albi, a flea market


def talk(cid, a, b, back=0.0):
    """Somebody talking in the open; `back`: how far they have turned away."""
    x = dsp.fade(clip(cid, a, b, 190, 5200, 12 if cid == FRENCH else 20), .06, .14)
    e = dsp.follower(x, .012, .11)
    x = x * np.clip(e / (np.percentile(e, 80) * .55), .12, 1) ** 1.2                             # between the words only what is needed to breathe
    return level(dsp.shelf(dsp.lp(x, 5200 - 2600 * back), 1500, -7 * back))


@sfx("scene.visitors", "scene", 1, level=-7, vary=(0, .02), wet=.05)
def visitors(gen, take):
    """Four guests walk out through the gate and I am the last. One asks something in German, one answers in French."""
    sec = 5.6
    s = Scene(sec, "out", .8)
    eye = lambda t: (.31, 1.61, 6.35 - .842 * t)
    to = lambda t: (-.095, 1.31, 1.7 - t)
    guest = lambda i, t, y: (.445 - (i % 2) * .89, y, 1.4 + .94 * i - 1.23 * t)
    for i in range(4):
        for t, n in heels(1.0, .18 * i, 5.2):
            az, d, el = seen(eye(t), to(t), guest(i, t, .02))
            s.at(shoe("step.road", i, n, gen), t, az, d, el, .62 / max(1, d / 2.2))
            if i > 1:
                s.at(cloth(.34, gen, -9), max(0, t - .16), az, d, 0, .26 / max(1, d / 2.2))
    for k in range(8):                                                                        # mine
        s.at(shoe("step.road", 7, k, gen), .31 + .63 * k, 12 - 24 * (k % 2), 1.6, -76, .40, wet=.5)
    for cid, a, b, t, who, back, g in ((GERMAN, 11.12, 12.62, .25, 1, .75, .60), (FRENCH, 2.18, 3.92, 1.92, 2, .55, .74),
                                       (GERMAN, 2.55, 4.05, 3.55, 0, .9, .50), (FRENCH, 4.30, 5.45, 4.25, 2, .7, .50)):
        x = talk(cid, a, b, back)
        n = len(x) / dsp.SR
        p = [seen(eye(q), to(q), guest(who, q, 1.55)) for q in (t, t + n)]
        s.path(x, t, [(0, p[0][0]), (n, p[1][0])], [(0, p[0][1] / p[0][1]), (n, p[1][1] / p[0][1])], 0, g, .8)
    return s.done(.5)


@sfx("scene.halt", "scene", 1, level=-6, vary=(0, .02), wet=.05)
def halt(gen, take):
    """Two people run up from inside the school. At the line of the gate they stand still."""
    s = Scene(3.0, "out", 1.1)
    # 1.65 s after it begins the picture cuts from the guests to the guard's list, with the two to the left of it
    for who, (lag, side, rest) in enumerate(((0, 158, (-49, 3.4)), (.13, 172, (-28, 3.0)))):
        t, k = .02 + lag, 0
        while t < 1.62 + lag:
            left = 1.75 + lag - t
            x = shoe("step.road", who + 1, k, gen)
            x = dsp.mix(.5, [(x, 0, 1), (low_thud(gen, 84 - 8 * who, .2), 0, .9)])
            s.at(x, t, side - 20 * (k % 2) * (1 - who), max(3.2, 7.2 * left), -8, .95 / max(1, (7.2 * left / 3.4) ** .8))
            t += .285 + .012 * who
            k += 1
        grit = dsp.fade(dsp.bp(dsp.pink(.30, gen, .5), 700, 6500) * (1 + 1.6 * dsp.slow(.30, gen, 38, 0, 1, 2)), .015, .2)
        s.at(dsp.mix(.5, [(level(grit), 0, .55), (made("step.road", 5 + who), .10, 1), (low_thud(gen, 78, .22), .10, 1.1)]), 1.66 + lag * 1.4, rest[0], rest[1], -20, .82)
        s.at(cloth(.5, gen, -3), 1.70 + lag * 1.4, rest[0], rest[1], 8, .5)
    return s.done(.8)


@sfx("scene.street", "scene", 1, level=-9, vary=(0, .02), wet=.05)
def street(gen, take):
    """Outside the gate. The guests stand about and talk; then they walk on, and there is only the road."""
    sec = 10.0
    s = Scene(sec, "out", .9)
    for cid, a, b, t, az, d, back, g in ((GERMAN, 4.15, 6.0, .15, -36, 2.6, .5, .62), (FRENCH, 4.28, 6.18, 1.55, 29, 2.7, .4, .74), (GERMAN, 7.7, 9.0, 2.3, -14, 2.0, .6, .5),
                                         (FRENCH, 6.16, 8.5, 3.30, 29, 2.7, .3, .66), (GERMAN, 12.0, 13.1, 4.4, -36, 2.6, .6, .5)):
        s.at(talk(cid, a, b, back), t, az, d, 2, g)
    for i in range(4):                                                                        # 15 s: they go
        side = (-1.6 + i, -2 - (i % 2) * .6)
        for t, n in heels(1.0, .23 * i + .1, 3.9):
            d = np.hypot(side[0], side[1] - 1.2 * t)
            s.at(shoe("step.road", i, n, gen), 4.9 + t, np.degrees(np.arctan2(side[0], -side[1] + 1.2 * t)), d, -20, .62 / max(1, d / 2) ** 1.2)
    away = dsp.shape(talk(FRENCH, 8.8, 10.4, .8), dsp.env([(0, 1), (1.6, .35)], 1.6))
    s.at(dsp.lp(away, 1700), 6.3, 14, 7, 0, .32)
    s.at(dsp.lp(talk(GERMAN, 2.55, 4.0, 1.0), 1200), 7.9, 8, 11, 0, .14)
    return s.done(1.0)


@sfx("scene.pat", "scene", 1, level=-9, vary=(.02, .04), wet=0)
def pat(gen, take):
    """A hand on my shoulder, twice, lightly."""
    s = Scene(.9, "out", .3)
    for t, g in ((.03, 1), (.29, .8)):
        x = dsp.mix(.3, [(dsp.fade(cloth(.16, gen, -2), .003, .08), 0, .8), (low_thud(gen, 150, .12), 0, 1.6), (level(dsp.fade(dsp.bp(dsp.pink(.05, gen, .8), 300, 2600), .002, .03)), 0, .5)])
        s.ear(x, t, 128, .19, -42, g, .15)
    s.ear(cloth(.5, gen, -8), .34, 128, .19, -42, .4, .15)
    return s.done(.2)


# ---- school is out ----

def drag(i, sec, gen):
    """The legs of one chair over terrazzo, ten centimetres: it sticks, slides, and stands."""
    a = (.62, 1.1, 1.62, 3.9, 4.42, 4.9, 5.42, 6.2, 7.2, 8.0, 8.6, 9.2, 9.8, 10.6, 11.4, 12.0, 12.62, 16.4, 17.0, 17.6, 23.4, 24.0, 24.72, 25.2)[i % 24]
    r = (1.0, 1.22, .9, 1.35, 1.1, .96, 1.28)[i % 7]
    k = np.linspace(0, 1, n_of(sec))
    speed = np.clip(6 * k * (1 - k), 0, 1.5) / 1.5
    wood = dsp.resample(clip(188204, a, a + (sec + .1) * r, 110, 9000, 8), r)[:n_of(sec)]
    judder = dsp.slow(sec, gen, (17, 24, 31)[i % 3], 0, 1, 1.6)
    x = level(dsp.shape(dsp.pad_to(wood, sec), speed ** .8 * (.18 + judder)))
    f = (780, 1130, 940, 1420, 660, 1260)[i % 6] * gen.uniform(.94, 1.06)
    bark = dsp.stick_slip(sec, gen, f * .22 * (.7 + .5 * speed), speed ** .6, [(f, 1, .02), (f * 2.3, .6, .014), (f * 4.1, .35, .008)], .2)
    bark = level(dsp.shape(bark, speed)) if np.any(bark) else x * 0
    foot = pick(hits(137080, (.24,), .16, 60), 0)
    return dsp.mix(sec + .3, [(x, 0, .9), (bark, 0, (.85, .2, .5, 1.05, .15)[i % 5]), (warp(foot, gen, .12) * .7, 0, .5), (warp(foot, gen, .12), sec - .03, 1.0 + .4 * (i % 3 == 0)), (low_thud(gen, 120, .1), 0, .3)])


@sfx("scene.chairs", "scene", 1, level=1, vary=(0, .02), wet=.08)
def chairs(gen, take):
    """A whole class pushes its chairs back within two seconds, and so do the classes above, below and next door.
    Nobody says a word: when it is over there is only the room."""
    sec = 4.1
    s = Scene(sec, "room", .7)
    far = np.zeros(n_of(sec + 1))
    for i in range(24):
        a, b = (when(0, 4, share / 3 + .012 * i) for share in (.02, .48))
        up = when(0, 4, .45 / 3 + .012 * i)
        spot = np.array([(-.7, 1.3, 3.3, 5.3)[i % 4], 0, (-3.89, -3.11, -.89, -.11, 2.11, 2.89)[i // 4]])
        p = ease(0, 4, a)
        az, d, _ = seen((5 - .36 * p, 1.32 + .63 * p, 3.2), (-1, 1.13 + .17 * p, 0), spot)
        el = -np.degrees(np.arcsin(min(.95, 1.4 / d)))
        x = drag(i, b - a, gen)
        s.at(x, a, az, d, el, 1.05 / max(1.0, d / 1.8) ** 1.1)
        s.at(cloth(.46, gen, -4), up - .1, az, d, el / 3, .42 / max(1.0, d / 1.8))
        if i % 3 == 1:
            s.at(made("step.tile", i % 8), up + gen.uniform(.05, .2), az, d, el, .34 / max(1.0, d / 1.8))
        if i % 7 == 2:
            s.at(dsp.fade(made("step.squeak", i % 5), .002, .03), up, az, d, el, .16 / max(1.0, d / 1.8))
        j = n_of(a + gen.uniform(.05, .5))
        m = min(len(x), len(far) - j)
        far[j:j + m] += x[:m] * gen.uniform(.5, 1)
    dull = dsp.lp(dsp.lp(far, 420), 900)
    for az, el, late, g in ((10, 70, .20, .40), (-92, 5, .42, .26), (170, -70, .66, .24)):        # each a little later than the last
        y = space.put(dull, "room", 3.0, az, el, 1.4, blocked=.4)
        s.add(y * (db(-20) / db(dsp.loudest(y))), late, g)
    return s.done(1.2)


STAIRS = np.array([(0, 0, -2.85), (0, 0, -.3), (-1.25, 0, .8), (-1.25, 1.6, 5.6), (-1.25, 1.6, 6.3), (1.25, 1.6, 6.3), (1.25, 1.6, 5.6), (1.25, 3.2, .8), (0, 3.2, -.3), (0, 3.2, -2.85)])


@sfx("scene.flight", "scene", 1, level=-3, vary=(0, .02), wet=.08)
def flight(gen, take):
    """Ten people come down the stairs past me at one pace, and the rest of the school in the shafts behind. Only feet."""
    sec = 4.3
    s = Scene(sec, "stair", .42)
    along = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(STAIRS, axis=0), axis=1))])
    on = lambda d: np.array([np.interp(d, along, STAIRS[:, k]) for k in range(3)])
    for i in range(10):
        for t, n in heels(.98, .289 * i, 4.05):
            way = 3.7 + 1.295 * i - 1.18 * t
            if way < 0:
                continue
            u = t / 4
            az, d, el = seen((-.61 - .065 * u, 3.14 + .32 * u, 2.47 + .58 * u), (.17, 2.79, 5.7), on(way))
            tread = "step.tile" if 9.3 < way < 13.2 or way < 4.2 else "step.stair"
            x = shoe(tread, i, n, gen, .045)
            if tread == "step.stair":
                x = dsp.mix(.5, [(x, 0, 1), (low_thud(gen, 118 + 7 * i, .1), 0, .3)])
            s.at(x, t, az, d, el, .95 / max(1, d / 2.0) ** 1.15)
            if d < 3.4:
                s.at(cloth(.36, gen, -8), max(0, t - .17), az, d, el / 2, .4 / max(1, d / 2.0))
    for a, az, g in ((8.2, 60, .13), (12.4, -120, .11)):                                      # the other stairs
        x = dsp.lp(dsp.flat(clip(361172, a, a + sec, 110, 3000, 8), 1.0, .5), 750)
        y = space.wash(dsp.resample(x, .92)[:n_of(sec)], "stair", 2.2, seed=int(abs(az)))
        s.add(y * (db(-20) / db(dsp.loudest(y))) * dsp.env([(0, 1), (sec, .55)], sec)[:, None] if len(y) == n_of(sec) else y[:n_of(sec)] * (db(-20) / db(dsp.loudest(y))), 0, g)
    return s.done(.5)


@sfx("scene.leaving", "scene", 1, level=-7, vary=(0, .02), wet=.05)
def leaving(gen, take):
    """Eight pupils walk out past me and none of them talks. Then I look back, and one floor after another is cut off."""
    sec = 6.0
    s = Scene(sec, "out", .9)
    for i in range(8):
        pace = 7.17 + .42 * (i % 3)
        for t, n in heels(pace / 6 / 1.25, .21 * i, 3.55):
            v = t / 6
            at = (-2.05 + (i % 3 - 1) * 1.071 + .174 * np.sin(1.92 * i), .014, 4.8 - .935 * i - v * pace)
            az, d, el = seen((.64, 1.36, -7.62 - 4 * v), (-1.86, 1.96, -.49 - 3 * v), at)
            s.at(shoe("step.road", i, n, gen, .08), t, az, d, el, .95 / max(1, d / 2.4) ** .9)
            if d < 5:
                s.at(cloth(.34, gen, -8), max(0, t - .16), az, d, 0, .4 / max(1, d / 2.4))
    tubes = lambda n, k: sum(dsp.osc(100.0 * h * (1 + .0006 * k), n) * a for h, a in ((1, 1), (2, .5), (3, .55), (5, .3), (7, .2), (11, .1)))
    for k in range(5):                                                                        # 15.6 s: the building
        off = 4.08 + .33 * k
        el = float(np.degrees(np.arctan2(2.55 + 3.2 * k - 8.5, 20)))
        hum = dsp.shape(level(dsp.lp(tubes(off - 3.55, k), 1500)), dsp.env([(0, 0), (.12, 1), (off - 3.59, 1), (off - 3.55, 0)], off - 3.55, "cos"))
        s.at(hum, 3.55, -12 + 6 * k, 20, el, .055, wet=1.4)
        click = dsp.mix(.5, [(made("scene.relay", k % 4), 0, .8), (low_thud(gen, 96 - 6 * k, .3), .002, 1.3)])
        s.at(dsp.lp(click, 2600), off, -12 + 6 * k, 20, el, .34 + .03 * k, wet=1.8)
    return s.done(.35)


# ---- the ring ----

@sfx("scene.crossing", "scene", 1, level=0, vary=(0, 0), wet=.06)
def crossing(gen, take):
    """The ring in the laboratory from the first current to the far side. Three rails close, the field stands; while I
    look back at the class it hums behind me; then I am drawn through, paper goes past my ears, and it is quiet."""
    sec = 11.0
    s = Scene(sec, "server", .7)
    # degrees, metres and degrees up to the ring, from the camera's own path
    path = ((0, -1, 2.4, -4), (1.4, -1, 2.7, -1), (2.8, 0, 3.4, 4), (3.8, 0, 3.4, 4), (4.4, 0, 4.0, 3), (4.8, 0, 4.0, 3), (5.0, 5, 3.9, 3), (5.2, 24, 3.7, 3), (5.4, 54, 3.3, 3), (5.6, 89, 2.9, 3), (5.8, 123, 2.6, 3),
            (6.0, 149, 2.3, 3), (6.2, 160, 2.3, 3), (7.4, 160, 2.3, 3), (7.6, 150, 2.3, 3), (7.8, 122, 2.6, 3), (8.0, 84, 2.9, 3), (8.2, 47, 3.4, 3), (8.4, 17, 3.8, 3), (8.6, 1, 4.0, 3), (8.8, 0, 3.7, 3), (9.0, 0, 3.2, 2),
            (9.2, 0, 2.4, 1), (9.4, 0, 1.4, 0), (9.56, 0, .5, 0), (9.62, 60, .35, 0), (9.70, 178, .6, 0), (9.8, 180, 1.1, 0), (10.0, 180, 2.4, 0), (10.4, 180, 4.9, 0), (11.0, 180, 8.7, 0))
    turn = lambda shift: [(t, az + shift) for t, az, _, _ in path]
    near = [(t, max(1.15, d) / 3.4) for t, _, d, _ in path]
    up = [(t, el) for t, _, _, el in path]
    # past the far side of the ring its sound stays behind, dull and small
    behind = dsp.env([(0, 1), (9.56, 1), (9.72, .30), (10.3, .10), (sec, .05)], sec, "cos")
    drift = 1 + .004 * dsp.slow(sec, gen, .8, -1, 1)
    for k, (shift, f0) in enumerate(((-15, 50.0), (15, 50.55))):                              # the windings
        f = f0 * drift * dsp.env([(0, .86), (2.9, 1), (8.8, 1), (9.6, 1.16), (sec, 1.05)], sec, "cos")
        body = np.zeros(n_of(sec))
        for at, partials in ((.10, ((1, .7), (2, 1))), (.72, ((3, .45), (4, .7))), (1.42, ((6, .5), (8, .34))), (2.12, ((12, .24), (17, .13), (24, .08)))):   # every rail wakes a little more of it
            body += sum(dsp.osc(f * h) * a for h, a in partials) * dsp.env([(0, 0), (at, 0), (at + .5, 1), (sec, 1)], sec, "cos")
        body = dsp.sweep_filter(np.tanh(body * .8), "low", dsp.env([(0, 220), (2.9, 3000), (4.6, 2100), (8.6, 2100), (9.5, 5200), (9.75, 420), (sec, 200)], sec, "exp"), .8)
        e = dsp.env([(0, 0), (.12, .06), (.7, .22), (1.5, .45), (2.6, .95), (3.05, 1.1), (4.2, .85), (8.5, .8), (9.5, 1), (sec, 1)], sec, "cos")
        s.path(level(dsp.shape(body, e * behind)), 0, turn(shift), near, up, .50, .8)
    for shift, r, g in ((-22, 1.0, .055), (22, 1.0595, .045)):                                 # what the glass does
        f = dsp.env([(0, 880), (3.0, 2350), (8.6, 2350), (9.6, 2900), (sec, 2500)], sec, "exp") * r * (1 + .0025 * dsp.slow(sec, gen, 6, -1, 1))
        x = (dsp.osc(f) + .3 * dsp.osc(f * 2.01)) * dsp.slow(sec, gen, 2.6, .35, 1, 1.4)
        s.path(level(dsp.shape(x, dsp.env([(0, 0), (1.2, .1), (2.9, 1), (4.4, .5), (8.5, .45), (9.5, 1), (9.75, 0), (sec, 0)], sec, "cos"))), 0, turn(shift), near, up, g, .8)
    swirl = sum(np.clip(dsp.osc(r, sec, 2.1 * k), 0, 1) ** 2 for k, r in enumerate((.63, .86, 1.21)))       # three streams of light, each at its own pace
    x = dsp.shape(dsp.bp(dsp.pink(sec, gen, .3), 1900, 7500), (.25 + swirl) * dsp.env([(0, 0), (1.9, 0), (3.0, 1), (4.4, .8), (8.6, .8), (9.5, 1), (9.7, .1), (sec, 0)], sec, "cos"))
    s.path(level(x), 0, turn(0), near, up, .15, .6)
    for i, t in enumerate((.70, 1.40, 2.10)):                                                 # rail after rail
        x = dsp.mix(.9, [(made("scene.relay", i), 0, .7), (low_thud(gen, 88 + 14 * i, .3), .004, 2.0), (level(dsp.modal([(410 + 90 * i, 1, .22), (1130 + 210 * i, .5, .12), (2790, .25, .06)], .8, gen, .001)), .004, .30)])
        s.at(x, t, (-14, 14, 0)[i], 2.7, (-10, -10, 14)[i], .62)
    # 1.8 to 3 s: the field opens and takes the room's air with it
    gust = dsp.sweep_filter(dsp.pink(1.5, gen, .4), "band", dsp.env([(0, 260), (1.15, 1700), (1.5, 500)], 1.5, "exp"), 1.4)
    s.at(level(dsp.shape(gust, dsp.env([(0, 0), (1.12, 1), (1.2, .5), (1.5, 0)], 1.5, "cos"))), 1.85, 0, 3.3, 4, .34)
    s.add(sub_hit(58, 31, 1.3, 1, .02), 3.0, .5)
    # the pull: air going past both ears towards it, stronger until I am in it
    for az in (-95, 95):
        x = dsp.sweep_filter(dsp.pink(sec, gen, .45), "band", dsp.env([(0, 300), (3, 420), (8.6, 420), (9.6, 2300), (9.8, 3600), (sec, 5200)], sec, "exp"), .9)
        x = x * (1 + .5 * dsp.slow(sec, gen, 3.5, -1, 1))
        s.at(level(dsp.shape(x, dsp.env([(0, 0), (2.2, 0), (3.2, .16), (5.0, .10), (8.6, .13), (9.45, .75), (9.62, 1), (9.80, .42), (10.5, .22), (sec, .12)], sec, "cos"))), 0, az, 1.2, 0, .26, wet=.3)
    s.add(sub_hit(74, 27, .9, 1, .012), 9.60, .75)                                            # the lip of it
    s.add(level(dsp.shape(dsp.soften(dsp.osc(dsp.env([(0, 33), (sec, 41)], sec)) * 1.6, 1.3), dsp.env([(0, 0), (2.8, .8), (4.5, .5), (8.6, .5), (9.5, 1), (9.7, .1), (sec, 0)], sec, "cos"))), 0, .30)
    for i in range(7):                                                                        # the pages hang where the picture has them
        a = 2.59 * i + .44
        t = 9.63 + (.96 + 1.163 * i) / 6.37
        if t > 10.85:
            break
        r = .33 + .037 * i
        page = dsp.fade(made("scene.page", i % 4)[:n_of(.32)], .03, .16)
        az = 85 if np.cos(a) > 0 else -85
        s.path(dsp.shelf(page, 3000, 3), t - .12, [(0, az * .35), (.12, az), (.32, az * 2)], [(0, 1.2), (.12, r), (.32, 1.6)], 30 * np.sin(a), .16, .3)
    return s.done(.25)
