"""Fit the two courtyard meshes, covered walks, 11 furnishings and office stock.

Lengths in millimetres. Keep world / furniture anchors in the authored metric
frame. The scene resolver supplies material maps at the selected quality.
"""

import numpy as np
from finish_mesh import bell, deform, ease, unit

from fidelity.assets import Asset


class CampusAsset(Asset):
    def stream(self, index, values):
        spec = self.doc["accessors"][index]
        view = spec["bufferView"]
        layout = self.doc["bufferViews"][view]
        if (
            spec["componentType"] == 5121
            and spec["type"] == "VEC3"
            and layout.get("byteStride") == 4
        ):
            # These RGB8 streams use four-byte alignment for the GPU.
            if (
                not spec.get("normalized")
                or not np.isfinite(values).all()
                or spec.get("byteOffset", 0)
            ):
                raise ValueError("Bad colour layout")
            spec["count"] = len(values)
            rgb = np.rint(np.clip(values, 0, 1) * 255).astype(np.uint8)
            self.changes[view] = np.pad(rgb, ((0, 0), (0, 1))).tobytes()
            return
        super().stream(index, values)


def desk_board(p):
    # A single rounded pressing. The old oblique triangles shared highlights
    # with the bevel and left a bright streak across the work surface.
    assert p["POSITION"].shape == (240, 3) and p["indices"].shape == (218, 3)
    angle = np.pi * 0.5 * (np.arange(4)[:, None] + np.linspace(0, 1, 5)).ravel()
    normal = np.c_[np.cos(angle), np.zeros(len(angle)), np.sin(angle)]
    center = np.repeat(
        [
            [355.5, 0, 185.5],
            [-355.5, 0, 185.5],
            [-355.5, 0, -185.5],
            [355.5, 0, -185.5],
        ],
        5,
        axis=0,
    )
    count = len(center)
    rings = []
    shades = []
    directions = []
    coords = []
    faces = []
    for j, (height, radius, tilt, wear) in enumerate(
        [
            (724.0, 29.5, -0.78, 0.67),
            (729.0, 34.5, 0, 0.75),
            (756.0, 34.5, 0, 0.91),
            (759.5355, 33.0355, np.pi / 4, 1.02),
            (761.0, 29.5, np.pi / 2, 0.97),
        ]
    ):
        ring = center + radius * normal + [0, height, 0]
        pts = np.vstack([ring, ring[0]])
        rings.append(pts)
        n = np.cos(tilt) * normal + [0, np.sin(tilt), 0]
        directions.append(np.vstack([n, n[0]]))
        tint = wear * (1.0 + 0.037 * np.sin(angle * 3) + 0.034 * np.sin(angle * 4.2))
        shades.append(np.r_[tint, tint[0]][:, None] * [0.46, 0.291, 0.154])
        length = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
        coords.append(np.c_[np.full(count + 1, height), length])
        if j:
            for i in range(count):
                a = i + (j - 1) * (count + 1)
                b = a + count + 1
                faces.extend([[a, b, a + 1], [a + 1, b, b + 1]])
    base = len(rings) * (count + 1)
    for top, index in enumerate([0, len(rings) - 1]):
        ring = rings[index][:count]
        center_point = np.array([0.0, ring[0, 1], 0.0])
        v = np.vstack([ring, center_point])
        rings.append(v)
        sy = 2 * top - 1
        directions.append(np.tile([0.0, sy, 0.0], (count + 1, 1)))
        # Orient the veneer along the long edge, on both sides.
        coords.append(v[:, [2, 0]] * [sy, 1])
        col = np.array([0.46, 0.304, 0.175])
        shades.append(np.tile(col * (0.76 if not top else 1.0), (count + 1, 1)))
        for i in range(count):
            tri = [base + i, base + (i + 1) % count, base + count]
            faces.append(tri[::-1] if top else tri)
        base += count + 1
    p["POSITION"] = np.vstack(rings) * 0.001
    p["NORMAL"] = np.vstack(directions)
    p["TEXCOORD_0"] = np.vstack(coords) * 0.001
    p["COLOR_0"] = np.vstack(shades)
    p["indices"] = np.array(faces)
    v = p["POSITION"][p["indices"]]
    n = p["NORMAL"][p["indices"]].mean(1)
    assert np.all((n * np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])).sum(1) > 0)
    # Close upper and lower loops separately, including the UV split
    # on the round edge. Neither bare side nor a coincident cap is valid.
    _, rev = np.unique(p["POSITION"], axis=0, return_inverse=True)
    tri = rev.ravel()[p["indices"]]
    edges = np.vstack([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]])
    assert np.all(np.unique(np.sort(edges, axis=1), axis=0, return_counts=True)[1] == 2)
    assert len(np.unique(edges, axis=0)) == len(edges)
    assert (
        np.isclose(v[-1, :, 1], 0.761).all() and np.isclose(v[-21, :, 1], 0.724).all()
    )


