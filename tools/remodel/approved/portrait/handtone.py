"""Match R01–03 palms to the portrait without changing the atlas layout.

Bake short-range occlusion on the finished hands. Keep every other UV
island intact, including any adjacent face and costume UVs.
"""

import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from boy.raster import silhouette, zbuffer
from finish_mesh import bell, ease
from meshutil import vertex_normals
from scipy.ndimage import distance_transform_edt, gaussian_filter, maximum_filter

from .sportswear import partslist


def palm(actor):
    _, _, _, v, T, b, g = partslist(actor, "Skin")
    region = np.bincount(g)[g] == (2049 if actor.role == "qiao" else 1689)
    idx = np.cumsum(region) - 1
    if region.sum() not in [4098, 3378]:
        raise ValueError("unexpected palm chart")
    return v[region], idx[T[region[T].all(1)]], region[b], idx[b]


def tone(P, src, r):
    x, y, z, nx, ny, nz, ao = P.T
    s = np.sign(x)
    wrist = {"lin": 868.0, "shen": 859.0, "qiao": 896.0}[r]
    v = wrist - y
    hand = ease((v + 44.0) / 57.0)
    # Old colour includes the occlusion from a different pose. Limit
    # its contrast; rebuild crevices in the actual bind geometry.
    base = src @ np.array([0.28, 0.56, 0.16])
    mean = {"lin": 86.0, "shen": 77.0, "qiao": 108.0}[r]
    detail = 35.0 * np.tanh((base - mean) / 66.0)
    grain = np.sin(2.18 * x - 1.74 * z + 1.33 * y) * 0.82 + np.sin(3.0 * z + 2.7 * y) * 0.56
    hollow = np.clip(ao, 0.0, 0.75)
    palm = np.clip(-s * nx + 0.06, 0.0, 1.0) * hand
    knuckles = bell(v, 82.0, 18.0) * hand * ease((s * nx + 0.24) / 0.8)
    skin = np.array(
        {
            "lin": [151.0, 117.0, 104.0],
            "shen": [149.0, 117.0, 100.0],
            "qiao": [154.0, 118.0, 102.0],
        }[r]
    ) + np.zeros_like(src)
    warm = hand * (0.4 + 0.55 * knuckles + 0.43 * palm + 0.4 * bell(v, 136.0, 18.0))
    skin += warm[:, None] * np.array([7.8, 0.3, 3.2]) + palm[:, None] * [4.0, 4.0, 3.0]
    skin += 0.19 * (src - base[:, None] - [18.0, -4.0, -10.0])
    skin += (grain + detail * 0.82)[:, None]
    skin *= (1.0 - 0.23 * ease((y - 1130.0) / 79.0) - 0.57 * hollow)[:, None]
    return np.clip(np.rint(skin), 0, 255).astype("uint8")


def bake(v, t, n):
    with TemporaryDirectory() as temp:
        path = Path(temp) / "hands.npz"
        np.savez(path, v=v, t=t, n=n)
        subprocess.run(
            [
                "blender",
                "--background",
                "--factory-startup",
                "-t",
                "2",
                "--python-exit-code",
                "1",
                "--python",
                str(Path(__file__).with_name("sculpt.py")),
                "--",
                "palms",
                str(path),
            ],
            check=True,
        )
        return np.load(path.with_suffix(".npy"))


def shade(actor, surface):
    p = actor.by_name("Skin")
    v, t, arm, b = palm(actor)
    h, w = surface.shape[:2]
    uv = p["TEXCOORD_0"] * [w, h]
    faces = p["indices"]
    use = arm[faces].all(1)
    tri = faces[use]
    _, ids, bary = zbuffer(uv, np.zeros(len(arm)), tri, (h, w))
    other = silhouette(uv, faces[~use], (h, w), sub=1) > 0
    for m in actor.parts:
        if m is not p and actor.source(p) == actor.source(m):
            other |= silhouette(m["TEXCOORD_0"] * [w, h], m["indices"], (h, w), sub=1) > 0
    inside = (ids >= 0) & ~other
    if not inside.any():
        raise ValueError("empty palm mask")
    n = vertex_normals(v, t)
    attrib = np.c_[v, n, bake(v, t, n)][b]
    xyz = np.einsum("ij,ijk->ik", bary[inside], attrib[tri[ids[inside]]])
    prior = surface.copy()
    surface[inside] = tone(xyz, surface[inside].astype(float), actor.role)
    dist, ref = distance_transform_edt(~inside, return_indices=True)
    grow = (dist < 7.5) & ~inside & ~other
    surface[grow] = surface[tuple(ref[:, grow])]

    protect(surface, prior, inside, dist, other)
    return prior, other


def blocks(mask, width):
    h, w = mask.shape
    occupied = mask.reshape(h // width, width, w // width, width).any(axis=(1, 3))
    return occupied.repeat(width, axis=0).repeat(width, axis=1)


def protect(surface, prior, inside, dist, other):
    """Keep the original 4:2:0 JPEG coefficients on every other UV island.

    One luma block spans eight pixels. One chroma block spans sixteen,
    and the decoder interpolates chroma at the edge. Limiting the latter
    to equal RGB shifts lets the fingers retain their own luminance even
    when a corner shares chroma with a nearby face or costume.
    """
    gap = distance_transform_edt(~other)
    if np.min(gap[inside]) < 5.0:
        raise ValueError("palm padding reaches another chart")
    chroma = blocks(maximum_filter(other, size=3), 16)
    luma = blocks(other, 8)
    if np.any(luma & inside):
        raise ValueError("palm shares luma with another chart")
    edge = ease((8.0 - dist) / 6.0) * ease(gap / 5.0)
    q = np.rint(prior + edge[:, :, None] * (surface.astype(float) - prior)).astype("float32")
    # Noise reduction applies only outside the charts and their bleed.
    pad = ease((np.minimum(gap, dist) - 5.5) / 6.0)
    q += pad[:, :, None] * (gaussian_filter(q, (1.8, 1.8, 0)) - q)
    surface[:] = np.rint(q).astype("uint8")
    shared = chroma & ~luma
    src = prior[shared].astype(np.int32)
    dy = np.rint((q[shared] - src) @ np.array([0.299, 0.587, 0.114]))
    surface[shared] = src + np.clip(dy, -src.min(axis=1), 255 - src.max(axis=1))[:, None]
    surface[luma] = prior[luma]
