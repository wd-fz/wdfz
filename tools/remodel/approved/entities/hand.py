"""X08 dorsal, bent and gripping references registered to the articulated hand."""

import numpy as np
from scipy.interpolate import RBFInterpolator
from core import sample, smooth, grid, tubes, vertex_normals
from loop import loop_subdivide


def sleeve(actor):
    """A rolled inner cuff, the torn outer fold and individual loose ends."""
    def fixed(points, triangles, material, coords=None):
        joints = np.zeros((len(points), 4), int)
        weights = np.zeros((len(points), 4))
        weights[:, 0] = 1  # the original sleeve belongs to the wrist root
        actor.add(0, points, triangles, material, coords, (joints, weights))

    # The top and curl views show different sides of the same rolled edge.
    # Lay them around the circumference, with a seam on the underside.
    s, a = np.mgrid[0:1:256j, -np.pi:np.pi:256j]
    inner = sample(actor.image, 165 + 38 * np.sin(a), 601 + 24 * s)
    side = sample(actor.image, 373 - s * 47, 474 - 43 * np.cos(a))
    mix = smooth(-0.2, 0.91, np.cos(a)) * smooth(0.95, 0.73, s)
    col = side + (inner.astype(float) - side) * mix[..., None]
    col *= (0.79 + 0.23 * mix - 0.13 * smooth(.38, .82, s))[..., None]
    cloth = actor.mat("X08 Torn sleeve", np.uint8(col), detail=2)
    thread = actor.mat("X08 Frayed seam", rgb="514b42", rough=0.97)

    # Each ring is (distance along the arm, radius, position on the textile).
    rings = np.array([
        (67, 27, .19), (57, 27, .12), (52, 30, .04), (54, 35, .06),
        (59, 35, .11), (73, 36, .28), (80, 35, .34), (76, 39, .36),
        (81, 40, .41), (92, 40, .53), (112, 44, .68), (130, 47, .85),
        (149, 49, .99), (149, 43, .96),
    ])
    a = np.linspace(-np.pi, np.pi, 73)[None, :]
    z, r, t = rings.T[:, :, None]
    relief = 1.6 * np.sin(6 * a + .034 * z) + 0.7 * np.cos(15 * a - .02 * z)
    tear = np.sin(8 * a + .09*z) + .53 * np.cos(19 * a) + .32 * np.sin(31 * a)
    z = z + tear * (1.95 + 3 * np.exp(-((t - .36) / .046)**2))
    r = r + relief + .8 * np.sin(.19 * z + a * 3)
    x = 0.10 * z - r * np.sin(a)
    y = 0.09 * z + r * .91 * np.cos(a)
    p = np.stack([x, y, z], -1) * .001
    uv = np.stack(np.broadcast_arrays(.5 + .496 * a / np.pi, t), -1)
    fixed(p.reshape(-1, 3), grid(*z.shape), cloth, uv.reshape(-1, 2))

    rng = np.random.default_rng(7708)
    start = p[7, rng.integers(0, 72, 34)]
    end = start + rng.uniform([-.005, -.014, -.020], [.005, .004, -.002], start.shape)
    middle = (start + end) * .5 + rng.normal(0, .002, start.shape)
    path = np.stack([start, middle, end], 1)
    fixed(*tubes(path, [.00065, .00042, .00008], 4), thread)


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
    # Exclude the cuff from the skin projection, continuing the dorsal
    # wrist up to the actual rolled edge on the new sleeve.
    # Project the curved profile around the forearm through its actual
    # circumference. The skin UV is continuous at the radial and ulnar
    # edges where the dorsal and palmar halves of the atlas meet.
    phi = np.pi * ((72 - x) / 137 - .5)
    fade = smooth(-17, 9, y)[..., None]
    along = 405 + .91 * (52 - y)
    wrist = sample(actor.image, along, 465 - 19 * np.cos(phi))
    dorsal = dorsal * (1 - fade) + .85 * wrist * fade
    dorsal = np.uint8(np.clip(dorsal * 1.08, 0, 255))
    side = sample(actor.image, 390 - 1.24 * y, 467 + x * 0.34)
    grip = sample(actor.image, 767 - y * 0.72, 454 + x * 0.36)
    lower = sample(actor.image, along, 465 + 19 * np.cos(phi))
    underside = np.uint8((0.52 * side + 0.22 * grip) * (1 - fade) + .89 * lower * fade)
    tex = np.hstack([dorsal, underside])
    clay = actor.mat("X08 Crazed knuckles", tex, detail=1)
    nail = actor.mat("X08 Tarnished nails", rgb="7e6b63", rough=0.72)
    for j, part in enumerate(actor.parts):
        if j == 2:
            sleeve(actor)
            continue
        p = part["POSITION"].astype(float)
        tri = part["indices"].astype(int)
        skin = np.zeros((len(p), 21))
        np.add.at(skin, (np.arange(len(p))[:, None], part["JOINTS_0"]), part["WEIGHTS_0"])
        if j in (0, 1):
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
        # Tendons fan out from the wrist to the four metacarpals.
        # The nail beds and knuckles share this warp through finger flexion.
        bend = smooth(.018,-.049,z)*smooth(-.119,-.087,z)
        above = smooth(-.002,.014,y+.23*z)
        fan = sum(np.exp(-((x-(.004+f*smooth(.018,-.095,z)))/.0042)**2)
                  for f in [-.034,-.017,.001,.024])
        y += .00125*bend*above*fan
        y -= .00074*above*np.exp(-((z+.115)/.0022)**2)
        # Restore the mass of the wrist without moving the digit hinges.
        fullness = smooth(-.064, -.021, z) * smooth(.050, .014, z)
        x *= 1 + .21 * fullness
        y *= 1 + .29 * fullness
        z -= np.maximum(0, z - .074) * .28
        forearm = smooth(-.021, .006, z)
        dx, dy = x - .09*z, y - .068*z
        theta = np.arctan2(-dx, np.maximum(.0001, abs(dy)))
        roll = .25 + .49 * theta / np.pi
        texcoords[:, 0] += forearm * (roll - texcoords[:, 0])
        if j == 0:
            front = (front + .013) * (1 - forearm) + dy * forearm
            palm = front[tri].mean(1) < 0
            # The forearm and lateral metacarpals have their own projection
            # from the bent profile. A dorsal UV here collapses to a stripe.
            region = smooth(-.107, -.067, z) * smooth(.013, .028, abs(x))
            region *= smooth(.012, -.004, y + .23 * z)
            profile = .25 + .235 * np.clip((y + .23*z - .001) / .023, -1, 1)
            other = texcoords.copy()
            other[:, 0] += region * (1 - forearm) * (profile - projected)
            normals = vertex_normals(p, tri)
            actor.add(0, p, tri[palm], clay, other + [0.5, 0], (ids, weights), normals)
            actor.add(0, p, tri[~palm], clay, texcoords, (ids, weights), normals)
        else:
            actor.add(0, p, tri, nail if j == 1 else clay, texcoords, (ids, weights))