def formed(pos, key, code):
    x, y, z = pos.T
    q = pos.copy()
    if key == "Desk" and code == "Q07":
        # Rubber ferrules used to hover three millimetres over the floor.
        q[:, 1] -= 3.0 * ease((28 - y) / 25)
    if key in ("BlueChair", "LanguageChair"):
        # Curve the back shell towards the shoulder blades. Carry through
        # the pressed supports without changing seat or leg contacts.
        q[:, 2] -= ease((y - 485) / 183) * (abs(x) / 190.0) ** 2 * 14.7
    if key == "Bunk" and code == "G02":
        h = y - 1030.0 * (y > 950)
        w = ease((h - 419) / 23) * ease((341 - abs(x)) / 116)
        q[:, 1] += w * (
            3.8 * np.sin(0.025 * x + 0.002 * z)
            + 2.36 * np.sin(0.029 * z - 0.012 * x)
            - 7.0 * bell(z, 415, 131)
        )
    if key == "CanteenTable" and code == "F04":
        q[:, 1] -= 17.0 * ease((58 - y) / 41)
    if key == "CleaningStation" and code == "Q09":
        roots = ease((88 - y) / 75)
        q[:, 2] += roots * (5.13 * np.sin(0.042 * x) + 4.2)
        q[:, 0] += roots * (x + 182) * 0.044
    if key == "chair_office":
        # Subtle side bolsters taper towards a padded lumbar roll.
        across = ease((abs(x) - 81) / 142)
        rise = ease((y - 589) / 188) * ease((z - 106) / 87.0)
        q[:, 2] -= rise * (24 * across + 16 * bell(y, 738, 119))
        q[:, 1] += bell(y, 498, 32) * ease((152 - z) / 68) * 9 * across
    if key == "speaker_box":
        # Dish the driver inside its pressed rim, keeping the mounting back flush.
        r = np.hypot(x, y + 20.5)
        q[:, 2] += ease((z - 141) / 3.6) * (
            0.92 * bell(r, 72, 9) - 0.94 * bell(r, 0, 53)
        )
    if key == "window_in_150":
        # A small fall on the sill beyond the outer face.
        q[:, 1] -= 3.46 * ease((z - 61) / 74) * ease((1020 - y) / 16)
    if key in ("teacher_computer", "desk_computer"):
        # Bring the monitor closer to vertical at the lower lip. The back
        # panel, bracket and glass must track together, above the contacts.
        h = y - (750 if key == "desk_computer" else 0)
        q[:, 2] -= ease((h - 140) / 124) * ease((-z - 54) / 47) * (h - 167) * 0.047
    return q


