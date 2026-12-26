"""What the hands do. Close, dry recordings cut to the moment of contact, put together the way the
action happens: reach, touch, resistance, release. The place is added by the baked tail and the bus."""
import numpy as np

import dsp
from dsp import db, n_of
from material import clip, level, pick
from recipes.common import cloth, low_thud, seg, sheet_metal, strokes, warp
from registry import sfx


# ---- doors ----

HANDLE = [(195849, 1.18, 1.78), (195849, 7.44, 8.02), (72676, .04, .60), (371050, .17, .72), (119077, .31, .78), (237403, .17, .98), (72676, 2.10, 2.62)]
SHUT = [(195849, 4.12, 4.80), (195849, 10.6, 11.4), (72676, 4.05, 4.75), (371050, 3.02, 4.00), (261465, 4.72, 5.30), (72676, 6.86, 7.46), (324504, 1.60, 2.25), (402523, .97, 1.62)]
HINGE = [(214873, .55, 1.15), (273466, 1.2, 1.9), (104098, .8, 1.5), (377814, .6, 1.3), (250103, 1.18, 1.9)]


def handle(gen, take, g=0.0):
    c, a, b = HANDLE[take % len(HANDLE)]
    return warp(seg(c, a, b, 60, g=g), gen)


def landing(take):
    """A leaf falling into its frame. The one recorded in a small room loses that room's 60 Hz boom."""
    c, a, b = SHUT[take % len(SHUT)]
    x = seg(c, a, b, 45)
    if c == 195849:
        x = level(dsp.fir_eq(x, [(20, -20), (45, -13), (75, -9), (110, -2), (160, 0), (12000, 0)]))
    return x


def shut(gen, take, g=0.0):
    return warp(landing(take), gen) * db(g)


def strike_of(x):
    """When a cut lands: the first moment it reaches half of its loudest 10 ms."""
    e = dsp.follower(x, .001, .01)
    return np.argmax(e > e.max() * .5) / dsp.SR


def by(x, sec):
    """The same cut, landing no later than `sec`: the leaf in the game does not wait."""
    return dsp.fade(x[n_of(max(0.0, strike_of(x) - sec)):], .006, .01)


def hinge(gen, take, g=0.0, sec=.55):
    c, a, b = HINGE[take % len(HINGE)]
    x = clip(c, a, min(b, a + sec), 140, 9000, 14)
    return level(dsp.fade(warp(x, gen, .08), .06, .14)) * db(g)


@sfx("foley.doorOpen", "foley", 5, level=-2, vary=(.03, .1), tails=("hall",), tail_takes=2)
def door_open(gen, take):
    """Lever down, the tongue lets go, a dry hinge, the leaf moving air."""
    air = dsp.bp(dsp.pink(.55, gen, 1.2), 70, 420) * dsp.env([(0, 0), (.25, 1), (.55, 0)], curve="cos")
    return dsp.mix(1.05, [(by(handle(gen, take), .13), 0, 1), (hinge(gen, take, -16), .2 + gen.uniform(0, .05), 1),
                          (level(air) * db(-17), .18, 1), (cloth(.4, gen, -19), .1, 1)])


@sfx("foley.doorClose", "foley", 6, level=0, vary=(.03, .1), tails=("hall",), tail_takes=2)
def door_close(gen, take):
    """The leaf comes home: tongue over the strike plate, wood into the frame."""
    air = dsp.bp(dsp.pink(.2, gen, 1.2), 60, 360) * dsp.env([(0, 0), (.12, 1), (.2, 0)], curve="cos")
    x = by(shut(gen, take), .12)
    return dsp.mix(1.0, [(level(air) * db(-17), 0, 1), (x, 0, 1), (low_thud(gen, gen.uniform(74, 88)), strike_of(x), .5)])


@sfx("foley.door", "foley", 3, vary=(.04, .1), tails=("hall",), tail_takes=2)
def door(gen, take):
    """In or out of a room, the door falling shut behind. The cutscenes show it landing at .67 s."""
    x = landing([0, 3, 1][take]) * db(-1)
    at = .67 - strike_of(x)
    return dsp.mix(1.45, [(dsp.fade(handle(gen, take + 1), 0, .12)[:n_of(.5)], 0, 1), (hinge(gen, take + 2, -12, .42), .15, 1), (cloth(.4, gen, -17), .2, 1),
                          (x, max(0, at), 1), (low_thud(gen, 80), .672, .4)])


@sfx("foley.lockTurn", "foley", 3, vary=(.02, .08))
def lock_turn(gen, take):
    """Key in, wards, and the bolt going over."""
    k = [(235661, 1.42, 2.05), (181160, 1.2, 1.9), (333035, .2, .8)][take]
    t = [(128178, 1.22, 1.48), (128178, 3.85, 4.12), (235661, .44, .82)][take]
    return dsp.mix(1.05, [(seg(*k, 200, g=-9), 0, 1), (seg(433669, .5 + take * .7, 1.0 + take * .7, 1500, g=-17), .08, 1), (seg(*t, 60), .58, 1)])


