"""Measure and fit bounded, view-independent reflectance corrections.

The residuals are measured on the lit mesh. Recover a single diffuse
correction per texel from all the cameras seeing that point. Exclude
silhouettes, occluded parts, specular outliers and grazing faces. No camera
lookups, extra materials, meshes or textures at runtime.
"""

import json
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

import cv2
import numpy as np
from atelier.pigment import encode
from boy.raster import zbuffer
from finish_mesh import ease
from fit_pigment import camera, samples
from PIL import Image
from scipy.ndimage import distance_transform_edt

TOOL = Path(__file__).resolve().parents[1]


@dataclass
class Shot:
    name: str
    uv: np.ndarray
    normal: np.ndarray
    z: np.ndarray
    delta: np.ndarray
    weight: np.ndarray
    depth: np.ndarray
    incidence: np.ndarray | None = None


def parameters(role, family, captures):
    if family == "R":
        return json.loads((TOOL / "reference_views.json").read_text())[role]
    stage = json.loads((captures / "X" / "stage.json").read_text())
    poses = next(m["shots"] for m in stage["models"] if m["role"] == role)
    for shot in poses:
        shot["rig"] = captures / "X" / "shots" / (role + "-" + shot["name"] + ".json")
    return poses


def observation(
    points, triangles, role, family, params, ref, frame, support, scale=2, actor=None
):
    """Reproject only to estimate lighting error, never to select a texture in-game."""
    name = params["name"]
    h, w = frame.shape[:2]
    uv, depth = camera(points, role, name, params, family == "R")
    _, axial = camera(
        np.vstack([np.eye(3), np.zeros(3)]), role, name, params, family == "R"
    )
    normal = (axial[3] - axial[:3]).astype(np.float32)
    incidence = None
    if family == "X":
        from .pose import project

        uv, depth, incidence = project(actor, params["rig"], h, w)
        if name == "wall":
            # The separate stone base occludes the toes. It has no UVs
            # on the actor; keep it out of the coat and shoe albedos.
            row = params["y"] + (h / 2.0 - np.arange(h) - 0.5) * params["size"] / h
            support = support & (row[:, None] > 0.25)
    z, _, _ = zbuffer(uv * scale, depth, triangles, (h * scale, w * scale))
    assert frame.shape == ref.shape
    erode = cv2.distanceTransform(support.astype(np.uint8), cv2.DIST_L2, 3)
    detail = name in ("close", "angled")
    inner = ease((erode - (1.0 if detail else 0.45)) / (3.0 if detail else 1.65))
    residual = ref.astype(np.float32) - frame.astype(np.float32)
    # A lighting change should be spatially coherent. In particular avoid
    # printing a second copy of a hard edge into the diffuse layer.
    low = cv2.GaussianBlur(residual, (0, 0), 1.3 if detail else 0.66)
    grain = residual - low
    delta = low + np.clip(grain, -15, 15) * 0.57
    strength = 1.0 if name != "angled" else 0.65
    if name == "close":
        strength = 2.7
    if family == "X" and name in ("base", "scaled"):
        strength = {"patroller": 0.57, "roam": 0.84}.get(role, 0.26)
    if family == "X" and role in (
        "patroller",
        "roam",
        "corridor",
        "teacher",
        "person",
        "sit",
        "perimeter",
    ):
        from .weave import low_frequency

        delta = low_frequency(name, delta)
        if role == "perimeter" and name == "angled":
            # The illustration contains hands and masonry. The frontal
            # camera observes only his face. Cut above the coping.
            strength *= ease((497.0 - np.arange(h, dtype=np.float32)[:, None]) / 89.0)
        if role == "perimeter" and name in ("front", "back"):
            delta = cv2.GaussianBlur(delta, (0, 0), 1.63)
        if role == "perimeter" and name == "wall":
            strength *= 0.56
            delta = cv2.GaussianBlur(delta, (0, 0), 24.0)
            delta = np.clip(delta, -14.0, 8.0)
        if role == "person" and name == "angled":
            strength *= (
                0.95 * ease((811.0 - np.arange(h, dtype=np.float32)[:, None]) / 168.0)
                + 0.05
            )
    if family == "X" and role in ("mouthless", "wide", "offset", "hand"):
        # Use broad lighting gradients. The desk under the gripping
        # fingers and its rim must never transfer onto the palm.
        width = 8.5 if role == "hand" else 4.1
        field = cv2.GaussianBlur(residual, (0, 0), width)
        delta = field + 0.31 * np.clip(delta - field, -11.0, 11.0)
        if role == "hand":
            strength = {"top": 1.37, "curl": 0.88, "grip": 0.46}[name]
    jumps = np.max(abs(delta), axis=2)
    weight = strength * inner / (1 + (jumps / 55.0) ** 3.4)
    if family == "R":
        from .support import confidence

        weight *= confidence(role, params, frame, ref)
    delta = np.clip(delta, -52, 52)
    return Shot(
        name,
        uv.astype(np.float32),
        normal,
        z,
        delta,
        weight,
        depth.astype(np.float32),
        incidence,
    )


