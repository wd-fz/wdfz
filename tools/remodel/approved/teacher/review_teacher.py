"""Forward+ shots of the exported GLB. The paper book is used only in read_loop."""

import json
import os
import shutil
import subprocess
from pathlib import Path
from PIL import Image
from build import capture_config
from config import CONFIG

HERE = Path(__file__).resolve().parent
ANGLES = [
    ("read_00", [-0.42, 1.45, -1.60]),
    ("read_25", [1.28, 1.47, -0.72]),
    ("read_50", [-0.12, 2.0, -1.50]),
    ("read_75", [-1.26, 1.51, -0.48]),
    ("read_90", [0.64, 1.78, -1.51]),
    ("read_99", [0.18, 1.47, -1.66]),
    ("speak_00", [-0.47, 1.46, -1.51]),
    ("speak_50", [1.29, 1.47, -0.76]),
    ("speak_99", [-0.07, 1.65, -1.42]),
]


def capture(work, env, godot, pictures):
    proj = work / "inspection"
    (proj / "teacher").mkdir(exist_ok=True, parents=True)
    (proj / "project.godot").write_text('config_version=5\n[application]\nconfig/name="Teacher R06"\n')
    shutil.copy(HERE.parent / "capture_rebuild.gd", proj)
    script = proj / "teacher/capture_teacher.gd"
    shutil.copy(HERE / "capture_teacher.gd", script)
    cfg = capture_config(str(work), env, "r06", CONFIG)
    cfg["views"][-1]["centre"][0] *= -1
    cfg["persp"][-1]["fov"] = 32
    cfg["persp"] += [
        {"name": name, "from": pos, "at": [0, 1.385, -0.185], "fov": 34, "px": [1200, 1200]}
        for name, pos in ANGLES
    ]
    shots = work / "shots"
    shots.mkdir(exist_ok=True)
    cfg["out"] = str(shots)
    cfg_path = work / "capture.json"
    cfg_path.write_text(json.dumps(cfg, indent=1))
    subprocess.run(
        [
            godot,
            "--path",
            str(proj),
            "--rendering-driver",
            "vulkan",
            "--rendering-method",
            "forward_plus",
            "--windowed",
            "--resolution",
            "800x800",
            "--audio-driver",
            "Dummy",
            "--script",
            str(script),
            "--",
            str(cfg_path),
        ],
        env=env,
        check=True,
        timeout=400,
    )
    os.environ.update(env)
    import compose

    compose.main(env["APPROVED_SHEET"], str(shots), str(pictures))
    for dest, angles in [("04-Godot双手持书与书页.jpg", ANGLES[:6]), ("05-Godot讲课动作.jpg", ANGLES[6:])]:
        side = 872
        grid = Image.new("RGB", (3 * side + 12, len(angles) // 3 * (side + 6) - 6), "white")
        for i, (name, _) in enumerate(angles):
            frame = (
                Image.open(shots / (name + ".png"))
                .convert("RGB")
                .resize((side, side), Image.Resampling.LANCZOS)
            )
            grid.paste(frame, ((i % 3) * (side + 6), (i // 3) * (side + 6)))
        grid.save(pictures / dest, quality=93)
