"""Compare exact source geometry and layout identities across the four campus tiers."""

import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import struct


TIERS = {"Q0": "campus_q0", "Q1": "campus_q1", "Q2": "campus", "Q3": "campus_q3"}


def json_bytes(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_model(path):
    raw = path.read_bytes()
    magic, version, total, document_size, document_kind = struct.unpack_from("<4sIII4s", raw)
    if (magic, version, total, document_kind) != (b"glTF", 2, len(raw), b"JSON"):
        raise ValueError(f"Invalid GLB header in {path}")
    offset = 20 + document_size
    document = json.loads(raw[20:offset])
    size, kind = struct.unpack_from("<I4s", raw, offset)
    if kind != b"BIN\0" or offset + 8 + size != len(raw):
        raise ValueError(f"Expected one embedded GLB buffer in {path}")
    return document, memoryview(raw)[offset + 8:]


def model_signatures(path, name, tier, accessors_seen, primitives_seen):
    document, buffer = read_model(path)
    views = document.get("bufferViews", [])
    accessors = document.get("accessors", [])
    signatures = {}

    def accessor(index):
        if index in signatures:
            return signatures[index]
        item = accessors[index]
        view = views[item["bufferView"]]
        start = view.get("byteOffset", 0)
        size = view["byteLength"]
        if item.get("sparse") or view["buffer"] != 0 or not 0 <= start <= start + size <= len(buffer):
            raise ValueError(f"Unsupported or invalid accessor in {path}")
        properties = {key: value for key, value in item.items() if key not in {"bufferView", "name"}}
        signature = hashlib.sha256(json_bytes([properties, view.get("byteStride", 0)]))
        signature.update(buffer[start:start + size])
        fingerprint = signature.hexdigest()
        accessors_seen[fingerprint][(tier, name, start, size)] = size
        signatures[index] = fingerprint
        return fingerprint

    meshes = []
    for mesh_id, mesh in enumerate(document.get("meshes", [])):
        for number, primitive in enumerate(mesh.get("primitives", [])):
            geometry = {
                "mode": primitive.get("mode", 4),
                "attributes": {kind: accessor(index) for kind, index in primitive["attributes"].items()},
                "indices": accessor(primitive["indices"]) if "indices" in primitive else None,
                "targets": [{kind: accessor(index) for kind, index in target.items()}
                            for target in primitive.get("targets", [])],
                "extensions": primitive.get("extensions", {}),
            }
            fingerprint = digest(json_bytes(geometry))
            primitives_seen[fingerprint].add((tier, name, mesh_id, number))
            meshes.append({"mesh": mesh_id, "primitive": number, "geometry": fingerprint, "material": primitive.get("material")})
    return {
        "file": name,
        "source_bytes": path.stat().st_size,
        "primitives": meshes,
        "accessors": len(signatures),
        "placement_and_node_metadata_sha256": digest(json_bytes(document.get("nodes", []))),
        "material_and_texture_slots_sha256": digest(json_bytes({
            key: document.get(key, []) for key in ("materials", "textures", "images", "samplers")
        })),
    }


def inventory(project):
    assets = project / "assets"
    campus = assets / "campus"
    aliases_path = campus / "room_models.json"
    aliases = json.loads(aliases_path.read_text(encoding="utf-8")) if aliases_path.is_file() else {}
    layouts = defaultdict(dict)
    for path in sorted((campus / "layout").glob("*.json")):
        layout = json.loads(path.read_text(encoding="utf-8"))
        room = layout.get("id")
        if room:
            layouts[aliases.get(room, room)][room] = digest(json_bytes(layout))
    accessors_seen = defaultdict(dict)
    primitives_seen = defaultdict(set)
    tiers = {
        tier: [
            {**model_signatures(path, path.relative_to(assets).as_posix(), tier, accessors_seen, primitives_seen),
             "layouts": layouts[path.stem]}
            for path in sorted((assets / folder / "scenes").glob("*.glb"))
        ]
        for tier, folder in TIERS.items()
    }
    if any(not files for files in tiers.values()):
        raise ValueError("The project must contain GLB sources in all four campus tiers")
    cross_tier_accessors = [group for group in accessors_seen.values() if len({key[0] for key in group}) > 1]
    cross_tier_primitives = sum(len({entry[0] for entry in group}) > 1 for group in primitives_seen.values())
    summary = {
        "scene_files": {tier: len(files) for tier, files in tiers.items()},
        "cross_tier_geometry_groups": cross_tier_primitives,
        "cross_tier_accessor_groups": len(cross_tier_accessors),
        # A source-byte estimate; views can overlap and later native packing compresses them.
        "estimated_repeated_source_bytes": sum(sum(group.values()) - min(group.values()) for group in cross_tier_accessors),
    }
    return {"summary": summary, "tiers": tiers}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path(__file__).resolve().parents[2])
    args = parser.parse_args()
    print(json.dumps(inventory(args.project), ensure_ascii=False, indent=2))
