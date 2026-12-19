"""R05. Unfold and pin the 199-point worn patch to the moving forearm."""

import numpy as np
from finish_mesh import bell, ease


def fit_fray(actor):
    from meshutil import vertex_normals
    from portrait.sportswear import prune, surface
    from portrait.xu_action import bind

    from pupils.parts import piece

    cloth, v, t, reg, b = piece(actor, "R05_casualsuit", 4910)
    w = np.zeros((len(v), 23))
    w[b] = (np.eye(23)[cloth["JOINTS_0"][reg]] * cloth["WEIGHTS_0"][reg][:, :, None]).sum(1)
    tear = actor.by_name("R05_FrayedSleeve")
    uv = tear["TEXCOORD_0"].astype(float) * [56.0, 54.0]
    idx = tear["indices"]
    # Recover a single star-shaped fan from the jagged, re-entrant traced boundary.
    s = uv[-33:] - uv[0]
    theta = np.unwrap(np.arctan2(s[:, 1], s[:, 0]))
    ideal = theta[0] + np.arange(33) * 2.0 * np.pi / 33.0
    angle = 0.70 * theta + 0.30 * ideal
    for _ in range(4):
        angle = 0.70 * angle + 0.15 * (
            np.r_[angle[-1] - 2.0 * np.pi, angle[:-1]] + np.r_[angle[1:], angle[0] + 2.0 * np.pi]
        )
    radii = np.linalg.norm(s, axis=1)
    radii = 0.79 * radii + 0.105 * (np.roll(radii, 1) + np.roll(radii, -1))
    # Correct the original reversed faces while preserving each triangle's vertices.
    direction = np.column_stack([np.cos(angle), np.sin(angle)])
    circle = np.vstack([np.zeros(2), np.vstack([direction * i for i in range(1, 7)])])
    f0, f1, f2 = circle[idx].transpose(1, 0, 2)
    a = f1 - f0
    c = f2 - f0
    wrong = a[:, 0] * c[:, 1] > a[:, 1] * c[:, 0]
    if np.sum(wrong) != 32:
        raise ValueError("unexpected cuff winding")
    idx[wrong] = idx[wrong, ::-1]
    scale = np.array([0.24, 0.44, 0.63, 0.755, 0.887, 1.0])
    rim = direction * radii[:, None]
    offset = np.vstack([np.zeros(2), np.vstack([rim * i for i in scale])])
    # Polar rays through the right sleeve, from inside the elbow.
    y = 1087.0 - offset[:, 1] * 1.96
    phi = 0.828 - offset[:, 0] * 0.044
    rays = np.column_stack([-np.cos(phi), np.zeros(len(phi)), -np.sin(phi)])
    root = np.column_stack([np.full(len(phi), -211.0), y, -16.0 + 0.108 * (y - 1087.0)])
    tr = t[(v[t, 0].max(1) < -146.0) & (v[t, 1].max(1) > y.min()) & (v[t, 1].min(1) < y.max())]
    a, b, c = v[tr].transpose(1, 0, 2)
    u = b - a
    v = c - a
    n = np.cross(u, v)
    den = rays @ n.T
    depth = np.einsum("ijl,jl->ij", a[None] - root[:, None], n) / np.where(
        abs(den) > 0.00001, den, 1.0
    )
    pt = depth[:, :, None] * rays[:, None] + root[:, None]
    normal = n / np.maximum(1.0e-14, (n * n).sum(1))[:, None]

    def inside(a, b):
        return np.einsum("ijl,jl->ij", np.cross(a - pt, b - pt), normal)

    bar = np.stack([inside(b, c), inside(c, a), inside(a, b)], axis=2)
    depth[(bar.min(2) < -1.0e-7) | (den <= 1.0e-5)] = np.inf
    i = np.arange(len(y))
    j = depth.argmin(1)
    if not np.isfinite(depth[i, j]).all():
        raise ValueError("sleeve root")
    a0 = np.arange(33)
    relief = 2.1 + 1.03 * np.sin(7.41 * a0) + 0.4 * np.cos(2.75 * a0)
    raised = np.broadcast_to(np.array([1.2, 1.3, 1.5, 1.9, 2.3, 1.6])[:, None], (6, 33)).copy()
    raised[3] += 0.37 * relief
    raised[4] += relief
    raised += (
        2.23
        * np.exp(-(((a0 - 26.76) / 4.34) ** 2))[None, :]
        * np.exp(-(((np.arange(6) - 1.64) / 1.54) ** 2))[:, None]
    )
    lift = np.r_[1.2, raised.ravel()]
    p = root + (depth[i, j] + lift)[:, None] * rays
    tear["POSITION"][:] = p * 0.001
    weights = (w[tr[j]] * bar[i, j, :, None]).sum(1)
    bind(tear, slice(None), i, prune(weights))
    surface(tear, slice(None), vertex_normals(p, idx), np.ones(len(y)))


