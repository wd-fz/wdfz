#!/usr/bin/env python3
"""Download the source material named in sources.json into the cache and check it.

    WDFZ_AUDIO_CACHE=~/.cache/wdfz-audio python tools/audio_bake/fetch.py [--verify]
"""
import concurrent.futures as cf
import hashlib
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.environ.get("WDFZ_AUDIO_CACHE", os.path.expanduser("~/.cache/wdfz-audio"))


def digest(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def get(url, path, sha):
    if os.path.exists(path) and digest(path) == sha:
        return "cached"
    os.makedirs(os.path.dirname(path), exist_ok=True)
    part = f"{path}.{os.getpid()}.part"
    for _ in range(4):
        if subprocess.run(["curl", "-sfL", "--max-time", "180", "-o", part, url]).returncode == 0:
            if digest(part) != sha:
                os.remove(part)
                return "checksum mismatch"
            os.replace(part, path)
            return "downloaded"
    return "failed"


def main():
    with open(os.path.join(HERE, "sources.json"), encoding="utf-8") as f:
        src = json.load(f)
    jobs = [(src["clip_url"].format(split=c["split"], id=i), os.path.join(CACHE, "clips", f"{i}.wav"), c["sha256"], i)
            for i, c in src["clips"].items()]
    jobs += [(h["url"], os.path.join(CACHE, h["file"]), h["sha256"], h["file"]) for h in src["head"]]
    bad = 0
    with cf.ThreadPoolExecutor(8) as ex:
        for (_, _, _, name), state in zip(jobs, ex.map(lambda j: get(*j[:3]), jobs)):
            if state not in ("cached", "downloaded"):
                bad += 1
                print(name, state)
    print(f"{len(jobs) - bad} of {len(jobs)} sources ready in {CACHE}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
