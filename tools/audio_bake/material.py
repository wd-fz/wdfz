"""Recorded material. Every clip is a CC0 recording listed in sources.json; fetch.py downloads it
from the FSD50K mirror into the cache and checks its SHA-256. Nothing here is committed as audio."""
import functools
import json
import os

import numpy as np
import soundfile as sf

import dsp
from dsp import SR
from space import CACHE

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "sources.json"), encoding="utf-8") as _f:
    SOURCES = json.load(_f)
USED = set()


@functools.lru_cache(96)
def _raw(cid):
    path = os.path.join(CACHE, "clips", f"{cid}.wav")
    x, sr = sf.read(path, dtype="float64", always_2d=True)
    if sr != SR:
        raise ValueError(f"{cid}: {sr} Hz")
    x = x.mean(1)
    return x - x.mean()


def clip(cid, a=0.0, b=None, low=None, high=None, clean=0.0, peak=None):
    """Seconds a…b of a recording. low / high: high- and low-pass corners; clean: noise reduction in dB."""
    cid = str(cid)
    if cid not in SOURCES["clips"]:
        raise KeyError(f"clip {cid} is not listed in sources.json")
    USED.add(cid)
    x = _raw(cid)
    if clean:
        x = _clean(cid, clean)
    x = x[int(a * SR):None if b is None else int(b * SR)].copy()
    if low:
        x = dsp.hp(x, low)
    if high:
        x = dsp.lp(x, high)
    if peak is not None:
        x = dsp.norm(x, peak)
    return x


@functools.lru_cache(48)
def _clean(cid, amount):
    return dsp.denoise(_raw(cid), amount)


@functools.lru_cache(64)
def voice(name):
    """Synthetic Mandarin speech made by voices.py (24 kHz), at 44.1 kHz."""
    from scipy import signal
    x, sr = sf.read(os.path.join(CACHE, "voices", f"{name}.wav"), dtype="float64")
    return signal.resample_poly(x, SR // 300, sr // 300)


def steps(cid, count=None, length=0.45, **kw):
    """Single hits cut from a recording, loudest-first order removed: they stay in time order."""
    out = dsp.split(clip(cid, clean=kw.pop("clean", 0.0)), length=length, **kw)
    return out[:count] if count else out


def pick(items, take):
    return items[take % len(items)].copy()


def level(x, target=0.1):
    """Same loudness for slices of different recordings."""
    return x * (dsp.db(-20) / dsp.db(dsp.loudest(x))) if len(x) else x


def stack(*parts):
    n = max(len(p) for p in parts)
    return sum(np.concatenate([p, np.zeros((n - len(p),) + p.shape[1:])]) for p in parts)