def scraps(actor, material):
    from io import BytesIO

    from boy.raster import zbuffer
    from PIL import Image
    from scipy.ndimage import distance_transform_edt

    p = actor.by_name("R05_FrayedSleeve")
    q = p["POSITION"].astype(float) * 1000
    w, h = 56, 54
    # Unfold the six rows to one chart, with padding around the damaged edge.
    t = p["indices"]
    r = np.arange(33) * np.pi * 2.0 / 33.0
    arc = np.column_stack([np.cos(r), np.sin(r)])
    loc = np.vstack(
        [np.zeros(2), np.vstack([arc * x for x in [0.22, 0.42, 0.60, 0.73, 0.85, 1.0]])]
    )
    pos = loc * [25.5, 24.5] + [28.0, 27.0]
    uv = p["TEXCOORD_0"]
    uv[:] = pos / [w, h]
    if not material:
        return
    src = actor.source(p)
    data = actor.g.image_bytes(src)
    assert Image.open(BytesIO(data)).size == (w, h)
    # Swatch the inner layer under the torn binding. Leave the original
    # sleeve stripes on the lifted edge and darken the fabric underneath.
    _, it, b = zbuffer(pos, np.zeros(len(pos)), t, (h, w))
    valid = it >= 0
    x, y, z = np.einsum("ij,ijk->ik", b[valid], q[t[it[valid]]]).T
    v, u = np.where(valid)
    a = (u + 0.5 - 28.0) / 25.5
    d = (v + 0.5 - 27.0) / 24.5
    theta = np.arctan2(d, a)
    rho = np.hypot(a, d)
    fuzz = (
        np.sin(6.0 * x + 0.85 * y) + np.cos(3.8 * y + z * 1.36) + 0.8 * np.sin(4.76 * z + 3.24 * y)
    )
    grain_angle = theta + 0.128 * np.sin(3.0 * theta + 1.1) + 0.043 * np.cos(7.0 * theta - 0.56)
    edge = (
        0.717 + 0.056 * np.cos(5.0 * grain_angle + 0.24) + 0.033 * np.sin(17.0 * grain_angle + 0.54)
    )
    edge += 0.036 * np.cos(23.0 * grain_angle + 1.64) + 0.036 * np.sin(3.0 * theta - 0.1)
    edge += 0.134 * bell(theta, -1.2, 0.17) - 0.115 * bell(theta, 0.48, 0.16)
    lip = rho - edge
    grain = np.sin(y * 1.16 + z * 0.94) + np.cos(x * 1.41 - y * 1.26)
    value = 58.9 + 13.0 * a - 5.3 * d + 2.2 * fuzz + 1.7 * grain
    value -= 28.0 * ease((rho - 0.25) / 0.52)
    value -= 19.6 * bell(a, -0.54, 0.34) * bell(d, -0.03, 0.39)
    value += 8.6 * bell(a, 0.24, 0.27) * bell(d, -0.11, 0.49)
    under = value[:, None] + [6.6, -0.87, -4.26]
    under *= 1.0 - 0.62 * ease((lip + 0.286) / 0.269)[:, None]
    stripe = -36.0 + 0.073 * (y - 1088.0) + 2.04 * np.sin(0.029 * y - 0.67)
    at = abs(abs(z - stripe) - 10.1)
    thread = ease((5.7 - at) / 1.54)
    rib = np.array([23.0, 26.0, 34.0]) + (2.45 * fuzz + 1.15 * grain)[:, None]
    rib += thread[:, None] * np.array([81.0, 77.0, 67.0])
    rib += bell(lip, 0.085, 0.055)[:, None] * [13.0, 12.0, 10.0]
    ink = under + ease((lip + 0.008) / 0.052)[:, None] * (rib - under)
    # Exposed yarn at the torn edges, in local atlas coordinates.
    warp = np.cos(13.0 * theta + 3.0 * np.sin(5.43 * theta) + 0.62 * fuzz)
    weft = np.sin(31.0 * theta + 6.76 * lip + 2.6 * np.cos(7.0 * theta + 0.85))
    fray = np.maximum(0.0, 0.38 * warp + 0.58 * weft + 0.24)
    ink += (fray * (55.0 * bell(lip, 0.0, 0.158) + 13.0 * bell(lip, 0.11, 0.24)))[:, None]
    ink += (
        np.maximum(0.0, np.sin(0.85 * y + 0.45 * z + 1.91 * fuzz))[:, None]
        * bell(lip, -0.056, 0.033)[:, None]
        * 26.0
    )
    # Short uneven fibres anchored at the lip, with a few unbroken threads.
    knots = [
        (-2.55, 0.24, 0.04, 1.0),
        (-2.43, 0.18, 0.11, 0.52),
        (-2.26, 0.27, 0.08, 0.86),
        (-1.77, 0.12, 0.19, 0.41),
        (-1.54, 0.22, 0.04, -0.66),
        (-1.26, 0.31, 0.18, -0.32),
        (-1.08, 0.19, 0.16, -0.71),
        (-0.51, 0.21, 0.05, 1.22),
        (-0.22, 0.13, 0.16, 1.24),
        (0.38, 0.23, 0.01, 0.87),
        (0.58, 0.29, 0.08, 0.74),
        (0.94, 0.11, 0.05, -0.99),
        (1.62, 0.285, 0.03, -1.44),
        (1.89, 0.35, 0.06, -0.96),
        (2.17, 0.25, 0.01, -0.46),
        (2.34, 0.14, 0.08, -0.31),
        (2.72, 0.194, 0.11, 1.45),
    ]
    fibres = np.zeros_like(d)
    for start, length, hue, lean in knots:
        span = np.sin(theta - start) + lean * (rho - 0.74)
        curl = 0.02 * np.cos(rho * 24.0 + 3.0 * start)
        yarn = bell(span + curl, 0.0, 0.027) * bell(rho, 0.746 - length * 0.36, length * 0.72)
        fibres += yarn * (71.0 + hue * 150.0) * (np.cos(theta - start) > 0.6)
    ink += np.minimum(88.0, fibres)[:, None] * [1.0, 0.98, 0.94]
    shade = bell(rho, 0.65, 0.27) * np.maximum(0.0, 0.7 * grain + 0.27 * fuzz)
    ink -= 5.4 * shade[:, None]
    pix = np.zeros((h, w, 3), np.uint8)
    pix[valid] = np.rint(np.clip(ink, 6.0, 149.0)).astype(np.uint8)
    _, near = distance_transform_edt(~valid, return_indices=True)
    pix = pix[tuple(near)]
    for step in [2, 3, 4, 5, 6, 8]:
        final = np.floor((pix + step * 0.5) / step) * step
        out = BytesIO()
        Image.fromarray(final.astype(np.uint8)).save(out, format="PNG", optimize=True)

        if out.tell() <= len(data):
            break
    if out.tell() > len(data):
        raise ValueError("fray size")
    actor.changes[actor.doc["images"][src]["bufferView"]] = out.getvalue()
