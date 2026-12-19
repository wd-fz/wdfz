"""R03 sleeve, underarm, waistband and knee deformation in bind millimetres."""

import numpy as np
from scipy.sparse.csgraph import connected_components

from finish_mesh import ease, unit
from meshutil import adjacency, vertex_normals, weld

from .condition import constrain

SUIT = "R03_casualsuit"
PANELS = {"shirt": 5148, "pants": 3485}


def partslist(a, material):
    p = a.by_name(material)
    v = p["POSITION"].astype(float) * 1000
    t = p["indices"]
    u, f, b = weld(v, t, tol=0.001)
    n, l = connected_components(adjacency(f, len(u)))
    return p, v, t, u, f, b, l


def panels(actor):
    p, v, _, u, f, b, l = partslist(actor, SUIT)
    w = np.zeros((len(u), len(actor.doc["skins"][0]["joints"])))
    w[b[:, None], p["JOINTS_0"]] = p["WEIGHTS_0"]
    for name, count in PANELS.items():
        mask = np.bincount(l)[l] == count
        if mask.sum() != count:
            raise ValueError("R03 " + name + " topology")
        region = mask[b]
        index = np.cumsum(mask) - 1
        t = index[f[mask[f].all(1)]]
        yield name, p, region, index[b[region]], u[mask], t, w[mask]


def prepare(actor):
    job = {}
    for name, _, _, _, v, t, w in panels(actor):
        job.update({name + "_v": v, name + "_t": t, name + "_w": w})
    return job


def surface(p, reg, n, blend):
    old = p["NORMAL"][reg].astype(float)
    n = unit(old + (n - old) * blend[:, None])
    p["NORMAL"][reg] = n
    if "TANGENT" not in p:
        return
    tan = p["TANGENT"][reg, :3]
    p["TANGENT"][reg, :3] = unit(tan - n * (tan * n).sum(1, keepdims=True))


def knees(v, w, width=345.0, hipwidth=375.0, inner=105.0, heel=0.27):
    x, y, z = v.T
    # Weight both legs weakly across the centre line at the waist only.
    transfer = ease((x + inner * 0.5) / inner)
    side = np.where(w[:, 10] + w[:, 11] > w[:, 19] + w[:, 20], 1.0, 0.0)
    transfer = np.where(y < 570, side, transfer)
    blend = ease((y - 582.0) / 135.0)
    transfer = side + (transfer - side) * blend
    out = np.zeros_like(w)
    for j, h, p in [(10, 0.0, transfer), (19, 15.0, 1.0 - transfer)]:
        # smooth step vs linear, uniform across the leg cross section
        knee = np.clip(0.5 - (y - 481.0) / width, 0.0, 1.0)
        knee += 0.48 * (ease(knee) - knee)
        ankle = ease((186.0 + h - y) / 173.0) * heel
        hips = ease((y - (890.0 - hipwidth * 0.5)) / hipwidth)
        out[:, j] += p * (1.0 - hips) * (1.0 - knee)
        out[:, j + 1] += p * knee * (1.0 - ankle)
        out[:, j + 2] += p * knee * ankle
        out[:, 0] += p * hips
    return out


def iron(v, t, n, rate):
    x, y, z = v.T
    A = adjacency(t, len(v))
    D = A.sum(1).A
    w = (
        ease((x + 18.0) / 37.0)
        * ease((98.0 - x) / 50.0)
        * ease((y - 273.0) / 85.0)
        * ease((524.0 - y) / 73.0)
        * ease((-z - 36.0) / 43.0)
    )
    u = v.copy()
    for i in range(n):
        u += rate * w[:, None] * (A @ u / D - u)
    constrain(v, t, u, min_area=0.12, min_cos=0.14, verbose=False)
    return u


def prune(w):
    out = w.copy()
    order = np.argsort(-w, axis=1, kind="stable")
    np.put_along_axis(out, order[:, 4:], 0.0, axis=1)
    return out / out.sum(1)[:, None]


