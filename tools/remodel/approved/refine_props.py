"""Rebuild the campus props from the same revision as the portrait turntables."""

import argparse
import tempfile
from pathlib import Path

import numpy as np
from atelier import occlusion
from atelier.audit import ROOT, SOURCE, original, validate
from atelier.hardware import fit, shade
from finish_mesh import Finish
from rotation_fit import budget_save
from sculpt_cast import prepare_raster


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("names", nargs="*")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)
        prepare_raster(out)
        for folder in ["props", "anomalies/falling", "architecture", "fx"]:
            for path in sorted((ROOT / "assets/campus" / folder).rglob("*.glb")):
                if args.names and path.stem not in args.names:
                    continue
                rel = path.relative_to(ROOT)
                src = original(SOURCE, rel, out)
                previous = original("99ef11d583533ee6a4ca1cfefbbfb852cff4f27d", rel, out)
                ceiling = min(src.stat().st_size, previous.stat().st_size)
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
                    if staged.stat().st_size > ceiling:
                        # New bounds occasionally take extra decimal places.
                        # Omit optional binding hints, never round the vertices.
                        model.doc["asset"].pop("generator", None)
                        count = max(0, (staged.stat().st_size - ceiling + 14) // 15)
                        for view in model.doc["bufferViews"]:
                            if count and view.get("target") in (34962, 34963):
                                view.pop("target")
                                count -= 1
                        budget_save(model, staged)
                else:
                    staged.parent.mkdir(parents=True, exist_ok=True)
                    staged.write_bytes(src.read_bytes())
                if staged.stat().st_size > ceiling:
                    raise ValueError(f"Exceeded previous file budget: {rel}")
                validate(src, staged)
                if rel.stem in ("garage_vehicle", "school_objects"):
                    shade(staged)
                occlusion.finish(staged)
                if args.output is None and staged.read_bytes() != path.read_bytes():
                    raise ValueError(f"{rel} failed replay")


if __name__ == "__main__":
    main()
