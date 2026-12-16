"""Let the classmate's shoulders drop in the stills. Keep clearance during the swing."""

import numpy as np
from portrait.kinematics import Motion, eul, rot


def relax(actor):
    motion = Motion(actor, actor.role)
    for clip in actor.doc["animations"]:
        name = clip["name"]
        if name not in (
            "idle_loop",
            "speak_loop",
            "torch_loop",
            "interact",
            "turn_left_loop",
            "turn_right_loop",
            "walk_loop",
            "limp_loop",
        ):
            continue
        frames = motion.samples(name)
        bones = []
        for j, side in [(6, 1.0), (15, -1.0)]:
            if name in ("speak_loop", "torch_loop", "interact") and j == 15:
                continue
            arm = eul(frames[:, j, :3, :3])
            if name in ("walk_loop", "limp_loop"):
                arm[:, 2] *= 0.7
            elif name.startswith("turn_"):
                arm[:, 2] = 6.15 * side
            else:
                idle = name == "idle_loop"
                arm[:, 2] = (-0.16 if idle else 2.2) * side
                if idle:
                    arm[:, 0] -= 1.2 if j == 6 else 2.72
                frames[:, j + 2, :3, :3] = rot([1.8, side * 5.0, -side * 3.0])
                frames[:, j + 3, :3, :3] = rot([4.0, 0.0, -side * (12.0 if j == 6 else 14.0)])
                bones.extend([j + 2, j + 3])
            frames[:, j, :3, :3] = rot(arm)
            bones.append(j)
        if name == "idle_loop":
            # Settle heel and metatarsal pads without a downward tilt at
            # either shoe. Leave the existing lateral rock in the hips.
            support = [0, 10, 12, 19, 21]
            corrections = rot(
                [
                    [0.162, 0.0, 1.355],
                    [0.285, 0.0, -1.517],
                    [0.281, 0.0, -1.531],
                    [-0.087, 0.0, 0.960],
                    [0.051, 0.0, 1.007],
                ]
            )
            if actor.role == "class_girl":
                corrections = (
                    rot(
                        [
                            [-0.433, 0.0, -0.122],
                            [-0.204, 0.0, 0.357],
                            [-0.243, 0.0, 0.32],
                            [-0.231, 0.0, -0.224],
                            [-0.21, 0.0, -0.267],
                        ]
                    )
                    @ corrections
                )
            frames[:, support, :3, :3] = corrections[None] @ frames[:, support, :3, :3]
            for pose in frames:
                pose[0, 1, 3] += (1.15 - motion.low(motion.world(pose), soles=True)) * 0.001
            bones.extend(support)
        motion.write(clip, frames, bones, torso=True)


def drape(actor):
    from finish_mesh import ease
    from meshutil import adjacency, vertex_normals
    from portrait.sportswear import surface
    from scipy.sparse.csgraph import connected_components

    from .parts import piece

    p, v, t, r, b = piece(actor, "R05_casualsuit", 4910)
    amount = 0.78 + 0.28 * ease((1190.0 - v[:, 1]) / 62.0)
    q = v.copy()
    x, y, z = v.T
    low = y < 1228.0
    A = adjacency(t, len(q))
    n, g = connected_components(A[low][:, low])
    idx = np.where(low)[0]
    pieces = sorted(
        [idx[g == i] for i in range(n) if np.sum(g == i) > 93], key=lambda t: x[t].mean()
    )
    w = np.zeros(len(x))
    w[pieces[0]] = 1.0
    w[pieces[2]] = 1.0
    D = A.sum(1).A1
    for i in range(11):
        avg = A @ w / D
        w[~low] = avg[~low]
    s = np.sign(x)
    signal = ease((y - 980.0) / 126.0) * ease((1330.0 - y) / 102.0)
    inside = ease((243.0 - abs(x)) / 62.0) * ease((abs(x) - 103.0) / 59.0)
    outside = ease((abs(x) - 193.0) / 54.0)
    add = 6.4 + 3.7 * s
    q[:, 0] += w * s * signal * (add * outside - amount * 18.5 * inside)
    q[:, 2] += w * signal * 0.061 * z
    p["POSITION"][r] = q[b] * 0.001
    surface(p, r, vertex_normals(q, t)[b], np.ones(len(b)))