@sfx("foley.locked", "foley", 3, level=-1, vary=(.03, .08))
def locked(gen, take):
    """The handle goes down, the bolt stays where it is, and the leaf knocks against its stop."""
    a, b = [(.94, 1.50), (3.14, 3.90), (10.12, 10.95)][take]
    return dsp.mix(1.0, [(seg(345312, a, b, 60, 12000, 5), 0, 1), (low_thud(gen, 118, .14), [.02, .02, .06][take], .5)])


# ---- furniture ----

@sfx("foley.drawer", "foley", 3, level=-2, vary=(.04, .1))
def drawer(gen, take):
    """Wood runs on wood and stops against its peg; what is left inside rolls to the front."""
    c, a, b = [(319635, .13, .62), (365492, .76, 1.24), (185838, .62, 1.22)][take]
    x = dsp.fade(warp(seg(c, a, b, 55, 13000), gen, .02), .015, .1)
    s = strokes(391344, 6, .1, .16, 700)
    bits = [(warp(pick(s, int(gen.integers(0, len(s)))), gen, .1), .24 + i * gen.uniform(.05, .11) + .07 * i, db(-14 - 3 * i)) for i in range(3)]
    return dsp.mix(.85, [(x, 0, 1)] + bits)


@sfx("foley.drawerShut", "foley", 3, level=-1, vary=(.03, .1))
def drawer_shut(gen, take):
    c, a, b = [(319636, 0, .60), (421030, 2.10, 2.70), (185838, 2.66, 3.20)][take]
    return dsp.fade(warp(seg(c, a, b, 50, 13000), gen, .02), .02, .08)


@sfx("foley.search", "foley", 4, level=-5, vary=(.04, .12))
def search(gen, take):
    """Feeling about in a desk: paper, pens, a sleeve against the wood."""
    pens = clip(391344, 1.2 + take * 1.5, 2.1 + take * 1.5, 260, None, 6)
    pap = clip(426224, [.2, 2.3, 4.1, 5.0][take], [1.0, 3.0, 4.9, 5.8][take], 220, None, 8)
    return dsp.mix(1.0, [(level(dsp.fade(pens, .03, .2)) * db(-4), .05, 1), (level(dsp.fade(pap, .04, .2)) * db(-3), .12, 1), (cloth(.7, gen, -8), 0, 1),
                         (seg(250139, .1, .3, 60, g=-12), .3 + gen.uniform(0, .3), 1)])


@sfx("foley.lockerIn", "foley", 3, level=0, vary=(.02, .06), tails=("room",), tail_takes=1)
def locker_in(gen, take):
    """Latch, thin door, a shoulder against the side, and the door pulled to from within."""
    latch = [(322859, 2.17, 2.95), (208766, 1.80, 2.30), (322859, 7.25, 8.0)][take]
    shutt = [(426585, .64, 1.55), (209656, 0, .62), (426585, .80, 1.55)][take]
    creak = level(dsp.fade(warp(clip(379748, .4 + take * .5, 1.0 + take * .5, 300, 7000, 14), gen, .1), .05, .15)) * db(-14)
    inside = dsp.shelf(seg(*shutt, 50, g=-3), 2600, -6)
    return dsp.mix(1.7, [(by(seg(*latch, 60, g=-2), .08), 0, 1), (creak, .12, 1), (cloth(.7, gen, -9), .26, 1), (level(sheet_metal(gen)) * db(-11), .52 + gen.uniform(0, .06), 1),
                         (creak[::-1] * .8, .56, 1), (inside, .86, 1), (level(sheet_metal(gen, .4, 96)) * db(-13), .88, 1)])


@sfx("foley.lockerOut", "foley", 3, level=0, vary=(.02, .06), tails=("room",), tail_takes=1)
def locker_out(gen, take):
    """The latch gives with a pop and the sheet rings once."""
    pop = [(426585, .64, .84), (209656, 0, .3), (208766, 2.05, 2.3)][take]
    creak = level(dsp.fade(warp(clip(379748, 1.0 + take * .4, 1.7 + take * .4, 300, 7000, 14), gen, .1), .04, .2)) * db(-13)
    return dsp.mix(1.55, [(seg(*pop, 60), .06, 1), (level(sheet_metal(gen)) * db(-7), .07, 1), (creak, .2, 1), (cloth(.6, gen, -9), .34, 1),
                          (level(sheet_metal(gen, .35, 105)) * db(-16), .95, 1)])


