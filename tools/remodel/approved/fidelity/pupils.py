"""Temple volume, ruffled hair, lip alignment and plait of the classmates."""

import numpy as np

from atelier.core import band, reshape
from finish_mesh import bell, ease, unit


def boy(x, y, z):
    axis = x - 2.7
    side = np.sign(axis)
    r = abs(axis)
    out = ease((r - 33.0) / 43.0)
    ear = out * band(y, 1523.0, 1625.0, 23.0) * bell(z, -53.0, 28.0)
    # Keep the bangs over the lid, with a broader, continuous mass
    # just forward of the ears. Round off the narrow shelf at the nape.
    high = ease((y - 1560.0) / 88.0)
    dx = side * out * (1.9 * high + 3.2 * bell(y, 1604.0, 23.0))
    dx += 1.35 * high * bell(y, 1624.0, 29.0)
    dx -= side * ear * (1.9 + 1.07 * bell(y, 1575.0, 19.0))
    dy = -3.1 * ear + 1.15 * bell(y, 1674.0, 25.0) * out
    dy -= 4.8 * ease((y - 1665.0) / 54.0) * (0.6 + 0.56 * bell(x, 35, 43))
    dz = -3.9 * ear
    back = ease((z + 43.0) / 83.0)
    dz -= back * (9.2 * high + 5.1 * bell(y, 1579.0, 33) + 2.2)
    dz += ease((-z - 132.0) / 55.0) * (12.1 * bell(y, 1648.0, 54.0) + 1.6 * high)
    # Eye line and crooked bite. Move the cornea, lid and socket in
    # one field, with a separate throat-facing plane beneath the chin.
    centre = ease((-z - 86.0) / 51.0) * ease((62.0 - r) / 21.0)
    dx += 0.64 * centre * bell(y, 1580.0, 17.0)
    dx += (
        side
        * out
        * bell(z, -108.0, 39.0)
        * (2.8 * bell(y, 1513.0, 22.0) - 2.6 * bell(y, 1555.0, 18.0))
    )
    dy -= 1.77 * centre * bell(y, 1545.0, 11.0) * bell(axis, 0.0, 22.0)
    dy -= 0.81 * centre * bell(y, 1511.0, 10.0)
    dz -= 1.52 * centre * bell(y, 1543.0, 13.0)
    dz += ease((-z - 78) / 53.0) * bell(y, 1484.0, 19.0) * 2.7
    return dx, dy, dz


def girl(x, y, z):
    side = np.sign(x - 0.5)
    r = abs(x - 0.5)
    out = ease((r - 47.0) / 29.0)
    high = ease((y - 1582.0) / 64.0)
    dx = side * out * (4.5 * high - 1.86 * bell(y, 1570.0, 21.0))
    dx -= (
        side
        * ease((r - 21.0) / 44.0)
        * bell(y, 1535.0, 25.0)
        * bell(z, -76.0, 43.0)
        * 1.4
    )
    dx += side * bell(x, 0, 49) * bell(y, 1564.0, 19) * ease((-z - 63.0) / 32.0) * 1.86
    dx += 1.14 * ease((x - 12) / 34) * bell(y, 1564.0, 24) * ease((-z - 76.0) / 38)
    dy = -2.48 * high * ease((y - 1652.0) / 53.0)
    dy -= 0.97 * bell(y, 1497.0, 21.0) * ease((-z - 65.0) / 36.0)
    ear = out * bell(y, 1561.0, 32.0) * bell(z, -19.0, 26.0)
    dy += 2.1 * ear
    dz = -5.9 * ease((z + 4.0) / 69.0) * ease((y - 1520.0) / 76.0)
    dz += ease((-z - 81.0) / 55.0) * (
        6.9 * bell(y, 1575.0, 39.0) - 2.8 * bell(y, 1641.0, 14.0)
    )
    dz -= 4.3 * bell(y, 1548.0, 9.0) * ease((-z - 115.0) / 21.0)
    dz += 2.0 * bell(y, 1526.0, 13.0) * ease((-z - 90.0) / 35.0)
    dz += 1.75 * ear
    # The diagonally raised corner, lips, enamel and lining use
    # a single smooth deformation. Keep the crease below the nose.
    bite = bell(y, 1503.0, 13.0) * ease((-z - 71.0) / 28.0)
    dy += bite * (1.14 * bell(x, 7.0, 11.0) - 1.73 * bell(x, -18.0, 9.0))
    dx -= bite * (0.96 * bell(x, -24.0, 10.0) + 0.42 * bell(x, 6.0, 11.0))
    return dx, dy, dz


