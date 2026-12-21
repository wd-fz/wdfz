"""Turnaround edits in world millimetres, left/right in mesh coordinates.

Each field follows the whole surface (including split normals and attached
parts). All parameters are independent of the camera at run time.
"""

import numpy as np

from finish_mesh import bell, deform, ease


def lin(x, y, z):
    # The fringe sweeps left from a high part. Avoid a shelf at the
    # temple: keep the mass down to the top of the ear and round it off.
    rx = x + 3.0
    r = abs(rx)
    s = np.sign(rx)
    rim = ease((r - 22) / 50)
    temple = rim * bell(y, 1617, 28) * bell(z, -25, 72)
    crown = ease((y - 1648) / 70)
    dx = s * (5.7 * temple + 2.5 * rim * bell(y, 1658, 33))
    dx += rim * (-3.65 * bell(y, 1648, 55) - 2.7 * bell(y, 1609, 25))
    dx += crown * (-4.2 - 7.3 * s * ease(r / 67))
    dy = -4.5 * ease((y - 1680) / 55) + 2.8 * bell(y, 1706, 30) * bell(x, 0, 29)
    # Flatten the narrow point at the crown. Bring the hair at the
    # nape closer to the skull, leaving a sweep under the occiput.
    dz = (7.4 * ease((-z - 51) / 75) - 10.8 * ease((z + 33) / 85)) * bell(y, 1707, 46)
    dz -= (4.6 * bell(y, 1610, 78) + 4.7 * bell(y, 1523, 16)) * ease((z + 16) / 64)
    dz -= 3.0 * bell(y, 1640, 19) * ease((-z - 90) / 39)
    # Move both ears towards the arc of the jaw. Taper the helix at
    # the lobe and turn the cheeks into it without translating the eyes.
    ear = ease((r - 58) / 24) * bell(y, 1575, 32) * bell(z, -20, 32)
    dx -= 1.9 * ear
    dx += s * ear * (0.035 * (y - 1573) - 0.3)
    dx -= ease(r / 50) * bell(y, 1533, 40) * 4.1
    dy -= 1.1 * ear
    dz += ear * 2.9
    dz += 2.35 * ease((-z - 110) / 25) * bell(y, 1587, 25)
    dz += 1.3 * bell(z, -116, 25) * bell(y, 1511, 29)
    # Pull the facial features together with the brow line. Both
    # corneal shells and the lids follow this same shift.
    centre = ease((-z - 28) / 60) * ease((80 - r) / 32)
    dx -= 5.52 * centre * ease((1727 - y) / 66)
    dx += 0.76 * bell(x, 19, 26) * bell(y, 1613, 22) * centre
    # Suppress the oversized ridge where front and side combs meet.
    dx -= s * 3.45 * rim * bell(y, 1649, 34) * bell(z, -85, 31)
    dy -= 3.55 * bell(y, 1737, 20) * bell(x, -4, 18)
    # Sweep the temporal cap down to the ear; do not drag the ear
    # tips out with the hair. Preserve the valley behind the tragus.
    mass = ease((r - 54) / 24) * bell(z, -36, 58)
    dy -= 6.2 * mass * bell(y, 1625, 20)
    dx += s * mass * (4.6 * bell(y, 1612, 20) - 2.2 * bell(y, 1652, 25))
    ear_tip = ease((r - 62) / 17) * bell(z, -19, 22)
    dx += s * ear_tip * (3.9 * bell(y, 1562, 13) - 2.2 * bell(y, 1598, 12))
    dy += ear_tip * 0.98 * bell(y, 1563, 11)
    dz += 1.8 * ear_tip * bell(y, 1595, 13)
    # Reduce the under-chin shelf. Give a small rake to the forelock.
    dy += 2.5 * bell(y, 1493, 19) * bell(z, -82, 24)
    dz += 3.5 * bell(y, 1490, 35) * bell(z, -75, 23)
    dz -= (4.6 * bell(y, 1648, 18) + 3.3 * bell(y, 1678, 21)) * ease((-z - 90) / 46)
    dx -= s * ear_tip * 2.6 * bell(y, 1594, 17)
    dz -= ear_tip * (5.3 * bell(y, 1566, 12) + 1.6 * bell(y, 1580, 22))
    dx -= (
        s
        * rim
        * (4.7 * bell(y, 1618, 17) + 5.5 * bell(y, 1709, 28) + 2.0 * bell(y, 1548, 24))
    )
    dx -= 3.3 * bell(y, 1690, 18) * rim
    dz += ease((-z - 78) / 54) * (6.8 * bell(y, 1678, 24) + 4.0 * bell(y, 1706, 14))
    dz -= 2.4 * bell(y, 1685, 39) * ease((z + 33) / 79)
    # Curl the top of the helix inwards while retaining the lobe.
    dx -= s * ear_tip * 3.2 * bell(y, 1604, 12)
    dy += 2.2 * ear_tip * bell(y, 1594, 12)
    # Arc of the cheekbone in front of the ear. Avoid a straight
    # ledge from the cheek down to the mandibular angle.
    arch = bell(y, 1568, 27) * ease((r - 34) / 24)
    dx += s * arch * (2.7 * bell(z, -78, 24) - 2.2 * bell(z, -44, 17))
    # Reduce the flat cut across the upper edge of the ear.
    helix = bell(z, -21, 18) * ease((r - 49) / 22)
    dx += helix * (4.2 * bell(y, 1597, 11) - s * 2.7 * bell(y, 1563, 11))
    dy += helix * 2.8 * bell(y, 1594, 12)
    dx -= s * 1.7 * bell(y, 1544, 24) * ease((r - 24) / 21)
    dx += 1.3 * bell(y, 1512, 21) * ease((r - 24) / 16)
    # Front volume of the crest and overhang of the fringe.
    dx += s * 2.9 * bell(y, 1723, 12) * ease(r / 26)
    dx += 6.1 * bell(y, 1723, 11)
    dz -= 5.7 * bell(y, 1644, 19) * ease((-z - 112) / 27)
    dy -= 4.15 * bell(y, 1648, 13) * ease((-z - 120) / 17)
    # Raise the helix away from the lobe. Pull the wall above it in.
    dy += helix * 3.52 * bell(y, 1588, 19)
    dx += s * helix * 2.35 * bell(y, 1596, 12)
    dz -= helix * 1.83 * bell(y, 1587, 21)
    # The upper rim turns towards the tragus. Keep a broad roll
    # above the canal, with a lower posterior edge under the hair.
    dome = ease((r - 56.0) / 22.0) * bell(y, 1599.0, 16.0)
    peak = dome * bell(z, -6.5, 11.0)
    dy -= 5.25 * peak
    dy += 1.6 * dome * bell(z, -27.0, 12.0)
    dx -= s * (1.92 * peak - 1.28 * dome * bell(z, -25.0, 14.0))
    dz -= dome * bell(z, -15.0, 19.0) * 3.8
    dx += 5.5 * bell(y, 1720, 16) * bell(x, -40, 29)
    dx -= s * 1.4 * rim * bell(y, 1703, 18)
    return dx, dy, dz