@sfx("foley.sit", "foley", 3, level=-5, vary=(.03, .1))
def sit(gen, take):
    """Weight onto an old wooden chair."""
    a = [(159645, .62, 1.05), (159645, 4.10, 4.60), (159645, 5.35, 5.95)][take]
    return dsp.mix(1.2, [(cloth(.6, gen, -4), 0, 1), (seg(*a, 160, 8000, g=-3), .3, 1), (low_thud(gen, 105), .33, .35), (cloth(.4, gen, -10), .6, 1)])


@sfx("foley.stand", "foley", 3, level=-4, vary=(.03, .1))
def stand(gen, take):
    """Getting up: the chair legs bark on the floor."""
    a = [(188204, 15.7, 16.35), (188204, 17.9, 18.5), (188204, 3.9, 4.45)][take]
    return dsp.mix(1.25, [(cloth(.7, gen, -5), 0, 1), (dsp.shape(seg(*a, 90, 9000), dsp.env([(0, 0), (.1, 1), (.35, .8), (.6, 0)], curve="cos")), .22, 1),
                          (seg(159645, 1.55, 1.75, 200, g=-10), .74, 1), (low_thud(gen, 120), .8, .25)])


@sfx("foley.bump", "foley", 3, level=-3, vary=(.04, .1))
def bump(gen, take):
    """Body against furniture."""
    a = [(250139, .1, .4), (338211, 1.42, 1.68), (338211, 1.70, 1.95)][take]
    return dsp.mix(.6, [(seg(*a, 40, 7000), 0, 1), (low_thud(gen, 88), .002, .8), (cloth(.35, gen, -8), 0, 1)])


# ---- torch, umbrella, bag ----

@sfx("foley.torchOn", "foley", 4, level=-4, vary=(.02, .08))
def torch_on(gen, take):
    """The rubber switch in the tail cap: down, and back up."""
    t = [(1.805, 2.065), (3.735, 3.955), (.455, .81), (4.785, 5.03)][take]
    x, y = clip(366897, t[0], t[0] + .055, 300, None, 6), clip(366897, t[1], t[1] + .06, 300, None, 6)
    tube = dsp.modal([(1240, .5, .02), (2380, .3, .014), (430, .5, .03), (3900, .2, .01)], .09, gen, spread=.04) * .1
    return dsp.mix(.24, [(dsp.fade(level(x), .001, .02) * db(-4), .004, 1), (dsp.fade(level(y), .001, .02), .086 + gen.uniform(0, .02), 1),
                         (level(tube) * db(-9), .087, 1)])


@sfx("foley.torchOff", "foley", 4, level=-5, vary=(.02, .08))
def torch_off(gen, take):
    t = [(2.065, 1.805), (3.955, 3.735), (5.03, 4.785), (6.28, 6.03)][take]
    x, y = clip(366897, t[0], t[0] + .055, 300, None, 6), clip(366897, t[1], t[1] + .05, 260, None, 6)
    return dsp.mix(.22, [(dsp.fade(level(x), .001, .02) * db(-1), .004, 1), (dsp.fade(level(dsp.lp(y, 5000)), .001, .02) * db(-6), .075 + gen.uniform(0, .015), 1)])


@sfx("foley.battery", "foley", 2, level=-3, vary=(.02, .06))
def battery(gen, take):
    """Cap off, the spent cell out, a new one down onto the spring, cap on."""
    thread = lambda sec, up: dsp.shape(dsp.hp(dsp.scrape(sec, gen, [.2, .6, .5, .7, .2] if up else [.2, .7, .5, .3], [(1850, .5, 9), (3100, .4, 11), (5200, .3, 12)], .7, .5), 700),
                                       dsp.env([(0, 0), (.05, 1), (sec * .45, .3), (sec * .6, 1), (sec, 0)], sec, "cos"))
    slide = dsp.shape(dsp.hp(dsp.scrape(.16, gen, [.3, .9, .4], [(980, .8, 14), (2150, .6, 16), (3650, .4, 18)], .5, .3), 400), dsp.env([(0, 0), (.04, 1), (.16, .3)], curve="cos"))
    spring = seg(418229, .69, 1.0, 400, g=-4)
    cell = level(dsp.modal([(1520, .8, .03), (2870, .6, .022), (4460, .4, .016), (610, .5, .03)], .12, gen, spread=.05) * .1)
    return dsp.mix(1.75, [(level(thread(.34, True)) * db(-9), 0, 1), (cell * db(-4), .42, 1), (level(slide) * db(-6), .52, 1), (cell * db(-8), .66, 1),
                          (level(slide) * db(-5), .92, 1), (spring, 1.02, 1), (cell * db(-3), 1.07, 1), (level(thread(.36, False)) * db(-8), 1.2, 1),
                          (seg(267908, .055, .14, 500, g=-3), 1.6, 1)])