def fringe(actor):
    """Re-form the four groups from their actual centreline tangents."""
    from meshutil import vertex_normals
    from pupils.parts import piece

    from .guides import fit

    p = actor.by_name("R05_Fringe")
    pos = p["POSITION"].astype(float) * 1000
    _, cap, faces, *_ = piece(actor, "Skin", 3164)
    proxy = {
        "POSITION": cap * 0.001,
        "NORMAL": vertex_normals(cap, faces),
        "indices": faces,
    }
    start = 0
    paths = []
    lift = []
    use = []
    for group, (count, n) in enumerate(((175, 8), (69, 8), (96, 9), (28, 7))):
        old = pos[start : start + count * n * 4].reshape(count, n, 4, 3)
        start += count * n * 4
        q = old.mean(2)
        radial = unit(q - [1.0, 1606.0, -65.0])
        x, y, z = q.transpose(2, 0, 1)
        i = np.arange(count)[:, None]
        t = np.linspace(0.0, 1.0, n)[None, :]
        arch = np.sin(t * np.pi)
        progress = ease((t - 0.08) / 0.84)
        tag = i * 1.741 + 0.6 * group
        fan = np.sin(5.0 * t + 0.89 * tag) + 0.31 * np.sin(9.3 * t + tag)
        drift = np.sin(0.357 * i + group) + 0.33 * np.cos(1.45 * i)
        amount = arch * (0.95 + 1.61 * drift + 0.91 * fan)
        shift = radial * amount[:, :, None]
        shift[:, :, 0] += progress * (1.6 * fan + drift)
        if group == 2:
            # Keep the points over the eyes, use broad overlapping
            # tufts closer to the roots and break the comb-like edge.
            shift[:, :, 0] += arch * (3.25 * np.sin(0.261 * i) + 2.45 * fan)
            shift[:, :, 1] += progress * (1.73 + 1.41 * np.sin(0.56 * i) + 1.27 * fan)
            shift[:, :, 2] += progress * (3.7 + 1.47 * drift)
        elif group == 3:
            shift[:, :, 0] += np.sign(x) * progress * (2.1 + 1.3 * drift)
            shift[:, :, 1] += progress * (-4.6 + 3.2 * drift)
            shift[:, :, 2] += progress * (2.7 * fan - 1.4)
        else:
            shift[:, :, 0] += arch * (1.4 * fan + 2.1 * np.cos(tag))
            shift[:, :, 2] += ease((z + 17.0) / 42.0) * progress * 1.9 * fan
            shift[:, :, 1] += arch * (1.4 + 0.79 * drift)
        scale = arch * (0.12 + 0.094 * drift)
        if group == 2:
            scale += 0.16 * progress
        old += shift[:, :, None, :] + (old - q[:, :, None, :]) * scale[:, :, None, None]
        # Pack the variable length sections into a single Blender
        # query. Never relax a tangent into the adjacent guide.
        paths.append(np.pad(old, ((0, 0), (0, 9 - n), (0, 0), (0, 0)), mode="edge"))
        use.append(np.pad((t > 0.01) & (t < 0.99) & (y > 1607.0), ((0, 0), (0, 9 - n))))
        lift.append(np.pad(arch * (1.4 + 0.93 * drift), ((0, 0), (0, 9 - n))))
    if start != len(pos):
        raise ValueError("Unexpected R05 male fringe")
    moved = fit(
        proxy, np.concatenate(paths), np.concatenate(use), np.concatenate(lift), 3.35
    )
    offset = 0
    for index, (group, rows) in enumerate(
        zip((175, 69, 96, 28), (8, 8, 9, 7), strict=True)
    ):
        paths[index] = moved[offset : offset + group, :rows].reshape(-1, 3)
        offset += group
    reshape(p, np.concatenate(paths), 0.35)


