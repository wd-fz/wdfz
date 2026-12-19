"""X03: short, dropped-shoulder cardigan with a turned hem and ribbed cuffs."""

import numpy as np
from pupils.shape import bell, ease
from wraith import bind, coat, stitch


def measurements():
    # The opening turns from a standing rib at the nape to a V ending
    # just above the first button. Widths and drops in millimetres.
    top = np.array(
        [
            [74.0, 73.0, -19.0, 52.5, 1474.0, 1503.0, 1521.0],
            [78.0, 76.0, -19.0, 54.0, 1471.0, 1511.0, 1533.0],
            [85.0, 80.0, -18.0, 55.5, 1473.0, 1516.0, 1540.0],
            [90.0, 86.0, -16.0, 56.7, 1472.0, 1512.0, 1536.0],
            [98.0, 90.0, -14.0, 57.9, 1466.0, 1502.0, 1523.0],
            [112.0, 98.0, -11.0, 59.0, 1459.0, 1491.0, 1510.0],
            [128.0, 106.0, -8.0, 58.0, 1451.0, 1481.0, 1497.0],
            [143.0, 113.0, -5.0, 56.0, 1444.0, 1471.0, 1486.0],
            [153.0, 119.0, -2.0, 52.0, 1437.0, 1463.0, 1476.0],
            [158.0, 122.0, -1.0, 47.0, 1426.0, 1451.0, 1466.0],
            [162.0, 124.0, -1.0, 42.0, 1416.0, 1436.0, 1452.0],
            [164.0, 126.0, 0.0, 36.0, 1405.0, 1417.0, 1436.0],
            [165.0, 129.0, 0.0, 29.0, 1393.0, 1398.0, 1419.0],
            [164.0, 131.0, 1.0, 22.0, 1381.0, 1381.0, 1397.0],
            [162.0, 132.0, 2.0, 15.0, 1368.0, 1363.0, 1371.0],
            [159.0, 133.0, 3.0, 7.0, 1356.0, 1345.0, 1344.0],
            [157.0, 134.0, 3.0, 0.0, 1344.0, 1326.0, 1322.0],
            [154.0, 134.0, 4.0, 0.0, 1327.0, 1309.0, 1301.0],
            [153.0, 134.0, 4.0, 0.0, 1307.0, 1292.0, 1281.0],
        ]
    )
    lower = np.array(
        [
            [1268.0, 151.0, 132.0, 4.0],
            [1248.0, 150.0, 131.0, 4.0],
            [1228.0, 149.0, 129.0, 4.0],
            [1202.0, 148.0, 127.0, 4.0],
            [1178.0, 147.0, 125.0, 4.0],
            [1155.0, 147.0, 123.0, 3.0],
            [1134.0, 147.0, 122.0, 2.0],
            [1109.0, 149.0, 122.0, 2.0],
            [1083.0, 150.0, 123.0, 2.0],
            [1058.0, 152.0, 125.0, 2.0],
            [1036.0, 154.0, 127.0, 2.0],
            [1016.0, 157.0, 130.0, 2.0],
            [1001.0, 159.0, 132.0, 2.0],
            [992.0, 158.0, 131.0, 2.0],
            [987.0, 155.0, 128.0, 2.0],
            [980.0, 155.0, 127.0, 2.0],
            [964.0, 155.0, 128.0, 2.0],
            [951.0, 156.0, 129.0, 2.0],
            [946.0, 155.0, 128.0, 2.0],
            [943.0, 152.0, 125.0, 2.0],
            [945.0, 149.0, 122.0, 2.0],
            [953.0, 148.0, 121.0, 2.0],
        ]
    )
    h, r, d, z = lower.T
    return np.vstack([top, np.c_[r, d, z, np.zeros(len(h)), h, h, h]])


