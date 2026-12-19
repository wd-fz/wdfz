"""Fit the collar, taper the jacket and turn up both cuffs."""

import numpy as np
from pupils.shape import avg, bell, ease, gentle, improve
from scipy.interpolate import PchipInterpolator

from .topology import angle, cylinder, loops, order, seam


def band(d, head):
    v = d["coat"]
    t = d["coat_t"]
    stitch = d["ct"]
    k = order(v, t, stitch)
    phi = angle(v)
    # Unfold the shirt in cylindrical coordinates while retaining its placket.
    A = avg(t, len(v))
    radius = 1j * phi
    a0 = np.exp(radius)
    w = a0.copy()
    tau = k.copy()
    weight = ease((k - 0.5) / 3.0) * ease((17.0 - k) / 6.0)
    for _ in range(12):
        new = A @ w
        w += weight * (0.89 * (new / np.maximum(1.0e-10, np.abs(new)) - w) + 0.052 * (a0 - w))
        tau += weight * (0.81 * (A @ tau - tau) + 0.162 * (k - tau))
    phi = np.angle(w)
    h, r = seam(phi)
    a = np.abs(np.degrees(phi))
    start = ease((a - 2.0) / 30.0)
    side = ease((a - 42.0) / 45.0)
    rear = ease((a - 84.0) / 75.0)

    def polar(front, lapel, flank, back):
        def profile(data):
            return PchipInterpolator(np.arange(18.0), data)(np.clip(tau, 0.0, 17.0))

        x = profile(front)
        x += start * (profile(lapel) - x)
        x += side * (profile(flank) - x)
        x += rear * (profile(back) - x)
        return x

    h += polar(
        [
            0.0,
            1.5,
            1.3,
            -0.4,
            -3.7,
            -8,
            -13,
            -21,
            -30,
            -39,
            -48,
            -57,
            -65,
            -75,
            -88,
            -100,
            -113,
            -126,
        ],
        [
            0.0,
            7.0,
            12.0,
            14.0,
            12.0,
            6.0,
            -2.0,
            -13.0,
            -24.0,
            -33.0,
            -41.0,
            -48.0,
            -56.0,
            -65.0,
            -77.0,
            -88.0,
            -100.0,
            -111.0,
        ],
        [
            0.0,
            8.0,
            14.0,
            16.0,
            15.0,
            12.0,
            9.0,
            5.0,
            1.0,
            -3.0,
            -5.0,
            -6.0,
            -7.0,
            -9.0,
            -12.0,
            -15.0,
            -18.0,
            -21.0,
        ],
        [
            0.0,
            7.4,
            12.2,
            13.5,
            13.3,
            12.0,
            10.0,
            8.0,
            6.0,
            4.0,
            2.0,
            1.0,
            -0.5,
            -3.2,
            -6.5,
            -10.5,
            -16.8,
            -23.1,
        ],
    )
    r += polar(
        [
            0.0,
            1.0,
            2.0,
            3.3,
            4.3,
            5.0,
            5.9,
            6.8,
            8.2,
            10.9,
            13.8,
            16.9,
            21.0,
            26.0,
            31.0,
            35.0,
            39.0,
            44.0,
        ],
        [
            0.0,
            0.6,
            1.8,
            3.5,
            5.5,
            7.1,
            8.7,
            10.0,
            11.5,
            12.9,
            14.0,
            16.0,
            19.0,
            24.0,
            30.0,
            38.0,
            46.0,
            53.0,
        ],
        [
            0.0,
            0.7,
            2.0,
            4.2,
            6.3,
            7.4,
            8.5,
            9.5,
            10.6,
            12.1,
            14.6,
            17.0,
            21.4,
            28.0,
            35.0,
            42.0,
            50.0,
            57.0,
        ],
        [
            0.0,
            0.3,
            1.2,
            3.1,
            5.0,
            6.7,
            7.4,
            7.8,
            8.2,
            8.7,
            9.2,
            10.0,
            10.8,
            12.0,
            13.0,
            14.0,
            15.0,
            16.0,
        ],
    )
    q = cylinder(phi, h, r)
    blend = ease((k - 10.0 - rear * 2.0) / 7.0)
    q += blend[:, None] * (v - q)
    q[stitch] = head[d["ring"]]
    gentle(t, q, ease((20.0 - k) / 5.0) * (0.06 + 0.27 * ease((k - 3.0) / 2.0)) * (k > 0), 3)
    return q


