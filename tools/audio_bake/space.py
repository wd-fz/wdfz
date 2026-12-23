"""Rooms of the school as impulse responses, and head-related placement.

Early sound comes from image sources in a shoebox of the room's real size, each reflection
filtered by its walls and by the head (SADIE II, KU100). The late field is noise with a decay per
octave band and the interaural coherence of a diffuse field, matched to the early energy.
"""
import functools
import os

import numpy as np
from scipy import signal, spatial

from dsp import SR, TAU, db, n_of, rng, stereo

BANDS = np.array([125, 250, 500, 1000, 2000, 4000, 8000, 16000], float)
AIR = np.array([.0004, .001, .002, .005, .010, .026, .090, .30])  # dB per metre, about 20 °C and 50 %
C = 343.0
CACHE = os.environ.get("WDFZ_AUDIO_CACHE", os.path.expanduser("~/.cache/wdfz-audio"))

# size x (across), y (up), z (along) in metres; absorption per band; the late decay follows from them.
ROOMS = {
    # terrazzo and painted plaster; the panes and the wooden doors along it swallow the low end
    "hall": dict(size=(2.9, 3.3, 38.0), a=(.20, .14, .085, .062, .058, .066, .090, .14), scatter=.30),
    "room": dict(size=(7.2, 3.3, 9.0), a=(.19, .16, .14, .13, .14, .16, .20, .28), scatter=.45),
    "stair": dict(size=(3.2, 15.0, 6.0), a=(.055, .045, .040, .040, .045, .055, .080, .13), scatter=.45),
    "garage": dict(size=(34.0, 2.9, 58.0), a=(.050, .050, .055, .060, .070, .085, .12, .18), scatter=.35),
    "tiles": dict(size=(3.6, 3.0, 6.0), a=(.055, .050, .045, .045, .050, .060, .080, .12), scatter=.35),
    "tower": dict(size=(5.2, 15.0, 5.2), a=(.040, .040, .040, .045, .055, .070, .10, .16), scatter=.40),
    "canteen": dict(size=(22.0, 4.8, 32.0), a=(.12, .10, .09, .09, .10, .11, .14, .20), scatter=.45),
    "cold": dict(size=(4.0, 2.8, 6.0), a=(.10, .07, .05, .05, .05, .06, .08, .12), scatter=.25),
    "lift": dict(size=(1.6, 2.3, 1.5), a=(.22, .16, .12, .11, .11, .13, .17, .24), scatter=.20),
    "locker": dict(size=(.6, 1.9, .55), a=(.30, .26, .24, .26, .32, .40, .50, .60), scatter=.25),
    "cabin": dict(size=(1.4, 1.15, 2.5), a=(.30, .36, .42, .48, .55, .60, .66, .72), scatter=.40),
    "server": dict(size=(8.0, 3.0, 12.0), a=(.16, .14, .13, .14, .15, .17, .22, .30), scatter=.50),
    "void": dict(size=(70.0, 55.0, 110.0), a=(.030, .028, .028, .030, .036, .050, .080, .16), scatter=.60),
}


@functools.lru_cache(None)
def _hrirs():
    import h5py
    with h5py.File(os.path.join(CACHE, "D1_48K_24bit_256tap_FIR_SOFA.sofa"), "r") as f:
        ir = f["Data.IR"][:].astype(float)
        pos = f["SourcePosition"][:].astype(float)
    ir = signal.resample_poly(ir, 147, 160, axis=2)
    ir *= 160 / 147 / np.sqrt(np.mean(np.sum(ir ** 2, 2)))          # unit energy on average
    az, el = np.radians(pos[:, 0]), np.radians(pos[:, 1])           # SOFA: anticlockwise, 0 = ahead
    d = np.stack([-np.sin(az) * np.cos(el), np.sin(el), -np.cos(az) * np.cos(el)], 1)  # x right, y up, -z ahead
    return spatial.cKDTree(d), ir


def direction(az, el=0.0):
    """Degrees: 0 ahead, +90 right, 180 behind; el up."""
    a, e = np.radians(az), np.radians(el)
    return np.array([np.sin(a) * np.cos(e), np.sin(e), -np.cos(a) * np.cos(e)])


