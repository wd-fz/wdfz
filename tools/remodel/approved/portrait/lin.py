"""R01 facial sections measured in millimetres, in approved bind space."""

import numpy as np

from finish_mesh import bell, ease
from meshutil import adjacency

from .fringe import slope
from .landmarks import rim_distance


def target(V, T, P, paired):
    x, y, z = V.T
    a = np.abs(x)
    center = -1.8
    sign = np.sign(x)
    U = V.copy()
    # stage 1 fixed-curve outline
    rel = ease((y - 1460) / 52) * ease((1740 - y) / 75)
    # centre the mandible and calm the hard disparity where the cheek rolls into the jaw
    U[:, 0] += (
        5.45 * bell(y, 1516, 29) * bell(z, -43, 73) + 1.75 * bell(y, 1535, 63) * bell(z, -84, 73)
    ) * rel
    U[:, 0] -= (1.4 * bell(y, 1572, 42) * bell(z, -100, 28)) * rel
    U[:, 1] -= sign * 2.70 * bell(y, 1591, 55) * bell(z, -57, 38) * ease((a - 31) / 24)
    U[:, 2] -= sign * (3.3 * bell(z, -4, 66) + 0.65 * bell(z, 38, 79)) * rel
    # plane of sideburn & cheek pad
    U[:, 0] -= (
        sign
        * (
            4.9 * bell(y, 1574, 38) * bell(z, -58, 30)
            + 2.1 * bell(y, 1553, 20) * bell(z, -78, 47)
            + 1.3 * bell(y, 1611, 35) * bell(z, -55, 33)
        )
        * ease((a - 32) / 28)
    )
    # Bring crest over left eye level optically, leave the hair part and eyes asymmetric
    U[:, 0] += 5.6 * bell(y, 1651, 46) * bell(z, -97, 36) * bell(x, -73, 36)
    U[:, 0] -= 2.2 * bell(y, 1590, 35) * bell(z, -103, 19) * bell(x, 58, 22)
    U[:, 2] += 3.6 * bell(y, 1590, 39) * bell(z, -104, 27) * bell(x, 60, 22)
    # Pin helix to high lateral flare, rotate lobule below the crest
    px, py, pz = P.T
    px = np.abs(px)
    ear = (
        ease((px - 47) / 12)
        * ease((py - 1530) / 18)
        * ease((1619 - py) / 18)
        * ease((pz + 82) / 20)
        * ease((-pz - 14) / 18)
        * paired
    )
    Y = py - 1575
    Z = pz + 44
    targets = np.c_[
        sign
        * (71.7 + 0.97 * (px - 69) + 0.095 * Z + 0.044 * Y - 1.4 * bell(Y, 23, 8) + 1.0 * bell(Y, -21, 9))
        + center,
        1580.7 + 0.916 * Y + 0.095 * Z - 1.1 * bell(Y, -26, 6) * bell(px, 76, 6) + sign * 0.42,
        -24.7 + Z * 1.055 - 0.086 * Y + sign * 0.75,
    ]
    # Fold the top of the helix toward the temporal bone; round its outer upper quarter.
    targets[:, 0] -= sign * (2.8 * bell(px, 85, 7) * bell(Y, 24, 9) + 0.96 * bell(Y, 14, 24))
    targets[:, 1] += bell(Y, 23, 11) * (2.3 * bell(px, 77, 5.2) - 1.05 * bell(px, 86, 3.2))
    targets[:, 1] += bell(Y, -26, 9) * (1.95 * bell(px, 69, 5.8) - 0.6 * bell(px, 77, 6.0))
    targets[:, 0] -= sign * bell(Y, -28, 6) * bell(px, 76, 5.5) * 1.2
    U += ear[:, None] * (targets - U)
    # Radius on the rolled outer edge. No relaxation inside the concha.
    M = adjacency(T, len(V))
    outer = ease((px - 68) / 9.0) * ear * (0.17 + 0.83 * ease((abs(Y) - 12) / 10.0))
    for i in range(6):
        U += 0.47 * outer[:, None] * (M @ U / M.sum(1).A - U)
    # Align jaw and cheek centres with the orbit without mirroring either half.
    U[:, 0] += (
        1.74 * bell(y, 1545, 32) * ease((z + 117) / 34) + 1.5 * bell(y, 1520, 34) * bell(z, -107, 30)
    ) * ease((y - 1460) / 48)
    U[:, 0] += ear * (1.95 + 2.1 * bell(Y, -12, 15))
    U[:, 0] -= sign * ear * bell(Y, -18, 13) * bell(px, 77.0, 7.0) * 1.3
    U[:, 1] += 0.72 * bell(y, 1545, 31) * bell(z, -128, 22)
    U[:, 2] -= 0.93 * bell(y, 1568, 25) * bell(z, -97, 24) * bell(x, -48, 22)
    # Ease the lower lobe-to-jaw transition as seen at 15 and 30 degrees.
    U[:, 0] += -0.4 * sign * bell(y, 1537, 26) * bell(z, -69, 27)
    U += slope(V) * (1.0 - ear[:, None])
    # Return the lower neck to the sternum instead of an open cylindrical cut.
    throat = ease((1459.0 - y) / 40.0) * ease((-z - 39.0) / 22.0) * ease((52.0 - abs(x + 4.0)) / 28.0)
    U[:, 2] -= throat * 11.0
    U[:, 2] -= 1.3 * bell(y, 1460.0, 27.0) * bell(abs(x + 4.0), 22.0, 10.0) * ease((-z - 40.0) / 21.0)
    return U, ear


def ear_mask(P, paired, v, t):
    x, y, z = P.T
    k = np.where((abs(x) > 72) & (y >= 1545) & (y < 1603) & (z < -29) & (z > -64) & paired)[0]
    return ease((15.5 - rim_distance(v, t, k)) / 9.8)
