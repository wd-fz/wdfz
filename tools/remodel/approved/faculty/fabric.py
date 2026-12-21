"""Suit panels, collar, pearl buttons, horn buttons and cotton weave."""

from io import BytesIO

import numpy as np
from boy.raster import zbuffer
from PIL import Image
from pupils.atlas import encode
from pupils.shape import bell, ease, normal, unit
from pupils.tone import mottle
from scipy.ndimage import distance_transform_edt

from .lapels import opening


def mix(a, b, f):
    return a + f[:, None] * (b - a)


def pearl(rgb, u, v, rad):
    r = np.hypot(u, v) / rad
    # Satin shell with dark thread in four eyelets.
    holes = bell(np.abs(u), 0.184 * rad, 0.115 * rad) * bell(np.abs(v), 0.184 * rad, 0.115 * rad)
    light = (
        193.0
        + 2.7 * u
        + 1.2 * v
        + 14.0 * bell(r, 0.59, 0.14)
        - 19.0 * bell(r, 0.79, 0.13)
        - 110.0 * holes
    )
    light += 23.0 * bell(u, 1.7, 1.2) * bell(v, 3.1, 1.3)
    shadow = np.hypot(u + 0.48, v + 1.2) / rad
    rgb = rgb * (1.0 - 0.52 * ease((1.38 - shadow) / 0.45))[:, None]
    return mix(rgb, light[:, None] + [-3.0, -0.7, 5.2], ease((1.08 - r) / 0.19))


def gorge(x, y, z):
    # Signed distance to the notch in each lapel in the flat pattern.
    a = abs(x) + 1.35 * np.sin(0.017 * x)
    h = y - 0.024 * x
    # Two overlapping pieces meet at a small V, roughly 15 mm deep.
    low = (h - 1169.0) * 0.441 + 16.4 - a
    lower_tip = (1393.2 - h - 0.42 * (a - 84.0)) * 0.912
    fold = (1402.5 - h - 0.435 * (a - 108.0)) * 0.917
    upper_tip = (h - 1393.0 - 0.362 * (a - 84.0)) * 0.94
    peak = np.maximum(np.minimum(fold, upper_tip), np.minimum(low, lower_tip))
    return peak


def horn(rgb, x, y):
    # Overcoated horn buttons, set off the corresponding stitched eyelet.
    h = np.minimum(3.0, np.maximum(0.0, np.rint((1174.0 - y) / 66.0)))
    v = y - 1174.0 + h * 66.0
    u = x - 24.3 + 1.1 * np.sin(0.03 * y)
    r = np.hypot(u, v)
    socket = np.hypot(u + 0.89, v + 2.26)
    ring = bell(r, 6.8, 1.17)
    holes = bell(abs(u), 1.46, 0.69) * bell(abs(v), 1.46, 0.69)
    shimmer = ring * (11.0 + 19.0 * ease((v - 1.0) / 4.0) + 16.0 * bell(u, 5.0, 1.8))
    value = 24.2 + 1.22 * v + shimmer + 4.0 * np.cos(0.49 * u + 0.52 * v) - 19.0 * holes
    value += 2.15 * np.sin(4.25 * u - 1.64 * v)
    inside = value[:, None] + [2.7, 0.31, -1.5]
    rgb = mix(rgb, rgb * 0.21, ease((11.0 - socket) / 2.8))
    rgb = mix(rgb, inside, ease((8.6 - r) / 0.93))
    slit = bell(v, 0.0, 1.3) * ease((10.4 - abs(x + 39.0)) / 3.8)
    rim = bell(v, -2.0, 1.2) * ease((10.4 - abs(x + 39.0)) / 3.8)
    return rgb * (1.0 - 0.48 * slit)[:, None] + 6.7 * rim[:, None]


