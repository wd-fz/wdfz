"""X08 dorsal, bent and gripping references registered to the articulated hand."""

import numpy as np
from scipy.interpolate import RBFInterpolator
from core import sample, smooth, cv2
from loop import loop_subdivide


def hand(actor):
    # Metacarpals and tips in the old hand's dorsal basis, millimetres.
    anchors = np.array(
        [
            [0, 0],
            [23, -33],
            [-32, -33],
            [25, -91],
            [1, -94],
            [-22, -90],
            [-36, -78],
            [65, -86],
            [32, -158],
            [-6, -169],
            [-37, -156],
            [-55, -123],
            [0, 59],
        ]
    )
    target = np.array(
        [
            [165, 565],
            [128, 524],
            [202, 521],
            [133, 449],
            [165, 445],
            [198, 451],
            [215, 471],
            [99, 429],
            [134, 347],
            [174, 337],
            [209, 357],
            [240, 406],
            [164, 636],
        ]
    )
    warp = RBFInterpolator(anchors, target, kernel="thin_plate_spline", smoothing=5)
    y, x = np.mgrid[-176:90:512j, 72:-65:256j]
    st = warp(np.stack([x, y], -1).reshape(-1, 2)).reshape(*x.shape, 2)
    u, v = np.moveaxis(st, -1, 0)
    dorsal = sample(actor.image, u, v)
    # Segregate negative space between the fingers before padding so
    # lateral faces never inherit the black background.
    from scipy.ndimage import distance_transform_edt

    indices = distance_transform_edt(dorsal.mean(2) < 50, return_distances=False, return_indices=True)
    dorsal = dorsal[tuple(indices)]
    side = sample(actor.image, 390 - 1.24 * y, 467 + x * 0.34)
    grip = sample(actor.image, 767 - y * 0.72, 454 + x * 0.36)
    underside = np.uint8(0.65 * side + 0.35 * grip)
    tex = np.hstack([dorsal, underside])
    clay = actor.mat("X08 Crazed knuckles", tex, detail=1)
    nail = actor.mat("X08 Tarnished nails", rgb="918179", rough=0.62)
    v, u = np.mgrid[0:1:256j, 0:1:256j]
    fabric = actor.mat("X08 Torn sleeve", sample(actor.image, 326 + 42 * u, 433 + 97 * v), detail=2)
    for j, part in enumerate(actor.parts):
        p = part["POSITION"].astype(float)
        tri = part["indices"].astype(int)
        skin = np.zeros((len(p), 21))
        np.add.at(skin, (np.arange(len(p))[:, None], part["JOINTS_0"]), part["WEIGHTS_0"])
        if j in (0, 1, 2):
            p, tri, (skin,) = loop_subdivide(p, tri, [skin])
        ids = np.argsort(-skin, axis=1, kind="stable")[:, :4]
        weights = np.take_along_axis(skin, ids, axis=1)
        weights /= np.maximum(weights.sum(1, keepdims=True), 1.0e-12)
        x, y, z = p.T
        # Move the skin towards the traced fingertip fan while leaving the
        # gameplay hinge centres and the sleeve attachment unchanged.
        uv = warp(p[:, [0, 2]] * 1000)
        mix = smooth(0.032, -0.06, z) * 0.44
        front = (y - 0.009) + 0.23 * z
        projected = (0.5 - x / 0.137 + 0.0036) * 0.5
        vt = np.clip((z + 0.176) / 0.266, 0.009, 0.993)
        texcoords = np.column_stack([np.clip(projected, 0.006, 0.494), vt])
        x += mix * ((165 - uv[:, 0]) * 0.00073 - x)
        z += mix * ((uv[:, 1] - 565) * 0.000734 - z)
        y += 0.0025 * np.exp(-(((z + 0.093) / 0.016) ** 2)) * smooth(-0.01, 0.025, y)
        if j == 2:
            edge = smooth(0.085, 0.04, z)
            z += edge * 0.004 * np.sin(280 * x + 180 * y)
            texcoords = np.stack(
                [0.5 + np.arctan2(x, y) / (np.pi * 2), np.clip((z - 0.03) / 0.12, 0.01, 0.99)], 1
            )
        if j == 0:
            palm = front[tri].mean(1) < -0.013
            actor.add(0, p, tri[palm], clay, texcoords + [0.5, 0], (ids, weights))
            tri = tri[~palm]
        actor.add(0, p, tri, nail if j == 1 else fabric if j == 2 else clay, texcoords, (ids, weights))
