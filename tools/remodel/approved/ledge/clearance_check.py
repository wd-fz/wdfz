"""Blender check of the skinned hands, the supporting ledge and the imported fence."""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pupils.shape import bvh, normal, unit
from wraith.motion import check_mesh, matrices


def surface(tri):
    v = tri.reshape(-1, 3).astype(float)
    return bvh(v[:, [2, 1, 0]] * [-1000.0, 1000.0, 1000.0], np.arange(len(v)).reshape(-1, 3))


def check(data):
    body, head = data["body"], data["head"]
    t, f = data["body_t"], data["head_t"]
    normal0 = data["normals"]
    bind = np.c_[body, np.full(len(body), 1000.0)]
    j, w = data["j"], data["w"]
    walls = {k: surface(v) for k, v in data.items() if k.startswith("campus")}
    if len(walls) != 5:
        raise ValueError("missing outdoor tier")
    _, start, end, _ = data["ends"]
    fingers = []
    soles = []
    reference = None
    frames = data["frames"].astype(float)
    for i, m in enumerate(frames):
        q = matrices(m, bind, j, w)
        h = head @ m[23, :, :3].T + 1000.0 * m[23, :, 3]
        axes = m[24, :, :3]
        base = m[24, :, 3] * 1000.0
        half = m[25].diagonal() * 500.0
        if np.max(abs(axes - np.eye(3))) > 0.00001:
            raise ValueError(f"sample {i}: ledge rotated away from the wall")
        local = (q - base) @ axes
        shoes = local[start:end]
        if (abs(shoes[:, [0, 2]]) > half[[0, 2]]).any():
            raise ValueError(f"sample {i}: heel outside the support")
        for sign in (1, -1):
            sole = shoes[shoes[:, 0] * sign > 0.0, 1].min() - half[1]
            if not 0.05 < sole < 1.0:
                raise ValueError(f"sample {i}: sole off ledge {sole}")
            soles.append(sole)
        # The body is planted as one piece except for its translation
        # around a pier. The head tracks independently across the rail.
        centered = local - local[0]
        if reference is None:
            reference = centered
            check_mesh(centered, t, "wall posture")
            basis = np.einsum("vk,vkij->vij", w, m[j, :, :3])
            n = unit(np.einsum("vij,vj->vi", basis, normal0))
            dot = (normal(centered, t) * unit(n[t].mean(1))).sum(1)
            if dot.min() <= 0.0:
                raise ValueError(f"backwards skinned normal at triangle {dot.argmin()}")
        elif np.max(abs(centered - reference)) > 0.18:
            raise ValueError(f"sample {i}: planted stance moved")
        outfit = bvh(q, t)
        portrait = bvh(h, f)
        if outfit.overlap(portrait):
            raise ValueError(f"sample {i}: hair or face through clothing")
        for tier, wall in walls.items():
            if wall.overlap(outfit) or wall.overlap(portrait):
                raise ValueError(f"sample {i} in {tier}: crossed the wall at {m[25, :, 3]}")
        # Once clear of the return pillars the four finger pads on
        # each hand rest within one millimetre of the coping.
        hand = local[end:]
        if hand[:, 2].min() < -706.0:
            for x in (-181.0, -161.0, -138.0, -113.0, 116.0, 142.0, 165.0, 185.0):
                region = (abs(hand[:, 0] - x) < 8.0) & (hand[:, 2] < -600.0)
                gap = hand[region, 1].min() + half[1] - 1620.0
                if not 0.05 < gap < 1.0:
                    raise ValueError(f"sample {i}: finger at {x} off the wall by {gap} mm")
                fingers.append(gap)
    if not fingers:
        raise ValueError("no sample on the coping")
    print(
        f"perimeter: {len(frames)} wall poses across {len(walls)} tiers clear, "
        f"sole {min(soles):.3f}–{max(soles):.3f} mm, "
        f"fingers {min(fingers):.3f}–{max(fingers):.3f} mm",
        flush=True,
    )


if __name__ == "__main__":
    with np.load(sys.argv[-1]) as archive:
        check(dict(archive))