def shen(x, y, z):
    # Move the frame rigidly with the brow. In profile the head inclines
    # ahead of the shoulders; keep attachment points below the neck fixed.
    r = abs(x + 5.5)
    side = np.sign(x + 5.5)
    cap = ease((y - 1614) / 40)
    lateral = ease((r - 43) / 40)
    dz = -15.7 * ease((y - 1492) / 54)
    dz -= ease((z + 68) / 115) * (4.7 * bell(y, 1622, 61) + 4.5 * bell(y, 1663, 32))
    dz += ease((-z - 45) / 86) * (9.7 * bell(y, 1695, 35) - 6.5 * bell(y, 1638, 22))
    dz -= 3 * bell(y, 1525, 32) * ease((z + 15) / 40)
    dx = -side * lateral * (6.9 * bell(y, 1690, 30) + 2.2 * bell(y, 1634, 17)) * cap
    dx += 3.3 * ease((z + 18) / 80) * cap
    dx += side * lateral * 3.4 * bell(y, 1611, 14) * bell(z, -65, 43)
    dx -= side * ease((r - 57) / 32) * bell(y, 1576, 17) * bell(z, -17, 25) * 2.25
    # Preserve the eye line while opening the acute break at the jaw.
    dx += side * bell(y, 1532, 40) * bell(z, -62, 46) * ease((r - 34) / 17) * 1.9
    dy = -2.5 * ease((y - 1696) / 28)
    dy += 3.5 * ease((y - 1638) / 53) * bell(x, -5, 43) * bell(z, -75, 50)
    dy -= 5.4 * bell(y, 1628, 18) * ease((r - 45) / 25) * bell(z, -44, 46)
    # Give the jaw a longer underside while easing the shelf under
    # the lobe. Keep the chin centre forward of the shirt collar.
    dz -= 12.8 * bell(y, 1504, 16) * ease((-z - 64) / 35)
    dy += 2.1 * bell(y, 1500, 18) * ease((-z - 58) / 43)
    dz -= 4.1 * bell(y, 1514, 19) * ease((z + 60) / 57)
    dx -= side * ease((r - 29) / 32) * bell(y, 1548, 23) * bell(z, -23, 38) * 5.6
    dx += side * ease((r - 24) / 36) * bell(z, -78, 23) * bell(y, 1566, 22) * 1.5
    # Round off the notch above the temples. Keep the front of the
    # fringe higher than the frames; no UV or attachment changes.
    dx += side * ease((r - 44) / 34) * bell(y, 1614, 12) * 3.8
    dx += lateral * (1.7 * bell(y, 1644, 22) + 1.6 * bell(y, 1658, 32))
    arch = bell(y, 1565, 30) * ease((r - 37) / 21)
    dx += side * arch * (3.6 * bell(z, -78, 21) - 1.6 * bell(z, -42, 15))
    dz -= 3.1 * bell(y, 1634, 16) * ease((-z - 95) / 35)
    dy -= ease((y - 1679) / 40) * (1.6 + 2.7 * ease((z + 71) / 78))
    dx -= side * lateral * (4.85 * bell(y, 1691, 15) - 1.3 * bell(y, 1654, 15))
    dz += 6.3 * bell(y, 1683, 26) * ease((-z - 68) / 52)
    # Bring the lower part of the pinna forward and extend the lobe.
    root = bell(z, -16, 19) * ease((r - 49) / 20)
    dx += root * bell(y, 1561, 10) * 0.78
    dy -= root * bell(y, 1566, 11) * 3.8
    dz -= root * bell(y, 1569, 13) * 2.1
    dx -= side * ease((r - 34) / 21) * bell(y, 1549, 15) * 2.8
    dx += side * ease((r - 24) / 17) * bell(y, 1518, 17) * 0.9
    # Roll the hairline around the back of the neck.
    dz -= bell(y, 1501, 19) * ease((z + 40) / 74) * 16.2
    dz += bell(y, 1490, 10) * ease((-z - 66) / 39) * 9.2
    dz -= bell(y, 1477, 17) * bell(z, -47, 33) * 9.4
    dz += 3.5 * bell(y, 1552, 12) * ease((-z - 91) / 34)
    dy += 1.6 * bell(y, 1506, 18) * bell(z, -80, 27)
    return dx, dy, dz


