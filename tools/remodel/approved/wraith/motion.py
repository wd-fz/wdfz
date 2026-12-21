"""Blender BVH audit of the shipped or imported X01–X07 vertex, index and weight arrays."""

import sys
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from meshutil import vertex_normals
from pupils.shape import bvh, normal, self_hits, unit


def turns(scenes):
    # Godot applies the face rotation in local YXZ order under the Head attachment.
    yield (0.0, 0.0, 0.0)
    chase = np.array([0.0, -0.29, -0.09])
    yield chase
    for wave in np.linspace(-1.0, 1.0, 27):
        search = np.array([np.clip(1.55 * wave, -1.1, 1.1), -0.13, 0.16 * wave])
        yield (0.19 * wave, -0.09, -0.03)
        yield search
        for factor in [0.31, 0.68]:
            yield chase + factor * (search - chase)
    if not scenes:
        return
    for angle in [0.125, 0.25]:
        yield (0.0, 0.0, angle)
    # Both variants of the close-up in death_shots.gd, including the final nod.
    for h in np.linspace(0.0, 1.0, 15):
        w = np.clip((h - 0.04 / 0.14) / (0.08 / 0.14), 0.0, 1.0)
        lean = h * h * (3.0 - 2.0 * h)
        close = w * w * (3.0 - 2.0 * w)
        for sign in (-1.0, 1.0):
            yield (
                0.3 * lean * sign * (1.0 - close),
                -0.18 + 0.2 * lean + 0.6 * close,
                0.18 * lean * (1.0 - close),
            )


def check_mesh(v, t, label):
    found = self_hits(v, t)
    if len(found):
        raise ValueError(f"{label}: {len(found)} crossed pairs, first {found[0]}")
    align = (unit(vertex_normals(v, t)[t].mean(1)) * normal(v, t)).sum(1)
    if align.min() <= 0.0:
        raise ValueError(f"{label}: triangle {align.argmin()} folded back")


def matrices(m, v, j, w):
    return np.einsum("vij,vj->vi", np.einsum("vk,vkij->vij", w, m[j]), v)[:, :3]


def garage(scenes):
    # Local YXZ. The idle look is also held during the highway pursuit.
    yield (0.0, 0.0, 0.0)
    yield (0.2, -0.28, -0.24)
    if not scenes:
        return
    for h in np.linspace(0.0, 1.0, 29):
        # In-place death, rush to the camera, head emerging past the door.
        yield (0.2, -0.28, 0.12 * h)
        yield (0.2 * h, -0.15, -0.25 * h)
        yield (0.2 - 0.15 * h, -0.15 + 0.2 * h, -0.25)
        yield (0.0, -0.3 * h, -0.2 * h)


def lectern(sweep, opening):
    # The classroom look turns to the player, then relaxes to neutral
    # when the bell rings. Test both extremes of the seat-dependent tilt.
    yield (0.0, 0.0, 0.0)
    yield (0.0, -0.24, 0.0)
    for u in np.linspace(0.1, 1.0, 10) if sweep else (0.5, 1.0):
        for yaw in np.linspace(-1.38, 1.38, 11) if sweep else (-1.38, 1.38):
            for roll in (-0.19, 0.0, 0.19) if sweep else (-0.19, 0.19):
                yield (u * yaw, -0.24 + 0.295 * u, u * roll)
                if sweep and u < 1.0:
                    yield (u * yaw, 0.055 * u, u * roll)
    if opening:
        for yaw in np.linspace(0.0, 0.7, 29):
            yield (yaw, -0.18, -0.11)


def test(data):
    actor = str(data["actor"])
    head, head_t = data["head"], data["head_t"]
    check_mesh(head, head_t, "portrait")
    body, body_t = data["body"], data["body_t"]
    j, w = data["j"], data["w"]
    bind = np.c_[body, np.full(len(body), 1000.0)]
    rotations = 0
    poses = 0
    for name in ("idle", "walk", "blends", "chase", "drill", "press"):
        if name not in data:
            continue
        frames = data[name]
        for i, m in enumerate(frames):
            q = matrices(m, bind, j, w)
            check_mesh(q, body_t, f"{name} pose {i}")
            poses += 1
            if actor == "roam":
                angles = garage(name == "idle" and i == 0)
            elif actor == "teacher":
                angles = lectern(i == 0 and name == "idle", name == "idle")
            elif actor == "x07" and name == "press":
                angles = [(0.,0.,0.)]
                if i == len(frames)-1:
                    angles = [(a, 0., 0.) for a in np.linspace(-.36,.36,73)]
            elif actor == "x07b":
                angles = [(.011,-.106,-.055)]
            elif actor in ("perimeter", "x07"):
                # The raised, tracking pose is sampled separately at the wall.
                angles = [(0.0, 0.0, 0.0)]
            elif actor == "corridor":
                # No patrol or chase overlay. In addition to the real
                # attachment, stress the free space inside the collar.
                angles = [(0.0, 0.0, 0.0)]
                if name in ("idle", "walk"):
                    angles.extend(
                        (yaw, pitch, roll)
                        for yaw in (-0.17, 0.0, 0.17)
                        for pitch in (-0.07, 0.05)
                        for roll in (-0.04, 0.04)
                    )
            elif name != "blends" and i in (
                {0} if name == "idle" else {0, len(frames) // 4, 3 * len(frames) // 4}
            ):
                angles = turns(name == "idle")
            else:
                angles = [(0.0, 0.0, 0.0)]
            # Discard triangles outside the reach of even a fully rotated head.
            origin = 1000.0 * m[-1, :3, 3]
            reach = np.linalg.norm(head, axis=1).max() + 1.0
            near = q[body_t, 1].max(1) > origin[1] - reach
            outfit = bvh(q, body_t[near])
            for abc in angles:
                rot = m[-1, :3, :3] @ Rotation.from_euler("YXZ", abc).as_matrix()
                face = bvh(head @ rot.T + origin, head_t)
                if outfit.overlap(face):
                    raise ValueError(f"{name} pose {i} at {abc}: head into uniform")
                rotations += 1
    print(f"{actor}: {poses} body samples and {rotations} head placements clear", flush=True)


if __name__ == "__main__":
    with np.load(sys.argv[-1]) as data:
        test(dict(data))
