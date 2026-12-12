"""Close-range fittings for the approved libraries. All dimensions in metres."""

from math import cos, sin, tau

import numpy as np

from campus_mesh import paint
from fittings import rounded
from reference_prop_details import revolve


def instruments(dash, wheel):
    # Both static close-ups and the night chase use this casting. During the
    # chase P04 and the fixed L04 hands are replaced by the live instrument
    # faces. Keep the new scale behind the moving pointer at z = -.612.
    face = dash.part("P04")
    for j, (x, y, z) in enumerate(face.vertices):
        if z < -0.60:
            face.colors[j] = paint("392e27")
    for x in (-0.057, 0.067):
        revolve(
            dash,
            "K06",
            [
                (0.0458, -0.6161),
                (0.0461, -0.6146),
                (0.0471, -0.6144),
                (0.0478, -0.6164),
            ],
            "z",
            (x, -0.178, 0),
            48,
            "675d53",
            close=False,
        )
        # Widen the seven major graduations into wedge-shaped index marks.
        for i in range(7):
            a = (-0.345 + i * 0.115) * tau
            corners = []
            for r, da in [
                (0.032, -0.042),
                (0.032, 0.042),
                (0.043, 0.025),
                (0.043, -0.025),
            ]:
                corners.append((x + r * sin(a + da), -0.178 + r * cos(a + da), -0.614))
            dash.part("L02").face(corners, "ffe2bd", [(0, 0, 1)] * 4)
        # Lower instrument well and surround on the static fascia.
        dash.box("N02", (x, -0.201, -0.6154), (0.032, 0.008, 0.0016), "282626")
        dash.rod(
            "K06",
            (x, -0.178, -0.6139),
            (x, -0.178, -0.6101),
            0.0041,
            0.0031,
            "c1a57d",
            16,
        )
    # Recesses for the two banks of radio keys, and the fluting on the
    # physical knobs. The chase has separate controls on its N02 shell.
    for i in range(6):
        x = 0.201 + 0.024 * i
        dash.box("N02", (x, -0.237, -0.5099), (0.0216, 0.012, 0.004), "444744")
        dash.box("N02", (x, -0.237, -0.5079), (0.0185, 0.0084, 0.0019), "8b8b81")
    for x in (0.218, 0.307):
        for j in range(18):
            a = tau * j / 18
            dx, dy = 0.014 * cos(a), 0.014 * sin(a)
            dash.rod(
                "N04",
                (x + dx, -0.185 + dy, -0.5),
                (x + dx * 1.035, -0.188 + dy * 1.035, -0.508),
                0.00068,
                tint="908e89",
                n=5,
            )

    # A rolled edge following the superellipse of the horn pad. Two
    # recessed joints and seam returns on the inner radius of the grips.
    edge = []
    for a in np.linspace(0, tau, 73):
        c, s = cos(a), sin(a)
        edge.append(
            (
                0.081 * np.sign(c) * abs(c) ** 0.71 * (0.93 + 0.07 * s),
                0.0547 * np.sign(s) * abs(s) ** 0.67,
                0.034,
            )
        )
    wheel.path("N03", edge, 0.00117, "807d71", 6)
    for a in (-2.12, -0.98, 0.98, 2.12):
        u, v = sin(a), cos(a)
        pts = [
            (
                (0.163 + 0.01447 * cos(b)) * u,
                (0.163 + 0.01447 * cos(b)) * v,
                0.01447 * sin(b),
            )
            for b in np.linspace(0, tau, 17)
        ]
        wheel.path("N03", pts, 0.00071, "655951", 6)
    for side in (-1, 1):
        wheel.path(
            "N02",
            [
                (side * x, y, 0.01005)
                for x, y in [(0.053, -0.061), (0.067, -0.099), (0.079, -0.133)]
            ],
            0.00121,
            "b5b7b2",
            6,
        )


