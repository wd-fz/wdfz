"""Render rebuilt X01–X09 in an isolated Godot 4.7.2 project."""

import argparse
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

from core import DIR, HERE, ROOT, SHEETS
from glbio import Glb

STAGE = (HERE / "stage.gd").relative_to(ROOT)
MATERIALS = Path("game/presentation/world/render_materials.gd")


def factors():
    runtime = (ROOT / "game/presentation/actors/otherworld_figure.gd").read_text()
    return json.loads(
        re.search(r"const APPARITION_SCALE\s*:=\s*(\{.*?\})", runtime).group(1)
    )


def shots(role, path, quick):
    view = []

    def add(name, y, z, size, yaw, w, h, **kw):
        view.append(
            dict(
                name=name,
                y=y,
                z=z,
                size=size,
                yaw=yaw,
                w=w // 2 if quick else w,
                h=h // 2 if quick else h,
                **kw,
            )
        )

    if role == "hand":
        add("top", 0, 0, 0.40, 0, 800, 800, top=True)
        add("curl", 0, 0, 0.31, 90, 900, 700, pose="curl")
        add("grip", 0, 0, 0.32, 48, 900, 700)
    elif role in ("mouthless", "wide", "offset"):
        add("close", 0.009, -0.023, 0.345, 0, 850, 850)
        add("angled", 0.009, -0.023, 0.345, 42, 850, 850)
        if role != "mouthless":
            add("jaw", 0.005, -0.022, 0.35, -20, 800, 800, pose="jaw")
    elif role == "class_boy":
        add("base", 1.08, 0, 2.23, 0, 450, 960)
    else:
        doc = Glb(path).doc
        h = doc["nodes"][0]["extras"]["standing_height_m"]
        _, y, z = next(n["translation"] for n in doc["nodes"] if n["name"] == "Visage")
        if role == "sit":
            add("side", 0.62, -0.15, 1.39, 90, 790, 1024)
            add("front", 0.62, 0, 1.39, -31, 790, 1024)
        else:
            add("front", h / 2, 0, h * 1.065, 0, 460, 1120)
            add("side", h / 2, -0.018, h * 1.065, -90, 460, 1120)
            add("back", h / 2, 0, h * 1.065, 180, 460, 1120)
        add("close", y + 0.018, z, 0.392, 0, 760, 850)
        add("angled", y + 0.018, z, 0.392, 30 if role != "roam" else -34, 760, 850)
        if role in ("patroller", "roam"):
            add("base", 1.08, 0, 2.23, 0, 450, 960)
            add("scaled", 1.08, 0, 2.23, 0, 450, 960, scale=factors()[role])
        if role == "perimeter":
            # Keep the pre-lean framing for before/after comparisons. Include the
            # soles and back where the reference has them; the arms then
            # show how far the hands reach past the reference's coping.
            add("wall", 1.13, 0.37, 2.05, 89, 770, 1040, pose="at_wall")
        elif role in ("x07", "x07b"):
            add("palm", 1.332, -0.12, 0.90, -24, 710, 940, pose="palm")
        elif role == "person":
            add("drill", 1.03, 0, 2.25, -17, 900, 1070, pose="drill", time=1.93)
        elif role != "sit":
            add("walk", h / 2, -0.018, h * 1.1, -40, 610, 1120, pose="walk", time=0.25)
    return view


def around(role, views):
    """Supplemental turns with a single pivot, crop and camera for each role."""
    from fidelity.turn import ANGLES

    focus = "grip" if role == "hand" else "close"
    camera = next(shot for shot in views if shot["name"] == focus)
    side = 0.4 if role == "hand" else 0.44
    return [
        {
            "name": str(angle),
            "y": camera["y"],
            "z": camera["z"],
            "size": side,
            "yaw": angle,
            "w": 480,
            "h": 480,
        }
        for group in ANGLES
        for angle in group
    ]


