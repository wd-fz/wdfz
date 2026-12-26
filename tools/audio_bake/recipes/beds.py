"""Continuous layers. The calm ones are what an empty school sounds like when nothing happens: air in
a long corridor, a draught that finds a gap, the building settling. Most of it is close to silence and
it breathes slowly; the tense ones add slow metal, a crowd too far away to make out, and pressure.

Left and right are separate grains of the same recording, so the layers sit around the listener."""
import numpy as np

import dsp
import space
from dsp import SR, db, n_of, seamless, slow
from material import clip, level
from recipes.common import cloth
from registry import bed

XF = 4.0


def wide(src, sec, gen, grain=2.4, density=3.0, common=.45, cents=0.0):
    """Texture from a mono recording with a partly shared centre."""
    m = dsp.texture(src, sec, grain, gen, density, pitch_cents=cents)
    a = dsp.texture(src, sec, grain, gen, density, pitch_cents=cents)
    b = dsp.texture(src, sec, grain, gen, density, pitch_cents=cents)
    k = np.sqrt(1 - common)
    return np.stack([m * np.sqrt(common) + a * k, m * np.sqrt(common) + b * k], 1)


def leveled(x, target):
    return x * db(target - dsp.loud_mean(x))


def breathe(x, sec, gen, rate, lo_db, hi_db, power=1.0, apart=.5):
    """Slow independent swells per side (periodic over the loop)."""
    base = slow(sec, gen, rate, 0, 1, power)
    out = x.copy()
    for c in range(2):
        e = base * (1 - apart) + slow(sec, gen, rate, 0, 1, power) * apart
        out[:, c] *= dsp.db_arr(lo_db + (hi_db - lo_db) * e)
    return out


def loop(x, sec, xf=XF):
    return seamless(x, sec, xf)


def steady(fn, x, pre=2.0):
    """Filter a loop so that it still is one: the filter has already heard its end when it begins."""
    k = n_of(pre)
    return fn(np.concatenate([x[-k:], x]))[k:]


def drift(sec, gen, make, times, gain=1.0):
    """Rare events folded around the loop point."""
    n = n_of(sec)
    out = np.zeros((n, 2))
    for t in times:
        s = dsp.stereo(make(gen)) * gain
        i = int(t * SR)
        while len(s):
            k = min(len(s), n - i)
            out[i:i + k] += s[:k]
            s, i = s[k:], 0
    return out


def sub(sec, gen, freqs, rate=.05):
    """Pressure more than tone: whole cycles over the loop, each partial swelling by itself."""
    t = np.arange(n_of(sec)) / SR
    out = np.zeros((len(t), 2))
    for f, a in freqs:
        k = round(f * sec) / sec
        for c in range(2):
            out[:, c] += a * np.sin(dsp.TAU * k * t + gen.uniform(0, dsp.TAU)) * slow(sec, gen, rate, .15, 1, 1.4)
    return out


# ---- what each place is made of ----

def corridor_air(sec, gen):
    """Vent air in a basement corridor, darkened: the floor under everything indoors."""
    x = wide(clip(362431, 0.3, 13.2, low=35), sec + XF, gen, 2.8)
    x = dsp.fir_eq(x, [(30, -10), (60, -1), (140, 0), (400, -5), (900, -11), (2500, -20), (6000, -30), (14000, -42)])
    return breathe(loop(x, sec), sec, gen, .06, -3, 1)


def draught(sec, gen, lo=140, hi=1500):
    """Wind in the abandoned end of an office building: it hums in the window gaps."""
    src = np.concatenate([clip(113173, .3, 10.9), clip(113176, .3, 7.3)])
    x = wide(src, sec + XF, gen, 3.6, 3.0, .15, 25)
    return loop(dsp.bp(x, lo, hi, 2), sec)


def ghost(sec, gen, times, semis=-5):
    """The letterbox: a wind that almost sings. Slowed, and left far down the corridor."""
    v = dsp.resample(clip(361414, 1.0, 17.5, low=160, high=2600, clean=8), 2 ** (semis / 12))

    def one(g):
        a = g.uniform(0, max(.1, len(v) / SR - 9))
        s = dsp.cut(v, a, a + 8.5) * np.sin(np.linspace(0, np.pi, n_of(8.5)))[:len(dsp.cut(v, a, a + 8.5))] ** 1.6
        return space.wash(dsp.norm(s, -8), "hall", 3.2, int(g.integers(1, 5)))
    return drift(sec, gen, one, times)


