"""Ease a set-in sleeve over the raised arm without folding the axilla."""

import numpy as np
from meshutil import vertex_normals, weld
from pupils.shape import bell, ease, unit
from scipy.spatial.transform import Rotation


def yoke(x, y, z):
    a = abs(x)
    shoulder = (
        0.6621 * ease((a - 101.69) / 55.54) * ease((y - 1289.0) / 98.0) * ease((z + 104.61) / 48.0)
    )
    under = ease((a - 107.86) / 65.49) * ease((y - 1231.0) / 42.0)
    under *= ease((z + 102.52) / 36.0) * ease((82.0 - z) / 39.0) * bell(y, 1305.46, 86.45)
    return shoulder + (0.7748 - shoulder) * under


def raise_sleeves(items):
    # The first ring shares the same spatial field as the chest even
    # where the two islands have different texture coordinates.
    coat, _, _, bones, weights = items[0]
    x, y, z = coat.T
    blend = yoke(x, y, z)
    for k, clavicle, side in [(1, 5, 1), (2, 14, -1)]:
        take = (blend > 0.0) & (x * side > 0.0)
        bones[take] = [2, clavicle, 0, 0]
        weights[take] = 0.0
        weights[take, 0] = 1.0 - blend[take]
        weights[take, 1] = blend[take]
        v, _, _, j, w = items[k]
        end = 37 * 13
        q = v[:end].reshape(13, 37, 3)
        i = np.arange(len(q))[:, None]
        azimuth = np.linspace(-np.pi, np.pi, 37)[None, :]
        high = np.cos(azimuth)
        lift = ease((i - 0.8 + 1.49 * high) / 8.3) * ease(i / 2.0)
        upper = ease((i - 2.34 + 0.49 * high) / 9.17)
        lift = np.maximum(lift, upper)
        shoulder = 0.82 * (lift - upper)
        # The line of compression crosses the inner sleeve obliquely,
        # earlier on the back where the arm pulls the shell forwards.
        low = ease((-high - 0.0127) / 0.81)
        start = np.maximum(0.0, 0.3947 - 0.8388 * np.sin(azimuth))
        arm = ease((i - start) / (12.24 - start)) ** 1.175
        root = ease((i - start) / (10.32 - start)) ** 1.175
        lift += low * (root - lift)
        shoulder += low * (root - arm - shoulder)
        carry = yoke(*q.transpose(2, 0, 1)) * (1.0 - lift)
        upper = lift - shoulder
        elbow = ease((1248.0 - q[:, :, 1]) / 163.0)
        j[:end] = [2, clavicle, clavicle + 1, clavicle + 2]
        w[:end] = np.stack(
            [1.0 - lift - carry, shoulder + carry, upper * (1.0 - elbow), upper * elbow], axis=2
        ).reshape(-1, 4)


def shade(a):
    from clearance import Rig

    # Sample the held pose in chest space. YXZ orientations measured
    # at the solved clavicle, upper arm and forearm, mirrored on the right.
    rig = Rig(a.g)
    bind = rig.ibm.astype(float).copy()
    rest = np.linalg.inv(bind)
    pose = rest.copy()
    for clavicle, side in [(5, 1), (14, -1)]:
        for offset, (yaw, pitch, roll) in enumerate(
            ((25.0, 41.0, 35.0), (124.99, 66.14, 130.57), (155.29, 4.34, 166.46))
        ):
            bone = clavicle + offset
            rot = Rotation.from_euler("YXZ", [side * yaw, pitch, side * roll], degrees=True)
            pose[bone, :3, :3] = rot.as_matrix()
            if offset:
                origin = rest[bone, :3, 3] - rest[bone - 1, :3, 3]
                pose[bone, :3, 3] = pose[bone - 1, :3, 3] + pose[bone - 1, :3, :3] @ origin
    p = a.parts[1]
    v, t, b = weld(p["POSITION"].astype(float) * 1000.0, p["indices"].astype(int), 0.0002)
    first = np.unique(b, return_index=True)[1]
    m = np.einsum("vk,vkij->vij", p["WEIGHTS_0"][first], (pose @ bind)[p["JOINTS_0"][first]])
    q = np.einsum("vij,vj->vi", m, np.c_[v, np.full(len(v), 1000.0)])[:, :3]
    # Rotate the lifted geometric normals back into the rest pose and
    # split the correction between the two poses. Leave the label, the
    # collar and the entire forearm untouched.
    target = unit(np.linalg.solve(m[:, :3, :3], vertex_normals(q, t)[:, :, None])[:, :, 0])
    original = p["NORMAL"][first].astype(float)
    x, y, _z = v.T
    alpha = (
        0.46 * ease((y - 1221.0) / 48.0) * ease((abs(x) - 105.0) / 51.0) * ease((1517.0 - y) / 54.0)
    )
    p["NORMAL"] = unit(original + (target - original) * alpha[:, None])[b].astype("f")
