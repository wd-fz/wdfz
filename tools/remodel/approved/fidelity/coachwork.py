"""Campus saloon. Dimensions in mm. +X is the front, ±Z the doors.

Keep the registration of the fixed optics and the original wheelbase. Build
each return from the same contour as the adjoining panel, including the
hidden sill. Isolated strokes on the old wing had been hanging in midair.
"""

import numpy as np
from finish_mesh import bell, ease, unit

from fidelity import wheels
from fidelity.equipment import surfaces
from fidelity.sheet import Envelope, Sheet

SIDES = (-1, 1)


def separate(p, mask):
    # Drop the rest of a part if a few of its vertices enter the box.
    ids = p["indices"]
    while True:
        partial = mask[ids]
        outside = ids[~partial.all(1) & partial.any(1)]
        if not len(outside):
            return mask
        mask[outside] = False


def paintwork(p):
    x, y, z = p["POSITION"].astype(float).T * 1000
    main = separate(p, y < 955)
    assert np.count_nonzero(main) > 1900
    # Pull the inner wall behind the tyre, leaving the arch at its original
    # height. The old diagonal ran from the floorpan through the upper tyre.
    body = np.unique(
        np.round(
            np.stack((x, (abs(z) / 0.65)), 1)[
                main & (abs(y - 300) < 0.05) & (abs(z) > 290)
            ],
            2,
        ),
        axis=0,
    )
    width = np.interp(x, *body.T)
    ratio = abs(z) / width
    axle = np.where(x > 0, 1240, -1200)
    arch = ease((376 - abs(x - axle)) / 33) * ease((704 - y) / 26) * main
    move = arch * np.interp(ratio, [0.65, 0.899, 0.94, 0.977], [0.0, 1.0, 0.53, 0])
    p["POSITION"][:, 2] -= np.sign(z) * move * (0.9 * width - 637) * 0.001
    p["COLOR_0"][:, :3] *= (1 - 0.94 * arch * ease((0.983 - ratio) / 0.023))[:, None]
    # A shallow fold by the left rear arch, and the return of the lower
    # door pressing. Don't disturb the front reflector pocket.
    side = ease((abs(z) - 720) / 117)
    dent = bell(x, -1064, 76) * bell(y - 0.24 * (x + 1064), 753, 31) * (z > 0)
    sill = ease((872 - abs(x)) / 140) * bell(y, 476, 60)
    h = side * (dent * 12.4 + sill * 5.8) * main
    p["POSITION"][:, 2] -= np.sign(z) * h * 0.001
    tint = 1.0 - 0.15 * side * (1 - ease((y - 300) / 251)) - 0.42 * dent * side
    tint *= 1 - 0.06 * bell(y, 740, 20) * side
    p["COLOR_0"][:, :3] *= tint[:, None]
    # Transfer the local differential to both split normals and tangents.
    grad = np.stack(
        [
            side
            * dent
            * (
                -24.8 * (x + 1064) / 76**2
                + 5.952 * (y - 0.24 * (x + 1064) - 753) / 31**2
            ),
            side
            * (
                -24.8 * dent * (y - 0.24 * (x + 1064) - 753) / 31**2
                - 11.6 * sill * (y - 476) / 60**2
            ),
        ],
        1,
    )
    n = p["NORMAL"]
    n[:, :2] += grad * np.abs(n[:, 2:])
    n /= np.linalg.norm(n, axis=1)[:, None]
    t = p["TANGENT"][:, :3]
    t -= n * (n * t).sum(1)[:, None]
    t /= np.linalg.norm(t, axis=1)[:, None]
    return main