def hrir(d):
    """The nearest measured responses. d: (k, 3) unit vectors → (k, 2, taps)."""
    tree, ir = _hrirs()
    return ir[tree.query(np.atleast_2d(d))[1]]


def head(x, az, el=0.0):
    """A dry mono sound at a fixed direction, as heard on headphones."""
    h = hrir(direction(az, el))[0]
    return np.stack([signal.fftconvolve(x, h[0]), signal.fftconvolve(x, h[1])], 1)


def near(x, az, dist=0.12, el=0.0):
    """Right at the ear: the near ear gains level and low end, the far ear is shadowed."""
    y = head(x, az, el)
    s = np.sin(np.radians(az))
    k = np.clip(0.35 / max(dist, 0.06), 1, 5)
    ld = db(6.0 * abs(s) * np.log2(k) * 0.55)
    g = np.array([ld if s < 0 else 1 / ld, ld if s > 0 else 1 / ld])
    y = y * g
    # Proximity: the bass of a source at the ear reaches it almost alone.
    low = signal.sosfilt(signal.butter(1, 260 / (SR / 2), output="sos"), x)
    low = np.concatenate([low, np.zeros(len(y) - len(low))])
    y[:, 0] += low * 0.5 * (1 - s) * np.log2(k) * 0.35
    y[:, 1] += low * 0.5 * (1 + s) * np.log2(k) * 0.35
    return y


def head_move(x, az, el=0.0, dist=None, block=512):
    """A moving source. az, el, dist: breakpoints [(t, value), …] or numbers; level falls as 1/dist."""
    def curve(v, t):
        return np.full(len(t), float(v)) if np.isscalar(v) else np.interp(t, [p[0] for p in v], [p[1] for p in v])
    n = len(x)
    hops = np.arange(0, n + block, block)
    t = hops / SR
    a, e = np.radians(curve(az, t)), np.radians(curve(el, t))
    r = curve(dist, t) if dist is not None else np.ones(len(t))
    d = np.stack([np.sin(a) * np.cos(e), np.sin(e), -np.cos(a) * np.cos(e)], 1)
    h = hrir(d)
    taps = h.shape[2]
    out = np.zeros((n + 2 * block + taps, 2))
    w = np.sin(np.pi * (np.arange(2 * block) + .5) / (2 * block)) ** 2
    pad = np.concatenate([np.zeros(block), x, np.zeros(2 * block)])
    for k, i in enumerate(hops):
        s = pad[i:i + 2 * block] * w / max(r[k], .08)
        if len(s) < 2 * block or not np.any(s):
            continue
        for c in range(2):
            y = signal.fftconvolve(s, h[k, c])
            j = i - block
            q = max(0, -j)
            m = min(len(y), len(out) - j)
            out[j + q:j + m, c] += y[q:m]
    return out[:n + taps]


def _band_fir(gains, taps=256):
    """(k, bands) gains → zero-phase spectra on the rfft grid."""
    f = np.fft.rfftfreq(taps, 1 / SR)
    x = np.log2(np.maximum(f, 60))
    b = np.log2(BANDS)
    g = np.log(np.maximum(gains, 1e-7))
    out = np.empty((len(gains), len(f)))
    i = np.clip(np.searchsorted(b, x) - 1, 0, len(b) - 2)
    u = np.clip((x - b[i]) / (b[i + 1] - b[i]), 0, 1)
    out[:] = np.exp(g[:, i] * (1 - u) + g[:, i + 1] * u)
    return out


def rt60(room):
    r = ROOMS[room]
    x, y, z = r["size"]
    v, s = x * y * z, 2 * (x * y + y * z + x * z)
    a = np.array(r["a"])
    return 0.161 * v / (-s * np.log(1 - a) + 4 * (AIR / 4.343) * v)