from .faculty import contour as teacher
from .pupils import boy, girl
from .qiao import contour as qiao
from .xu import contour as xu

CAST = {
    "lin": lin,
    "shen": shen,
    "qiao": qiao,
    "xu": xu,
    "class_boy": boy,
    "class_girl": girl,
    "teacher": teacher,
}


def cast(actor, weight=1.0, *, seated=False):
    field = CAST[actor.role]
    if actor.role in ("lin", "shen", "qiao"):
        from .uniform import taper

        taper(actor)

    def warp(p):
        x, y, z = (p * 1000).T
        mask = ease((y - 1467) / 43)
        from .profile import depth

        shift = np.column_stack(field(x, y, z)) * (weight * mask)[:, None]
        shift[:, 2] += depth(actor.role, *((p * 1000 + shift).T)) * weight * mask
        return p + shift * 0.001

    for part in actor.parts:
        if part["POSITION"][:, 1].max() > 1.467:
            if part["material"] in (
                "Skin",
                "R05_Wisps",
                "R05_Fringe",
                "R05_Braid",
                "R05_Flyaways",
            ):
                from atelier.core import reshape

                reshape(part, warp(part["POSITION"].astype(float)) * 1000, 0.36)
            else:
                deform(part, warp)

    if actor.role in ("lin", "shen"):
        from .tufts import comb

        comb(actor)

    if actor.role == "teacher" and "R06_Gunmetal" in actor.mats:
        from .keratin import comb_light

        comb_light(actor)
        from .faculty import locks, slacks

        slacks(actor)
        locks(actor)

    if actor.role.startswith("class_"):
        from .pinna import polish
        from .pupils import fringe, lining, plait, trousers

        trousers(actor)
        lining(actor)

        if actor.role == "class_boy":
            from .pupils import throat

            if not seated:
                throat(actor)
            fringe(actor)
            polish(actor.by_name("Skin"), 2.7, 1579.0, -53.0, 0.67, 0.77)
        else:
            from .keratin import shade

            plait(actor)
            shade(actor, "R05_Wisps", [3, 4, 5])
            shade(actor, "R05_Flyaways", [8, 10, 11], 0.8)
            polish(actor.by_name("Skin"), 0.5, 1565.0, -19.0, 0.64, 0.73)
            from .pinna import retain_folds

            retain_folds(actor.by_name("Skin"))
    if actor.role == "xu":
        from .xu import tendrils

        tendrils(actor)

    if actor.role == "qiao":
        from . import pinna
        from .qiao import bundles

        bundles(actor)
        pinna.polish(actor.by_name("Skin"), -1.0, 1586.0, -6.0, 0.61, 0.79)

    if actor.role == "shen":
        from .pinna import polish

        polish(actor.by_name("Skin"), -5.5, 1588.0, -30.0, 0.91, 0.87)
        # Keep the hinge joins rigid. Bend the ends just above the
        # helix tip and keep the bridge clear of the brow.
        glass = actor.by_name("R02Glasses")

        def spectacles(v):
            x, _, z = (v * 1000).T
            q = v.copy()
            q[:, 1] += ease((z + 62) / 26) * np.where(x < 0, 0.00049, 0.00021)
            q[:, 2] -= 0.00031 * ease((-z - 78) / 40)
            return q

        deform(glass, spectacles)
        from .carry import sling

        sling(actor)
    if actor.role == "lin":
        lin_lapel(actor)
        recess_brow(actor)
        from .carry import suspend

        suspend(actor, 19.5, -6.2)
        from .pinna import polish

        polish(actor.by_name("Skin"), -4.0, 1598.0, -22.0, 0.77, 0.92)


