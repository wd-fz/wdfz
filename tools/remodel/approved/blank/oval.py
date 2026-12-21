"""One skin from collar to crown. Section dimensions in millimetres."""

import numpy as np
from pupils.shape import bell, ease
from wraith.linen import grid

N = 56


def sections():
    # Front height and depth, half breadth, side height and depth,
    # occipital height and depth. The first loops turn underneath
    # the chin instead of cutting it off with a separate face plate.
    return np.array(
        [
            [-139.0, -2.0, 32.0, -139.0, 29.0, -139.0, 58.0],
            [-135.0, -8.0, 36.0, -135.0, 28.0, -135.0, 61.0],
            [-124.0, -16.0, 41.0, -123.0, 27.0, -123.0, 63.0],
            [-110.0, -25.0, 45.0, -109.0, 26.0, -109.0, 66.0],
            [-98.0, -32.0, 49.0, -96.0, 25.0, -96.0, 68.0],
            [-83.0, -37.0, 51.0, -85.0, 24.0, -84.0, 69.0],
            [-72.0, -42.0, 52.0, -77.0, 23.0, -76.0, 71.0],
            [-65.0, -47.0, 53.0, -70.0, 22.0, -69.0, 72.0],
            [-62.0, -52.0, 53.6, -64.0, 20.0, -62.0, 73.0],
            [-63.0, -61.0, 54.0, -57.0, 17.0, -55.0, 74.0],
            [-69.0, -72.0, 54.4, -51.0, 14.0, -49.0, 75.0],
            [-75.0, -81.0, 54.9, -45.0, 10.0, -42.0, 76.0],
            [-77.0, -87.0, 55.9, -39.0, 5.0, -35.0, 77.0],
            [-76.0, -91.0, 57.4, -32.0, 0.6, -29.0, 78.0],
            [-73.0, -94.0, 59.0, -25.0, -2.0, -23.0, 79.0],
            [-68.0, -96.6, 61.0, -18.0, -3.0, -17.0, 81.0],
            [-62.0, -98.2, 63.0, -11.0, -3.0, -11.0, 83.0],
            [-55.0, -100.0, 64.7, -5.0, -3.0, -4.0, 86.0],
            [-47.0, -101.9, 66.0, 0.0, -2.0, 2.0, 89.0],
            [-39.0, -103.6, 67.0, 5.0, 0.0, 8.0, 93.0],
            [-31.0, -105.2, 68.0, 10.0, 1.0, 14.0, 97.0],
            [-22.0, -106.4, 69.0, 15.0, 2.0, 20.0, 101.0],
            [-13.0, -107.7, 70.0, 20.0, 3.0, 26.0, 105.0],
            [-4.0, -108.6, 71.0, 25.0, 4.0, 32.0, 108.0],
            [5.0, -109.0, 72.0, 30.0, 5.0, 38.0, 111.0],
            [14.0, -109.1, 72.3, 35.0, 6.0, 44.0, 113.0],
            [23.0, -108.8, 72.7, 40.0, 7.0, 50.0, 114.0],
            [32.0, -108.3, 73.1, 45.0, 8.0, 56.0, 115.0],
            [41.0, -107.6, 73.6, 50.0, 9.0, 62.0, 115.0],
            [50.0, -106.7, 74.0, 55.0, 10.0, 68.0, 115.0],
            [58.0, -105.8, 74.5, 60.0, 10.0, 73.0, 115.0],
            [66.0, -104.7, 75.1, 65.0, 10.5, 78.0, 114.6],
            [73.0, -103.2, 75.8, 70.0, 10.6, 83.0, 113.7],
            [80.0, -101.3, 76.2, 75.0, 10.8, 88.0, 112.2],
            [87.0, -99.0, 76.1, 80.0, 11.0, 93.0, 110.2],
            [94.0, -95.7, 75.4, 86.0, 11.3, 98.0, 107.2],
            [101.0, -91.2, 74.2, 92.0, 11.8, 103.0, 103.9],
            [108.0, -86.0, 72.4, 98.0, 12.1, 108.0, 99.8],
            [115.0, -79.5, 70.0, 104.0, 12.3, 113.0, 95.3],
            [122.0, -72.8, 67.0, 111.0, 12.4, 118.0, 90.2],
            [129.0, -64.6, 62.7, 118.0, 12.5, 123.0, 84.0],
            [136.0, -55.0, 57.0, 125.0, 12.7, 129.0, 76.8],
            [142.0, -44.0, 49.0, 132.0, 12.9, 135.0, 68.6],
            [147.0, -33.0, 41.0, 139.0, 13.3, 141.0, 59.5],
            [151.0, -22.0, 32.0, 145.0, 13.6, 146.0, 49.2],
            [153.6, -11.0, 23.0, 150.0, 14.1, 151.0, 38.4],
            [155.4, 1.0, 12.0, 154.4, 14.6, 154.3, 26.6],
        ]
    )