def stairwell_ring(sec, gen, semis=0):
    """The tail of a slammed stairwell door, stretched until only the building is left."""
    tail = clip(372901, .9, 7.6, low=70, high=2400)
    e = np.exp(np.linspace(0, 2.6, len(tail)))              # flatten the decay
    tail = dsp.norm(tail * e, -6)
    if semis:
        tail = dsp.resample(tail, 2 ** (semis / 12))
    k = (sec + XF) / (len(tail) / SR) * 1.02
    x = np.stack([sum(dsp.stretch(tail, k, w, dsp.rng("ring", semis, c, w)) for w in (.55, .8, 1.15)) for c in range(2)], 1)
    return loop(dsp.flat(x[:n_of(sec + XF)]), sec)


def outside_air(sec, gen, low=True):
    """Open air between buildings: broad, soft, no birds and no traffic; those come and go as events."""
    x = wide(clip(134953, .3, 13.4), sec + XF, gen, 3.2, 3, .2)
    x = dsp.fir_eq(x, [(30, -14), (80, -3), (200, 0), (600, -4), (1500, -10), (3500, -20), (8000, -32), (16000, -48)])
    return breathe(loop(x, sec), sec, gen, .05, -4, 1)


def night_wind(sec, gen):
    x = wide(clip(422859, .5, 10.8), sec + XF, gen, 3.0, 3, .15, 20)
    return loop(dsp.bp(x, 90, 1800), sec)


# ---- pads ----

SEC = 48.0


@bed("pad_in_calm")
def pad_in_calm(gen):
    air = leveled(corridor_air(SEC, gen), -30)
    wind = breathe(leveled(draught(SEC, gen), -36), SEC, gen, .07, -16, 3, 2.0, .7)
    ring = breathe(leveled(stairwell_ring(SEC, gen, -7), -40), SEC, gen, .045, -14, 2, 1.6, .5)
    far = ghost(SEC, gen, [15.0, 36.5]) * db(-28)
    return air + wind + ring + far + sub(SEC, gen, [(38, .012), (52, .008)])


@bed("pad_in_tense")
def pad_in_tense(gen):
    air = leveled(corridor_air(SEC, gen), -33)
    wind = breathe(leveled(draught(SEC, gen, 180, 2200), -34), SEC, gen, .09, -10, 3, 1.6, .7)
    ring = breathe(leveled(stairwell_ring(SEC, gen, -12), -33), SEC, gen, .06, -8, 3, 1.3, .6)
    high = breathe(leveled(stairwell_ring(SEC, gen, 6), -44), SEC, gen, .08, -18, 3, 2.0, .8)
    far = ghost(SEC, gen, [5.0, 18.0, 28.5, 40.0], -9) * db(-20)
    beat = sub(SEC, gen, [(36.5, .030), (39.0, .030), (54.6, .016), (57.9, .014)], .08)
    return air + wind + ring + high + far + beat


@bed("pad_day_calm")
def pad_day_calm(gen):
    air = leveled(outside_air(SEC, gen), -30)
    wind = breathe(leveled(night_wind(SEC, gen), -38), SEC, gen, .07, -14, 4, 1.8, .7)
    return air + wind


@bed("pad_day_tense")
def pad_day_tense(gen):
    air = leveled(outside_air(SEC, gen), -32)
    wind = breathe(leveled(night_wind(SEC, gen), -35), SEC, gen, .08, -10, 4, 1.6, .7)
    ring = breathe(leveled(stairwell_ring(SEC, gen, -12), -36), SEC, gen, .06, -10, 3, 1.4, .6)
    return air + wind + ring + ghost(SEC, gen, [10.0, 32.0], -9) * db(-24) + sub(SEC, gen, [(37, .022), (40, .02)], .07)


@bed("pad_night_calm")
def pad_night_calm(gen):
    air = leveled(outside_air(SEC, gen), -34)
    wind = breathe(leveled(night_wind(SEC, gen), -34), SEC, gen, .06, -16, 4, 2.0, .7)
    return air + wind + ghost(SEC, gen, [22.0], -10) * db(-28) + sub(SEC, gen, [(41, .008)])


