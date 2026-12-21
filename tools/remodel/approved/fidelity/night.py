"""Millimetre-space edits to X01–06 on the authored skeletons."""

import numpy as np
from atelier.core import band, reshape
from atelier.figures import FORM
from finish_mesh import bell, ease


def inspector(x, y, z):
    # The lower edge of the wrapping stays clear of the rolling lapels.
    # Move frays, enamel, corneas, scalp and the many strands together.
    crest = ease((y - 128.0) / 87.0)
    dx = -0.026 * x - 2.2 + crest * (4.1 * bell(x, 18.0, 29.0))
    # Shorten the locks beneath the occiput at full forward tilt.
    dy = 12.8 - 0.058 * y + 0.087 * z
    dz = 18.5 - 0.015 * z + 0.009 * y - 6.0 * crest * ease((z - 36.0) / 82.0)
    # Pull the lower face up under the bandage, and round off
    # the wet clump above the right temple.
    dx += 0.038 * y - 5.4
    dy += 4.1 - 0.032 * z - 0.033 * y
    dz += 0.032 * x
    return dx, dy, dz


def overcoat(x, y, z):
    # The arm bulges at the elbow, with a slight asymmetry of the sleeves.
    # Keep the hand and the cuff in the same local coordinate field.
    outside = ease((abs(x) - 120.0) / 84.0)
    arm = band(y, 814.0, 1484.0, 115.0) * outside
    collar = band(y, 1365.0, 1635.0, 191.0)
    front = ease((-z - 35.0) / 109.0)
    side = np.sign(x)
    dx = arm * (-5.2 - 2.25 * side)
    dx += collar * outside * (-4.33 - 9.1 * side)
    dy = collar * outside * 10.5 + arm * (3.4 + 22.0 * ease((999.0 - y) / 192.0))
    dz = collar * (7.1 + front * 23.5) + 13.2 * arm
    roll = (
        ease((y - 1310.0) / 275.0)
        * ease((abs(x) - 42.0) / 51.0)
        * ease((222.0 - abs(x)) / 119.0)
    )
    dy += roll * (23.7 - 9.8 * side)
    dz -= roll * 7.1
    # Extra fullness at hip level. Pull the wet hem back towards
    # the shins without losing the triangular opening between boots.
    hem = band(y, 352.0, 923.0, 180.0)
    dx += hem * outside * side * 15.6 * bell(y, 766.0, 93.0)
    dx += outside * side * band(y, 135.0, 269.0, 88.0) * 7.9
    dz += 9.6 * bell(y, 185.0, 47.0)
    dx -= hem * outside * 3.05
    dz -= hem * (0.069 * z + 1.9)
    # The soles remain horizontal and preserve the step height.
    sole = ease((222.0 - y) / 102.0) * ease((y - 18.0) / 97.0)
    dz += sole * (12.7 + 0.061 * z)
    dx -= sole * (3.9 + 3.5 * side)
    dx += 7.4 * side * ease((162.0 - y) / 46.0) * ease((abs(x) - 113.0) / 67.0)
    return dx, dy, dz


def hunch(x, y, z, degree, hinge):
    # Pivot just above the throat. A rotation keeps the profile full
    # even when the chin is tucked below the fringe.
    a = np.radians(degree)
    cp = np.cos(a) - 1.0
    sn = np.sin(a)
    return cp * (y - hinge) + sn * z, cp * z - sn * (y - hinge)


def garage(x, y, z):
    dy, dz = hunch(x, y, z, 6.8, -28.0)
    dx = -0.017 * x - 2.0 + 0.003 * y
    dy += 7.1 + 0.003 * y
    dz += 6.3 + 0.041 * y + 0.001 * z
    # Turn the bony cheek and the chipped teeth as a unit.
    dx += 0.097 * z - 0.005 * x
    dz -= 0.097 * x + 0.005 * z
    dy -= 0.166 * z
    dz += 0.166 * (y - 17.0)
    skull = ease((y + 94.0) / 93.0)
    dx += skull * (0.127 * (y - 132.0) + 0.003 * x + 2.5)
    dy += skull * (-0.145 * x - 0.157 * z - 0.049 * y + 7.3)
    dz += skull * (0.096 * (y - 106.0) - 0.021 * z + 3.3)
    return dx, dy, dz