def wheels(models):
    for name in ("sedan", "sedan_low"):
        body = models[name]
        for x in (-1.2, 1.24):
            for side in (-1, 1):
                z = side * 0.77
                # Recessed lug seats around the original central cap.
                for i in range(5):
                    a = tau * i / 5 + 0.37
                    cx, cy = x + 0.069 * sin(a), 0.32 + 0.069 * cos(a)
                    body.rod(
                        "N02",
                        (cx, cy, z + side * 0.095),
                        (cx, cy, z + side * 0.098),
                        0.0164,
                        0.0135,
                        "454743",
                        8,
                    )
                    body.rod(
                        "K06",
                        (cx, cy, z + side * 0.097),
                        (cx, cy, z + side * 0.102),
                        0.0095,
                        0.0083,
                        "d3cabc",
                        6,
                    )
                if name == "sedan_low":
                    continue
                # Stepped bright cut around the cast wheel. Keep the beads
                # completely inside the rolling radius of the original tyre.
                for r, depth, width, col in (
                    (0.164, 0.096, 0.0036, "d7cec2"),
                    (0.184, 0.092, 0.0043, "aca8a1"),
                ):
                    pts = [
                        (x + r * cos(a), 0.32 + r * sin(a), z + side * depth)
                        for a in np.linspace(0, tau, 41)
                    ]
                    body.path("K06", pts, width, col, 6)
                for j in range(20):
                    a = tau * j / 20
                    body.part("N04").beam(
                        (x + 0.263 * cos(a), 0.32 + 0.263 * sin(a), z + side * 0.092),
                        (
                            x + 0.25 * cos(a + 0.016),
                            0.32 + 0.25 * sin(a + 0.016),
                            z + side * 0.092,
                        ),
                        0.006,
                        0.0024,
                        "777d77",
                    )


