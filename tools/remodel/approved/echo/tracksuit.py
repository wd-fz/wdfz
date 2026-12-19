"""The gathered navy windbreaker and contrasting shirt of the seated pupil."""

import numpy as np
from blank import collar, fingers, knit, shirt, worsted
from meshutil import vertex_normals, weld
from pupils.shape import bell, ease
from scipy.interpolate import PchipInterpolator
from tutor import jacket
from wraith import chart, stitch


def panels():
    panels = list(knit.body())
    panels.append(shirt.front(panels[0]))
    panels.append(collar.stand(panels[0], panels[3]))
    panels.extend(collar.points(panels[4], side) for side in [1, -1])
    tailor = PchipInterpolator(
        [0.0, 860.0, 936.0, 985.0, 1042.0, 1155.0, 1281.0, 1344.0, 1420.0, 1461.0, 1500.0, 1542.0],
        [0.0, 784.0, 869.0, 920.0, 975.0, 1088.0, 1218.0, 1278.0, 1341.0, 1377.0, 1409.0, 1440.0],
    )
    for k, (v, t, uv, j, w) in enumerate(panels):
        x, y, z = v.T
        side = np.sign(x)
        a = abs(x)
        height = tailor(y)
        body = ease((a - 76.0) / 99.0)

        neck = ease((y - 1456.0) / 79.0)
        # A dropped shoulder over her thinner upper arm. The position of
        # this seam is shared on the sleeve and on the torso UV islands.
        x -= side * body * (7.63 + 1.8 * bell(y, 1178.0, 123.0))
        z *= 1.0 - 0.09 * ease((1491.0 - y) / 123.0)
        y[:] = height - 16.81 * ease((height - 1331.0) / 111.0)
        y -= neck * (6.6 + 10.11 * ease((-z - 31.0) / 52.0))
        x += side * neck * bell(a, 57.0, 26.0) * 6.6
        z -= neck * ease((-z - 17.0) / 63.0) * 3.47
        z += 4.37 * neck * ease((z - 9.0) / 33.0)
        x += 2.37 * neck * ease((z + 27.0) / 29.0) * np.tanh(x / 28.0)
        if k == 0:
            fluted(v)
        if k in (5, 6):
            z -= ease((-z - 74.0) / 41.0) * ease((a - 24.0) / 22.0) * 9.83
        if k in (1, 2):
            arm = v.reshape(-1, 37, 3)
            cuffs(arm, 1 if k == 1 else -1)
            if k == 1:
                right = arm.copy()
            else:
                rings = np.arange(30)[:, None]
                side = np.linspace(0.0, np.pi * 2.0, 37)[None, :]
                fold = (
                    ease(rings / 4.0)
                    * ease((13.0 - rings) / 5.0)
                    * ease((1.46 - abs(side - np.pi)) / 0.71)
                )
                fit = right * [-1.0, 1.0, 1.0]
                fit[:, :, 0] -= 1.87 * ease((13.0 - rings) / 5.0)
                arm += (fit - arm) * fold[:, :, None]
            j = j.copy()
            w = w.copy()
            j[:37], w[:37] = jacket.trunk(arm[0])
            # Carry the lift over the rounded sleeve head. The underarm
            # joins later than the tape that comes off the shoulder.
            ring = np.arange(1, 12)[:, None]
            turn = np.cos(np.linspace(0.0, 2.0 * np.pi, 37))[None, :]
            lift = ease((ring - 1.0 + turn) / 10.0)
            blend = w.reshape(-1, 37, 4)[1:12]
            blend[:, :, 0] = 1.0 - lift
            blend[:, :, 1] = lift - blend[:, :, 2]
        else:
            j, w = jacket.trunk(v)
        yield v, t, uv, j, w