def raincoat(x, y, z):
    side = np.sign(x)
    out = ease((abs(x) - 119.0) / 94.0)
    chest = band(y, 1190.0, 1620.0, 210.0)
    elbow = band(y, 868.0, 1532.0, 133.0)
    cuff = bell(y, 1021.0, 71.0)
    hem = band(y, 577.0, 876.0, 116.0)
    crease = ease((y - 975.0) / 233.0) * out
    dx = elbow * out * (-6.3 - 4.7 * side)
    dx -= crease * chest * side * 6.25
    dx += 4.9 * hem * side * ease((abs(x) - 114.0) / 59.0)
    dy = band(y, 1127.0, 1531.0, 231.0) * out * 14.8 + hem * 10.2
    dy += out * (8.4 + 9.1 * cuff) * band(y, 852.0, 1174.0, 83.0)
    dz = chest * ease((-z - 36.0) / 83.0) * 24.6
    dz += (7.5 - 0.061 * z) * hem
    pants = band(y, 96.0, 552.0, 84.0)
    dz += pants * (16.7 + 14.2 * bell(y, 308.0, 133.0))
    dx += pants * (6.9 - 8.4 * side) * ease((y - 105.0) / 61.0)
    foot = ease((168.0 - y) / 63.0)
    dx += foot * np.sign(x) * (0.11 * (abs(x) - 131.0) + 4.0)
    dz += foot * (0.081 * z + 7.9) * ease((y - 12.0) / 31.0)
    lift = bell(abs(x), 121.0, 55.0) * ease((y - 1261.0) / 284.0)
    dy += lift * (15.6 + 5.1 * side)
    dy -= ease((y - 1464.0) / 90.0) * ease((z + 24.0) / 60.0) * 8.1
    dy += lift * ease((x - 84.0) / 43.0) * 9.6
    return dx, dy, dz


def dark_hall(x, y, z):
    dy, dz = hunch(x, y, z, 4.1, -106.0)
    dx = -1.5 - 0.03 * x + 0.022 * y
    dy += 26.0 - 0.086 * y - 0.068 * z
    dz += 7.1 - 0.024 * z + 0.066 * y
    return dx, dy, dz


def sweater(x, y, z):
    side = np.sign(x)
    arm = band(y, 739.0, 1547.0, 126.0) * ease((abs(x) - 101.0) / 98.0)
    elbow = band(y, 848.0, 1474.0, 114.0)
    chest = band(y, 1104.0, 1541.0, 175.0)
    opening = ease((142.0 - abs(x)) / 61.0)
    front = ease((-z + 6.0) / 104.0)
    dx = arm * (-5.1 - 9.1 * side)
    dx += elbow * opening * front * (-7.8)
    dy = arm * (17.0 + 10.3 * bell(y, 924.0, 98.0))
    dy += opening * band(y, 867.0, 1462.0, 113.0) * 16.2
    dy -= ease((y - 1419.0) / 86.0) * ease((z + 52.0) / 71.0) * 20.6
    dz = front * (21.5 * chest + 8.1 * elbow)
    dz -= 4.2 * ease((z - 52.0) / 61.0) * elbow
    shin = band(y, 121.0, 723.0, 138.0)
    dx -= shin * (6.1 + ease((abs(x) - 93.0) / 49.0) * side * 4.2)
    dz += shin * (11.8 - 0.069 * z)
    foot = ease((172.0 - y) / 69.0)
    dx += foot * (-3.4 + side * (abs(x) - 96.0) * 0.039)
    dz += foot * ease((y - 20.0) / 25.0) * (0.073 * z - 4.7)
    # The layered armhole compresses when the left hand swings forward.
    # Keep the stitching on both pieces in its original bind space.
    radius = np.sqrt(
        ((x + 189.0) / 29.0) ** 2
        + ((y - 1424.0) / 30.0) ** 2
        + ((z + 35.0) / 27.0) ** 2
    )
    free = ease((radius - 0.87) / 2.48)
    return dx * free, dy * free, dz * free