def shell():
    q, t, edges = coat.shell(measurements())
    x, y, z = q.transpose(2, 0, 1)
    a = np.linspace(0.0, 2.0 * np.pi, 69)[None, :]
    u = np.minimum(np.arange(69), 68 - np.arange(69))[None, :]
    i = np.arange(len(q))[:, None]
    # Asymmetric button band in the centre front, then two knit
    # selvedges curving towards the back of the neck.
    atfront = ease((13.0 - u) / 8.0)
    roll = bell(u, 1.7, 1.4) * ease((i - 2.0) / 4.0)
    middle = ease((i - 14.0) / 4.0) * atfront
    gather = bell(i, 32.0, 2.9)
    r = 4.1 * roll + middle * (2.74 * bell(u, 0.0, 1.45) - 2.17 * bell(u, 1.75, 0.59))
    z -= r
    # Pinches and diagonal pull lines at the buttons and waistband.
    side = np.sign(x)
    ease_in = ease((i - 7.0) / 11.0)
    center = ease((i - 14.0) / 5.0) * ease((36.0 - i) / 5.0)
    belly = bell(abs(x), 78.0, 48.0) * ease((-z - 24.0) / 53.0)
    draw = bell(y + 0.258 * abs(x) + 6.1 * side, 1014.0, 18.0) - 0.67 * bell(
        y + 0.226 * abs(x), 1035.0, 12.0
    )
    draw += 0.68 * bell(y + 0.19 * abs(x) - 7.31 * side, 1108.0, 24.0) - 0.59 * bell(
        y + 0.23 * abs(x), 1134.0, 22.0
    )
    r = 4.8 * draw * belly * center
    r += center * (1.95 * np.sin(7.0 * a + 0.024 * y) + 2.63 * np.sin(13.0 * a - 0.009 * y))
    r += (
        bell(y, 1305.0, 173.0)
        * ease_in
        * (2.24 * np.sin(5.0 * a + 0.032 * y) + 1.21 * np.cos(19.0 * a + 0.014 * y))
    )
    r += gather * (1.41 * np.sin(14.0 * a + 2.37) + 1.43 * np.sin(23.0 * a - 0.22))
    z -= np.cos(a) * r
    x += np.sin(a) * r
    x += middle * (2.58 * np.sin(0.0214 * y) + 1.41 * np.sin(0.053 * y) + 1.44)
    hem = ease((1105.0 - y) / 122.0)
    y += hem * (
        5.49 * np.sin(3.0 * a - 1.4) + 3.36 * np.cos(5.0 * a + 0.91) + 1.41 * np.sin(11.0 * a)
    )
    y -= hem * ease((z - 7.0) / 69.0) * 9.7
    # Pull the centre of the two fronts up under the last button.
    y += 42.7 * hem * atfront * ease((36.0 - abs(x - 1.4)) / 35.3)
    q[16:, -1] = q[16:, 0]
    return q, t, edges


def sleeve(cut, side):
    q, t = coat.sleeve(cut, side)
    a = np.linspace(0.0, 2.0 * np.pi, q.shape[1])[None, :]
    c, s = np.cos(a), np.sin(a)
    i = np.arange(len(q))[:, None]
    x, y, z = q.transpose(2, 0, 1)
    w = ease((i - 0.31) / 10.22)
    elbow = bell(i, 15.0, 2.3)
    # Loose wool over a narrow forearm. The upper section has a
    # deeper fold on the inside where it catches against his ribs.
    depth = 1.86 * np.sin(7.0 * a + 0.991 * i) + np.cos(9.0 * a + 0.73 * i)
    crease = np.sin(0.091 * y - 1.93 * c + 0.93 * side) + 0.53 * np.sin(0.137 * y + 2.65 * s - 0.78)
    puff = crease * (2.18 * elbow + 4.17 * bell(i, 21.47, 2.92))
    d = (depth + puff) * ease((26.0 - i) / 3.8)
    gather = ease((i - 19.0) / 5.0)
    x += w * side * ((-9.43 + d) * c - 13.19 - 18.0 * gather)
    z += w * ((-10.97 + d) * s - 2.0 * gather)
    y += w * (2.63 * c + 2.64 * s + 2.26 * np.sin(3.0 * a + 0.97 * i) * ease((26.0 - i) / 2.9))
    y -= ease((i - 11.0) / 14.0) * (39.7 if side > 0 else 9.26)
    # Ribbed cuffs taper past the bunched-up sleeves.
    f = ease((i - 22.0) / 3.0)
    pull = 4.9 * np.cos(a - 0.8) * bell(i, 26.0, 4.1)
    x -= side * 1.23 * c * f
    z -= 2.85 * s * f
    y += pull
    y[23:] -= np.array([0.0, 3.0, 9.0, 22.0, 22.0, 22.0, 22.0])[:, None]
    for _ in range(2):
        q[11:24] += 0.171 * (q[10:23] + q[12:25] - 2.0 * q[11:24])
    q[0] = cut[(np.arange(len(cut) + 1) * side) % len(cut)]
    q[:, -1] = q[:, 0]
    return q, t


def body():
    q, t, edges = shell()
    # Develop before relaxing the armholes. Interior samples of the
    # sleeve cut are unused and must not stretch the adjoining UVs.
    uv = stitch.island(q, 7.0, 1090.0, 7.0, 1017.0)
    v = q.reshape(-1, 3)
    arms = [sleeve(v[idx], s) for idx, s in zip(edges, [1, -1])]
    panels = [(v, t)] + [(s.reshape(-1, 3), f) for s, f in arms]
    stitch.joinery(panels)
    # Turn the shoulder in and let the loose outer elbow fall.
    # Apply to both halves of the armhole, preserving the sewn edge.
    for p, _ in panels:
        x, y, z = p.T
        span = abs(x)
        drop = ease((y - 1162.0) / 110.0) * ease((span - 142.0) / 104.0)
        x -= np.sign(x) * (10.16 * drop + 4.93 * drop * bell(y, 1416.0, 92.0))
        y -= (
            (6.7 + 2.7 * np.tanh(x / 14.0))
            * ease((span - 92.0) / 130.0)
            * ease((y - 1261.0) / 161.0)
        )
    yield v, t, uv, *bind.trunk(v)
    for (s, f), side, l in zip(arms, [1, -1], [1104.0, 1576.0]):
        j, w = bind.arm(s, side)
        j[: len(s[0])], w[: len(s[0])] = bind.trunk(s[0])
        yield s.reshape(-1, 3), f, stitch.island(s, l, l + 461.0, 7.0, 487.0), j, w