def desk_items(models):
    # A rolled crimp at each end of the torch and a ribbed rubber switch.
    lamp = models["torch"]
    for z, r in [(-0.1095, 0.0399), (-0.105, 0.040), (0.084, 0.027)]:
        revolve(
            lamp,
            "K01",
            [
                (r - 0.00051, z - 0.00096),
                (r + 0.00032, z - 0.00044),
                (r + 0.00042, z + 0.00042),
                (r - 0.00051, z + 0.0009),
            ],
            "z",
            (0, 0.04, 0),
            40,
            "929490",
            close=False,
        )
    lamp.ring("N04", 0, 0.066, -0.048, 0.0061, 0.0082, 0.00058, "6f7774", 22)
    # Rolled rim and concentric insulator of the positive contact.
    for r, h, col in ((0.0096, 0.0261, "756e60"), (0.00556, 0.02635, "dacdb6")):
        revolve(
            models["battery"],
            "K06",
            [(r - 0.00068, h - 0.00041), (r, h + 0.00018), (r + 0.00048, h - 0.00033)],
            "z",
            (0, 0.013, 0),
            24,
            col,
            close=False,
        )
    # Swivel, eyelet and recessed insulator.
    usb = models["usb"]
    usb.ring("K06", -0.012, 0.0131, 0, 0.00686, 0.00686, 0.00063, "cfcfca")
    usb.rod(
        "N02", (-0.012, 0.0127, 0), (-0.012, 0.01337, 0), 0.00635, 0.0061, "373a39", 22
    )
    for z in (-0.0043, -0.0015, 0.0015, 0.0043):
        usb.box("K06", (0.020, 0.00668, z), (0.0043, 0.00022, 0.00133), "d6ac61")
    for key in ("key", "roomkey", "archivekey", "broadcastkey"):
        bow = models[key]
        bow.ring("K05", -0.037, 0.00812, 0, 0.00735, 0.00646, 0.00045, "e2cb98", 24)
        bow.path(
            "K05",
            [
                (-0.022, 0.0081, -0.004),
                (-0.018, 0.0081, -0.0007),
                (-0.022, 0.0081, 0.004),
            ],
            0.00044,
            "b4996a",
            6,
        )
    for key, r in (
        ("watch", 0.021),
        ("compass", 0.033),
        ("lens", 0.040),
        ("coin", 0.014),
    ):
        bezel = models[key]
        metal = "K06" if key in ("watch", "lens") else "K05"
        revolve(
            bezel,
            metal,
            [
                (0.83 * r, 0.0087),
                (0.86 * r, 0.0108),
                (0.89 * r, 0.01115),
                (0.965 * r, 0.0102),
                (r, 0.0086),
            ],
            n=36,
            tint="c7c2af",
            close=False,
        )
        if key in ("watch", "compass"):
            bezel.rod(
                metal, (0, 0.011, 0), (0, 0.01353, 0), 0.00181, 0.00148, "bbac97", 12
            )
            for j in range(4):
                a = tau * j / 4
                bezel.rod(
                    "P05",
                    (0.62 * r * sin(a), 0.0118, 0.62 * r * cos(a)),
                    (0.78 * r * sin(a), 0.0118, 0.78 * r * cos(a)),
                    0.00085,
                    n=6,
                )
    for side in (-1, 1):
        models["goggles"].ring(
            "N04", side * 0.034, 0.0113, 0, 0.0294, 0.0211, 0.00126, "c2c5c4"
        )
        models["watch"].box(
            "I08", (side * 0.009, 0.00697, 0), (0.00069, 0.00061, 0.145), "a1907a"
        )
    for name in ("pill", "elixir"):
        box = models[name]
        for x in (-0.0085, 0.0085):
            for z in np.linspace(-0.016, 0.016, 9):
                box.box("J07", (x, 0.0031, z), (0.00037, 0.00036, 0.00219), "7b7872")
        for i in range(6):
            x, z = (i % 3 - 1) * 0.017, (i // 3 - 0.5) * 0.019
            box.ring("J07", x, 0.00324, z, 0.00712, 0.00712, 0.00035, "e2e0d7", 14)
    for z in (0.035, 0.039, 0.043, 0.047, 0.051, 0.055, 0.059):
        revolve(
            models["pen"],
            "K04",
            [(0.00469, z - 0.001), (0.00513, z), (0.00469, z + 0.001)],
            "z",
            (0, 0.005, 0),
            16,
            "777c7a",
            close=False,
        )
    for side in (-1, 1):
        revolve(
            models["broadcastfuse"],
            "K06",
            [
                (0.00726, 0.022 * side),
                (0.00766, 0.0236 * side),
                (0.00724, 0.0247 * side),
            ],
            "z",
            (0, 0.007, 0),
            20,
            "cec8be",
            close=False,
        )
    models["top"].ring("K05", 0, 0.034, 0, 0.0051, 0.0051, 0.00093, "beab80")
    models["coil"].path(
        "K05",
        [
            (0.026, 0.024, 0),
            (0.032, 0.021, 0.003),
            (0.038, 0.011, 0.005),
            (0.043, 0.005, 0.002),
        ],
        0.00137,
        "b67956",
        7,
    )
    # A very thin cable return tucked into the strap of the umbrella.
    for z in (0.0258, 0.0392):
        revolve(
            models["brolly"],
            "K09",
            [(0.0292, z - 0.00066), (0.0302, z), (0.0292, z + 0.00066)],
            "z",
            (0, 0.037, 0),
            24,
            "abb6b3",
            close=False,
        )


def fittings(models):
    # Mirror gasket, aged folded rebate and two ventilation gaps.
    frame = models["mirror_frame"]
    for w, h, r, z, tone in [
        (0.619, 0.819, 0.007, 0.0053, "4d514e"),
        (0.658, 0.858, 0.015, 0.00671, "b3aa98"),
    ]:
        frame.path("K06", [(x, y, z) for x, y in rounded(w, h, r)], 0.00134, tone, 6)
    # Inner return and a small ring at the pin. Keep both hands unobstructed.
    dial = models["clock_face"]
    revolve(
        dial,
        "K05",
        [(0.178, 0.0601), (0.1794, 0.061), (0.1806, 0.0609), (0.181, 0.0599)],
        "z",
        n=64,
        tint="847756",
        close=False,
    )
    revolve(
        dial,
        "K05",
        [(0.011, 0.073), (0.0113, 0.0754), (0.0095, 0.0762), (0.007, 0.0764)],
        "z",
        n=24,
        tint="b3a98c",
        close=False,
    )
    # A second, incomplete reflection on the falling side of the wave.
    for start, extent, r in [(0.2, 1.6, 0.048), (3.8, 1.95, 0.03)]:
        points = [
            (r * cos(a), 0.0021 + 0.00041 * sin(4 * a), r * sin(a))
            for a in np.linspace(start, start + extent, 18)
        ]
        models["rain_ripple"].path("L07", points, 0.00052, "b6c3c9", 5)
    revolve(
        models["reagent_meniscus"],
        "O06",
        [(0.0247, 0.053), (0.0256, 0.0546), (0.026, 0.0551), (0.0267, 0.0559)],
        n=36,
        tint="c3d8d6",
        close=False,
    )


def folded_stocks(models):
    # The ink, folded tab, underside and paper core bend together. All UVs
    # and coincident edges stay paired, including the closed paper models.
    def curve(obj, axis, arc):
        for part in obj.parts.values():
            p = np.asarray(part.vertices, float)
            n = np.asarray(part.normals, float)
            h = arc(*p.T)
            for k, step in enumerate(np.eye(3) * 1.0e-6):
                if k != axis:
                    slope = (arc(*(p + step).T) - arc(*(p - step).T)) / 0.000002
                    n[:, k] -= n[:, axis] * slope
            p[:, axis] += h
            n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1.0e-10)
            part.vertices = p.tolist()
            part.normals = n.tolist()

    for i, key in enumerate(
        (
            "notice1",
            "notice2",
            "notice3",
            "notice4",
            "notice_fake",
            "memo",
            "leave",
            "seal",
        )
    ):
        item = models[key]
        width = 0.080 if key == "seal" else 0.143
        length = 0.160 if key == "seal" else 0.202
        # The old loose corner at (-69, 89) mm floats clear of the smaller
        # talisman. Carry the fold right into the stock. The face on the
        # other letters folds back onto the same leaf, without an air gap.
        sheet = item.part("J01")
        for first, count in list(sheet.polygons):
            if count != 3:
                continue
            corners = sheet.vertices[first : first + count]
            if corners[0][0] < -0.06:
                if key == "seal":
                    near = [(-0.039, 0.00548, 0.054), (-0.013, 0.00548, 0.079)]
                    tip, mid, end = corners
                    knee = [(-0.054, 0.010, 0.070), (-0.035, 0.010, 0.091)]
                    sheet.face([near[0], knee[0], knee[1], near[1]], "d0bf98")
                    sheet.face([knee[0], tip, end, knee[1]], "e6d4b1")
                    item.path(
                        "M09",
                        [
                            (-0.032, 0.0057, 0.066),
                            (-0.045, 0.0104, 0.080),
                            (-0.055, 0.007, 0.091),
                        ],
                        0.00046,
                        "b67668",
                        5,
                    )
                else:
                    for j in range(first, first + 3):
                        x, y, z = sheet.vertices[j]
                        sheet.vertices[j] = (x, 0.00542 + (y - 0.0064) * 0.74, z)
            elif corners[0][0] > 0:
                # Return the underside of the turned upper corner into the page.
                p, q, r = corners
                depth = 0.016 if key in ("notebook", "hw") else 0.0055
                sheet.face(
                    [(p[0], depth - 0.0001, p[2]), p, r, (r[0], depth - 0.0001, r[2])],
                    "bcae94",
                )
        # A pressed line under the dog-ear, rolled back into the top sheet.
        a, b = width * 0.5, -length * 0.5
        item.path(
            "J01",
            [
                (a - 0.031, 0.00572, b),
                (a - 0.016, 0.00591, b + 0.015),
                (a, 0.00574, b + 0.032),
            ],
            0.00028,
            "b0a692",
            5,
        )

        def corner(x, y, z, phase=i * 0.89):
            return 0.00033 * np.sin(33 * x + phase) * np.sin(
                z * 21 + 0.7
            ) + 0.00010 * np.cos(97 * z + phase)

        curve(item, 1, corner)
    for name in ("map", "atlas"):
        # One slightly stretched edge, one compressed edge at the folds.
        k = 0.00049 if name == "map" else -0.00039
        curve(
            models[name], 1, lambda x, y, z, g=k: g * np.cos(39.27 * x) * np.sin(z * 21)
        )
    curve(
        models["paper"], 1, lambda x, y, z: 0.00039 * np.sin(30 * z) * np.tanh(19 * x)
    )
    curve(models["envelope"], 1, lambda x, y, z: 0.00021 * np.sin(32 * x - 21 * z))
    for name in ("hw", "notebook"):
        book = models[name]
        for side in (-1, 1):
            for y in (0.0057, 0.0098, 0.0121, 0.0145):
                book.rod(
                    "J02",
                    (-0.071, y, side * 0.105),
                    (0.067, y + 0.00032, side * 0.105),
                    0.00024,
                    tint="968b70",
                    n=5,
                )
        curve(book, 1, lambda x, y, z: 0.00031 * np.sin(18 * x + 1.5) * np.cos(21 * z))
    # A border around the print, lifted at the short edge.
    curve(
        models["campus_print"],
        1,
        lambda x, y, z: 0.00032 * (z / 0.023) ** 2 + 0.00013 * np.sin(x * 87),
    )
    card = models["card"]
    card.path(
        "J07",
        [(x - 0.025, 0.00479, z) for x, z in rounded(0.023, 0.031, 0.0012)],
        0.00039,
        "bfbaac",
        5,
    )