def diffuse(sec, rt, gen, spread=1.0):
    """Two-channel noise decaying per band, with diffuse-field coherence between the ears."""
    n = n_of(sec)
    m = 2 ** int(np.ceil(np.log2(n + 1)))
    f = np.fft.rfftfreq(m, 1 / SR)
    n1, n2 = np.fft.rfft(gen.standard_normal(m)), np.fft.rfft(gen.standard_normal(m))
    x = TAU * f * 0.19 / C * spread
    coh = np.where(x < 1e-6, 1.0, np.sin(np.maximum(x, 1e-9)) / np.maximum(x, 1e-9)) * np.exp(-(f / 2200) ** 2)
    left, right = n1, coh * n1 + np.sqrt(np.maximum(0, 1 - coh ** 2)) * n2
    edges = np.concatenate([[0], np.sqrt(BANDS[1:] * BANDS[:-1]), [SR / 2 + 1]])
    t = np.arange(n) / SR
    out = np.zeros((n, 2))
    lf = np.log2(np.maximum(f, 1.0))
    le = np.log2(np.maximum(edges, 1.0))
    for b in range(len(BANDS)):
        # raised-cosine band edges, a third of an octave wide
        lo = 1.0 if b == 0 else np.clip((lf - le[b]) / .34 + .5, 0, 1)
        hi = 1.0 if b == len(BANDS) - 1 else np.clip((le[b + 1] - lf) / .34 + .5, 0, 1)
        g = np.sin(np.pi / 2 * lo) * np.sin(np.pi / 2 * hi)
        e = 10 ** (-3 * t / max(rt[b], .02))
        out[:, 0] += np.fft.irfft(left * g, m)[:n] * e
        out[:, 1] += np.fft.irfft(right * g, m)[:n] * e
    return out


@functools.lru_cache(160)
def ir(room, dist=4.0, az=0.0, el=0.0, direct=True, sec=None, seed=0, early_ms=80.0, blocked=0.0):
    """Stereo response for a source `dist` metres away at azimuth az. The direct sound at 1 m has
    unit gain. direct=False leaves only the room; blocked (0…1) hides the direct path behind a wall
    or door, dulling it and the first reflections."""
    r = ROOMS[room]
    size = np.array(r["size"], float)
    a = np.array(r["a"], float)
    beta = np.sqrt(1 - a)
    gen = rng("room", room, seed)
    d0 = direction(az, el) * dist
    # Listener at ear height near the middle, facing along the room; the source inside the shell.
    lis = np.array([size[0] * .46, min(1.55, size[1] * .7), size[2] * .52])
    src = lis + d0
    m = np.minimum(size * .08, .3)
    if np.any(src < m) or np.any(src > size - m):
        lis = np.clip(lis - (np.maximum(src - (size - m), 0) + np.minimum(src - m, 0)), m, size - m)
        src = np.clip(lis + d0, m, size - m)
    reach = (early_ms / 1000 * 1.3) * C + dist
    k = np.maximum(1, np.minimum(28, np.ceil(reach / (2 * size)).astype(int)))
    gx = [np.arange(-q, q + 1) for q in k]
    N = np.stack(np.meshgrid(*gx, indexing="ij"), -1).reshape(-1, 3)
    pos, order = [], []
    for u in np.ndindex(2, 2, 2):
        u = np.array(u)
        p = (1 - 2 * u) * src + 2 * N * size - lis
        pos.append(p)
        order.append((np.abs(N - u) + np.abs(N)).sum(1))
    pos, order = np.concatenate(pos), np.concatenate(order)
    dd = np.linalg.norm(pos, axis=1)
    keep = dd < reach
    pos, order, dd = pos[keep], order[keep], dd[keep]
    pos = pos + gen.normal(0, .035, pos.shape) * (order[:, None] > 0) * np.minimum(size, 3).min()
    dd = np.maximum(np.linalg.norm(pos, axis=1), .12)
    if not direct:
        pos, order, dd = pos[order > 0], order[order > 0], dd[order > 0]
    if len(pos) > 9000:
        i = np.argsort(dd)[:9000]
        pos, order, dd = pos[i], order[i], dd[i]
    sc = 1 - r["scatter"]
    g = beta[None] ** order[:, None] * sc ** (np.minimum(order, 4) * .5)[:, None] * db(1) ** 0 * 10 ** (-AIR[None] * dd[:, None] / 20) / dd[:, None]
    if blocked > 0:
        dull = np.array([-3, -5, -8, -12, -17, -22, -28, -34]) * blocked
        first = np.exp(-order / 1.5)
        g = g * 10 ** (dull[None] * first[:, None] / 20)
    rt = rt60(room)
    total = n_of(sec if sec else min(12.0, max(.25, rt[:5].max() * 1.05) + dist / C))
    out = np.zeros((total + 1024, 2))
    H = np.fft.rfft(hrir(pos / np.maximum(np.linalg.norm(pos, axis=1), 1e-6)[:, None]), 512, axis=2)
    B = _band_fir(g, 512)
    # zero-phase band filters, centred 128 samples in
    sh = np.exp(-1j * TAU * np.arange(257) * 64 / 512)
    h = np.fft.irfft(H * (B * sh)[:, None, :], 512, axis=2)
    at = dd / C * SR
    i0 = np.floor(at).astype(int)
    fr = at - i0
    for q in range(len(pos)):
        if i0[q] + 513 >= len(out):
            continue
        out[i0[q]:i0[q] + 512] += h[q].T * (1 - fr[q])
        out[i0[q] + 1:i0[q] + 513] += h[q].T * fr[q]
    out = out[64:]
    # Late field: starts under the early part and takes over by early_ms.
    t0, t1 = dist / C + early_ms / 1000 * .35, dist / C + early_ms / 1000
    late = diffuse(total / SR, rt, gen)
    i, j = int(t0 * SR), int(t1 * SR)
    j = min(j, total - 2)
    ref = np.sqrt(np.mean(out[i:j] ** 2) / max(1e-20, np.mean(late[i:j] ** 2)))
    v = size.prod()
    theory = 4 * np.sqrt(np.pi * C / (v * SR))   # reverberant level of a unit source, per sample
    lvl = ref if order.size and np.isfinite(ref) and ref > 0 else theory
    ramp = np.clip((np.arange(total) - i * .5) / max(1, j - i * .5), 0, 1)
    ramp = np.sin(np.pi / 2 * ramp)
    fall = np.ones(total)
    q = int(t1 * SR)
    if q < total:
        w = n_of(.03)
        fall[q:q + w] = np.linspace(1, 0, len(fall[q:q + w]))
        fall[q + w:] = 0
    res = out[:total] * fall[:, None] + late * lvl * ramp[:, None]
    e = n_of(min(.25, total / SR * .2))
    res[-e:] *= (np.cos(np.linspace(0, np.pi / 2, e)) ** 2)[:, None]
    return res