@bed("pad_night_tense")
def pad_night_tense(gen):
    air = leveled(outside_air(SEC, gen), -36)
    wind = breathe(leveled(night_wind(SEC, gen), -32), SEC, gen, .08, -10, 4, 1.6, .7)
    ring = breathe(leveled(stairwell_ring(SEC, gen, -14), -33), SEC, gen, .06, -8, 3, 1.3, .6)
    return air + wind + ring + ghost(SEC, gen, [7.0, 25.0, 38.0], -10) * db(-21) + sub(SEC, gen, [(35.5, .03), (38.3, .03)], .07)


@bed("pad_garage_calm")
def pad_garage_calm(gen):
    """An old fan somewhere behind the pillars, and a lot of concrete."""
    fan = wide(clip(273620, .5, 15.5), SEC + XF, gen, 3.0, 3, .3)
    fan = loop(dsp.fir_eq(fan, [(30, -4), (70, 0), (160, -2), (400, -9), (1200, -20), (4000, -34), (12000, -50)]), SEC)
    fan = breathe(leveled(fan, -30), SEC, gen, .05, -4, 1)
    ring = breathe(leveled(stairwell_ring(SEC, gen, -16), -38), SEC, gen, .05, -12, 2, 1.5, .6)
    return fan + ring + sub(SEC, gen, [(31, .02), (46, .012)])


@bed("pad_garage_tense")
def pad_garage_tense(gen):
    x = pad_garage_calm(gen)
    ring = breathe(leveled(stairwell_ring(SEC, gen, -20), -31), SEC, gen, .06, -8, 3, 1.2, .6)
    high = breathe(leveled(stairwell_ring(SEC, gen, 3), -42), SEC, gen, .08, -18, 3, 2.0, .8)
    return x * db(-2) + ring + high + ghost(SEC, gen, [12.0, 31.0], -12) * db(-22) + sub(SEC, gen, [(33.2, .035), (35.9, .035)], .08)


# ---- the real school ----

@bed("class", 1)
def ordinary(gen):
    """A class at work on an afternoon like any other: pens, sleeves, and somebody else's games lesson beyond
    the windows on the right. None of it is loud. It is what the other side has not got, and what is missed there."""
    sec = 36.0
    air = steady(lambda q: dsp.fir_eq(q, [(30, -14), (80, -5), (180, 0), (600, 2), (1500, -2), (4000, -12), (12000, -30)]), corridor_air(sec, gen))
    one, two = level(clip(415026, .2, 22.3, 330, 5200, 12)), level(clip(84359, .3, 21.8, 700, 4200, 14))
    k = n_of(3.4)
    w = np.sin(np.pi / 2 * np.arange(k) / k)
    yard = np.concatenate([one[:-k], one[-k:] * np.sqrt(1 - w ** 2) + two[:k] * w, two[k:]])
    yard = dsp.lp(yard, 2900, 1)                                          # through glass, one pane open
    seen = sum(np.pad(space.put(dsp.lp(yard, lp, 1), "room", d, az)[:n_of(sec + XF)] * d * g, ((i, 0), (0, 0)))[:n_of(sec + XF)]
               for az, d, g, lp, i in ((62, 4.0, 1.0, 9000, 0), (104, 3.0, .8, 3000, 210), (138, 6.0, .6, 1800, 520)))
    pens = [clip(412155, .1, 3.72, 700, 9500), clip(337086, .2, 17.2, 450, 9500), clip(379887, 1.55, 3.8, 700, 9500), clip(379887, 4.45, 5.9, 700, 9500),
            clip(119144, 3.2, 6.35, 420, 9500), clip(392153, 5.6, 10.4, 420, 9500), clip(392153, 11.6, 24.6, 420, 9500)]
    room = np.zeros((n_of(sec), 2))
    for i in range(11):                                                   # who is writing, and who is stuck
        az, dist = (i * 137.5 + gen.uniform(-25, 25)) % 360 - 180, float(gen.choice([1.3, 1.8, 3.0, 5.0, 5.0, 8.0]))
        hand, at, line = gen.uniform(.93, 1.09), 0.0, []
        while at < sec:
            src = pens[int(gen.integers(0, len(pens)))]
            run = min(gen.uniform(.9, 4.6), len(src) / SR - .02)
            a = gen.uniform(0, len(src) / SR - run)
            line += [level(dsp.resample(dsp.fade(dsp.cut(src, a, a + run), .03, .06), hand)), np.zeros(n_of(gen.uniform(.4, 4.5) * (2 if i % 3 == 0 else 1)))]
            at += (len(line[-2]) + len(line[-1])) / SR
        track, m = np.zeros(n_of(sec)), np.concatenate(line)               # each begins somewhere else in the loop
        np.add.at(track, (np.arange(len(m)) + int(gen.uniform(0, len(track)))) % len(track), m)
        room += drift(sec, gen, lambda g: space.put(dsp.lp(track, 7000 - 500 * dist, 1), "room", dist, az) * dist ** .35, [0])
    sleeves = drift(sec, gen, lambda g: space.wash(cloth(g.uniform(.15, .5), g) * g.uniform(.2, 1), "room"), np.sort(gen.uniform(0, sec, 30)))
    return leveled(air, -42) + leveled(loop(seen, sec), -35.5) + leveled(room, -34.5) + leveled(sleeves, -43)


