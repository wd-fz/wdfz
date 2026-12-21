"""Untangle the short sleeves and trouser rise without adding topology.

Run inside Blender alongside the portrait pass. The relaxed fold, its
source triangle and the nearest separating axis constrain each step.
Check the rounded float32 mesh, the one the renderer will actually load.
"""

import sys
from pathlib import Path

import numpy as np
from mathutils.bvhtree import BVHTree
from scipy.optimize import minimize

sys.path.insert(0, str(Path(__file__).resolve().parent))
from condition import unit

sys.path.insert(1, str(Path(__file__).resolve().parents[1]))
from meshutil import adjacency


def axes(goal, t, hits):
    P, Q = goal[t[hits]].transpose(1, 0, 2, 3)
    x = P[:, [1, 2, 0]] - P
    y = Q[:, [1, 2, 0]] - Q
    # Face normals and all nine edge cross products, in both senses.
    dirs = unit(
        np.concatenate(
            [
                np.cross(x[:, 0], x[:, 1])[:, None],
                np.cross(y[:, 0], y[:, 1])[:, None],
                np.cross(x[:, :, None], y[:, None]).reshape(-1, 9, 3),
            ],
            axis=1,
        )
    )
    dirs = np.concatenate((dirs, -dirs), 1)
    l = np.einsum("jkc,jac->jak", P, dirs)
    r = np.einsum("jkc,jac->jak", Q, dirs)
    gap = r.min(2) - l.max(2)
    gap[np.linalg.norm(dirs, axis=-1) < 0.99] = -np.inf
    ii = np.arange(len(gap)), gap.argmax(1)
    return dirs[ii], gap[ii]


def aligned(v, t, q, goal, contacts, cos=0.035):
    A = adjacency(t, len(q))
    A = A.multiply(1.0 / np.maximum(A.sum(1).A, 1.0))

    def area(q, tri):
        a, b, c = q[tri].transpose(1, 0, 2)
        return np.cross(b - a, c - a)

    x = area(v, t)
    y = area(goal, t)
    active = (unit(x) * unit(y)).sum(1) < 0.6
    mask = np.zeros(len(q))
    mask[t[active]] = 1.0
    if len(contacts):
        h = np.asarray(sorted(contacts))
        mask[t[h]] = 1.0
        sep, maxgap = axes(goal, t, h)
        pairs = t[h]
        sep0 = sep[:, None, None, :]
    for _ in range(2):
        mask = np.maximum(mask, np.minimum(1, (A @ mask) * 8))
    sel = mask > 0.0
    faces = t[sel[t].any(1)]
    refs = np.stack([x, y])[:, sel[t].any(1)]
    ref = unit(refs)
    lim = np.sqrt(np.maximum(0, 0.5 + (ref[0] * ref[1]).sum(1) * 0.5)) * 0.48
    size = np.maximum(1.0e-5, np.linalg.norm(refs, axis=2))
    den = np.minimum(size[1], size[0]) ** 0.5
    margin = np.minimum(cos, lim)
    dist = goal.copy()

    # Penalise a face that turns away from either the original panel or
    # the smoothed drape. Keep the old UV islands in their original order.
    def energy(flat, reg):
        p = flat.reshape(-1, 3)
        dist[sel] = goal[sel] + p
        n = area(dist, faces)
        d = (ref * n).sum(2)
        required = np.maximum(margin * den**2, margin * np.linalg.norm(n, axis=1))
        err = np.minimum(d - required, 0.0) / den
        e = 0.5 * ((err**2).sum() + reg * np.sum(p * p))
        i, j = np.nonzero(err < 0.0)
        df = np.zeros_like(goal)
        if len(i):
            tri = faces[j]
            across = dist[tri[:, [1, 2, 0]]] - dist[tri[:, [2, 0, 1]]]
            direction = (
                ref[i, j]
                - unit(n[j])
                * margin[j, None]
                * (np.linalg.norm(n[j], axis=1) > den[j] ** 2)[:, None]
            )
            grad = np.cross(across, direction[:, None]) * (err[i, j] / den[j])[:, None, None]
            np.add.at(df, tri, grad)
        if len(contacts):
            P, Q = dist[pairs].transpose(1, 0, 2, 3)
            gaps = ((Q[:, None, :, :] - P[:, :, None, :]) * sep0).sum(-1)
            res = np.minimum(
                0.0, gaps - np.maximum(0.002, np.minimum(maxgap * 0.16, 0.036))[:, None, None]
            )
            e += 0.8 * (res**2).sum()
            g = 1.6 * res[:, :, :, None] * sep0
            np.add.at(df, pairs[:, 0], -g.sum(2))
            np.add.at(df, pairs[:, 1], g.sum(1))
        return e, (df[sel] + p * reg).ravel()

    init = (q[sel] - goal[sel]).ravel()
    for r in [0.003, 0.000006, 0.0000001] if not len(contacts) else [0.000002, 0.00000002]:
        sol = minimize(
            energy,
            init,
            args=(r,),
            method="L-BFGS-B",
            jac=True,
            options=dict(maxiter=520, ftol=1.0e-12, gtol=1.0e-8, maxcor=16),
        )
        init = sol.x
    q[sel] = goal[sel] + init.reshape(-1, 3)


