"""Read the engine's actual surface arrays and bind-ordered matrices."""

import json
import subprocess

import numpy as np
from finish_mesh import Finish

from .build import MODEL
from .verify import test


def capture(root, work, frames):
    samples = max(257, frames)
    subprocess.run(
        [
            "godot",
            "--headless",
            "--path",
            str(root),
            "--script",
            "res://tools/remodel/approved/wraith/capture.gd",
            "--",
            str(work),
            str(samples),
        ],
        check=True,
    )
    original = Finish(root / MODEL)
    tags = []
    for offset in (0, 8):
        tags.extend(json.loads((work / f"{offset}.json").read_text()))
    parts = []
    for i, (tag, p) in enumerate(zip(tags, original.parts, strict=True)):

        def read(field, dtype="f", cols=3):
            return np.fromfile(work / f"{i}-{field}.bin", dtype=dtype).reshape(-1, cols)

        # Godot uses clockwise triangles.
        part = dict(material=tag, POSITION=read(0), NORMAL=read(1), indices=read(12, "i")[:, ::-1])
        if tag != p["material"] or len(part["indices"]) != len(p["indices"]):
            raise ValueError(f"stale imported patrol surface {i}")
        if i < 8:
            part.update(JOINTS_0=read(10, "i", 4), WEIGHTS_0=read(11, "f", 4))
        parts.append(part)
    clips = {}
    for name, count in [("idle", samples), ("walk", samples), ("blends", 4752)]:
        # 23 skin matrices plus the final head attachment, including the AI look.
        cols = np.fromfile(work / (name + ".bin"), dtype="f").reshape(count, 24, 4, 3)
        seq = np.broadcast_to(np.eye(4), (count, 24, 4, 4)).copy()
        seq[:, :, :3] = cols.transpose(0, 1, 3, 2)
        if not np.isfinite(seq).all():
            raise ValueError(f"non-finite {name} pose")
        clips[name] = seq
    test(parts, clips, work, frames)
