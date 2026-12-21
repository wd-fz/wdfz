"""Check the full skinned hand against the V04 tin and the V04/V08 desk top."""

import sys

import fcl
import numpy as np
from grip_check import parts, props, surface


def check(path):
    a = np.fromfile(path, "<f").reshape(4, 8, 19, 4, 3).astype(float)
    tin = props("chalk_box")
    for r, role in enumerate(["lin", "shen", "qiao", "xu"]):
        for side, seq in [("L", a[r, :1]), ("R", a[r, 1:8])]:
            origin = [-390, -160, -570] if side == "L" else [-294, -123, -483]
            top = fcl.CollisionObject(
                fcl.Box(780, 30, 440), fcl.Transform(np.eye(3), np.array(origin) - [0, 15, 0])
            )
            mind = np.ones(len(seq)) * 1000
            gap = np.full((len(seq), 3), 9999.0)
            for digit, faces, p, j, w in parts(role, side):
                for i, f in enumerate(seq):
                    q = np.einsum("nijk,nj,ni->nk", f[1:][j], p, w) * 1000
                    surf = surface(q, faces)
                    mind[i] = min(mind[i], fcl.distance(surf, top))
                    if side == "R":
                        u = surface((q - f[0, 3] * 1000) @ f[0, :3].T, faces)
                        gap[i, digit] = min(gap[i, digit], min(fcl.distance(u, c) for c in tin))
            if not np.isfinite(mind).all() or mind.min() <= 0:
                raise ValueError(f"{role} {side} desk contact {mind}")
            if side == "L":
                if mind[0] > 1.0:
                    raise ValueError(f"{role} floating above desk")
                print(role, "support mm", mind.round(3))
            else:
                if not np.isfinite(gap).all() or gap.min() <= 0 or gap[3:, :2].max() > 1.0:
                    raise ValueError(f"{role} invalid tin grip {gap}")
                print(role, "desk minimum mm", mind.min().round(3), "tin mm", gap[3].round(3))


if __name__ == "__main__":
    check(sys.argv[1])
