"""Turned tyres, chevrons and deeply dished alloy wheels. All sizes in mm."""

import numpy as np


def wheel(center, side, rubber, barrel, alloy, low, rich):
    # Separate tessellation for the two mesh books and each in-book LOD.
    # Never grow N04 by using the slack in K06.
    def point(theta, r, z):
        return np.stack(
            (
                center + np.sin(theta) * r,
                320.0 + np.cos(theta) * r,
                side * np.broadcast_to(z, np.broadcast(theta, r, z).shape),
            ),
            axis=-1,
        )

    def turn(layer, n, profile, paint, reverse=False, turns=8):
        theta = np.linspace(0, np.pi * 2, n + 1)[:, None]
        r, z = np.array(profile).T
        v = np.r_[0, np.cumsum(np.hypot(np.diff(r), np.diff(z)))] / 240
        tex = np.stack(
            np.meshgrid(np.linspace(0, turns, n + 1), v, indexing="ij"), axis=-1
        )
        layer.grid(
            point(theta, r, z),
            np.array(paint)[None, :, None],
            uv=tex,
            loop=True,
            reverse=reverse ^ (side > 0),
        )

    n = 16 if low else 40 if rich else 28
    if low:
        tread = [(274, 687), (311, 711), (311, 831), (266, 864), (184, 857)]
        tint = [0.26, 0.8, 0.75, 0.68, 0.32]
    elif rich:
        tread = [
            (268, 687),
            (294, 696),
            (305, 709),
            (311, 719),
            (311, 746),
            (310, 767),
            (311, 802),
            (311, 827),
            (299, 844),
            (274, 856),
            (256, 864),
            (228, 865),
            (208, 864),
            (202, 861),
            (184, 857),
        ]
        tint = [
            0.22,
            0.48,
            0.82,
            0.63,
            0.51,
            0.47,
            0.58,
            0.72,
            0.83,
            0.64,
            0.74,
            0.57,
            0.54,
            0.32,
            0.38,
        ]
    else:
        tread = [
            (271, 687),
            (311, 713),
            (311, 750),
            (311, 825),
            (297, 843),
            (268, 858),
            (237, 865),
            (209, 863),
            (184, 857),
        ]
        tint = [0.26, 0.77, 0.59, 0.7, 0.79, 0.63, 0.61, 0.45, 0.32]
    turn(rubber, n, tread, tint)
    # The brake plate and inner wall are dark behind actual openings between spokes.
    turn(barrel, n, [(1.0, 688), tread[0]], [0.14, 0.18], turns=5)
    turn(barrel, n, [(184, 857), (163, 836), (1.0, 834)], [0.22, 0.12, 0.32], turns=4)
    if not low:
        # The lugs return to the underlying tread, without bars sticking out
        # of the sidewall. Front and back chevrons drain in the same direction.
        count = 20
        for idx in range(count):
            for half in (-1, 1):
                a = idx * 2 * np.pi / count + (0.06 if half > 0 else 0.0)
                if rich:
                    rise = [309.2, 313, 313, 309.2]
                    along = (
                        np.array([715, 731, 753, 766])
                        if half < 0
                        else np.array([772, 796, 817, 832])
                    )
                    bend = half * np.array([0.031, 0.012, -0.026, -0.042])
                    mask = np.array([0.19, 0.82, 0.87, 0.28])
                else:
                    rise = [310, 313, 310]
                    along = np.array([712, 767]) if half < 0 else np.array([773, 830])
                    bend = half * np.array([0.032, -0.042])
                    mask = np.array([0.23, 0.79, 0.29])
                theta = a + bend + np.linspace(-0.097, 0.097, len(rise))[:, None]
                rubber.grid(
                    point(theta, np.array(rise)[:, None], along),
                    mask[:, None, None],
                    reverse=side > 0,
                )

    rim = n
    turn(
        alloy,
        rim,
        [(184, 857), (181, 868), (166, 868), (158, 860), (158, 839)],
        [0.24, 0.84, 0.92, 0.31, 0.21],
        turns=4,
    )
    # The curved blades twist off the hub. The two side returns are genuinely
    # recessed, so the polished face changes width as the camera passes it.
    for i in range(5):
        a = i * 2 * np.pi / 5
        if rich and not low:
            r = np.array([35, 58, 87, 113, 142, 161])
            d = np.array([855, 858, 864, 866, 858, 854])
            w = np.array([18, 24, 19, 18, 21, 29])
            edges = np.array([-1.0, -0.88, -0.7, -0.18, 0.68, 0.94, 1.0])
            h = np.array([-16, -5, 0, 2, 1, -3, -16])
            tint = [0.16, 0.26, 0.75, 0.9, 0.72, 0.39, 0.11]
        else:
            r = np.array([35, 84, 124, 161])
            d = np.array([855, 864, 865, 853])
            w = np.array([17, 21, 18, 28])
            edges = np.array([-1.0, -0.73, 0.72, 1.0])
            h = np.array([-13, 0, 1, -13])
            tint = [0.19, 0.69, 0.89, 0.18]
        theta = (
            a + (r[:, None] - 35) * 0.00161 + edges * np.arctan(w[:, None] / r[:, None])
        )
        alloy.grid(
            point(theta, r[:, None], d[:, None] + h),
            np.array(tint)[None, :, None],
            toward=[0, 0, side],
        )
    turn(
        alloy,
        12 if low else rim,
        [(44, 842), (47, 863), (34, 865), (29, 871), (1, 872)],
        [0.21, 0.55, 0.23, 0.84, 0.54],
        turns=1,
    )
    if rich or not low:
        for i in range(5):
            a = i * 2 * np.pi / 5 + 0.6
            shift = point(a, 36, 0) - [center, 320, 0]
            angle = np.linspace(0, np.pi * 2, 7)[:, None]
            nuts = point(angle, [7.7, 6.5, 0.4], [861, 871, 871]) + shift
            barrel.grid(
                nuts,
                np.array([0.29, 0.63, 0.36])[None, :, None],
                loop=True,
                reverse=side > 0,
            )
    if rich and not low:
        # Machined annulus, brake rotor and the chamfered hub behind the spokes.
        turn(
            alloy,
            n,
            [(70, 838), (78, 841), (129, 841), (137, 839)],
            [0.13, 0.26, 0.33, 0.14],
            True,
            turns=3,
        )
        turn(
            alloy,
            n,
            [(142, 837), (146, 842), (153, 845), (155, 841)],
            [0.21, 0.4, 0.28, 0.14],
            True,
            turns=4,
        )
        turn(
            alloy,
            16,
            [(15, 872), (16, 873), (23, 873), (24, 872)],
            [0.19, 0.66, 0.69, 0.39],
            True,
            turns=1,
        )
        # Cast lettering land and the two depressed wear rings by the bead.
        for r, z in ((209, 864), (247, 864.6)):
            turn(
                rubber,
                n,
                [(r - 1.6, z - 0.9), (r, z + 1.4), (r + 1.6, z - 0.8)],
                [0.32, 0.78, 0.54],
                True,
            )


def build(rubber, trim, chrome, low, rich):
    for s in (-1, 1):
        for x in (-1200, 1240):
            wheel(x, s, rubber, trim, chrome, low, rich)
    rubber.apply()
