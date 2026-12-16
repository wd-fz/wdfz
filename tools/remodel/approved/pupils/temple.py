"""R05 schoolgirl. Solid temple sweeps and a shoulder braid on the existing animation rig."""

import numpy as np
from finish_mesh import ease, unit
from meshutil import vertex_normals
from portrait.sportswear import surface
from scipy.interpolate import PchipInterpolator

from .combing import fibres, surface_p


def separate(paths, widths):
    # Treat each pair of nearby spans as two tapered capsules. Work on
    # centre lines before sweeping the four corners of each lock.
    from scipy.ndimage import gaussian_filter1d
    from scipy.spatial import cKDTree

    offsets = np.cumsum([0] + [p.shape[0] * p.shape[1] for p in paths])
    points = np.concatenate([p.reshape(-1, 3) for p in paths])
    radius = np.concatenate([w.ravel() for w in widths])
    root = np.zeros(len(points), bool)
    for start, path in zip(offsets, paths):
        root[start + np.arange(len(path)) * path.shape[1]] = True
    label = np.cumsum(root)
    start = np.where(~root[1:])[0]
    mid = 0.5 * (points[start] + points[start + 1])
    edges = np.linalg.norm(np.diff(points, axis=0)[start], axis=1)
    a, b = cKDTree(mid).query_pairs(edges.max() + 6.0, output_type="ndarray").T
    valid = (label[start[a]] != label[start[b]]) & (
        np.linalg.norm(mid[a] - mid[b], axis=1) < 0.5 * (edges[a] + edges[b]) + 6.0
    )
    i, j = start[a[valid]], start[b[valid]]

    def dot(x, y):
        return np.einsum("ij,ij->i", x, y)

    for _ in range(32):
        leg = np.diff(points, axis=0)
        d = points[i] - points[j]
        u, v = leg[i], leg[j]
        xx, xy, yy = dot(u, u), dot(u, v), dot(v, v)
        dx, dy = dot(d, u), dot(d, v)
        s = np.clip((xy * dy - yy * dx) / np.maximum(xx * yy - xy**2, 1.0e-12), 0.0, 1.0)
        t = np.clip((dy + xy * s) / yy, 0.0, 1.0)
        s = np.clip((xy * t - dx) / xx, 0.0, 1.0)
        gap = d + s[:, None] * u - t[:, None] * v
        length = np.sqrt(dot(gap, gap))
        R = (
            radius[i]
            + radius[j]
            + s * (radius[i + 1] - radius[i])
            + t * (radius[j + 1] - radius[j])
            + 0.13
        )
        hit = R > length
        if not np.any(hit):
            break
        shift = np.zeros_like(points)
        step = 0.49 * unit(gap[hit]) * np.minimum((R - length)[hit, None], 0.66)
        for row, frac, move in [(i, s, step), (j, t, -step)]:
            sm = frac[hit, None]
            np.add.at(shift, row[hit], move * (1.0 - sm))
            np.add.at(shift, row[hit] + 1, move * sm)
        for start, end, path in zip(offsets, offsets[1:], paths):
            chunk = shift[start:end].reshape(path.shape)
            chunk[:] = gaussian_filter1d(chunk, 0.77, axis=1)
        points += shift
    return [points[i:j].reshape(p.shape) for p, i, j in zip(paths, offsets, offsets[1:])]


