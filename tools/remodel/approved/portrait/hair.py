"""Shape the existing hair shell, retaining its boundary and lock count."""

import numpy as np
from scipy.spatial import cKDTree
from trimesh.triangles import closest_point

from finish_mesh import bell, ease, unit


def closest(v, t, pts):
    faces = v[t]
    norm = unit(np.cross(faces[:, 1] - faces[:, 0], faces[:, 2] - faces[:, 0]))
    _, idx = cKDTree(faces.mean(axis=1)).query(pts, k=28)
    near = closest_point(faces[idx.ravel()], np.repeat(pts, 28, axis=0)).reshape(-1, 28, 3)
    delta = pts[:, None] - near
    pick = (np.arange(len(pts)), np.linalg.norm(delta, axis=-1).argmin(1))
    return near[pick], norm[idx[pick]]


def tuck(h, t, v, f):
    # Conform the lower edge to the forehead and temples, then distribute
    # the correction across the outer layers. This prevents the fringe
    # from standing out like the brim of a cap in profile.
    edges = np.concatenate((t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]))
    pairs, counts = np.unique(np.sort(edges, axis=1), axis=0, return_counts=True)
    edge = np.unique(pairs[counts == 1])
    edge = edge[h[edge, 2] < -53]
    pt = h[edge]
    base, n = closest(v, f, pt)
    offset = base - pt - 3.7 * n
    offset *= ease((-pt[:, 2] - 53) / 19)[:, None]
    distance, j = cKDTree(pt).query(h, k=9)
    decay = np.exp(-((distance**2 - distance[:, :1] ** 2) / 64.0))
    decay /= decay.sum(1, keepdims=True)
    h += np.einsum("ij,ijk->ik", decay, offset[j]) * np.exp(-((distance[:, :1] / 21.0) ** 2))
    # Give some depth to the front which had inherited an asymmetric
    # flat patch from the reference alignment.
    x, y, z = h.copy().T
    h[:, 2] -= 7.4 * bell(x, 23, 25) * bell(y, 1663, 21) * ease((-z - 94) / 14)


def comb(actor, eye=1593.0, axis=-5.5):
    from scipy import ndimage as ndi

    from boy.raster import zbuffer
    from meshutil import vertex_normals

    from .condition import constrain
    from .landmarks import head

    part = actor.by_name("CombedLocks")
    original = part["POSITION"].astype(float) * 1000
    rows = original.reshape(-1, 13, 3, 3)
    track = rows.mean(axis=2)
    index = np.arange(len(rows))[:, None]
    u = np.linspace(0.0, 1.0, 13)[None, :]
    center = np.array([axis, eye + 17.0, -25.0])
    radial = unit((track - center) * np.array([1.0, 0.82, 1.0]))
    # Keep each root, splay the mid-lengths and let the tips change
    # direction very slightly. Avoid displacing an entire rigid shell.
    height = track[:, :, 1]
    feather = np.maximum(np.sin(u * np.pi), 0.0) ** 0.83
    height_offset = feather * (2.73 + 1.67 * np.sin(index * 2.19) + 1.22 * np.cos(index * 0.89))
    height_offset += ease((u - 0.48) / 0.5) * (1.33 + np.cos(index * 4.12))
    height_offset += 1.7 * feather * np.sin(5.1 * u + index * 0.86) ** 2
    height_offset *= ease((eye + 136.0 - height) / 12.0)
    p = track + height_offset[:, :, None] * radial
    x, y, z = track[:, -1].T
    # The forehead is a continuous support surface. Extend the nearest
    # clumps over the shell's perimeter, following the forehead's curvature.
    guide = np.full((352, 432), np.inf)
    for i in (0, 1):
        v, t, _ = head(actor, i)
        depth = zbuffer((v[:, :2] - [axis - 108.0, eye + 144.0]) * [2, -2], v[:, 2], t, guide.shape)[0]
        guide = np.minimum(guide, depth)
    guide = ndi.gaussian_filter(np.minimum(guide, 0.0), (7.0, 6.0))
    front = ease((-z - 81.0) / 27) * ease((eye + 107.0 - y) / 44.0)
    tip = (
        eye
        + 29.0
        + 4.0 * np.sin(x * 0.173 + 1.9)
        + 5.0 * np.sin(index[:, 0] * 0.943)
        + 2.7 * np.sin(index[:, 0] * 2.27)
    )
    diff = tip - y
    blend = ease((u - 0.41) / 0.62) * front[:, None]
    p[:, :, 1] += blend * diff[:, None]
    p[:, :, 0] += blend * (4.3 * np.cos(index * 0.723) + 3.7 * np.sin(u * 6.1 + index))
    c = (p[:, :, :2] - [axis - 108.0, eye + 144.0]) * [2, -2] - 0.5
    support = ndi.map_coordinates(guide, c.transpose(2, 0, 1)[::-1], order=1, mode="nearest")
    support -= 2.65 + 2.0 * np.sin(index * 0.843) + 1.1 * np.cos(index * 0.377) + 2.9 * feather
    p[:, :, 2] += ease((u - 0.46) / 0.48) * front[:, None] * (support - p[:, :, 2])
    side = ease((abs(x - axis) - 54) / 19) * ease((z + 84) / 32) * ease((-z + 40) / 31)
    p[:, :, 1] -= ease((u - 0.37) / 0.6) * side[:, None] * (8.9 + 6.6 * np.sin(index * 0.96))
    # At the root the strands converge. On the brow they fan into
    # small, uneven groups which soften the outline of the cap.
    width = 1.16 + (0.3 + 0.19 * np.sin(index * 0.868)) * feather
    width += (
        front[:, None]
        * (0.99 + 0.42 * np.sin(1.8 * index))
        * ease((u - 0.28) / 0.29)
        * ease((1.04 - u) / 0.20)
    )
    q = p[:, :, None, :] + (rows - track[:, :, None, :]) * width[:, :, None, None]
    q = q.reshape(-1, 3)
    constrain(original, part["indices"], q)
    part["POSITION"][:] = q / 1000
    part["NORMAL"][:] = unit(part["NORMAL"] * 0.48 + vertex_normals(q, part["indices"]) * 0.52)
    fiber(actor, part)


def fiber(actor, part):
    # The original alpha ended before the tips. Carry a few fine strands
    # through the full length of each existing ribbon in the same 128x64 slot.
    from io import BytesIO

    from PIL import Image

    slot = actor.source(part)
    w, h = Image.open(BytesIO(actor.g.image_bytes(slot))).size
    x, y = np.meshgrid(np.arange(w), np.linspace(0.0, 1.0, h))
    j = (
        np.sin(0.754 * x + 0.62 * y)
        + 0.58 * np.sin(2.22 * x - 0.38 * y)
        + 0.47 * np.cos(0.23 * x + 2.68 * y)
    )
    intensity = np.clip(22.0 + 5.1 * j + 2.4 * np.sin(0.41 * x + 2 * y), 12, 37)
    a = (163.0 + 57.0 * j) * ease(y / 0.19) * ease((1.015 - y + 0.045 * j) / 0.28)
    data = np.stack([intensity, intensity * 0.973, intensity * 1.083, a], axis=-1)
    out = BytesIO()
    Image.fromarray(np.clip(np.rint(data), 0, 255).astype("uint8")).save(out, "PNG", optimize=True)
    actor.changes[actor.doc["images"][slot]["bufferView"]] = out.getvalue()
