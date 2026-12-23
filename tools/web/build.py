"""Assemble a project-relative GitHub Pages site from the non-threaded Godot Web export."""
import argparse
import hashlib
import json
import re
import shutil
from pathlib import Path

if __package__:
    from .handbook import wiki
else:
    from handbook import wiki

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CHUNK = 16 * 1024 * 1024
# The end of the engine's audio start-up, before it makes its first bus.
AUDIO_READY = "GodotAudio.audioPositionWorkletPromise=ctx.audioWorklet.addModule(path);"


def pack(source, target):
    parts = []
    offset = 0
    with source.open("rb") as stream:
        while data := stream.read(CHUNK):
            digest = hashlib.sha256(data).hexdigest()
            name = f"game/{digest}.bin"
            (target / name).write_bytes(data)
            parts.append(dict(url=name, start=offset, size=len(data), sha256=digest))
            offset += len(data)
    return parts


def own_sound(engine):
    """Have the engine's audio hand its voices to sound.js."""
    if engine.count(AUDIO_READY) != 1:
        raise ValueError("The engine's audio start-up has changed: check tools/web/sound.js against it")
    return engine.replace(AUDIO_READY, AUDIO_READY + "globalThis.campusSound?.attach(GodotAudio);")


def assemble(source, target):
    if target.exists() and any(target.iterdir()):
        raise SystemExit("Choose an empty output directory")
    (target / "game").mkdir(parents=True)
    (target / ".nojekyll").touch()
    shutil.copyfile(ROOT / "assets/ui/menu_key_art.jpg", target / "hall.jpg")
    for asset in source.glob("index.*"):
        if asset.suffix in (".js", ".wasm", ".png"):
            shutil.copyfile(asset, target / asset.name)
    engine = target / "index.js"
    engine.write_text(own_sound(engine.read_text(encoding="utf-8")), encoding="utf-8")
    shutil.copyfile(HERE / "sound.js", target / "sound.js")
    raw = (source / "index.html").read_text(encoding="utf-8")
    config = json.loads(re.search(r"const GODOT_CONFIG = (.*);", raw)[1])
    parts = pack(source / "index.pck", target)
    if sum(item["size"] for item in parts) != config["fileSizes"]["index.pck"]:
        raise ValueError("Godot resource size mismatch")
    page = (HERE / "play.html").read_text(encoding="utf-8")
    page = page.replace("/*CONFIG*/", json.dumps(config)).replace("/*PARTS*/", json.dumps(parts))
    (target / "index.html").write_text(page, encoding="utf-8")
    wiki(target / "wiki")
    size = sum(f.stat().st_size for f in target.rglob("*") if f.is_file())
    if size >= 1_000_000_000 or any(f.stat().st_size >= 100_000_000 for f in target.rglob("*") if f.is_file()):
        raise ValueError("GitHub Pages size limit exceeded")
    print(f"Pages: {len(parts)} verified parts, {size:,} bytes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    assemble(args.export.resolve(), args.output.resolve())