def lin_lapel(actor):
    from atelier.core import reshape
    from portrait.collar import collar

    p, u, _, inv, at = collar(actor)
    v = p["POSITION"].astype(float) * 1000
    q = u[at]
    x, _y, z = q.mean(0).transpose(2, 0, 1)
    up = np.linspace(0, 1, 7)[:, None]
    face = ease((43 - z) / 67)
    side = np.tanh(x / 25)
    right = ease((-x + 12) / 39)
    # Keep a closed rolled rim, let both leaves flare over the seam.
    q[:, :, :, 0] += side * (3.1 + right * 5.2 + 6.1 * np.sin(up * 2.52)) * face
    q[:, :, :, 2] -= (7.0 + up * 10.2) * face
    q[:, :, :, 1] += right * 3.0 * up
    q[:, :, :, 0] -= face * 1.5
    across = np.arange(72)[None, :]
    q[:, :, :, 0] -= 2.8 * bell(across, 13, 5) * bell(up, 0, 0.39)
    q[:, :, :, 2] -= 24.6 * bell(across, 0, 9) * bell(up, 0.115, 0.4)
    q[:, :, :, 2] -= 14.2 * bell(across, 71, 8) * bell(up, 0.115, 0.4)
    q[:, :, :, 0] += 5.8 * bell(across, 0, 4) * ease(up)
    q[:, :, :, 2] -= 6.7 * bell(across, 0, 6) * ease(up)
    # Widen the front wings of the stand and roll them back
    # before the points meet the white collar.
    q[:, :, :, 0] -= 20 * bell(across, 0, 5) * bell(up, 0, 0.44)
    q[:, :, :, 0] += 12 * bell(across, 71, 6) * bell(up, 0.02, 0.38)
    q[:, :, :, 0] -= 6.5 * bell(across, 71, 5) * bell(up, 0.51, 0.31)
    q[:, :, :, 2] -= 7.5 * bell(across, 6, 7) * bell(up, 0.28, 0.44)
    q[:, :, :, 2] -= 7 * bell(across, 63, 8) * bell(up, 0.34, 0.48)
    q[:, :, :, 0] -= 3.5 * bell(across, 19, 4) * bell(up, 0.02, 0.32)
    q[:, :, :, 0] -= 6.2 * bell(across, 71, 3) * bell(up, 0.45, 0.39)
    q[:, :, :, 0] += 8 * bell(across, 0, 4) * bell(up, 0.65, 0.38)
    q[:, :, :, 2] -= 9.8 * bell(across, 68, 6) * bell(up, 0.48, 0.37)
    q[:, :, :, 2] -= 4.3 * bell(across, 0, 6) * bell(up, 0.55, 0.35)
    # Fold back the stand's outside corner, keeping the stitched seam.
    edge = bell(across, 0, 6) * ease((up - 0.36) / 0.62)
    q[:, :, :, 0] += edge * 10.3
    q[:, :, :, 1] += edge * 3.2
    q[:, :, :, 2] += edge * (-1.4)
    q[:, :, :, 0] += bell(across, 5, 9) * ease((up - 0.46) / 0.54) * 6.6
    q[:, :, :, 0] += bell(across, 63, 5) * ease((up - 0.34) / 0.55) * 5.7
    q[:, :, :, 1] += bell(across, 65, 7) * ease(up) * 5.1
    q[:, :, :, 1] += bell(across, 14, 9) * ease(up) * 3.4
    q[:, :, :, 0] += bell(across, 12, 8) * ease(up) * 2.8
    q[:, :, :, 2] -= bell(across, 6, 6) * ease(up) * 3.1
    # The stand's front edge slopes into the chest. Preserve both
    # layers of cloth and let the back rise independently of the lapels.
    old = q.copy()
    roll(q)
    q = old + 0.75 * (q - old)
    u[at] = q
    sel = np.isin(inv, at)
    v[sel] = u[inv[sel]]
    reshape(p, v)


