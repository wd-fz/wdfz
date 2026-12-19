"""The buttoned knee-length X02 storm coat and its fitted sleeves."""

import numpy as np
from pupils.shape import bell, ease
from scipy.interpolate import PchipInterpolator
from wraith import bind, coat, stitch, trouser


def measurements():
    # Wrap the front above the first button. Unlike the long X01 coat,
    # the two fronts meet at centre and only the back opens in a vent.
    top = coat.panel_profile()[:19].copy()
    top[:, 3] = [
        45.0,
        46.0,
        47.0,
        48.0,
        49.0,
        51.0,
        53.0,
        57.0,
        55.0,
        49.0,
        41.0,
        30.0,
        21.0,
        12.0,
        6.0,
        1.5,
        0.0,
        0.0,
        0.0,
    ]
    top[:, 4:] -= 14.0
    top[:8, 4] -= np.linspace(14.0, 0.0, 8)
    y = np.r_[
        np.linspace(1260.0, 692.0, 27),
        673.0,
        661.0,
        653.0,
        631.0,
        615.0,
        605.0,
        601.0,
        599.0,
        597.6,
        597.0,
        597.47,
        598.76,
        601.0,
        610.0,
    ]
    base = np.array(
        [
            [598.0, 212.0, 183.0, 1.0],
            [632.0, 209.0, 182.0, 0.0],
            [709.0, 198.0, 172.0, -2.0],
            [831.0, 174.0, 157.0, -3.0],
            [954.0, 160.0, 150.0, -3.0],
            [1061.0, 156.0, 148.0, 0.0],
            [1158.0, 153.0, 144.0, 4.0],
            [1241.0, 153.0, 141.0, 5.0],
            [1280.0, 154.0, 140.0, 5.0],
        ]
    )
    curve = PchipInterpolator(base[:, 0], base[:, 1:], axis=0)(y)
    curve[-7:, :2] -= np.array([0.16, 0.84, 2.31, 3.77, 4.76, 5.22, 5.38])[:, None]
    return np.vstack([top, np.c_[curve, np.zeros(len(y)), y, y, y]])


def shell():
    q, f, armholes = coat.shell(measurements())
    x, y, z = q.transpose(2, 0, 1)
    # Turn the roll in behind the jaw. Keep the lapels and the cloth at
    # the sleeve seam in place under the taller collar stand.
    roll = ease((8.0 - np.arange(len(q))[:, None]) / 5.0) * ease((z + 66.0) / 58.0)
    x *= 1.0 - 0.171 * roll
    z -= 12.8 * roll * ease((z + 7.0) / 57.0)
    y += 24.6 * roll
    phase = np.linspace(0.0, 2.0 * np.pi, 69)[None, :]
    # Creased tuck behind the front pockets. The bottom facing turns
    # back into the coat for a clean finished edge seen from below.
    hem = ease((871.0 - y) / 258.0)
    rag = (
        3.49 * np.sin(phase * 3.0 + 0.21)
        + 1.31 * np.sin(7.0 * phase + 1.35)
        + 1.11 * np.cos(21.0 * phase)
    )
    y += hem * rag
    pleat = hem * (
        2.98 * np.sin(9.0 * phase + 0.7) + 2.67 * np.cos(17.0 * phase + 0.93 * y * 0.0027)
    )
    x += np.sin(phase) * pleat
    z -= np.cos(phase) * pleat
    # Move in the upper foreparts where the arm rests against the flank.
    gather = bell(y, 945.0, 114.0) * ease((abs(x) - 94.0) / 54.0) * ease((110.0 - abs(z)) / 49.0)
    x -= np.sign(x) * gather * 2.5
    # Feather alternate folds across the rolled hem.
    from scipy.ndimage import gaussian_filter1d

    sm = gaussian_filter1d(q[:, :-1], 1.12, axis=1, mode="wrap")
    q[:, :-1] += hem[:, :-1, None] * (sm - q[:, :-1]) * 0.82
    z -= 4.36 * bell(y, 1476.0, 25.0) * bell(abs(x), 51.0, 19.0) * ease((-z - 82.0) / 18.0)
    q[16:, -1] = q[16:, 0]
    # Duplicate only the free section of the back seam. Give each tail
    # to the adjacent thigh and separate the two hems at rest.
    j = 36
    v = q.reshape(-1, 3).copy()
    a = np.arange(j, len(q)) * 69 + 34
    b = len(v) + np.arange(len(a))
    v = np.vstack([v, v[a]])
    flap = 0.42 + ease((891.0 - v[a, 1]) / 263.0) ** 1.48 * 4.23
    v[a, 0] += flap
    v[b, 0] -= flap
    left = v[f, 0].mean(1) < 0.0
    remap = np.arange(len(v))
    remap[a] = b
    faces = np.where(left[:, None], remap[f], f)
    uv = stitch.island(q, 7.0, 1092.0, 6.0, 1018.0)
    uv = np.vstack([uv, uv[a]])
    return v, faces, uv, armholes


def arms(cut, side):
    q, t = coat.sleeve(cut, side)
    x, y, z = q.transpose(2, 0, 1)
    low = ease((1110.0 - y) / 139.0)
    x += low * side * 4.3
    z -= low * 3.36
    y += low * 6.61
    angle = np.linspace(0.0, 2.0 * np.pi, q.shape[1])
    lower = bell(y, 1020.0, 62.0)
    fold = lower * np.sin(2.0 * angle + 0.114 * y + side) * 2.2
    x += side * (fold + 4.85 * low) * np.cos(angle)
    z += fold * np.sin(angle)
    q[:1] = coat.sleeve(cut, side)[0][:1]
    q[:, -1] = q[:, 0]
    return q, t