def plait(actor):
    wisps = actor.by_name("R05_Wisps")
    v = wisps["POSITION"].astype(float) * 1000
    section = v[3278:].reshape(128, 17, 4, 3)
    c = section.mean(2)
    _x, y, z = c.transpose(2, 0, 1)
    t = np.linspace(0.0, 1.0, 17)[None, :]
    i = np.arange(128)[:, None]
    wave = np.sin(i * 1.83 + t * 5.1) + 0.68 * np.sin(t * 9 + 0.34 * i)
    arch = np.sin(t * np.pi)
    amount = arch * (1.32 * wave + 0.68 * np.sin(0.54 * i) + 1.2)
    n = unit(c - [0.0, 1580.0, -36.0])
    shift = n * amount[:, :, None]
    shift[:, :, 1] += arch * (1.8 * wave + 1.55 * bell(y, 1636.0, 33.0))
    shift[:, :, 2] -= arch * ease((z + 53.0) / 110.0) * (1.6 + 0.61 * wave)
    section += shift[:, :, None, :]
    reshape(wisps, v, 0.38)
    # The lower section continues to fall across her left shoulder.
    # Tuck the return curve at the nape, do not move the tie alone.
    braid = actor.by_name("R05_Braid")
    v = braid["POSITION"].astype(float) * 1000
    _, y, z = v.copy().T
    neck = bell(y, 1515.0, 31.0) * ease((z + 42.0) / 97.0)
    v[:, 0] += 3.7 * neck
    v[:, 2] += 2.5 * neck
    v[:, 1] -= neck * 4.9
    reshape(braid, v, 0.41)
    p = actor.by_name("R05_Flyaways")
    v = p["POSITION"].astype(float) * 1000
    for s, idx in ((-1, 0), (1, 2856)):
        for count, rows in ((28, 18), (14, 15)):
            q = v[idx : idx + count * rows * 4].reshape(count, rows, 4, 3)
            idx += count * rows * 4
            c = q.mean(2)
            _x, y, z = c.transpose(2, 0, 1)
            i = np.arange(count)[:, None]
            u = np.linspace(0.0, 1.0, rows)[None, :]
            arch = np.sin(np.pi * u)
            arc = np.sin(i * 1.8 + u * 4.3) + 0.61 * np.sin(1.16 * i + 6.2 * u)
            tip = ease((u - 0.28) / 0.72)
            outer = rows == 15
            delta = np.zeros_like(c)
            if outer:
                delta[:, :, 0] += s * (0.78 * arc * arch + 1.14 * tip)
                delta[:, :, 1] += tip * (2.5 * arc - 2.1)
            else:
                delta[:, :, 0] += s * (1.27 * arc * arch - 0.71 * tip)
                delta[:, :, 1] += tip * (2.9 * arc - 3.7)
            delta[:, :, 2] += arch * 1.54 * arc
            # Alternate fine strands and coherent bundles instead of
            # a V-shaped curtain of individual black wires.
            scale = (0.42 * np.sin(i * 4.16) - 0.18) * arch
            q += delta[:, :, None, :] + scale[:, :, None, None] * (q - c[:, :, None, :])
    from pathlib import Path
    from tempfile import TemporaryDirectory

    from atelier.audit import CAST, SOURCE, original
    from glbio import Glb

    with TemporaryDirectory() as tmp:
        source = original(SOURCE, CAST / "class_girl.glb", Path(tmp))
        keep_profile(Glb(source), actor.g, p, v)


