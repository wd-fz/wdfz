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


def selected_hash(source, keys):
    return digest(json_bytes({key: source[key] for key in keys if key in source}))


def node_table(document, path):
    """Local names are unique within each exported floor. Never match on array order."""
    nodes = document.get("nodes", [])
    names = [node.get("name") for node in nodes]
    if not all(names) or len(set(names)) != len(names):
        raise ValueError(f"Missing or ambiguous campus node names in {path}")
    parents = {}
    for node in nodes:
        for index in node.get("children", []):
            if not 0 <= index < len(nodes) or index in parents:
                raise ValueError(f"Invalid campus hierarchy in {path}")
            parents[index] = node["name"]
    result = {}
    for index, node in enumerate(nodes):
        extras = node.get("extras", {})
        row = {
            "parent": parents.get(index),
            "mesh": node.get("mesh"),
            "transform_sha256": selected_hash(node, ("matrix", "translation", "rotation", "scale")),
            "metadata_sha256": digest(json_bytes(extras)),
        }
        if "door_key" in extras:
            row["door"] = {key: extras.get(key) for key in ("door_key", "state", "c", "r")}
        if "wdfz_instances" in extras:
            row["instances_sha256"] = selected_hash(extras, ("wdfz_instances", "wdfz_count"))
        if "skin" in node:
            row["skin"] = node["skin"]
        result[node["name"]] = row
    return result


def read_model(path, raw=None):
    if raw is None:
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
    raw = path.read_bytes()
    document, buffer = read_model(path, raw)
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
            meshes.append({"mesh": mesh_id, "primitive": number, "geometry": fingerprint,
                           "material": primitive.get("material"), "attributes": geometry["attributes"],
                           "indices": geometry["indices"], "targets": geometry["targets"]})
    skins = []
    for skin in document.get("skins", []):
        entry = dict(skin)
        if "inverseBindMatrices" in skin:
            entry["inverseBindMatrices"] = accessor(skin["inverseBindMatrices"])
        skins.append(digest(json_bytes(entry)))
    # These are import settings, not proof that generated LOD or shadow buffers match.
    import_path = path.with_suffix(".glb.import")
    settings = {}
    if import_path.is_file():
        for line in import_path.read_text(encoding="utf-8").splitlines():
            key, _, value = line.partition("=")
            if key in {"meshes/generate_lods", "meshes/create_shadow_meshes"}:
                settings[key] = value
    return {
        "file": name,
        "model": path.stem,
        "source_sha256": digest(raw),
        "source_bytes": len(raw),
        "nodes": node_table(document, path),
        "material_slots_sha256": [digest(json_bytes(mat)) for mat in document.get("materials", [])],
        "skins_sha256": skins,
        "mesh_import_settings": settings,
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
    contracts = {}
    for path in sorted((campus / "layout").glob("*.json")):
        layout = json.loads(path.read_text(encoding="utf-8"))
        room = layout.get("id")
        if room:
            layouts[aliases.get(room, room)][room] = digest(json_bytes(layout))
            contracts[room] = {
                "model": aliases.get(room, room),
                "host": layout.get("host"), "floor": layout.get("floor"),
                "collision_sha256": selected_hash(layout, ("walls", "boxes")),
                "doors_sha256": selected_hash(layout, ("doors", "retired_door")),
                "navigation_sha256": selected_hash(layout, ("grid", "stairs", "spawn", "start", "exit_world")),
            }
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
    models = {file["model"] for file in tiers["Q0"]}
    if any({file["model"] for file in files} != models for files in tiers.values()):
        raise ValueError("Campus tier model sets differ")
    cross_tier_accessors = [group for group in accessors_seen.values() if len({key[0] for key in group}) > 1]
    cross_tier_primitives = sum(len({entry[0] for entry in group}) > 1 for group in primitives_seen.values())
    summary = {
        "scene_files": {tier: len(files) for tier, files in tiers.items()},
        "cross_tier_geometry_groups": cross_tier_primitives,
        "cross_tier_accessor_groups": len(cross_tier_accessors),
        # A source-byte estimate; views can overlap and later native packing compresses them.
        "estimated_repeated_source_bytes": sum(sum(group.values()) - min(group.values()) for group in cross_tier_accessors),
    }
    return {"summary": summary, "tiers": tiers, "layout_contracts": contracts}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path(__file__).resolve().parents[2])
    args = parser.parse_args()
    print(json.dumps(inventory(args.project), ensure_ascii=False, indent=2))