@sfx("foley.brollyOpen", "foley", 3, level=0, vary=(.03, .08))
def brolly_open(gen, take):
    """Catch, spring, runner up the shaft, and the canopy snapping tight."""
    flap = [(164475, 1.05, 1.60), (164476, .76, 1.30), (164475, .88, 1.40)][take]
    run = dsp.shape(dsp.hp(dsp.scrape(.2, gen, [.3, 1, .9], [(1650, .7, 10), (2900, .5, 13), (4800, .3, 14)], .5, .5), 500), dsp.env([(0, 0), (.12, 1), (.2, .2)], curve="cos"))
    snap = level(dsp.modal([(560, .9, .05), (1180, .7, .06), (2240, .5, .05), (3650, .3, .03)], .2, gen, .0006, .05) * .1)
    return dsp.mix(1.1, [(seg(418229, .70, .86, 500, g=-5), 0, 1), (level(run) * db(-9), .05, 1), (seg(*flap, 45, 9000), .17, 1), (snap * db(-5), .235, 1),
                         (seg(164475, 1.75, 2.1, 60, 5000, g=-13), .62, 1)])


@sfx("foley.brollyClose", "foley", 3, level=-2, vary=(.03, .08))
def brolly_close(gen, take):
    """The runner down, the ribs folding, wet cloth settling."""
    flap = [(164476, 1.20, 1.80), (164475, 1.55, 2.15), (164476, 1.45, 2.05)][take]
    run = dsp.shape(dsp.hp(dsp.scrape(.26, gen, [.5, .9, .4], [(1450, .7, 10), (2600, .5, 13), (4300, .3, 14)], .5, .5), 500), dsp.env([(0, 0), (.05, 1), (.26, .1)], curve="cos"))
    return dsp.mix(1.1, [(seg(418229, .70, .82, 500, g=-9), 0, 1), (level(run) * db(-8), .04, 1), (seg(*flap, 45, 7000, g=-1), .1, 1), (cloth(.5, gen, -9), .45, 1),
                         (seg(267908, .15, .22, 400, g=-9), .9, 1)])


@sfx("foley.bag", "foley", 3, level=-4, vary=(.03, .1))
def bag(gen, take):
    """A schoolbag zip and the cloth under it."""
    a = [(388478, .15, 1.02), (388478, 1.52, 2.14), (388478, 3.15, 3.98)][take]
    return dsp.mix(1.15, [(seg(*a, 90, 12000), .06, 1), (cloth(.8, gen, -11), 0, 1)])


# ---- small things in the hand ----

def paper(gen, take, a=None, sec=.8, g=0.0):
    cuts = [(426224, .22), (426224, 2.25), (332112, .95), (426224, 1.1), (332112, .1), (426224, 4.15)]
    c, s = cuts[take % len(cuts)]
    return level(dsp.fade(warp(clip(c, s, s + sec, 180, None, 8), gen), .02, .16)) * db(g)


@sfx("foley.paper", "foley", 4, level=-5, vary=(.04, .12))
def unfold(gen, take):
    """A folded map or a page of notes opened out."""
    return dsp.mix(1.3, [(paper(gen, take, sec=.7), 0, 1), (paper(gen, take + 2, sec=.55, g=-4), .52, 1), (cloth(.5, gen, -15), 0, 1)])


@sfx("foley.key", "foley", 3, level=-4, vary=(.03, .1))
def key(gen, take):
    """A bunch of keys turned over in the palm."""
    a = [(433669, .55, 1.45), (321476, 1.7, 2.5), (433669, 2.5, 3.35)][take]
    return dsp.mix(1.05, [(dsp.fade(seg(*a, 500), .02, .2), 0, 1), (cloth(.5, gen, -14), 0, 1)])


GULP = [(418853, .10, .52), (418853, .98, 1.45), (418853, 1.95, 2.42), (418853, 2.85, 3.32), (418853, 3.75, 4.15)]


def gulp(gen, take, g=0.0):
    x = clip(*GULP[take % len(GULP)], 60, 6000)
    return level(dsp.fade(warp(x, gen, .05), .01, .06)) * db(g)


@sfx("foley.pill", "foley", 3, level=-4, vary=(.02, .08))
def pill(gen, take):
    """Foil gives, a tablet in the palm, a dry swallow."""
    foil = strokes(391128, 8, .06, .12, 900, 8)
    push = [(warp(pick(foil, take * 5 + i), gen, .06), .04 + i * gen.uniform(.07, .1), db(-5 - 2 * (i % 2))) for i in range(3)]
    pop = [(406660, 2.01, 2.12), (406660, 1.33, 1.44), (119462, .70, .79)][take]
    tab = level(dsp.modal([(3900, .7, .012), (6100, .5, .008), (2100, .4, .012)], .05, gen, spread=.08) * .1)
    return dsp.mix(1.65, push + [(seg(*pop, 500, g=-1), .34, 1), (tab * db(-13), .47, 1), (tab * db(-17), .53, 1), (cloth(.5, gen, -11), .52, 1), (gulp(gen, take, -3), 1.12, 1)])


