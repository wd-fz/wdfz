"""R01–03. Two-link inverse kinematics with moving contact under the sole.

For each phase, align the foot to the target pitch and toe bend first.
Find the lowest point of its skinned shell, then solve the knee in a
plane through the hip. Keep some flex in both knees at full reach.
All distances in millimetres unless writing a local transform.
"""

from math import acos, atan2, cos, pi, sin

import numpy as np

from .kinematics import eul, rot


class Shoe:
    def __init__(self, a, k):
        self.k = k
        self.sign = 1 if k == 10 else -1
        # ankle / toe pivot in the rigid plantar shell
        v, w = a.soles[k]
        self.ankle = v - a.B[k + 2, :3, 3] * 1000.0
        self.toe = v - a.B[k + 3, :3, 3] * 1000.0
        self.toe_w = w[:, k + 3, None]
        self.relative = (a.B[k, :3, 3] - a.B[0, :3, 3]) * 1e3
        u = np.diff(a.B[k : k + 3, :3, 3], axis=0) * 1e3
        self.l1, self.l2 = np.linalg.norm(u[:, 1:], axis=1)
        self.a1, self.a2 = np.arctan2(-u[:, 2], -u[:, 1])
        self.x = u[:, 0].sum()

    def foot(self, tilt, toe=0.0, turn=0.0, roll=0.0):
        self.F = rot([tilt, turn, roll])
        self.T = rot([toe, 0.0, 0.0])
        sole = self.ankle + self.toe_w * (self.toe @ (self.T.T - np.eye(3)))
        return -(sole @ self.F[1]).min()

    def prepare(self, l, lateral=0.0, yaw=0.0):
        self.pre = rot([0, yaw, lateral])
        self.span = l[0, :3, :3] @ self.pre
        self.inv = np.linalg.inv(self.span[1:, 1:])

    def target(self, l, goal, limit=0.998):
        p = l[0, :3, :3] @ self.relative + l[0, :3, 3] * 1e3
        y, z = self.inv @ (goal - p[1:] - self.span[1:, 0] * self.x)
        d = np.hypot(y, z)
        self.extra = max(0.0, d - (self.l1 + self.l2) * limit)
        d = np.clip(d, abs(self.l1 - self.l2) + 1.0, self.l1 + self.l2 - 0.75)
        x = atan2(-z, -y) + acos(
            np.clip((self.l1**2 + d * d - self.l2**2) / (2 * self.l1 * d), -1.0, 1.0)
        )
        u = (
            acos(np.clip((self.l1**2 + self.l2**2 - d * d) / (2 * self.l1 * self.l2), -1.0, 1.0))
            - pi
        )
        k = self.k
        turn = lambda v: np.array([[1.0, 0.0, 0.0], [0.0, cos(v), -sin(v)], [0.0, sin(v), cos(v)]])
        l[k, :3, :3] = self.pre @ turn(x - self.a1)
        l[k + 1, :3, :3] = turn(u + self.a1 - self.a2)
        l[k + 2, :3, :3] = (l[0, :3, :3] @ l[k, :3, :3] @ l[k + 1, :3, :3]).T @ self.F
        l[k + 3, :3, :3] = self.T


def support(j, fast):
    if fast:
        lead = [-322, -211, -65, 82, 217, 343, 421, 467, 456, 366, 218, 23, -186, -297, -354, -351]
        pitch = [6, 1, 0, -3, -8, -20, -33, -48, -55, -49, -38, -19, -5, 7, 10, 9]
        toe = [0, 0, 0, 1, 4, 11, 16, 15, 12, 7, 1, 0, 0, 0, 0, 0]
        ground = [14, 6, 4, 4, 6, 13, 49, 102, 165, 206, 219, 214, 191, 144, 90, 38]
    else:
        lead = [-352, -286, -193, -89, 18, 120, 227, 309, 369, 403, 353, 211, 39, -124, -270, -341]
        pitch = [9, 2, 0, 0, 0, -2, -7, -13, -21, -29, -30, -19, -9, 0, 7, 11]
        toe = [0, 0, 0, 0, 0, 1, 4, 9, 13, 17, 15, 10, 4, 0, 0, 0]
        ground = [2.8, 2.8, 2.8, 2.8, 2.8, 2.8, 2.8, 2.8, 3.0, 6, 28, 69, 93, 74, 41, 17]
    return lead[j], pitch[j], toe[j], ground[j]


