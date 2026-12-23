"""Signal tools for the sound bake. Everything is float64 at 44.1 kHz; mono is (n,), stereo (n, 2).

The helpers are deterministic: random parts take a numpy Generator, normally `rng(name)`.
"""
import zlib
from fractions import Fraction

import numpy as np
from scipy import signal
from scipy.ndimage import maximum_filter1d, minimum_filter1d, uniform_filter1d

SR = 44100
TAU = 2 * np.pi


def rng(*key):
    return np.random.default_rng(zlib.crc32("/".join(map(str, key)).encode()))


def n_of(sec):
    return max(1, int(round(sec * SR)))


def db(x):
    return 10.0 ** (x / 20.0)


def to_db(x):
    return 20.0 * np.log10(max(1e-12, float(x)))


def silence(sec, stereo=False):
    return np.zeros((n_of(sec), 2) if stereo else n_of(sec))


def stereo(x):
    return x if x.ndim == 2 else np.stack([x, x], 1)


def mono(x):
    return x if x.ndim == 1 else x.mean(1)


def per_channel(fn, x):
    return fn(x) if x.ndim == 1 else np.stack([fn(x[:, c]) for c in range(x.shape[1])], 1)


# ---- filters ----

def _sos(kind, f, order=2):
    f = np.clip(np.asarray(f, float), 5.0, SR / 2 - 200)
    return signal.butter(order, f / (SR / 2), kind, output="sos")


def hp(x, f, order=2):
    return signal.sosfilt(_sos("high", f, order), x, axis=0)


def lp(x, f, order=2):
    return signal.sosfilt(_sos("low", f, order), x, axis=0)


def bp(x, lo, hi, order=2):
    return hp(lp(x, hi, order), lo, order)


def _biquad(x, b, a):
    return signal.lfilter(np.array(b) / a[0], np.array(a) / a[0], x, axis=0)


def peak(x, f, gain_db, q=1.0):
    a = db(gain_db) ** 0.5
    w = TAU * min(f, SR * 0.49) / SR
    al = np.sin(w) / (2 * q)
    c = np.cos(w)
    return _biquad(x, [1 + al * a, -2 * c, 1 - al * a], [1 + al / a, -2 * c, 1 - al / a])


def shelf(x, f, gain_db, high=True, slope=0.8):
    a = db(gain_db) ** 0.5
    w = TAU * min(f, SR * 0.49) / SR
    c, s = np.cos(w), np.sin(w)
    al = s / 2 * np.sqrt((a + 1 / a) * (1 / slope - 1) + 2)
    k = 2 * np.sqrt(a) * al
    if high:
        return _biquad(x, [a * ((a + 1) + (a - 1) * c + k), -2 * a * ((a - 1) + (a + 1) * c), a * ((a + 1) + (a - 1) * c - k)],
                       [(a + 1) - (a - 1) * c + k, 2 * ((a - 1) - (a + 1) * c), (a + 1) - (a - 1) * c - k])
    return _biquad(x, [a * ((a + 1) - (a - 1) * c + k), 2 * a * ((a - 1) - (a + 1) * c), a * ((a + 1) - (a - 1) * c - k)],
                   [(a + 1) + (a - 1) * c + k, -2 * ((a - 1) + (a + 1) * c), (a + 1) + (a - 1) * c - k])


def reson(x, f, q):
    """Two-pole resonator with unit gain at f."""
    w = TAU * f / SR
    r = np.exp(-w / (2 * q))
    b0 = (1 - r) * np.sqrt(1 - 2 * r * np.cos(2 * w) + r * r)
    return signal.lfilter([b0], [1, -2 * r * np.cos(w), r * r], x, axis=0)


