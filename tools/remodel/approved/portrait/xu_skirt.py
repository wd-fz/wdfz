"""R04. Drape the existing thirteen rings over the knees with the original twelve groups of controls."""

import numpy as np
from finish_mesh import bell, ease
from scipy.interpolate import PchipInterpolator
from scipy.spatial.transform import Rotation

from .xu_action import bind, pending
from .xu_mesh import pieces, rings
from .xu_tailor import put


def rest(a):
    for n, p, r, b, v, t, w in pieces(a):
        if n != "skirt":
            continue
        I = rings(v, t)
        P = v[I]
        Q = P.copy()
        theta = np.arange(96) * np.pi / 48.0
        X = np.sin(theta)
        Z = -np.cos(theta)
        # Tuck both waistband rows beneath the ribbed hem, retain the stitched roll.
        Q[:4, :, 0] *= np.array([0.945, 0.927, 0.88, 0.995])[:, None]
        dz = Q[:4, :, 2] + 37.0
        Q[:4, :, 2] = -37.0 + dz * np.array([0.946, 0.926, 0.932, 1.0])[:, None]
        # The return on the inside gets a little more ease under tension.
        Q[12] = Q[3]
        Q[12, :, 0] -= 12.5 * X
        Q[12, :, 2] -= 12.5 * Z
        Q[2, :, 1] -= 11.5
        Q[2, :, 0] *= 0.97
        Q[2, :, 2] = -37.0 + (Q[2, :, 2] + 37.0) * 0.967
        Q[11, :, 0] -= 3.4 * X
        Q[11, :, 2] -= 3.4 * Z
        Q[10, :, 0] -= 2.4 * X
        Q[10, :, 2] -= 2.4 * Z
        q = v.copy()
        q[I] = Q
        put(p, r, b, v, t, q)
        layer = np.array(
            [
                [1.0, 0, 0, 0],
                [1.0, 0, 0, 0],
                [1.0, 0, 0, 0],
                [0.0, 1, 0, 0],
                [0.0, 0.574, 0.426, 0.0],
                [0, 0, 1, 0],
                [0, 0, 0.105, 0.895],
                [0, 0, 0.054, 0.946],
                [0, 0, 0, 1],
                [0, 0, 0.105, 0.895],
                [0, 0, 1.0, 0],
                [0, 0.574, 0.426, 0],
                [0.0, 1.0, 0, 0],
            ]
        )
        w[:] = 0.0
        w[I, 0] = layer[:, 0, None]
        for i in range(96):
            j = i // 8
            k = (j + 1) % 12
            f = (i % 8) / 8.0
            for s, u in ((j, 1.0 - f), (k, f)):
                w[I[:, i], 23 + 3 * s : 26 + 3 * s] = layer[:, 1:] * u
        bind(p, r, b, w)


def fit(a):
    rest(a)
    for clip in a.doc["animations"]:
        tracks = {}
        for ch in clip["channels"]:
            tgt = ch["target"]
            sampler = clip["samplers"][ch["sampler"]]
            node = a.doc["nodes"][tgt["node"]]
            tracks[node["name"], tgt["path"]] = sampler, node
        for j in range(12):
            for r, layer in enumerate(["Lap", "Rim", "Hem"]):
                sam, node = tracks[layer + ("%02d" % j), "translation"]
                times = a.g.accessor(sam["input"])[:, 0]
                e = []
                for joint in ("ThighL", "ThighR"):
                    key = tracks[joint, "rotation"][0]
                    angles = Rotation.from_quat(pending(a, key["output"])).as_euler(
                        "xyz", degrees=True
                    )
                    e.append(
                        np.stack(
                            [np.interp(times, a.g.accessor(key["input"])[:, 0], q) for q in angles.T],
                            1,
                        )
                    )
                pos = wind(np.stack(e, 1), r, j)
                a.stream(sam["output"], node["translation"] + 0.001 * pos)


front = PchipInterpolator(
    [0.0, 12.0, 30.0, 54.0, 69.0, 86.0],
    np.array(
        [
            [[0, 0], [0, 0], [0, 0]],
            [[0, -9], [5, -37], [6, -49]],
            [[2, -18], [32, -83], [28, -128]],
            [[18, -43], [109, -189], [93, -263]],
            [[45, -76], [186, -273], [158, -317]],
            [[62, -125], [234, -331], [170, -330]],
        ],
        float,
    ),
)
back = PchipInterpolator(
    [0.0, 12.0, 30.0, 54.0],
    np.array(
        [
            [[0, 0], [0, 0], [0, 0]],
            [[0, 5], [4, 23], [3, 29]],
            [[2, 11], [21, 79], [37, 118]],
            [[9, 36], [98, 169], [110, 259]],
        ],
        float,
    ),
)


def wind(angles, r, j):
    pitch = angles[:, :, 0]
    high = np.maximum(pitch.max(1), 0.0)
    trailing = np.maximum(-pitch.min(1), 0.0)
    seat = ease((pitch.min(1) - 10.0) / 68.0)
    sideways = angles[:, :, 2]
    a = j * np.pi / 6.0
    c = np.cos(a)
    s = np.sin(a)
    x = np.zeros(len(pitch))
    y, z = (
        front(high)[:, r] * ease((c + 0.42) / 1.08) + back(trailing)[:, r] * ease((-c + 0.37) / 1.17)
    ).T
    width = sideways[:, 0] if s > 0 else -sideways[:, 1]
    x += s * ([2.0, 4.0, 5.0][r] * width + seat * [5.0, 4.0, -3.0][r])
    y += seat * [-2.0, 68.0, 142.0][r] * ease((-c + 0.87) / 1.63)
    x -= s * seat * [16.0, 38.0, 42.0][r] * (1.0 - 0.664 * ease((c - 0.09) / 0.37))
    z -= seat * [10.0, 29.0, 34.0][r] * ease((0.92 - c) / 1.61)
    z -= seat * ([0.0, 11.0, 25.0][r] * (0.39 + 3.35 * s * s) * ease((c - 0.45) / 0.4))
    y -= seat * ([2.0, 7.0, 12.0][r] * bell(s, 0.0, 0.21) * ease(c))
    return np.stack([x, y, z], 1)
