"""Assemble complete model sweeps and actual material views as supplemental records.

Pass the inventory folders from inspect_imports.gd, then the two vehicle
folders. Do not feed JPEG views into the strict 285-window comparison.
"""

import argparse
from pathlib import Path

import jpeglib
import numpy as np
from review_panels import lossless
from review_turnarounds import png, write_report

ANGLES = (
    "0",
    "15",
    "30",
    "45",
    "60",
    "75",
    "90",
    "135",
    "180",
    "225",
    "270",
    "315",
    "light",
    "wheel",
    "tail",
)
CUTS = ("cut", "cut-side")


def stack(paths, destination):
    # The Godot sweeps are 24 x 160px, each row aligned to JPEG iMCUs.
    # Retain the quantisation tables and encoded DCT coefficients. A second
    # decode / quality pass would blur the thin parts under review.
    parts = [jpeglib.read_dct(str(p)) for p in paths]
    first = parts[0]
    for item in parts:
        assert (item.width, item.height) == (3840, 160)
        assert np.array_equal(first.qt, item.qt)
        assert np.array_equal(first.samp_factor, item.samp_factor)
    planes = [np.concatenate([getattr(p, k) for p in parts]) for k in ("Y", "Cb", "Cr")]
    panel = jpeglib.from_dct(*planes, qt=first.qt)
    panel.write_dct(str(destination))
    checked = jpeglib.read_dct(str(destination))
    assert np.array_equal(first.qt, checked.qt)
    for name, data in zip(("Y", "Cb", "Cr"), planes, strict=True):
        assert np.array_equal(getattr(checked, name), data)
    print(destination.name, len(parts), "rows", flush=True)


def group(key):
    for prefix in ("detail-", "base-architecture-", "base-fx-", "base-q"):
        if key.startswith(prefix):
            return (
                prefix + key[len(prefix) :].split("-")[0]
                if "architecture" in prefix
                else prefix
            )
    for library in ("garage_vehicle", "school_objects", "school_fixtures"):
        if library in key:
            return key.split(library)[0] + library
    return "individual"


def sheets(prefix, roots, out, expected):
    keys = sorted(p.stem for p in roots[0].glob("*.jpg"))
    assert len(keys) == expected
    for root in roots[1:]:
        assert keys == sorted(p.stem for p in root.glob("*.jpg"))
    by_family = {}
    rows = []
    for key in keys:
        by_family.setdefault(group(key), []).append(key)
    size = 18 // len(roots)
    index = 1
    for members in by_family.values():
        for start in range(0, len(members), size):
            group_keys = members[start : start + size]
            page = f"{prefix}-{index:02d}.jpg"
            index += 1
            names = []
            for key in group_keys:
                rows.append(
                    {
                        "key": key,
                        "file": page,
                        "row": 1 + len(names),
                        "rows": len(roots),
                        "angles": 24,
                    }
                )
                names.extend(folder / (key + ".jpg") for folder in roots)
            stack(names, out / page)
    write_report(rows, out / (prefix + ".csv"))


def photo(folder, level, angle):
    pixels = png(folder / f"car-{level}-{angle}.png")
    assert pixels.shape == (486, 864, 3) and pixels.std() > 1
    return pixels


def motors(old, new, out):
    cut = []
    for level in range(5):
        rows = []
        for start in range(0, len(ANGLES), 3):
            for folder in (old, new):
                rows.append(
                    np.hstack(
                        [photo(folder, level, k) for k in ANGLES[start : start + 3]]
                    )
                )
        lossless(out / f"car-{level}.webp", rows)
        cut.append(np.hstack([photo(new, level, k) for k in CUTS]))
    lossless(out / "cinematic.webp", cut)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("before", "after", "rooms", "before_cars", "after_cars", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    out = args.output
    out.mkdir(parents=True, exist_ok=True)
    sheets("turn", [args.before, args.after], out, 238)
    sheets("room", [args.rooms], out, 85)
    motors(args.before_cars, args.after_cars, out)


if __name__ == "__main__":
    main()
