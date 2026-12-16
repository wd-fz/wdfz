"""X04. Hollow temples and a close-set frown, folded lids and nasal wings."""

import numpy as np
from hollow.expression import ears
from pupils.shape import bell, ease, gentle, repair


def line(x):
    a = abs(x)
    return 45.13 + 0.113 * (a - 32.0) + 0.24 * np.sign(x) - 0.58 * bell(a, 22.0, 5.11)


def brow(x):
    a = abs(x)
    return 55.05 + 0.239 * (a - 16.0) - 0.0191 * (a - 32.0) ** 2 + 0.66 * np.sign(x)


def orbits(q, v, t):
    x, y, z = v.T
    a = abs(x)
    side = np.sign(x)
    front = ease((-z - 39.0) / 27.0)
    # Recess the supraorbital ridge. The inner brows pull together
    # above the bridge, with two ridges running obliquely into it.
    arch = bell(y, 62.0, 15.9) * front
    low = bell(y, brow(x), 7.49) * front
    q[:, 2] += arch * (10.76 - 2.57 * bell(a, 14.0, 11.0) - 2.91 * bell(a, 58.0, 14.0))
    q[:, 2] -= low * (1.58 + 1.13 * bell(a, 23.0, 9.29))
    q[:, 1] += low * ease((62.0 - a) / 23.0) * (3.76 * ease((a - 12.0) / 28.0) - 1.74)
    inner = bell(y, 62.0, 15.0) * front
    line0 = a - 0.255 * (y - 62.0)
    q[:, 2] += inner * (
        1.82 * bell(line0, 1.0, 4.21)
        - 1.81 * bell(line0, 7.3, 4.36)
        + 1.27 * bell(line0, 12.6, 3.91)
    )
    q[:, 0] -= side * inner * 1.03 * bell(a, 16.0, 8.32)
    # The orbital fissure rises at both outer corners. Open the
    # centre above the iris without flattening the tarsal plate.
    d = a - 32.0
    h = y - 45.9 - 0.127 * d
    arc = ease((29.0 - abs(d)) / 15.0) * ease((24.0 - abs(h)) / 15.0) * ease((-z - 39.0) / 21.0)
    q[:, 0] += side * arc * 0.177 * d
    q[:, 1] += arc * (0.615 * h * bell(h, 0.0, 6.48) + 0.021 * d - 0.71 + 0.22 * side)
    ly = q[:, 1] - line(q[:, 0])
    pad = bell(a, 33.0, 8.8)
    upper = bell(ly, 3.4, 3.65)
    lower = bell(ly, -4.0, 3.67)
    q[:, 1] += arc * (
        upper * (0.12 + 1.94 * pad - 0.34 * side) - lower * (1.76 * pad - 1.61 - 0.25 * side)
    )
    q[:, 2] += arc * (0.51 * upper - 1.43 * lower - 1.19 * bell(ly, -9.0, 3.7))
    # A pouch under the lower eyelid and a second, shorter crease.
    bag = bell(q[:, 1], 32.34 + 0.124 * d, 5.22) * bell(d, 2.3, 16.2) * front
    q[:, 2] -= bag * 1.97
    q[:, 2] += front * bell(y, 28.6 + 0.18 * d, 3.4) * bell(d, 1.0, 14.6) * 1.16
    gentle(t, q, 0.47 * ease((y - 51.0) / 9.6) * front * ease((87.0 - y) / 14.0), 4, 0.53, 0.24)


def nose(q, v):
    x, y, z = v.T
    a = abs(x)
    front = ease((-z - 49.0) / 32.0) * ease((31.0 - a) / 12.0)
    bridge = bell(y, 31.0, 16.0) * bell(a, 0.0, 9.9)
    q[:, 2] -= front * (3.92 * bridge + 3.64 * bell(y, 43.0, 9.41) * bell(a, 1.0, 12.0))
    # Pull the tip over the septum and lift the alae. On one side
    # the lip draws up, shortening the cheek crease.
    wing = bell(y, 2.1, 6.64) * bell(a, 14.42, 6.8)
    tip = bell(y, 8.44, 9.1) * bell(a, 0.0, 12.5)
    q[:, 0] += front * np.sign(x) * wing * 2.55
    q[:, 1] += front * (wing * (1.19 - 0.088 * x) - 2.65 * tip)
    q[:, 2] += front * (2.96 * tip - wing * 2.46)
    q[:, 2] += front * 1.71 * bell(y, 1.02, 3.19) * bell(a, 8.41, 3.8)
    q[:, 2] -= front * 1.28 * bell(y, 19.0, 14.0) * bell(a, 9.34, 5.87)
    q[:, 1] -= 0.91 * front * bell(y, 24.0, 12.0) * bell(a, 7.4, 9.66)


