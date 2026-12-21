"""Check the downloadable comparison plates against their full RGB report.

This verifies the published record without the external source directory. It
doesn't replace recording both versions against the approved originals, or
change any failed fidelity verdicts. JPEG turntables are deliberately excluded.
"""

import argparse
import csv
from functools import lru_cache
from hashlib import sha256
from pathlib import Path

import numpy as np
from PIL import Image
from review_turnarounds import measure, windows


@lru_cache(maxsize=2)
def board(path):
    with Image.open(path) as im:
        if im.format != "WEBP" or im.mode != "RGB":
            raise ValueError(f"Expected an RGB WebP: {path}")
        return np.asarray(im)


def panels(folder):
    """Yield the three pixel arrays associated with each original window."""
    mesh_index = 0
    for sheet, key, (x, y, right, bottom), rel in windows():
        width, height = right - x, bottom - y
        plate = board(folder / (sheet + ".webp"))
        if plate.shape != (3072, 1536, 3):
            raise ValueError(f"Invalid plate for {sheet}")
        layers = plate.reshape(3, 1024, 1536, 3)[:, y:bottom, x:right]
        if key.startswith("mesh-"):
            # Object crops use the same original window as the material.
            page, row = divmod(mesh_index, 9)
            if row == 0:
                strip = board(folder / f"mesh-{page + 1}.webp")
                top = 0
            layers = np.stack(np.split(strip[top : top + height], 3, axis=1))
            top += height
            mesh_index += 1
            if row == 8 and top != len(strip):
                raise ValueError(f"Unaccounted rows in mesh-{page + 1}")
            if not np.array_equal(layers[0], plate[y:bottom, x:right]):
                raise ValueError(f"Source mismatch on {key}")
        if layers.shape != (3, height, width, 3):
            raise ValueError(f"Wrong dimensions for {rel}")
        yield (sheet, key, rel, x, y, right, bottom), layers
    if mesh_index != 27:
        raise ValueError("Incomplete object plates")


def check(folder):
    with (folder / "all-rgb.csv").open(encoding="utf-8", newline="") as stream:
        report = csv.DictReader(stream)
        count, passed = 0, 0
        for (meta, layers), row in zip(panels(folder), report, strict=True):
            source, old, current = layers
            expected = dict(
                zip(("sheet", "view", "file", "x", "y", "x1", "y1"), meta, strict=True)
            )
            expected["pixels"] = source.shape[0] * source.shape[1]
            expected["reference_sha256"] = sha256(source.tobytes()).hexdigest()
            for stage, photo in (("before", old), ("after", current)):
                for name, value in measure(source, photo).items():
                    expected[f"{stage}_{name}"] = value
            if {k: str(v) for k, v in expected.items()} != row:
                raise ValueError(f"Comparison or hash mismatch for {meta[2]}")
            count += 1
            passed += int(expected["after_passed"])
    print(
        f"{count} report entries reproduced from plates; fidelity passes {passed}/{count}"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    check(parser.parse_args().folder)
