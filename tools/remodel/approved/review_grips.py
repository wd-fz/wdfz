"""Supplemental contact records. These do not substitute for the native V tests."""

import argparse
from pathlib import Path

import numpy as np
from review_panels import lossless, png


def strip(folder, names):
    items = []
    for name in names:
        frame = png(folder / (name + ".png"))
        if frame.shape != (512, 512, 3) or frame.std() < 1:
            raise ValueError(name)
        items.append(frame)
    return np.hstack(items)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("before", "after", "fixtures", "hands", "out"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    for prop in ("torch", "umbrella", "phone"):
        turn = [prop + str(i) for i in range(3)]
        mounts = [prop + "-" + role for role in ("lin", "shen", "qiao", "xu")]
        for suffix, selected in [("turn", turn), ("worn", mounts)]:
            lossless(
                args.out / ("gear-" + prop + "-" + suffix + ".webp"),
                [strip(folder, selected) for folder in (args.before, args.after)],
            )
    # V05f includes the computer by default. No alternate takes go into V05.
    lossless(
        args.out / "V05-stage.webp",
        [
            strip(args.fixtures, ["V05a", "V05b", "V05c"]),
            np.hstack(
                [strip(args.fixtures, ["V05d", "V05e"]), strip(args.hands, ["V05f"])]
            ),
        ],
    )


if __name__ == "__main__":
    main()