def cheeks(q, v, t, n):
    x, y, z = v.T
    a = abs(x)
    side = np.sign(x)
    front = ease((-z - 23.0) / 33.0)
    blend = (
        ease((a - 25.0) / 31.0)
        * ease((30.0 - y) / 54.0)
        * ease((y + 87.0) / 23.0)
        * ease((31.0 - z) / 63.0)
    )
    # Flatten the outer jowl; lift the plane between the zygoma
    # and the crease at the more exposed corner of the mouth.
    q[:, 0] -= side * (4.64 * blend + 2.74 * bell(y, -9.6, 21.0) * bell(a, 71.0, 16.0) * front)
    q[:, 2] += blend * (2.76 + 0.015 * x)
    q[:, 2] -= bell(y, 16.1 - 0.057 * x, 16.7) * bell(a, 49.5, 22.6) * front * 3.17
    fold = a - 22.87 + 0.443 * (y + 8.0) - 0.0067 * (y + 11.0) ** 2
    fold_height = front * bell(y, -14.0, 19.85)
    q[:, 2] += fold_height * (2.28 * bell(fold, 1.17, 3.19) - 1.43 * bell(fold, 8.4, 6.18))
    q[:, 1] -= fold_height * bell(fold, -1.38, 5.64) * 1.17
    # Bring the oral plane and chin behind the tip of the nose.
    pull = bell(y, -33.4, 25.63) * ease((45.0 - a) / 23.0) * ease((-z - 29.0) / 31.0)
    q[:, 2] += pull * (5.97 + 1.39 * ease((-y - 31.0) / 13.0))
    q[:, 2] += front * 3.21 * bell(y, -59.0, 27.8) * bell(a, 2.0, 32.0)
    q[:, 2] += front * 1.21 * bell(y, -52.0, 5.5) * bell(a, 3.0, 19.0)
    chin = bell(y, -67.3, 16.63) * ease((45.0 - a) / 31.0) * front
    q[:, 2] -= 2.39 * chin
    q[:, 1] -= 3.6 * chin
    q[:, 0] += side * chin * 2.18 * bell(a, 17.0, 8.0)
    lower = front * ease((9.0 - y) / 18.0) * ease((y + 91.0) / 16.0)
    smooth = ease((a - 29.0) / 16.0) * lower + bell(a, 59.0, 14.8) * front * ease((56.0 - y) / 23.0)
    gentle(t, q, 0.31 * smooth + 0.26 * chin + 0.21 * blend, 5)
    # Preserve the lip rings as they curl over the enamel.
    base = (np.arange(len(q)) < n) * lower * ease((a - 26.0) / 21.0)
    gentle(t, q, 0.47 * base, 3)


def refine(v, t, n):
    q = ears(v, t)
    x, y, z = v.T
    side = np.sign(x)
    a = abs(x)
    front = ease((-z - 32.0) / 37.0)
    # Leave room for the metal temple tips above the helix.
    ear = (
        ease((a - 64.0) / 15.0)
        * ease((z + 29.0) / 27.0)
        * ease((53.0 - z) / 21.0)
        * bell(y, 36.0, 44.0)
    )
    q[:, 1] += ear * (0.16 * (y - 31.0) - 0.51 * side)
    q[:, 0] -= side * ear * (0.55 + 2.39 * bell(y, 52.0, 9.1))
    q[:, 2] -= ear * (1.31 + 0.86 * bell(y, 3.0, 11.5))
    q[:, 2] += front * (7.61 * bell(y, 89.0, 17.0) - 5.35 * bell(y, 112.0, 16.4))
    q[:, 0] -= side * bell(y, 56.0, 28.0) * ease((a - 37.0) / 37.0) * front * 2.34
    gentle(t, q, 0.46 * ease((y - 75.0) / 27.0), 5)
    orbits(q, v, t)
    nose(q, v)
    cheeks(q, v, t, n)
    planes(q, t)
    fullness(q, t)
    contour(q, t)
    sculpt(q, t)
    return repair(v, t, q, 0.28)


