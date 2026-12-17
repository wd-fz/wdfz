"""Read the engine's actual surface arrays and bind-ordered matrices."""

import json
import subprocess

import numpy as np
from finish_mesh import Finish

from .verify import X01, test


def capture(root, work, frames, spec=X01):
    parts, clips = read_capture(root, work, frames, spec)
    test(parts, clips, work, frames, spec)
    if spec.actor == "x07":
        from pane.contact import check

        check(parts, clips["press"])
    if spec.actor == "perimeter":
        from ledge import survey

        survey.check(parts, spec, root, work)


def read_capture(root, work, frames, spec):
    work = work.resolve()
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
            spec.actor,
        ],
        check=True,
    )
    original = Finish(root / spec.model)
    tags = []
    offsets = [0, spec.head]
    if spec.actor == "roam":
        offsets.append(11)
    if spec.actor in ("person", "sit"):
        offsets.append(10)
    for offset in offsets:
        tags.extend(json.loads((work / f"{offset}.json").read_text()))
    parts = []
    for i, (tag, p) in enumerate(zip(tags, original.parts, strict=True)):

        def read(field, dtype="f", cols=3):
            return np.fromfile(work / f"{i}-{field}.bin", dtype=dtype).reshape(-1, cols)

        # Godot uses clockwise triangles.
        part = dict(material=tag, POSITION=read(0), NORMAL=read(1), indices=read(12, "i")[:, ::-1])
        if tag != p["material"] or len(part["indices"]) != len(p["indices"]):
            raise ValueError(f"stale imported {spec.actor} surface {i}")
        if i < spec.head and spec.actor != "sit":
            part.update(JOINTS_0=read(10, "i", 4), WEIGHTS_0=read(11, "f", 4))
        parts.append(part)
    clips = {}
    if spec.actor == "sit":
        return parts, clips
    sequences = [("idle", samples), ("walk", samples), ("blends", 4752)]
    if spec.actor == "roam":
        sequences.append(("chase", 4))
    if spec.actor in ("person", "x07", "x07b"):
        sequences.append(("drill", samples))
    if spec.actor == "x07":
        sequences.append(("press", 129))
    for name, count in sequences:
        # 23 skin matrices plus the final head attachment, including the AI look.
        cols = np.fromfile(work / (name + ".bin"), dtype="f").reshape(count, 24, 4, 3)
        seq = np.broadcast_to(np.eye(4), (count, 24, 4, 4)).copy()
        seq[:, :, :3] = cols.transpose(0, 1, 3, 2)
        if not np.isfinite(seq).all():
            raise ValueError(f"non-finite {name} pose")
        clips[name] = seq
    return parts, clips
