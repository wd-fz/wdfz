"""Chart the individual teeth and lining separately in their original small atlas."""

from io import BytesIO

import numpy as np
from meshutil import adjacency
from PIL import Image
from scipy.sparse.csgraph import connected_components


def apply(a, occlusion=None):
    p = a.by_name("teeth_base")
    v = p["POSITION"].astype(float) * 1000
    t = p["indices"]
    _, g = connected_components(adjacency(t, len(v)))
    if not np.array_equal(np.bincount(g), [216] + [98] * 13):
        raise ValueError("dentition")
    w, h = 362, 257
    uv = p["TEXCOORD_0"]
    rows = (range(1, 7), range(7, 14))
    for r, teeth in enumerate(rows):
        for k, i in enumerate(teeth):
            m = g == i
            x, y, _ = v[m].T
            x = x - (0.05 if r == 0 else 0.21) * y
            span = np.column_stack([x, -y])
            uv[m] = (
                [k * 51 + 6, r * 92 + 7] + (span - span.min(0)) / np.ptp(span, axis=0) * [39, 78]
            ) / [w, h]
    m = g == 0
    q = v[m, :2] * [1.0, -1.0]
    uv[m] = ([9.0, 193.0] + (q - q.min(0)) / np.ptp(q, axis=0) * [343, 55]) / [w, h]
    if occlusion is None:
        return
    src = a.source(p)
    old = a.g.image_bytes(src)
    if Image.open(BytesIO(old)).size != (w, h):
        raise ValueError("dental atlas size")
    pix = np.zeros((h, w, 3))
    y, x = np.mgrid[:h, :w] + 0.5
    fold = 2.1 * np.sin(x * 0.114 + np.sin(y * 0.16)) + 0.98 * np.sin(x * 0.38 - y * 0.21)
    d = np.clip((y - 185.0) / 69.0, 0.0, 1.0)
    pix[:] = [26.0, 17.0, 19.0] + (fold * 0.46 + 7.0 * d**3)[:, :, None]
    for r, teeth in enumerate(rows):
        for k, i in enumerate(teeth):
            top = r * 92
            left = k * 51
            a0 = np.s_[top : top + 92, left : left + 51]
            u = (x[a0] - left - 25.5) / 19.5
            hgt = (y[a0] - top - 7.0) / 78.0
            f = hgt if r else 1.0 - hgt
            grain = np.cos(u * 37.0 + np.sin(f * 15.0) + i * 0.42) + np.sin(
                u * 22.0 + i * 12.0 - 0.76 * f
            )
            stain = np.sin(u * 8.0 + f * 6.1 + i) + 0.43 * np.cos(u * 13.0 + f * 8.9)
            side = np.clip(abs(u), 0.0, 1.0)
            bright = (
                79.0 - 9.0 * side**3 - 15.0 * f + 4.1 * np.cos(i * 7.0) + stain * 2.4 + grain * 0.8
            )
            bright += 4.0 * np.exp(-(((f - 0.12) / 0.092) ** 2))
            bright -= 2.0 * np.exp(-((f / 0.044) ** 2))
            bright *= 1.0 - 0.32 * max(0.0, (abs(k - 2.8) - 0.65) * 0.58)
            rgb = np.array([3.8, 0.87, -1.73]) + bright[:, :, None]
            gum = np.clip(
                (f - 0.56 + 0.05 * np.cos(3.6 * u) + 0.054 * np.sin(i * 6.9)) / 0.15,
                0.0,
                1.0,
            )
            rgb += (np.array([34.0, 24.0, 25.0]) + grain[:, :, None] - rgb) * gum[:, :, None]
            pix[a0] = np.maximum(rgb, 9.0)
    from boy.raster import zbuffer
    from scipy.ndimage import distance_transform_edt, gaussian_filter

    _, ids, b = zbuffer(uv * [w, h], v[:, 2], t, (h, w))
    valid = ids >= 0
    light = np.zeros((h, w))
    light[valid] = (b[valid] * occlusion[t[ids[valid]]]).sum(1)
    d, near = distance_transform_edt(~valid, return_indices=True)
    light = gaussian_filter(light[tuple(near)], 0.922)
    pix *= np.clip(1.28 - 0.8 * light, 0.53, 1.22)[:, :, None]
    data = BytesIO()
    Image.fromarray(np.rint(pix).astype(np.uint8)).save(data, format="PNG", optimize=True)
    if data.tell() > len(old):
        raise ValueError("dental budget")
    a.changes[a.doc["images"][src]["bufferView"]] = data.getvalue()