def planes(q, t):
    x, y, z = q.T.copy()
    a = abs(x)
    side = np.sign(x)
    front = ease((-z - 35.0) / 38.0)
    # Make the nasal dome continuous in profile; the underside
    # breaks sharply at the nostril, behind the rounded tip.
    pad = bell(y, 5.42, 9.0) * front * bell(a, 6.0, 9.36)
    q[:, 2] -= pad * (1.26 + 1.63 * bell(y, 6.5, 4.41))
    q[:, 0] += side * pad * (1.38 * bell(a, 6.0, 4.0) + 0.41 * bell(a, 12.4, 6.7))
    q[:, 1] -= 1.13 * pad
    bridge = front * bell(a, 1.0, 12.7)
    q[:, 2] += bridge * (2.74 * bell(y, 15.68, 4.92) + 1.64 * bell(y, 29.0, 11.6))
    q[:, 2] -= front * bell(a, 11.0, 5.7) * bell(y, 6.8, 9.4) * 1.58
    gentle(t, q, 0.67 * front * bell(a, 1.0, 19.3) * bell(y, 8.12, 16.7), 4, 0.62, 0.14)
    # Let the orbital rim and shallow crease above it turn gradually
    # towards the temples. Keep a short central furrow above the nose.
    under = front * bell(y, 53.0, 4.91) * bell(a, 25.0, 17.0)
    q[:, 2] += under * 2.41
    q[:, 2] -= front * bell(y, 71.0, 18.0) * bell(a, 17.0, 18.0) * 0.68
    q[:, 2] -= front * bell(y, 30.0 - 0.28 * (a - 47.0), 13.6) * bell(a, 57.0, 12.43) * 1.73
    # Both cheeks have volume around the clenched back teeth. The
    # broad side plane turns under the ears behind their crease.
    jaw = bell(y, -27.0, 23.6) * bell(a, 57.0, 13.6) * ease((-z - 11.0) / 29.0)
    q[:, 2] -= 3.81 * jaw
    q[:, 0] += side * 1.26 * jaw
    q[:, 2] -= front * bell(y, -47.6, 16.0) * bell(a, 29.3, 18.0) * 3.72
    q[:, 2] -= front * bell(y, -56.6, 17.0) * bell(a, 16.0, 11.0) * 1.88
    edge = front * ease((0.0 - y) / 19.0) * ease((y + 77.0) / 19.0) * ease((a - 28.0) / 20.0)
    gentle(t, q, 0.49 * edge, 3)


