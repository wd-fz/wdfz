"""Bake local occlusion into existing glTF vertex colours. No global light direction."""

import numpy as np
from finish_mesh import ease
from glbio import COMP, Glb


def visibility(parts):
    from boy.raster import zbuffer

    # Each mesh has its own local coordinate frame. Never bake the cars,
    # office or key sets as one large pile of overlapping source meshes.
    length = np.array([len(p["POSITION"]) for p in parts])
    offset = np.cumsum(length) - length
    v = np.vstack([p["POSITION"] for p in parts]).astype(float)
    normals = np.vstack([p.get("NORMAL", np.zeros_like(p["POSITION"])) for p in parts])
    indices = np.vstack([p["indices"] + start for start, p in zip(offset, parts, strict=True)])
    center = (v.max(0) + v.min(0)) * 0.5
    width = np.linalg.norm(np.ptp(v, axis=0))
    if not width > 0:
        raise ValueError("Empty mesh bounds")
    side = 512 if len(v) > 2400 else 240
    radius = min(0.46, width * 0.31)
    scale = (side - 4) / width
    block = np.zeros(len(v))
    weight = np.zeros(len(v))
    v -= center
    # Uniform antipodal pairs. Accept only blockers past the texel footprint.
    for j in range(10):
        a = j * np.pi * (3.0 - np.sqrt(5.0))
        y = (j + 0.5) / 10
        xz = np.sqrt(1.0 - y * y)
        d = np.array([xz * np.cos(a), y, xz * np.sin(a)])
        right = np.array([-np.sin(a), 0, np.cos(a)])
        plane = v @ np.column_stack((right, np.cross(d, right))) * scale + side * 0.5
        ix, iy = plane.astype(int).T
        for sign in (-1.0, 1.0):
            depth = v @ (d * sign)
            zb, _, _ = zbuffer(plane, depth, indices, (side, side))
            dist = depth - zb[iy, ix]
            incidence = np.maximum(0, normals @ (-d * sign))
            weight += incidence
            block += incidence * ease((dist * scale - 1.4) / 2.0) * ease((radius - dist) / radius)
    ao = 1.0 - 0.43 * block / np.maximum(weight, 1.0e-7)
    # Duplicated UV seams get a single value, even on flat-shaded cuts.
    _, k = np.unique(np.round(v, 6), return_inverse=True, axis=0)
    k = k.ravel()
    ao = (np.bincount(k, weights=ao) / np.bincount(k))[k]
    return np.split(ao, np.cumsum(length)[:-1])


def finish(path):
    mesh = Glb(path)
    blob = bytearray(path.read_bytes())
    offset = 20 + int.from_bytes(blob[12:16], "little") + 8
    original = mesh.primitives()
    cursor = 0
    seen = set()
    for item in mesh.doc["meshes"]:
        specs = item["primitives"]
        parts = original[cursor : cursor + len(specs)]
        cursor += len(parts)
        if not any("COLOR_0" in p for p in parts):
            continue
        for spec, p, ambient in zip(specs, parts, visibility(parts), strict=True):
            idx = spec["attributes"].get("COLOR_0")
            if idx is None or idx in seen:
                continue
            seen.add(idx)
            if "emit" in p["material"] or "winSky" in p["material"]:
                continue
            a = mesh.doc["accessors"][idx]
            view = mesh.doc["bufferViews"][a["bufferView"]]
            dtype = np.dtype(COMP[a["componentType"]])
            size = dtype.itemsize
            src = p["COLOR_0"]
            start = offset + view.get("byteOffset", 0) + a.get("byteOffset", 0)
            rgba = np.ndarray(
                src.shape, dtype, blob, start, (view.get("byteStride", src.shape[1] * size), size)
            )
            ink = src[:, :3] * ambient[:, None]
            if a.get("normalized"):
                ink = np.rint(ink * np.iinfo(dtype).max)
            rgba[:, :3] = ink
    if seen:
        path.write_bytes(blob)
        after = Glb(path)
        for i in range(len(mesh.doc["accessors"])):
            x, y = mesh.accessor(i), after.accessor(i)
            if i in seen:
                if (
                    not np.array_equal(x[:, 3:], y[:, 3:])
                    or not np.isfinite(y).all()
                    or y.min() < 0
                    or y.max() > 1
                ):
                    raise ValueError(f"Invalid vertex tint in {path}")
            elif not np.array_equal(x, y):
                raise ValueError(f"Accessor overlap in {path}")
