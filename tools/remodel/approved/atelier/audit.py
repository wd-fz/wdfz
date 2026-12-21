"""Use the original object IDs to prevent a sculpt from being applied twice."""

import subprocess
from io import BytesIO
from pathlib import Path

import numpy as np
from check_rotations import compare, widths
from glbio import Glb
from PIL import Image

ROOT = Path(__file__).resolve().parents[4]
CAST = Path("assets/characters/approved")
SOURCE = "63e08de299db01b7a86a99110431b7b00e76d2fe"
PATTERN = "1648ff98eda238c3fab860e77f1931d1d1e4f418"
READER = "a31dd967aff9545f166d7fd8ec1330c8c72cb76c"


def original(rev, rel, work):
    path = work / rev / rel
    if not path.is_file():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(
            subprocess.check_output(["git", "show", f"{rev}:{rel.as_posix()}"], cwd=ROOT)
        )
    return path


def validate(source, target):
    old, new = Glb(source), Glb(target)
    if target.stat().st_size > source.stat().st_size:
        raise ValueError(f"Byte budget: {target}")
    for key in ("materials", "textures", "skins", "animations", "nodes", "images"):
        if old.doc.get(key) != new.doc.get(key):
            raise ValueError(f"{target} changed {key}")
    for i, spec in enumerate(old.doc.get("images", [])):
        if "uri" in spec:
            continue
        with (
            Image.open(BytesIO(old.image_bytes(i))) as a,
            Image.open(BytesIO(new.image_bytes(i))) as b,
        ):
            if a.size != b.size or a.mode != b.mode:
                raise ValueError(f"{target} texture layout")
    for a, b in zip(old.primitives(), new.primitives(), strict=True):
        if (
            a["material"] != b["material"]
            or len(a["POSITION"]) < len(b["POSITION"])
            or len(a["indices"]) < len(b["indices"])
        ):
            raise ValueError(f"{target} exceeded surface budget")
        if any(not np.isfinite(q).all() for q in b.values() if isinstance(q, np.ndarray)):
            raise ValueError(f"{target} non-finite vertex data")
        if b["indices"].max() >= len(b["POSITION"]):
            raise ValueError(f"{target} indices")
        if "WEIGHTS_0" in b:
            w = b["WEIGHTS_0"]
            if (
                w.min() < 0
                or abs(w.sum(1) - 1.0).max() > 3e-6
                or b["JOINTS_0"].max() >= len(new.doc["skins"][0]["joints"])
            ):
                raise ValueError(f"{target} skin weights")
        if target.stem == "classmates":
            if (widths([b]) < 0.95 * widths([a])).any():
                raise ValueError("Collapsed classroom profile")
    if target.stem != "classmates":
        compare(source, target, rebound="R05_FrayedSleeve" if target.stem == "class_girl" else None)
    print(target.name, target.stat().st_size - source.stat().st_size, "bytes")
