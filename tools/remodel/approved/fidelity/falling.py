"""Falling props, q0 to q4. Geometry in mm. The splash reuses one mesh."""

import numpy as np
from finish_mesh import bell, deform, ease, unit
from glbio import Glb
from relief import pack


def ribbon(a):
    # The top crimp of the tilted can isn't parallel to the base. Re-wrap
    # both edges along corresponding generators of the actual ruled side.
    # Using an ideal cylinder left most of the paper inside the drink.
    side, stripe = a.parts[1:3]
    k = len(stripe["POSITION"]) // 2
    top, base = side["POSITION"][: 2 * k].reshape(2, k, 3).astype(float)
    assert np.allclose(top[0], top[-1]) and np.ptp(base[:, 1]) < 1.0e-6
    assert np.all(top[:, 1] > 0.094)
    up = top - base
    radial = base.copy()
    radial[:, 1] = 0
    normal = unit(radial)
    normal = unit(normal - up * ((normal * up).sum(1) / (up * up).sum(1))[:, None])
    for row in range(2):
        where = slice(k * row, k * (row + 1))
        at = stripe["POSITION"][where]
        h = (at[:, 1] - base[:, 1]) / up[:, 1]
        assert np.all((h > 0.31) & (h < 0.91))
        at[:] = base + up * h[:, None] + 0.00042 * normal
        stripe["NORMAL"][where] = normal


def anodize(path):
    # All four solids are unlit, single-colour and have no textures.
    # Reuse the unused UV buffer for a smaller RGBA8 vertex stream.
    # Don't add vertices, a draw, a shader variant or an external map.
    g = Glb(path)
    assert not g.doc.get("textures")
    changes = {}
    for i, (mesh, p) in enumerate(zip(g.doc["meshes"], g.primitives(), strict=True)):
        [spec] = mesh["primitives"]
        material = g.doc["materials"][spec["material"]]
        assert "KHR_materials_unlit" in material["extensions"]
        attrs = spec["attributes"]
        address = attrs.pop("TEXCOORD_0")
        attrs["COLOR_0"] = address
        info = g.doc["accessors"][address]
        g.doc["bufferViews"][info["bufferView"]].pop("byteStride", None)
        info.update(type="VEC4", componentType=5121, normalized=True)
        info.pop("min", None)
        info.pop("max", None)
        x, y, _z = p["POSITION"].astype(float).T * 1000.0
        nx, ny, nz = p["NORMAL"].T
        line = 0.93 * nx + 0.33 * nz
        burnish = 0.18 * bell(line, 0.56, 0.22) + 0.097 * bell(line, -0.71, 0.11)
        if i == 0:
            c = (
                0.53
                + 0.12 * ny
                + 0.165 * ease(y / 36)
                + burnish
                + 0.115 * ease((y - 110) / 5)
            )
            rgb = c[:, None] * [0.94, 0.947, 1.0]
        elif i == 3:
            rgb = (0.43 + 0.47 * ease((ny + 0.5) / 1.3))[:, None] * [0.83, 0.92, 0.95]
        else:
            c = 0.57 + 0.18 * ease(y / 71) + burnish - 0.068 * ease((-nx - 0.4) / 0.4)
            rgb = c[:, None] * ([1.0, 0.90, 0.85] if i == 1 else [1.0, 0.981, 0.926])
        colors = np.c_[np.clip(rgb, 0, 1), np.ones(len(x))]
        changes[info["bufferView"]] = np.rint(colors * 255.0).astype("u1").tobytes()
    pack(g, path, changes)


def stamp(p, role):
    q = p.copy()
    x, y, z = p.T
    if role == "cup":
        # Draw the foot inward and crease one side below the top seam.
        # Do not touch the band at 166 mm carrying the separate lid.
        fold = ease((y - 22) / 37) * ease((149 - y) / 44)
        press = bell(x - 0.063 * y, -23, 10) * ease((z - 6) / 22)
        q[:, 2] -= 2.68 * fold * press
        q[:, [0, 2]] *= (1 - 0.029 * bell(y, 4, 3.6))[:, None]
    elif role == "lid":
        r = np.hypot(x, z)
        q[:, 1] -= 1.44 * ease((45.5 - r) / 6) * ease((y - 16) / 5) * ease((12 - z) / 9)
        q[:, 1] -= 0.57 * bell(z, 31.5, 4) * ease((14 - abs(x)) / 4)
    elif role == "foam":
        # A slightly asymmetric drop, round base and stretched upper pole.
        width = 1 - 0.20 * ease((y + 14) / 48) + 0.073 * ease((22 - y) / 26)
        q[:, 0] = x * width + 4.3 * ease((y - 13) / 31)
        q[:, 2] = z * width
        q[:, 1] *= 0.89
    return q


def tint(p, role, index):
    v = p["POSITION"].astype(float) * 1000.0
    x, y, z = v.T
    c = p["COLOR_0"][:, :3].astype(float)
    n = p["NORMAL"]
    r = np.hypot(x, z)
    if role == "cup":
        if index == 0:
            # Narrow vertical paper overlap, subtle compression darkening.
            fold = bell(x - 0.063 * y, -23, 9) * ease((z - 6) / 22)
            seam = bell(x, 0, 2) * ease((-z - 19) / 7)
            c *= (
                0.98
                - 0.168 * fold
                - 0.124 * seam
                - 0.19 * ease((y - 147) / 20)
                - 0.161 * ease((40 - y) / 30)
            )[:, None] * [1.0, 0.967, 0.929]
        else:
            well = ease((-x * n[:, 0] - z * n[:, 2]) / 25.0)
            c *= (0.97 - 0.294 * well - 0.081 * ease((15 - y) / 6))[:, None] * [
                0.96,
                0.924,
                0.87,
            ]
    else:
        edge = bell(r, 45, 1.74) * bell(y, 18.4, 2.6)
        well = bell(z, 31, 5.0) * ease((16 - abs(x)) / 5)
        c *= (0.86 + 0.13 * edge - 0.32 * well - 0.19 * ease((6 - y) / 5))[:, None] * [
            0.90,
            0.927,
            1.0,
        ]
    p["COLOR_0"][:, :3] = np.clip(c, 0, 1)


def bounds(parts):
    points = np.vstack([p["POSITION"] for p in parts]).astype(float)
    return points.min(axis=0), points.max(axis=0)


def fit_envelope(parts, reference):
    # The drop, lid separation and splash use authored metre coordinates.
    # Keep each tier's original support planes. Fit every part with one
    # transform so the rim, can, printed band and pull tab stay registered.
    lo, hi = bounds(parts)
    start, end = bounds(Glb(reference).primitives())
    scale = (end - start) / (hi - lo)
    for part in parts:
        deform(part, lambda points: start + (points - lo) * scale)
    if not np.allclose(bounds(parts), [start, end], rtol=0, atol=1e-7):
        raise ValueError(f"Falling prop outside its animation bounds: {reference}")


def shape(a, reference):
    if a.role == "cola":
        ribbon(a)
    else:
        for i, p in enumerate(a.parts):
            deform(p, lambda v: stamp(v * 1000, a.role) * 0.001)
            if a.role != "foam":
                tint(p, a.role, i)
    if a.role != "cup":
        fit_envelope(a.parts, reference)
