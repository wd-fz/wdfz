"""Depth refinements measured in the fixed profile camera at five-mm intervals.

Welded points, eyelids, rims and hair follow the same field. In particular
these offsets have no X or Y component in the frontal projection.
"""

from finish_mesh import bell, ease


def depth(role, x, y, z):
    scalp = ease((z + 1.0) / 52.0)
    front = ease((-z - 58.0) / 55.0)
    if role == "lin":
        # Keep the same crest and eyes. Only the rear collar was proud.
        return -8.35 * scalp * bell(y, 1503.0, 16.0)
    if role == "shen":
        nose = -2.35 * bell(y, 1561.0, 8.0) + 2.0 * bell(y, 1581.0, 8.0)
        chin = -7.2 * bell(y, 1498.0, 12.0) + 2.6 * bell(y, 1518.0, 8.0)
        fringe = (
            3.4 * bell(y, 1614.0, 11.0)
            - 2.5 * bell(y, 1631.0, 9.0)
            + 4.7 * bell(y, 1671.0, 23.0)
        )
        nape = 4.3 * bell(y, 1535.0, 19.0) - 11.3 * bell(y, 1481.0, 17.0)
        ridge = 5.45 * bell(y, 1686.0, 14.0) - 2.42 * bell(y, 1652.0, 16.0)
        bridge = ease((21.0 - abs(x + 5.3)) / 10.0)
        outside = ease((abs(x + 5.3) - 42.0) / 12.0)
        sockets = bell(y, 1593.0, 29.0) * (1.0 - bridge) * (1.0 - outside)
        return front * (bridge * nose + chin + fringe) * (1.0 - sockets) + scalp * (
            nape + ridge
        )
    if role == "qiao":
        chin = -7.9 * bell(y, 1503.0, 9.0)
        # A common tangent for both lips and the underside of the nose.
        nose = 0.099 * (y - 1551.0) * ease((21.0 - abs(y - 1551.0)) / 10.0)
        return front * (chin + nose) - 2.1 * scalp * bell(y, 1578.0, 17.0)
    if role == "xu":
        nose = 3.4 * bell(y, 1588.0, 15.0) - 1.1 * bell(y, 1629.0, 11.0)
        chin = 8.2 * bell(y, 1480.0, 19.0) - 1.52 * bell(y, 1518.0, 9.0)
        nape = 2.55 * scalp * ease((y - 1560.0) / 71.0)
        return front * (nose + chin) + nape + 4.7 * bell(y, 1662.0, 13.0)
    return 0.0