def cabin(metal, glass, trim, chrome, low):
    # Roof rails and screen gaskets share their edges. The original section
    # emerged above the bonnet leaving a line of daylight under the screen.
    roof = np.array(
        [
            [-886, 1206, 733],
            [-663, 1341, 678],
            [-479, 1394, 649],
            [-252, 1403, 644],
            [140, 1396, 651],
            [336, 1363, 673],
        ],
        float,
    )
    corners = np.array([[-1212, 901, 852], [928, 919, 854]], float)
    stations = np.linspace(-1, 1, 7 if low else 13)
    crown = 1 - stations**2

    def row(x, y, z, r=49, offset=0):
        return np.stack((x + crown * offset, y + r * crown, z * stations), 1)

    metal.grid([row(*q) for q in roof], 0.97, [0, 1, 0])
    for i, end in enumerate(SIDES):
        lo = row(*corners[i], 33, 39 * end)
        hi = row(*roof[0 if i == 0 else -1])
        # Cover the cowl and the foremost edge of the deck.
        foot = lo.copy()
        foot[:, 1] -= 81
        foot[:, 0] -= 10 * end
        metal.grid([foot, lo], 0.66, [end, 0, 0])
        # K04 uses one index accessor for both meshes. Share connectivity,
        # matching the low roof and deck with straight intermediate spans.
        curve = crown
        if low:

            def refine(r):
                return np.stack(
                    [np.interp(np.arange(13) * 0.5, np.arange(7), v) for v in r.T], 1
                )

            hi, lo = refine(hi), refine(lo)
            curve = np.interp(np.arange(13) * 0.5, np.arange(7), crown)
        spans = np.array([0, 0.38, 0.91, 1])
        skin = lo[None] + (hi - lo)[None] * spans[:, None, None]
        mid = 1 - (spans * 2 - 1) ** 2
        skin[:, :, 0] += end * mid[:, None] * 11 * curve
        edge = np.array([0.38, 0.92, 0.5, 0.14])
        glass.grid(
            skin, edge[:, None, None] * np.array([0.62, 0.81, 0.86]), [end, 0, 0]
        )
        line = lo.copy()
        line[:, 0] += end * 1.6
        trim.grid([line - [0, 12, 0], line], 0.081, [end, 0, 0])
        if not low and end == 1:
            for s in SIDES:
                center = np.array([end * 968, 952, 342 * s])
                # A pair of blades just above the rubber seal.

                shape = (
                    np.array([[-2, -3, -238], [-8, 7, -39], [-36, 19, 204]]) * [1, 1, s]
                    + center
                )
                trim.grid([shape, shape + [6, 9, 0]], 0.048, [1, 0, 0])
    for s in SIDES:
        face = [0, 0, s]
        outer = np.vstack([corners[0], roof, corners[1]])
        inner = np.array(
            [
                [-1079, 944, 855],
                [-843, 1199, 754],
                [-638, 1313, 700],
                [-467, 1355, 681],
                [-253, 1363, 679],
                [133, 1356, 682],
                [311, 1329, 697],
                [815, 956, 853],
            ],
            float,
        )
        sill = np.linspace(corners[0], corners[1], len(inner))
        sill[:, 2] += np.sin(np.linspace(0, np.pi, len(sill))) * 19
        lower = np.linspace(inner[0], inner[-1], len(inner))
        lower[:, 2] += np.sin(np.linspace(0, np.pi, len(inner))) * 14
        # A closed reveal around each edge. Shorten the two end cells to
        # leave a single shared corner instead of two degenerate glass faces.
        foot = sill.copy()
        foot[:, 1] -= 81
        foot[0, 0] += 10
        foot[-1, 0] -= 10
        belt = np.array([corners[0], sill[3], sill[5], corners[1]])
        scale = [1, 1, s]
        metal.grid([foot[[0, 3, 5, 7]] * scale, belt * scale], 0.83, face)
        edge = np.vstack([outer, sill[[5, 3, 0]]])
        inside = np.vstack([inner, lower[[5, 3, 0]]])
        metal.grid([edge * scale, inside * scale], 0.84, face)
        glass_lower = lower.copy()
        glass_lower[0] = lower[0] + [6, -7, 0]
        glass_lower[-1] = lower[-1] + [-6, -7, 0]
        tone = np.array([0.39, 0.78, 0.93, 0.71, 0.19, 0.73, 0.83, 0.43])
        glass.grid(
            [glass_lower * scale, inner * scale],
            tone[None, :, None] * [0.56, 0.72, 0.78],
            face,
        )
        trim.grid(
            [lower * scale + [0, -10, s * 2], lower * scale + [0, 1.5, s * 2]],
            0.086,
            face,
        )
        chrome.grid(
            [lower * scale + [0, -18, s * 7], lower * scale + [0, -12, s * 6]],
            0.48,
            face,
        )
        # B-pillar and triangular mirror sail.
        for l, r in [(-291, -214)]:
            trim.grid(
                [
                    [[l, 945, 871 * s], [r, 945, 871 * s]],
                    [[l, 1364, 685 * s], [r, 1364, 685 * s]],
                ],
                0.036,
                face,
            )
        trim.grid(
            [
                [[642, 949, 866 * s], [838, 949, 856 * s]],
                [[681, 1057, 817 * s], [713, 1057, 819 * s]],
            ],
            0.052,
            face,
        )
        mirror(metal, trim, chrome, s, low)