def fullness(q, t):
    x, y, z = q.T.copy()
    a = abs(x)
    front = ease((-z - 33.0) / 24.0)
    side = np.sign(x)
    # Round off the masseter as it blends into the mandibular angle.
    area = bell(a, 49.0, 20.0) * bell(y, -33.0, 24.0) * ease((-z - 19.0) / 34.0)
    q[:, 0] += side * 3.41 * area
    q[:, 2] -= area * 4.49
    edge = bell(a, 44.0, 17.2) * bell(y, -38.7, 17.0) * front
    q[:, 1] -= 3.07 * edge
    q[:, 0] += side * bell(a, 32.0, 16.4) * bell(y, -59.0, 12.61) * front * 1.96
    q[:, 2] -= front * bell(y, -28.0, 27.0) * bell(a, 31.0, 12.0) * 3.54
    q[:, 2] += front * bell(y, 3.0, 15.41) * bell(a, 38.0, 15.4) * 1.52
    gentle(t, q, 0.46 * area + 0.16 * edge, 4)
    # Rounded alar rim and two rising grooves at the sides of the
    # columella. Give the wing on the drawn cheek a higher outside edge.
    pad = bell(y, 2.06, 7.21) * front
    lobe = bell(a, 13.6, 4.72) * pad
    q[:, 2] -= lobe * 3.86
    q[:, 1] -= lobe * (1.95 + 0.66 * side)
    q[:, 0] += side * lobe * 1.73
    tip = pad * bell(a, 1.0, 7.86)
    q[:, 1] -= 2.06 * tip
    q[:, 2] += tip * 1.34
    q[:, 2] -= bell(y, 6.3, 6.82) * bell(a, 6.0, 6.67) * front * 1.84
    q[:, 0] += side * 0.62 * pad * bell(a, 7.0, 5.74)
    q[:, 2] += front * 1.93 * bell(y, 1.37, 3.28) * bell(a, 10.32, 2.55)
    q[:, 2] -= front * 1.54 * bell(y, -1.0, 5.7) * bell(a, 3.0, 3.25)
    gentle(t, q, 0.41 * lobe + 0.25 * tip, 4)
    # Slight fullness around the upper lip and at both commissures.
    q[:, 2] -= front * 1.74 * bell(y, -13.0, 7.51) * bell(a, 11.0, 10.0)
    q[:, 2] -= front * 1.14 * bell(y, -35.6, 12.0) * bell(a, 25.0, 5.63)


def eyes(v, t, balls, f):
    from faculty.face import globe
    from pupils.eyes import fit_dome

    out = balls.copy()
    for side in [-1.0, 1.0]:
        m = balls[:, 0] * side > 0.0
        tris = (np.cumsum(m) - 1)[f[m[f].all(1)]]
        axes = globe(balls[m], tris)
        x = 31.86 * side
        c = np.array([x, line(x), -73.81])
        # Broaden each globe towards the canthi in the local socket.
        # Keep the dome clear of the underside of the lower eyelid.
        k = np.array([1.42, 1.0, 1.0])
        out[m] = fit_dome((v - c) / k, t, np.zeros(3), axes, tris, 13.74) * k + c
    return out


def contour(q, t):
    x, y, z = q.T.copy()
    a = abs(x)
    side = np.sign(x)
    front = ease((-z - 26.0) / 28.0)
    # Oblique views expose a second turn between the malar eminence
    # and the arch. Keep that turn behind the lateral canthus.
    arch = ease((a - 34.0) / 24.0) * bell(y, 21.6, 20.69) * front
    q[:, 0] -= side * arch * (1.95 + 1.6 * bell(a, 59.0, 10.0))
    q[:, 2] += arch * (3.74 + 2.26 * bell(a, 62.0, 10.0))
    q[:, 2] -= front * bell(y, -1.0, 15.7) * bell(a, 50.0, 14.8) * 2.71
    gentle(
        t,
        q,
        0.68 * arch * ease((44.0 - y) / 17.0)
        + 0.38 * front * bell(y, -3.2, 16.6) * bell(a, 51.0, 16.5),
        4,
    )
    # Keep the lateral alae further back than the bulb at a three-quarter view.
    pad = front * bell(y, 3.4, 8.2)
    q[:, 2] += pad * bell(a, 14.0, 6.36) * 4.84
    q[:, 2] -= pad * bell(a, 2.0, 7.2) * 0.96
    q[:, 1] += pad * bell(a, 13.95, 4.8) * 1.41
    gentle(t, q, 0.7 * pad * bell(a, 9.1, 10.76), 4)


def lids(q, f, n, ring):
    """Soften the razor-thin highlight at the join with the wet mucosa."""
    from pupils.shape import normal, unit

    x, y, z = q.T
    h = y - line(x)
    d = abs(x) - 32.0
    weight = bell(h, -3.8, 3.2) * ease((19.0 - abs(d)) / 6.0) * ease((-z - 48.0) / 19.0)
    weight *= ease((0.87 - n[:, 2]) / 0.87)
    # The lip rolls over the front teeth. A second specular streak
    # on its inner rim would read as a detached row of enamel.
    from .snarl import seam

    weight += bell(ring, 10.0, 2.8) * ease((seam(x) - y) / 3.3) * 0.91
    # Keep the normal of the hidden side of the eyelid. There is a
    # full return, with several tight, nearly edge-on triangles here.
    outward = normal(q, f)
    for _ in range(15):
        result = n.copy()
        result[:, 2] -= weight * 2.21
        result = unit(result)
        dot = np.sum(outward * unit(result[f].mean(1)), axis=1)
        if dot.min() > 0.146:
            return result
        weight[np.unique(f[dot <= 0.146])] *= 0.747
    raise ValueError("folded eyelid")


