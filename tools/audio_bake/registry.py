"""Where the recipes register. Levels: `target` is the K-weighted loudest 100 ms in dBFS before the
16 dB of output gain in audio_fx.gd; a recipe's `level` moves it for that sound."""

CATS = {
    "ui": {"target": -40, "wet": 0.0},
    "step": {"target": -49, "wet": 0.22},
    "foley": {"target": -36, "wet": 0.3},
    "world": {"target": -45, "wet": 0.6},
    "distant": {"target": -46, "wet": 0.6},
    "threat": {"target": -31, "wet": 0.4},
    "event": {"target": -30, "wet": 0.5},
    "death": {"target": -26, "wet": 0.4},
    "scene": {"target": -32, "wet": 0.35},
    "music": {"target": -34, "wet": 0.45},
    "void": {"target": -50, "wet": 0.9},
}
SFX = {}
BEDS = {}


def sfx(key, cat, takes=3, level=0.0, vary=(0.02, 0.06), wet=None, q=4.0, fade=0.012, tails=(), tail_takes=2):
    def wrap(fn):
        SFX[key] = dict(fn=fn, cat=cat, takes=takes, level=level, vary=vary, q=q, fade=fade,
                        wet=CATS[cat]["wet"] if wet is None else wet, tails=tuple(tails), tail_takes=tail_takes)
        return fn
    return wrap


def bed(key, q=0.0):
    def wrap(fn):
        BEDS[key] = dict(fn=fn, q=q)
        return fn
    return wrap