def lining(actor):
    """Separate lip occlusion, enamel and the dark oral lining."""
    from io import BytesIO

    from PIL import Image

    index = actor.source(actor.by_name("teeth_base"))
    raw = actor.g.image_bytes(index)
    image = np.asarray(Image.open(BytesIO(raw)))
    y, x = np.indices(image.shape[:2])
    rgb = image.astype(float)
    if actor.role == "class_girl":
        if image.shape[:2] != (257, 362):
            raise ValueError("R05 female dentition layout")
        # Ease the contact shadow inside the mouth. Retain the
        # noticeably darker gum line, patina and shading of each tooth.
        enamel = y < 186
        curve = (y % 92) / 92.0
        glow = bell(curve, 0.51, 0.41) * bell(x, 171, 176)
        uplift = np.where(enamel, 5.3 * glow, 10.5)
        rgb = rgb * np.where(enamel, 0.92, 0.83)[:, :, None] + uplift[:, :, None]
        rgb[:, :, 0] += 1.9 * glow
        lower = np.interp(
            x, np.arange(7) * 51.0 + 25.0, [-2.0, -6.0, -8.0, 2.0, 13.0, 21.0, 18.0]
        )
        rgb += np.where(y < 92, 0.0, np.where(enamel, lower, 0.0))[:, :, None]
        rgb += np.where(enamel[:, :, None], [1.0, -1.0, -1.0], [0.8, 6.0, 5.0])
    else:
        if image.shape[:2] != (192, 272):
            raise ValueError("R05 male dentition layout")
        # Keep the chip and the two dark interstices.
        rgb = rgb * 0.971 + [1.4, 1.3, 1.1]
    for step in (1.0, 1.16, 1.41, 1.74, 2.0):
        io = BytesIO()
        data = np.rint(step * np.rint(rgb / step)).clip(0, 255).astype(np.uint8)
        Image.fromarray(data).save(io, format="PNG", optimize=True)
        if io.tell() + 24 <= len(raw):
            actor.changes[actor.doc["images"][index]["bufferView"]] = io.getvalue()
            return
    raise ValueError("R05 dentition budget")


def keep_profile(guide, baseline, part, candidate):
    """Conserve the original winding at the tiny tips of the tresses."""
    from scipy.sparse.csgraph import connected_components

    from meshutil import adjacency

    p = next(s for s in guide.primitives() if s["material"] == part["material"])
    v = p["POSITION"].astype(float) * 1000.0
    if not np.array_equal(p["indices"], part["indices"]):
        raise ValueError("R05 tip layout")
    f = part["indices"]
    _, groups = connected_components(adjacency(f, len(v)))
    ref = next(s for s in baseline.primitives() if s["material"] == part["material"])
    fixed = ref["POSITION"].astype(float) * 1000.0

    def direction(q):
        a, b, c = q[f].transpose(1, 0, 2)
        return unit(np.cross(b - a, c - a))

    original = direction(v)
    threshold = np.minimum(0.12, 0.65 * np.sum(direction(fixed) * original, axis=1))
    if threshold.min() <= 0:
        raise ValueError("Invalid base strand orientation")
    # Each tip can be only a few micrometres across. Fade the whole
    # strand as a unit rather than pinching its last ring to a point.
    for _ in range(16):
        bad = (direction(candidate) * original).sum(1) < threshold
        if not bad.any():
            reshape(part, candidate, 0.37)
            return
        affected = np.isin(groups, groups[f[bad, 0]])
        candidate[affected] += 0.34 * (fixed[affected] - candidate[affected])
    raise ValueError("Unable to preserve R05 tip winding")


def throat(actor):
    # Shape the shirt opening and neck together. The collar should
    # follow a U below the jaw, without a flare below the earlobes.
    from finish_mesh import deform

    def surface(p):
        x, y, z = (p * 1e3).T
        r = abs(x - 2.0)
        zone = band(y, 1398.0, 1498.0, 55.0) * ease((126.0 - r) / 52.0)
        forward = ease((-z + 33.0) / 93.0)
        taper = bell(y, 1457.0, 26.0) * ease((r - 14.0) / 36.0)
        dx = -np.sign(x - 2.0) * taper * zone * (4.8 + 5.6 * forward)
        dy = zone * (
            1.3 * ease((r - 33.0) / 40.0)
            - 2.7 * forward * bell(y, 1422.0, 25.0) * bell(r, 23.0, 19.0)
        )
        dy += (
            8.1
            * band(y, 1439.0, 1541.0, 43.0)
            * ease((x - 55.0) / 39.0)
            * ease((153.0 - x) / 54.0)
        )
        stand = (
            bell(y, 1489.0, 47.0) * ease((r - 34.0) / 19.0) * ease((104.0 - r) / 31.0)
        )
        stand *= ease((z + 83.0) / 39.0) * ease((67.0 - z) / 61.0)
        dy += 12.2 * stand * ease((y - 1426.0) / 62.0)
        return p + np.column_stack([dx, dy, dx * 0.0]) * 0.001

    for part in actor.parts:
        if part["POSITION"][:, 1].min() < 1.50 and part["POSITION"][:, 1].max() > 1.39:
            deform(part, surface)