def sweep_filter(x, kind, f, q=0.7, block=64):
    """Time-varying biquad: f is a per-sample curve (or breakpoints for env())."""
    f = np.broadcast_to(np.asarray(f, float), (len(x),))
    out = np.empty_like(x)
    zi = np.zeros((2,) + x.shape[1:])
    for i in range(0, len(x), block):
        w = TAU * np.clip(f[i], 10, SR * 0.47) / SR
        c, al = np.cos(w), np.sin(w) / (2 * q)
        if kind == "low":
            b = np.array([(1 - c) / 2, 1 - c, (1 - c) / 2])
        elif kind == "high":
            b = np.array([(1 + c) / 2, -(1 + c), (1 + c) / 2])
        else:
            b = np.array([al, 0, -al])
        a = np.array([1 + al, -2 * c, 1 - al])
        out[i:i + block], zi = signal.lfilter(b / a[0], a / a[0], x[i:i + block], axis=0, zi=zi)
    return out


def tilt(x, gain_db_per_oct, pivot=1000.0):
    """Linear-phase spectral tilt."""
    n = len(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    g = db(gain_db_per_oct * np.log2(np.maximum(f, 20) / pivot))
    return per_channel(lambda c: np.fft.irfft(np.fft.rfft(c) * g, n), x)


def fir_eq(x, points, taps=2049):
    """Linear-phase EQ through (Hz, dB) points, log-interpolated."""
    f = np.array([p[0] for p in points], float)
    g = np.array([p[1] for p in points], float)
    grid = np.fft.rfftfreq(taps - 1, 1 / SR)
    gi = np.interp(np.log(np.maximum(grid, 1)), np.log(f), g)
    h = np.fft.irfft(db_arr(gi), taps - 1)
    h = np.roll(h, taps // 2)[:taps - 1] * signal.windows.hann(taps - 1)
    return per_channel(lambda c: signal.fftconvolve(c, h)[taps // 2:taps // 2 + len(c)], x)


def db_arr(x):
    return 10.0 ** (np.asarray(x) / 20.0)


def dc(x):
    return hp(x - x.mean(0), 18.0)


# ---- envelopes and levels ----

def env(points, sec=None, curve="lin"):
    """Breakpoint envelope [(t, v), …]; curve 'lin', 'exp' (values must be > 0) or 'cos'."""
    t = np.array([p[0] for p in points], float)
    v = np.array([p[1] for p in points], float)
    x = np.arange(n_of(sec if sec is not None else t[-1])) / SR
    if curve == "exp":
        return np.exp(np.interp(x, t, np.log(np.maximum(v, 1e-6))))
    if curve == "cos":
        i = np.clip(np.searchsorted(t, x, "right") - 1, 0, len(t) - 2)
        u = np.clip((x - t[i]) / np.maximum(t[i + 1] - t[i], 1e-9), 0, 1)
        return v[i] + (v[i + 1] - v[i]) * (0.5 - 0.5 * np.cos(np.pi * u))
    return np.interp(x, t, v)


def shape(x, e):
    e = e[:len(x)] if len(e) >= len(x) else np.concatenate([e, np.full(len(x) - len(e), e[-1])])
    return x * (e if x.ndim == 1 else e[:, None])


def fade(x, a=0.002, r=0.01, curve="cos"):
    x = x.copy()
    na, nr = min(len(x), int(a * SR)), min(len(x), int(r * SR))
    if na > 1:
        w = 0.5 - 0.5 * np.cos(np.pi * np.arange(na) / na)
        x[:na] = (x[:na].T * w).T
    if nr > 1:
        w = 0.5 + 0.5 * np.cos(np.pi * np.arange(1, nr + 1) / nr)
        if curve == "exp":
            w = w ** 2
        x[-nr:] = (x[-nr:].T * w).T
    return x


def norm(x, peak_db=-1.0):
    m = np.abs(x).max()
    return x if m < 1e-9 else x * (db(peak_db) / m)


def rms(x):
    return float(np.sqrt(np.mean(np.square(x)) + 1e-20))


def follower(x, att=0.002, rel=0.08):
    """Smoothed peak envelope."""
    m = np.abs(x) if x.ndim == 1 else np.abs(x).max(1)
    m = maximum_filter1d(m, max(1, int(att * SR)))
    return uniform_filter1d(signal.lfilter([1 - np.exp(-1 / (rel * SR))], [1, -np.exp(-1 / (rel * SR))], m), max(1, int(att * SR)))


def compress(x, thr=-24.0, ratio=3.0, att=0.004, rel=0.12, makeup=0.0):
    e = 20 * np.log10(follower(x, att, rel) + 1e-9)
    over = np.maximum(0, e - thr)
    g = db_arr(-over * (1 - 1 / ratio) + makeup)
    return shape(x, g)


def soften(x, drive=1.0):
    """Gentle odd saturation that keeps small signals unchanged."""
    return np.tanh(x * drive) / drive


def flat(x, win=2.5, depth=1.0):
    """Even out slow level changes, so that a texture can be given its own swells."""
    p = np.square(x) if x.ndim == 1 else np.square(x).mean(1)
    k = int(win * SR)
    e = np.sqrt(uniform_filter1d(uniform_filter1d(p, k, mode="nearest"), k, mode="nearest") + 1e-12)
    return shape(x, (np.median(e) / np.maximum(e, np.median(e) * 0.02)) ** depth)


def limit(x, ceiling_db=-1.0, look=0.003):
    """Look-ahead peak limiter."""
    c = db(ceiling_db)
    m = np.abs(x) if x.ndim == 1 else np.abs(x).max(1)
    g = np.minimum(1.0, c / np.maximum(m, 1e-9))
    k = max(1, int(look * SR))
    g = uniform_filter1d(minimum_filter1d(g, 2 * k + 1), k)
    return shape(x, np.minimum(g, 1.0))


# K weighting (BS.1770), used for the loudness calibration.
_K1 = ([1.5308412300498355, -2.6509799951536985, 1.1690790799210682], [1.0, -1.6636551132560202, 0.7125954280732254])
_K2 = ([1.0, -2.0, 1.0], [1.0, -1.9891696736297957, 0.9891990357870394])


def k_weight(x):
    return signal.lfilter(*_K2, signal.lfilter(*_K1, x, axis=0), axis=0)


def loudest(x, win=0.1):
    """K-weighted level of the loudest `win` seconds, dBFS (channels summed as power / 2 for stereo)."""
    y = k_weight(np.concatenate([x, np.zeros((int(win * SR),) + x.shape[1:])]))
    p = y ** 2 if y.ndim == 1 else (y ** 2).sum(1) / 2
    c = np.concatenate([[0], np.cumsum(p)])
    w = int(win * SR)
    return 10 * np.log10(max(1e-12, ((c[w:] - c[:-w]) / w).max()))


def loud_mean(x):
    y = k_weight(x)
    p = y ** 2 if y.ndim == 1 else (y ** 2).sum(1) / 2
    return 10 * np.log10(max(1e-12, p.mean()))


# ---- time and pitch ----

def resample(x, ratio):
    """Play back `ratio` times faster (pitch and speed together), band-limited."""
    if abs(ratio - 1) < 1e-5:
        return x.copy()
    r = Fraction(1 / ratio).limit_denominator(500)
    return signal.resample_poly(x, r.numerator, r.denominator, axis=0)


def varispeed(x, ratio_curve):
    """Speed follows a curve sampled on the output."""
    t = np.concatenate([[0], np.cumsum(ratio_curve)[:-1]])
    t = t[t < len(x) - 2]
    i = t.astype(int)
    f = t - i
    return x[i] * (1 - f) + x[i + 1] * f if x.ndim == 1 else x[i] * (1 - f)[:, None] + x[i + 1] * f[:, None]


def stretch(x, factor, win=0.35, gen=None):
    """Paulstretch: random-phase smear, for drones and frozen tails. Channels keep one phase set
    unless x is stereo with gen given twice; independent takes are decorrelated by a new gen."""
    gen = gen or rng("stretch")
    w = int(win * SR) // 2 * 2
    h = w // 2
    wnd = np.power(1 - np.power(np.linspace(-1, 1, w), 2), 1.25)
    xs = x if x.ndim == 2 else x[:, None]
    pad = np.concatenate([np.zeros((w // 2, xs.shape[1])), xs, np.zeros((w, xs.shape[1]))])
    n_out = int(len(xs) * factor)
    out = np.zeros((n_out + 2 * w, xs.shape[1]))
    old = np.zeros((h, xs.shape[1]))
    pos, o = 0.0, 0
    step = h / factor
    while o < n_out + w:
        i = int(pos)
        seg = pad[i:i + w]
        if len(seg) < w:
            seg = np.concatenate([seg, np.zeros((w - len(seg), xs.shape[1]))])
        sp = np.abs(np.fft.rfft(seg * wnd[:, None], axis=0))
        ph = np.exp(1j * gen.uniform(0, TAU, (sp.shape[0], 1)))
        b = np.fft.irfft(sp * ph, w, axis=0) * wnd[:, None]
        out[o:o + h] = b[:h] + old
        old = b[h:]
        pos += step
        o += h
        if int(pos) >= len(pad) - w:
            break
    out = out[:n_out]
    return out[:, 0] if x.ndim == 1 else out


def _stft(x, w, h, wnd):
    n = 1 + max(0, (len(x) - w) // h)
    idx = np.arange(w)[None] + h * np.arange(n)[:, None]
    return np.fft.rfft(x[idx] * wnd, axis=1)


def _istft(s, w, h, wnd, n):
    y = np.fft.irfft(s, w, axis=1) * wnd
    out, wt = np.zeros(h * (len(s) - 1) + w), np.zeros(h * (len(s) - 1) + w)
    for i in range(len(s)):
        out[i * h:i * h + w] += y[i]
        wt[i * h:i * h + w] += wnd ** 2
    out /= np.maximum(wt, 1e-3)
    return out[:n] if len(out) >= n else np.concatenate([out, np.zeros(n - len(out))])


def pv(x, factor, w=2048):
    """Phase-vocoder time stretch (factor > 1 is longer) with identity phase locking."""
    if x.ndim == 2:
        return np.stack([pv(x[:, c], factor, w) for c in range(2)], 1)
    h = w // 4
    wnd = signal.windows.hann(w, False)
    pad = np.concatenate([np.zeros(w), x, np.zeros(w * 2)])
    s = _stft(pad, w, h, wnd)
    t = np.arange(0, len(s) - 2, 1 / factor)
    om = TAU * h * np.arange(w // 2 + 1) / w
    ph = np.angle(s[0])
    out = np.empty((len(t), w // 2 + 1), complex)
    for k, u in enumerate(t):
        i = int(u)
        fr = u - i
        mag = (1 - fr) * np.abs(s[i]) + fr * np.abs(s[i + 1])
        out[k] = mag * np.exp(1j * ph)
        d = np.angle(s[i + 1]) - np.angle(s[i]) - om
        d -= TAU * np.round(d / TAU)
        adv = om + d
        pk = np.nonzero((mag[1:-1] > mag[:-2]) & (mag[1:-1] >= mag[2:]))[0] + 1
        if len(pk):
            near = pk[np.clip(np.searchsorted((pk[1:] + pk[:-1]) / 2, np.arange(len(mag))), 0, len(pk) - 1)]
            a = np.angle(s[i])
            ph = ph[near] + adv[near] + (a - a[near])
        else:
            ph = ph + adv
    n = int(len(x) * factor)
    return _istft(out, w, h, wnd, int(w * factor) + n)[int(w * factor):][:n]


def pitch(x, semis, w=2048):
    """Transpose without changing the length."""
    r = 2 ** (semis / 12)
    y = resample(pv(x, r, w), r)
    return y[:len(x)] if len(y) >= len(x) else np.concatenate([y, np.zeros((len(x) - len(y),) + x.shape[1:])])


def denoise(x, amount_db=18.0, noise=None, w=2048, smooth=4, floor_pct=12, over=1.6):
    """Spectral gate. `noise` is a slice of pure background; without it a low percentile per bin is used."""
    if x.ndim == 2:
        return np.stack([denoise(x[:, c], amount_db, None if noise is None else noise[:, c], w, smooth, floor_pct, over) for c in range(2)], 1)
    h = w // 4
    wnd = signal.windows.hann(w, False)
    pad = np.concatenate([np.zeros(w), x, np.zeros(w)])
    s = _stft(pad, w, h, wnd)
    p = np.abs(s) ** 2
    if noise is not None and len(noise) > w:
        nf = np.mean(np.abs(_stft(noise, w, h, wnd)) ** 2, 0)
    else:
        body = p[4:-4] if len(p) > 12 else p
        nf = np.percentile(body, floor_pct, axis=0) * 2.2
    nf = uniform_filter1d(nf, 5)
    pw = uniform_filter1d(uniform_filter1d(p, 3, axis=0), 3, axis=1)
    g = np.maximum(0, 1 - over * nf / (pw + 1e-14)) ** 0.75
    g = np.maximum(uniform_filter1d(g, smooth, axis=0), db(-amount_db))
    return _istft(s * g, w, h, wnd, len(x) + w)[w:w + len(x)]


# ---- editing ----

def cut(x, a=0.0, b=None):
    return x[int(a * SR):None if b is None else int(b * SR)].copy()


def onsets(x, thr_db=12.0, gap=0.08, rel_db=28.0, hop=0.005):
    """Start times (s) of level jumps."""
    m = mono(x)
    h = int(hop * SR)
    f = m[:len(m) // h * h].reshape(-1, h)
    e = 10 * np.log10((f ** 2).mean(1) + 1e-12)
    top, last, out = e.max(), -9e9, []
    for k in range(3, len(e)):
        if e[k] - min(e[k - 3], e[k - 2]) > thr_db and e[k] > top - rel_db and (k - last) * hop > gap:
            j = k
            while j > 0 and e[j] - e[j - 1] > 2.0:
                j -= 1
            out.append(j * hop)
            last = k
    return out


def split(x, pre=0.004, length=0.5, tail=0.05, **kw):
    """One slice per onset, up to `length` or the next onset."""
    t = onsets(x, **kw)
    out = []
    for i, a in enumerate(t):
        b = min(a + length, (t[i + 1] - 0.012) if i + 1 < len(t) else len(x) / SR)
        if b - a > 0.03:
            out.append(fade(cut(x, max(0, a - pre), b), min(pre, 0.003), min(tail, (b - a) * 0.4)))
    return out


def trim(x, thr_db=-60.0, pre=0.003, post=0.02):
    """Remove leading / trailing silence relative to the peak."""
    m = np.abs(mono(x))
    on = np.nonzero(m > m.max() * db(thr_db))[0]
    if not len(on):
        return x
    a, b = max(0, on[0] - int(pre * SR)), min(len(x), on[-1] + int(post * SR))
    return x[a:b].copy()


def mix(sec, parts, st=None):
    """parts: (signal, at, gain[, pan]) with constant-power pan −1…1."""
    st = st if st is not None else any(p[0].ndim == 2 or len(p) > 3 for p in parts)
    n = n_of(sec)
    out = np.zeros((n, 2) if st else n)
    for p in parts:
        s, at, g = p[0], int(round(p[1] * SR)), p[2]
        if at < 0:
            s, at = s[-at:], 0
        if at >= n or not len(s):
            continue
        s = s[:n - at] * g
        if st:
            s = pan(s, p[3] if len(p) > 3 else 0.0)
        out[at:at + len(s)] += s
    return out


def pan(x, p):
    a = (np.clip(p, -1, 1) + 1) * np.pi / 4
    if x.ndim == 1:
        return np.stack([x * np.cos(a), x * np.sin(a)], 1)
    return x * np.array([np.cos(a), np.sin(a)]) * np.sqrt(2)


def place(out, s, at, g=1.0, p=0.0):
    """Add in place, growing nothing: parts past the end are cut."""
    i = int(round(at * SR))
    if i < 0:
        s, i = s[-i:], 0
    s = s[:max(0, len(out) - i)]
    if len(s):
        if out.ndim == 2:
            out[i:i + len(s)] += pan(s, p) * g if s.ndim == 1 else s * g
        else:
            out[i:i + len(s)] += mono(s) * g
    return out


def pad_to(x, sec):
    n = n_of(sec)
    return x[:n] if len(x) >= n else np.concatenate([x, np.zeros((n - len(x),) + x.shape[1:])])


def reverse(x):
    return x[::-1].copy()


def seamless(x, sec, xf=1.5):
    """A loop of `sec` seconds: the end crossfades (equal power) into what precedes the start."""
    n, k = n_of(sec), n_of(min(xf, sec * 0.5))
    if len(x) < n + k:
        raise ValueError(f"loop needs {(n + k) / SR:.2f}s, has {len(x) / SR:.2f}s")
    y = x[k:k + n].copy()
    w = np.sin(np.pi / 2 * np.arange(k) / k)
    if x.ndim == 2:
        w = w[:, None]
    y[n - k:] = x[n:n + k] * np.sqrt(1 - w ** 2) + x[:k] * w
    return y


def texture(src, sec, grain=0.9, gen=None, density=3.0, jitter=1.0, pitch_cents=0.0):
    """Endless texture from a recording: overlapping Hann grains from random places."""
    gen = gen or rng("texture")
    n, g = n_of(sec), n_of(grain)
    w = signal.windows.hann(g, False)
    if src.ndim == 2:
        w = w[:, None]
    out = np.zeros((n + g,) + src.shape[1:])
    step = g / density
    pos = 0.0
    while pos < n:
        a = int(gen.uniform(0, max(1, len(src) - g * 1.2 - 2)))
        s = src[a:a + int(g * 1.2)]
        if pitch_cents:
            s = resample(s, 2 ** (gen.uniform(-pitch_cents, pitch_cents) / 1200))
        s = s[:g]
        if len(s) == g:
            i = int(pos)
            out[i:i + g] += s * w
        pos += step * (1 + jitter * gen.uniform(-0.3, 0.3))
    return out[g // 2:g // 2 + n] / np.sqrt(density * 0.375)


# ---- sources ----

def white(sec, gen):
    return gen.standard_normal(n_of(sec)) * 0.25


def pink(sec, gen, beta=1.0):
    n = n_of(sec)
    s = np.fft.rfft(gen.standard_normal(n))
    f = np.fft.rfftfreq(n, 1 / SR)
    s *= np.maximum(f, 15) ** (-beta / 2)
    y = np.fft.irfft(s, n)
    return y / (np.std(y) + 1e-12) * 0.25


def slow(sec, gen, rate=0.2, lo=0.0, hi=1.0, power=1.0):
    """Smooth random modulation between lo and hi, about `rate` turns a second, periodic over sec."""
    n = n_of(sec)
    k = max(2, int(sec * rate * 2))
    v = gen.uniform(0, 1, k) ** power
    v = np.concatenate([v, v[:1]])
    t = np.arange(n) / n * k
    i = t.astype(int)
    u = 0.5 - 0.5 * np.cos(np.pi * (t - i))
    return lo + (hi - lo) * (v[i] * (1 - u) + v[i + 1] * u)


def osc(freq, sec=None, phase=0.0):
    """Sine from a constant or per-sample frequency."""
    f = np.full(n_of(sec), float(freq)) if np.isscalar(freq) else np.asarray(freq, float)
    return np.sin(phase + TAU * np.cumsum(f) / SR)


def modal(partials, sec, gen=None, strike=0.0004, spread=0.0):
    """Sum of decaying modes: (Hz, amplitude, t60 seconds). `strike` softens the contact."""
    n = n_of(sec)
    t = np.arange(n) / SR
    y = np.zeros(n)
    for f, a, t60 in partials:
        if f >= SR * 0.47:
            continue
        ff = f * (1 + (gen.uniform(-spread, spread) if gen is not None and spread else 0))
        y += a * np.exp(-6.91 * t / max(t60, 1e-4)) * np.sin(TAU * ff * t)
    if strike:
        k = max(2, int(strike * SR))
        y = signal.fftconvolve(y, signal.windows.hann(k * 2 + 1) / k)[:n]
    return y


def scrape(sec, gen, speed, modes, rough=1.0, body=0.4):
    """Friction: noise whose grain rate follows `speed` (0…1 curve), exciting resonant modes."""
    n = n_of(sec)
    sp = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(speed)), speed)
    rate = 40 + 900 * sp
    ph = np.cumsum(rate) / SR
    tick = np.diff(np.floor(ph), prepend=0) > 0
    ex = np.zeros(n)
    k = np.nonzero(tick)[0]
    ex[k] = gen.uniform(0.3, 1.0, len(k)) * gen.choice([-1, 1], len(k))
    ex = ex * rough * 6 + gen.standard_normal(n) * 0.25
    ex *= sp ** 0.8
    y = ex * body * 0.3
    for f, a, q in modes:
        y = y + a * reson(ex, f, q)
    return y


def stick_slip(sec, gen, freq, tension, modes, irregular=0.12):
    """A hinge or bow: a sawtooth of slips at `freq`(t), stronger with `tension`(t), into modes."""
    n = n_of(sec)
    f = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(freq)), freq)
    ten = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(tension)), tension)
    j = 1 + irregular * np.interp(np.arange(n), np.arange(0, n + 400, 400), gen.standard_normal(len(np.arange(0, n + 400, 400))))
    ph = np.cumsum(f * np.maximum(0.2, j)) / SR
    saw = 2 * (ph % 1) - 1
    ex = np.diff(saw, prepend=saw[0]) * -1
    ex = ex * ten * (1 + 0.5 * gen.standard_normal(n) * (np.abs(ex) > 0.5))
    y = np.zeros(n)
    for fr, a, q in modes:
        y += a * reson(ex, fr, q)
    return y


def bubble(gen, f0=900.0, size=1.0, rise=0.12):
    """A single drop or bubble (Minnaert resonance with a rising pitch)."""
    f = f0 / size
    d = np.clip(0.014 + 18.0 / f, 0.01, 0.2)
    t = np.arange(n_of(d * 6)) / SR
    y = np.exp(-t / d) * np.sin(TAU * f * (t + rise * t * t / (2 * d)))
    return fade(y, 0.0006, 0.01)


def grains(sec, gen, density, make, amp=None, spread=0.9):
    """Random events: density(t) events a second (scalar or curve), make(gen) → mono signal."""
    n = n_of(sec)
    out = np.zeros((n, 2))
    d = np.full(n, float(density)) if np.isscalar(density) else np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(density)), density)
    hits = np.nonzero(gen.uniform(0, 1, n) < d / SR)[0]
    for i in hits:
        s = make(gen)
        g = 1.0 if amp is None else float(np.interp(i / n, np.linspace(0, 1, len(amp)), amp))
        s = s[:n - i]
        out[i:i + len(s)] += pan(s, gen.uniform(-spread, spread)) * g
    return out


def conv(x, h, wet_only=True):
    """Convolve a mono or stereo signal with a mono or stereo response; the result is stereo if either is."""
    xs, hs = x.ndim == 2, h.ndim == 2
    if not xs and not hs:
        return signal.fftconvolve(x, h)
    a, b = stereo(x), stereo(h)
    return np.stack([signal.fftconvolve(a[:, c], b[:, c]) for c in range(2)], 1)