def sundries(models):
    for side in (-1, 1):
        models["phone"].box(
            "K01",
            (side * 0.03796, 0.0061, -0.034),
            (0.00121, 0.00242, 0.0179),
            "b5b4ae",
        )
        models["cabinet_latch"].rod(
            "K06",
            (side * 0.022, -0.006, 0.0108),
            (side * 0.022, 0.006, 0.0108),
            0.00136,
            tint="a9aaa0",
            n=8,
        )
        models["snack"].path(
            "J03",
            [
                (side * 0.056, 0.011, -0.013),
                (side * 0.054, 0.021, -0.008),
                (side * 0.051, 0.023, 0.006),
                (side * 0.050, 0.022, 0.014),
            ],
            0.00054,
            "c1a487",
            5,
        )
    for r, h in [(0.0132, 0.1618), (0.0141, 0.1655)]:
        revolve(
            models["bottle"],
            "K08",
            [(r - 0.00155, h - 0.00086), (r, h), (r - 0.0019, h + 0.00076)],
            n=26,
            tint="b4c3c3",
            close=False,
        )
    revolve(
        models["vial"],
        "N02",
        [(0.00718, 0.081), (0.00751, 0.0814), (0.0072, 0.0819)],
        n=24,
        tint="b4b3ad",
        close=False,
    )
    models["can"].rod(
        "K06", (0, 0.112, 0.0005), (0, 0.1178, 0.0005), 0.00244, 0.00195, "bdbfb8", 14
    )
    # An abraded chalk end. Keep the contact face at its original axial depth.
    revolve(
        models["chalk"],
        "O05",
        [(0.0047, 0.032), (0.00496, 0.033), (0.00439, 0.0342)],
        "z",
        (0, 0.005, 0),
        18,
        "dbd8d2",
        lambda a, r, h: (r + 0.00013 * sin(a * 7), h + 0.00014 * cos(a * 3)),
        False,
    )
    case = models["medkit"]
    points = []
    for a in np.linspace(0, tau, 65):
        c, s = cos(a), sin(a)
        points.append(
            (
                0.0846 * np.sign(c) * abs(c) ** 0.48,
                0.028 + 0.0016 * sin(a * 3 + 0.6),
                0.0549 * np.sign(s) * abs(s) ** 0.48,
            )
        )
    case.path("I04", points, 0.00114, "807d74", 6)
    # Cloth return around the folded neckline and an offset button placket.
    coat = models["coat"]
    for side in (-1, 1):
        coat.path(
            "I02",
            [
                (side * 0.048, 0.0258, -0.092),
                (side * 0.038, 0.029, -0.079),
                (side * 0.008, 0.0264, -0.044),
            ],
            0.0021,
            "b0b5ad",
            7,
        )
    coat.path(
        "I02",
        [(0.005, 0.0263, -0.045), (0.005, 0.0262, 0.016), (0.003, 0.0262, 0.098)],
        0.00076,
        "afa99c",
        6,
    )
    for z in (-0.029, 0.002, 0.033, 0.064, 0.094):
        coat.rod("I02", (0, 0.0258, z), (0, 0.02775, z), 0.00362, 0.00323, "636361", 10)
    metronome = models["metronome"]
    metronome.rod(
        "K06", (0, 0.016, 0.025), (0, 0.016, 0.0302), 0.0047, 0.0037, "a6967b", 16
    )
    for j in range(11):
        y = 0.033 + j * 0.0057
        z = 0.030 - (y - 0.001) * 0.020 / 0.107
        metronome.box(
            "K06",
            (-0.002, y, z),
            (0.011 if j % 5 == 0 else 0.006, 0.00068, 0.00061),
            "988977",
        )