def temple(sign, count, steps, rng):
    index = np.arange(count)
    group = index // 7
    h = (index + 0.5 + rng.uniform(-0.08, 0.08, count)) / count
    u = np.linspace(0.0, 1.0, steps)[None, :]
    phase = rng.uniform(-0.34, 0.34, count) + 0.76 * group
    loose = rng.uniform(-4.0, 3.0, count)
    if steps == 18:
        angle = 7.0 + 30.0 * h
        anchor = surface_p(sign * angle, 0.18 + 0.057 * h)
        anchor[:, 2] += 2.2
        guide = [
            [24.0 + 30.0 * h, 1638.0 - 21.0 * h, -127.0 + 12.0 * h**1.73],
            [35.0 + 28.0 * h, 1615.0 - 19.0 * h, -135.0 + 18.0 * h**1.64],
            [41.0 + 28.0 * h, 1581.0 - 20.0 * h, -135.0 + 24.0 * h**1.52],
            [46.0 + 27.0 * h, 1543.0 - 17.0 * h, -129.0 + 27.0 * h**1.41],
            [46.0 + 24.0 * h + group, 1513.0 - 9.0 * h, -123.0 + 29.0 * h**1.22],
            [
                41.0 + 21.0 * h + group * 1.4,
                1476.0 + 18.0 * np.sin(7.0 * h + sign) + loose,
                -111.0 + 29.0 * h,
            ],
        ]
    else:
        angle = 47.0 + 23.0 * h
        anchor = surface_p(sign * angle, 0.153 + 0.08 * h)
        anchor[:, 0] -= 2.4 * sign
        guide = [
            [68.0 + 9.0 * h, 1614.0 - 14.0 * h, -103.0 + 32.0 * h],
            [73.0 + 8.5 * h, 1596.0 - 9.0 * h, -101.0 + 32.0 * h],
            [74.0 + 8.5 * h, 1565.0 - 6.0 * h, -99.0 + 32.0 * h],
            [70.0 + 10.0 * h, 1538.0 - 2.0 * h, -97.0 + 31.0 * h],
            [67.0 + 11.0 * h, 1514.0 + 2.0 * h, -92.0 + 29.0 * h],
            [52.0 + 12.0 * h, 1472.0 + 20.0 * np.sin(6.0 * h + sign) + loose, -89.0 + 28.0 * h],
        ]
    stations = np.transpose(guide, (0, 2, 1))
    stations[:, :, 0] *= sign
    path = PchipInterpolator(
        [0, 0.093, 0.218, 0.423, 0.628, 0.792, 1.0],
        np.concatenate([anchor[None], stations], axis=0),
    )(u[0]).transpose(1, 0, 2)
    air = np.sin(u * np.pi) ** 0.82
    path[:, :, 0] += sign * air * (2.42 * np.sin(7.3 * u + phase[:, None] + 0.22 * sign))
    path[:, :, 2] += air * (loose[:, None] * 0.29 + 1.54 * np.sin(9.44 * u + phase[:, None]))
    bend = np.sin(3.33 * u + 1.22 * phase[:, None] - 0.63 * sign)
    if steps == 18:
        # A few of the inner locks turn towards the cheek as separate tufts.
        air = np.sin(np.pi * u) ** 1.14
        roll = 3.46 * np.sin(8.8 * u + 0.5 * sign + phase[:, None] * 1.63) + 0.27 * loose[:, None]
        path[:, :, 0] += sign * air * roll
        path[:, :, 2] -= air * (3.57 + 0.82 * roll)
        angle = 1.29 * group[:, None] + 0.49 * sign
        path[:, :, 0] += sign * (2.83 * np.sin(5.0 * u + angle) + 1.15 * loose[:, None]) * u**1.32
        path[:, :, 2] += 4.6 * (np.sin(6.87 * u + angle) - 0.28) * air
        path[:, :, 1] += u**2 * (4.18 * loose[:, None] - 7.0 * np.sin(angle))
    else:
        path[:, :, 0] += sign * air * (5.67 * bend + loose[:, None])
        path[:, :, 2] += 5.2 * air * np.sin(6.0 * u + phase[:, None] + 0.39 * sign)
    take = ease((1518.0 - path[:, :, 1]) / 59.0)
    path[:, :, 1] += take * (13.5 + 15.0 * h[:, None] if steps == 18 else 32.0)
    path[:, :, 2] -= take * (15.6 if steps == 18 else 7.6)
    # Her reading and bandaging poses dip towards the right lapel.
    if sign > 0 and steps == 18:
        lift = ease((1535.0 - path[:, :, 1]) / 68.0) * ease((h[:, None] - 0.08) / 0.237)
        path[:, :, 1] += lift * 14.8
        path[:, :, 2] -= lift * 3.86
    # Redistribute arc length so a short, curved tip does not collapse into one span.
    for row in path:
        d = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(row, axis=0), axis=1))]
        row[:] = PchipInterpolator(d / d[-1], row)(u[0])
    return path