def mini(root):
    root.mkdir(exist_ok=True, parents=True)
    (root / "project.godot").write_text(
        'config_version=5\n[application]\nconfig/name="X studio"\n[rendering]\nrenderer/rendering_method="gl_compatibility"\n'
    )
    # Keep the stage and the real material helper at their repository
    # paths. Loading two copies of class_name RenderMaterials would make
    # the standalone preload and the gameplay script conflict.
    for f in [
        STAGE,
        MATERIALS,
        "game/presentation/actors/otherworld_figure.gd",
        "game/presentation/actors/figure_gait.gd",
        "game/presentation/actors/patrol_footing.gd",
        "game/presentation/actors/garage_face_cycle.gd",
        "game/presentation/world/campus/garage_grin.gdshader",
        "game/presentation/world/campus/garage_face.gdshader",
    ]:
        (root / f).parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(ROOT / f, root / f)
    # Only used to satisfy type checking in the isolated studio. Every GLB
    # is loaded directly with GLTFDocument in stage.gd.
    (root / "campus_data.gd").write_text("""class_name CampusData
extends RefCounted
const ORIGINAL_ACTORS := {}
static func actor_key(path: String) -> String: return path
static func extended_actor_scene(_path: String) -> PackedScene: return null
static func actor_scene(_path: String, _flag: bool = true) -> PackedScene: return null
""")
    # Migrate an earlier isolated studio that had a single-method stub.
    stub = root / "render_materials.gd"
    if (
        stub.exists()
        and stub.read_text()
        == """class_name RenderMaterials
extends RefCounted
static func set_override(part: MeshInstance3D, m: Material) -> void: part.material_override = m
"""
    ):
        stub.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("roles", nargs="*")
    parser.add_argument("--quick", action="store_true")
    parser.add_argument(
        "--models", type=Path, help="Use a separate directory of figure GLBs"
    )
    parser.add_argument(
        "--turn",
        action="store_true",
        help="Extra head and wrist rotations, separate from reference cells",
    )
    args = parser.parse_args()
    if args.turn and (
        args.quick or "class_boy" in args.roles or os.getenv("WDFZ_NATIVE_CELLS") == "1"
    ):
        parser.error(
            "Use --turn separately from reduced sizes, R05 and reference matches"
        )
    work = args.work.resolve()
    proj = work / "project"
    mini(proj)
    out = work / "shots"
    out.mkdir(exist_ok=True)
    data = {"out": str(out), "models": []}
    for role in args.roles or (SHEETS if args.turn else [*SHEETS, "class_boy"]):
        path = ROOT / DIR / "approved" / f"{role}.glb"
        if args.models is not None:
            path = (args.models / path.name).resolve(strict=True)
        elif role == "class_boy":
            path = ROOT / "assets/characters/approved/class_boy.glb"
            if not path.exists():
                path = ROOT / "assets/characters/class_boy.glb"
        views = shots(role, path, args.quick)
        if args.turn:
            views = around(role, views)
        elif os.getenv("WDFZ_NATIVE_CELLS") == "1":
            from cells import native_shots

            views = native_shots(role, views)
        data["models"].append({"file": str(path), "role": role, "shots": views})
    cfg = work / "stage.json"
    cfg.write_text(json.dumps(data))
    env = os.environ.copy()
    for k in ["DATA", "CACHE", "CONFIG"]:
        env["XDG_" + k + "_HOME"] = str(work / "godotdata" / k.lower())
    cmd = ["godot", "--path", str(proj), "--audio-driver", "Dummy"]
    cache = proj / ".godot/global_script_class_cache.cfg"
    if not cache.exists() or f"res://{MATERIALS}" not in cache.read_text():
        subprocess.run(
            cmd + ["--headless", "--editor", "--quit"], env=env, check=True, timeout=45
        )
    subprocess.run(
        cmd
        + [
            "--display-driver",
            "x11",
            "--rendering-method",
            "gl_compatibility",
            "--windowed",
            "--resolution",
            "800x800",
            "--script",
            f"res://{STAGE}",
            "--",
            str(cfg),
        ],
        env=env,
        check=True,
        timeout=int(
            os.getenv("WDFZ_STAGE_TIMEOUT", "460")
        ),  # software renderers need longer
    )


if __name__ == "__main__":
    main()