def examiner(x, y, z):
    # With the spectacles slipped down the nose the upper edges
    # frame the cheek rather than the eyelids. Turn the lenses, the
    # bent bridge, the corneas and teeth in one local frame.
    dx = -1.45 + 0.107 * z - 0.012 * x
    dy = 3.2 + 0.016 * x - 0.013 * z
    dz = 13.5 - 0.107 * x + 0.014 * y - 0.011 * z
    still = ease((22.0 - y) / 57.0) * ease((z + 121.0) / 60.0)
    dx *= 1.0 - still
    dz *= 1.0 - still
    return dx, dy, dz


def tweed(x, y, z):
    side = np.sign(x)
    sleeve = ease((abs(x) - 123.0) / 78.0)
    chest = band(y, 1001.0, 1541.0, 179.0)
    shoulder = band(y, 1300.0, 1567.0, 139.0)
    forearm = band(y, 729.0, 1344.0, 138.0) * sleeve
    hand = band(y, 659.0, 974.0, 92.0) * sleeve
    dx = forearm * (-1.95 - 6.3 * side)
    dx += shoulder * sleeve * (4.4 * side - 3.9)
    dx -= 2.3 * ease((-z + 55.0) / 96.0) * band(y, 268.0, 1371.0, 217.0)
    dy = 14.6 * forearm + 9.8 * hand
    dy += shoulder * (12.0 + 9.8 * sleeve)
    dy += 10.4 * bell(y, 1471.0, 61.0) * ease((abs(x) - 53.0) / 68.0)
    dy += bell(y, 1465.0, 60.0) * bell(abs(x), 120.0, 30.0) * 21.3
    dz = chest * (9.4 + 8.1 * ease((-z + 42.0) / 124.0)) + 7.0 * forearm + 5.1 * hand
    # A broad transition to the shoulder keeps the underside of the
    # raised collar facing out on the older, closely fitted pattern too.
    socket = ease((y - 1390.0) / 80.0) * ease((143.0 - abs(x)) / 74.0)
    dy *= 1.0 - socket
    dz *= 1.0 - socket
    hem = bell(y, 912.0, 92.0)
    dy += 6.0 * hem
    dz += hem * 7.3
    # Carry the bent knee and trouser hem together. Ease out at
    # the shoe seam so the original sole height is retained.
    leg = band(y, 38.0, 954.0, 201.0)
    dx += leg * (2.3 - 1.9 * side)
    dz += leg * (15.3 + 11.2 * bell(y, 361.0, 170.0))
    heel = ease((192.0 - y) / 74.0)
    dz += heel * ease((y - 9.0) / 65.0) * 8.7
    dx += heel * (side * (abs(x) - 119.0) * 0.093 + 0.5)
    gap = np.sqrt(
        ((x + 205.0) / 23.0) ** 2 + ((y - 1411.0) / 41.0) ** 2 + ((z + 7.0) / 65.0) ** 2
    )
    free = ease((gap - 0.90) / 2.65)
    return dx * free, dy * free, dz * free


def echo_head(x, y, z, seated=False):
    # Preserve the pivot and band of the independently draped ponytail.
    from scipy.spatial.transform import Rotation

    throat = np.maximum(ease((y + 59.0) / 54.0), ease((-z - 58.0) / 37.0))
    hinge = np.array(
        [0.0, 105.75313, 71.39129] if seated else [0.0, 97.85235, 81.88625]
    )
    turn = Rotation.from_euler("YX", [0.014, 0.094] if seated else [0.094, 0.078])
    q = np.column_stack((x, y, z)) - hinge
    return ((turn.apply(q) - q) * throat[:, None]).T