def uniform(q, old):
    x, y, z, nx, ny, nz, ao, k, cuff = q.T
    a = np.abs(x)
    angle = np.arctan2(x, -z - 15.0)
    phi = np.abs(np.degrees(angle))
    u, v, w = mottle(x, y, z)
    front = ease((-z - 22.0) / 36.0)
    # The top seam follows the smoothed neck rings across the side
    # and back. The tips of the turned collar are staggered slightly.
    rear = ease((phi - 36.0) / 29.0)
    wrap = 1.0 - ease((k - 7.65 + 1.16 * bell(phi, 90.0, 26.0)) / 1.05)
    d = y - 1427.0 - 1.45 * np.sin(angle)
    axis, cut = opening(x, y)
    spread = abs(x - axis)
    bodice = ease((cut - spread + 0.64) / 1.45) * front
    cloth = np.maximum(bodice, wrap)
    cloth *= ease((y - 968.4 + 0.044 * x) / 2.3)
    # A short shadow under the jacket, then a measured edge line
    # follows the chest opening past each buttonhole.
    lapel = bell(y, 1305.0, 111.0) * front * ease((132.0 - a) / 36.0)
    vertical = spread - cut
    outside = (
        (2.4 * bell(vertical, 2.4, 1.75) - 5.35 * bell(vertical, 0.0, 1.7))
        * front
        * ease((y - 954.0) / 48.0)
    )
    grains = 0.91 * u + 0.76 * v + 1.27 * w
    warp = x + 0.13 * z + 0.013 * y + 1.1 * np.cos(y * 0.031 + z * 0.0057)
    wool = np.cos(3.1 * warp + np.sin(y * 2.87)) + 0.83 * np.sin(
        y * 2.59 - 0.077 * x + 0.93 * np.cos(2.4 * warp)
    )
    knot = np.maximum(0.0, u + 0.43 * v + 0.23 * w - 1.3)
    dark = 35.4 + 1.51 * grains + 4.45 * knot + 3.36 * wool + 2.1 * lapel
    dark += outside - 3.5 * bell(k, 8.9, 1.3) * rear
    dark += 0.93 * np.cos(0.081 * y + 0.32 * x + 0.13 * z) * bell(a, 213.0, 61.0)
    rgb = dark[:, None] + [-2.6, -1.0, 3.9]
    # Retain the fitted patch pockets, tortoiseshell buttons and
    # herringbone outside the old projection border.
    wt = 0.64 - 0.45 * ease((y - 1355.0) / 47.0)
    wt *= 1.0 - ease((np.min(old, axis=1) - 46.0) / 26.0)
    wt *= 1.0 - ease((19.0 - k) / 4.0)
    wt *= 1.0 - ease((9.0 - cuff) / 6.0)
    wt *= 1.0 - bell(vertical, 0.0, 5.4) * front
    wt *= 1.0 - ease((121.0 - a) / 44.0) * front
    rgb = mix(rgb, np.clip(old, 6.0, 84.0), wt)
    # Sleeve turn-up and an inner band where the wool returns at the wrist.
    rgb *= (1.0 - 0.37 * ease((3.7 - cuff) / 2.5) - 0.12 * bell(cuff, 6.9, 0.53) - 0.41 * ao)[
        :, None
    ]
    rgb += bell(cuff, 6.38, 0.44)[:, None] * 3.4
    peak = gorge(x, y, z)
    fold = ease((y - 1152.0) / 54.0) * front * ease((1448.0 - y) / 35.0)
    stripe = ease((peak + 0.7) / 1.6) * fold
    edge = bell(peak, -0.89, 1.23)
    turned = bell(peak, 1.83, 1.43)
    hem = bell(peak, 5.4, 0.85) * (0.43 + ease(np.sin(y * 2.1 - 0.71 * x)))
    selvedge = bell(peak, -5.2, 4.42)
    # Yarn is cut on a diagonal across the lapels.
    slant = a * 0.92 - y * 0.395 - 0.064 * z
    texture = np.sin(2.61 * slant + 0.86 * np.sin(3.14 * y + 0.81 * a)) + 0.75 * np.cos(
        4.82 * slant + 0.26 * y
    )
    body = 6.4 + 5.52 * texture + 2.11 * v - 3.2 * bell(peak, 4.0, 2.7)
    rgb += (stripe * body + fold * (-12.4 * edge + 7.8 * turned - 3.83 * hem - 6.5 * selvedge))[
        :, None
    ]
    jacket = ease((-z - 68.0) / 40.0) * ease((56.0 - a) / 8.0)
    rgb = mix(rgb, horn(rgb, x, y), jacket)
    belt = bell(y, 953.0, 12.0) * ease((20.0 - spread) / 3.0) * front
    rgb *= 1.0 - belt[:, None] * 0.35
    rgb += (0.65 * outside - 4.34 * bell(vertical, 1.2, 1.34) * front * ease((y - 884.0) / 55.0))[
        :, None
    ]
    # White cotton warp against a muted blue weft.
    weave = 1.49 * np.cos(3.37 * x + 0.37 * np.sin(3.25 * y) + 0.25 * z) + 1.29 * np.sin(
        3.41 * y + 0.88 * z - 0.14 * x
    )
    turn = 1.63 * np.cos(0.38 * x + 0.085 * y + 0.22 * z) + 1.83 * np.cos(
        0.154 * x + 0.024 * y + 0.107 * z
    )
    level = 143.0 + 1.37 * grains + 1.71 * weave + 1.13 * turn
    placket = x - axis
    band = abs(placket)
    join = (
        3.65 * bell(band, 10.92, 1.3) - 13.8 * bell(band, 12.5, 0.94) - 2.54 * bell(band, 14.8, 2.4)
    )
    join -= 3.1 * bell(band, 10.8, 0.49) * np.cos(2.0 * y)
    level += (join + 2.84 * ease((12.6 - band) / 1.85)) * ease((1406.0 - y) / 15.0)
    # The underlap meets the top-stitching of the vertical placket.
    fold = d - 1.34 * (a - 28.5)
    notch = d + 1.66 * (a - 28.5)
    wing = np.maximum(rear, ease((notch + 0.64) / 1.9) * ease((a - 23.0) / 6.0))
    flap = 1.0 - ease((phi - 43.0) / 20.0)
    under = bell(notch, -6.7, 10.0) * flap * ease((a - 22.0) / 5.0)
    inside = ease((y - 1390.0) / 22.0) * (1.0 - wing)
    level -= 42.0 * inside + 28.0 * under + 19.0 * bell(fold, -6.0, 3.2) * flap * inside
    level -= 23.0 * bell(vertical, -2.0, 6.5) * front * (1.0 - rear)
    level += 4.5 * wing - 9.4 * bell(notch, -1.0, 1.67) * wing * flap
    level -= 17.0 * ease((3.0 - k) / 2.4) + 10.0 * bell(y, 969.0, 5.8)
    level -= 7.2 * bell(k, 7.3, 0.67) * rear
    # The open top of the placket rolls away from the two collar leaves.
    # A thin shadow under the free edge meets the buttonhole opposite.
    brim = abs(placket + 0.79 + 0.044 * (y - 1395.0)) - 6.1 - 0.55 * (y - 1392.0)
    loose = ease((y - 1389.0) / 8.0) * ease((1423.0 - y) / 8.0) * front * (1.0 - wing)
    fold_lip = bell(brim, -0.6, 1.04)
    level += loose * (
        8.1 * bell(brim, 2.0, 1.7) - 22.6 * fold_lip - 19.3 * ease((1.7 - brim) / 4.8)
    )
    slit = -x - 20.4
    buttonhole = np.hypot(np.maximum(0.0, abs(slit) - 3.61), y - 1411.1 - 0.32 * slit)
    level += front * (6.2 * bell(buttonhole, 1.55, 0.77) - 25.4 * bell(buttonhole, 0.0, 0.87))
    level -= (
        (14.2 * bell(notch, -3.45, 4.5) - 8.1 * bell(notch, 1.41, 1.45))
        * flap
        * ease((a - 24.0) / 5.0)
    )
    cotton = level[:, None] + [-11.0, -2.0, 18.0]
    # Thread eyes and rim highlights live in mm, independent of seam orientation.
    for h in [1377.0, 1299.0, 1219.0, 1134.0, 1049.0]:
        cotton = pearl(cotton, placket, y - h, 5.58)
    cotton = pearl(cotton, (x - 20.7) * 1.28, y - 1410.8 + 0.38 * (x - 20.7), 4.78)
    cotton *= (1.0 - 0.32 * ao)[:, None]
    return mix(rgb, cotton, cloth)