# ---- weather and machines ----

@bed("wind")
def wind(gen):
    sec = 44.0
    body = loop(dsp.bp(wide(clip(422859, .5, 10.8), sec + XF, gen, 2.6, 3, .1, 40), 60, 5200), sec)
    howl = loop(dsp.bp(wide(np.concatenate([clip(407013, .4, 12.2), clip(422974, .3, 5.2)]), sec + XF, gen, 3.2, 3, .1, 50), 220, 3000), sec)
    gust = loop(dsp.bp(wide(clip(182921, 2.8, 12.0), sec + XF, gen, 2.8, 2.4, .1), 80, 4200), sec)
    x = breathe(leveled(body, -26), sec, gen, .12, -9, 3, 1.4, .6)
    x += breathe(leveled(howl, -33), sec, gen, .10, -16, 5, 1.9, .8)
    x += breathe(leveled(gust, -32), sec, gen, .09, -18, 5, 2.0, .8)
    return x


@bed("rain", 1)
def rain(gen):
    """Not a shower: water coming down by the bucket, with no gap between the drops."""
    sec = 40.0
    wall = loop(wide(clip(414393, .3, 14.0, low=40), sec + XF, gen, 2.2, 3, .12), sec)
    near = loop(wide(clip(405460, .2, 8.6, low=60), sec + XF, gen, 1.6, 3, .08), sec)
    roar = loop(dsp.bp(np.stack([dsp.pink(sec + XF, gen, 1.4) for _ in range(2)], 1), 45, 420), sec)
    x = breathe(leveled(wall, -24), sec, gen, .14, -2, 2) + breathe(leveled(near, -26), sec, gen, .16, -3, 2)
    return x + breathe(leveled(roar, -31), sec, gen, .12, -5, 3, 1.4)


@bed("rain2", 1)
def rain2(gen):
    """The near ground: heavy single drops, puddles filling."""
    sec = 32.0
    big = loop(wide(clip(396483, .2, 9.7, low=70, clean=10), sec + XF, gen, 1.4, 3, .05, 60), sec)
    can = loop(wide(clip(348024, .2, 7.0, low=90), sec + XF, gen, 1.3, 3, .05), sec)
    plink = dsp.grains(sec, gen, 34, lambda g: dsp.bubble(g, g.uniform(900, 4200)) * g.uniform(.05, .5) ** 1.6)
    x = leveled(big, -25) + leveled(can, -28) + leveled(plink, -31)
    k = 5.5 * dsp.rms(x)                         # the hardest drops give way, like the ground does
    return np.tanh(x / k) * k


@bed("brolly", 1)
def brolly(gen):
    """Under one's own umbrella: every drop on tight cloth, a hand above the head; the rain further out."""
    sec = 32.0
    cloth_ = loop(wide(clip(141440, .3, None, low=90, high=11000), sec + XF, gen, 1.3, 3, .25, 60), sec)
    tent = loop(wide(clip(117625, .3, None, low=110, high=9000), sec + XF, gen, 1.4, 3, .2, 60), sec)
    drum = dsp.grains(sec, gen, 26, lambda g: dsp.modal([(g.uniform(130, 210), 1, .05), (g.uniform(280, 420), .6, .035), (g.uniform(900, 1700), .25, .012)], .12, g, .0008) * g.uniform(.1, .8) ** 1.5)
    x = leveled(cloth_, -26) + leveled(tent, -29) + leveled(drum, -30)
    k = 5.0 * dsp.rms(x)
    return breathe(np.tanh(x / k) * k, sec, gen, .14, -2, 2)