def fluted(v):
    x, y, z = v.T
    a = abs(x)
    front = ease((-z - 22.0) / 65.0)
    waist = ease((1181.0 - y) / 102.0)
    edge = ease((985.0 - y) / 116.0)
    y -= edge * front * 41.03 * ease((36.0 - abs(x - 1.4)) / 35.3)
    x += np.sign(x) * waist * ease((a - 57.0) / 77.0) * (0.61 + 1.47 * edge)
    z += z * waist * 0.039
    # Soft, short folds over the rib. Neither the zip nor the broad
    # pale panel at the top gets a regular pattern of vertical pleats.
    track = a + 0.293 * (y - 977.0) - 6.0 * np.sign(x)
    pinch = bell(track, 88.0, 7.8) - 0.63 * bell(track, 102.0, 8.21)
    fan = 0.71 * np.cos(0.187 * a - 0.037 * y) + np.cos(0.142 * x + 0.034 * y)
    hem = bell(y, 943.0, 37.7) * ease((y - 910.0) / 20.0)
    gather = hem * (4.48 * fan + 6.12 * pinch) * ease((a - 13.0) / 16.0)
    z += np.sign(z) * gather * ease((abs(z) - 46.0) / 48.0)
    x += np.sign(x) * gather * 0.65 * ease((a - 94.0) / 52.0)
    y += 0.41 * gather


def cuffs(q, side):
    i = np.arange(len(q))[:, None]
    a = np.linspace(0.0, 2.0 * np.pi, 37)[None, :]
    x, y, z = q.transpose(2, 0, 1)
    lower = ease((i - 10.0) / 15.0)
    y += lower * (42.0 + 15.0 * side)
    z += lower * 3.04
    x += side * lower * 11.87
    inner = bell(i, 20.1, 2.89)
    ridges = np.cos(0.134 * y + 3.11 * np.sin(a)) - 0.51 * np.sin(0.212 * y - 4.2 * a + 1.6 * side)
    pull = (0.63 * np.sin(a * 6.0 + 0.47 * i) + np.cos(a * 8.0 + 0.23 * i)) * 2.32
    r = inner * (2.7 * ridges + pull) + 3.96 * bell(i, 22.51, 1.76)
    x += side * r * np.cos(a)
    z += r * np.sin(a)
    y += inner * np.cos(a + 0.62 * i) * 3.26
    q[:, -1] = q[:, 0]


def trousers():
    for side, u in [(1, 1102.0), (-1, 1376.0)]:
        q, t = worsted.cloth(side)
        worsted.ease_seam(q)
        belt = q[:6].copy()
        x, y, z = q.transpose(2, 0, 1)
        leg = ease((764.0 - y) / 571.0)
        low = ease((370.0 - y) / 286.0)
        x -= side * leg * 4.33
        front = ease((6.0 - z) / 76.0)
        fold = y + z * 0.17 + side * 0.53 * (abs(x) - 81.0)
        crush = bell(fold, 143.0 + 6.0 * side, 18.0) - 0.69 * bell(fold, 159.0, 19.0)
        slant = y - side * 0.39 * (abs(x) - 82.0)
        crease = bell(slant, 211.0, 21.0) - 0.48 * bell(slant, 242.0, 15.0)
        tuck = crush + crease * 0.77
        axis = (side * x - 81.0) / 71.0
        x += side * low * axis * (2.44 + 6.13 * tuck)
        z -= front * (6.94 * tuck + 4.13 * low)
        z += ease((z - 3.0) / 46.0) * 2.41 * low
        y += low * (0.91 + 0.37 * side) * np.cos(0.068 * x) * 4.7
        y += front * low * (3.13 * tuck - 5.16 * bell(y, 151.0, 57.31))
        q[:6] = belt
        q[:, -1] = q[:, 0]
        v = q.reshape(-1, 3)
        yield v, t, stitch.island(q, u, u + 260.0, 502.0, 1016.0), *worsted.weights(v, side)


def hands(p, raised=None):
    fields = fingers.fit(p,raised)
    v = p["POSITION"].astype(float) * 1000.0
    x, y, z = v.T
    side = np.sign(x)
    x[:] = side * (196.7 + 4.7 * ease((y - 811.0) / 99.0) + 0.906 * (abs(x) - 198.0))
    y[:] = 869.0 + 0.915 * (y - 929.0)
    z[:] = -27.4 + 0.933 * (z + 28.8)
    t = p["indices"].astype(int)
    q, f, b = weld(v, t, 0.0002)
    chart.install(p, v, t, p["TEXCOORD_0"].astype(float), vertex_normals(q, f)[b])
    # The thumb is in opposition here and follows the palm. Bending
    # its tip on the index-finger joint folds back the thumbnail.
    w = p["WEIGHTS_0"]
    thumb = np.tile(fields[:, 2] == 4.0, 2)
    palm = w[thumb, 2] * ease((803.9 - y[thumb]) / 18.0)
    w[thumb, 1] += palm
    w[thumb, 2] -= palm
    return fields