def ease(x):
    t = np.clip(x, 0, 1)
    return t * t * (3.0 - 2.0 * t)


def bell(x, c, w):
    return np.exp(-(((x - c) / w) ** 2))


def pattern(name, v, t, w, param):
    a1, a2, a3, a4, a5 = param
    x, y, z = v.T
    a = abs(x)
    A = adjacency(t, len(v))
    count = np.maximum(1, A.sum(1).A)
    goal = v.copy()
    if name == "shirt":
        sleeves = w[:, 6] + w[:, 15]
        tissue = (
            ease((y - 1126.0) / 55.0)
            * ease((1331.0 - y) / 74.0)
            * ease((a - 57.0) / 45.0)
            * ease((218.0 - a) / 66.0)
        )
        dx = (
            (sleeves - 0.55) * np.sign(x) * (a1 + a2 * bell(y, 1228.0, 27.0) * bell(z, -31.0, 46.0))
        )
        goal[:, 1] += tissue * a3 * (sleeves - 0.5)
        goal[:, 2] += tissue * a4 * (sleeves - 0.5)
    else:
        tissue = ease((y - 625.0) / 78.0) * ease((864.0 - y) / 58.0) * ease((103.0 - a) / 66.0)
        side = w[:, 10] - w[:, 19]
        dx = side * (a1 + a2 * bell(z, -60.0, 46.0))
        goal[:, 1] += tissue * a3 * bell(y, 774.0, 29.0) * (1.0 - abs(side))
        goal[:, 2] += tissue * a4 * side
    goal[:, 0] += tissue * dx
    for j in range(int(a5)):
        goal += 0.44 * tissue[:, None] * (A @ goal / count - goal)
    return goal


def fit(job, name):
    param = (29, 21, 0, 0, 9) if name == "shirt" else (16, -2, 8, -3, 6)
    v, t, w = [job[name + "_" + k] for k in ("v", "t", "w")]
    goal = pattern(name, v, t, w, param)
    q = goal.copy()
    contacts = set()
    for i in range(6):
        aligned(v, t, q, goal, contacts)
        points = (q / 1000.0).astype("f").astype(float) * 1000.0
        mesh = BVHTree.FromPolygons(points.tolist(), t.tolist(), all_triangles=True)
        hits = np.array(
            [(i, j) for i, j in mesh.overlap(mesh) if i < j and not set(t[i]).intersection(t[j])]
        )
        if not len(hits):
            break
        contacts.update(map(tuple, hits))
    if len(hits):
        raise ValueError(f"Uniform {name} retains {len(hits)} crossed triangles")
    print(f"Uniform {name}: untangled in {i + 1} passes")
    return q


if __name__ == "__main__":
    # Replay the garment solve alone for the independent rig check.
    source, target = sys.argv[sys.argv.index("--") + 1 :]
    with np.load(source) as data:
        np.savez(
            target, **{name: fit(data, name) for name in ("shirt", "pants") if name + "_v" in data}
        )