def step(a, tag, seq):
    shoes = [Shoe(a, k) for k in [10, 19]]
    base = a.B[0, 1, 3] * 1000.0
    fast = tag == "run_loop"
    for i in range(17):
        l = seq[i]
        u = (i - 4) % 8
        l[0, 1, 3] = 0.001 * (
            base
            + (
                [-60, -78, -92, -88, -69, -49, -37, -43]
                if fast
                else [-92, -65, -43, -33, -28, -32, -44, -68]
            )[u]
        )
        desired = []
        for j, s in enumerate(shoes):
            p = (i - 4 + j * 8) % 16
            z, b, t, h = support(p, fast)
            y = s.foot(b, t)
            s.prepare(l, lateral=s.sign * 1.05)
            desired.append(np.array([y + h, z]))
        for _ in range(5):
            for j, s in enumerate(shoes):
                s.target(l, desired[j])
            extra = max(s.extra for s in shoes)
            if extra < 0.01:
                break
            l[0, 1, 3] -= 0.0012 * extra


def adjust(a, tag, lset):
    shoes = [Shoe(a, k) for k in [10, 19]]
    base = a.B[0, 1, 3] * 1e3
    turn = tag.startswith("turn")
    side = tag in ["left_loop", "right_loop"]
    hurt = tag == "limp_loop"
    for i, l in enumerate(lset):
        u = (i - 4) % 8
        raw = eul(l[:, :3, :3])
        n = i * 2.0 * pi / 16.0
        if turn:
            drop = 15.0 + 6.0 * sin(n) ** 2
        elif side:
            drop = 21.0 + 31.0 * (0.5 + 0.5 * sin(n) * (1.0 if tag == "right_loop" else -1.0))
        else:
            drop = 44.0 + 28.0 * cos(u * pi / 4.0) + 10.0 * hurt * sin(n)
        l[0, 1, 3] = 0.001 * (base - drop)
        goals = []
        for j, b in enumerate(shoes):
            p = (i - 4 + j * 8) % 16
            if tag == "back_loop":
                p = (12 - i + j * 8) % 16
            x, y, z = raw[b.k]
            lead, tilt, toe, d = support(p, False)
            if turn:
                forward = -x * 10.0
                relief = 2.8 + 32.0 * np.sin(np.pi * max(0, p - 8) / 8.0) ** 2
                b.prepare(l, lateral=(4.05 if a.model == "qiao" else 2.8) * b.sign, yaw=y)
                rise = b.foot(-1.7 * max(0.0, (d - 3.0) / 95.0), 0.0, y * 0.78)
            elif side:
                forward = -x * 7.0
                b.prepare(l, lateral=z)
                rise = b.foot(tilt * 0.31, toe * 0.3)
                relief = 3.0 + 0.55 * max(0.0, d - 4.0)
            else:
                amp = (0.55 if j == 0 else 0.78) if hurt else 0.77
                forward = lead * amp
                b.prepare(l, lateral=1.5 * b.sign)
                rise = b.foot(tilt * amp, toe * amp)
                relief = 3.5 + max(0.0, d - 3.0) * amp
            goals.append(np.array([rise + relief, forward]))
        for _ in range(4):
            for b, g in zip(shoes, goals):
                b.target(l, g)
            extra = max(b.extra for b in shoes)
            if extra < 0.02:
                break
            l[0, 1, 3] -= extra * 0.0012


LATERAL = ["back_loop", "right_loop", "left_loop", "turn_left_loop", "turn_right_loop", "limp_loop"]


def squat(a, seq, car=False):
    # Balanced on both shoes with the toes turned gently out
    shoes = [Shoe(a, k) for k in (10, 19)]
    base, zL, zR, pitch, width = 583.0, -56.0, -91.0, -2.5, 6.3
    for i, l in enumerate(seq):
        if not car:
            l[0, 1, 3] = base * 0.001
        for j, s in enumerate(shoes):
            if car:
                old = a.world(l) @ a.B
                z = old[s.k + 2, 2, 3] * 1.0e3
                y = s.foot(0.0)
                s.prepare(l, lateral=2.5 * s.sign)
            else:
                z = zL if j == 0 else zR
                y = s.foot(pitch, -pitch * 0.64, -8.0 * s.sign)
                s.prepare(l, lateral=width * s.sign, yaw=-6.5 * s.sign)
            s.target(l, [y + 1.65, z])
