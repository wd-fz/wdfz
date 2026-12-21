"""The teacher's deep V, extended cardigan, turned cuffs and shirt."""

import numpy as np
from blank import collar, fingers, knit, shirt
from pupils.shape import bell, ease
from scipy.interpolate import PchipInterpolator
from wraith import bind

from . import stance


def trunk(v):
    body = v.copy()
    body[:, 1] += 81.0 * ease((body[:, 1] - 1041.0) / 133.0)
    return bind.trunk(body)


def panel():
    items = list(knit.body())
    items.append(shirt.front(items[0]))
    items.append(collar.stand(items[0], items[3]))
    items.extend(collar.points(items[4], side) for side in [1, -1])
    tailor = PchipInterpolator(
        [
            0.0,
            916.0,
            938.0,
            970.0,
            1030.0,
            1100.0,
            1270.0,
            1344.0,
            1420.0,
            1451.0,
            1474.0,
            1520.0,
            1540.0,
            1570.0,
        ],
        [
            0.0,
            874.0,
            893.0,
            922.0,
            989.0,
            1050.0,
            1187.0,
            1250.0,
            1366.0,
            1411.0,
            1436.0,
            1497.0,
            1521.0,
            1551.0,
        ],
    )
    for i, (v, f, uv, j, w) in enumerate(items):
        x, y, z = v.T
        side = np.sign(x)
        height = tailor(y)
        # Broader shoulders than the schoolboy's. The cuffs finish
        # level while the two shoulders still have an uneven drop.
        lower = ease((1281.0 - y) / 208.0)
        if i in (1, 2):
            height += lower * (40.5 + 14.73 * side)
            z += 6.35 * ease((1030.0 - y) / 96.0)
            x += side * lower * 6.51
        y[:] = height
        y -= 14.81 * ease((y - 1428.0) / 65.0) * ease((66.0 - z) / 78.0)
        x += side * 5.14 * ease((y - 1417.0) / 61.0) * bell(abs(x), 59.8, 28.0)
        z -= 2.6 * ease((y - 1429.0) / 31.0) * ease((-z - 19.0) / 48.0)
        body = ease((abs(x) - 52.0) / 94.0)
        x += side * (8.81 * body * bell(y, 1341.0, 132.0) + 3.21 * body * bell(y, 1041.0, 221.0))
        # Short rise between the bottom two buttonholes.
        if i in (5, 6):
            z -= 10.76 * ease((-z - 76.0) / 39.0) * ease((abs(x) - 26.0) / 22.0)
        if i == 0:
            y -= 36.58 * ease((1043.0 - y) / 103.0) * bell(x, 3.1, 29.0) * ease((-z - 22.0) / 66.0)
            x += side * 2.92 * ease((993.0 - y) / 88.0) * body
        if i in (1, 2):
            sleeve = v.reshape(-1, 37, 3)
            gather(sleeve, 1 if i == 1 else -1)
            j = j.copy()
            w = w.copy()
            j[:37], w[:37] = trunk(sleeve[0])
        else:
            j, w = trunk(v)
        yield v, f, uv, j, w
    yield from stance.slacks()


def hands(p):
    from meshutil import vertex_normals, weld
    from wraith import chart

    fields = fingers.fit(p)
    v = p["POSITION"].astype(float) * 1000.0
    x, y, z = v.T
    side = np.sign(x)
    x += side * (9.7 - 6.06 * ease((887.0 - y) / 112.0))
    z += 2.81 * ease((889.0 - y) / 96.0)
    y -= 34.1
    wrist = ease((y - 842.0) / 47.0)
    z -= wrist * 0.09 * (z + 27.0)
    x -= wrist * 0.11 * (x - side * 207.7)
    t = p["indices"].astype(int)
    q, f, b = weld(v, t, 0.0002)
    chart.install(p, v, t, p["TEXCOORD_0"].astype(float), vertex_normals(q, f)[b])
    return fields


def gather(q, side):
    """Bunched wool above the cuff and along the outer elbow."""
    x, y, z = q.transpose(2, 0, 1)
    row = np.arange(len(q))[:, None]
    a = (x * side - 207.0) / 42.0
    b = (z + 13.0) / 53.0
    # Bias-cut folds come in pairs. The inside seam has less spare
    # length and must still clear the front pocket on a backswing.
    top = y - 0.61 * (z + 11.0) + 14.2 * a - 7.0 * side
    elbow = (
        bell(top, 1126.0, 13.0) - 0.68 * bell(top, 1141.0, 10.0) + 0.81 * bell(top, 1162.0, 11.0)
    )
    diagonal = y + 0.33 * (z + 11.0) + 11.21 * a + 6.3 * side
    cuff = (
        bell(diagonal, 969.0, 13.0)
        - 0.55 * bell(diagonal, 987.0, 14.0)
        + 0.49 * bell(diagonal, 1009.0, 13.0)
    )
    seam = ease((row - 9.0) / 4.0) * ease((26.0 - row) / 2.0)
    fullness = 2.71 * bell(y, 1126.0, 117.0) + 4.13 * bell(y, 979.0, 59.0)
    fold = seam * (fullness + 5.26 * elbow + 6.61 * cuff)
    x += side * fold * a * (0.21 + 0.73 * ease((a + 0.86) / 1.13))
    z += fold * b
    y += seam * (3.17 * np.sin(0.082 * z + 1.66 * side) + 4.71 * cuff - 1.02 * elbow)
    q[:, -1] = q[:, 0]
