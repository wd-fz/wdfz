"""Rebuild the campus props from the same revision as the portrait turntables."""

import argparse
import tempfile
from pathlib import Path

import numpy as np
from atelier.audit import ROOT, SOURCE, original, validate
from atelier.hardware import fit, shade
from finish_mesh import Finish
from rotation_fit import budget_save


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("names", nargs="*")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)
        for folder in ["props", "anomalies/falling", "architecture", "fx"]:
            for path in sorted((ROOT / "assets/campus" / folder).rglob("*.glb")):
                if args.names and path.stem not in args.names:
                    continue
                rel = path.relative_to(ROOT)
                src = original(SOURCE, rel, out)
                model = Finish(src)
                fit(model, rel)
                moved = 0
                normals = 0
                for a, b in zip(model.g.primitives(), model.parts, strict=True):
                    moved += int(
                        np.count_nonzero(
                            np.linalg.norm(a["POSITION"] - b["POSITION"], axis=1) > 1e-8
                        )
                    )
                    if "NORMAL" in a:
                        normals += int(
                            np.count_nonzero(
                                np.linalg.norm(a["NORMAL"] - b["NORMAL"], axis=1) > 1e-6
                            )
                        )
                print(rel, moved, normals, flush=True)
                staged = (args.output or out) / rel
                if moved or normals:
                    budget_save(model, staged)
                    if staged.stat().st_size > src.stat().st_size:
                        # New bounds occasionally take extra decimal places.
                        # Omit optional binding hints, never round the vertices.
                        model.doc["asset"].pop("generator", None)
                        count = max(0, (staged.stat().st_size - src.stat().st_size + 14) // 15)
                        for view in model.doc["bufferViews"]:
                            if count and view.get("target") == 34962:
                                view.pop("target")
                                count -= 1
                        budget_save(model, staged)
                else:
                    staged.parent.mkdir(parents=True, exist_ok=True)
                    staged.write_bytes(src.read_bytes())
                validate(src, staged)
                if rel.stem in ("garage_vehicle", "school_objects"):
                    shade(staged)
                if args.output is None and staged.read_bytes() != path.read_bytes():
                    raise ValueError(f"{rel} failed replay")


if __name__ == "__main__":
    main()