@sfx("foley.snack", "foley", 3, level=-3, vary=(.02, .08))
def snack(gen, take):
    """Wrapper torn open, one bite, chewing."""
    tear = level(dsp.fade(clip(391128, .40 + take * .06, 1.45 + take * .1, 400, None, 6), .01, .1))
    bite = [(389654, 3.15, 3.62), (389654, 3.6, 4.1), (392340, .85, 1.3)][take]
    chew = [(389654, 4.4, 5.1), (389654, 5.45, 6.1), (392340, 2.2, 2.9)][take]
    return dsp.mix(1.75, [(tear * db(-1), 0, 1), (cloth(.4, gen, -13), .5, 1), (seg(*bite, 70, 9000, 10, -2), .82, 1), (dsp.fade(seg(*chew, 70, 7000, 10, -6), .03, .2), 1.12, 1)])


@sfx("foley.medkit", "foley", 2, level=-3, vary=(.02, .06))
def medkit(gen, take):
    """Two catches, the lid, gauze and tape."""
    a, b = [((389426, .66, .86), (389426, 1.17, 1.32)), ((389426, 4.03, 4.18), (389426, 4.19, 4.40))][take]
    tape = [(405387, .6, 1.25), (405385, 1.0, 1.7)][take]
    return dsp.mix(1.95, [(seg(*a, 200, g=-3), 0, 1), (seg(*b, 200, g=-2), .16, 1), (seg(319635, .09, .28, 60, 5000, g=-8), .3, 1), (paper(gen, take + 1, sec=.4, g=-9), .5, 1),
                          (dsp.fade(seg(*tape, 300, g=-4), .02, .1), .86, 1), (cloth(.6, gen, -8), 1.3, 1)])


@sfx("foley.watch", "foley", 2, level=-8, vary=(.02, .06))
def watch(gen, take):
    """A sleeve pushed back, and for a second the movement can be heard."""
    tick = seg(414763, .135, .20, 1500, g=-12)
    return dsp.mix(1.4, [(cloth(.55, gen, 0, take), 0, 1)] + [(dsp.resample(tick, 1.5 + .06 * (i % 2)), .58 + i * .2, .8 if i % 2 else 1) for i in range(4)])


@sfx("foley.coin", "foley", 3, level=-6, vary=(.03, .1))
def coin(gen, take):
    c = [423332, 423333, 423335][take]
    return dsp.fade(level(clip(c, 0, .9, 700, None, 8)), .001, .2)


# ---- pick up / put down, by material ----

@sfx("take.paper", "foley", 4, level=-8, vary=(.05, .12))
def take_paper(gen, take):
    return dsp.mix(.5, [(paper(gen, take, sec=.32), 0, 1), (cloth(.35, gen, -12), .1, 1)])


@sfx("take.metal", "foley", 4, level=-8, vary=(.04, .12))
def take_metal(gen, take):
    a = [(51437, 0, .34), (411179, .08, .40), (369321, .42, .80), (369321, 1.98, 2.3)][take]
    return dsp.mix(.55, [(dsp.fade(seg(*a, 600), .006, .12), 0, 1), (cloth(.35, gen, -11), .12, 1)])


@sfx("take.hard", "foley", 4, level=-8, vary=(.05, .12))
def take_hard(gen, take):
    """Plastic and metal casings lifted off a desk."""
    a = [(422651, .10, .42), (422651, .19, .46), (365519, .36, .6), (422649, .42, .66)][take]
    return dsp.mix(.55, [(dsp.fade(seg(*a, 140, 11000), .004, .1), 0, 1), (cloth(.35, gen, -10), .1, 1)])


@sfx("take.glass", "foley", 3, level=-9, vary=(.04, .1))
def take_glass(gen, take):
    a = [(406717, .41, .8), (406722, .3, .8), (365519, .38, .8)][take]
    return dsp.mix(.6, [(dsp.fade(seg(*a, 500), .003, .2), 0, 1), (cloth(.35, gen, -9), .12, 1)])


@sfx("take.cloth", "foley", 4, level=-7, vary=(.05, .12))
def take_cloth(gen, take):
    a = [(396429, .34, .80), (396429, .88, 1.38), (13849, .02, .5), (264653, .05, .55)][take]
    return dsp.fade(seg(*a, 90, 10000), .02, .16)


@sfx("take.wrap", "foley", 4, level=-9, vary=(.05, .12))
def take_wrap(gen, take):
    a = [(391128, .40, .80), (123012, .02, .4), (391128, 2.2, 2.62), (123012, 1.78, 2.2)][take]
    return dsp.mix(.5, [(dsp.fade(seg(*a, 400), .006, .12), 0, 1), (cloth(.3, gen, -12), .1, 1)])


