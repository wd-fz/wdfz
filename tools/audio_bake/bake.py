#!/usr/bin/env python3
"""Bake every sound of the game into assets/audio.

    python tools/audio_bake/fetch.py          # once: CC0 recordings and the head responses
    python tools/audio_bake/bake.py [--only id-prefix …] [--jobs 4] [--out assets/audio]

A recipe returns samples; this file levels them (K-weighted loudest 100 ms against the category
target), encodes Ogg Vorbis and writes index.json. The result is deterministic for a source set.
"""
import argparse
import concurrent.futures as cf
import glob
import importlib
import json
import os
import struct
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dsp  # noqa: E402
import registry  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
MODULES = ["beds", "steps", "foley", "world", "threat", "event", "anomaly", "death", "scene", "road", "ending", "ui"]
PEAK_DB = -1.0
# Encoder quality: a whole scene is mostly room, and a tail is nothing else.
STEREO_Q = -2.5
TAIL_Q = 0.5
# Two sides coded apart cost more. This much lower, the bank stays its size and still errs less in every band.
APART_Q = -1.25
TAIL_FLOOR_DB = -46
# The engine fades a voice in space in over its first 512 samples. An attack in there loses up to
# 17 dB, so nothing loud may begin earlier than this.
LEAD_SEC = 0.0125
# Such a voice also starts with the next physics frame; the room must not answer before it speaks.
TAIL_LATE_SEC = 0.008


def load():
    for m in MODULES:
        if os.path.exists(os.path.join(HERE, "recipes", m + ".py")):
            importlib.import_module("recipes." + m)


def encode(x, path, q):
    data = np.clip(x, -1, 1).astype("<f4").tobytes()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if x.ndim == 1:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(dsp.SR), "-ac", "1", "-i", "-",
                        "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a", "+bitexact", "-c:a", "libvorbis",
                        "-q:a", str(q), path], input=data, check=True)
        return
    # At these rates Vorbis folds the two sides above 1 kHz into one: rain that was 0.1 alike in both ears
    # came out 0.7 alike. ffmpeg cannot switch that off, oggenc can.
    head = b"RIFF" + struct.pack("<I", 36 + len(data)) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 3, 2, dsp.SR, dsp.SR * 8, 8, 32)
    subprocess.run(["oggenc", "-Q", "-s", "1", "-q", str(max(-1, q + APART_Q)), "--advanced-encode-option", "disable_coupling",
                    "-o", path, "-"], input=head + b"data" + struct.pack("<I", len(data)) + data, check=True, capture_output=True)


def finish(x, tail=0.012):
    x = dsp.dc(np.asarray(x, float))
    x = dsp.fade(x, 0.0008, tail)
    return x


def late(x, sec):
    return np.concatenate([np.zeros((round(sec * dsp.SR),) + x.shape[1:]), x])


def lead(x):
    """How much silence this take needs before it."""
    first = np.argmax(np.abs(x) > np.abs(x).max() * dsp.db(-26)) / dsp.SR
    return max(0.0, LEAD_SEC - first)