def splice(x, sec, gen, run=(.5, 1.1), xf=.12, look=.09):
    """More of a running engine: pieces of it joined where the strokes line up."""
    n, k = n_of(sec), n_of(xf)
    out = x[:n_of(run[1])].copy()
    look = n_of(look)
    while len(out) < n:
        m = n_of(gen.uniform(*run))
        i = int(gen.uniform(0, len(x) - m - look - k))
        tail = out[-k:]
        c = [float(np.dot(tail, x[i + j:i + j + k])) for j in range(0, look, 8)]
        i += int(np.argmax(c)) * 8
        w = np.sin(np.pi / 2 * np.arange(k) / k) ** 2
        s = x[i:i + m].copy()
        s[:k] = s[:k] * w + tail * (1 - w)
        out = np.concatenate([out[:-k], s])
    return out[:n]


@bed("engine", 3)
def engine(gen):
    """The saloon's engine from inside, running. Its pitch follows the speed."""
    sec = 11.0
    raw = clip(401550, .05, 3.08, 28, 7000)
    x = splice(raw, sec + 1.2, gen)
    k = n_of(.09)
    # close the loop on a stroke
    head, end = x[:n_of(.3)], n_of(sec)
    c = [float(np.dot(head, x[end + j:end + j + len(head)])) for j in range(0, k, 4)]
    n = end + int(np.argmax(c)) * 4
    y = x[:n].copy()
    f = n_of(.12)
    w = np.sin(np.pi / 2 * np.arange(f) / f) ** 2
    y[:f] = y[:f] * w + x[n:n + f] * (1 - w)
    rattle = dsp.texture(clip(152661, 9.5, 14.0, 900, 6000), len(y) / SR + 1.2, .8, gen, 3)
    rattle = seamless(rattle, len(y) / SR, 1.0)[:len(y)]
    out = np.stack([y, np.roll(y, n_of(.0007))], 1)
    return leveled(out, -24) + leveled(np.stack([rattle, np.roll(rattle, n_of(1.7))], 1), -45)


@bed("lift", 1)
def lift(gen):
    """Between floors: the ropes, a guide rail, the fan in the ceiling."""
    sec = 20.0
    x = loop(wide(clip(166698, 9.0, 20.5, low=35, high=6000), sec + XF, gen, 2.4, 3, .35), sec)
    return breathe(leveled(x, -28), sec, gen, .1, -2, 1)


@bed("rain_in", 1)
def rain_in(gen):
    """The same rain from inside: the roof and the windows take the top off it."""
    sec = 40.0
    roof = loop(wide(clip(232731, .3, 16.0), sec + XF, gen, 2.6, 3, .2), sec)
    attic = loop(wide(clip(333509, .3, 24.0, clean=6), sec + XF, gen, 2.0, 3, .1), sec)
    pane = loop(wide(clip(202636, .4, 25.6), sec + XF, gen, 2.4, 3, .1), sec)
    x = leveled(steady(lambda q: dsp.lp(q, 1500), roof), -25) + leveled(steady(lambda q: dsp.lp(q, 2600), attic), -31) + leveled(steady(lambda q: dsp.bp(q, 200, 5200), pane), -33)
    return breathe(x, sec, gen, .1, -2, 2)


@bed("hum")
def hum(gen):
    """Every ballast on the floor at once: 100 Hz and its overtones, never quite steady."""
    sec = 16.0
    t = np.arange(n_of(sec)) / SR
    out = np.zeros((len(t), 2))
    amps = [(100, 1), (200, .55), (300, .42), (400, .20), (500, .22), (600, .12), (700, .13), (900, .07), (1100, .06), (1300, .035), (1700, .03), (2300, .018)]
    for f, a in amps:
        ph = gen.uniform(0, dsp.TAU)
        both = slow(sec, gen, .5, .55, 1.0)
        for c in range(2):                       # one circuit, so one phase; the ears part company higher up
            wob = both * slow(sec, gen, .5, .8, 1.0)
            out[:, c] += a * wob * np.sin(dsp.TAU * f * t + ph + gen.uniform(-1, 1) * min(1.4, f / 700))
    lamp = loop(np.stack([dsp.bp(dsp.white(sec + XF, gen), 1800, 4200) for _ in range(2)], 1), sec)
    gate = np.abs(np.sin(dsp.TAU * 50 * t))[:, None] ** 3
    real = loop(wide(clip(434344, 4.0, 14.5), sec + XF, gen, 2.6, 3, .3), sec)
    return leveled(out, -30) + leveled(lamp * gate, -46) + leveled(steady(lambda q: dsp.bp(q, 80, 3000), real), -38)