def mirror(metal, trim, chrome, s, low):
    # The lens faces back along -X. Keep the existing occupied width.
    scale = np.array([1, 1, s])
    base = np.array(
        [
            [
                [682, 965, 819],
                [745, 973, 820],
                [731, 1003, 812],
                [686, 1004, 812],
                [682, 965, 819],
            ],
            [
                [589, 1001, 894],
                [665, 998, 897],
                [655, 1034, 890],
                [594, 1042, 897],
                [589, 1001, 894],
            ],
        ]
    )
    trim.grid(base.transpose(1, 0, 2) * scale, 0.15, loop=True, reverse=s > 0)
    # Positive X cap, inboard joint and bright rear insert all use this lip.
    ring = np.array(
        [
            [-39, -57],
            [-38, 49],
            [-23, 70],
            [24, 66],
            [43, 40],
            [43, -44],
            [29, -67],
            [-24, -69],
            [-39, -57],
        ],
        float,
    )
    if low:
        ring = ring[[0, 1, 2, 3, 5, 7, 8]]

    def shell(x, frac):
        y, z = ring.T * frac
        return np.stack([x - 0.18 * z, 1033 + y, 919 + z], 1) * scale

    # A short, tapered pod, with a nearly flat silver insert.
    rows = [shell(554, 1), shell(634, 0.86), shell(655, 0.035)]
    if not low:
        rows.insert(1, shell(605, 1))
    metal.grid(np.stack(rows, axis=1), 0.98, loop=True, reverse=s > 0)
    trim.grid(np.stack([rows[0], shell(548, 0.86)], 1), 0.087, loop=True, reverse=s < 0)
    r = shell(548, 0.86)
    chrome.grid(
        [[r[0], r[1]], [r[5], r[2]], [r[4], r[3]]]
        if low
        else [[r[0], r[1]], [r[7], r[2]], [r[6], r[3]], [r[5], r[4]]],
        0.84,
        [-1, 0, 0],
    )