def wisps(a):
    p = a.by_name("R05_Flyaways")
    rng = np.random.default_rng(316)
    for k, sign in enumerate([-1.0, 1.0]):
        start = k * 2856
        paths = []
        widths = []
        spans = []
        for count, steps in [(28, 18), (14, 15)]:
            span = count * steps * 4
            mask = slice(start, start + span)
            start += span
            path = temple(sign, count, steps, rng)
            orig = p["POSITION"][mask].reshape(count, steps, 4, 3).astype(float) * 1000.0
            radius = np.linalg.norm(orig[:, :, 0] - orig[:, :, 2], axis=2) * 0.5
            paths.append(path)
            widths.append(radius)
            spans.append(mask)
        for path, radius, mask in zip(separate(paths, widths), widths, spans):
            span = mask.stop - mask.start
            normal = unit(path - [-0.8, 1580.0, -36.0])
            curl, n = fibres(path, normal, radius, 0.54)
            p["POSITION"][mask] = curl.reshape(-1, 3) * 0.001
            surface(
                p,
                mask,
                unit(0.74 * n[:, :, None] + 0.26 * unit(curl - path[:, :, None])).reshape(-1, 3),
                np.ones(span),
            )


def plait(actor):
    p = actor.by_name("R05_Braid")
    v = p["POSITION"].astype(float) * 1000.0
    t = p["indices"]
    u = np.arange(147)
    # Each of the three main locks shares stations with two fine ridges.
    # The ties and loose ends inherit the same displacement at their roots.
    path = np.tile(np.r_[np.repeat(u, 8), np.tile(np.repeat(u, 4), 2)], 3)
    ties = np.repeat(
        (np.array([0.084, 0.88])[:, None] + np.linspace(-0.012, 0.012, 6)).ravel() * 146.0 / 0.887,
        16,
    )
    index = np.r_[path, ties, np.full(960, 146.0)]
    stations = [0.0, 8.0, 16.0, 31.0, 44.0, 54.0, 64.0, 76.0, 90.0, 103.0, 115.0, 129.0, 146.0]
    offsets = [
        [0.0, 1.0, 13.4],
        [0.0, 1.0, 5.4],
        [-0.4, 0.0, 1.2],
        [-3.0, -3.0, 0.0],
        [-9.0, -6.0, 0.0],
        [-14.0, -6.0, 0.0],
        [-19.0, -4.0, 0.0],
        [-24.0, -3.0, 0.0],
        [-24.0, -3.0, -0.88],
        [-22.0, -1.0, -2.0],
        [-18.0, 0.3, -3.0],
        [-9.0, 0.0, 2.0],
        [-1.0, 0.0, 5.0],
    ]
    # Lift the tie clear of the skull, then follow the new collar and piping.
    shift = PchipInterpolator(stations, offsets)(index)
    shift[:, 1] -= PchipInterpolator(
        [0, 25, 42, 53, 71, 87, 102, 116, 146], [0, 1.9, 10.6, 10.4, 11.3, 10.9, 8.4, 7.5, 0.0]
    )(index)
    shift[:, 2] += PchipInterpolator([0, 81, 113, 133, 146], [0, 0, 3.2, 8.6, 7.4])(index)
    q = v + shift
    n = unit(p["NORMAL"].astype(float) + vertex_normals(q, t) - vertex_normals(v, t))
    p["POSITION"][:] = q * 0.001
    surface(p, slice(None), n, np.ones(len(v)))
