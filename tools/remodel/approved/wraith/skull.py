"""Fit a tense frown over an open ocular socket. Dimensions in millimetres."""

import numpy as np
from pupils.shape import bell, ease, gentle, repair


def waterline(x):
    a = abs(x)
    return (
        43.45
        + 0.077 * (a - 32.0)
        + 0.31 * np.sign(x)
        + 1.12 * bell(a, 20.0, 5.0)
        - 1.68 * bell(a, 33.0, 6.78)
        + 0.94 * bell(a, 46.0, 4.26)
    )


def pose(v, t):
    x, y, z = v.T
    sign = np.sign(x)
    a = np.abs(x)
    q = v.copy()
    front = ease((-z - 24.0) / 38.0)
    # Deep set eyelids. Lift the outside and compress the inner brow.
    d = a - 32.0
    h = y - 46.1 - 0.128 * d
    eye = bell(d, 0.0, 16.0) * ease((21.0 - np.abs(h)) / 14.0) * ease((-z - 39.0) / 21.0)
    q[:, 0] += sign * 0.144 * d * eye
    q[:, 1] += eye * (0.438 * h * bell(h, 0.0, 6.3) + 0.079 * d + 0.41 * sign)
    q[:, 2] -= eye * (0.58 * bell(h, -5.0, 3.1) + 0.39 * bell(h, 4.2, 2.9))
    arch = 57.0 + 0.38 * (a - 15.0) - 0.008 * (a - 34.0) ** 2
    brow = bell(y, arch, 10.0) * ease((57.0 - a) / 21.0) * front
    q[:, 1] += brow * (-3.6 + 7.7 * ease((a - 16.0) / 28.0))
    q[:, 2] -= brow * (1.6 + 2.6 * bell(a, 19.0, 12.0))
    glabella = bell(y, 65.0, 24.0) * ease((-z - 87.0) / 11.0)
    q[:, 2] += glabella * (2.4 * bell(a, 0.0, 4.3) - 1.47 * bell(a, 8.0 + 0.20 * (y - 62.0), 4.5))
    # Give the lower lid a shallow, asymmetric arc.
    shift = waterline(x) - (43.45 + 0.077 * d + 0.31 * sign)
    k = bell(q[:, 1], 43.45 + 0.077 * d + 0.31 * sign, 4.92) * ease((-z - 45.0) / 17.0)
    q[:, 1] += k * shift
    q[:, 2] -= 0.56 * k
    q[:, 1] += 0.48 * bell(q[:, 1], 48.8, 3.2) * bell(a, 34.0, 9.7) * front
    # Both cheekbones are high. Hollow the masseters without pulling
    # the zygoma or ear tips down into the lower jaw.
    shape = bell(y, 17.0 - 0.12 * x, 21.0) * bell(a, 52.0, 25.0) * front
    q[:, 2] -= 2.1 * shape
    narrow = (
        ease((25.0 - y) / 65.0)
        * ease((y + 97.0) / 39.0)
        * ease((a - 21.0) / 39.0)
        * ease((29.0 - z) / 47.0)
    )
    q[:, 0] -= sign * (5.44 * narrow + 2.39 * bell(a, 69.0, 18.0) * bell(y, -5.0, 17.0) * front)
    q[:, 2] += narrow * (3.6 + 0.027 * x)
    # Round off the helix, recover a soft lobe and place the ear higher.
    basal = (
        ease((a - 59.0) / 19.0)
        * ease((z + 45.0) / 19.0)
        * ease((48.0 - z) / 18.0)
        * ease((y + 23.0) / 15.0)
        * ease((86.0 - y) / 21.0)
    )
    q[:, 1] += (6.5 + 0.23 * sign) * basal
    q[:, 2] -= 2.34 * basal
    q[:, 0] -= (
        sign * basal * (1.1 + 5.3 * ease((a - 77.0) / 17.0) + 0.087 * np.maximum(0.0, y - 40.0))
    )
    helix = basal * ease((a - 79.0) / 8.0)
    q[:, 2] -= helix * (1.66 * bell(y, 44.0, 12.0) - 0.8 * bell(y, 11.0, 7.0))
    q[:, 1] -= 1.33 * helix * bell(y, 50.0, 6.0)
    gentle(t, q, 0.41 * helix * ease((y - 36.0) / 8.0) + 0.61 * helix * ease((14.0 - y) / 11.0), 4)
    # Round the frontal boss and prevent a dent where the scalp begins.
    gentle(t, q, 0.4 * ease((y - 91.0) / 31.0), 3)
    # Bring the lips behind the nose, follow the recess at the
    # corners, blend the lower vermilion gently into the chin.
    u, w, r = q.T.copy()
    width = np.abs(u)
    front = ease((-r - 66.0) / 27.0)
    h = w + 31.6 + 0.13 * u
    lips = (
        bell(h, 0.0, 21.0) * (4.15 + 2.5 * ease((-h - 1.0) / 8.0)) + 0.84 * bell(h, -9.0, 4.0)
    ) * front
    q[:, 2] += lips * ease((30.0 - width) / 16.0)
    q[:, 2] -= 1.86 * bell(h, -19.0, 7.0) * bell(width, 0.0, 18.0) * front
    q[:, 2] += front * (
        3.92 * bell(width, 18.0, 14.0) * bell(w, 63.0, 10.0)
        + 2.08 * bell(width, 1.0, 29.0) * bell(w, 70.0, 16.0)
    )
    q[:, 2] -= 1.50 * bell(w, 89.0, 13.0) * bell(width, 8.0, 29.0) * front
    q[:, 2] -= 1.12 * bell(w, 12.0, 14.0) * bell(width, 1.0, 13.0) * front
    q[:, 0] -= np.sign(u) * 2.33 * bell(w, -43.0, 25.0) * ease((width - 33.0) / 17.0) * front
    jaw = ease((width - 24.0) / 14.0) * ease((12.0 - w) / 19.0) * ease((w + 91.0) / 22.0)
    cheek = ease((width - 46.0) / 17.0) * ease((65.0 - w) / 27.0) * ease((-r - 32.0) / 18.0)
    lipfold = bell(h, -19.0, 4.0) * ease((32.0 - width) / 10.0) * front
    gentle(t, q, 0.29 * jaw + 0.26 * cheek + 0.39 * lipfold, 4)
    gentle(
        t,
        q,
        0.44 * ease((w - 55.0) / 12.0) * ease((-r - 48.0) / 19.0),
        4,
        strength=0.41,
        restore=0.26,
    )
    return repair(v, t, sagittal(q), 0.31)