@functools.lru_cache(64)
def ir_out(dist=20.0, az=0.0, sec=2.6, direct=True, seed=0, blocked=0.0, walls=((31, -68, .5), (46, 40, .55), (74, 160, .42), (118, -20, .3), (163, 95, .22))):
    """Between the school buildings: the direct path over the ground, single slaps from the façades
    (distance m, azimuth, strength) smeared by windows and balconies, and a thin long wash."""
    gen = rng("out", seed)
    n = n_of(sec)
    out = np.zeros((n + 2048, 2))

    def arrival(d, a, el, g, smear):
        gains = 10 ** (-AIR * d / 20) * g / max(d, .5)
        if smear:
            gains = gains * np.array([.7, .85, 1, 1, .9, .7, .45, .25])
        if blocked and not smear:
            gains = gains * 10 ** (np.array([-3, -6, -9, -13, -18, -24, -30, -36]) * blocked / 20)
        H = np.fft.rfft(hrir(direction(a, el)), 512, axis=2)[0]
        B = _band_fir(gains[None], 512)[0]
        h = np.fft.irfft(H * B * np.exp(-1j * TAU * np.arange(257) * 64 / 512), 512, axis=1).T
        i = int(d / C * SR)
        if not smear:
            out[i:i + 512] += h[:max(0, len(out) - i)]
            return
        m = 90
        dt = gen.exponential(smear, m)
        amp = gen.standard_normal(m) * np.exp(-dt / (smear * 1.2)) / np.sqrt(m) * 3.0
        for q in range(m):
            j = i + int(dt[q] * SR)
            if j + 512 < len(out):
                out[j:j + 512] += h * amp[q]
    if direct:
        arrival(dist, az, 0, 1.0, 0)
        arrival(np.hypot(dist, 3.1), az, -8, .55, 0)
    for w, a, g in walls:
        path = np.sqrt(w * w + (w + dist) ** 2) * .82 + w * .25
        arrival(path, a, 6, g * dist ** .15, .010 + w / 9000)
    rt = np.array([2.3, 2.2, 2.0, 1.7, 1.3, .85, .4, .18])
    wash = diffuse(n / SR, rt, gen, .9)
    t = np.arange(n) / SR
    up = np.clip((t - dist / C - .05) / .25, 0, 1) ** 1.5
    out = out[64:64 + n]
    e = np.sqrt(np.mean(out[n_of(dist / C + .06):] ** 2)) if dist / C + .06 < sec else 0
    out += wash * up[:, None] * max(e, 1e-5) * 2.2
    out[-n_of(.2):] *= np.linspace(1, 0, n_of(.2))[:, None]
    return out


