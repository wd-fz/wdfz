"""The pupil bows her head but keeps her eyes on the far seat."""

import numpy as np
from meshutil import vertex_normals, weld
from pupils.shape import bell, ease
from scipy.spatial.transform import Rotation
from wraith import chart

NOD = Rotation.from_euler("X", -0.112).as_matrix()
BOW = Rotation.from_euler("X", -0.103).as_matrix()
SHIFT = np.array([0.0, -6.4, -4.0])


def elastic(hinge, pivot, seated):
    origin = (NOD @ (hinge - pivot) + SHIFT) * 0.001
    return BOW @ origin if seated else origin


def bow(a, seated):
    # The skull, the parted crown and the whole tie stay rigidly aligned.
    # Only the lower throat blends into the neutral opening in the collar.
    for k in range(4, 11):
        p = a.parts[k]
        v = p["POSITION"].astype(float) * 1e3
        t = p["indices"].astype(int)
        q = v @ NOD.T
        if k != 10:
            q += SHIFT
        n = p["NORMAL"].astype(float) @ NOD.T
        if k == 4:
            _x, y, z = v.T
            mask = np.maximum(ease((y + 75.0) / 61.0), ease((-z - 54.0) / 23.0))
            q = v + (q - v) * mask[:, None]
            neck = ease((-y - 6.0) / 32.0) * ease((y + 105.0) / 44.0) * ease((z + 78.0) / 31.0)
            hollow = bell(y, -35.0, 26.0)
            q[:, 0] *= 1.0 - 0.079 * hollow * neck
            q[:, 2] += neck * (-0.089 * z * hollow - 2.23)
        if seated:
            # The neck root still needs to turn inside the collar.
            raised = q @ BOW.T
            n = n @ BOW.T
            if k == 4:
                keep = ease((-q[:, 1] - 10.0) / 52.0) * ease((q[:, 2] + 75.0) / 29.0)
                raised += (q - raised) * keep[:, None]
            q = raised
        if k == 4:
            u, f, b = weld(q, t, 0.0002)
            skin = ease((-y - 4.0) / 10.0) * ease((z + 71.0) / 32.0)
            n += skin[:, None] * (vertex_normals(u, f)[b] - n)
        chart.install(p, q, t, p["TEXCOORD_0"], n)
    data = a.doc["nodes"][0]["extras"]
    for field in ["eye_midpoint", "lip_midpoint"]:
        point = NOD @ data[field] + SHIFT * 0.001
        data[field] = (BOW @ point if seated else point).tolist()
