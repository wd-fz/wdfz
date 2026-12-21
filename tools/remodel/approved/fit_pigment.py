"""Estimate material colour from multiple approved views, using a matching GLB capture.

Inputs are an original reference directory, raw Godot turnarounds and their
matching bind-pose models. The saved data are bounded per-vertex coefficients.
No image, projection or runtime view selection is shipped by this tool.
"""

import argparse
import json
import tempfile
from pathlib import Path

import cv2
import numpy as np
from atelier.pigment import FIELDS, apply
from entities.cells import cells
from finish_mesh import Finish
from mismatch_marks import model_mask, reference_mask, windows
from PIL import Image
from scipy.sparse import coo_matrix
from sculpt_cast import prepare_raster

HERE = Path(__file__).resolve().parent


def samples(actor, family):
    offset = 0
    verts = []
    faces = []
    ids = []
    nodes = actor.doc["nodes"]
    shift = np.zeros(3)
    facial = any(n.get("name") == "Visage" for n in nodes)
    if family == "X" and facial:
        shift = np.array(next(n["translation"] for n in nodes if n.get("name") == "Visage"))
    first = len(actor.doc["meshes"][0]["primitives"])
    for k, p in enumerate(actor.parts):
        xyz = p["POSITION"].astype(float)
        if family == "X" and facial and k >= first:
            xyz += shift
            if actor.role in ("person", "sit") and k == 10:
                xyz += np.array(nodes[-1]["translation"])
        elif family == "X" and not facial:
            # X08 eye primitives have separate local transforms.
            mesh = next(
                j
                for j in range(len(actor.doc["meshes"]))
                if sum(len(m["primitives"]) for m in actor.doc["meshes"][: j + 1]) > k
            )
            node = next(n for n in nodes if n.get("mesh") == mesh)
            xyz += np.array(node.get("translation", [0.0, 0.0, 0.0]))
        if not (family == "R" and p["material"] == "R06_ReadingBook"):
            faces.append(p["indices"] + offset)
        verts.append(xyz)
        ids.append(np.full(len(xyz), k))
        offset += len(xyz)
    return np.concatenate(verts), np.concatenate(faces), np.concatenate(ids)


def camera(points, role, name, shot, hero):
    if hero:
        w, h = shot["px"]
        cx, cy = shot["centre"]
        u = {"side": points[:, 2] - cx, "back": points[:, 0] - cx}.get(name, cx - points[:, 0])
        depth = {"side": points[:, 0], "back": -points[:, 2]}.get(name, points[:, 2])
        v = cy - points[:, 1]
    else:
        w, h = shot["w"], shot["h"]
        yaw = np.deg2rad(shot["yaw"])
        c, s = np.cos(yaw), np.sin(yaw)
        u = -c * (points[:, 0] - shot.get("lateral", 0.0)) - s * (points[:, 2] - shot["z"])
        depth = -s * points[:, 0] + c * points[:, 2]
        v = shot["y"] - points[:, 1]
        if shot.get("top"):
            u, v, depth = -points[:, 0], points[:, 2] - shot["z"], -points[:, 1]
    angle = np.deg2rad(shot.get("roll", 0.0))
    c, s = np.cos(angle), np.sin(angle)
    uv = np.column_stack((c * u + s * v, c * v - s * u)) * h / shot["size"] + [w / 2, h / 2]
    return uv, depth


