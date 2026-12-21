"""Object-space details for the campus props, in mm. No new surfaces or LODs."""

import numpy as np
from finish_mesh import bell, deform, ease
from rotation_parts import weighted


def cover(p, low):
    """Keep the rolled edge under the seal. Crown the centre over both cups."""
    x, y, z = p.T
    r = abs(z)
    stations = [259, 301, 342, 404, 447, 488, 529, 573, 613, 654, 682, 723, 766, 789, 810, 832]
    bottom = np.interp(
        r,
        stations,
        [608, 580, 566, 560, 557, 558, 559, 561, 565, 568, 575, 590, 616, 639, 667, 705],
    )
    top = np.interp(
        r,
        stations,
        [616, 645, 656, 670, 679, 689, 699, 705, 711, 716, 721, 733, 740, 740, 736, 710],
    )
    u = (y - bottom) / np.maximum(10.0, top - bottom)
    inset = (
        ease((u - 0.08) / 0.32)
        * ease((0.92 - u) / 0.32)
        * ease((r - 270) / 120)
        * ease((823 - r) / 85)
    )
    # Blown glass with shallow pressed vertical flutes. The outer corner
    # follows the swept wing, so use the local normal of the housing.
    sweep = ease((r - 430) / 420) * 1.21
    pitch = 74.0 if low else 42.0
    ribs = np.sin(2 * np.pi * (r + 0.115 * y) / pitch)
    crown = inset * (6.3 + 1.25 * ribs + 1.8 * bell(r, 464, 124))
    return p + np.column_stack(
        [np.cos(sweep) * crown, np.zeros_like(x), np.sign(z) * np.sin(sweep) * crown]
    )


def vehicle(p, part):
    x, y, z = p.T
    r = abs(z)
    q = p.copy()
    if part == "N01":
        # Wing pocket follows the rising headlamp. The coarser low tier
        # needs the whole 21 mm to clear the stamped backing plate.
        angle = 0.88 * ease((r - 390) / 380)
        pocket = (
            21.25
            * ease((x - 1420) / 140)
            * ease((r - 380) / 230)
            * bell(y + 0.38 * (x - 1780), 651, 98)
        )
        q[:, 0] -= np.cos(angle) * pocket
        q[:, 2] -= np.sign(z) * np.sin(angle) * pocket
    if part in ("K06", "L02"):
        # Two nonparallel optical axes per side. The flared metal cups
        # stay on their original flange. Set each filament deeper into the bowl.
        for cx, cy, cz, angle in [(1915, 621, 461, 0.107), (1854, 652, 690, 0.612)]:
            ca, sa = np.cos(angle), np.sin(angle)
            across = (r - cz) * ca - (x - cx) * sa
            depth = (r - cz) * sa + (x - cx) * ca
            rho = np.hypot(across * 0.91, y - cy)
            mask = ease((40 - abs(depth)) / 14) * ease((49 - rho) / 25)
            # Preserve the socket at the optical centre of each bulb.
            recess = -4.1 * mask * (1.0 - 0.46 * bell(rho, 0, 10))
            q[:, 0] += ca * recess
            q[:, 2] += np.sign(z) * sa * recess
    if part == "N04":
        # Ease the tyre's outer shoulder into its sidewall without changing
        # the contact patch, wheel centres or tread diameter.
        radius = np.hypot(x - np.where(x < 0, -1200, 1240), y - 320)
        q[:, 2] += np.sign(z) * 2.7 * bell(radius, 255, 37) * ease((r - 793) / 39) * ease(y / 55)
    return q


