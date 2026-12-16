"""Reduce sweeps, loose hair, plaits and garment piping along curved sections.

A generic edge collapse destroys the narrow rings long before it captures the
bend at a loose tip. These parts stay tubular at the shared classroom budget.
"""

from itertools import combinations

import numpy as np
from finish_mesh import ease, unit
from scipy.spatial.transform import Rotation

from .row_pose import Part
from .row_trim import corner, quads


def bank(s, count, steps, sides, keep, starts, cut, base=0):
    stack = np.arange(base, base + count * steps * sides).reshape(count, steps, sides)
    out = []
    for i in starts:
        tube = stack[i]
        pick = corner(s.v[tube].reshape(steps, -1), keep)
        out.append(tube[pick][:, cut])
    return out


BANKS = {
    "cord": (2, 72, 6, 31, range(2), [0, 2, 4]),
    "coil": (2, 149, 5, 36, range(2), [0, 2, 4]),
    "stem": (2, 6, 6, 4, range(2), [0, 2, 4]),
    "zip": (2, 19, 6, 14, range(2), [0, 2, 4]),
    "sweep": (128, 17, 4, 9, range(1, 128, 4), range(4)),
    "plait": (3, 147, 8, 66, range(3), [0, 1, 2, 4, 5, 6]),
    "tail": (30, 8, 4, 5, range(0, 30, 2), range(4)),
    "tie": (2, 6, 16, 4, range(2), range(0, 16, 2)),
}
# (number of strands, vertices in each cross section)
TUBES = {k: (len(cfg[4]), len(cfg[5])) for k, cfg in BANKS.items()}
TUBES.update({"flyaways": (40, 4), "fringe": (96, 3), "tape": (2, 4)})


def simplify(s, k):
    runs = []
    if k == "flyaways":
        for off in [0, 2856]:
            for total, length, count, start in [(28, 18, 14, off), (14, 15, 6, off + 2016)]:
                use = np.rint(np.linspace(0, total - 1, count)).astype(int)
                runs.extend(bank(s, total, length, 4, 7, use, range(4), start))
    else:
        runs = bank(s, *BANKS[k])
    t = quads(np.array(runs), k in {"sweep", "plait", "tail", "tie", "flyaways"})
    idx, remapped = np.unique(t, return_inverse=True)
    part = s.take(idx, remapped)
    if k == "flyaways":
        # Match the coverage of the moving actor's translucent locks with a
        # tapered opaque section. No alpha sorting or extra draw in the rows.
        v = part.v.reshape(-1, 7, 4, 3)
        c = v.mean(2, keepdims=True)
        u = np.linspace(0.0, 1.0, 7)
        width = np.interp(u, [0.0, 0.29, 0.60, 0.86, 1.0], [0.81, 0.66, 0.51, 0.29, 0.13])
        v[:] = c + (v - c) * (width * np.linspace(1.048, 1.43, 7))[None, :, None, None]
    return part


FRINGE = [(175, 8, 34), (69, 8, 15), (96, 9, 37), (28, 7, 10)]


def exposure(f, head, cap):
    from boy.raster import zbuffer

    # Estimate visible area from the entire arc, accounting for the other locks.
    ids = np.concatenate([np.full(count, steps) for count, steps, _ in FRINGE])
    group = np.repeat(np.arange(len(ids)), ids * 4)
    labels = group[f.t[:, 0]]
    v = np.vstack([f.v, head.v, cap.v]) - [0.0, 1291.0, -178.0]
    t = np.vstack([f.t, head.t + len(f.v), cap.t + len(f.v) + len(head.v)])
    score = np.zeros(len(ids))
    for angle in (-150, -95, -78, -45, -22, 0, 22, 45, 78, 95, 150):
        x, y, z = Rotation.from_euler("yx", [angle, 5.0], degrees=True).apply(v).T
        _, index, _ = zbuffer(np.c_[x, y] * 2.1 + 338.0, z, t, (676, 676))
        pick = (index >= 0) & (index < len(f.t))
        hits = np.bincount(labels[index[pick]], minlength=len(ids))
        score += hits * (2.4 if abs(angle) < 50 else 1.0)
    return score


