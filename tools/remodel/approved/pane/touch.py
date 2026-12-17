"""An open left hand. Trace each fingertip on the inside of the glass."""

import numpy as np
from echo import tracksuit
from meshutil import vertex_normals, weld
from pupils.shape import bell, ease
from scipy.interpolate import PchipInterpolator
from wraith import chart, manus


def trace(k, o):
    if k == 4:
        t = [0.0, 0.167, 0.359, 0.57, 0.737, 1.0]
        q = [
            o,
            [206.0, 927.0, -66.1],
            [203.1, 920.0, -80.1],
            [204.4, 911.0, -93.1],
            [205.4, 901.0, -104.6],
            [207.0, 884.0, -118.5],
        ]
    else:
        t = np.array([0.0, 0.139, 0.348, 0.543, 0.722, 0.88, 1.0])
        length = [81.0, 89.0, 84.0, 67.0][k]
        depth = np.array([0.0, 0.054, 0.223, 0.426, 0.652, 0.87, 1.0])
        offset = [-16.1, -0.46, 17.61, 33.7][k]
        tip = [207.23, 207.54, 206.72, 206.28][k]
        q = o + np.c_[(tip - o[0]) * depth, -t * length, offset * t + 1.3 * np.sin(t * 3.11)]
    return PchipInterpolator(t, q, axis=0)


def open_hand(palm, k):
    return manus.finger(palm, k, trace)


def fit(p):
    fields = tracksuit.hands(p, open_hand)
    v = p["POSITION"].astype(float) * 1000.0
    t = p["indices"].astype(int)
    x, y, z = v[: len(fields)].T
    # Open the thenar web in the palm plane, and form the pad by
    # the little finger. Move the two UV copies of each web together.
    palm = bell(y, 810.0, 24.0) * ease((199.0 - x) / 18.0)
    x -= palm * 9.71 * ease((z + 63.0) / 24.0)
    x += 7.84 * ease((-z - 53.0) / 27.0) * ease((y - 749.0) / 26.0) * ease((211.0 - x) / 29.0)
    finger = fields[:, 2].astype(int)
    adjust = np.array([0.24, -0.10, -0.22, -0.85, -0.25])
    x += np.where(finger < 0.0, 0.0, adjust[finger] * ease((fields[:, 1] - 0.38) / 0.36))
    x += 0.94 * bell(y, 809.0, 7.41) * ease((-z - 62.0) / 19.0)
    x -= 0.57 * palm * ease((z + 57.0) / 11.0)
    w, f, b = weld(v, t, 0.0002)
    chart.install(p, v, t, p["TEXCOORD_0"], vertex_normals(w, f)[b])
    return fields


# The old left wrist rotated around a point outside the visible forearm.
# Keep the original hierarchy and local action channels. The bind matrix
# and the local rest transform move together so rest positions do not.
ELBOW = np.array([0.201, 1.082, -0.011])
WRIST = np.array([0.2014, 0.8536, -0.0274])
KNUCKLE = np.array([0.1981, 0.7850, -0.0412])


def anchors(a):
    nodes = a.doc["nodes"]
    skin = a.doc["skins"][0]
    stream = skin["inverseBindMatrices"]
    bind = a.g.accessor(stream).copy()
    parent = -bind[skin["joints"].index(7), 12:15]
    for j, point, name in [(8, ELBOW, "ElbowL"), (9, WRIST, "HandL"), (10, KNUCKLE, "FingersL")]:
        assert nodes[j]["name"] == name
        nodes[j]["translation"] = (point - parent).tolist()
        bind[skin["joints"].index(j), 12:15] = -point
        parent = point
    a.stream(stream, bind)