def echo_uniform(x, y, z):
    side = np.clip(x / 91.0, -1.0, 1.0)
    outside = ease((abs(x) - 97.0) / 74.0)
    shoulder = band(y, 1241.0, 1469.0, 134.0) * ease((abs(x) - 62.0) / 57.0)
    front = ease((-z + 22.0) / 111.0)
    sleeve = band(y, 716.0, 1340.0, 102.0) * outside
    cuff = bell(y, 888.0, 99.0) * outside
    hand = band(y, 645.0, 959.0, 112.0) * outside
    dx = -5.4 * sleeve - 7.7 * side * sleeve
    dx -= cuff * (5.8 * side + 1.6)
    dx -= 3.8 * side * hand
    dx -= 6.4 * front * band(y, 216.0, 1354.0, 235.0)
    dy = shoulder * (21.3 + 4.6 * side)
    dy += sleeve * (14.9 + 6.6 * bell(y, 901.0, 95.0)) + 8.3 * hand
    dz = front * (4.8 * sleeve + 2.8 * shoulder)
    shin = band(y, 108.0, 831.0, 152.0)
    dx -= shin * (5.0 + 4.6 * side)
    shoe = ease((239.0 - y) / 111.0)
    dx += shoe * (-3.5 + side * 0.092 * (abs(x) - 129.0))
    dz -= shin * (0.04 * z + 5.1)
    axilla = 1.0 - band(y, 1098.0, 1368.0, 117.0)
    # Hold the back of the armhole in bind space during the upward
    # stretch. The cuff and shoulder front can still follow the gesture.
    gap = np.sqrt(
        ((x - 175.0) / 35.0) ** 2
        + ((y - 1340.0) / 36.0) ** 2
        + ((z - 37.0) / 40.0) ** 2
    )
    axilla *= ease((gap - 0.8) / 2.08)
    return dx * axilla, dy * axilla, dz * axilla


def echo_desk(x, y, z):
    # Keep the four chair and desk contact zones intact.
    side = np.sign(x)
    shoulder = ease((y - 816.0) / 146.0) * ease((abs(x) - 57.0) / 104.0)
    yoke = ease((y - 810.0) / 164.0) * ease((z + 301.0) / 132.0)
    dx = -7.3 * side * shoulder
    dy = 14.8 * shoulder + 13.0 * yoke
    dz = 13.1 * yoke + 3.8 * shoulder
    return dx, dy, dz


def watcher(x, y, z):
    # Lean past the coping without carrying the neck out of the collar.
    mass = np.maximum(
        ease((y - 12.0) / 57.0), ease((12.0 - z) / 71.0) * ease((y + 86.0) / 58.0)
    )
    dx = mass * (-6.8 + 0.065 * z + 0.007 * x)
    dy = mass * (7.2 - 0.115 * z + 0.017 * x)
    dz = mass * (-12.5 - 0.065 * x + 0.087 * y)
    return dx, dy, dz


def tracktop(x, y, z):
    # Both palms and shoes are constrained by the masonry. Anchor
    # their complete contact patches, including any weighted seam.
    side = np.clip(x / 109.0, -1.0, 1.0)
    outer = ease((abs(x) - 66.0) / 93.0)
    chest = band(y, 1078.0, 1510.0, 144.0)
    shoulder = band(y, 1281.0, 1628.0, 153.0) * outer
    elbow = band(y, 1001.0, 1379.0, 138.0) * outer
    dx = elbow * (-4.2 - 8.8 * side) + shoulder * (3.6 * side - 2.3)
    dy = shoulder * (11.8 + 5.5 * side) + elbow * 5.1
    dz = chest * (5.6 + 4.2 * ease((-z + 77.0) / 102.0))
    knee = band(y, 201.0, 736.0, 133.0)
    dx += knee * outer * side * (5.2 * bell(y, 756.0, 76.0) - 1.7)
    dz += knee * (9.5 - 0.024 * z)
    dz -= knee * 18.3
    dy += 12.0 * bell(y, 1458.0, 75.0) * bell(abs(x), 126.0, 47.0)
    return dx, dy, dz


HEAD = {
    "perimeter": watcher,
    "person": echo_head,
    "sit": lambda x, y, z: echo_head(x, y, z, True),
    "teacher": examiner,
    "patroller": inspector,
    "roam": garage,
    "corridor": dark_hall,
}
BODY = {
    "perimeter": tracktop,
    "person": echo_uniform,
    "sit": echo_desk,
    "teacher": tweed,
    "patroller": overcoat,
    "roam": raincoat,
    "corridor": sweater,
}


def sculpt(a, weight=1.0, body=1.0):
    for i, p in enumerate(a.parts):
        if a.role in ("person", "sit") and i == 10:
            continue
        head = i >= FORM[a.role][0]
        xyz = p["POSITION"].astype(float) * 1000.0
        edit = (HEAD if head else BODY)[a.role]
        step = weight if head else body
        if not step:
            continue
        displacement = np.column_stack(edit(*xyz.T))
        reshape(p, xyz + displacement * step, 0.35)