BAND = 320
CENTER = 2048.0 - BAND * 0.5
RATE = 1.97
SCALE = 4.34
START = 943.0


def fit_map(p, region, b, v, t):
    t0 = p["indices"].astype(int)
    new = t0.copy()
    x, y, z = v[t].mean(1).T
    mask = (abs(x) < 61.0) & (y > 958.0) & (y < 1398.0) & (z < -59.0)
    selected = np.flatnonzero(region[t0[:, 0]])[mask]
    if np.max(normal(v, t[mask])[:, 2]) >= 0.0:
        raise ValueError("returning shirt triangle")
    keep = np.ones(len(new), bool)
    keep[selected] = False
    reserve = np.unique(new[keep])
    front, old = np.unique(t[mask], return_index=True)
    extra = t0[selected].ravel()[old]
    order = np.r_[reserve, extra]
    if len(order) > len(region):
        raise ValueError("front exceeds original UV budget")
    index = np.zeros(len(region), int)
    index[reserve] = np.arange(len(reserve))
    new[keep] = index[t0[keep]]
    new[selected] = np.searchsorted(front, t[mask]) + len(reserve)
    for key in set(p) - {"indices", "material"}:
        p[key] = p[key][order]
    p["indices"] = new.astype(p["indices"].dtype)
    n = p["NORMAL"][len(reserve) :].astype(float)
    tangent = unit(np.cross(n, [1.0, 0.0, 0.0]))
    p["TANGENT"][len(reserve) :, :3] = -tangent
    p["TANGENT"][len(reserve) :, 3] = -1.0
    p["TEXCOORD_0"][: len(reserve), 1] *= 1.0 - BAND / 2048.0
    x, y, z = v[front].T
    uv = np.c_[(y - START) * SCALE, CENTER - x * RATE]
    if np.any(uv.min(0) < [8.0, 2048.0 - BAND + 8.0]) or np.any(uv.max(0) > 2040.0):
        raise ValueError("front outside strip")
    p["TEXCOORD_0"][len(reserve) :] = uv / 2048.0
    return front, uv - [0.0, 2048.0 - BAND], new[selected] - len(reserve)


