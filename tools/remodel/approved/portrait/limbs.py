"""R03: taper the sleeve motion into the arm and close the splayed rest hand.
No new joints. Each side has an independent palm plane and knuckle height.
"""

import numpy as np
from scipy.sparse.csgraph import connected_components

from finish_mesh import ease
from meshutil import adjacency, vertex_normals

from .condition import constrain
from .sportswear import panels, partslist, prune, rig, surface


def forearms(a):
    p, v, t, u, f, b, l = partslist(a, "Skin")
    for r in [1, -1]:
        mask = (np.bincount(l)[l] == 2049) & (u[:, 0] * r > 0)
        s = mask[b]
        back = (np.cumsum(mask) - 1)[b[s]]
        tri = (np.cumsum(mask) - 1)[f[mask[f].all(1)]]
        w = np.zeros((mask.sum(), 23))
        w[back[:, None], p["JOINTS_0"][s]] = p["WEIGHTS_0"][s]
        yield r, p, s, back, u[mask], tri, w


def curve(x, y, z, center, width, reach, depth):
    # shift arm blend toward the centre, gently return above the shoulder
    a = np.abs(x)
    return ease(0.5 + (a - center - depth * np.abs(z + 0.2 * x)) / width) * ease((y - 1057.0) / reach)


def tune(a, center=94.0, width=125.0, reach=118.0, depth=0.27):
    def modify(p, s, b, v, w, arm):
        x, y, z = v.T
        amt = curve(x, np.maximum(y, 1215.0) if arm else y, z, center, width, reach, depth)
        weights = np.zeros_like(w)
        if arm:
            pivot = np.where(x > 0.0, 1092.0, 1104.0)
            proj = y - pivot - 0.13 * (abs(x) - 172.0) + 0.038 * (z + 23.0)
            r = ease(0.5 + proj / 120.0)
            amt = 1.0 - (1.0 - amt) * ease((proj) / 78.0)
            weights[:, 7] = (x > 0) * (1.0 - r)
            weights[:, 16] = (x < 0) * (1.0 - r)
            weights[:, 6] = r * (x > 0) * amt
            weights[:, 15] = r * (x < 0) * amt
            weights[:, 2] = r * (1.0 - amt)
            fade = ease((y - 965.0) / 58.0)
        else:
            weights[:, 2] = 1.0 - amt
            weights[:, 6] = amt * (x > 0)
            weights[:, 15] = amt * (x < 0)
            fade = ease((y - 1080.0) / 95.0) * ease((1340.0 - y) / 53.0)
        mask = fade[b] > 0.0
        subset = s.copy()
        subset[s] = mask
        rig(p, subset, prune((w + (weights - w) * fade[:, None])[b[mask]]))

    for sign, p, s, b, v, t, w in forearms(a):
        modify(p, s, b, v, w, True)
    _, p, reg, index, u, t, w = next(panels(a))
    modify(p, reg, index, u, w, False)


def fist(a, width=65.0, offset=-7.0, tilt=-0.092, thumb=0.95):
    for sign, p, s, b, v, t, w in forearms(a):
        x, y, z = v.T
        finger = 9 if sign > 0 else 18
        knuckle = 809.45 if sign > 0 else 814.72
        distal = knuckle - y + offset + tilt * (z + 67.0)
        # A single smoothly varying hinge across the four long fingers.
        fle = ease(0.5 + distal / width)
        fle *= 1.0 - thumb * ease((-z - 106.0) / 25.0) * ease((y - 784.0) / 44.0)
        total = w[:, finger] + w[:, finger - 1]
        target = w.copy()
        target[:, finger] = total * fle
        target[:, finger - 1] = total * (1.0 - fle)
        lift = ease((900.0 - y) / 21.0)
        part = lift[b] > 0
        mask = s.copy()
        mask[s] = part
        rig(p, mask, prune((w + (target - w) * lift[:, None])[b[part]]))