def surface():
    a = (np.arange(N) - N / 2.0)[None, :] * 2.0 * np.pi / N
    fy, fz, width, sy, sz, by, bz = sections().T[:, :, None]
    c = np.cos(a)
    s = np.sin(a)
    fore = np.maximum(0.0, c)
    back = np.maximum(0.0, -c)
    # The cheek comes up to a small plane at the temple, then sweeps
    # inward to a rounded mandibular angle without any facial openings.
    jaw = bell(fy, -53.0, 42.0) * ease((sy + 61.0) / 31.0)
    cheek = bell(fy, 1.0, 51.0)
    bulge = fore * fore * (0.125 * cheek - 0.194 * jaw + 0.063 * bell(fy, 66.0, 47.0))
    x = width * s * (1.0 + bulge)
    y = sy + (fy - sy) * fore**2.56 + (by - sy) * back**2
    z = sz + (fz - sz) * fore + (bz - sz) * back
    z += s * s * fore**2 * (jaw * 11.8 - cheek * 3.21)
    x += 0.86 * bell(y, 33.0, 97.0) * np.sin(0.038 * y + 1.17 * c)
    z += 0.98 * bell(y, 21.0, 75.0) * np.sin(3.1 * a + 0.614) * fore**2
    seam = bell(y, -44.0, 21.0) * bell(abs(x), 48.0, 16.0) * ease((-z - 31.0) / 52.0)
    y -= 2.33 * seam
    neck = bell(y, -94.0, 28.0)
    tendon = bell(z, 0.43 * (y + 80.0) + 6.0, 9.76) - 0.51 * bell(z, 0.43 * (y + 80.0) + 17.1, 8.6)
    x += s * 2.34 * neck * tendon
    z -= fore**4 * bell(x, 0.0, 11.0) * neck * 2.76
    # Draw the chin in towards the throat, keeping the broad oval
    # unbroken and lifting the two corners underneath the jaw.
    tip = ease((y * -1.0 - 2.0) / 74.0) * ease((-z - 39.0) / 47.0)
    z += 10.07 * tip
    y += tip * (2.42 + 0.082 * np.hypot(x, 2.8))
    # Round over the tip both across and along the underside. Let
    # the lower plane blend into the submental hollow.
    pad = 3.08 * bell(x, 0.0, 12.5) - 1.78 * bell(abs(x), 23.0, 13.0)
    y += pad * bell(y, -74.0, 13.55) * ease((-z - 51.0) / 17.0)
    y -= 2.02 * bell(y, -63.0, 10.0) * bell(z, -59.0, 10.0)
    x *= 1.0 + 0.054 * bell(y, -56.0, 21.0) * ease((-z - 29.0) / 30.0)
    # Leave a little room for the turned collar at the base of
    # the nape, with a smooth falloff before the angular jaw.
    throat = ease((-y - 15.0) / 49.0) * ease((z + 57.0) / 40.0)
    x *= 1.0 - 0.103 * throat
    z -= throat * (0.067 * (z - 12.0) + 1.63)
    return np.stack((x, y, z), axis=-1)


def shell():
    q = surface()
    n = len(q)
    f = grid(n, N)
    f = f // (N + 1) * N + f % (N + 1) % N
    # The parametric vertical runs from the throat up to the crown.
    v = np.vstack([q.reshape(-1, 3), [0.0, 156.0, 14.9]])
    k = (n - 1) * N + np.arange(N)
    cap = np.c_[k, np.full(N, len(v) - 1), np.roll(k, -1)]
    return v, np.vstack([f, cap])