def trim_sides(panel, trim, chrome, low, paint):
    assembled = {
        "POSITION": np.concatenate([b["POSITION"] for b in paint.blocks]),
        "indices": np.concatenate([b["indices"] for b in paint.blocks]),
    }
    points = panel["POSITION"].astype(float) * 1000
    top = Envelope(panel, 1)
    x, y, z = points.T
    stations = np.unique(np.round(x[(abs(y - 296) < 0.1) & (abs(z) < 0.1)], 1))
    for s in SIDES:
        outer = Envelope(assembled, 2, s)
        toward = [0, 0, s]

        def conform(points, offset=2.0, outer=outer, s=s):
            q = np.asarray(points)
            return np.concatenate(
                (q, (outer(q) + s * np.asarray(offset))[..., None]), axis=-1
            )

        for w in (-1200, 1240):
            u = stations[abs(stations - w) < 353.01]
            # Both ends turn underneath. The intermediate X sections are
            # different on the two LODs: never use a circular tube at fixed Z.
            arc = 319 + np.sqrt(np.maximum(0, 353**2 - (u - w) ** 2))
            arc[[0, -1]] = 304
            narrow = np.c_[u, arc + 17]
            broad = np.c_[u, arc + 32]
            dark = conform(narrow, 1.25)
            band = conform(broad, 1.25)
            if low:
                trim.grid([dark, band], np.array([0.13, 0.36])[:, None, None], toward)
            else:
                lip = conform(narrow + [0, 5], 4.05)
                trim.grid(
                    [dark, lip, band],
                    np.array([0.11, 0.32, 0.45])[:, None, None],
                    toward,
                )
            # The return under the arch is already stamped into N01.
        for path in (
            [
                (-1077, 940),
                (-1076, 903),
                (-1065, 878),
                (-1058, 855),
                (-1050, 823),
                (-1046, 816),
                (-1033, 793),
                (-1020, 765),
                (-976, 686),
                (-921, 618),
                (-871, 539),
                (-843, 476),
                (-821, 413),
                (-782, 380),
                (-743, 368),
            ],
            [
                (-253, 941),
                (-253, 912),
                (-254, 889),
                (-255, 873),
                (-257, 853),
                (-257.5, 845),
                (-259, 812),
                (-260, 790),
                (-262, 682),
                (-267, 572),
                (-270, 470),
                (-268, 404),
                (-262, 368),
            ],
            [
                (801, 946),
                (797, 916),
                (789, 888),
                (783, 871),
                (778, 843),
                (777, 837),
                (770, 798),
                (755, 750),
                (739, 645),
                (725, 539),
                (716, 460),
                (704, 406),
                (673, 377),
                (632, 368),
            ],
        ):
            p = np.array(path, float)
            along = np.gradient(p, axis=0)
            across = along[:, [1, 0]] * [-1, 1] / np.linalg.norm(along, axis=1)[:, None]
            q = np.stack([p - across * 3.9, p + across * 3.9], axis=1)
            trim.grid(conform(q, 3.65), 0.081, toward)
        u = np.linspace(-743, 632, 12)
        trim.grid(conform([np.c_[u, u * 0 + d] for d in (362, 370)]), 0.086, toward)
        u = np.linspace(-836, 874, 15)
        trim.grid(conform([np.c_[u, u * 0 + d] for d in (322, 341)]), 0.13, toward)
        for mid in (-763, 5):
            # An elliptical well and a pull returning to the door at both ends.
            u = mid + np.array([-87, -76, -57, -23, 32, 61, 79, 88])
            h = np.sqrt(1 - ((u - mid) / 89) ** 2)
            recess = conform([np.c_[u, 773 + f * h] for f in (-32, 28)], 4.4)
            trim.grid(recess, np.array([0.108, 0.056])[:, None, None], toward)
            u = mid + np.array([-80, -57, -30, 48, 65, 83])
            dz = [1.5, 14, 23, 21, 13, 1.2]
            h = np.array([6, 11, 12, 12, 10, 6])
            chrome.grid(
                conform([np.c_[u, 786 + f * h] for f in (-1.0, 0.34, 1.0)], dz),
                np.array([0.12, 0.69, 0.39])[:, None, None],
                toward,
            )
        # Hood split follows the crown, terminating before the lamp pocket.
        u = np.linspace(967, 1598, 13)
        t = 619 - 0.00033 * (u - 967) ** 2
        uv = np.array([np.c_[u, s * (t + d)] for d in (-3.1, 3.1)])
        trim.grid(
            np.stack((uv[:, :, 0], top(uv) + 2.8, uv[:, :, 1]), axis=2), 0.09, [0, 1, 0]
        )


def lamps(tail, trim, chrome):
    for s in SIDES:
        # Four ruled panels cut from one continuous swept lens. In particular
        # the bottom edge and the UV of the next panel start where the last ends.
        center = np.array(
            [
                [-1900, 607, 279],
                [-1903, 623, 521],
                [-1885, 643, 640],
                [-1828, 659, 737],
                [-1729, 662, 804],
            ],
            float,
        ) * [1, 1, s]
        extent = np.array([32, 56, 57, 53, 23])
        lower = center - np.c_[np.zeros(5), extent, np.zeros(5)]
        upper = center + np.c_[np.zeros(5), extent, np.zeros(5)]
        upper[:, 0] += [1, 6, 10, 6, 1]
        shades = np.array(
            [[0.47, 0.3, 0.39, 0.26, 0.5], [0.65, 0.69, 0.93, 0.65, 0.85]]
        )[:, :, None] * [1, 0.64, 0.41]
        tail.grid([lower, upper], shades, [-1, 0, s * 0.5])
        back = np.array(
            [[12, 0, 0], [18, 0, -5], [27, 0, -15], [34, 0, -27], [25, 0, -39]]
        ) * [1, 1, s]
        for e, edge in ((-1, lower), (1, upper)):
            surround = edge + [-0.9, e * 5.5, 0.78 * s]
            trim.grid([edge, surround], 0.12, [-1, 0, s * 0.5])
            trim.grid([surround, surround + back], 0.185, [0, e, 0])
        for j in [0, -1]:
            a, b = lower[j], upper[j]
            trim.grid(
                [[a, b], [a + back[j], b + back[j]]],
                0.184,
                [0, 0, s * (-1 if j == 0 else 1)],
            )
        strip = lower + np.array([-1.45, 0, s * 1.6])
        chrome.grid(
            [strip[1:4] + [0, 12, 0], strip[1:4] + [0, 19, 0]], 0.65, [-1, 0, s * 0.5]
        )