def trim_surfaces(models):
    # Corresponding press lines on the square and die-cut versions.
    for key in ("paper_sample", "paper_sample_notch"):
        sheet = models[key]
        for x in (-0.100, 0.100):
            sheet.box("J01", (x, 0, 0.00074), (0.00056, 0.249, 0.00014), "ded6c3")
    mirror = models["mirror_glass"]
    mirror.path(
        "L06",
        [(x, y, -0.00034) for x, y in rounded(0.613, 0.813, 0.006)],
        0.00088,
        "90a19b",
        6,
    )
    revolve(
        models["clock_cover"],
        "P06",
        [(0.185, 0.0011), (0.187, 0.0025), (0.188, 0.0018)],
        "z",
        n=48,
        tint="a8acaa",
        close=False,
    )
    # Branched tapering fracture. Keep the back on the receiving wall.
    wall = models["concrete_fracture"]
    for path in [
        [(-0.09, -0.04), (-0.128, 0.018), (-0.192, 0.039), (-0.207, 0.121)],
        [(0.34, 0.12), (0.397, 0.062), (0.439, 0.066), (0.463, 0.037)],
        [(-0.24, -0.21), (-0.332, -0.245), (-0.389, -0.236)],
    ]:
        for i, (a, b) in enumerate(zip(path, path[1:])):
            a, b = np.array(a), np.array(b)
            d = b - a
            side = np.array([-d[1], d[0]]) / np.linalg.norm(d) * (0.0032 / (i + 1))
            points = [a + side, b + 0.46 * side, b - 0.46 * side, a - side]
            wall.part("M05").face([(x, 0.00039, z) for x, z in points], "948e7e")