def trousers(side):
    q, t = trouser.leg(side)
    x, y, z = q.transpose(2, 0, 1)
    a = np.linspace(-np.pi, np.pi, q.shape[1])[None, :]
    lateral = np.sin(a)
    front = np.cos(a)
    shin = bell(y, 344.0, 114.0)
    cuff = bell(y, 180.0, 49.0)
    # The knee pulls the front smooth, while the calf drags two oblique
    # creases down into the folds stacked over the boot.
    rise = y + 19.4 * lateral + 9.5 * front + side * 13.0
    fall = y - 26.0 * lateral + 21.0 * front - side * 12.0
    knee = bell(rise, 473.0, 24.0) - bell(rise, 447.0, 21.0)
    break0 = bell(fall, 327.0, 28.0) - bell(fall, 294.0, 24.0)
    break1 = bell(rise, 262.0, 21.0) - bell(rise, 238.0, 19.0)
    tuck = y + 15.0 * lateral - 11.4 * front + side * 7.0
    stack = (
        bell(tuck, 211.0, 13.0) - 0.61 * bell(tuck, 190.0, 16.0) + 0.79 * bell(tuck, 161.0, 17.0)
    )
    shift = side * (22.3 * ease((562.0 - y) / 431.0) + 5.3 * shin)
    radial = 5.35 * knee + 6.4 * break0 + 6.16 * break1 + 6.41 * stack
    radial -= 5.6 * bell(y, 481.0, 130.0) + 3.42 * shin
    diagonal = 2.42 * np.sin(0.046 * y + np.sin(3.0 * a + side)) * shin
    gather = ease((y - 123.0) / 48.0)
    x += shift + side * (diagonal + radial * gather - 4.7 * (1.0 - gather)) * lateral
    z -= front * (diagonal + radial * 0.95 * gather)
    y += 2.12 * cuff * np.sin(2.0 * a + side) + 3.22 * shin * np.sin(4.0 * a + side)
    y += (14.5 + 3.4 * side + 5.42 * lateral) * ease((204.0 - y) / 96.0)
    # Catch the hem on the instep. Smooth longitudinal jags across
    # the upper turn of each fold while keeping the return underneath.
    below = ease((187.0 - y) / 62.0)
    x -= side * below * ((5.74 + 1.18 * side) * lateral - 1.16)
    z += below * (7.41 * front - 2.82)
    z += below * (3.27 - 1.77 * side) * ease((0.14 - front) / 0.76) * ease((0.27 - lateral) / 0.79)
    smooth = 0.173 * ease((y - 132.0) / 51.0) * ease((613.0 - y) / 83.0)
    w = q.copy()
    w[1:-1] = (q[:-2] + q[2:]) * 0.5
    q += (w - q) * smooth[:, :, None]
    q[:, -1] = q[:, 0]
    return q, t


def drape(v):
    # The front is a shared button panel. Let its lower edge span both
    # thighs smoothly. Only the separate back flaps follow a single leg.
    j, w = bind.trunk(v)
    x, y, z = v.T
    knee = y < 874.0
    across = ease((x + 110.0) / 220.0)
    mix = ease((-z + 82.0) / 134.0) * ease((872.0 - y) / 142.0)
    for h in [2, 0]:
        total = w[:, h] + w[:, h + 1]
        mask = knee & (y < 700.0 if h == 0 else True)
        w[mask, h] += (across * total - w[:, h])[mask] * mix[mask]
        w[mask, h + 1] = total[mask] - w[mask, h]
    return j, w


def pieces():
    v, t, uv, holes = shell()
    sleeves = [arms(v[edge], side) for edge, side in zip(holes, [1, -1])]
    stitch.joinery([(v, t)] + [(s.reshape(-1, 3), f) for s, f in sleeves])
    # A padded raglan ridge, with a smaller fall on the outer arm. Use
    # the same field either side of the cut so the welded seams stay shut.
    for points in [v] + [s.reshape(-1, 3) for s, f in sleeves]:
        x, y, z = points.T
        span = abs(x)
        pad = ease((span - 116.0) / 83.0) * ease((y - 1354.0) / 102.0)
        drop = ease((z + 108.0) / 31.0)
        seam = bell(span, 203.0 + 0.094 * z, 9.0) * pad
        y += (22.6 * pad + 1.74 * seam) * drop
        x -= np.sign(x) * ease((span - 174.0) / 59.0) * bell(y, 1388.0, 119.0) * 9.31
        z += np.tanh(0.042 * z) * 2.4 * seam
    yield v, t, uv, *drape(v)
    for (s, f), side, l in zip(sleeves, [1, -1], [1105.0, 1574.0]):
        # The underarm reaches below the chest-only band. Match both
        # copies of its UV cut before assigning the first arm influence.
        joints, mass = bind.arm(s, side)
        joints[: len(s[0])], mass[: len(s[0])] = drape(s[0])
        yield s.reshape(-1, 3), f, stitch.island(s, l, l + 458.0, 7.0, 488.0), joints, mass
    for side, x in [(1, 1102.0), (-1, 1376.0)]:
        s, f = trousers(side)
        w = s.reshape(-1, 3)
        yield w, f, stitch.island(s, x, x + 260.0, 502.0, 1016.0), *trouser.weights(w, side)
