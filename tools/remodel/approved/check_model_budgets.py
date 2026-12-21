"""Compare all fitted GLBs against the immediately preceding published draft."""

import argparse
import csv
import tempfile
from io import BytesIO
from pathlib import Path

from atelier.audit import CAST, ROOT, original
from atelier.figures import FIGURES
from glbio import Glb
from PIL import Image
from refine_hands import BASE, HANDS


def catalogue():
    # The lightweight gestures live outside the detailed hand library.
    yield ROOT / HANDS.parent / "gesture_objects.glb"
    for folder in [
        CAST,
        FIGURES,
        HANDS,
        *(
            Path("assets/campus") / sub
            for sub in ("anomalies/falling", "architecture", "fx", "props")
        ),
    ]:
        yield from sorted((ROOT / folder).rglob("*.glb"))


def check(rel, work, base=BASE):
    source = original(base, rel, work)
    current = ROOT / rel
    a, b = Glb(source), Glb(current)
    for field in ("materials", "nodes", "textures", "images", "skins", "animations"):
        if a.doc.get(field) != b.doc.get(field):
            raise ValueError(f"{rel}: changed {field}")
    for i, pic in enumerate(a.doc.get("images", [])):
        if "bufferView" not in pic:
            continue
        old, new = a.image_bytes(i), b.image_bytes(i)
        with Image.open(BytesIO(old)) as x, Image.open(BytesIO(new)) as y:
            if (x.size, x.mode, x.format) != (y.size, y.mode, y.format) or len(
                new
            ) > len(old):
                raise ValueError(f"{rel}: image {i} exceeded the previous tier")
    before, after = a.primitives(), b.primitives()

    def units(parts):
        return (
            len(parts),
            sum(len(p["POSITION"]) for p in parts),
            sum(len(p["indices"]) for p in parts),
        )

    for i, (old, new) in enumerate(zip(before, after, strict=True)):
        if (
            old["material"] != new["material"]
            or len(old["POSITION"]) < len(new["POSITION"])
            or len(old["indices"]) < len(new["indices"])
        ):
            raise ValueError(f"{rel}: surface {i} grew or changed slots")
    if source.stat().st_size < current.stat().st_size:
        raise ValueError(f"{rel}: file grew")
    return [
        rel.as_posix(),
        source.stat().st_size,
        current.stat().st_size,
        *units(before),
        *units(after),
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path)
    parser.add_argument(
        "--base", default=BASE, help="Exact source commit before the pass"
    )
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        rows = [
            check(p.relative_to(ROOT), Path(folder), args.base)
            for p in sorted(catalogue())
        ]
    if args.csv:
        with args.csv.open("w", encoding="utf-8", newline="") as stream:
            w = csv.writer(stream, lineterminator="\n")
            w.writerow(
                [
                    "model",
                    "bytes_before",
                    "bytes_after",
                    "surfaces_before",
                    "vertices_before",
                    "triangles_before",
                    "surfaces_after",
                    "vertices_after",
                    "triangles_after",
                ]
            )
            w.writerows(rows)
    print(len(rows), "GLBs checked,", sum(r[1] - r[2] for r in rows), "bytes saved")


if __name__ == "__main__":
    main()