def finish_part(p, key, code):
    deform(p, lambda v: formed(v * 1000.0, key, code) * 0.001)
    v = p["POSITION"].astype(float) * 1000.0
    x, y, z = v.T
    _nx, ny, nz = p["NORMAL"].T
    c = p["COLOR_0"][:, :3].astype(float)
    # Light falloff under overhangs, clean high-touch surfaces, dark endgrain.
    ambient = 0.907 + 0.109 * ny + 0.032 * nz
    if key == "Desk":
        ambient *= 0.79 + 0.19 * ease((y - 84) / 467)
    elif key in ("BlueChair", "LanguageChair"):
        seat = ease((y - 444) / 98)
        c *= (
            np.array([0.84, 0.913, 0.98])
            if key == "BlueChair"
            else [0.94, 0.763, 0.619]
        )
        ambient *= 0.77 + 0.135 * seat + 0.099 * bell(y, 448, 12)
    elif key in ("PhysicsBench", "ChemistryBench"):
        splash = bell(y, 915, 46)
        ambient *= 0.86 + 0.16 * splash - 0.12 * ease((207 - y) / 176)
        if code == "CampusFinish":
            c *= [0.96, 0.96, 0.895]
    elif key == "Bunk":
        ambient *= 0.84 + 0.131 * ease((y - 866) / 332)
    elif key == "CanteenTable":
        ambient *= 0.71 + 0.238 * ease((y - 683) / 53)
        c *= [1.0, 0.974, 0.889]
    elif key == "ServingBay":
        c *= [0.89, 0.955, 0.937]
        ambient *= 0.79 + 0.177 * ease((y - 1730) / 305)
    elif key == "Extractor":
        c *= [0.86, 0.83, 0.734]
        ambient *= 0.79 + 0.109 * ease((y - 1890) / 490)
    elif key == "CleaningStation":
        ambient *= 0.62 + 0.32 * ease(y / 213)
    elif key == "Workstation":
        ambient *= 0.82 + 0.111 * ease((y - 890) / 453)
        c *= [0.91, 0.942, 1.0]
    elif key in ("teacher_computer", "desk_computer"):
        h = y - (750 if key == "desk_computer" else 0)
        if code == "wdfz_live:winSky":
            # Same live material as the sky window. Preserve that channel.
            # A smoked LCD filter and slightly shaded top edge are local
            # to this mesh and don't dim the windows at the same time.
            c *= (0.194 + 0.128 * ease((450 - h) / 205))[:, None] * [0.89, 0.987, 0.93]
        else:
            under = ease((2 - h) / 41)
            ambient *= 0.86 - 0.26 * under + 0.13 * bell(h, 13, 31)
            if key == "desk_computer":
                c *= np.array([0.90, 0.84, 0.819]) + ease((h - 4) / 110)[:, None] * [
                    0.05,
                    0.14,
                    0.18,
                ]
    elif key == "locker_bank_4":
        edge = abs(np.sin(x * np.pi / 210.0))
        ambient *= 0.78 + 0.17 * edge + 0.22 * ease((y - 481) / 967)
        c *= [0.91, 0.964, 1.0]
    elif key == "server_console":
        ambient *= 0.69 + 0.23 * ease((y - 1180) / 247)
        c *= [0.73, 0.83, 0.86]
    elif key == "server_rack":
        empty = bell(z, 391, 78) * ease((abs(x) - 258) / 53)
        ambient *= 0.814 + 0.133 * ease((y - 327) / 1366) - 0.12 * empty
        c *= [0.784, 0.94, 1.0]
    elif key == "terminal_controls":
        ambient *= 0.83 + 0.25 * ease((y - 1004) / 42)
    elif key == "chair_office":
        edge = ease((abs(x) - 176) / 41) * ease((y - 221) / 352)
        ambient *= 0.83 + 0.263 * edge + 0.108 * bell(y, 531, 23)
        c *= [0.917, 0.975, 0.938]
    elif key == "speaker_box":
        r = np.hypot(x, y + 20.0)
        ambient *= 0.772 + 0.328 * bell(r, 72, 9) + 0.18 * bell(y, 156, 21)
    elif key == "window_in_150":
        damp = ease((1342 - y) / 258)
        ambient *= 0.963 - 0.285 * damp
        c *= [0.939, 0.983, 0.947]
    p["COLOR_0"][:, :3] = np.clip(c * ambient[:, None], 0, 1)


def garden(pos):
    # All layers use the same continuous field at their world coordinates,
    # including shared stems. Neither density needs any random state.
    x, y, z = pos.T
    q = pos.copy()
    h = ease((y - 0.39) / 0.434)
    q[:, 0] += h * (
        0.013 * np.sin(2.27 * z + 1.12 * x) + 0.009 * np.sin(0.95 * x - 1.65 * z)
    )
    q[:, 1] += h * (0.017 * np.sin(2.19 * x + 0.31 * z) - 0.011 * np.cos(3.22 * z))
    q[:, 2] += h * (0.009 * np.sin(0.88 * z + 2.75 * x) - 0.004)
    return q


def roads(pos):
    x, _y, _z = pos.T
    q = pos.copy()
    # Keep the strip flush with the road at both ends. Bends in plan only.
    w = ease((x - 118.05) / 0.46) * ease((125.95 - x) / 0.51)
    q[:, 2] += (0.00301 * np.sin(2.28 * x) + 0.00191 * np.sin(0.963 * x)) * w
    return q


def hoods(pos):
    _x, y, _z = pos.T
    q = pos.copy()
    h = np.where(y > 5, y - 5.44, y - 3.84)
    # Carry the two retained end brackets through the curve together.
    q[:, 1] -= 0.0086 * bell(h, 0.057, 0.037) * ease((0.119 - h) / 0.031)
    return q