def fascia(panel, trim, chrome):
    # Recessed front grille with die-cast bars and dark side inlets.
    for k in (-1, 1):
        aft = k < 0
        end = Envelope(panel, 0, k)

        def body(path, h=2, end=end, k=k):
            p = np.array(path, dtype=float)
            return np.concatenate([(end(p) + k * np.asarray(h))[..., None], p], 2)

        face = [k, 0, 0]
        z = [-735, -676, -624, -585, -525, 0, 525, 585, 624, 676, 735]
        for y, height in [(346, 32), (477, 8)] if aft else [(346, 12)]:
            trim.grid(
                body([[[y + dy, w] for w in z] for dy in [0, height]], 7.0), 0.134, face
            )
        if aft:
            # Blanked plate recess and lip. Registration numbers belong to
            # the game state, never to the instanced car.
            trim.grid(
                body(
                    [
                        [[h, -w], [h, w]]
                        for h, w in [(488, 238), (608, 260), (635, 255)]
                    ],
                    4,
                ),
                np.array([0.081, 0.154, 0.092])[:, None, None],
                face,
            )
            chrome.grid(
                body([[[h, -194], [h, 194]] for h in [505, 591]], 6),
                [0.235, 0.319, 0.36],
                face,
            )
            chrome.grid(
                body([[[h, -290], [h, 290]] for h in [627, 645]], 8), 0.55, face
            )
            for side in SIDES:
                u = np.array([0, 408, 515, 604, 634, 676, 689, 737]) * side
                trim.grid(
                    body([np.c_[u * 0 + h, u] for h in (451, 457)], 6), 0.061, face
                )
        else:
            trim.grid(
                body(
                    [
                        [[h, -w], [h, w]]
                        for h, w in [(386, 332), (413, 386), (510, 426), (530, 407)]
                    ],
                    5,
                ),
                0.073,
                face,
            )
            for y in (404, 438, 473, 508):
                w = 320 + 0.71 * (y - 404)
                # The upper lip rolls back into the mouth. Two normals
                # along the bead keep it readable from above and the side.
                bar = body(
                    [[[h, -w], [h, w]] for h in (y, y + 7, y + 10)],
                    np.array([[10], [11], [10.5]]),
                )
                chrome.grid(bar, np.array([0.44, 0.92, 0.75])[:, None, None], face)
            # Central intake badge.
            chrome.grid(
                body(
                    [[[h, -w], [h, w]] for h, w in [(443, 14), (471, 42), (498, 20)]],
                    14,
                ),
                0.78,
                face,
            )
            for side in SIDES:
                span = np.array([495, 537, 582, 617, 654, 701]) * side
                trim.grid(
                    body(
                        [
                            np.c_[h - 0.00048 * (abs(span) - 586) ** 2, span]
                            for h in (424, 453)
                        ],
                        11.0,
                    ),
                    0.47,
                    face,
                )
                chrome.grid(
                    body(
                        [
                            np.c_[h - 0.00048 * (abs(span) - 586) ** 2, span]
                            for h in (430, 438, 441)
                        ],
                        np.array([[13], [15], [14]]),
                    ),
                    0.85,
                    face,
                )


def outside(parts, low, rich):
    m = {p["material"].removeprefix("Finish_"): p for p in parts}
    p = m["N01"]
    keep = paintwork(p)
    brushed(p, keep)
    reflectors(m)
    paint = Sheet(p, keep, 800.0)
    panel = dict(p, indices=p["indices"][keep[p["indices"]].all(1)])
    rubber = m["N02"]
    x, y, _z = rubber["POSITION"].T
    trim = Sheet(rubber, separate(rubber, (x > 1.61) & (y > 0.536)))
    alloy = m["K06"]
    x, y, _ = alloy["POSITION"].T
    chrome = Sheet(alloy, (x > 1.60) & (y > 0.535), 210)
    glass = Sheet(m["K04"], scale=760)
    tail = Sheet(m["L04"], scale=180)
    cabin(paint, glass, trim, chrome, low)
    trim_sides(panel, trim, chrome, low, paint)
    lamps(tail, trim, chrome)
    fascia(panel, trim, chrome)
    wheels.build(Sheet(m["N04"]), trim, chrome, low, rich)
    for sh in [paint, glass, trim, chrome, tail]:
        print(
            sh.part["material"],
            len(sh.part["POSITION"]) - sh.vertices,
            len(sh.part["indices"]) - sh.faces,
        )
        sh.apply()