def cans(p, falling=False):
    x, y, z = p.T
    # The lip, bottom, and pull tab are still round. Roll one shallow crease
    # into the upper wall rather than flattening the whole circumference.
    mask = ease((y - 15) / 18) * ease((108 - y) / 12)
    crease = bell(y + z * 0.48, 79, 11) * bell(x, 18, 22) * bell(z, 18, 23)
    dip = (6.2 if falling else 9.35) * mask * crease
    q = p.copy()
    q[:, 0] -= dip
    q[:, 2] -= dip * 0.74
    # Pinch the opposite wall into the crease without denting the foot.
    fold = bell(y - 0.32 * x, 73, 10) * mask
    q[:, 0] *= 1.0 - 0.108 * fold
    q[:, 2] *= 1.0 - 0.191 * fold
    # A knocked can has a tilted rim. Translate the pull tab with the lid.
    raised = ease((y - 57) / 51)
    q[:, 0] -= 3.8 * raised
    q[:, 1] -= raised * (5.2 + 0.158 * x)
    q[:, 2] += raised * 2.7
    return q


def goods(p, name):
    x, y, z = p.T
    q = p.copy()
    if name == "can":
        return cans(p)
    if name == "bottle":
        # Compress the band immediately above the moulded foot.
        band = bell(y, 34, 6) + 0.68 * bell(y, 51, 5) + 0.52 * bell(y, 70, 5)
        q[:, [0, 2]] *= 1.0 - 0.052 * band[:, None]
    elif name in ("archivekey", "broadcastkey", "roomkey", "key"):
        q[:, 1] += 0.43 * bell(x, -33, 14) * ease((y - 4) / 2)
    elif name == "battery":
        q[:, [0, 1]] = [0, 13] + (p[:, [0, 1]] - [0, 13]) * (1.0 - 0.039 * bell(z, 21, 3)[:, None])
    elif name == "brolly":
        fold = bell(z, 69, 105) * np.sin(z * 0.063 + x * 0.08)
        q[:, 1] += 0.99 * fold * ease(y / 25)
        q[:, 0] += 0.86 * fold
    elif name in ("map", "notebook", "envelope", "memo", "leave", "hw", "atlas") or name.startswith(
        "notice"
    ):
        # Slight curl at the exposed corner. Keep the centre and the grasp flat.
        q[:, 1] += 2.7 * ease((x - 28) / 53) * ease((z - 16) / 64) * ease(y / 4)
    elif name == "snack":
        q[:, 1] += 1.15 * ease((abs(x) - 29) / 27) * np.sin(z * 0.29 + x * 0.07) * ease(y / 5)
    elif name in ("elixir", "vial"):
        q[:, [0, 2]] *= 1.0 - 0.034 * bell(y, 52, 8)[:, None]
    return q


def fixture(p, name):
    x, y, z = p.T
    q = p.copy()
    if name == "clock_cover":
        q[:, 2] += 2.52 * ease((186 - np.hypot(x, y)) / 152)
    elif name == "anniversary_cloth":
        # Hang from the upper eyelets. Let the bottom arc between fixings.
        end = ease((6470 - abs(x)) / 920) * ease((486 - y) / 920)
        q[:, 2] += end * (21 * np.sin(0.0051 * x + 0.0008 * y) + 8 * np.cos(0.0082 * x - 0.002 * y))
        q[:, 1] -= end * 25
    elif name == "rain_ripple":
        q[:, 1] *= 1.0 + 0.14 * np.sin(0.15 * x + 0.09 * z)
    elif name.startswith("paper_sample"):
        q[:, 2] += 2.6 * ease((x - 36) / 69) * ease((-y - 32) / 87)
    return q


def falling(p, name):
    x, y, z = p.T
    q = p.copy()
    if name == "cola":
        return cans(p, True)
    if name == "cup":
        dent = bell(x, -19, 20) * bell(y + z * 0.27, 104, 31) * bell(z, 32, 22)
        q[:, 2] -= 2.82 * dent
        q[:, 0] += dent
    elif name == "lid":
        band = bell(np.hypot(x, z), 36, 6)
        q[:, 1] += 1.24 * band * ease(y / 6)
    elif name == "foam":
        q[:, 0] += 1.86 * np.sin(0.054 * y + 0.035 * z)
        q[:, 1] += 1.17 * np.sin(0.066 * x - 0.045 * z)
    return q