def empty(pixels):
    h, w = pixels.shape[:2]
    out = pixels.copy()
    first = int((1.0 - BAND / 2048.0) * h)
    out[:first] = np.asarray(Image.fromarray(pixels).resize((w, first), Image.Resampling.LANCZOS))
    return out


def bump(shape):
    h, w = shape
    row, col = np.indices(shape, dtype=float) + 0.5
    y = START + 2.0 * col / SCALE
    x = (h * 0.5 - 2.0 * row + h * 0.5) / RATE
    axis, cut = opening(x, y)
    u = x - axis
    band = abs(u)
    ht = 0.33 * ease((13.1 - band) / 1.87) + 1.4 * ease((band - cut + 2.6) / 5.2)
    for level in [1377.0, 1299.0, 1219.0, 1134.0, 1049.0]:
        r = np.hypot(u, y - level)
        ht += 1.24 * ease((5.87 - r) / 1.51) + 0.32 * bell(r, 4.12, 0.64)
    grad_v, grad_u = np.gradient(ht)
    n = np.stack([-grad_u * 0.5 * SCALE, -grad_v * 0.5 * RATE, np.ones_like(ht)], axis=-1)
    return np.rint(127.5 + 127.5 * unit(n)).astype("B")


def panel(a, p, pixels, v, t, r, b, features):
    front, uv, tris = fit_map(p, r, b, v, t)
    main = empty(pixels)
    f, w = zbuffer(uv, np.zeros(len(uv)), tris, (BAND, 2048))[1:]
    inside = f >= 0
    q = np.einsum("ij,ijk->ik", w[inside], features[front[tris[f[inside]]]])
    rgb = uniform(q, np.full((len(q), 3), 255.0))
    patch = main[-BAND:]
    patch[inside] = np.clip(np.rint(rgb), 1, 255).astype("B")
    border = distance_transform_edt(~inside, return_distances=False, return_indices=True)
    patch[:] = patch[tuple(border)]
    mat = a.mats[p["material"]]
    src = a.doc["textures"][mat["normalTexture"]["index"]]["source"]
    base = empty(np.asarray(Image.open(BytesIO(a.g.image_bytes(src))).convert("RGB")))
    base[-BAND // 2 :] = bump((BAND // 2, 1024))
    encode(a, src, base)
    return main