def trousers(actor):
    from finish_mesh import deform

    def shape(p):
        q = p.copy()
        x, y, z = (p * 1e3).T
        sign = np.sign(x)
        radius = np.abs(x)
        left = ease((-x + 12.0) / 24.0)
        inside = ease((124.0 - radius) / 69.0)
        leg = band(y, 203.0, 758.0, 95.0)
        if actor.role == "class_boy":
            front = bell(y, 293.0, 96.0)
            hem = bell(y, 327.0, 163.0)
            dx = -(1.0 - inside) * (3.8 + 2.9 * hem) * (1.0 - left)
            dx += left * (
                inside * 3.4 * front + (1.0 - inside) * 4.0 * bell(y, 448.0, 72.0)
            )
            dx -= (
                sign
                * inside
                * (3.1 * bell(y, 368.0, 53.0) + 3.8 * bell(y, 688.0, 77.0))
            )
            dz = 3.7 * front * ease((-z + 16.0) / 79.0)
        else:
            knee = bell(y, 414.0, 122.0)
            thigh = bell(y, 682.0, 64.0)
            dx = -sign * (
                (1.0 - inside) * (4.8 * knee - 4.1 * thigh)
                + inside * (5.0 * thigh + 3.5 * bell(y, 533.0, 93.0))
            )
            dz = (ease((z + 57.0) / 73.0) * 15.8 - 8.3) * ease((y - 286.0) / 105.0)
            dz += ease(z / 53.0) * 5.3 * bell(y, 636.0, 88.0)
        # The back of the thigh rests on the chair, even when
        # typing. Retain the full support patch with a soft border.
        contact = ease((y - 493.0) / 121.0) * ease((z + 12.0) / 39.0)
        dz *= 1.0 - contact
        dx *= 1.0 - contact
        q[:, 0] += leg * dx * 0.001
        q[:, 2] += leg * dz * 0.001
        return q

    deform(actor.parts[2], shape)