@bed("rumble")
def rumble(gen):
    """The ground under the garage: lorries on a road nobody can see, ducts, pressure."""
    sec = 40.0
    brown = loop(np.stack([dsp.bp(dsp.pink(sec + XF, gen, 2.0), 22, 140) for _ in range(2)], 1), sec)
    duct = loop(dsp.bp(wide(clip(273620, .5, 15.5), sec + XF, gen, 3.0, 3, .2), 40, 260), sec)
    return breathe(leveled(brown, -26), sec, gen, .1, -7, 3, 1.4, .5) + breathe(leveled(duct, -30), sec, gen, .06, -5, 2)


@bed("insects")
def insects(gen):
    """A summer night's field, thin and even. It is the layer that stops when something is near."""
    sec = 32.0
    field = loop(wide(clip(424871, .3, 11.2, low=2200, high=12000), sec + XF, gen, 3.0, 3, .05), sec)
    lone = loop(wide(clip(146033, .3, 12.2, low=2600, high=9000), sec + XF, gen, 5.5, 2, .0), sec)
    x = breathe(leveled(field, -34), sec, gen, .06, -7, 2, 1.0, .7)
    return x + breathe(leveled(lone, -36), sec, gen, .05, -12, 3, 1.4, .9)


# ---- tension, menu, the white place ----

@bed("tension")
def tension(gen):
    """Slow metal over a held breath; close partials that beat against each other."""
    sec = 40.0
    a = breathe(leveled(stairwell_ring(sec, gen, -10), -30), sec, gen, .09, -8, 3, 1.3, .6)
    b = breathe(leveled(steady(lambda q: dsp.hp(q, 500), stairwell_ring(sec, gen, 9)), -39), sec, gen, .1, -14, 3, 1.8, .8)
    t = np.arange(n_of(sec)) / SR
    cl = np.zeros((len(t), 2))
    for f, g in ((233, 1), (247.5, .8), (262.4, .7), (466.9, .3), (494.6, .25)):
        k = round(f * sec) / sec
        for c in range(2):
            cl[:, c] += g * np.sin(dsp.TAU * k * t + gen.uniform(0, 6)) * slow(sec, gen, .15, .0, 1, 2.2)
    return a + b + leveled(cl, -38) + sub(sec, gen, [(43.6, .04), (46.2, .04), (32.7, .03)], .1)


@bed("pad_menu", 1)
def pad_menu(gen):
    """The title screen: the school from across the road, at night."""
    sec = 52.0
    air = leveled(outside_air(sec, gen), -35)
    ring = breathe(leveled(stairwell_ring(sec, gen, -9), -30), sec, gen, .05, -8, 2, 1.3, .6)
    high = breathe(leveled(stairwell_ring(sec, gen, 3), -41), sec, gen, .06, -14, 3, 1.7, .8)
    wnd = breathe(leveled(night_wind(sec, gen), -37), sec, gen, .06, -14, 4, 1.8, .7)
    return air + ring + high + wnd + ghost(sec, gen, [10.0, 30.0, 43.0], -7) * db(-22) + sub(sec, gen, [(36.7, .022), (55, .014)], .06)


@bed("void", 1)
def void(gen):
    """The white structure: too large to have walls. Hardly anything, and it never settles."""
    sec = 48.0
    src = np.zeros(n_of(7.0))
    src[:n_of(7.0)] = dsp.bp(dsp.pink(7.0, gen, 1.2), 60, 900)
    low = np.stack([sum(dsp.stretch(src, (sec + XF) / 7.0 * 1.02, w, dsp.rng("void", c, w)) for w in (.7, 1.0, 1.4)) for c in range(2)], 1)
    low = dsp.flat(low[:n_of(sec + XF)])
    x = breathe(leveled(loop(low, sec), -31), sec, gen, .05, -7, 2, 1.3, .7)
    glass = breathe(leveled(steady(lambda q: dsp.hp(q, 900), stairwell_ring(sec, gen, 14)), -46), sec, gen, .07, -20, 3, 2.2, .9)
    ring = breathe(leveled(stairwell_ring(sec, gen, -5), -38), sec, gen, .05, -14, 2, 1.8, .7)
    return x + glass + ring + sub(sec, gen, [(29, .03), (31.4, .03), (47, .012)], .05)