def roll(q):
    a = np.arange(72)[None, :]
    t = np.linspace(0, 1, 7)[:, None]
    x, y, z = q.mean(0).transpose(2, 0, 1)
    s = np.sign(x)
    cold = ease((a - 54) / 14)
    left = ease((25 - a) / 18)
    front = ease((31.0 - z) / 58.0)
    # Bend outwards to clear the shirt leaves as the shoulder bends.
    flare = np.sin(1.42 * t)
    q[:, :, :, 0] += s * front * flare * (9.0 + 8.4 * left + 5.7 * cold)
    q[:, :, :, 0] -= 2.7 * bell(a, 9, 4)
    # Tilt the stitched roll. Preserve a minimum 7mm of visible cloth
    # above its seam at rest. Leave the rear neck return untouched.
    top = 1494.5 - 0.83 * np.maximum(-z, 0.0) + 0.25 * np.maximum(z, 0.0)
    change = np.maximum(0.0, y - top)
    fall = 14.0 * ease((10 - z) / 75) * bell(t, 0.33, 0.29)
    q[:, :, :, 1] -= front * 0.87 * change + fall * 0.42 + 6.2 * ease((-z - 37) / 44)
    q[:, :, :, 1] -= ease((-z - 33) / 57) * bell(a, 0, 9) * 4.2
    q[:, :, :, 1] -= 2.5 * ease((24 - z) / 40) * bell(a, 4, 6)
    q[:, :, :, 1] += 3.2 * bell(a, 16, 7) * t
    q[:, :, :, 2] -= 3.0 * front * bell(t, 0.44, 0.38)
    q[:, :, :, 2] += 10.0 * ease((t - 0.41) / 0.58) * bell(a, 0, 12)
    q[:, :, :, 0] -= 1.1 * left
    q[:, :, :, 0] += 5.9 * bleed(a, t)


def bleed(a, t):
    return ease(t) * bell(a, 11, 6)


def recess_brow(actor):
    from atelier.core import island, reshape

    p = actor.by_name("Skin")
    v = p["POSITION"].astype(float) * 1000
    x, y, z = v.T
    # Beneath the broken fringe the skin slopes back from the brow,
    # rather than following the convex envelope of the guide hairs.
    exposed = bell(x, -33, 32) * bell(y, 1641, 26) * ease((y - 1610) / 17)
    front = ease((-z - 91) / 46)
    v[:, 2] += island(p) * front * exposed * (22.5 + 5.6 * ease((-z - 128) / 24))
    reshape(p, v, 0.44)