def upper(v, w, width=130.0, x0=127.0, dx=0.0, az=0.16, spine=True):
    x, y, z = v.T
    a = abs(x)
    amount = ease(0.5 + (a - x0 + dx * (y - 1225.0) - az * np.abs(z + 0.2 * x)) / width)
    q = knees(v, w)
    if spine:
        rotate = ease((y - 905.0) / 264.0)
        q[:, 1] = q[:, 0] * rotate
        q[:, 0] *= 1.0 - rotate
    turn = ease((y - 1011.0) / 203.0)
    q *= 1.0 - turn[:, None]
    q[:, 2] = turn
    armband = ease((y - 1084.0) / 105.0)
    amount *= armband
    q *= 1.0 - amount[:, None]
    q[:, 6] = amount * (x > 0)
    q[:, 15] = amount * (x <= 0)
    h = ease((y - 1310.0) / 93.0)
    q += (w - q) * h[:, None]
    return prune(q)


def rig(p, mask, w):
    # Store only the necessary slots and leave unaffected joints unchanged.
    orig = p["JOINTS_0"][mask].copy()
    W = p["WEIGHTS_0"][mask].astype(float)
    J = orig.copy()
    rows = np.arange(len(w))
    absent = np.ones_like(w, bool)
    absent[rows[:, None], J] = False
    miss = (absent * w).sum(1) > 1e-9
    J[miss] = np.argsort(-w[miss], axis=1, kind="stable")[:, :4]
    W = w[rows[:, None], J]
    W /= W.sum(1, keepdims=True)
    if W.min() < -1e-8 or not np.isfinite(W).all():
        raise ValueError("R03 invalid attachment")
    p["JOINTS_0"][mask] = J
    p["WEIGHTS_0"][mask] = np.maximum(0.0, W)


def armpose(
    a,
):
    p, v, t, u, f, b, l = partslist(a, "Skin")
    rank = np.bincount(l)[l[b]]
    skin = rank == 2049
    m = skin & (v[:, 1] > 1040.0)
    x, y, z = v[m].T
    left = x < 0.0
    d = np.abs(x)
    refY = np.where(left, 1207.0, 1186.0)
    u = y - refY
    s = ease((u + 98.0) / 103.0)
    # Loop reduced gradually towards the concealed shoulder anchor.
    center = np.where(left, 157.0, 159.0) - 0.154 * u
    axis = np.where(left, -38.4, -9.0)
    fx = np.where(left, 176.4, 179.4)
    fz = np.where(left, -39.6, -11.5)
    carry = ease((u + 13.0) / 67.0)
    size = 0.604 - 0.22 * carry
    tx = (fx - 0.064 * u + (d - center) * size) * np.sign(x)
    ty = y - 18.3 * carry
    tz = fz + (z - axis) * (0.805 - 0.23 * carry)
    q = v.copy()
    q[m] += s[:, None] * (np.stack((tx, ty, tz), axis=1) - v[m])
    p["POSITION"][m] = q[m] * 0.001
    points = np.empty((len(l), 3))
    points[b] = q
    surface(p, m, vertex_normals(points, f)[b[m]], s)
    old = np.zeros((len(x), len(a.doc["skins"][0]["joints"])))
    old[np.arange(len(x))[:, None], p["JOINTS_0"][m]] = p["WEIGHTS_0"][m]
    goal = upper(q[m], old)
    inner = ease((u + 75.0) / 61.0)
    corr = old + (goal - old) * inner[:, None]
    rig(p, m, prune(corr))


def fit(actor, result):
    for name, p, region, index, v, t, w in panels(actor):
        q = result[name].copy()
        if name == "shirt":
            weights = upper(q, w)
        else:
            q = iron(q, t, 2, 0.34)
            weights = knees(q, w)
            # Leave room for the side fold of the hem when sitting.
            band = 0.072 * ease((q[:, 1] - 892.0) / 110.0)
            q[:, 0] *= 1.0 - band
            q[:, 2] -= band * (q[:, 2] + 19.0)
        p["POSITION"][region] = q[index] * 0.001
        surface(p, region, vertex_normals(q, t)[index], ease(np.linalg.norm(q - v, axis=1)[index] / 2.0))
        rig(p, region, weights[index])
    armpose(actor)
