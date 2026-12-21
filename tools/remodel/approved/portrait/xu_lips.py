"""R04. Correct the lip line and its return inside the mouth in Blender."""

import numpy as np
from commissure import bell, blend, ease
from scipy import sparse


def join(v, t, q):
    orig = q.copy()
    x, y, z = orig.T
    a = abs(x + 4.36)
    seam = 1503.38 + 0.26 * bell(a, 6.9, 4.2) - 1.31 * ease((a - 8.0) / 10.9) - 0.028 * (x + 4.36)
    dy = y - seam
    # first adjust the underlying volume, then lift the rolled lip.
    near = ease((-z - 40.0) / 38.0) * ease((32.0 - a) / 10.0)
    drive = ease((6.6 - abs(dy)) / 4.65) * near
    phase = bell(a, 6.2, 3.4) * 0.55 - 0.14 * ease((a - 12.0) / 9.0)
    goal = q.copy()
    goal[:, 1] -= drive * (0.82 * dy - phase)
    goal[:, 2] += near * bell(dy, 10.4, 5.6) * bell(a, 0.0, 13.1) * 1.04
    goal[:, 2] -= near * bell(dy, -2.8, 4.8) * bell(a, 0.0, 12.1) * 0.48
    goal[:, 2] -= near * bell(a, 20.2, 5.3) * bell(dy, 0.0, 10.5) * 2.32
    goal[:, 2] += near * bell(a, 10.2, 5.0) * bell(y, 1530.4, 3.8) * 0.58
    goal[:, 2] -= near * bell(a, 0.0, 3.1) * bell(y, 1529.0, 4.2) * 1.06
    goal[:, 0] -= 0.22 * near * bell(y, 1512.0, 22.0)
    e = np.vstack([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    A = sparse.csr_matrix((np.ones(len(e)), e.T), shape=(len(v), len(v)))
    A = A + A.T
    A.data[:] = 1.0
    A = sparse.diags(1.0 / np.maximum(A.sum(1).A1, 1.0)) @ A
    m = near * (
        0.16 * bell(a, 0.0, 4.1) * bell(y, 1525.0, 6.0)
        + 0.28 * bell(a, 22.1, 3.4) * bell(dy, 1.0, 9.5)
    )
    m += 0.25 * bell(y, 1495.0, 14.0) * ease((-z - 39.0) / 27.0) * ease((a - 13.0) / 23.0)
    for _ in range(4):
        goal += m[:, None] * (A @ goal - goal)
    q[:] = blend(v, t, q, goal, threshold=0.039)
    out = q.copy()
    x, y, z = q.T
    a = abs(x + 3.4)
    jaw = ease((a - 23.0) / 41.0) * ease((z + 114.0) / 21.0)
    # A slight diagonal in the reference runs through the mouth and chin.
    low = ease((1575.0 - y) / 46.0) * ease((y - 1425.0) / 47.0) * ease((-z - 24.0) / 56.0)
    out[:, 0] -= (0.81 + 1.28 * ease((1535.0 - y) / 62.0)) * low
    out[:, 1] -= (0.95 * ease((1529.0 - y) / 47.0) + 0.85 * jaw * ease((x + 3.4) / 28.0)) * low
    out[:, 0] += (
        0.94
        * ease((a - 39.0) / 23.0)
        * ease((-x - 19.0) / 39.0)
        * bell(y, 1565.0, 31.0)
        * ease((-z + 19.0) / 39.0)
    )
    q[:] = blend(v, t, q, out, threshold=0.030)
    goal = q.copy()
    x, y, z = q.T
    a = abs(x + 4.53)
    tip = ease((-z - 89.0) / 16.0) * ease((24.0 - a) / 8.2)
    wing = bell(a, 11.4, 5.4) * bell(y, 1535.0, 6.2)
    nostril = bell(a, 7.3, 3.94) * bell(y, 1530.0, 3.3)
    roll = bell(a, 0.0, 3.3) * bell(y, 1528.0, 4.1)
    goal[:, 0] += 0.27 * tip * wing * np.tanh((x + 4.5) / 3.0)
    goal[:, 2] += tip * (
        1.36 * bell(a, 0.0, 10.2) * bell(y, 1535.0, 5.37) + 0.59 * wing - 0.61 * nostril - 0.66 * roll
    )
    goal[:, 1] += tip * (0.42 * bell(a, 0.0, 5.2) * bell(y, 1534.0, 4.0) - 0.47 * wing)
    # Reduce the undercut at the nostril edges; leave the nares open.
    relax = tip * (0.21 * wing + 0.24 * nostril + 0.08 * roll)
    for _ in range(3):
        goal += relax[:, None] * (A @ goal - goal)
    # The lower lip is slightly fuller toward the centre, taper the corners
    # and support the shadow directly underneath the lower lip.
    lip = ease((-z - 71.0) / 19.0) * ease((31.0 - a) / 8.0)
    goal[:, 2] -= lip * bell(a, 0.0, 13.0) * bell(y, 1498.9, 3.7) * 1.12
    goal[:, 2] -= lip * bell(a, 19.0, 4.1) * bell(y, 1502.8, 7.3) * 1.27
    goal[:, 1] += lip * 0.53 * bell(y, 1507.6, 10.0)
    goal[:, 0] += lip * 0.36 * bell(y, 1504.0, 11.0) * np.tanh((x + 5.0) / 7.0)
    q[:] = blend(v, t, q, goal, threshold=0.031)
