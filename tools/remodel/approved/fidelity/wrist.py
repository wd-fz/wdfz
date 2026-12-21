"""V01. Fit a single albedo per existing UV, keeping the pose and normal map.

Only a part of the open palm and cuff is visible.  The fitted values are
bounded changes to the cloth/skin already in the game.  Reject background,
occlusion edges, grazing angles and the opposite garment at every seam.
"""

import json
from io import BytesIO

import cv2
import numpy as np
from atelier.pigment import encode
from boy.raster import zbuffer
from finish_mesh import ease, unit
from PIL import Image
from scipy.ndimage import distance_transform_edt

from .light import interpolate, read_at, texels
from .pose import transformed

VIEWS = {"lin": "V01a", "shen": "V01b", "qiao": "V01c", "xu": "V01d"}


def project(pose, xyz):
    w, h = pose["size"]
    scale = 0.5 * h / np.tan(np.deg2rad(pose["fov"] * 0.5))
    depth = np.maximum(-xyz[:, 2], 1.0e-6)
    coords = xyz[:, :2] * [scale, -scale] / depth[:, None] + [w * 0.5, h * 0.5]
    return coords, -1.0 / depth


def pose_hand(actor, pose, side):
    if actor.role != pose["role"] + "_" + side:
        raise ValueError(actor.role)
    bones = [actor.doc["nodes"][j]["name"] for j in actor.doc["skins"][0]["joints"]]
    rig = {"pose": [pose["sides"][side]["bones"][i] for i in bones]}
    xyz = []
    normals = []
    tris = []
    idx = []
    n = 0
    for j, p in enumerate(actor.parts):
        v, t = transformed(p, rig)
        tris.append(p["indices"].astype(int) + n)
        idx.extend([j] * len(v))
        xyz.append(v)
        normals.append(t)
        n += len(v)
    return (np.vstack(xyz), np.vstack(tris), np.array(idx)), np.vstack(normals)


def layer(pose, parts):
    w, h = pose["size"]
    xyz, tris, idx = parts
    uv, d = project(pose, xyz)
    faces = tris[(-xyz[tris, 2] > 0.017).all(1)]
    depth, index, _ = zbuffer(uv, d, faces, (h, w))
    labels = idx[faces[index, 0]]
    labels[index < 0] = -1
    depth[index < 0] = 0.0
    return depth, labels


def buffer(actor, i):
    old = actor.g.image_bytes(i)
    return np.asarray(Image.open(BytesIO(old))).astype(np.float32)


def apply(actor, i, delta):
    src = actor.g.image_bytes(i)
    rgb = buffer(actor, i)
    role = actor.role.split("_")[0]
    y, x = np.mgrid[: len(rgb), : rgb.shape[1]].astype("f") + 0.5
    u = x / rgb.shape[1]
    v = y / len(rgb)
    if i == 0:
        # The base photos leave a dark oblique sliver along the
        # thenar edge. Restore local illumination within the wrist chart.
        low = cv2.GaussianBlur(rgb, (0, 0), 3.4)
        stripe = ease((low.mean(2) - rgb.mean(2) - 8.0) / 16.0)
        stripe *= ease((0.062 - abs(u - 0.665)) / 0.029) * ease(
            (0.068 - abs(v - 0.418)) / 0.036
        )
        rgb += np.maximum(low - rgb, 0.0) * stripe[:, :, None]
        wrist = ease((v - 0.393) / 0.036) * ease((0.61 - v) / 0.04)
        # Where the two charts meet, the gathered cuff occludes part
        # of the skin. Blend this offset over the tendon, not the strap.
        soft = cv2.GaussianBlur(delta, (0, 0), 4.4)
        delta += (soft - delta) * wrist[:, :, None] * 0.91
        delta *= 1.0 - 0.38 * wrist[:, :, None]
        if role == "qiao":
            delta *= (
                1.0
                - ease((v - 0.46) / 0.018)[:, :, None]
                * ease((0.561 - v) / 0.025)[:, :, None]
            )
    if i == 3 and role == "shen":
        # The return at the cuff contained skin-coloured pixels from
        # its old source patch. Match the neighbouring knit, including
        # the compressed reverse side of its gathers.
        edge = ease((rgb[:, :, 0] - rgb[:, :, 1] + 7.0) / 7.0)
        edge = np.maximum(edge, ease((0.165 - v) / 0.045))
        sample = rgb[(np.arange(len(rgb)) + 48) % len(rgb)]
        rgb += (sample - rgb) * edge[:, :, None]
    if i == 3 and role in ("lin", "shen"):
        # Ribbed cotton, with a thinner cord below each elastic return.
        rib = np.cos(2.0 * np.pi * (u * 64.0 + 0.04 * np.sin(u * 76.0 + v * 5.0)))
        stitch = np.cos(2.0 * np.pi * (u * 92.0))
        hem = np.exp(-(((abs(v - 0.5) - 0.34) / 0.014) ** 2))
        light = (0.17 if role == "lin" else 0.11) * rib + (0.15 + 0.09 * stitch) * hem
        rgb *= 1.0 + light[:, :, None]
    if i == 3 and role == "xu":
        trim = np.exp(-(((v - 0.86) / 0.028) ** 2))
        seam = np.cos(2.0 * np.pi * 104.0 * u)
        rgb *= 1.0 + ((0.08 * seam - 0.078) * trim)[:, :, None]
    for gain in [1.0, 0.81, 0.62, 0.48, 0.34]:
        try:
            result = encode(src, rgb + gain * delta)
            actor.changes[actor.doc["images"][i]["bufferView"]] = result
            return
        except ValueError:
            continue
    raise ValueError("No room on " + actor.role + " layer " + str(i))