def fit(a, rich):
    for low in (True, False):
        parts = surfaces(a, "sedan_low" if low else "sedan")
        outside(parts, low, rich)


def brushed(p, main):
    # A welded stamping has continuous reflections, even where its UV seam
    # divides two triangles with different tangents. Weight by corner angle
    # so narrow radial strips don't leave a dent of their own.
    pts, rev = np.unique(p["POSITION"][main], axis=0, return_inverse=True)
    rev = rev.ravel()
    order = main.cumsum() - 1
    f = p["indices"]
    t = rev[order[f[main[f].all(1)]]]
    v = pts[t].astype(float) * 1.0e3
    n = np.zeros_like(pts, dtype=float)
    for i in range(3):
        u = v[:, (i + 1) % 3] - v[:, i]
        w = v[:, (i + 2) % 3] - v[:, i]
        area = np.cross(u, w)
        norm = np.linalg.norm(area, axis=1)
        angle = np.arctan2(norm, (u * w).sum(1))
        np.add.at(n, t[:, i], area * (angle / np.maximum(norm, 1e-9))[:, None])
    x, y, z = pts.T
    old = p["NORMAL"][main]
    smooth = unit(n)[rev]
    blend = 1 - 0.989 * ease((x - 1.32) / 0.31)
    axis = unit(old + blend[rev, None] * (smooth - old))
    p["NORMAL"][main] = axis
    t = p["TANGENT"][main, :3]
    p["TANGENT"][main, :3] = unit(t - (t * axis).sum(1)[:, None] * axis)
    # The raised belt is cleaner than the lower door and arch returns.
    q = p["COLOR_0"][main, :3]
    ridge = bell(y - 0.017 * x, 0.814, 0.026) * ease((abs(z) - 0.78) / 0.11)
    depth = 0.70 + 0.23 * ease((y - 0.48) / 0.37) + 0.08 * ridge
    depth += (1.0 - depth) * ease((x - 0.96) / 0.43)
    p["COLOR_0"][main, :3] = np.minimum(
        1,
        q
        * depth[rev, None]
        * (1.0 + ease((x[rev, None] - 0.97) / 0.43) * [0.25, 0.127, -0.061]),
    )


def reflectors(m):
    # The optical assembly is a press fit. Keep its physical clearance;
    # only alter the brushed cup, fluting normal and corner reflector.
    bulb = m["L02"]["COLOR_0"]
    bulb[:, :3] = np.minimum(1, bulb[:, :3] * [3.96, 3.55, 2.39])
    lens = m["N09"]
    x, y, z = lens["POSITION"].astype(float).T * 1000
    flank = abs(z)
    amber = ease((flank - 768) / 43)
    lens["COLOR_0"][:, :3] = np.array([1.0, 0.965, 0.803]) + amber[:, None] * [
        0,
        -0.235,
        -0.681,
    ]
    n = lens["NORMAL"]
    wave = np.sin(0.221 * (flank + y * 0.113))
    n[:, 2] += 0.118 * wave * np.sign(z)
    n[:, 1] += 0.056 * wave - 0.055 * bell(y, 670, 83)
    n[:] = unit(n)
    t = lens["TANGENT"][:, :3]
    t[:] = unit(t - n * np.sum(n * t, axis=1)[:, None])
    p = m["K06"]
    x, y, z = p["POSITION"].astype(float).T * 1000
    lens = (x > 1600) & (y > 535)
    r = abs(z[lens])
    cup = p["COLOR_0"][lens, :3]
    angle = ease((r - 741) / 60)
    # Keep the two differently aimed reflectors visible unlit.
    p["COLOR_0"][lens, :3] = np.minimum(
        1,
        cup
        * (2.98 + 0.89 * np.sin((r + 0.14 * y[lens]) * 0.079))[:, None]
        * (np.array([1.0, 1.0, 0.98]) + angle[:, None] * [0.39, -0.37, -0.86]),
    )
