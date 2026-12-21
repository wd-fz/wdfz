"""Worn rubber-soled school trainers. Four laces and a rolled canvas toe."""

import numpy as np
from meshutil import vertex_normals, weld
from pupils.shape import bell, ease
from wraith import chart, oxford

SPACING = 81.24
SPLAY = 0.075
LENGTH = 0.941


def sole(z):
    last = oxford.lasts()
    floor = np.interp(z, last[:, 0], last[:, 2])
    band = np.interp(z, last[:, 0], last[:, 3])
    arch = ease((z + 89.0) / 66.0) * ease((11.0 - z) / 19.0)
    flat = (1.0 - 0.97 * arch) * floor
    top = band - 10.7 * ease((z + 63.0) / 73.0)
    return floor, band, flat, top


def trainer(v):
    x, y, z = v.T
    # Carry the sidewall continuously across the shallow arch. Leave
    # the lifted toe, heel bevel and floor contacts of the tread intact.
    floor, band, flat, rubber = sole(z)
    rise = y - band
    width = abs(x) - 130.0 + 0.104 * z
    y[:] = np.where(
        rise < 0.0,
        rubber + rise * (rubber - flat) / (band - floor),
        y + (rubber - band) * ease((49.0 - rise) / 49.0),
    )
    front = ease((-z - 99.0) / 69.0)
    rim = ease(y / 16.0)
    top = ease((y - 14.0) / 24.0)
    ankle = ease((y - 65.0) / 66.0)
    roll = bell(z, -132.0 + 0.048 * width, 4.11)
    toe = bell(z, -164.0 + 0.00082 * width**2, 37.0)
    ridge = 1.61 * roll - 1.24 * bell(z, -126.0 + 0.048 * width, 6.54)
    y += top * (ridge + 1.62 * toe - ankle * 2.87)
    y += rim * (5.72 * front + 2.91 * (1.0 - front))
    y -= 2.8 * bell(z, -11.0, 21.0) * bell(y, 22.0, 11.71) * ease(y / 8.0)
    x += np.sign(x) * width * (0.066 * front - 0.039) * (0.49 + 0.51 * top)
    z += top * (2.94 * front - 0.036 * width * toe)


def shoes(p):
    vs = []
    fs = []
    us = []
    for i, (q, f, tex, n) in enumerate(oxford.shoe(trainer)):
        if i in (1, 6, 7):
            continue
        fs.append(f + sum(map(len, vs)))
        us.append(tex)
        vs.append(q)
    v = np.vstack(vs)
    half = len(v)
    v = np.vstack([v, v * [-1.0, 1.0, 1.0]])
    t = np.vstack(fs)
    t = np.vstack([t, t[:, ::-1] + half])
    uv = np.vstack(us) / 192.0
    x, _y, z = v.T
    side = np.sign(x)
    dx = (abs(x) - 130.0) * 0.899
    depth = (z - 6.0) * LENGTH
    x[:] = side * (SPACING + dx * np.cos(SPLAY) - depth * np.sin(SPLAY))
    z[:] = 2.0 + dx * np.sin(SPLAY) + depth * np.cos(SPLAY)
    q, f, b = weld(v, t, tol=0.0002)
    chart.install(p, v, t, np.vstack([uv, uv]), vertex_normals(q, f)[b])
    p["JOINTS_0"], p["WEIGHTS_0"] = oxford.weights(v)


def pose(a):
    from wraith import stride

    shoes(a.parts[2])
    clear = [1.64, 1.27, 1.02, 1.16, 0.974, 1.16, 1.136, 1.21, 0.49]
    stride.fit(a, 2, 865.6, 1.0, clear)
    stride.settle(a, 0.49, 0.78, 3.9)
    overhead(a)


def overhead(a):
    from scipy.spatial.transform import Rotation

    # Preserve the beat and width of the lateral and forward raises.
    # Share the overhead lift between upper arm and elbow so the
    # underarm does not invert as the arms swing past horizontal.
    drill = next(c for c in a.doc["animations"] if c["name"] == "drill_loop")
    for channel in drill["channels"]:
        node = channel["target"]["node"]
        side = 1 if node in (7, 8) else -1
        target = [110.0, 23.2 * side, 17.8 * side] if node in (7, 16) else [58.8, 0.0, 0.0]
        index = drill["samplers"][channel["sampler"]]["output"]
        q = a.g.accessor(index).copy()
        q[4:6] = Rotation.from_euler("XYZ", target, degrees=True).as_quat()
        a.stream(index, q)