def fit(model, rel):
    # The node name, not the GLB mesh name, is the catalogue identifier.
    names = {n["mesh"]: n["name"] for n in model.doc["nodes"] if "mesh" in n}
    count = 0
    for i, mesh in enumerate(model.doc["meshes"]):
        name = names[i]
        pieces = model.parts[count : count + len(mesh["primitives"])]
        for _ in mesh["primitives"]:
            part = model.parts[count]
            count += 1
            code = part["material"].removeprefix("Finish_")

            def warp(pos):
                p = pos * 1000
                if name in ("sedan", "sedan_low"):
                    return vehicle(p, code) * 0.001
                if rel.stem == "school_objects":
                    return goods(p, name) * 0.001
                if rel.stem == "school_fixtures":
                    return fixture(p, name) * 0.001
                if "falling" in rel.parts:
                    return falling(p, rel.stem) * 0.001
                return pos

            if code == "N09" and name in ("sedan", "sedan_low"):
                trim = next(c for c in pieces if c["material"] == "Finish_N02")
                seat_glass(part, name == "sedan_low", trim)
            else:
                deform(part, warp)
            # Only normals sharing a smooth fan change on supporting
            # geometry, including frames, chair pads, vents and guard rails.
            if "NORMAL" in part:
                weighted(part, 0.35 if code in ("N04", "K06", "K01") else 0.22)
    assert count == len(model.parts)


def fit_edge(edge, trim, side):
    """Set a 0.55 mm seam against the actual trim triangles, at both LODs."""
    from trimesh.triangles import closest_point

    faces = trim["POSITION"][trim["indices"]].astype(float) * 1000
    faces = faces[
        (faces[:, :, 0].max(1) > 1610)
        & (faces[:, :, 1].max(1) > 536)
        & ((faces[:, :, 2] * side).max(1) > 210)
    ]
    for p in edge:
        # Only the immediate vicinity of each lip can be the nearest face.
        q = faces[((faces.min(1) < p + 5) & (faces.max(1) > p - 5)).all(1)]
        if not len(q):
            raise ValueError("missing rubber trim")
        nearest = closest_point(q, np.broadcast_to(p, (len(q), 3)))
        dist = np.linalg.norm(nearest - p, axis=1)
        i = np.argmin(dist)
        if not 0.55 < dist[i] < 3.0:
            raise ValueError("unexpected rubber channel")
        p[:] = nearest[i] + 0.55 * (p - nearest[i]) / dist[i]


def seat_glass(part, low, trim):
    # Every strip has four height samples. Keep the seam duplicates together
    # and register the cover on the OUTSIDE of the rubber channel.
    v = part["POSITION"]
    points, inv = np.unique(v.astype(float) * 1000, axis=0, return_inverse=True)
    mounted = points.copy()
    for side in [-1, 1]:
        ids = np.flatnonzero(points[:, 2] * side > 0)
        ids = ids[np.argsort(points[ids, 2] * side)].reshape(-1, 4)
        ids = np.take_along_axis(ids, np.argsort(points[ids, 1], axis=1), axis=1)
        w = points[ids]
        height = w[:, -1:, 1] - w[:, :1, 1]
        assert np.all(height > 0)
        sweep = 1.21 * ease((w[:, :, 2] * side - 430) / 420)
        q = cover(w.reshape(-1, 3), low).reshape(w.shape)
        q[:, :, 1] += np.minimum(3.7, height * 0.15) * [1.0, 1 / 3.0, -1 / 3.0, -1.0]
        q[0] += 1.5 * (w[1] - w[0]) / 21.0
        q[-1] += 1.5 * (w[-2] - w[-1]) / 48.0
        q[:, :, 0] += 4.0 * np.cos(sweep)
        q[:, :, 2] += side * 4.0 * np.sin(sweep)
        fit_edge(q[:, 0], trim, side)
        fit_edge(q[:, -1], trim, side)
        mounted[ids] = q
    # First transport normals through the fluting. The last offset above
    # only seats the whole panel against the existing trim.
    deform(part, lambda p: cover(p * 1000, low) * 0.001)
    v[:] = mounted[inv.ravel()] * 0.001


