"""Fit the existing leg panels without touching the ankle seams or rig."""

import numpy as np

from finish_mesh import bell, deform, ease


def taper(actor):
    role = actor.role
    part = actor.parts[2]
    expected = {"lin": "R01", "shen": "R02", "qiao": "R03"}[role]
    if part["material"] != expected + "_casualsuit":
        raise ValueError("unexpected uniform")

    def curve(p):
        x, y, z = (p * 1e3).T
        s = np.sign(x)
        r = abs(x)
        left = ease((-x + 18) / 35.0)
        outer = ease((r - 51) / 88)
        leg = ease((y - 263) / 81) * ease((759 - y) / 70)
        knee = bell(y, 418.0, 147)
        high = bell(y, 686.0, 63)
        if role == "shen":
            lo = -left * (6.3 * knee + 3.1 * bell(y, 550, 127))
            upper = -s * high * (4.4 + outer * 4.0)
            hem = (1.0 - left) * (-0.9 - 2.5 * outer)
            dx = lo * (1 - outer) + upper + hem
            dx += left * outer * 2.8 * bell(y, 311, 46.0)
            dx -= s * high * (3.6 + 3.0 * outer)
            dx -= outer * bell(y, 449, 71) * 2.6
            dx += left * bell(y, 581, 60) * (-1.7)
            # Pin the lower seam of the rolled cuff. Pull in one panel
            # above it where the leg flares sharply away from the shin.
            leg = ease((y - 251.0) / 77.0) * ease((772.0 - y) / 82.0)
            hem_shift = (
                left * (outer * 15.8 - 10.5) * bell(y, 222, 55) * ease((y - 163) / 66)
            )
        elif role == "lin":
            dx = -3.2 * (1 - outer) * knee - outer * (1.0 - left) * 4.2
            dx -= s * high * (1.5 + outer * 5.3)
        else:
            dx = -3.7 * knee * left - 1.0 * outer
            dx -= 2.7 * (1.0 - left) * bell(y, 565, 93)
            # The two near seams converge at the crotch, then run
            # parallel past the knee. Bias both creases towards the left.
            dx -= s * high * (2.4 + outer * 1.5)
            dx -= (
                (1.0 - outer)
                * left
                * (4.2 * bell(y, 362.0, 85.0) + 2.7 * bell(y, 502.0, 97.0))
            )
            dx -= outer * left * (2.4 + 3.6 * high)
            dx -= (1.0 - left) * outer * (1.6 * bell(y, 567.0, 79.0) + 1.2 * high)
            dx -= s * high * (2.6 - 2.6 * outer)
        out = p.copy()
        out[:, 0] += dx * leg * 0.001
        if role == "shen":
            out[:, 0] += hem_shift * 0.001
            out[:, 2] -= (
                (9.8 + 6.4 * bell(y, 498.0, 149.0) + 4.9 * ease((z + 32) / 99))
                * leg
                * 0.001
            )
        elif role == "qiao":
            rise = (8.6 * bell(y, 676.0, 81.0) + 1.9) * ease((-z + 23.0) / 148.0)
            out[:, 2] += (rise - 2.1 * ease(z / 70)) * leg * 0.001
        return out

    deform(part, curve)