def sculpt(q, t):
    x, y, z = q.T.copy()
    a = abs(x)
    side = np.sign(x)
    front = ease((-z - 45.0) / 34.0)
    tip = front * bell(a, 2.0, 8.0) * bell(y, 1.0, 7.93)
    wing = front * bell(a, 13.9, 5.17) * bell(y, 1.73, 5.0)
    q[:, 2] -= tip * 3.88 + wing * 2.66
    q[:, 0] += side * (2.13 * tip + 0.93 * wing)
    q[:, 1] -= tip * 1.98 + wing * 0.74
    q[:, 2] += bell(y, 1.14, 7.72) * bell(a, 10.31, 2.55) * front * 1.81
    gentle(t, q, 0.34 * tip + 0.47 * wing, 3)
    # Heavier inner brow and a raised, taut centre to each lid.
    arch = front * bell(a, 17.0, 12.0) * bell(y, 58.9, 6.1)
    q[:, 2] -= arch * 2.1
    q[:, 1] -= arch * 0.97
    h = y - line(x)
    q[:, 1] -= bell(a, 32.0, 11.0) * bell(h, -4.3, 3.0) * ease((-z - 47.0) / 25.0) * 1.66
    jaw = front * bell(y, -64.0, 12.0) * bell(a, 29.0, 14.0)
    q[:, 0] -= side * jaw * 2.33
    q[:, 1] += jaw * 0.31
    q[:, 1] += front * bell(y, -74.0, 16.94) * bell(a, 6.0, 31.1) * 4.16
    q[:, 2] -= front * bell(y, -61.0, 12.0) * bell(a, 7.0, 20.0) * 1.74
    x, y, z = q.T.copy()
    rim = bell(x, 0.0, 8.51) * ease((-z - 100.0) / 15.0) * bell(y, -5.0, 6.81)
    q[:, 1] -= rim * (3.71 * bell(z, -118.5, 5.43) + 1.29 * bell(z, -112.0, 4.27))
    q[:, 2] += rim * 1.61 * bell(z, -123.0, 4.48)
    q[:, 2] -= bell(x, 1.0, 11.68) * bell(y, 9.2, 7.41) * front * 2.53
    # Lift each ala and let its curved underside turn under the lower dome.
    arc = bell(y, 0.35, 6.6) * front * bell(abs(x), 14.3, 4.9)
    q[:, 1] -= arc * 1.1
    q[:, 2] -= arc * 1.37
    gentle(t, q, 0.49 * rim + 0.42 * arc, 4)


def turn(v):
    """Clear the inside of the collar during the full turn at the board."""
    from wraith.throat import neck

    q = neck(v)
    x, y, z = q.T.copy()
    y += 38.0
    z -= 10.0
    lower = ease((-y - 8.0) / 46.0) * ease((z + 77.0) / 14.0)
    q[:, 0] *= 1.0 - lower * 0.154
    q[:, 2] += lower * (4.0 - 0.154 * (z - 16.0))
    q[:, 2] += 12.0 * ease((-y - 31.0) / 25.0) * ease((z + 92.0) / 34.0) * ease((-z - 22.0) / 33.0)
    # Restore the neck volume above the V. Measure from the teacher's
    # pivot under the skull and keep the jaw and earlobes unchanged.
    x, y, z = q.T.copy()
    gate = ease((-y - 71.0) / 34.0) * ease((z + 51.0) / 26.0)
    q[:, 0] += x * gate * 0.087
    q[:, 2] -= 10.6 * gate * ease((58.0 - z) / 41.0)
    return q