def fit_view(vertices, triangles, role, kind, params, frame, ref, hero):
    from boy.raster import zbuffer

    uv, z = camera(vertices, role, kind, params, hero)
    h, w = ref.height, ref.width
    _, idx, bary = zbuffer(uv, z, triangles, (h, w))
    valid = idx >= 0
    seed = model_mask(frame).astype(bool)
    print(role, kind, "coverage", round((seed & valid).sum() / max(1, seed.sum()), 3))
    cv2.setRNGSeed(17)
    mask = reference_mask(ref, seed.astype(np.uint8))
    valid &= (mask > 0) & seed
    inner = cv2.erode(valid.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0
    # Estimate slowly varying colours, not the reference edges. The
    # saturation-dependent term rejects highlights and misaligned seams.
    sigma = 3.2 if kind in ("close", "angled") else 1.55

    def blur(im):
        return cv2.GaussianBlur(np.asarray(im, dtype=np.float32), (0, 0), sigma)

    guess = blur(frame)[inner]
    truth = blur(ref)[inner]
    error = truth - guess
    jump = abs(error).max(1)
    support = 1.0 / (1.0 + (jump / 55.0) ** 4)
    weight = bary[inner]
    strength = 1.0 if kind != "close" else 1.12
    if not hero and kind == "angled":
        strength = 0.35
    result = np.zeros((len(vertices), 4))
    ids = triangles[idx[inner]]
    share = weight * (support * strength)[:, None]
    for j in range(4):
        val = share if j == 3 else share * np.clip(error[:, j, None], -48.0, 48.0)
        result[:, j] = np.bincount(ids.flatten(), weights=val.flatten(), minlength=len(vertices))
    return result


def diffuse(p, data, surface):
    """Smooth on connected triangles, welding UV twins but never across garments."""
    _, groups = np.unique(
        np.rint(p["POSITION"] * 1e5).astype(np.int32), axis=0, return_inverse=True
    )
    n = groups.max() + 1
    a = groups[p["indices"]].reshape(-1)
    b = np.roll(a.reshape(-1, 3), 1, axis=1).reshape(-1)
    mat = coo_matrix((np.ones(len(a)), (a, b)), shape=(n, n)).tocsr()
    mat += mat.T
    denom = np.maximum(1, np.asarray(mat.sum(1)))
    est = np.column_stack([np.bincount(groups, weights=column, minlength=n) for column in data.T])
    result = est[:, :3] / (est[:, 3:] + 0.65)
    trust = np.minimum(1.0, est[:, 3:] / 3.0)
    # Several gentle passes fill UV seams without moving the lip or eyelids.
    for _ in range(4 if surface else 6):
        avg = (mat @ result) / denom
        trust = (trust + mat @ trust / denom) * 0.5
        result = result * 0.51 + avg * 0.49
    return (result * np.minimum(trust * 2.25, 1.0))[groups]


def calibrate(a, args, views):
    hero = args.family == "R"
    points, triangles, ids = samples(a, args.family)
    raw = np.zeros((len(points), 4))
    regions = list(windows())
    regions.extend(
        (key, role + "-" + name, rect, f"X/shots/{role}-{name}.png")
        for key, role, name, rect in cells()
        if key == "X08" and name in ("close", "top")
    )
    for key, label, rect, rel in regions:
        name = label.split("-")[1]
        if key[0] != args.family or label.split("-")[0] != a.role or name in ("wall", "palm"):
            continue
        if a.role == "x07" and name == "front":
            continue
        with Image.open(next(args.originals.rglob(key + "-*.png"))) as source:
            frame = Image.open(args.renders / rel[2:]).convert("RGB")
            ref = source.crop(rect).convert("RGB")
            shot = next(v for v in views[a.role] if v["name"] == name)
            raw += fit_view(points, triangles, a.role, name, shot, frame, ref, hero)
    chosen = {}
    for i, p in enumerate(a.parts):
        s = a.source(p)
        if hero:
            if i not in (0, 2):
                continue
        elif not any(
            k in p["material"]
            for k in [
                "Weathered fabric",
                "Fractured ash skin",
                "Scuffed soles",
                "Crazed knuckles",
                "Torn sleeve",
            ]
        ):
            continue
        if s is None or actor_alias(a, i, s):
            continue
        values = diffuse(p, raw[ids == i], hero and i == 0)
        scale = 0.86 if hero else 0.73
        ceiling = 27.0 if hero and i == 0 else 31.0
        # Preserve the direction of the existing gradients in deeply shaded areas.
        change = np.rint(np.clip(values * scale, -ceiling, ceiling)).astype(np.int8)
        if hero and i == 0 and a.role in ("lin", "shen", "qiao", "xu"):
            # Recover the warm reflected light in the ear folds; leave the
            # adjacent temple hair and eyeglass materials alone.
            from atelier.figures import ids as component_ids
            from finish_mesh import bell, ease

            g = component_ids(p)
            skin = g == np.bincount(g).argmax()
            x, y, z = (p["POSITION"] * 1000.0).T
            centre, cy = {
                "lin": (-3.0, 1583.0),
                "shen": (-5.5, 1580.0),
                "qiao": (0.0, 1590.0),
                "xu": (0.0, 1570.0),
            }[a.role]
            weight = (
                skin
                * bell(z, -15.0, 27.0)
                * bell(y, cy, 38.0)
                * ease((abs(x - centre) - 59.0) / 14.0)
            )
            change = np.clip(np.rint(change * 1.12 + weight[:, None] * [12.0, 9.0, 6.0]), -32, 38)
        if not hero:
            # The garage figure has a very dark unlit face. Preserve the
            # independently controlled emissive grin and SAN-dependent flash.
            if "skin" in p["material"] and a.role == "roam":
                change = np.minimum(change, -22)
            if a.role in ("x07", "x07b"):
                # Avoid baking the dark pane into the pupil's face.
                change = np.clip(change, -13.0, 13.0)
            if a.role in ("wide", "offset", "mouthless") and "Weathered" in p["material"]:
                # The X08 shirt is in shadow underneath the mandible. Keep
                # the lapels cool and concentrate occlusion below the chin.
                neck = np.exp(-((x / 109.) ** 2 + ((y + 131.) / 65.) ** 2))
                change = np.minimum(change, [-14, -13, -10] - neck[:, None] * [25, 24, 22])
                change = np.rint(change)
            if a.role == "sit":
                change = np.clip(change, -21.0, 20.0)
            if "knuckles" in p["material"]:
                change = np.clip(change, -18.0, 18.0)
        if np.any(change):
            chosen[str(i)] = change.astype(np.int8)
    return chosen


def actor_alias(a, i, s):
    return any(a.source(p) == s for p in a.parts[i + 1 :] if "Fractured ash skin" in p["material"])


def main():
    import os

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("family", choices=("R", "X"))
    for arg in ("originals", "models", "renders", "destination"):
        parser.add_argument(arg, type=Path)
    parser.add_argument("roles", nargs="+")
    parser.add_argument("--fields", type=Path, default=FIELDS)
    args = parser.parse_args()
    cv2.setNumThreads(1)
    if args.family == "R":
        views = json.loads((HERE / "reference_views.json").read_text())
    else:
        views = {
            m["role"]: m["shots"]
            for m in json.loads((args.renders / "stage.json").read_text())["models"]
        }
    args.fields.mkdir(exist_ok=True, parents=True)
    args.destination.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory() as directory:
        if not os.environ.get("APPROVED_RASTER_LIB"):
            prepare_raster(Path(directory))
        for role in args.roles:
            p = args.models / (role + ".glb")
            a = Finish(p)
            weights = calibrate(a, args, views)
            if not weights:
                raise ValueError("no measurements for " + role)
            np.savez_compressed(args.fields / (args.family + "_" + role + ".npz"), **weights)
            dest = args.destination / p.name
            if p.resolve() == dest.resolve():
                raise ValueError("Use a different output folder")
            dest.write_bytes(p.read_bytes())
            apply(dest, args.family, args.fields)
            print(role, dest.stat().st_size - p.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
