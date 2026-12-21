"""Targeted rig and budget checks on the finished, re-opened GLBs."""

import numpy as np

from clearance import Rig
from portrait.motion import component, fcl


def lin(a, steps=11):
    suit = "R01_casualsuit"
    layers = {
        "stand": component(a, suit, 1008),
        "neck": component(
            a, "Skin", 6848, lambda v: (v[:, 1] > 1395.0) & (v[:, 1] < 1555.0)
        ),
        "shirt": component(a, "Skin", 100),
        "camera": component(a, "R01Camera"),
        "jacket": component(a, suit, 4910),
    }
    # The stand is sewn to the jacket. The strap uses its own clearance
    # check in check_sculpt and is deliberately attached to the camera.
    queries = (("stand", "neck"), ("stand", "shirt"), ("camera", "jacket"))
    rig = Rig(a.g)
    minimum = np.full(len(queries), np.inf)
    poses = 0

    def test(pose, label):
        nonlocal poses
        objects = {key: layer.posed(pose) for key, layer in layers.items()}
        for i, (x, y) in enumerate(queries):
            d = fcl.distance(objects[x], objects[y]) * 1000.0
            if not np.isfinite(d) or d <= 0:
                raise ValueError(f"{label}: {x}/{y} contact")
            minimum[i] = min(d, minimum[i])
        poses += 1

    test(np.tile(np.eye(4), (len(a.doc["skins"][0]["joints"]), 1, 1)), "rest")
    for clip in a.doc["animations"]:
        for k in np.linspace(0.0, 1.0, steps):
            test(rig.pose(clip, k), f"{clip['name']} {k:.4f}")
    for (x, y), d in zip(queries, minimum, strict=True):
        print(f"R01: {poses} poses, {x}/{y} min {d:.3f} mm")
    return minimum


def check_panels(actor, steps):
    """Use Blender on the final skinned triangles, including the cuffs."""
    import subprocess
    from pathlib import Path
    from tempfile import TemporaryDirectory

    import check_blends
    from portrait.folds import prepare

    regions, pairs = check_blends.uniforms(actor, "clips")
    rig = Rig(actor.g)
    clips = [
        (c, k) for c in actor.doc["animations"] for k in np.linspace(0.0, 1.0, steps)
    ]
    matrices = np.stack([rig.pose(c, k) for c, k in clips])
    labels = [f"{c['name']} {k:.5f}" for c, k in clips]
    with TemporaryDirectory() as tmp:
        file = Path(tmp) / "check.npz"
        np.savez(file, **prepare(regions, matrices), pairs=pairs, labels=labels)
        subprocess.run(
            [
                "blender",
                "--background",
                "--factory-startup",
                "--python-exit-code",
                "1",
                "--python",
                str(Path(check_blends.__file__).resolve()),
                "--",
                str(file),
            ],
            check=True,
        )
    print(f"{actor.role} checked {len(pairs)} panels across {len(labels)} poses")