def rings(s, idx):
    """An ellipse sampled at three angles leaves room for five longitudinal rings."""
    src = s.v[idx]
    x = src.mean(-2)
    width = (src[..., 0, :] - src[..., 2, :]) * 0.5
    depth = (src[..., 1, :] - src[..., 3, :]) * 0.5
    phase = np.deg2rad([0.0, 120.0, 240.0])
    tri = x[..., None, :] + 1.05 * (
        np.cos(phase)[:, None] * width[..., None, :]
        + np.sin(phase)[:, None] * depth[..., None, :] * 1.28
    )
    mid = unit(s.normals[idx].mean(-2))[:, :, None, :]
    radial = unit(tri - x[:, :, None])
    normals = unit(0.75 * mid + 0.41 * radial)
    uv = s.uv[idx][:, :, [0, 1, 3]].reshape(-1, 2)
    k = np.arange(tri.size // 3).reshape(*tri.shape[:-1])
    return Part(s.mat, tri.reshape(-1, 3), quads(k, True), normals.reshape(-1, 3), uv)


def radial_cos(v, t, sides):
    center = v.reshape(-1, sides, 3).mean(1)
    d = unit((v[t] - center[t // sides]).mean(1))
    a, b, c = v[t].transpose(1, 0, 2)
    return (d * unit(np.cross(b - a, c - a))).sum(1)


def spans(s, steps, stack):
    # Consider all legal middle rings. Penalise folds and maximum curve error.
    choices = np.array([(0, *mid, steps - 1) for mid in combinations(range(1, steps - 1), 3)])
    q = rings(s, stack[:, choices].reshape(-1, 5, 4))
    val = radial_cos(q.v, q.t, 3).reshape(len(stack), len(choices), -1).min(2)
    w = np.arange(steps)
    proj = np.stack(
        [np.stack([np.interp(w, ids, axis) for axis in np.eye(5)], 1) for ids in choices]
    )
    pred = np.einsum("rst,nrtjk->nrsjk", proj, s.v[stack[:, choices]])
    e = np.linalg.norm(s.v[stack][:, None] - pred, axis=-1).max(3)
    scores = e.max(2) + 0.32 * e.mean(2) + np.maximum(0.0, 0.24 - val) * 40.0
    ix = scores.argmin(1)
    return stack[np.arange(len(stack))[:, None], choices[ix]], val[np.arange(len(stack)), ix]


def groom(s, head, cap):
    score = exposure(s, head, cap)
    base = start = 0
    runs = []
    for count, steps, take in FRINGE:
        stack = np.arange(base, base + count * steps * 4).reshape(count, steps, 4)
        strands, cosine = spans(s, steps, stack)
        # Prefer visible locks with tips far from those already retained.
        pts = s.v[stack][:, steps // 2 :].mean(2).reshape(count, -1)
        dist = np.linalg.norm(pts[:, None] - pts, axis=2) / np.sqrt(steps - steps // 2)
        strength = score[start : start + count] ** 0.67
        gap = np.full(count, 45.0)
        use = []
        for _ in range(take):
            value = strength * (np.minimum(gap / 37.0, 1.0) + 0.09)
            value[cosine < 0.161] = -2.0
            value[use] = -1.0
            index = int(np.argmax(value))
            if value[index] < 0:
                raise ValueError("No legal section for next lock")
            use.append(index)
            gap = np.minimum(gap, dist[index])
        runs.extend(strands[sorted(use)])
        base += count * steps * 4
        start += count
    p = rings(s, np.array(runs))
    # Round the exposed crest in profile, leaving the roots and tips in place.
    v = p.v.reshape(-1, 5, 3, 3)
    center = v.mean(2)
    mid = center[:, 1:-1]
    delta = 0.5 * (center[:, :-2] + center[:, 2:]) - mid
    edge = ease((-mid[:, :, 2] - 302.0) / 14.0)
    target = -312.0 + 0.0066 * (mid[:, :, 1] - 1281.0) ** 2
    move = np.maximum(0.0, target - mid[:, :, 2])
    v[:, 1:-1, :, 2] += (np.minimum(move, 0.62 * np.maximum(0.0, delta[:, :, 2])) * edge)[
        :, :, None
    ]
    return p