def put(x, room, dist=4.0, az=0.0, el=0.0, wet=1.0, direct=True, **kw):
    """x (mono) in a room, as stereo."""
    h = ir_out(dist, az, direct=direct, **kw) if room == "out" else ir(room, dist, az, el, direct=direct, **kw)
    if wet != 1.0 and direct:
        d = ir_out(dist, az, direct=False, **kw) if room == "out" else ir(room, dist, az, el, direct=False, **kw)
        h = h.copy()
        m = min(len(h), len(d))
        h[:m] += d[:m] * (wet - 1)
    y = np.stack([signal.fftconvolve(x, h[:, c]) for c in range(2)], 1)
    return y


GRID = np.array([.3, .6, 1.1, 1.8, 3.0, 5.0, 8.0, 12.0, 18.0, 27.0, 40.0])


def around(x, room, dist, az, el=0.0):
    """What a source leaves in the room, without its direct sound, starting when that arrives. Taken
    from the nearest of a few places, so that a scene with fifty sources needs only a few responses."""
    q = float(GRID[np.argmin(np.abs(np.log(GRID / max(dist, .2))))])
    a = float((round(az / 45) * 45 + 180) % 360 - 180)
    h = ir_out(q, a, direct=False) if room == "out" else ir(room, q, a, float(np.clip(round(el / 40) * 40, -80, 80)), direct=False)
    h = h[max(0, n_of(q / C) - 32):]
    return np.stack([signal.fftconvolve(x, h[:, c]) for c in range(2)], 1)


def wash(x, room, sec=None, seed=0):
    """Only the diffuse field: a wide tail without a direction, level like the room's own."""
    rt = rt60(room) if room != "out" else np.array([2.3, 2.2, 2.0, 1.7, 1.3, .85, .4, .18])
    n = sec or min(9.0, rt[:5].max() * 1.05)
    h = _wash_ir(room, n, seed)
    s = stereo(x)
    return np.stack([signal.fftconvolve(s[:, c], h[:, c]) for c in range(2)], 1)


@functools.lru_cache(64)
def _wash_ir(room, sec, seed):
    rt = rt60(room) if room != "out" else np.array([2.3, 2.2, 2.0, 1.7, 1.3, .85, .4, .18])
    h = diffuse(sec, rt, rng("wash", room, seed))
    t = np.arange(len(h)) / SR
    pre = {"hall": .012, "room": .006, "garage": .02, "out": .09, "void": .06, "stair": .012, "tower": .012}.get(room, .004)
    h *= np.clip(t / (pre * 2), 0, 1)[:, None] ** 1.5
    return h / np.sqrt(np.sum(h ** 2) / 2)


def tail(x, room):
    """What a place adds to a sound three metres away: early slaps and the decay, no direct sound.
    Played as a plain stereo voice beside the positioned dry one."""
    # Outdoors the façades answer about 10 dB louder than they should: an empty campus has to be heard.
    h = ir_out(12.0, 0.0, direct=False, sec=2.8) * db(10) if room == "out" else ir(room, 3.0, 0.0, direct=False, seed=7)
    return np.stack([signal.fftconvolve(x, h[:, c]) for c in range(2)], 1)
