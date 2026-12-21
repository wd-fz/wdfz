"""Restore the skin underneath R02's separate metal spectacles.

Sample a narrow orthographic patch of the actual head. A Dirichlet solve
continues the neighbouring pigment under both projected rims. The patch is
only used in the material bake; the mesh still has one skin material.
"""

import numpy as np
from scipy import ndimage as ndi
from scipy import sparse
from scipy.sparse.linalg import spsolve
from scipy.spatial import cKDTree

from finish_mesh import bell, ease


def frame_path(actor):
    frame = actor.by_name("R02Glasses")["POSITION"].astype(float) * 1000
    parts = []
    u = np.arange(0.0, 1.0, 0.1)[None, :, None]
    for start, end in [(0, 288), (288, 576), (576, 620)]:
        v = frame[start:end].reshape(4, -1, 3).mean(0)
        if end <= 576:
            v = np.vstack([v, v[0]])
        parts.append(((1 - u) * v[:-1, None] + u * v[1:, None]).reshape(-1, 3))
    return cKDTree(np.vstack(parts)[:, :2])


def coverage(tree, x, y):
    a = abs(x + 5.5)
    d = tree.query(np.stack([x, y], axis=-1))[0]
    # The photograph's rims were slightly broader on the nose and at
    # the hinge. Protect both eyebrow arches and the wet line of the eye.
    bridge = 1 - ease((a - 11) / 8)
    bottom = ease((1587 - y) / 7)
    span = 2.47 + 1.4 * bottom + 1.63 * bridge
    mask = ease((span + 0.43 - d) / 1.1)
    nasal = ease((17.1 - a) / 5.8) * ease((y - 1582) / 9) * ease((1612 - y) / 5)
    hinge = ease((a - 43.0) / 6) * ease((69 - a) / 5) * ease((y - 1581) / 12) * ease((1614 - y) / 7)
    return np.maximum(np.maximum(nasal, hinge), mask)


def surface(actor, tex):
    from boy.raster import zbuffer

    skin = actor.by_name("Skin")
    v = skin["POSITION"].astype(float) * 1000
    f = skin["indices"]
    f = f[(v[f, 1].max(1) > 1565) & (v[f, 1].min(1) < 1624) & (v[f, 2].min(1) < -60)]
    step = 0.40
    origin = np.array([72.0, 1626.0])
    shape = (160, 390)
    uv = (origin - v[:, :2]) / step
    z, k, b = zbuffer(uv, v[:, 2], f, shape)
    coord = np.einsum("hwj,hwjk->hwk", b, skin["TEXCOORD_0"][f[k]]) * tex.shape[1::-1] - 0.5
    color = np.stack(
        [ndi.map_coordinates(l.T, coord.transpose(2, 0, 1), order=1) for l in tex.transpose(2, 0, 1)],
        axis=-1,
    ).astype(float)
    x, y = np.meshgrid(
        origin[0] - (np.arange(shape[1]) + 0.5) * step, origin[1] - (np.arange(shape[0]) + 0.5) * step
    )
    tree = frame_path(actor)
    select = (coverage(tree, x, y) > 0.01) & (z < -74)
    inside = ndi.binary_dilation(select, iterations=2) & (z < -69)
    ids = np.where(inside.ravel())[0]
    adj = ids[:, None] + np.array([-shape[1], -1, 1, shape[1]])
    indices = np.cumsum(inside) - 1
    opaque = inside.ravel()[adj]
    ii, jj = np.nonzero(opaque)
    system = sparse.eye(len(ids), format="csr") * 4.0 - sparse.csr_matrix(
        (np.ones(len(ii)), (ii, indices[adj[ii, jj]])), shape=(len(ids),) * 2
    )
    values = color.reshape(-1, 3)
    rhs = (values[adj] * (~opaque)[:, :, None]).sum(axis=1)
    values[ids] = spsolve(system, rhs)

    def apply(P, src):
        x, y, z = P[:, :3].T
        a = abs(x + 5.5)
        front = (z < -68) & (y > 1566) & (y < 1622) & (a < 68.5) & (P[:, 5] < 0.5)
        if not front.any():
            return
        xyz = P[front, :3]
        x, y, z = xyz.T
        mask = coverage(tree, x, y) * ease((-z - 68.0) / 10)
        st = ((origin - xyz[:, :2]) / step - 0.5).T[::-1]
        surface = np.stack(
            [ndi.map_coordinates(c, st, order=1) for c in color.transpose(2, 0, 1)], axis=1
        )
        grain = 1.53 * np.sin(13 * x + 4.37 * y + np.cos(z * 9.82)) + 0.91 * np.cos(
            0.7 * x + 0.33 * y + z
        )
        # Highlight the bridge under the upper bar.
        glow = 17.0 * bell(x, -5.5, 5.4) * bell(y, 1599, 8)
        surface += (grain + glow)[:, None]
        src[front] += mask[:, None] * (surface - src[front])

    return apply