def exterior(p, key, code, role):
    uv = p["TEXCOORD_0"]
    pos = p["POSITION"]
    x, y, z = pos.T
    _nx, ny, _nz = p["NORMAL"].T
    factor = 0.879 + 0.111 * ny
    tint = [1.0, 1.0, 1.0]
    if role == "tree_bark":
        # Several campus instances share one primitive. Colour / surface
        # relief only: do not separate the flakes from their parent trunk.
        fissure = 0.5 + 0.5 * np.cos(76 * x + 1.33 * np.sin(48 * z + 9 * y))
        factor *= 0.79 + 0.173 * fissure + 0.139 * ease(y - 0.29)
        tint = [0.968, 1.0, 0.902]
        n = p["NORMAL"].astype(float)
        a = p["TANGENT"][:, :3]
        n = unit(n + a * (0.17 * (fissure - 0.57))[:, None])
        a[:] = unit(a - n * (a * n).sum(1)[:, None])
        p["NORMAL"][:] = n
    elif key.startswith("Planting"):
        deform(p, garden)
        factor *= (
            0.653 + 0.371 * ease((y - 0.4) / 0.38) + 0.057 * np.sin(2.45 * x + 3.3 * z)
        )
        # Never rotate an entire leaf atlas or the authored petiole UVs.
        if not code.endswith("_blade"):
            uv += np.array([0.1357, 0.1871]) * int(key[-1])
        tint = [0.952, 0.984, 0.898]
    elif key == "NorthDriveJoint":
        deform(p, roads)
        factor *= 0.81 + 0.145 * np.sin(x * 0.78)
    elif key == "WalkwayLampHoods":
        deform(p, hoods)
        factor *= 0.88 + 0.106 * np.cos(9 * x)
        tint = [1.0, 0.963, 0.878]
    elif key.endswith("Trim"):
        # Offset each facade as a single object, never each triangle.
        # Preserve the scale of the sill, panels, brick courses and jambs.
        group = [
            "teachTrim",
            "labTrim",
            "adminTrim",
            "dormNTrim",
            "dormSTrim",
            "canteenTrim",
        ].index(key)
        if code in ("A07", "A03", "A09", "C09", "A01"):
            uv[:, 0] += 0.2231 * (group + 1)
        factor *= 0.89 + 0.071 * ease(y / 4) + 0.063 * np.cos(0.46 * x + 0.33 * z)
    elif key in ("Frame", "Paving", "CeilingLights"):
        if code in ("A05", "A07", "A08", "C08"):
            # A single repeat across the whole component; retain paving
            # joints and the original one-metre UV calibration.
            uv[:, 0] += 0.2175 if role == "gallery" else -0.269
        factor *= 0.714 + 0.181 * ease(y / 0.96) + 0.085 * np.sin(z * 1.83 + x * 0.27)
        if code == "CampusFinish" and role == "orange_walk":
            factor *= 0.95 - 0.19 * ease((0.48 - y) / 0.43)
            tint = [0.987, 0.881, 0.784]
    elif key.startswith(("court", "bad")):
        if code in ("D06", "D07"):
            uv[:, 0] += 0.083 * (sum(map(ord, key)) % 11)
        factor *= 0.869 + 0.081 * np.cos(z * 0.76 - x * 0.53)
        tint = [0.91, 0.95, 0.973]
    elif key == "TerracottaInsets":
        factor *= 0.78 + 0.09 * np.sin(z * 2.41)
        tint = [0.87, 0.721, 0.619]
    else:
        factor *= 0.942
    if "COLOR_0" in p:
        rgb = p["COLOR_0"][:, :3]
        rgb[:] = np.clip(rgb * factor[:, None] * tint, 0, 1)


def apply(asset):
    nodes = {n["mesh"]: n["name"] for n in asset.doc["nodes"] if "mesh" in n}
    cursor = iter(asset.parts)
    for index, mesh in enumerate(asset.doc["meshes"]):
        key = nodes[index]
        for _ in mesh["primitives"]:
            p = next(cursor)
            code = p["material"].removeprefix("WDFZ_SLOT_")
            if key == "Desk" and code == "F01":
                desk_board(p)
            elif asset.role in (
                "courtyard",
                "courtyard_low",
                "orange_walk",
                "gallery",
                "tree_bark",
            ):
                exterior(p, key, code, asset.role)
            else:
                finish_part(p, key if asset.role == "furnishings" else asset.role, code)