# ---- places around the listener ----
# One channel each: audio_fx.gd stands them in the world, so they stay where they are when the head turns.

def swell(x, sec, gen, rate, lo_db, hi_db, power=1.5):
    return x * dsp.db_arr(lo_db + (hi_db - lo_db) * slow(sec, gen, rate, 0, 1, power))


def one_ear(src, sec, gen, grain, lo, hi, cents=20):
    return loop(dsp.bp(dsp.texture(src, sec + XF, grain, gen, 3, pitch_cents=cents), lo, hi, 2), sec)


@bed("far_window")
def far_window(gen):
    """A window that does not close, at the end of the corridor."""
    sec = 36.0
    gap = one_ear(np.concatenate([clip(113173, .3, 10.9), clip(113176, .3, 7.3)]), sec, gen, 3.4, 170, 2400)
    sing = one_ear(clip(361414, 1.0, 17.5, 260, 3000, 6), sec, gen, 4.2, 300, 2600)
    return swell(leveled(gap, -26), sec, gen, .08, -12, 3) + swell(leveled(sing, -31), sec, gen, .06, -24, 4, 2.4)


@bed("far_shaft")
def far_shaft(gen):
    """The stairwell: four floors of air that rings a little by itself."""
    sec = 40.0
    ring = dsp.mono(stairwell_ring(sec, gen, -8))
    air = one_ear(clip(362431, .3, 13.2, 35), sec, gen, 3.0, 50, 420)
    return swell(leveled(ring, -28), sec, gen, .05, -10, 2) + swell(leveled(air, -28), sec, gen, .07, -4, 1)


@bed("far_pipe")
def far_pipe(gen):
    """A pump two floors down, heard through the pipes."""
    sec = 30.0
    t = np.arange(n_of(sec)) / SR
    hum = sum(a * np.sin(dsp.TAU * f * t + p) for f, a, p in ((49.0, .6, 0), (98.0, 1, 1), (147.0, .3, 2), (196.0, .35, .4), (294.0, .12, 1.7)))
    hum = hum * (1 + .25 * np.sin(dsp.TAU * round(.6 * sec) / sec * t)) * slow(sec, gen, .1, .35, 1)
    duct = one_ear(clip(273620, .5, 15.5), sec, gen, 3.0, 110, 900)
    return leveled(hum, -31) + swell(leveled(duct, -29), sec, gen, .06, -6, 2)


@bed("far_trees")
def far_trees(gen):
    """The camphor trees behind the wall, when the wind gets into them."""
    sec = 38.0
    leaves = one_ear(clip(182921, 2.8, 12.0), sec, gen, 2.6, 500, 6500, 40)
    body = one_ear(clip(422859, .5, 10.8), sec, gen, 2.8, 120, 900, 30)
    return swell(leveled(leaves, -28), sec, gen, .10, -18, 5, 2.0) + swell(leveled(body, -28), sec, gen, .10, -10, 3)


@bed("far_wire")
def far_wire(gen):
    """Wires and railings that find a note."""
    sec = 34.0
    w = one_ear(clip(422863, .3, None, 300, 5000, 4), sec, gen, 3.0, 420, 3200)
    air = one_ear(np.concatenate([clip(407013, .4, 12.2), clip(422974, .3, 5.2)]), sec, gen, 3.2, 200, 2200, 40)
    return swell(leveled(w, -31), sec, gen, .08, -26, 5, 2.2) + swell(leveled(air, -28), sec, gen, .09, -14, 3)


@bed("lamp", 1)
def lamp(gen):
    """One tube and its choke, from below."""
    from recipes.common import buzz
    sec = 12.0
    core = buzz(sec, gen, 100.0, .55)
    t = np.arange(n_of(sec)) / SR
    arc = loop(dsp.bp(dsp.white(sec + XF, gen), 2200, 9000), sec) * np.abs(np.sin(dsp.TAU * 50 * t)) ** 4
    x = leveled(steady(lambda q: dsp.bp(q, 95, 3600), core), -26) + leveled(arc, -39)
    return swell(x, sec, gen, .5, -2, 1, 1.0)