def colours(actor, folder, target, outline, stage=0):
    role, side = actor.role.split("_")
    key = VIEWS[role]
    pose = json.loads((folder / (key + ".json")).read_text())
    parts, normals = pose_hand(actor, pose, side)
    depth, labels = layer(pose, parts)
    now = np.array(Image.open(folder / (key + ".png")).convert("RGB")).astype("f")
    delta = target.astype("f") - now
    h, w = now.shape[:2]
    if (h, w) != (512, 768):
        raise ValueError("V01 requires its native palm camera")
    bind = np.concatenate([p["POSITION"] for p in actor.parts]) * 1000.0
    result = {}
    for j, p in enumerate(actor.parts):
        i = actor.source(p)
        if i is None or j == 1:
            continue
        src = buffer(actor, i)
        if j not in (0, 2, 3, 4):
            raise ValueError("Unexpected hand surface")
        zone = outline & (labels == j)
        zone_dist = cv2.distanceTransform(zone.astype("uint8"), cv2.DIST_L2, 5)
        amount = ease((zone_dist - 1.7) / 5.3)
        if j == 0:
            # The forearm and fingertips on the photographs receive
            # very different ambient lighting. Keep the ridges of the gel,
            # the wrist band and the original nail material independent.
            mask = (target[:, :, 0].astype(int) - target[:, :, 1] > 5) & (
                target.mean(2) > 45.0
            )
            amount *= cv2.GaussianBlur(mask.astype("f"), (0, 0), 1.4)
        elif j == 3:
            # Do not print a second stripe when the seam bends.
            amount *= ease((102.0 - now.mean(2)) / 28.0) * ease(
                (111.0 - target.mean(2)) / 22.0
            )
        valid, t, b = texels(actor, parts, i, src.shape[:2])
        xyz = interpolate(parts[0], t, b)
        n = unit(interpolate(normals, t, b))
        uv, d = project(pose, xyz)
        uv -= 0.5
        facing = np.sum(-n * unit(xyz), axis=1)
        region = (
            (uv[:, 0] > 0)
            & (uv[:, 0] < w - 1)
            & (uv[:, 1] > 0)
            & (uv[:, 1] < h - 1)
            & (d > -51.0)
        )
        sub = np.flatnonzero(region)
        xy = uv[sub]
        gap = np.abs(d[sub] - read_at(xy, depth))
        weight = (
            read_at(xy, amount)
            * ease((0.044 - gap) / 0.033)
            * ease((facing[sub] - 0.2) / 0.58)
        )
        offset = np.zeros_like(src)
        smooth = cv2.GaussianBlur(delta, (0, 0), 2.4 if j == 0 else 5.1)
        correction = read_at(xy, smooth * 0.82 + delta * 0.18)
        lum = correction.mean(1)
        correction = 0.59 * correction + 0.41 * lum[:, None]
        if j == 0:
            local = interpolate(bind, t[sub], b[sub])
            if role == "qiao":
                weight *= ease((abs(local[:, 1] + 29.0) - 9.0) / 6.0)
            # Keep natural colour variations, freckles and fine lines.
            ceiling = 24.0 if stage == 0 else 12.0
            gain = 1.04
        else:
            ceiling = 17.0 if stage == 0 else 10.0
            gain = 0.59
        ys, xs = np.where(valid)
        offset[ys[sub], xs[sub]] = (
            ceiling * np.tanh(gain * correction / ceiling) * weight[:, None]
        )
        dist, idx = distance_transform_edt(~valid, return_indices=True)
        pad = np.where((dist > 0) & (dist < 6))
        offset[pad] = offset[tuple(a[pad] for a in idx)]
        if not np.isfinite(offset).all():
            raise ValueError("Non-finite fit")
        result[i] = offset
    return result
