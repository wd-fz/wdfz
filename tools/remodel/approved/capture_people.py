"""Capture the 28 reference panels at native resolution, from the final GLBs."""
from argparse import ArgumentParser
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def capture(out, godot, roles, models=None):
    models = (models or (HERE.parents[2]/"assets/characters/approved")).resolve()
    views = json.loads((HERE / "reference_views.json").read_text())
    with TemporaryDirectory() as directory:
        project = Path(directory)
        (project / "project.godot").write_text(
            'config_version=5\n[application]\nconfig/name="Reference views"\n'
            '[rendering]\nrenderer/rendering_method="gl_compatibility"\n')
        config = project / "capture.json"
        for role in roles or views:
            dest = out.resolve() / role
            model = models / (role+".glb")
            config.write_text(json.dumps(dict(glb=str(model), out=str(dest), views=views[role], persp=[])))
            stage = "teacher/capture_teacher.gd" if role == "teacher" else "capture_rebuild.gd"
            subprocess.run([godot, "--path", str(project), "--audio-driver", "Dummy", "--windowed",
                            "--rendering-method", "gl_compatibility", "--script", str(HERE/stage),
                            "--", str(config)], check=True, timeout=120)
            for view in views[role]:
                if not (dest/(view["name"]+".png")).exists():
                    raise RuntimeError("Missing shot: " + role + "/" + view["name"])


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("roles", nargs="*")
    parser.add_argument("--godot", default="godot")
    parser.add_argument("--models", type=Path, help="Folder with the GLBs for this calibration pass")
    args = parser.parse_args()
    capture(args.out, args.godot, args.roles, args.models)