def one(job):
    """Render one take. Returns (id, take, entry)."""
    kind, key, take, out = job
    load()
    if kind == "bed":
        r = registry.BEDS[key]
        x = r["fn"](dsp.rng("bed", key))
        x = x - x.mean(0)
        g = dsp.norm(x, -1.5)
        encode(g, f"{out}/beds/{key}.ogg", r["q"])
        # `db` brings the loop to 0 dB K-weighted mean, so the gains in audio_fx.gd are levels.
        return key, 0, {"db": round(-dsp.loud_mean(g), 2), "len": round(len(x) / dsp.SR, 4)}
    r = registry.SFX[key]
    x = r["fn"](dsp.rng(key, take), take)
    own = None
    if isinstance(x, tuple):                 # (what comes from the source, what the building adds)
        x, own = x
    x = finish(x, r["fade"])
    target = registry.CATS[r["cat"]]["target"] + r["level"]
    heard = x
    if own is not None and x.ndim == 1:      # far away it is mostly the building that is heard
        heard = np.zeros((max(len(x), len(own)), 2))
        heard[:len(x)] += x[:, None]
        heard[:len(own)] += own
    loud = dsp.loudest(heard)
    # Interface sounds and whole scenes always play flat.
    before = lead(x) if x.ndim == 1 and r["cat"] != "ui" else 0.0
    dry, x = x, late(x, before)
    g = dsp.norm(x, PEAK_DB)
    k = dsp.to_db(np.abs(g).max() / max(1e-12, np.abs(x).max()))
    name = f"{key}.{take}.ogg"
    encode(g, f"{out}/sfx/{name}", r["q"] + (STEREO_Q if x.ndim == 2 else 0))
    entry = {"file": name, "db": round(target - loud - k, 2)}
    entry["_"] = {"len": round(len(x) / dsp.SR, 3), "stereo": x.ndim == 2}
    tails = {}
    if own is not None:
        tails["own"] = own
    elif take < r["tail_takes"]:
        import space
        tails = {room: space.tail(dsp.mono(dry), room) for room in r["tails"]}
    if tails:
        entry["tails"] = {}
    for room, w in tails.items():
        w = dsp.hp(w, 60)
        on = np.nonzero(np.abs(w).max(1) > np.abs(w).max() * dsp.db(TAIL_FLOOR_DB))[0]
        # The lead-in stays: it is the distance.
        w = late(dsp.fade(w[:on[-1] + 1], 0.0, 0.3), before + (TAIL_LATE_SEC if x.ndim == 1 else 0.0))
        gw = dsp.norm(w, PEAK_DB)
        kw = dsp.to_db(np.abs(gw).max() / max(1e-12, np.abs(w).max()))
        tn = f"{key}.{room}{take}.ogg"
        encode(gw, f"{out}/sfx/{tn}", TAIL_Q)
        # Same reference as the dry take: played together they are one source in one place.
        entry["tails"][room] = {"file": tn, "db": round(target - loud - kw, 2)}
    return key, take, entry


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--only", nargs="*", default=[])
    p.add_argument("--jobs", type=int, default=os.cpu_count())
    p.add_argument("--out", default=os.path.join(ROOT, "assets", "audio"))
    p.add_argument("--prune", action="store_true", help="delete audio files the index no longer names")
    a = p.parse_args()
    load()
    want = lambda k: not a.only or any(k == o or k.startswith(o) for o in a.only)
    jobs = [("bed", k, 0, a.out) for k in registry.BEDS if want(k)]
    jobs += [("sfx", k, t, a.out) for k, r in registry.SFX.items() if want(k) for t in range(r["takes"])]
    path = f"{a.out}/index.json"
    index = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    if index.get("rate") != dsp.SR or index.get("engine") != 3:
        index = {"rate": dsp.SR, "engine": 3, "cats": {}, "sfx": {}, "beds": {}, "bell_tails": []}
    done = {}
    with cf.ProcessPoolExecutor(a.jobs) as ex:
        for kind, (key, take, entry) in zip([j[0] for j in jobs], ex.map(one, jobs, chunksize=1)):
            if kind == "bed":
                index["beds"][key] = entry
            else:
                done.setdefault(key, {})[take] = entry
    index["cats"] = registry.CATS
    for key, takes in done.items():
        r = registry.SFX[key]
        files = [takes[t] for t in sorted(takes)]
        meta = [f.pop("_") for f in files]
        index["sfx"][key] = {"cat": r["cat"], "len": max(m["len"] for m in meta), "stereo": meta[0]["stereo"],
                             "vary": {"p": r["vary"][0], "g": r["vary"][1]}, "wet": r["wet"], "files": files}
    bells = [f for f in (index["sfx"].get("event.bellEnd", {}).get("files", []))]
    if hasattr(registry, "BELL_TAILS") and any(want("event.bellEnd") for _ in (0,)) and bells:
        # Coded like the usual bell, so the seven notes they share decode to the same samples.
        index["bell_tails"] = registry.BELL_TAILS(a.out, lambda x, to, q: encode(x, to, q + STEREO_Q), finish)
    order = {k: i for i, k in enumerate(list(registry.SFX))}
    index["sfx"] = {k: index["sfx"][k] for k in sorted((k for k in index["sfx"] if k in registry.SFX), key=order.get)}
    for k, d in index["sfx"].items():            # how loud it was levelled to be, before the output gain
        d["lu"] = registry.CATS[d["cat"]]["target"] + registry.SFX[k]["level"]
    index["beds"] = {k: index["beds"][k] for k in registry.BEDS if k in index["beds"]}
    os.makedirs(a.out, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")
    if a.prune:
        keep = {f["file"] for d in index["sfx"].values() for f in d["files"]}
        keep |= {t["file"] for d in index["sfx"].values() for f in d["files"] for t in f.get("tails", {}).values()}
        keep |= {f["file"] for b in index["bell_tails"] for f in b["files"]}
        for f in glob.glob(f"{a.out}/sfx/*.ogg*"):
            if os.path.basename(f).replace(".import", "") not in keep:
                os.remove(f)
        for f in glob.glob(f"{a.out}/beds/*.ogg*"):
            if os.path.basename(f).split(".")[0] not in index["beds"]:
                os.remove(f)
    size = sum(os.path.getsize(f) for f in glob.glob(f"{a.out}/*/*.ogg"))
    print(f"{len(jobs)} takes baked; {len(index['sfx'])} sounds, {len(index['beds'])} beds, {size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