@sfx("drop.paper", "foley", 3, level=-7, vary=(.05, .12))
def drop_paper(gen, take):
    s = level(clip(320456, .055, .30, 60, 7000, 6)) * db(-3)
    return dsp.mix(.5, [(paper(gen, take + 3, sec=.3, g=-6), 0, 1), (dsp.fade(warp(s, gen, .08), .001, .1), .09, 1)])


@sfx("drop.metal", "foley", 3, level=-5, vary=(.04, .12), tails=("hall",), tail_takes=1)
def drop_metal(gen, take):
    a = [(152898, .27, .95), (51439, .08, .8), (51439, .26, .82)][take]
    return dsp.fade(seg(*a, 300), .001, .2)


@sfx("drop.hard", "foley", 3, level=-5, vary=(.05, .12))
def drop_hard(gen, take):
    a = [(422649, .43, .75), (340520, .055, .25), (422649, .49, .8)][take]
    return dsp.mix(.5, [(dsp.fade(seg(*a, 80, 11000), .001, .12), 0, 1), (low_thud(gen, 130), 0, .35),
                        (dsp.fade(seg(422651, .27, .42, 200, 9000, g=-13), .002, .08), .13 + gen.uniform(0, .05), 1)])


@sfx("drop.glass", "foley", 3, level=-6, vary=(.04, .1))
def drop_glass(gen, take):
    a = [(272022, .17, .6), (406717, 1.26, 1.75), (32912, 1.93, 2.3)][take]
    return dsp.fade(seg(*a, 160), .001, .16)


@sfx("drop.cloth", "foley", 3, level=-6, vary=(.05, .12))
def drop_cloth(gen, take):
    a = [(264653, .12, .6), (13849, 2.3, 2.75), (396429, .36, .8)][take]
    return dsp.mix(.6, [(dsp.fade(seg(*a, 60, 6000, g=-2), .01, .16), 0, 1), (low_thud(gen, 78), .05, .7)])


@sfx("drop.wrap", "foley", 3, level=-8, vary=(.05, .12))
def drop_wrap(gen, take):
    a = [(123012, 3.0, 3.35), (391128, 3.05, 3.42), (123012, 4.15, 4.5)][take]
    return dsp.mix(.5, [(dsp.fade(seg(*a, 300), .002, .12), 0, 1), (low_thud(gen, 150), .01, .25)])


# ---- cup and can ----

def cup_ring(gen, sec, f=612, bright=1.0):
    """A vacuum cup: the inner wall rings, the outer one hardly does."""
    m = [(1, 1, 1.1), (1.007, .8, 1.0), (2.72, .75 * bright, .8), (2.735, .5 * bright, .75), (5.12, .5 * bright, .5), (5.17, .4 * bright, .45), (7.9, .32 * bright, .3), (11.1, .2 * bright, .2), (.41, .6, .12)]
    return dsp.modal([(f * r * gen.uniform(.995, 1.005), a, t) for r, a, t in m], sec, gen, .0004) * .1


@sfx("foley.cupFall", "foley", 3, vary=(.03, .06), level=-2)
def cup_fall(gen, take):
    """A cup turning over and over on its way down: the mouth whistles each time it faces the wind."""
    sec = 1.2
    t = np.arange(n_of(sec)) / dsp.SR
    v = np.clip(t / sec, 0, 1)
    spin = .5 + .5 * np.sin(dsp.TAU * np.cumsum(3.2 + 5 * v) / dsp.SR + gen.uniform(0, 6))
    air = dsp.sweep_filter(dsp.pink(sec, gen, .4), "band", 420 + 1300 * v, .8)
    mouth = dsp.sweep_filter(dsp.white(sec, gen), "band", 780 + 240 * v, 16) * spin ** 3
    x = air * (.12 + v ** 1.6 * (.7 + .3 * spin)) + mouth * v ** 1.8 * 1.5
    return dsp.fade(x, .15, .012)


@sfx("foley.cupHit", "foley", 4, vary=(.02, .06), level=6, tails=("out", "hall"), tail_takes=2)
def cup_hit(gen, take):
    """Steel on concrete. The water inside takes the ring away; the lid goes its own way."""
    a = [(50048, 1.085, 1.55), (50048, .555, 1.0), (50048, 2.475, 2.9), (50048, 1.085, 1.5)][take]
    hit = seg(*a, 90, None, 4)
    ring = level(cup_ring(gen, 1.3, gen.uniform(585, 640))) * db(-6)
    slosh = seg(386435, .10, .75, 120, 6000, g=-12)
    parts = [(hit, 0, 1), (low_thud(gen, 82), 0, 1.1), (ring, .001, 1), (slosh, .03, 1)]
    t, g = .20 + gen.uniform(0, .05), -7
    for i in range(7):                       # bounces, each shorter
        r = level(cup_ring(gen, .5, gen.uniform(590, 660), .8)) * db(g)
        parts.append((r, t, 1))
        t += .19 * .78 ** i
        g -= 2.4
    lid = clip(405761, .15, 2.05, 300, None, 4)
    lid = dsp.varispeed(lid, np.linspace(1.5, 2.2, int(len(lid) / 1.9)))
    parts.append((dsp.fade(level(lid) * db(-13), .05, .4), .42, 1))
    return dsp.mix(2.1, parts)


