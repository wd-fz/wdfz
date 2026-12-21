"""Assemble lossless, native-size review records from the captured RGB arrays.

These arrays are only for display. review_turnarounds.py always scores the
individual Godot PNGs, including background and out-of-silhouette pixels.
"""

import argparse
import subprocess
from collections import defaultdict
from pathlib import Path

import numpy as np
from fidelity.turn import ANGLES, CENTRE
from PIL import Image
from review_turnarounds import png, references, windows


def lossless(out, rows):
    pixels = np.vstack(rows)
    h, w, channels = pixels.shape
    if channels != 3 or pixels.dtype != np.uint8:
        raise ValueError("Native RGB frames required")
    out.parent.mkdir(exist_ok=True, parents=True)
    data = f"P6\n{w} {h}\n255\n".encode("ascii") + pixels.tobytes()
    subprocess.run(
        ["cwebp", "-quiet", "-z", "4", "-exact", "-o", str(out), "--", "-"],
        input=data,
        check=True,
    )
    with Image.open(out) as result:
        if not np.array_equal(np.asarray(result.convert("RGB")), pixels):
            raise ValueError("Review record is not lossless: " + str(out))
    print(out.name, w, h, out.stat().st_size)


def comparison(original, before, after, cells, out):
    source = png(original)
    samples = [np.full_like(source, [17, 18, 22]) for _ in range(2)]
    coverage = np.zeros(source.shape[:2], bool)
    for rect, rel in cells:
        x, y, r, b = rect
        patch = np.s_[y:b, x:r]
        if coverage[patch].any():
            raise ValueError(f"Overlapping review windows: {rel}")
        coverage[patch] = True
        for board, folder in zip(samples, (before, after), strict=True):
            frame = png(folder / rel)
            if frame.shape != board[patch].shape or frame.std() < 1.0:
                raise ValueError(f"Missing, empty or resized frame: {rel}")
            board[patch] = frame
    # Only the top row contains the reference. Uncovered gutters on
    # the two captured rows stay blank, even on the X09 scale sheet.
    lossless(out, [source, *samples])


def rotation(before, after, role, out, *, figure=False):
    groups = []
    for angles in ANGLES:
        for root in (before, after):
            shots = [
                png(root / "turn-X" / "shots" / f"{role}-{a}.png")
                if figure
                else png(root / "spin" / role / (str(a) + ".png"))
                for a in angles
            ]
            if any(s.shape != (480, 480, 3) or s.std() < 1 for s in shots):
                raise ValueError("Incomplete turn: " + role)
            if len({s.tobytes() for s in shots}) != len(angles):
                raise ValueError("Duplicate angle: " + role)
            groups.append(np.hstack(shots))
    lossless(out, groups)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("references", "before", "after", "output"):
        parser.add_argument(arg, type=Path)
    parser.add_argument(
        "--groups",
        nargs="+",
        choices=("R", "X", "V", "AQ"),
        default=("R", "X", "V", "AQ"),
    )
    parser.add_argument("--turn", action="store_true")
    args = parser.parse_args()
    originals = references(args.references)
    sets = defaultdict(list)
    models = []
    for sheet, key, rect, path in windows():
        if key.startswith("mesh-"):
            # A material swatch and a finished object can point at the
            # same source rectangle. They require separate review rows.
            models.append((sheet, rect, path))
        elif path.split("/")[0] in args.groups:
            sets[sheet].append((rect, path))
    for sheet, cells in sets.items():
        comparison(
            originals[sheet],
            args.before,
            args.after,
            cells,
            args.output / (sheet + ".webp"),
        )
    if "AQ" in args.groups:
        if len(models) != 27:
            raise ValueError("Incomplete object library")
        for start in range(0, len(models), 9):
            rows = []
            for sheet, (x, y, r, b), path in models[start : start + 9]:
                reference = png(originals[sheet])[y:b, x:r]
                duo = [png(root / path) for root in (args.before, args.after)]
                if any(s.shape != reference.shape or s.std() < 1 for s in duo):
                    raise ValueError("Bad object view " + path)
                rows.append(np.hstack([reference, *duo]))
            lossless(args.output / f"mesh-{start // 9 + 1}.webp", rows)
    if args.turn and "X" in args.groups:
        from refine_night import ROLES

        for role in ROLES:
            rotation(
                args.before,
                args.after,
                role,
                args.output / ("turn-X-" + role + ".webp"),
                figure=True,
            )
    if args.turn and "R" in args.groups:
        for role in CENTRE:
            rotation(
                args.before, args.after, role, args.output / ("turn-" + role + ".webp")
            )


if __name__ == "__main__":
    main()