def lenses(v, t, eyes, f):
    from faculty.face import globe
    from pupils.eyes import fit_dome

    out = eyes.copy()
    for side in [-1.0, 1.0]:
        m = eyes[:, 0] * side > 0
        faces = (np.cumsum(m) - 1)[f[m[f].all(1)]]
        u = globe(eyes[m], faces)
        c = np.array([31.65 * side, 46.2 + 0.34 * side, -72.04])
        out[m] = fit_dome(v, t, c, u, faces, 13.5)
    return out


def sagittal(p):
    x, y, z = p.T
    a = abs(x)
    # A continuous bridge, broad crown and receding lower face. The
    # dental sockets have to move by the same field as the lip rim.
    q = p.copy()
    front = ease((-z - 35.0) / 35.0) * ease((75.0 - a) / 33.0)
    crown = bell(y, 113.0, 17.0) * ease((-z - 38.0) / 29.0) * ease((83.0 - a) / 33.0)
    q[:, 2] -= 10.6 * crown
    q[:, 2] += front * (
        3.65 * bell(y, 61.0, 12.0) * ease((-z - 71.0) / 30.0)
        - 4.13 * bell(y, 39.0, 9.0) * bell(x, 0.0, 12.0)
    )
    q[:, 2] += front * (
        6.27 * bell(y, 8.0, 17.0) * bell(a, 0.0, 19.0)
        + 9.25 * ease((10.0 - y) / 31.0)
        + 4.08 * ease((-41.0 - y) / 31.0)
    )
    # Shallow Y at the antihelix, recessed concha and folded tragus.
    ear = ease((a - 63.0) / 17.0) * ease((z + 18.0) / 10.0) * ease((22.0 - z) / 10.0)
    fold = bell(z, 6.1 - 0.29 * (y - 40.0), 2.6) * bell(y, 44.0, 9.0)
    groove = bell(z, 12.5 - 0.038 * (y - 40.0) ** 2, 2.28) * bell(y, 42.0, 13.0)
    concha = bell(y, 31.0, 6.8) * bell(z, 1.2, 6.4)
    tragus = bell(y, 29.0, 4.3) * bell(z, -9.3, 3.25)
    helix = bell(y, 49.0, 9.0) * bell(z, 0.0, 15.4)
    q[:, 0] += (
        np.sign(x)
        * ear
        * (1.67 * fold - 1.53 * groove - 1.22 * concha + 1.25 * tragus + 0.54 * helix)
    )
    q[:, 2] -= ear * 1.05 * bell(y, 21.0, 8.0) * bell(z, -4.0, 9.0)
    return q