def complexion(role, points, normal, base, delta, stage, skin):
    x, y, z = points.T
    female = role == "class_girl"
    y0 = 1560.0 if female else 1576.0
    z0 = -18.0 if female else -55.0
    r = abs(x - (0.5 if female else 2.7))
    u = z - z0
    h = y - y0
    drift = u - 0.09 * h
    radius = np.hypot(drift / (14.0 if female else 16.0), h / 24.0)
    plane = skin * band(h, -109.0, 36.0, 26.0) * ease((r - 35.0) / 24.0)
    angle = ease((normal[:, 2] + 0.59) / 0.46)
    side = plane * band(u, -65.0, 51.0, 26.0) * angle
    ear = plane * ease((1.28 - radius) / 0.46)
    depth = bell(u, 1.0, 6.0) * bell(h, -3.0, 8.0)
    rim = bell(radius, 0.78, 0.17)
    folds = bell(drift, 3.0, 3.8) * bell(h, 7.0, 9.0)
    bright = 22.0 * rim + 13.5 * folds - 27.0 * depth - 7.0 * ease(h / 25.0)
    tone = np.array([78.0, 63.0, 60.0]) + bright[:, None]
    # Reconcile the two projections at the hinge of the jaw. The
    # dark temple is shadowed but should not leave a rectangular step.
    grade = bell(u, -28.0, 43.0) * bell(h, -19.0, 23.0) * 13.0
    grade += (
        6.0 * normal[:, 1] - 12.0 * bell(h, -71.0, 19.0) - 14.0 * ease((h + 1.0) / 22.0)
    )
    grade += 9.0 * bell(u, 22.0, 17.0) * bell(h, -56.0, 22.0)
    hue = np.array([79.0, 70.0, 69.0]) + grade[:, None]
    body = base + delta
    flat = side * (1.0 - ear) * np.where(x < 0.0, 0.37 / (1.0 + stage), 0.56)
    body += flat[:, None] * (hue - body)
    body += (ear * np.where(x < 0.0, 0.57 / (1.0 + stage), 0.53))[:, None] * (
        tone - body
    )
    # A cooler reflected edge above each ear and a few strands
    # emerge from the roots. Keep the scars on the cheek unaltered.
    shadow = plane * band(u, -65.0, 38.0, 25.0) * ease((h - 3.0) / 23.0) * (1.0 - ear)
    tuft = 2.5 * np.sin(0.93 * u + 0.37 * h) + 2.8 * np.sin(0.35 * u - 0.22 * h)
    shade = np.array([18.0, 17.0, 22.0]) + tuft[:, None]
    body += (shadow * 0.46 / (1.0 + stage))[:, None] * (shade - body)
    # Occluded side plane and lower jaw. Fade out the lighting residual
    # before it reaches a glancing angle, maintaining the cold diffuse
    # colour of each character below the ear.
    s = normal[:, 0] * np.sign(x)
    outer = ease((r - 27.0) / 27.0) * ease((s - 0.14) / 0.55)
    outer *= (
        band(h, -134.0, 18.0, 36.0) * band(u, -103.0, 82.0, 32.0) * skin * (1.0 - ear)
    )
    near = ease((normal[:, 2] + 0.86) / 0.49)
    outer *= near
    exposed = outer * np.where(x > 0.0, 0.88, 0.52)
    light = bell(h, -22.0, 20.0) * bell(u, -47.0, 29.0) * 9.0
    light += 6.4 * normal[:, 1] - 7.8 * bell(h, -57.0, 21.0) * bell(u, -31.0, 28.0)
    light -= 6.8 * ease((h + 19.0) / 23.0) * ease((-u - 38.0) / 24.0)
    lit = np.array([78.5, 68.7, 67.4]) + light[:, None]
    # Avoid a smooth mask: retain mottling, but do not retain the
    # blackboard and shirt colours that meet behind the jaw in R05.
    stain = ease((np.abs(body - lit).max(1) - 13.0) / 18.0)
    body += (exposed * (0.55 + 0.45 * stain))[:, None] * (lit - body)
    neck = (
        band(y, 1418.0, 1537.0, 43.0)
        * band(u, -86.0, 112.0, 52.0)
        * skin
        * ease((r - 7.0) / 24.0)
    )
    neckline = (
        np.array([76.0, 67.0, 65.0])
        + (
            -7.0 * bell(h, -95.0, 34.0)
            - 9.0 * ease((-u - 21.0) / 43.0)
            + 4.0 * normal[:, 1]
        )[:, None]
    )
    body += (neck * (0.32 + 0.61 * stain))[:, None] * (neckline - body)
    if not female:
        # The front of the neck slopes out of shadow above the shirt.
        # Hold its grain through subsequent fits. Connecting the jaw
        # to a flat paint swatch leaves a visible seam under the ear.
        apron = ease((1494.0 - y) / 31.0) * skin * band(y, 1360, 1500, 48)
        apron *= ease((-z + 26.0) / 65.0) * ease((93.0 - r) / 41.0)
        light = 7.2 * bell(x, 6.0, 17.0) + 3.7 * normal[:, 1]
        light += 29.0 * ease((1465.0 - y) / 44.0)
        light += 1.85 * bell(y, 1441.0, 13.0) * np.sin(0.047 * x + 0.17 * y)
        light -= 12.0 * bell(r, 43.0, 8.0)
        warm = np.array([76.0, 70.0, 68.0]) + light[:, None]
        adjusted = base + 0.28 * delta + (warm - base) * (0.49 / (1 + stage))
        body += apron[:, None] * (adjusted - body)
    return body - base
