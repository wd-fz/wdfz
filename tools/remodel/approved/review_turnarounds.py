"""Strict per-window check of two native Godot captures against the approved PNGs.

A pixel fails when *any* channel differs, including in the background. A
window passes only if 200*failures < pixels, calculated without rounding. This
tool never overwrites the older, zero-difference pixel_review.py verdict.
Supplementary rotations, scene-specific props and action tests without a
corresponding native frame still need their own review.
"""

import argparse
import csv
from functools import lru_cache
from hashlib import sha256
from pathlib import Path

import numpy as np
from PIL import Image

from compare_match import views
from pixel_review import groups, references


def windows():
    # Use separate X09 row shots. The old location for both was
    # class_boy-base.png, which is not one of the two row cameras.
    shots = [(name, key, rect, rel) for name, key, rect, rel, _ in views()]
    shots.extend(v for v in groups() if v[3].startswith("AQ/"))
    if (
        len(shots) != 285
        or len({(s, k) for s, k, _, _ in shots}) != 285
        or len({rel for _, _, _, rel in shots}) != 285
        or len({s for s, _, _, _ in shots}) != 40
    ):
        raise ValueError("Incomplete or duplicate captures")
    return shots


def below_half_percent(errors, pixels):
    if not (pixels > 0 and 0 <= errors <= pixels):
        raise ValueError("Invalid pixel count")
    return 200 * int(errors) < int(pixels)


@lru_cache(maxsize=3)
def png(path):
    with Image.open(path) as image:
        if image.format != "PNG":
            raise ValueError(f"Use original PNGs: {path}")
        return np.asarray(image.convert("RGB"))


def measure(ref, actual):
    if ref.shape != actual.shape or ref.ndim != 3 or ref.shape[2] != 3:
        raise ValueError("No resizing or channel substitution allowed")
    diff = np.abs(ref.astype(np.int16) - actual)
    total = int(diff.shape[0] * diff.shape[1])
    # No masking, channel tolerance, filter, colour conversion or alignment.
    different = int(np.count_nonzero(np.any(diff, axis=2)))
    return {
        "different": different,
        "percent": f"{100 * different / total:.7f}",
        "absolute_rgb": int(diff.sum()),
        "max_channel": int(diff.max()),
        "red": int(np.count_nonzero(diff[:, :, 0])),
        "green": int(np.count_nonzero(diff[:, :, 1])),
        "blue": int(np.count_nonzero(diff[:, :, 2])),
        "passed": below_half_percent(different, total),
        "rgb_sha256": sha256(actual.tobytes()).hexdigest(),
    }


def run(originals, before, after):
    sources = references(originals)
    shots = windows()
    if set(sources) != {s for s, _, _, _ in shots}:
        raise ValueError("Verify all 40 original sheets")
    return compare(sources, before, after, shots)


def compare(sources, before, after, shots):
    """Measure the specified records. Only run() verifies the complete set."""
    rows = []
    for sheet, key, rect, rel in shots:
        raw = png(sources[sheet])
        x, y, x1, y1 = rect
        if not (0 <= x < x1 <= raw.shape[1] and 0 <= y < y1 <= raw.shape[0]):
            raise ValueError(f"{sheet}/{key}: invalid reference cell")
        ref = raw[y:y1, x:x1]
        row = {
            "sheet": sheet,
            "view": key,
            "file": rel,
            "x": x,
            "y": y,
            "x1": x1,
            "y1": y1,
            "pixels": (x1 - x) * (y1 - y),
            "reference_sha256": sha256(ref.tobytes()).hexdigest(),
        }
        for prefix, root in (("before", before), ("after", after)):
            shot = png(root / rel)
            if shot.shape != ref.shape or shot.std() < 1:
                raise ValueError(f"{root / rel}: wrong resolution or empty capture")
            row.update((prefix + "_" + k, v) for k, v in measure(ref, shot).items())
        rows.append(row)
    return rows


def write_report(rows, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def summary(rows):
    n = sum(row["pixels"] for row in rows)
    count = sum(row["after_passed"] for row in rows)
    worst = max(rows, key=lambda r: r["after_different"] / r["pixels"])
    print(
        f"{count}/{len(rows)} below 0.5%, {n} pixels. "
        f"Total RGB mismatches {sum(r['before_different'] for r in rows)} -> "
        f"{sum(r['after_different'] for r in rows)}. "
        f"Largest fraction: {worst['file']} {worst['after_percent']}%"
    )
    return count == len(rows)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for d in ("references", "before", "after", "report"):
        p.add_argument(d, type=Path)
    a = p.parse_args()
    rows = run(a.references, a.before, a.after)
    write_report(rows, a.report)
    for prefix in ("R/", "X/", "V/", "AQ/"):
        print(prefix, end=" ")
        summary([r for r in rows if r["file"].startswith(prefix)])
    if not summary(rows):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
