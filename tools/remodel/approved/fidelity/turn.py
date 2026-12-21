"""Supplementary 15-degree checks. No source shots are inferred from these."""

import json
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from .frames import capture

ANGLES = ((-90, -75, -60, -45, -30, -15, 0), (90, 75, 60, 45, 30, 15, 180))
CENTRE = {
    "lin": 1.606,
    "shen": 1.595,
    "qiao": 1.589,
    "xu": 1.573,
    "teacher": 1.602,
    "class_boy": 1.581,
    "class_girl": 1.558,
}


def turn(models, directory, role, godot):
    out = (directory / "spin" / role).resolve()
    out.mkdir(parents=True, exist_ok=True)
    views = [
        {
            "name": str(a),
            "px": [480, 480],
            "centre": [0.0, CENTRE[role]],
            "size": 0.440 if role.startswith("class_") else 0.394,
            "yaw": 180 + a,
        }
        for group in ANGLES
        for a in group
    ]
    stage = Path(__file__).resolve().parents[1] / (
        "teacher/capture_teacher.gd" if role == "teacher" else "capture_rebuild.gd"
    )
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "project.godot").write_text(
            'config_version=5\n[application]\nconfig/name="Turn sample"\n'
            '[rendering]\nrenderer/rendering_method="gl_compatibility"\n'
        )
        spec = root / "capture.json"
        spec.write_text(
            json.dumps(
                {
                    "glb": str((models / (role + ".glb")).resolve()),
                    "out": str(out),
                    "views": views,
                    "persp": [],
                }
            )
        )
        subprocess.run(
            [
                godot,
                "--path",
                tmp,
                "--audio-driver",
                "Dummy",
                "--windowed",
                "--rendering-method",
                "gl_compatibility",
                "--script",
                str(stage),
                "--",
                str(spec),
            ],
            check=True,
            timeout=300,
        )
    seen = set()
    for v in views:
        path = out / (v["name"] + ".png")
        rgb = capture(path)
        if rgb.shape != (480, 480, 3) or rgb.std() < 1:
            raise ValueError("Empty or truncated turn: " + str(path))
        key = rgb.tobytes()
        if key in seen:
            raise ValueError("Duplicate view: " + str(path))
        seen.add(key)
