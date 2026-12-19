"""Seated X05. Weight shifts at the seat, shoulder, elbow and hand."""

import numpy as np
from pupils.shape import bell, ease


def forward(v):
    x, y, z = v.T
    # Shift the hips onto the seat, keeping the ankles planted. Roll
    # the back forward but leave both hands in the gap between books.
    hip = ease((y - 222.0) / 247.0) * (1.0 - ease((y - 629.0) / 229.0))
    back = ease((y - 620.0) / 379.0)
    wrist = ease((-z - 222.0) / 92.0) * ease((y - 650.0) / 50.0) * ease((927.0 - y) / 86.0)
    reach = (46.0 * back - 34.0 * hip) * (1.0 - wrist) + 13.0 * wrist
    arm = ease((abs(x) - 102.0) / 63.0) * ease((y - 645.0) / 82.0)
    chest = ease((y - 811.0) / 196.0)
    turn = ease((y - 874.0) / 168.0) * (1.0 - 0.71 * arm)
    reach += (y - 920.0) * 0.189 * turn
    reach -= arm * (19.0 * chest + 8.0 * bell(y, 778.0, 94.0) * ease((z + 266.0) / 92.0))
    reach += ease((y - 934.0) / 98.0) * 7.0 * ease((142.0 - abs(x)) / 72.0)
    reach -= ease((-z - 156.0) / 75.0) * ease((y - 821.0) / 106.0)

    # The elbows lift. On the left the underside of the sleeve also
    # has to bridge a pen on the way down to the edge of the desk.
    down = back * (1.0 - wrist) * (1.0 - ease((-z - 154.0) / 60.0) * ease((886.0 - y) / 79.0))
    pen = ease((-z - 172.0) / 54.0) * ease((852.0 - y) / 69.0) * ease((y - 698.0) / 52.0)
    dy = -7.0 * down + pen * ease((-x - 111.0) / 42.0) * bell(z, -224.0, 43.0) * 10.28
    dy += arm * bell(y, 770.0, 97.0) * ease((z + 320.0) / 110.0) * 20.0
    dy += (z + 130.0) * 0.174 * ease((y - 836.0) / 154.0)
    # Dip the points of the collar below the arc of the chin.
    dy -= 2.0 * ease((y - 1019.0) / 55.0)
    dy -= 10.0 * ease((y - 953.0) / 61.0) * ease((1087.0 - y) / 45.0) * ease((abs(x) - 11.0) / 45.0)
    return v + np.c_[np.zeros(len(v)), dy, -reach]


def gather(v, side):
    q = v[:1110].reshape(30, 37, 3)
    r = q - q[:, :36].mean(1, keepdims=True)
    t = np.arange(len(q))[:, None]
    top = ease((r[:, :, 1] - 1.0) / 17.0)
    turn = ease((t - 24.0) / 2.0) * (1.0 - ease(t - 28.0))
    # Re-centre the folded return. Keep the thumb side open while
    # drawing the top of the opening down towards the wrist.
    dx = 0.85 * side + (1.8 + side) * ease(t - 28.0) - 1.44 * turn
    inside = 1.0 - ease((r[:, :, 0] * side - 2.0) / 24.0)
    arch = (0.12 + 0.88 * inside) * top
    dy = (-0.26 + side * 0.23) - 12.2 * arch
    shift = np.stack([np.broadcast_to(dx, dy.shape), dy, np.zeros_like(dy)], -1)
    q += ease((t - 21.0) / 4.0)[:, :, None] * 0.54 * (shift - r * [0.056, 0.043, 0.056])
    angle = np.arange(q.shape[1])[None, :] * (2.0 * np.pi / 36.0)
    rolls = 5.41 * np.sin(t * 2.58 + 0.88 * np.sin(angle * 2.0) + 0.55 * side)
    rolls += 1.25 * np.sin(t * 1.97 + 3.0 * angle)
    q[:, :, 1] += top * ease((t - 18.0) / 1.9) * (1.0 - ease((t - 22.0) / 2.0)) * rolls
    q[:, -1] = q[:, 0]
