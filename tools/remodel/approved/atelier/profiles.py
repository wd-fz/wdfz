"""Continuous sculpt fields. Millimetres, bind pose, including the overlays at each seam."""

import numpy as np
from finish_mesh import bell, deform, ease


def profile(role, points):
    v = points * 1000.0
    x, y, z = v.copy().T
    mid = dict(lin=3.0, shen=-5.5, qiao=0.0, xu=-2.0, class_boy=0.0, class_girl=0.0, teacher=0.0)[
        role
    ]
    side = np.sign(x - mid)
    r = abs(x - mid)
    u = ease((r - 16.0) / 48.0)
    if role == "lin":
        # The outside of the ear is flared at the top. Keep the lobule closer
        # to the skull and let the jaw turn gradually into the sideburn.
        ear = ease((r - 64.0) / 21.0) * bell(z, -22.0, 26.0) * bell(y, 1578.0, 32.0)
        v[:, 0] -= 2.65 * bell(y, 1565.0, 87.0) + side * ear * (3.1 - 0.045 * (y - 1578.0))
        v[:, 2] += ear * (1.5 - 0.048 * (y - 1578.0))
        v[:, 0] -= 4.2 * u * bell(y, 1642.0, 52.0)
        v[:, 1] -= 6.7 * ease((y - 1693.0) / 52.0) + 0.82 * bell(y, 1540.0, 13.0) * bell(
            x, 1.0, 17.0
        )
        v[:, 2] += 4.1 * ease((y - 1615.0) / 97.0) * ease((-z - 90.0) / 56.0)
        v[:, 0] += side * u * bell(y, 1506.0, 20.0) * 1.57
    elif role == "shen":
        # Bring the comb in at the temples and break the ruler-straight
        # fringe into clumps. Fade before brows and the spectacle rims.
        v[:, 0] -= (
            side
            * ease((r - 48.0) / 42.0)
            * (7.6 * bell(y, 1680.0, 34.0) + 3.25 * bell(y, 1641.0, 24.0))
        )
        v[:, 1] += 3.9 * ease((y - 1676.0) / 36.0) * bell(x, -7.0, 43.0)
        fringe = bell(y, 1623.0, 16.0) * ease((-z - 95.0) / 28.0) * ease((y - 1613.0) / 13.0)
        v[:, 1] += fringe * (2.0 + 3.9 * np.sin(0.133 * x + 0.33) + 1.4 * np.sin(0.366 * x))
        ear = bell(y, 1561.0, 23.0) * ease((r - 62.0) / 21.0) * bell(z, -15.0, 24.0)
        v[:, 0] += side * (2.12 * u * bell(y, 1516.0, 23.0) - 2.55 * ear)
        v[:, 2] += 1.2 * ear
    elif role == "qiao":
        # Reference hair is drawn up and back from both sides to the tie.
        v[:, 0] -= (
            side
            * ease((r - 32.0) / 38.0)
            * (6.4 * bell(y, 1675.0, 27.0) + 1.25 * bell(y, 1654.0, 23.0))
        )
        v[:, 0] += (
            side * ease((r - 56.0) / 16.0) * bell(y, 1586.0, 19.0) * bell(z, -15.0, 29.0) * 2.3
        )
        v[:, 0] -= side * u * bell(y, 1522.0, 27.0) * 1.75
        v[:, 1] -= 2.1 * bell(y, 1504.0, 18.0) * bell(z, -89.0, 41.0) * bell(x, 1.0, 26.0)
    elif role == "xu":
        # Narrow the swept side of the bob and keep the end off the cans.
        mass = ease((-x - 52.0) / 52.0) * ease((y - 1470.0) / 66.0)
        v[:, 0] += mass * (7.85 * bell(y, 1601.0, 96.0) + 2.9 * bell(y, 1663.0, 28.0))
        v[:, 0] -= side * u * ease((y - 1650.0) / 51.0) * 3.7
        v[:, 1] += ease((r - 68.0) / 33.0) * bell(y, 1502.0, 29.0) * (3.6 + 1.4 * np.sin(z * 0.09))
        v[:, 1] -= 2.7 * bell(y, 1473.0, 15.0) * bell(x, -4.0, 29.0) * bell(z, -87.0, 35.0)
    elif role == "class_boy":
        # Widen the bite at the torn corner and press the hair down
        # above the glabella. Teeth and split lip follow the same curve.
        bite = bell(y, 1516.0, 25.0) * ease((-z - 103.0) / 22.0)
        v[:, 0] += side * ease(r / 28.0) * bite * 3.9
        v[:, 1] += bite * (-x * 0.088 + 0.65) * bell(x, -6.0, 42.0)
        v[:, 1] -= (
            bell(y, 1621.0, 29.0) * ease((-z - 137.0) / 41.0) * (3.3 + 2.35 * np.cos(0.12 * x))
        )
        v[:, 0] -= side * ease((r - 67.0) / 33.0) * bell(y, 1650.0, 62.0) * 1.35
    elif role == "class_girl":
        bite = bell(y, 1498.0, 20.0) * ease((-z - 93.0) / 29.0)
        v[:, 0] += side * ease(r / 32.0) * bite * 3.2
        v[:, 1] += bite * (-x * 0.097 - 0.85) * bell(x, -4.0, 43.0)
        v[:, 0] += 2.45 * u * bell(y, 1526.0, 31.0) * bell(z, -78.0, 66.0)
        v[:, 0] += 2.2 * ease((r - 44.0) / 33.0) * bell(y, 1617.0, 37.0)
    elif role == "teacher":
        ear = bell(y, 1578.0, 31.0) * ease((r - 63.0) / 19.0) * bell(z, -14.0, 28.0)
        v[:, 0] -= side * ear * 2.1
        v[:, 1] += ear * (0.9 - 0.047 * (y - 1574.0))
        v[:, 0] += u * side * bell(y, 1491.0, 23.0) * 2.58
        v[:, 2] -= 1.37 * bell(x, 0.0, 14.0) * bell(y, 1569.0, 11.0) * ease((-z - 104.0) / 21.0)
    if role in ("lin", "shen", "qiao", "xu"):
        # Bring the lower ear forward into view. Ease into the skull below
        # the sideburn rather than extending the entire cheek to ear width.
        off, rim, lower, jaw, lift, lobe = {
            "lin": (-3.0, 1587.0, 1563.0, 1537.0, 4.1, 3.65),
            "shen": (-5.5, 1584.0, 1561.0, 1532.0, 3.6, 3.8),
            "qiao": (0.0, 1594.0, 1568.0, 1533.0, 3.8, 4.4),
            "xu": (0.0, 1578.0, 1546.0, 1523.0, 2.8, 2.5),
        }[role]
        radius = abs(x - off)
        ear = ease((radius - 61.0) / 13.0) * bell(z, -9.0, 24.0) * bell(y, rim, 38.0)
        lobe_zone = ease((radius - 57.0) / 17.0) * bell(z, -12.0, 24.0) * bell(y, lower, 16.0)
        v[:, 0] += np.sign(x - off) * (ear * 1.9 + lobe_zone * lobe)
        v[:, 1] -= lobe_zone * 1.8
        v[:, 2] -= ear * lift + lobe_zone * 1.2
        # A wider jaw angle behind the mouth, easing into the chin in front.
        turn = ease((radius - 18.0) / 29.0) * bell(y, jaw, 22.0) * bell(z, -51.0, 53.0)
        v[:, 0] += np.sign(x - off) * turn * (2.6 if role in ("lin", "shen") else 1.85)
        if role == "qiao":
            v[:, 1] -= 7.5 * ease((y - 1650.0) / 59.0)
            v[:, 0] += side * ease((r - 47.0) / 27.0) * bell(y, 1543.0, 24.0) * 1.14
        if role == "xu":
            v[:, 0] -= np.sign(x) * ease((r - 72.0) / 32.0) * bell(y, 1565.0, 84.0) * 4.6
            v[:, 1] -= 3.2 * bell(y, 1668.0, 38.0)
        if role == "shen":
            v[:, 0] += side * ease((r - 58.0) / 26.0) * bell(y, 1670.0, 30.0) * 2.8
        if role == "xu":
            v[:, 1] += 1.6 * bell(y, jaw - 15.0, 22.0) * bell(z, -106.0, 30.0)
    # Zero displacement at the collar, including the seated girl's braid.
    return points + (v * 0.001 - points) * ease((y - 1457.0) / 40.0)[:, None]


def sculpt(a):
    for p in a.parts:
        if p["POSITION"][:, 1].max() > 1.457:
            deform(p, lambda v: profile(a.role, v))
