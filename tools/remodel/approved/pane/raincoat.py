"""X07 navy sleeves and short yoke, light body and a damp edge to the hem."""

import numpy as np
from echo import cloth, finish
from hollow import finish as paint
from hollow.glaze import material
from pupils.shape import bell, ease
from wraith import ink


def upper(data, noise):
    x, y, z, _nx, _ny, _nz, _ao, depth, edge, k, u, v = data.T
    fine, mid, large = noise
    a = abs(x)
    side = np.sign(x)
    sleeve = k > 0.5
    front = ease((-z - 21.0) / 52.0)
    # The jacket has the opposite blocking from the torn class uniform.
    # Scalloped grey panel, pitched down at the underarm and centre zip.
    shoulder = (
        1296.5
        + 12.6 * bell(a, 71.0, 26.0)
        - 21.1 * bell(a, 21.0, 13.0)
        - 29.0 * ease((a - 95.0) / 38.0)
    )
    shoulder += 9.11 * ease((z + 20.0) / 66.0) + 1.96 * np.sin(0.067 * x) + 0.79 * mid
    join = y - shoulder
    blue = np.array([33.0, 39.0, 51.0])
    pale = np.array([130.0, 129.0, 126.0])
    base = ink.tint(pale, blue, ease((join + 1.4) / 2.7) * (~sleeve) + sleeve)
    edge_line = cloth.seam(join, x + 0.33 * z) * (~sleeve)
    # The second sleeve unrolls a quarter of a turn further round so
    # that both pale tapes and the entire opening are on a single chart.
    across = np.where(k < 1.5, (u - 1104.0) / 461.0, (u - 1576.0) / 461.0 + 0.25)
    track = ((across + 0.5) % 1.0 - 0.5) * 329.0 + 8.11 + 1.14 * side
    strip = z + 14.0 - 7.6 * ease((a - 92.0) / 54.0)
    turn = (
        sleeve
        * ease((63.0 - abs(track)) / 27.0)
        * ease((y - 1305.0) / 43.0)
        * ease((184.0 - a) / 37.0)
    )
    tape = np.where(sleeve, track + turn * (strip - track), strip)
    tape += 2.6 * np.sin(0.016 * y + side) + 0.16 * mid
    stripe, thread = cloth.stripes(tape)
    anchor = np.where(sleeve, 1.0, ease((a - 81.0) / 28.0) * ease((y - 1315.0) / 26.0)) * ease(
        (y - 913.0) / 16.0
    )
    base = ink.tint(base, np.array([159.0, 158.0, 153.0]), stripe * anchor)
    edge_line += anchor * (thread - 10.47 * bell(abs(tape), 17.0, 0.77))
    # Damp rib knit catches at the wrists and gathers under the zipper.
    seam = y - np.where(sleeve, 925.0 + side, 912.0 - 8.0 * ease((z - 8.0) / 84.0))
    rib = seam + 2.7 * np.sin(0.071 * x + 0.04 * z) + 0.39 * mid
    yarn = 3.86 * np.cos(1.87 * u + 0.17 * mid) + 2.17 * np.sin(0.91 * u - 0.28 * fine)
    base = ink.tint(base, blue + yarn[:, None], ease((2.38 - rib) / 4.47))
    edge_line += cloth.seam(rib, u) - 8.7 * bell(rib, 2.4, 5.14)
    welt = a - 105.0 - 0.229 * (y - 1043.0) + 1.4 * np.sin(y * 0.056)
    pocket = ease((y - 954.0) / 22.0) * ease((1130.0 - y) / 31.0) * front * (~sleeve)
    edge_line += pocket * (
        cloth.seam(welt + 6.6, y) + cloth.seam(welt - 5.0, y) - 43.0 * bell(welt, 1.5, 2.93)
    )
    placket = front * (~sleeve) * ease((1294.0 - y) / 29.0)
    edge_line += placket * (cloth.seam(a - 9.74, y) - 7.8 * bell(a, 5.55, 5.3))
    dry = edge * (43.0 + 8.37 * fine + 3.94 * mid)
    base += (edge_line + dry)[:, None]
    wet = bell(y, 950.0, 64.0) * ease((large + mid * 0.49 + 1.26) / 2.49)
    base *= 1.0 - 0.31 * wet[:, None]
    return ink.tint(base, [11.1, 8.7, 9.44], ease((depth - 0.37) / 0.51))


def lower(data, noise):
    x, y, z, *_ = data.T
    base = cloth.pants(data, noise) + [3.1, 6.3, 8.19]
    edge = ease((abs(x) - 106.0) / 31.0)
    side = np.sign(x)
    line = z + 6.31 + 3.17 * np.sin(0.018 * y + 0.61 * side) + 16.7 * ease((373.0 - y) / 217.0)
    stripe, thread = cloth.stripes(line)
    anchor = edge * ease((y - 95.0) / 12.0)
    return ink.tint(base, [111.0, 111.0, 108.0], anchor * stripe) + (thread * anchor)[:, None]


def pattern(d):
    return cloth.weather(d, upper, lower)


def bake(a, fields, labels, ao):
    paint.paired(
        a,
        fields,
        ao,
        [(2, 6, finish.canvas, 0.024, 0.85), (3, 8, finish.skin, 0.025, 0.74)],
        hand_index=3,
    )
    material(a, 1)["baseColorFactor"] = [0.238, 0.213, 0.196, 1.0]
    cloth.bake(a, labels, ao[0], 0, pattern)
