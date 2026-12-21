"""Delaminated lips and recessed lining at two short tears in the windbreaker."""

import itertools

import numpy as np
from hollow.rip import join
from pupils.shape import bell, unit


def inline(a, t):
    i = t.astype(int)
    return a[i] + (a[i + 1] - a[i]) * (t - i)[:, None]


def cut(item, sleeve, pattern=None, reverse=False):
    v, f, u, j, w = item
    if pattern is not None:
        col, row, begin, end, size, bias = pattern
    elif sleeve:
        col, row, begin, end = 37, 11, 23, 32
    else:
        col, row, begin, end = 69, 18, 57, 64
    center = np.arange(begin, end + 1) + col * row
    area = np.r_[center - col, center, center + col]
    chosen = np.isin(f, area).all(1)
    if chosen.sum() != 4 * (end - begin):
        raise ValueError("incomplete tear border")
    rows = end - begin
    at = np.arange(rows + 1.0)
    count = rows * (2 if sleeve else 3)
    steps = np.arange(1, count) * rows / count
    ids = np.arange(len(v), len(v) + 5 * len(steps)).reshape(5, -1)
    bands = np.c_[np.full(5, center[0]), ids, np.full(5, center[-1])]
    segments = np.linspace(0.0, rows, count + 1)
    faces = [f[~chosen], join(center - col, bands[0], at, segments)]
    for a, b in itertools.pairwise(bands):
        s = join(a, b, segments, segments)
        faces.append(s[(np.diff(np.sort(s), axis=1) != 0).all(1)])
    faces.append(join(bands[-1], center + col, segments, at))
    if reverse:
        faces[1:] = [panel[:, ::-1] for panel in faces[1:]]
    f = np.vstack(faces)
    along = steps / rows
    yaw = np.sin(3.72 * steps + 0.18) + 0.81 * np.sin(8.37 * steps - 0.74)
    if sleeve:
        yaw *= 0.62
    taper = np.sin(np.pi * along) ** 0.64

    def sample(a):
        return inline(a[center], steps)

    base = sample(v)
    tangent = unit(np.gradient(base, axis=0))
    across = unit(inline(v[center + col], steps) - inline(v[center - col], steps))
    outward = unit(np.cross(tangent, across))
    if reverse:
        outward *= -1.0
    if pattern is None and np.mean(outward[:, 2]) > 0.0:
        raise ValueError("inside-out tear")
    # Rip the seam on the bias. The longer flap on the chest hangs
    # from the lining with the largest drop just right of centre.
    if pattern is None:
        size = 3.61 if sleeve else 6.44
    height = size * (1.0 + 0.21 * yaw - 0.17 * np.cos(7.0 * along)) * taper
    sag = 1.04 * yaw + 1.13 * np.cos(5.3 * steps) + 1.53 * (along - 0.5)
    if sleeve:
        sag *= 0.69
    if pattern is not None:
        sag += bias * (along - 0.5) * taper
    elif not sleeve:
        sag += 4.25 * bell(along, 0.68, 0.19) - 2.41 * bell(along, 0.29, 0.14)
    backing = (4.87 if sleeve else 10.15) * taper
    fields = np.zeros((len(v), 2))
    pts = []
    uv = []
    marks = []
    for i, (rise, dist) in enumerate(
        [(-1.0, 2.67), (-0.67, -0.61), (0.0, -1.0), (0.73, -0.57), (1.0, 4.31)]
    ):
        r = (1.38 * yaw + dist) * taper if dist > 0 else dist * backing
        pts.append(base + across * (sag + height * rise)[:, None] + outward * r[:, None])
        tex = sample(u)
        tex[:, 1] += ((i - 2.0) * 0.21) * taper * (tex[:, 1] - inline(u[center - col], steps)[:, 1])
        uv.append(tex)
        marks.append(
            np.c_[
                np.full(len(steps), [0.31, 0.91, 1.0, 0.91, 0.31][i]),
                np.full(len(steps), float(i in [0, 4])),
            ]
        )
    item = (
        np.vstack([v, *pts]),
        f,
        np.vstack([u, *uv]),
        np.vstack([j] + [j[center[steps.round().astype(int)]]] * 5),
        np.vstack([w] + [sample(w)] * 5),
    )
    return item, np.vstack([fields, *marks]), ids[[0, -1]]