CAN = [(119462, .025, .12), (119462, .125, .28), (119462, .285, .5), (119462, .705, .92), (119460, .065, .3), (119460, .60, .72), (322430, .145, .29), (322430, .775, .98)]


def can_tick(gen, i, g=0.0):
    c, a, b = CAN[i % len(CAN)]
    return dsp.fade(warp(seg(c, a, b, 350, None, 6, g), gen, .09), .001, .03)


@sfx("foley.colaRattle", "foley", 4, vary=(.03, .08), level=-6, tails=("out",), tail_takes=1)
def cola_rattle(gen, take):
    """A full can knocking its way along a ledge."""
    sec, parts = 1.6, []
    t = 0.0
    i = take * 3
    while t < sec - .1:
        parts.append((can_tick(gen, i, gen.uniform(-9, 0) - (0 if t < .2 else 3)), t, 1))
        t += gen.uniform(.07, .24)
        i += int(gen.integers(1, 4))
    roll = dsp.bp(dsp.scrape(sec, gen, [.2, .5, .3, .6, .5, .2], [(1320, 1, 14), (2140, .8, 18), (3480, .4, 18)], .8, .2), 500, 8000)
    return dsp.mix(sec, parts + [(level(roll) * db(-14), 0, 1)])


@sfx("foley.colaFall", "foley", 3, vary=(.03, .06), level=-4)
def cola_fall(gen, take):
    sec = 1.2
    v = np.linspace(0, 1, n_of(sec))
    spin = .5 + .5 * np.sin(dsp.TAU * np.cumsum(6 + 5 * v) / dsp.SR + gen.uniform(0, 6))
    air = dsp.sweep_filter(dsp.pink(sec, gen, .3), "band", 600 + 1500 * v, .9) * (.1 + v ** 1.7 * (.5 + .5 * spin))
    ticks = [(can_tick(gen, take + i, -15 + 6 * i / 10), .06 + i * .11, 1) for i in range(10)]
    return dsp.fade(dsp.mix(sec, [(level(air), 0, 1)] + ticks), .1, .012)


@sfx("foley.colaHit", "foley", 3, vary=(.02, .05), level=5, tails=("out", "hall"), tail_takes=1)
def cola_hit(gen, take):
    """It bursts: a flat crack, a jet, and foam seething on the ground."""
    crush = [(383450, .60, 1.16), (383450, .74, 1.2), (188398, 1.95, 2.3)][take]
    jet = seg(187332, .06, .62, 700, None, 3, -5)
    foam = dsp.texture(clip(398077, 1.0, 2.2, 1500, None, 0), 2.7, .12, gen, 3) * dsp.env([(0, .3), (.12, 1), (.8, .45), (2.7, .0)], curve="cos")
    pops = dsp.mono(dsp.grains(2.6, gen, [260, 180, 90, 40, 10], lambda q: dsp.bubble(q, q.uniform(2600, 7600)) * q.uniform(.05, .4) ** 1.5))
    clinks = [(can_tick(gen, 3 + i, -9 - 3 * i), .34 + .27 * i + gen.uniform(0, .05), 1) for i in range(3)]
    return dsp.mix(2.95, [(seg(*crush, 60, None, 4), 0, 1), (low_thud(gen, 70, .3), 0, 1.6), (jet, .015, 1), (level(foam) * db(-11), .06, 1), (level(pops) * db(-17), .1, 1)] + clinks)


# ---- chalk and pen ----

def chalk_strokes():
    return strokes(231453, 6, .22, .5, 180) + strokes(231452, 6, .22, .5, 180) + strokes(231454, 6, .22, .5, 180)


@sfx("foley.chalk", "foley", 4, vary=(.05, .1), level=-4)
def chalk(gen, take):
    """Three or four strokes: the tip lands, drags, lifts."""
    s = [x for x in chalk_strokes() if len(x) > n_of(.14)]
    t, parts = 0.0, []
    for i in range(3 + take % 2):
        x = warp(pick(s, take * 5 + i * 3), gen, .05)
        parts.append((x, t, gen.uniform(.75, 1)))
        t += len(x) / dsp.SR * .8 + gen.uniform(.04, .1)
    return dsp.mix(min(1.7, t + .35), parts)


