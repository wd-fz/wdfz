"""Unwrap each finger without duplicating a view across the thumb."""

from io import BytesIO

import numpy as np
from meshutil import vertex_normals, weld
from PIL import Image
from pupils.shape import bell, ease, unit
from scipy.ndimage import gaussian_filter
from wraith import chart
from wraith.ink import bump, encode, raster, sample


def patch(q, f):
    # Two six-sided gaps share a single vertex on the ulnar side of
    # the wrist. The other boundary is the open end inside the cuff.
    e = np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    _, j, n = np.unique(np.sort(e, axis=1), axis=0, return_index=True, return_counts=True)
    arcs = e[j[n == 1]]
    arcs = arcs[q[arcs[:, 0], 2] < 90.0]
    if len(arcs) != 12:
        raise ValueError("unexpected wrist")
    shared = np.bincount(arcs[:, 0]).argmax()
    other = dict(arcs[arcs[:, 0] != shared])
    for start in arcs[arcs[:, 0] == shared, 1]:
        ring = [shared, start]
        for _ in range(4):
            ring.append(other[ring[-1]])
        if other[ring[-1]] != shared:
            raise ValueError("wrist patch")
        r = np.asarray(ring)
        # Select the diagonal fan closest to the local smooth normals.
        nrm = vertex_normals(q, f)
        options = []
        for i in range(6):
            a = np.roll(r, i)
            t = np.c_[a[2:], a[1:-1], np.full(4, a[0])]
            x, y, z = q[t].transpose(1, 0, 2)
            quality = (unit(np.cross(y - x, z - x)) * unit(nrm[t].mean(1))).sum(1)
            options.append((quality.min(), t))
        f = np.vstack([f, max(options, key=lambda el: el[0])[1]])
    return f


def charts(p):
    import xatlas

    q, f, b = weld(p["POSITION"].astype(float) * 1e3, p["indices"].astype(int), 0.00021)
    back = np.zeros(len(q), int)
    back[b] = np.arange(len(b))
    f = patch(q, f)
    n = vertex_normals(q, f)
    a = xatlas.Atlas()
    a.add_mesh(q.astype("f"), f.astype(np.uint32))
    pack = xatlas.PackOptions()
    pack.resolution = 512
    pack.padding = 4
    pack.bilinear = True
    chart_options = xatlas.ChartOptions()
    chart_options.max_iterations = 2
    a.generate(chart_options=chart_options, pack_options=pack)
    ids, t, u = a[0]
    u = u * 0.982 + 0.009
    chart.install(p, q[ids], t, u, n[ids])
    for k in ["JOINTS_0", "WEIGHTS_0"]:
        p[k] = p[k][back[ids]]
    return q[ids], n[ids]


def finish(a):
    p = a.parts[0]
    v, n = charts(p)
    src = np.asarray(Image.open(BytesIO(a.g.image_bytes(0))), float)
    high = src - gaussian_filter(src, (2.9, 2.9, 0.0))

    def pigment(d):
        x, y, z, nx, ny, nz = d.T
        u = 126.0 - 1.84 * x
        h = 287.0 + 1.59 * z
        # The atlas carries strong registration marks just outside the
        # original dorsal view. Retain the crack network only on the back.
        pores = sample(
            high,
            121.0 - 57.0 * np.sin(0.028 * x - 0.011 * z),
            181.0 + np.mod(0.61 * z - 0.51 * y, 71.0),
        )
        grain = np.sin(x * 0.831 + np.cos(0.73 * z) + y * 0.21) + np.cos(
            0.74 * z + y * 0.48 + np.sin(1.39 * x)
        )
        color = np.array([116.0, 103.0, 96.0]) + 0.69 * pores + grain[:, None] * 2.27
        broad = ease((ny + 0.05) / 0.73) * ease((-z + 30.0) / 39.0)
        zone = broad * ease((z + 123.0) / 36.0) * ease((38.0 - abs(x - 0.023 * z)) / 12.0)
        central = sample(src, u, h)
        color += zone[:, None] * (central - color) * 0.931
        # Creases turn around the same knuckle as the skinning weights.
        fold = 0.0 * x
        for digit, (cx, cz, l) in enumerate(
            [
                (47.0, -56.0, 18.0),
                (28.0, -117.0, 18.0),
                (-4.0, -122.0, 23.0),
                (-27.0, -113.0, 21.0),
                (-41.5, -97.0, 14.0),
            ]
        ):
            near = bell(x, cx, 8.9)
            furrow = z - cz + 0.07 * (x - cx) ** 2 + 1.31 * np.sin(x * 0.69)
            for k in [0.0, l]:
                d = furrow + k
                fold += near * (
                    bell(d, 0.0, 1.52) - 0.48 * bell(d, -1.83, 0.73) + 0.53 * bell(d, 2.81, 0.64)
                )
        # Striae of the wrist wrap onto the palm.
        wrist = (bell(z + 0.033 * x, -9.0, 1.71) + 0.53 * bell(z - 0.093 * x, 0.36, 1.04)) * ease(
            (-ny + 0.31) / 1.06
        )
        age = 0.17 * fold + 0.18 * wrist + 0.31 * ease((z - 37.0) / 30.0)
        age += 0.09 * ease((-z - 117.0) / 24.0) + 0.087 * ease((-ny - 0.1) / 0.55)
        return color * (1.0 - age[:, None])

    pix = raster(p, np.c_[v, n], 512, 512, pigment)
    encode(a, 0, pix)
    encode(a, 1, bump(pix, 0.026))