def read_at(coords, field):
    """Sample a packed list of points avoiding OpenCV's 32k row limit."""
    n = len(coords)
    xy = np.empty(((n + 511) // 512, 512, 2), np.float32)
    xy.reshape(-1, 2)[:n] = coords
    sampled = cv2.remap(
        field.astype(np.float32, copy=False), xy, None, cv2.INTER_LINEAR
    )
    return sampled.reshape((-1,) + field.shape[2:])[:n]


def texels(a, parts, j, shape):
    # All materials which share a UV atlas are sampled in the same pass.
    h, w = shape
    coords = np.concatenate(
        [p.get("TEXCOORD_0", np.zeros((len(p["POSITION"]), 2))) for p in a.parts]
    )
    _, faces, ids = parts
    use = np.isin(
        ids[faces[:, 0]], [i for i, p in enumerate(a.parts) if a.source(p) == j]
    )
    uv = coords * np.array([w, h])
    group = faces[use].astype(np.int32)
    _, lookup, bary = zbuffer(uv, np.zeros(len(coords)), group, shape)
    valid = lookup >= 0
    return valid, group[lookup[valid]], bary[valid]


def interpolate(v, t, b):
    return np.einsum("ijk,ij->ik", v[t], b, optimize=False)


def solve(a, parts, shots, j, shape, source, stage=0):
    valid, tris, bary = texels(a, parts, j, shape)
    normal = np.concatenate([p["NORMAL"] for p in a.parts]).astype(np.float32)
    out = np.zeros((*shape, 3), np.float32)
    y, x = np.where(valid)
    lecturer = a.role == "teacher" and "R06_Gunmetal" in a.mats
    if (a.role in ("class_boy", "class_girl") or lecturer) and j == 0:
        from atelier.core import island

        skin = np.zeros(len(parts[0]), bool)
        skin[: len(a.parts[0]["POSITION"])] = island(a.parts[0])
    if a.role == "xu" and j == 0:
        from .xu import domains

        sections = domains(a)
    for start in range(0, len(tris), 192 * 1024):
        sub = slice(start, start + 192 * 1024)
        t, b = tris[sub], bary[sub]
        n = interpolate(normal, t, b)
        combined = np.zeros_like(n)
        weights = np.zeros(len(n), np.float32)
        for view in shots:
            h, w = view.weight.shape
            uv = interpolate(view.uv, t, b)
            if view.incidence is None:
                facing = n @ view.normal
            else:
                facing = np.einsum("ij,ij->i", view.incidence[t], b)
            use = np.flatnonzero(
                (uv[:, 0] > 0.5)
                & (uv[:, 1] > 0.5)
                & (uv[:, 0] < w - 0.5)
                & (uv[:, 1] < h - 0.5)
                & (facing > 0.09)
            )
            if not len(use):
                continue
            coords = uv[use]
            sx, sy = (coords * (view.z.shape[0] / h)).astype(np.int32).T
            z = view.z[sy, sx]
            dist = np.einsum("ij,ij->i", b[use], view.depth[t[use]])
            # Tolerance scales with the projected slope at the sample.
            ok = abs(z - dist) < (0.0009 + 0.00076 / np.maximum(facing[use], 0.12))
            chosen = use[ok]
            if not len(chosen):
                continue
            xy = uv[chosen] - 0.5
            d = read_at(xy, view.delta)
            q = read_at(xy, view.weight) * ease((facing[chosen] - 0.12) / 0.72)
            weights[chosen] += q
            combined[chosen] += q[:, None] * d
        result = combined / (weights + 0.093)[:, None]
        if j == 0 and a.role in ("lin", "shen"):
            from .side import fingertips, graduated, harmonize, protect_cheek, relief

            xyz = interpolate(parts[0].astype(np.float32) * 1000, t, b)
            base = source[y[sub], x[sub]]
            result = protect_cheek(a.role, xyz, n, base, result)
            updated = harmonize(a.role, xyz, n, base, result)
            updated = relief(a.role, xyz, n, base, updated)
            result = graduated(a.role, xyz, result, updated, stage)
            result = fingertips(xyz, n, base, result, stage)
        if a.role == "qiao" and j == 0:
            from .qiao import pigments

            xyz = interpolate(parts[0].astype(np.float32) * 1000, t, b)
            result = pigments(xyz, n, source[y[sub], x[sub]], result, stage)
        if lecturer and j == 0:
            from .faculty import skin_tone

            xyz = interpolate(parts[0].astype(np.float32) * 1000, t, b)
            result = skin_tone(
                xyz, n, source[y[sub], x[sub]], result, stage, skin[t[:, 0]]
            )
        if a.role == "xu" and j == 0:
            from .xu import pigments

            xyz = interpolate(parts[0].astype(np.float32) * 1000, t, b)
            result = pigments(
                xyz, n, source[y[sub], x[sub]], result, stage, sections[t[:, 0]]
            )
        if a.role in ("class_boy", "class_girl") and j == 0:
            from .pupils import complexion

            xyz = interpolate(parts[0].astype(np.float32) * 1000, t, b)
            result = complexion(
                a.role, xyz, n, source[y[sub], x[sub]], result, stage, skin[t[:, 0]]
            )
        if a.role == "shen" and j == 1:
            level = interpolate(parts[0].astype(np.float32) * 1000, t, b)[:, 1]
            result *= 1.0 - 0.43 * ease((801 - level) / 98)[:, None]
        if j == 1 and (
            a.role in ("lin", "shen", "qiao", "xu", "class_boy", "class_girl")
            or lecturer
        ):
            from .drape import cloth

            xyz = interpolate(parts[0].astype(np.float32) * 1000, t, b)
            result = cloth(a.role, xyz, n, source[y[sub], x[sub]], result, stage)
        if shots[0].incidence is not None and a.role in (
            "patroller",
            "roam",
            "corridor",
            "teacher",
            "person",
            "sit",
            "perimeter",
        ):
            from .weave import fragment

            xyz = interpolate(parts[0].astype(np.float32) * 1000.0, t, b)
            result = fragment(a.role, j, xyz, n, source[y[sub], x[sub]], result, stage)
        if shots[0].incidence is not None and a.role in (
            "mouthless",
            "wide",
            "offset",
            "hand",
        ):
            from .cinema import diffuse

            xyz = interpolate(parts[0].astype(np.float32) * 1000.0, t, b)
            result = diffuse(a.role, j, xyz, n, source[y[sub], x[sub]], result, stage)
        out[y[sub], x[sub]] = result
    # Adjust UV margins only to the first six texels outside each island.
    # This keeps the correction continuous in the first two mip levels.
    distance, nearest = distance_transform_edt(~valid, return_indices=True)
    pad = np.where((distance < 7) & (distance > 0))
    out[pad] = out[tuple(q[pad] for q in nearest)]
    return out


def prepare(a, family, views):
    data = samples(a, family)
    points, triangles, ids = data
    opaque = [
        i
        for i, p in enumerate(a.parts)
        if a.doc["materials"][a.specs[i]["material"]].get("alphaMode") != "BLEND"
    ]
    solid = triangles[np.isin(ids[triangles[:, 0]], opaque)]
    shots = [observation(points, solid, a.role, family, *v, actor=a) for v in views]
    return data, shots


def fit(a, parts, shots, j, gain, ceiling, stage=0):
    if a.role in ("lin", "shen") and j == 3:
        # The camera and satchel have their own engraved details. Do not
        # transfer neighbouring fabric onto them as they swing.
        return 0
    if a.role in ("mouthless", "wide", "offset") and j == 2:
        return 0
    old = a.g.image_bytes(j)
    im = Image.open(BytesIO(old))
    if im.format != "JPEG" or im.mode != "RGB":
        raise ValueError("Only use this fit on existing opaque JPEG albedos")
    rgb = np.asarray(im).astype(np.float32)
    diff = solve(a, parts, shots, j, (im.height, im.width), rgb, stage)
    if a.role == "xu" and j == 3:
        from .xu import glints

        diff = glints(a, rgb, diff, stage)
    # Do not let a single observer blacken or bleach highlights.
    change = ceiling * np.tanh(gain * diff / ceiling)
    if a.role in ("lin", "shen") and j == 0:
        change += (
            0.82 * (diff - change) * ease((np.abs(diff).max(2) - 35) / 42)[:, :, None]
        )
    view = a.doc["images"][j]["bufferView"]
    for amount in (1.0, 0.84, 0.68, 0.5, 0.27):
        try:
            a.changes[view] = encode(old, rgb + amount * change)
            break
        except ValueError:
            continue
    else:
        a.changes[view] = old
    return len(a.changes[view]) - len(old)
