#!/usr/bin/env python3
"""Run after Godot import: python3 tools/benchmarks/verify_fallback_sources.py

Exercise the Android Less staging code and the game's decoder on a local checkout.
Reported sizes cover raw recovery GLBs and shared chunks, excluding APK compression.
The temporary ZIP exposes the same res:// chunk and .source paths to FileAccess.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ci import fallback_sources as sources
from ci.common import ENGINE, ROOT, run


def inspect_model(path, image_sizes):
    """Count the authored mesh instances and texture bindings independently of Godot."""
    data = path.read_bytes()
    for start, size in sources.image_spans(data):
        digest = hashlib.sha256(memoryview(data)[start:start + size]).digest()
        image_sizes[digest] = size
    document = json.loads(data[20:20 + struct.unpack_from("<I", data, 12)[0]])
    for image in document.get("images", []):
        if "uri" in image and not (path.parent / image["uri"]).is_file():
            raise ValueError(f"External fallback texture missing in {path.relative_to(ROOT)}")
    counts = {"meshes": 0, "surfaces": 0, "albedos": 0, "normals": 0,
              "animations": len(document.get("animations", []))}
    for node in document["nodes"]:
        if "mesh" not in node:
            continue
        counts["meshes"] += 1
        for primitive in document["meshes"][node["mesh"]]["primitives"]:
            counts["surfaces"] += 1
            if "material" in primitive:
                material = document["materials"][primitive["material"]]
                counts["albedos"] += "baseColorTexture" in material.get("pbrMetallicRoughness", {})
                counts["normals"] += "normalTexture" in material
    return counts


def add_faults(archive, wrapper, chunks):
    """Each mutation starts with a real, independently verified WDF1 source."""
    header = sources.HEADER.size
    offset, size, digest = sources.RECORD.unpack_from(wrapper, header)
    image = (chunks / (digest.hex() + ".bin")).read_bytes()
    faults = {"short_header": wrapper[:header - 1], "short_table": wrapper[:header]}
    # Keep the correct byte length for the bad digest so only SHA-256 can catch it.
    for name, replacement, payload in (("missing", b"\xee" * 32, None),
                                       ("bad_digest", b"\xff" * 32, image),
                                       ("short_image", b"\xdd" * 32, image[:-1]),
                                       ("bad_range", digest, None)):
        broken = bytearray(wrapper)
        start = 0xffffffff if name == "bad_range" else offset
        sources.RECORD.pack_into(broken, header, start, size, replacement)
        if payload is not None:
            archive.writestr(f"{sources.CHUNKS}/{replacement.hex()}.bin", payload)
        faults[name] = broken
    for name, data in faults.items():
        archive.writestr(f"fallback_check/{name}.source", data)
    return sorted(faults)


def fixture(work):
    staged = work / "stage"
    report = sources.stage(ROOT, staged)
    wrappers = sorted((staged / "assets").rglob("*.glb.source"))
    chunks = staged / "chunks"
    images = sorted(chunks.glob("*.bin"))
    if not wrappers or len(wrappers) != report["models_shared"] or len(images) != report["unique_images"]:
        raise ValueError("Missing or inconsistent shared fallback data")
    image_sizes = {}
    expected = {p.relative_to(ROOT).as_posix(): inspect_model(p, image_sizes) for p in sources.model_paths(ROOT)}
    report.update(models=len(expected), unique_embedded_images=len(image_sizes),
                  largest_embedded_bytes=max(image_sizes.values()))
    output = work / "fallback.zip"
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED, compresslevel=1) as archive:
        faults = add_faults(archive, min(wrappers, key=lambda p: p.stat().st_size).read_bytes(), chunks)
        for chunk in images:
            archive.write(chunk, f"{sources.CHUNKS}/{chunk.name}")
        for path in wrappers:
            archive.write(path, path.relative_to(staged).as_posix())
            path.unlink()  # Keep only one temporary copy of each large replacement.
        archive.writestr("fallback_check/index.json", json.dumps({"models": expected, "faults": faults}))
    return output, report, len(faults)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", default=ENGINE)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="wdfz-fallback-") as directory:
        work = Path(directory)
        archive, report, faults = fixture(work)
        text = run("fallback", [args.godot, "--headless", "--path", str(ROOT), "--script",
                               "res://tools/benchmarks/verify_fallback_sources.gd", "--", str(archive)],
                   work, env={**os.environ, "XDG_DATA_HOME": directory})
    prefix = "FALLBACK RESULT "
    results = [json.loads(line[len(prefix):]) for line in text.splitlines() if line.startswith(prefix)]
    if len(results) != 1:
        raise RuntimeError("Missing or ambiguous Godot fallback result")
    result = results[0]
    if (result["decoded"] != report["models"] or result["shared"] != report["models_shared"]
            or result["restored_bytes"] != report["bytes_before"] or result["rejected"] != faults):
        raise RuntimeError(f"Incomplete fallback coverage: {result}")
    print(json.dumps({**report, **result}, sort_keys=True))


if __name__ == "__main__":
    main()