@sfx("foley.chalkDrop", "foley", 3, vary=(.03, .08), level=-4)
def chalk_drop(gen, take):
    """A stick of chalk let go: one end, the other, the quick patter of both, and it rolls a little way."""
    taps = []
    for a in (.0, .275, .56):              # the tip meeting a hard face, before it starts to write
        x = seg(231453, a, a + .05, 900, None, 6, 0, .0004, .02)
        taps.append(level(x * np.exp(-np.arange(len(x)) / dsp.SR / .0065)))
    f = [2650, 2480, 2790][take]           # a bar of plaster eight centimetres long, free at both ends
    t, gap, g, parts = 0.0, [.165, .18, .15][take], 1.0, []
    for i in range(9):
        bar = [(f * r * gen.uniform(.985, 1.015), a * gen.uniform(.5, 1), s) for r, a, s in ((1, 1, .06), (2.757, .7, .032), (5.404, .4, .018))]
        parts += [(level(dsp.modal(bar, .09, gen, .00012)), t, g * .6), (warp(pick(taps, i + take), gen, .12), t, g),
                  (level(low_thud(gen, gen.uniform(330, 390), .05)), t, g * .1)]
        t += gap * gen.uniform(.88, 1.12)
        gap = max(.034, gap * .72)
        g *= .76
    for i in range(12):                    # over the uneven floor, slower and slower
        parts.append((dsp.lp(warp(pick(taps, i * 2 + take), gen, .2), 5200), t, .10 * (1 - i / 14) * gen.uniform(.6, 1)))
        t += .03 + .0045 * i * gen.uniform(.8, 1.2)
    return dsp.fade(dsp.mix(1.5, parts), 0, .1)


@sfx("death2.patrol.strike", "foley", 3, vary=(.045, .08), level=1)
def register_strike(gen, take):
    """One pen stroke through a name in the hardback register."""
    a = [(428338, .16, .50), (428338, 1.34, 1.62), (333084, 2.38, 2.76)][take]
    line = dsp.fade(seg(*a, 150, None, 4), .02, .05)
    board = level(dsp.modal([(148, 1, .09), (236, .7, .07), (402, .4, .05)], .2, gen, .002, .05) * .1) * db(-12)
    return dsp.mix(.62, [(dsp.pv(line, 1.35, 1024) if take < 2 else line, .02, 1), (board, .0, 1), (seg(333084, 2.62, 2.72, 200, None, 4, -8), .47, 1)])


# ---- body and air ----

@sfx("foley.stairs", "foley", 3, vary=(.04, .1), level=-1, tails=("stair",), tail_takes=2)
def stairs(gen, take):
    """A flight taken at a run."""
    from recipes.steps import one
    parts, t = [], 0.0
    for i in range(6):
        x = one(365544, take * 6 + i, gen, .34, low=60)
        parts += [(x * gen.uniform(.75, 1), t, db(-.5 * i)), (low_thud(gen, 118 + 8 * (i % 2), .12), t, .22)]
        t += .17 + gen.uniform(-.012, .012)
    return dsp.mix(1.35, parts + [(cloth(1.1, gen, -13), 0, 1)])


@sfx("foley.vanish", "foley", 3, vary=(.02, .05), level=-2)
def vanish(gen, take):
    """The air closes where somebody stood."""
    v = clip(407013, 1 + take * 2.5, 2.2 + take * 2.5, 140, 3200, 6)
    v = dsp.shape(v, dsp.env([(0, 0), (.62, 1), (.66, .15), (1.0, 0)], len(v) / dsp.SR, "cos"))
    low = dsp.osc(dsp.env([(0, 58), (.5, 38), (1.0, 34)], .95)) * dsp.env([(0, 0), (.02, 1), (.95, 0)], .95, "cos")
    return dsp.mix(1.65, [(level(v), 0, 1), (low * .24, .64, 1), (level(dsp.bp(dsp.pink(.7, gen, 1.4), 40, 260) * dsp.env([(0, 1), (.7, 0)], curve="cos")) * db(-6), .64, 1)])


@sfx("void.fall", "foley", 2, vary=(.02, .04), level=2)
def void_fall(gen, take):
    """Wind that keeps growing, and then is not there."""
    sec = 1.62
    v = np.linspace(0, 1, n_of(sec))
    w = dsp.texture(clip(422859, .5, 10.8, 60), sec, .5, gen, 3)
    x = dsp.sweep_filter(w, "low", 500 + 6500 * v ** 2, .8) * (.05 + v ** 2)
    roar = dsp.sweep_filter(dsp.pink(sec, gen, .8), "band", 220 + 1500 * v ** 1.5, .7) * v ** 1.8
    flap = level(clip(164475, .95, 1.6, 60, 5000, 6)) * db(-9)
    low = dsp.osc(dsp.env([(0, 44), (.9, 30)], .9)) * dsp.env([(0, 0), (.02, 1), (.9, 0)], .9, "cos")
    return dsp.mix(2.6, [(dsp.fade(level(x) * db(-2) + level(roar), .2, .015), 0, 1), (flap, .95, 1), (low * .22, 1.63, 1)])
