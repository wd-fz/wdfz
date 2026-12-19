"""Pack all of X02's skin into the original 1024px sheet."""

import numpy as np
from meshutil import vertex_normals
from wraith.chart import divide, fit, orient, planar

from .grimace import SEGMENTS


def sections(v, t, n, last):
    # Avoid running a cheek seam through the corner of the mouth.
    start = n + 2 * SEGMENTS
    end = n + last * SEGMENTS
    for side, ids, p, f, target in divide(v, t, start + SEGMENTS):
        q = planar(p, f, target, 0.0035)
        if np.any(orient(q, f) <= 0.0):
            raise ValueError("X02 face UV inversion")
        rect = {
            0: (832.0, 192.0, 8.0, 760.0),
            1: (177.0, 8.0, 8.0, 627.0),
            -1: (1016.0, 847.0, 8.0, 627.0),
        }
        yield ids, f, fit(q, *rect[side])
    # Cut along the pinched end of the smile and unroll the lip. Use
    # longitudinal distance so the mouth corners keep enough resolution.
    band = t[(t.min(1) >= start) & (t.max(1) < end + SEGMENTS)] - start
    row, x = np.divmod(band, SEGMENTS)
    x[(np.ptp(x, axis=1) > 1)[:, None] & (x == 0)] = SEGMENTS
    f = row * (SEGMENTS + 1) + x
    grid = np.arange(start, end + SEGMENTS).reshape(-1, SEGMENTS)
    idx = np.c_[grid, grid[:, 0]]
    q = v[idx]
    widths = np.linalg.norm(np.diff(q, axis=1), axis=2).mean(0)
    depth = np.linalg.norm(np.diff(q, axis=0), axis=2).mean(1)
    along = np.cumsum(np.r_[0.0, widths + 0.36 * widths.mean()])
    inward = np.cumsum(np.r_[0.0, depth + 0.87 * depth.mean()])
    uv = np.stack(np.meshgrid(along, inward), axis=-1).reshape(-1, 2)
    yield idx.ravel(), f, fit(uv, 8.0, 1016.0, 777.0, 1016.0)
    f = t[t.min(1) >= end] - end
    p = v[end:]
    uv = planar(p, f, p[:, :2] * [1.0, -1.0], 0.002)
    if np.any(orient(uv, f) <= 0.0):
        raise ValueError("X02 throat fold")
    yield end + np.arange(len(p)), f, fit(uv, 177.0, 8.0, 644.0, 759.0)


def maps(v, t, n, layers=24, last=15):
    normal = vertex_normals(v, t)
    ring = np.zeros(len(v))
    ring[n:-1] = np.repeat(np.arange(1.0, layers+1.0), SEGMENTS)
    ring[-1] = layers+1.0
    ids = []
    tris = []
    uv = []
    for sample, f, coords in sections(v, t, n, last):
        tris.append(f + sum(map(len, ids)))
        ids.append(sample)
        uv.append(coords)
    b = np.concatenate(ids)
    f = np.vstack(tris)
    coord = np.vstack(uv)
    if len(f) != len(t) or len(b) > 5398 or np.any(abs(orient(coord, f)) < 1e-5):
        raise ValueError("X02 skin budget / chart")
    if not np.array_equal(np.sort(np.ravel(b[f])), np.sort(t.ravel())):
        raise ValueError("lost skin triangles")
    return v[b], f, coord / 1024.0, normal[b], ring[b]
