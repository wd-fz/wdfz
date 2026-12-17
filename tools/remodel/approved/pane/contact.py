"""Check the imported X07 hand throughout the six-key press."""

import numpy as np
from clearance import Rig


def check(parts, press):
    # Sample the five pads and thenar eminence, identified from the
    # open hand in its rest position. Godot may reorder the vertices.
    q = np.array([Rig.skin(parts[3], m) * 1000.0 for m in press])
    x, y, z = q[0].T
    plane = 270.0
    areas = [
        (y < 806.0, -105.0),
        (y < 749.0, -86.0),
        (y < 749.0, -53.0),
        (y < 749.0, -17.0),
        (y < 749.0, 15.0),
        (abs(y - 816.0) < 11.0, -46.0),
    ]
    gaps = np.array(
        [plane + q[-1, (x > 0) & mask & (abs(z - center) < 9.0), 2].min() for mask, center in areas]
    )
    if q[:, :, 2].min() < -plane or gaps.max() > 1.0 or q[-1, :, 2].min() > -plane + 1.0:
        raise ValueError(f"palm at glass {gaps}")
    print(f"X07: {len(press)} poses, fingertip and palm gaps (mm) {gaps.round(3)}")
