"""Powder on the fingernails, dark cotton tape and a mud-stained rubber sole."""

import numpy as np
from echo import finish as canvas_shoe
from echo import step
from hollow import finish
from hollow.glaze import material
from pupils.shape import bell, ease
from pupils.tone import mottle
from wraith import ink, patina

from . import stance


def skin(data):
    x, y, z, nx, _ny, _nz, u, v, k, ao = data.T
    p = data.copy()
    h = y + 52.83
    h -= 8.7 * ease((h - 944.0) / 61.0)
    low = ease((950.0 - h) / 101.0)
    wrist = ease((h - 908.0) / 39.0)
    p[:, 0] = 226.0 + (x - 215.4 - low * 4.83) / (0.953 - 0.141 * wrist)
    p[:, 1] = h
    p[:, 2] = (z + 2.1 + low * 13.22 + 3.6 * wrist) / (1.0 - 0.12 * wrist)
    base = finish.rind(p) * [0.947, 0.895, 0.837]
    nail, lip = patina.cuticle(u, v)
    finger = ease(k + 1.0)
    outer = ease((nx + 0.41) / 0.87)
    fine, grain, patch = mottle(x, y, z)
    deposits = ease((grain + 0.39 * patch + 0.32 * fine - 0.72) / 1.24)
    # Broken white line of chalk at the nail, darker around its root.
    tip = bell(v + 0.006 * grain, 0.923, 0.026)
    half_moon = bell(v - 0.031 * bell(u, 0.5, 0.073), 0.771, 0.022)
    dry = 1.0 - 0.81 * ao
    tint = (
        np.array([90.0, 75.0, 70.0])
        + (
            4.1 * fine
            + 6.7 * patch
            + 3.85 * np.sin(91.0 * u + grain)
            + tip * (22.7 + 19.0 * deposits)
            + 17.0 * half_moon
            - 8.92 * bell(v, 0.808, 0.035)
        )[:, None]
    )
    base = ink.tint(base, tint * dry[:, None], nail * finger)
    base -= (finger * lip * (15.71 - 13.1 * deposits))[:, None]
    # Knuckles stay pale where the fingers bear on the top of the wall.
    back = outer * bell(y, 823.0, 33.0)
    pad = outer * bell(v, 0.43, 0.115) * finger
    pressure = (6.1 + 4.8 * grain) * (pad + back)
    chalk = (0.45 * back + pad + lip * finger) * deposits * 21.32
    wrinkle = bell(v + 0.009 * patch, 0.467, 0.018) * finger * outer
    base += ((pressure + chalk - 10.7 * wrinkle) * dry)[:, None]
    return np.maximum(2.0, base)


def trainers(data):
    x, y, z, _nx, _ny, _nz, ao, cord = data.T
    c, s = np.cos(stance.TURN), np.sin(stance.TURN)
    dx = x - stance.SPACING
    dz = z - 7.0
    h = (c * dz - s * dx) / stance.LENGTH
    w = (c * dx + s * dz) / (0.99 + 0.041 * bell(h, -124.0, 46.0))
    q = data.copy()
    old_c, old_s = np.cos(step.SPLAY), np.sin(step.SPLAY)
    q[:, 0] = step.SPACING + old_c * w * 0.899 - old_s * h * step.LENGTH
    q[:, 2] = 2.0 + old_c * h * step.LENGTH + old_s * w * 0.899
    q[:, 1] -= ease((y - 4.0) / 26.0) * (2.13 + 1.2 * bell(y, 23.0, 13.0))
    canvas = canvas_shoe.canvas(q)
    fine, grain, dirt = mottle(w, y, h)
    edge = step.sole(h + 6.0)[3] + 5.74
    upper = ease((y - edge - 0.57) / 2.12) * (1.0 - cord)
    flank = ease((abs(w) - 23.0) / 17.0) * upper
    d = h + 36.7 - 0.72 * (y - edge) + 0.37 * grain
    # Two diagonal strips stitched through the canvas of the quarter.
    a = abs(d)
    band = ease((a - 4.84) / 1.81) * ease((27.9 - a) / 1.51) * flank
    thread = bell(a, 7.15, 1.14) + bell(a, 24.84, 1.23)
    wear = grain * 4.7 + dirt * 6.18 + fine * 5.39
    tape = np.array([38.0, 39.0, 41.0]) + (wear + thread * (13.4 + 7.6 * np.cos(0.86 * y)))[:, None]
    canvas *= np.array([0.793, 0.824, 0.852])
    canvas = ink.tint(canvas, tape * (1.0 - 0.93 * ao[:, None]), band)
    # Raised cotton catches the light. Leave soot at its ends.
    braid = cord * (0.74 + 0.26 * np.cos(0.49 * w - 0.18 * h))
    canvas += (braid * (17.38 + 4.17 * grain) * (1.0 - ao))[:, None]
    split = bell(h + 0.36 * w, -119.0, 2.6)
    mark = bell(y, 6.72, 11.9) * ease((dirt + 0.71 * grain - 1.03) / 1.16)
    canvas -= ((1.0 - cord) * (mark * 18.5 + split * upper * 7.91))[:, None]
    return np.maximum(2.0, canvas)


def paint(a, fields, ao):
    finish.paired(
        a, fields, ao, [(2, 6, trainers, 0.023, 0.836), (3, 8, skin, 0.025, 0.736)], hand_index=3
    )
    material(a, 0)["baseColorFactor"] = [0.073, 0.068, 0.065, 1.0]