def press(v, t):
    cuffs = [i for i in loops(t) if len(i) in (29, 30)]
    k = order(v, t, np.hstack(cuffs))
    x, y, z = v.T
    a = np.abs(x)
    yc = np.array([860.0, 940.0, 1040.0, 1110.0, 1180.0, 1240.0, 1280.0, 1340.0, 1410.0])

    def line(r):
        return PchipInterpolator(yc, r)(np.clip(y, yc[0], yc[-1]))

    seam = line([175.0, 166.0, 158.0, 154.0, 151.0, 146.0, 149.0, 165.0, 180.0])
    original = line([182.0, 181.0, 168.0, 161.0, 166.0, 168.0, 170.0, 178.0, 187.0])
    original += (x < 0) * line([6.0, 6.0, 14.0, 30.0, 29.0, 15.0, 15.0, 11.0, 12.0])
    # Shape the outside of the jacket over the ribs.
    body = a + (seam - original) * ease((a - 58.0) / (original - 55.0)) * ease((1400.0 - y) / 96.0)
    # Preserve material toward the outside of the elbow.
    inner = line([176.0, 171.0, 170.0, 165.0, 161.0, 154.0, 154.0, 166.0, 175.0])
    arm = a + ease((k - 2.0) / 6.0) * ease((1390.0 - y) / 105.0) * (
        (x < 0) * line([0.0, 2.0, 4.0, 6.0, 5.0, 4.0, 4.0, 2.0, 0.0])
        + np.logaddexp(0.0, (inner - a) / 11.0) * 9.0
    )
    phi = ease((k - 33.0) / 5.0)
    q = v.copy()
    q[:, 0] = np.sign(x) * (arm + phi * (body - arm))
    # Let the cloth fold through the bottom of the armscye.
    crotch = bell(k, 36.4, 2.0) * ease((213.0 - a) / 53.0) * ease((1350.0 - y) / 65.0)
    q[:, 0] += crotch * np.sign(x) * (151.0 - abs(q[:, 0]))
    q[:, 1] += crotch * (1283.0 - q[:, 1]) * 0.75
    gentle(
        t, q, 0.83 * bell(k, 36.4, 3.7) * ease((224.0 - a) / 55.0) * ease((1350.0 - y) / 64.0), 6
    )
    gusset = 5.7 * (36.5 - k) * bell(k, 36.5, 2.35) * bell(z, -5.0, 59.0)
    q[:, 0] += gusset * np.sign(x) * ease((205.0 - a) / 33.0) * ease((1350.0 - y) / 53.0)
    return q


def folded(v, t):
    q = v.copy()
    A = avg(t, len(q))
    for edge in loops(t):
        if len(edge) > 31:
            continue
        k = order(v, t, edge)
        x, y, z = v.T
        side = np.sign(x[edge].mean())
        angle = np.arctan2((z + 20.0) * 0.83, side * x - (209.0 if side < 0 else 219.0))
        ref = np.exp(1j * angle)
        w = ref.copy()
        for i in range(8):
            d = A @ w
            w += ease((10.0 - k) / 5.0) * (
                0.69 * (d / np.maximum(1.0e-8, np.abs(d)) - w) + 0.05 * (ref - w)
            )
        angle = np.angle(w)
        c = np.cos(angle)
        s = np.sin(angle)

        def take(values):
            return np.array(values)[np.minimum(9, k).astype(int)]

        rx = take([23.0, 23.8, 25.7, 28.1, 30.0, 31.0, 31.9, 33.0, 34.0, 35.0])
        rz = take([29.0, 30.4, 32.4, 34.2, 36.0, 37.0, 38.0, 39.0, 41.0, 42.0])
        h = take([891.0, 882.0, 878.0, 877.4, 878.5, 881.0, 884.0, 890.0, 897.0, 904.0])
        h += 1.6 * s + 2.0 * c - 0.65 * np.sin(2.0 * angle)
        cx = 218.0 - 0.061 * (h - 883.0)
        cz = -20.0 + 0.12 * (h - 883.0)
        cuff = np.c_[side * (cx + rx * c), h, cz + rz * s]
        weight = ease((12.0 - k) / 5.0)
        q += weight[:, None] * (cuff - q)
        gentle(t, q, 0.33 * bell(k, 9.0, 2.8), 3)
    return q


def drape(v, t):
    h = next(ring for ring in loops(t) if len(ring) == 87)
    k = order(v, t, h)
    q = v.copy()
    x, y, z = v.T
    edge = ease((35.0 - k) / 12.0)
    back = ease((z - 31.0) / 54.0)
    front = ease((-z - 66.0) / 61.0)
    lower = ease((1198.0 - y) / 224.0) * edge
    right = bell(x, 72.0, 62.0) * back * ease((1035.0 - y) / 91.0)
    q[:, 1] -= lower * (54.4 + 23.6 * right)
    q[:, 2] -= lower * (
        front * (6.7 + 4.1 * bell(x, -61.0, 56.0)) + back * (13.3 * bell(x, -40.0, 72.0) - 2.7)
    )
    q[:, 0] *= 1.0 - 0.0145 * lower
    # Open the vent into a narrow tapered inverted V and balance its tails.
    x, y, z = q[h].T
    change = np.zeros((len(h), 3))
    sel = np.r_[np.arange(2, 14), np.arange(46, 56)]
    change[sel, 1] = 861.0 + 1.6 * np.sin(x[sel] * 0.045) - y[sel]
    change[13:20, 1] += np.linspace(2.0, 0.0, 7)
    change[39:46, 1] += np.linspace(0.0, -2.7, 7)
    change[14:33, 0] = np.linspace(3.0, 0.2, 19)
    change[33:46, 0] = np.linspace(0.32, 2.1, 13)
    A = avg(t, len(v))
    out = np.zeros_like(v)
    for _ in range(65):
        out = 0.944 * (A @ out)
        out[h] = change
    q += out
    gentle(t, q, 0.31 * ease((9.0 - k) / 6.0) * back, 2)
    # Hold the two sides of the rear vent close. The near tail used to
    # separate from the back by almost 2 cm in the grazing view.
    x, y, z = q.T.copy()
    lip = ease((119.0 - np.abs(x)) / 76.0) * ease((z - 44.0) / 42.0) * ease((1050.0 - y) / 77.0)
    target = 102.6 - 0.00096 * x * x - 2.48 * np.tanh((x + 3.8) / 9.0) - 0.023 * (y - 901.0)
    q[:, 2] += 0.86 * lip * (target - z)
    q = improve(v, t, q, 0.27)
    return q
