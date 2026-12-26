#!/usr/bin/env python3
"""Pair Master captures from sound_capture.gd at their original levels. Requires NumPy and ffmpeg."""
import argparse
import json
from pathlib import Path
import subprocess

import numpy as np


# Seconds from the same event schedule in both revisions.
WINDOWS = {
    "drive": [(0.5, 1.9), (2, 4), (4, 5.5), (6, 7), (7.5, 8.5), (9, 10)],
    "rain": [(1.5, 2.8), (3.2, 4.2), (5.2, 5.7)],
    "crash": [(0.9, 2), (2.6, 3.7), (4.75, 5.1)],
    "short": [(0.6, 1.05), (1.05, 1.5)],
}


def take(folder, name):
    info = json.loads((folder / f"{name}.json").read_text(encoding="utf-8"))
    pcm = np.fromfile(folder / f"{name}.f32le", dtype="<f4").reshape(-1, 2)
    if len(pcm) != info["frames"] or not info["cues"] or not np.isfinite(pcm).all():
        raise ValueError(f"Incomplete capture: {folder / name}")
    peak = float(np.abs(pcm).max())
    if not 0 < peak < 1:
        raise ValueError(f"Silent or clipped capture: {folder / name}")
    info["peak_dbfs"] = round(float(20 * np.log10(peak)), 2)
    levels = []
    for start, end in WINDOWS[name]:
        block = pcm[round(start * info["rate"]):round(end * info["rate"])]
        power = np.mean(block.astype(float) ** 2)
        levels.append(round(float(10 * np.log10(power)), 2) if power else None)
    info["rms_dbfs"] = levels
    return pcm, info


def compare(before, after, output):
    output.mkdir(parents=True, exist_ok=True)
    report = {}
    for name, windows in WINDOWS.items():
        old, a = take(before, name)
        new, b = take(after, name)
        if any(a[key] != b[key] for key in ("frames", "rate", "hz")):
            raise ValueError(f"Incompatible capture clocks: {name}")
        rate = a["rate"]
        joined = np.concatenate([old, np.zeros((rate, 2), dtype=np.float32), new])
        samples = np.rint(joined * 32768).clip(-32768, 32767).astype("<i2").tobytes()
        path = output / f"{name}.flac"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", str(rate),
                        "-ac", "2", "-i", "-", "-c:a", "flac", "-compression_level", "8",
                        "-bitexact", str(path)], input=samples, check=True)
        decoded = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(path), "-f", "s16le", "-"])
        if decoded != samples:
            raise ValueError(f"FLAC round trip failed: {name}")
        report[name] = {"windows_s": windows, "before": a, "after": b}
        print(name, a["rms_dbfs"], "->", b["rms_dbfs"])
    (output / "measurements.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("before", "after", "output"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    compare(args.before, args.after, args.output)