def parts(v, t, under):
    A = adjacency(t, len(v))
    sub = A[under][:, under]
    n, r = connected_components(sub)
    out = np.full(len(v), -1)
    out[under] = r
    return [np.where(out == k)[0] for k in np.argsort(-np.bincount(r)) if np.sum(r == k) >= 5]


def basis(v, t, sign):
    x, y, z = v.T
    k = 802 if sign == 1 else 809
    f = sorted(parts(v, t, y < k), key=lambda i: z[i].mean())
    if len(f) != 4:
        raise ValueError("R03 finger layout")
    base = np.array([v[i][y[i] > (k - 10)].mean(0) for i in f])
    center = base.mean(0)
    center[1] = k
    lat = base[0] - base[-1]
    lat[1] = 0
    lat /= np.linalg.norm(lat)
    X = sign * np.cross(lat, [0.0, 1.0, 0.0])
    r = np.stack([X, np.array([0.0, 1.0, 0.0]), lat], axis=1)
    return center, r, f


def gesture(a, spread=1.15, curl=0.65, reach=0.47):
    for sign, p, s, b, v, t, w in forearms(a):
        center, r, f = basis(v, t, sign)
        q = (v - center) @ r
        x, y, z = q.T.copy()
        wrist = ease((77.0 - y) / 53.0)
        thumb = ease((z - 24.0) / 24.0) * ease((y - 1.0) / 18.0) * wrist
        angle = reach * thumb
        sa = np.sin(angle)
        ca = np.cos(angle)
        q[:, 1] = 47.0 + ca * (y - 47.0) - sa * (z - 26.0)
        q[:, 2] = 26.0 + ca * (z - 26.0) + sa * (y - 47.0)
        thumb *= 1.0 - 0.69 * ease((y - 46.0) / 19.0)
        q[:, 0] += 11.0 * thumb
        end = thumb * ease((z - 30.0) / 31.0)
        q[:, 1] -= 16.7 * end
        q[:, 2] -= 9.3 * end + 3.1 * thumb
        q[:, 2] -= 0.117 * np.maximum(0.0, q[:, 2] - 20.0) * ease((y + 30.0) / 38.0) * wrist
        q[:, 0] -= 1.8 * wrist * ease((-x - 5.0) / 12.0) * ease((y + 10.0) / 9.0)
        # Taper the palm towards the roots of the four fingers.
        q[:, 2] -= 0.084 * wrist * z
        q[:, 0] += 4.7 * wrist
        for i, idx in enumerate(f):
            d = -y[idx]
            alpha = ease(d / [45.0, 61.0, 53.0, 33.0][i])
            # close the extra divergence on each side of the middle finger
            q[idx, 2] += (
                spread
                * [
                    (-12.85 if sign > 0 else -11.7),
                    (-3.75 if sign > 0 else -2.0),
                    (3.96 if sign > 0 else 6.2),
                    (7.7 if sign > 0 else 9.0),
                ][i]
                * alpha
            )
            q[idx, 1] -= alpha * [8.1, 1.7, 2.4, 8.8][i]
            q[idx, 0] -= alpha * [3.6, 3.6, 6.2, 5.7][i] * curl
        target = v + (q @ r.T + center - v) * wrist[:, None]
        smooth = thumb * 0.276 + 0.05 * ease((z - 24.0) / 16.0) * ease((58.0 - y) / 20.0) * ease(
            (y + 17.0) / 12.0
        )
        A = adjacency(t, len(v))
        cnt = A.sum(1).A
        for _ in range(3):
            target += smooth[:, None] * (A @ target / cnt - target)
        constrain(v, t, target, min_area=0.08, min_cos=0.05, verbose=False)
        mask = s.copy()
        mask[s] = wrist[b] > 0.0
        sel = b[wrist[b] > 0.0]
        p["POSITION"][mask] = target[sel] * 0.001
        surface(p, mask, vertex_normals(target, t)[sel], wrist[sel])
