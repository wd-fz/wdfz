"""Two loose hands. The left index finger hangs lower than its neighbour."""

import numpy as np
from meshutil import vertex_normals, weld
from pupils.shape import ease
from wraith import chart, manus


def finger(palm, k, side):
    q, tip = manus.finger(palm, k)
    u = np.r_[np.linspace(0.0, 0.986, len(q)), 1.0]
    falling = ease(u)
    if k == 4:
        curve = np.c_[10.5 * falling, -11.3 * falling, -1.25 * falling]
    else:
        swing = [3.0, 4.1, 3.4, 3.8][k] + [1.31, 0.81, 0.38, -0.57][k] * (-side)
        length = [3.0, 2.85, 1.46, 1.21][k] + [2.3, 0.4, 0.5, 0.7][k] * (-side)
        out = [-1.15, -0.52, 1.4, 1.79][k]
        tip_flex = ease((u - 0.69) / 0.31)
        curve = np.c_[
            swing * falling - 4.79 * tip_flex,
            1.78 * tip_flex - length * ease((u - 0.47) / 0.62),
            out * ease((u - 0.14) / 0.83),
        ]
    return q + curve[:-1, None, :], tip + curve[-1]


def fit(p, raised=None):
    models = []
    for side in [1, -1]:
        q, t, uv, n, fields = manus.charts(raised if raised and side > 0 else lambda palm, k: finger(palm, k, side))
        j, w = manus.weights(q * [side, 1.0, 1.0])
        x, y, z = q.T
        low = ease((950.0 - y) / 101.0)
        # Match the cuffs without narrowing the palm at the thumb.
        wrist = ease((y - 908.0) / 39.0)
        x[:] = side * (198.0 + (x - 226.0) * (0.953 - 0.141 * wrist) + low * (2.83 + 2.0 * side))
        z[:] = z - 2.1 + low * (-14.36 + 1.14 * side) - 0.12 * wrist * (z + 30.0)
        y[:] -= 51.3 - 8.7 * ease((y - 944.0) / 55.0) + 1.53 * side
        models.append((q, t[:, ::side], uv, j, w))
    v = np.vstack([item[0] for item in models])
    f = np.vstack([models[0][1], models[1][1] + len(models[0][0])])
    u, t, b = weld(v, f, 0.0002)
    chart.install(p, v, f, np.vstack([item[2] for item in models]), vertex_normals(u, t)[b])
    p["JOINTS_0"] = np.vstack([item[3] for item in models])
    p["WEIGHTS_0"] = np.vstack([item[4] for item in models])
    return fields