def shade(path):
    """Bake occlusion and finish into the original RGBA16 stream, retaining alpha."""
    from finish_mesh import Finish
    from glbio import Glb

    actor = Finish(path)
    cursor = 0
    allowed = set()
    for mesh_id, mesh in enumerate(actor.doc["meshes"]):
        name = next(n["name"] for n in actor.doc["nodes"] if n.get("mesh") == mesh_id)
        for prim in mesh["primitives"]:
            part = actor.parts[cursor]
            cursor += 1
            if "COLOR_0" not in part:
                continue
            x, y, z = (part["POSITION"].astype(float) * 1000).T
            r = abs(z)
            color = part["COLOR_0"][:, :3]
            code = part["material"].removeprefix("Finish_")
            if name in ("sedan", "sedan_low") and code in ("K06", "L02", "N09"):
                zone = (x > 1620) & (y > 537) & (r > 236)
                if not zone.any():
                    continue
                factor = np.ones_like(x)
                if code == "K06":
                    factor[zone] = 0.15
                    for cx, cy, cz, a in [(1915, 621, 461, 0.107), (1854, 652, 690, 0.612)]:
                        dx = (r - cz) * np.cos(a) - (x - cx) * np.sin(a)
                        dy = y - cy
                        d = np.hypot(dx * 0.91, dy)
                        depth = (r - cz) * np.sin(a) + (x - cx) * np.cos(a)
                        cup = zone & (d < 59) & (abs(depth) < 25)
                        angle = np.arctan2(dy, dx)
                        bevel = 0.63 + 0.34 * np.sin(6 * angle + 0.78) + 0.23 * np.cos(3 * angle)
                        socket = 0.13 + 0.87 * ease((d - 9) / 22)
                        factor[cup] = (bevel * socket + 0.43 * bell(d, 51, 4))[cup]
                    # The backing plate and the polished perimeter do not
                    # receive the same amount of light as the faceted bowl.
                    n = part["NORMAL"]
                    tint = (ease((r - 710.0) / 70.0) * ease((x - 1620.0) / 90.0))[zone, None]
                    color[zone] *= 1.0 - tint * [0.0, 0.31, 0.74]
                    factor[zone] *= 0.84 + 0.36 * np.clip(n[zone, 1] + 0.36, 0, 1)
                elif code == "N09":
                    factor[zone] = 0.58 + 0.26 * np.cos((r[zone] - 0.14 * y[zone]) * 0.15)
                else:
                    factor[zone] = 0.36
                color[:] = np.clip(color * factor[:, None], 0, 1)
            elif name == "can" and code == "K07":
                # Dark cherry lacquer above the folded shoulder.
                color[:] *= np.array([0.48, 0.16, 0.19], dtype=color.dtype)
            elif name in ("battery", "bottle") and code in ("K03", "K08"):
                color[:] *= np.array(
                    [0.95, 0.67, 0.26] if name == "battery" else [0.45, 0.54, 0.63],
                    dtype=color.dtype,
                )
            else:
                continue
            allowed.add(prim["attributes"]["COLOR_0"])
    if not allowed:
        return
    size = path.stat().st_size
    actor.save(path)
    out = Glb(path)
    if size != path.stat().st_size or actor.doc != out.doc:
        raise ValueError("palette changed GLB layout")
    for idx in range(len(out.doc["accessors"])):
        a, b = actor.g.accessor(idx), out.accessor(idx)
        if idx in allowed:
            if (
                not np.array_equal(a[:, 3], b[:, 3])
                or not np.isfinite(b).all()
                or b.min() < 0
                or b.max() > 1
            ):
                raise ValueError("invalid tint")
        elif not np.array_equal(a, b):
            raise ValueError("palette changed geometry")
