"""Compare unedited native Godot frames, including all RGB mismatches.

A mask estimated solely from the before frame and the original is shared by
both runs. Missing foreground in the after frame cannot disappear from the
comparison. Full-frame RGB counts are kept separately from those estimates.
"""

import argparse
import csv
from pathlib import Path

import cv2
import numpy as np
from entities.cells import cells
from mismatch_marks import reference_mask, windows
from PIL import Image


def views():
    for sheet, key, rect, file in windows():
        yield sheet, key, rect, file, True
    for sheet, role, kind, rect in cells():
        if sheet not in ("X08", "X09"):
            continue
        if sheet == "X09" and role == "class_boy":
            kind = "upper" if rect[1] == 0 else "lower"
        key = f"{role}-{kind}"
        yield sheet, key, rect, f"X/shots/{key}.png", False
    for i, (nx, ny) in enumerate(
        ((2, 2), (3, 1), (2, 2), (3, 2), (3, 2), (3, 2), (2, 2), (2, 2)), 1
    ):
        sheet = f"V{i:02}"
        w, h = 1536 // nx, 1024 // ny
        for j in range(nx * ny):
            key = sheet + chr(97 + j)
            x, y = j % nx * w, j // nx * h
            yield sheet, key, (x, y, x + w, y + h), f"V/{key}.png", False


def foreground(sheet, image):
    # Fixed clear colours from the three studios. Edge median confuses hair
    # and background in the close-ups where all four corners are occupied.
    bg = (40, 43, 48) if sheet.startswith("X") else (57, 62, 67) if sheet == "R06" else (43, 43, 46)
    backdrop = (np.abs(image - bg).max(2) <= 3).astype(np.uint8)
    _, regions = cv2.connectedComponents(backdrop, connectivity=4)
    edge = np.concatenate((regions[0], regions[-1], regions[:, 0], regions[:, -1]))
    return ~np.isin(regions, np.setdiff1d(edge, [0]))


def record(sheet, key, original, baseline, current, measure):
    if original.size != baseline.size or original.size != current.size:
        raise ValueError(f"{key}: wrong capture dimensions, resizing is not allowed")
    ref = np.asarray(original, dtype=np.int16)
    a, b = (np.asarray(im, dtype=np.int16) for im in (baseline, current))
    row = {"sheet": sheet, "view": key, "pixels": ref.shape[0] * ref.shape[1]}
    if measure:
        cv2.setRNGSeed(17)
        seed = foreground(sheet, a).astype(np.uint8)
        mask = reference_mask(original, seed).astype(bool)
        if not mask.any():
            raise ValueError(f"{key}: empty reference mask")
        row["subject_pixels"] = int(mask.sum())
    for prefix, frame in (("before", a), ("after", b)):
        diff = np.abs(frame - ref)
        mismatch = diff.max(2) > 0
        # Count all pixels where *any* channel changed, without tolerance.
        row[prefix + "_different"] = int(mismatch.sum())
        row[prefix + "_mae"] = round(float(diff.mean()), 5)
        if measure:
            fg = foreground(sheet, frame)
            row[prefix + "_subject_mae"] = round(float(diff[mask].mean()), 5)
            row[prefix + "_subject_different"] = int(mismatch[mask].sum())
            row[prefix + "_iou"] = round(float((mask & fg).sum() / (mask | fg).sum()), 6)
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("originals", "before", "after", "output"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    cv2.setNumThreads(1)
    originals = {p.name.split("-")[0]: p for p in args.originals.glob("*/*.png")}
    rows = []
    for sheet, key, rect, file, measure in views():
        with (
            Image.open(originals[sheet]) as ref,
            Image.open(args.before / file) as a,
            Image.open(args.after / file) as b,
        ):
            row = record(
                sheet,
                key,
                ref.crop(rect).convert("RGB"),
                a.convert("RGB"),
                b.convert("RGB"),
                measure,
            )
            rows.append(row)
    args.output.parent.mkdir(exist_ok=True, parents=True)
    with args.output.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(len(rows), "pairs,", sum(r["after_different"] == 0 for r in rows), "identical frames")


if __name__ == "__main__":
    main()
