"""Build the approved X01–X08 assets. X09 uses X01/02 and the live scale factors."""

from argparse import ArgumentParser
from pathlib import Path
from core import Actor, DIR, ROOT, SHEETS, sheet, cv2
from portrait import Head
from tailor import Tailor
from hand import hand


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("references", type=Path, help="approved entities PNG folder")
    parser.add_argument("roles", nargs="*")
    parser.add_argument("--output", type=Path, default=ROOT / DIR / "approved")
    args = parser.parse_args()
    cv2.setNumThreads(1)
    args.output.mkdir(exist_ok=True, parents=True)
    roles = args.roles or list(SHEETS)
    pictures = {i: sheet(args.references, i) for i in {SHEETS[role] for role in roles} | {9}}
    for role in roles:
        a = Actor(role, pictures)
        if role == "hand":
            hand(a)
        else:
            Head(a).build()
            if not a.close:
                Tailor(a).build()
        a.finish(args.output / (role + ".glb"))


if __name__ == "__main__":
    main()
