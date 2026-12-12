"""Compare Godot's native, unretouched PNGs to every approved reference window.

Exact means the same dimensions and the same red, green and blue bytes at every
coordinate. No JPEG, resize, colour correction, registration search or mask.
The background, lighting, pose and any missing scene dressing all count.
"""
import argparse
import csv
from functools import lru_cache
from hashlib import sha256
from pathlib import Path

import numpy as np
from PIL import Image

from entities.cells import cells as entity_cells

PEOPLE = {
    "R01": [(1, 382), (386, 663), (667, 1038), (1041, 1535)],
    "R02": [(0, 352), (355, 665), (667, 1010), (1013, 1535)],
    "R03": [(0, 380), (386, 667), (673, 1032), (1039, 1535)],
    "R04": [(1, 363), (367, 654), (659, 1003), (1007, 1535)],
    "R06": [(1, 376), (379, 645), (648, 1013), (1016, 1535)],
}
ANGLES = ("front", "side", "back", "close")
V_LAYOUT = [(2, 2), (3, 1), (2, 2), (3, 2), (3, 2), (3, 2), (2, 2), (2, 2)]
LIBRARY = {
    "01": [f"K{i:02d}" for i in range(1, 10)],
    "02": "J01 J02 J03 J07 J08 J09 L06 P06 P07".split(),
    "03": "N01 N02 N03 N04 N05 N09 L07 M05 O06".split(),
}


@lru_cache(maxsize=3)
def rgb(path):
    with Image.open(path) as image:
        return image.convert("RGB")


def groups():
    people = dict(R01="lin", R02="shen", R03="qiao", R04="xu", R06="teacher")
    for name, role in people.items():
        for angle, (a, b) in zip(ANGLES, PEOPLE[name], strict=True):
            yield name, angle, (a, 0, b+1, 1024), f"R/{role}/{angle}.png"
    for j, role in enumerate(("class_boy", "class_girl")):
        for i, angle in enumerate(ANGLES):
            yield "R05", role+"-"+angle, (i*384, j*512, (i+1)*384, (j+1)*512), f"R/{role}/{angle}.png"

    for name, role, angle, rect in entity_cells():
        tag = f"{role}-{angle}"
        yield name, tag+"-"+str(rect[1]), rect, f"X/shots/{tag}.png"

    for i, (cols, rows) in enumerate(V_LAYOUT, 1):
        name = f"V{i:02}"
        for j in range(cols*rows):
            y, x = divmod(j, cols)
            key = chr(97+j)
            w, h = 1536//cols, 1024//rows
            yield name, key, (x*w, y*h, (x+1)*w, (y+1)*h), f"V/{name}{key}.png"

    tables = {c: [f"{c}{i:02}" for i in range(1, 10)] for c in "ABCDEFGHIJKLMNOPQ"}
    for name, codes in (tables | LIBRARY).items():
        for code in codes:
            y, x = divmod(int(code[1:])-1, 3)
            rect = x*512, round(y*1024/3), (x+1)*512, round((y+1)*1024/3)
            tag = ("mesh-" if name in LIBRARY else "") + code
            yield code[0], tag, rect, f"AQ/{tag}.png"


def compare(a, b):
    if a.size != b.size:
        raise ValueError(f"Native resolution required: {a.size} versus {b.size}")
    src, dst = (np.asarray(im, dtype=np.int16) for im in (a, b))
    if dst.std() < 1 or src.std() < 1:
        raise ValueError("Empty comparison frame")
    diff = np.abs(src-dst)
    hashes = [sha256(im.tobytes()).hexdigest() for im in (a, b)]
    return (a.width*a.height, int((diff.max(axis=2) != 0).sum()),
            round(float(diff.mean()), 3), int(diff.max()), *hashes)


def channel_errors(a, b):
    """For diagnostics only. A nonzero delta in ANY channel still fails."""
    diff = np.abs(np.asarray(a,dtype=np.int16)-np.asarray(b,dtype=np.int16))
    return (*np.count_nonzero(diff,axis=(0,1)).tolist(),
            *diff.max(axis=(0,1)).tolist(),int(diff.sum()))


def references(root):
    files = {}
    for row in (root/"原图校验.sha256").read_text(encoding="utf-8-sig").splitlines():
        digest, file = row.split(maxsplit=1)
        if file.split("/")[0] not in ("people", "entities", "hands", "materials"):
            continue
        path = root/file
        if sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(file)
        files[path.name.split("-")[0]] = path
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("references", type=Path)
    parser.add_argument("frames", type=Path)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--row-check",action="store_true",
                        help="Supplemental X09 row framing only. Always run the full comparison too.")
    args = parser.parse_args()
    files = references(args.references)
    records = []
    panels = list(groups())
    if args.row_check:
        panels = [("X09",row,(230,y,570,y+512),f"X/shots/class_boy-{row}.png")
                  for y,row in ((0,"upper"),(512,"lower"))]
    for name, view, rect, shot in panels:
        original = rgb(files[name])
        x0, y0, x1, y1 = rect
        if not (0 <= x0 < x1 <= original.width and 0 <= y0 < y1 <= original.height):
            raise ValueError(f"Invalid crop: {name} {rect}")
        try:
            ref, frame = original.crop(rect), rgb(args.frames/shot)
            metrics = (*compare(ref,frame),*channel_errors(ref,frame))
        except ValueError as exc:
            raise ValueError(f"{name} {shot}: {exc}") from exc
        records.append((name, view, shot, *rect, *metrics))
    if args.row_check:
        if len(records)!=2 or records[0][2]==records[1][2]:
            raise ValueError("Both X09 row shots are required")
    elif (len(files) != 40 or {r[0] for r in records} != files.keys() or
            len({r[:2] for r in records}) != len(records) or len(records) != 285):
        raise ValueError("Incomplete or duplicate reference views")
    with args.csv.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["sheet", "view", "frame", "x0", "y0", "x1", "y1", "pixels", "different_rgb_pixels",
                         "rgb_mae", "max_error", "original_rgb_sha256", "godot_rgb_sha256",
                         "different_r","different_g","different_b","max_r","max_g","max_b","sum_absolute_rgb"])
        writer.writerows(records)
    exact = sum(r[8] == 0 for r in records)
    print(len({r[0] for r in records}), "sources", len(records), "pairs", sum(r[7] for r in records), "pixels",
          sum(r[8] for r in records), "different", exact, "exact pairs")
    # A report is still written on mismatch. Never return success for a failed gate.
    if args.row_check:
        print("Supplementary X09 diagnostic only. No release verdict.")
    if exact != len(records):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
