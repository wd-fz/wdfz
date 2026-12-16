"""Local profile, contact and facing preservation for the closed mouth of R03.
All coordinates are millimetres. Runs only in the offline Blender step.
"""

import numpy as np
from condition import constrain, unit
from mathutils.bvhtree import BVHTree
from scipy import sparse


def ease(a):
    return np.clip(a, 0.0, 1.0) ** 2 * (3.0 - 2.0 * np.clip(a, 0.0, 1.0))


def bell(x, mu, width):
    return np.exp(-0.5 * ((x - mu) / width) ** 2)


def press(q):
    x, y, z = q.T
    d = abs(x + 0.80)
    # Close with locally affine deformation so the rolled corners are not sheared.
    centre = 1528.48
    Y = y - centre
    area = ease((36.0 - d) / 11.0) * ease((-z - 53.0) / 28.0) * ease((10.0 - abs(Y)) / 7.0)
    y -= area * (0.812 * Y)


def refine(q, t):
    e = np.vstack([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    n = len(q)
    A = sparse.csr_matrix((np.ones(len(e)), e.T), shape=(n, n))
    A = A + A.T
    A.data[:] = 1.0
    A = sparse.diags(1.0 / np.maximum(A.sum(1).A1, 1.0)) @ A
    x, y, z = q.T
    d = abs(x + 0.8)
    # Lift the triangular troughs under the outer thirds of the lip. Work
    # uniformly through the thickness of each fold.
    tissue = ease((-z - 42.0) / 35.0) * ease((y - 1493.0) / 17.0) * ease((1554.0 - y) / 17.0)
    z -= 3.83 * bell(d, 24.5, 6.9) * tissue
    z += 0.84 * bell(d, 0.0, 14.0) * bell(y, 1536.0, 3.0) * tissue
    z -= 0.65 * bell(d, 0.0, 11.0) * bell(y, 1525.0, 3.0) * tissue
    # Round transition to the mandible.
    w = ease((1535.0 - y) / 15.0) * ease((y - 1479.0) / 12.0) * ease((-z - 27.0) / 30.0)
    w *= 0.43 * (1.0 - ease((d - 43.0) / 15.0)) + 0.088
    w *= 1.0 - 0.83 * ease((y - 1514.0) / 8.0) * ease((20.0 - d) / 8.0)
    w = np.maximum(w, 0.45 * ease((d - 20.0) / 9.0) * tissue)
    for i in range(4):
        q += w[:, None] * (A @ q - q)
    # Reference profile from the nasal base to the chin.
    z -= 2.37 * bell(y, 1502.0, 7.8) * bell(d, 0.0, 13.0) * ease((-z - 78.0) / 16.0)
    z -= 1.07 * bell(y, 1559.0, 6.0) * bell(d, 0.0, 8.0) * ease((-z - 109.0) / 10.0)
    z -= 1.12 * bell(y, 1523.0, 2.8) * bell(d, 0.0, 10.0) * ease((-z - 79.0) / 18.0)


def blend(v, t, initial, target, threshold=0.065):
    n = len(initial)
    e = np.vstack([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    A = sparse.csr_matrix((np.ones(len(e)), e.T), shape=(n, n))
    A = A + A.T
    A.data[:] = 1.0
    A = sparse.diags(1.0 / np.maximum(A.sum(1).A1, 1.0)) @ A

    def tri(points):
        a, b, c = points[t].transpose(1, 0, 2)
        return np.cross(b - a, c - a)

    f0 = tri(v)
    n0 = unit(f0)
    a0 = np.linalg.norm(f0, axis=1)
    alpha = np.ones(len(v))
    for step in range(100):
        q = initial + (target - initial) * alpha[:, None]
        points = (q / 1000.0).astype("f").astype(float) * 1000.0
        f = tri(points)
        blocked = (a0 > 1.0e-10) & (
            (n0 * f).sum(1) < np.maximum(threshold * a0, threshold * np.linalg.norm(f, axis=1))
        )
        mesh = BVHTree.FromPolygons(points.tolist(), t.tolist(), all_triangles=True)
        hits = np.array(
            [(i, j) for i, j in mesh.overlap(mesh) if i < j and not set(t[i]).intersection(t[j])]
        )
        if len(hits) > 0:
            blocked[hits] = True
        if not blocked.any():
            print("relaxed after", step, "local steps", alpha.min(), alpha.mean())
            return q
        pen = np.zeros(n)
        pen[t[blocked]] = 1.0
        for _ in range(3):
            pen = np.maximum(pen, 0.19 * pen + 0.81 * (A @ pen))
        alpha -= 0.109 * pen
        alpha = np.minimum(alpha, 0.24 * alpha + 0.76 * (A @ alpha))
        alpha = np.maximum(alpha, 0.0)
    raise ValueError("shape change")


# Separating-axis test on the two face normals and nine edge cross products.
# Move only vertices inside the overlap interval towards the nearer plane.
def axes_correction(q, t, hits):
    P, Q = q[t[hits]].transpose(1, 0, 2, 3)
    x = P[:, [1, 2, 0]] - P
    y = Q[:, [1, 2, 0]] - Q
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
    l, r, d = l[ii], r[ii], dirs[ii]
    mid = 0.5 * (r.min(1) + l.max(1))
    weights = np.stack(
        (np.minimum(0.0, mid[:, None] - 0.010 - l), np.maximum(0.0, mid[:, None] + 0.010 - r)), 1
    )
    delta = np.zeros_like(q)
    np.add.at(delta, t[hits], weights[:, :, :, None] * d[:, None, None, :])
    count = np.bincount(t[hits].ravel(), minlength=len(q))
    return delta / np.maximum(count, 1)[:, None]


def finish(v, t, q):
    press(q)
    constrain(v, t, q, min_area=0.10, min_cos=0.11)
    for _ in range(48):
        points = (q / 1000.0).astype("f").astype(float) * 1000.0
        tree = BVHTree.FromPolygons(points.tolist(), t.tolist(), all_triangles=True)
        hits = np.array(
            sorted((i, j) for i, j in tree.overlap(tree) if i < j and not set(t[i]).intersection(t[j]))
        )
        if not len(hits):
            break
        q += 1.25 * axes_correction(q, t, hits)
        constrain(v, t, q, min_area=0.10, min_cos=0.11, verbose=False)
    else:
        raise ValueError("Unable to close R03 lips without overlap")
    goal = q.copy()
    refine(goal, t)
    constrain(v, t, goal, min_area=0.10, min_cos=0.11)
    q[:] = blend(v, t, q, goal)
    goal = q.copy()
    x, y, z = goal.T
    d = abs(x + 0.73)
    z -= 3.92 * bell(d, 24.6, 3.32) * bell(y, 1529.1, 10.8) * ease((-z - 69.0) / 13.0)
    q[:] = blend(v, t, q, goal)
    x, y, z = q.T
    y -= 1.31 * ease((-z - 20.0) / 40.0) * ease((1588.0 - y) / 31.0) * ease((y - 1476.0) / 16.0)
    # Final pass in millimetres. Carry the inside and outside of each
    # fold together, then check the actual float32 envelope again.
    q[:] = blend(v, t, q, sculpt_features(q, t), threshold=0.026)
    # Smooth compression normal to the seam. At the tips the old
    # contour is already flat, so use the measured corner height.
    goal = q.copy()
    x, y, z = q.T
    r = abs(x + 0.82)
    mid = 1527.24 + 0.46 * bell(r, 5.75, 3.6) - 0.13 * ease((r - 11.0) / 6.0)
    h = y - mid
    f = ease((-z - 62.0) / 14.0) * ease((26.0 - r) / 5.0) * bell(h, 0.0, 1.13)
    goal[:, 1] -= 0.56 * f * h
    q[:] = blend(v, t, q, goal, threshold=0.017)


def sculpt_features(initial, t):
    q = initial.copy()
    x, y, z = initial.T
    a = abs(x + 0.8)
    face = ease((-z - 53.0) / 26.0)
    lip = ease((38.0 - a) / 12.0) * ease((26.0 - abs(y - 1527.0)) / 15.0) * ease((-z - 45.0) / 25.0)
    crest = 0.04 + 0.52 * bell(a, 5.6, 3.1) - 0.51 * ease((a - 9.0) / 10.0) + 0.05 * np.sin(0.3 * x)
    q[:, 1] += lip * (crest - 0.07 * (y - 1527.15) * bell(y, 1527.15, 5.1))
    q[:, 2] -= lip * bell(a, 0.0, 12.0) * (1.59 * bell(y, 1521.0, 2.83) + 0.22 * bell(y, 1536.0, 2.6))
    q[:, 0] -= 0.041 * (x + 0.8) * lip
    # The nose wing rolls behind the tip. Keep a rounded columella
    # between the two nostrils and carry it into the philtrum.
    nose = ease((-z - 84.0) / 19.0) * bell(y, 1556.9, 8.5) * bell(x, 0.0, 13.0)
    q[:, 0] -= nose * np.tanh(x * 0.16) * 2.12
    q[:, 1] -= nose * bell(x, 0.0, 3.0) * 0.67
    q[:, 2] -= 1.62 * bell(y, 1551.7, 4.7) * bell(x, 0.0, 3.8) * face
    q[:, 2] += 0.58 * bell(y, 1559.0, 5.4) * bell(x, 0.0, 8.0) * face
    # The two alar sulci should flow out towards the cheek. Lift the
    # hollow below the nostril and preserve a shallower midline groove.
    target = -110.6 + 0.0195 * a * a + 0.131 * (y - 1543.0)
    target += 0.84 * bell(a, 0.0, 1.92) - 0.41 * bell(a, 3.7, 1.4)
    f = ease((y - 1531.6) / 9.0) * ease((1553.6 - y) / 6.7)
    f *= ease((27.0 - a) / 11.0) * ease((-z - 71.0) / 21.0)
    gap = z - target
    q[:, 2] -= 0.82 * f * (0.50 * gap + 0.5 * np.sqrt(gap * gap + 0.36))
    q[:, 2] += f * bell(a, 0.0, 2.7) * bell(y, 1543.9, 3.7) * 1.04
    main = bell(y, 1531.0, 15.0) * bell(a, 46.0, 10.0) * ease((-z + 19.0) / 24.0)
    q[:, 0] += np.sign(x) * main * 1.39
    q[:, 2] -= 0.96 * main * face
    # Break the straight transition under the lip and between the jaw
    # angles. Only the outer shell is affected.
    n = len(q)
    e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    A = sparse.csr_matrix((np.ones(len(e)), e.T), shape=(n, n))
    A = A + A.T
    A.data[:] = 1.0
    A = sparse.diags(1.0 / np.maximum(A.sum(1).A1, 1.0)) @ A
    w = face * bell(y, 1551.6, 3.6) * bell(x, 0.0, 4.4) * 0.33
    w += 0.37 * face * bell(y, 1528.0, 9.0) * bell(a, 25.0, 4.1)
    w += 0.34 * bell(y, 1534.0, 12.0) * bell(a, 49.0, 7.5) * ease((-z + 28.0) / 33.0)
    w += 0.18 * face * bell(y, 1510.0, 5.1) * bell(x, 0.0, 15.0)
    for _ in range(4):
        q += w[:, None] * (A @ q - q)
    return q
