"""Wear, seams and fasteners in millimetres on R02's curved canvas pouch."""

import numpy as np

from finish_mesh import bell, ease


def box(x, y, w, h, r):
    dx, dy = abs(x) - w + r, abs(y) - h + r
    return np.hypot(np.maximum(dx, 0.0), np.maximum(dy, 0.0)) + np.minimum(np.maximum(dx, dy), 0.0) - r


def cord(d, t):
    stitch = ease((np.cos(t * 1.72) + 0.28) * 3.0)
    return (
        12.0 * bell(d, 0.9, 0.85)
        - 17.0 * bell(d, -0.55, 0.82)
        - 5.0 * bell(d, 1.9, 1.2)
        + bell(d, 3.45, 0.53) * (16.0 * stitch - 5.0)
    )


def weave(x, y):
    u = x + 0.38 * np.sin(0.072 * y + 0.18 * x)
    v = y + 0.31 * np.cos(0.194 * x - 0.04 * y)
    slub = np.sin(u * 0.272 + v * 0.039 + np.cos(v * 0.132)) * np.sin(u * 0.065 - v * 0.63)
    fiber = np.sin(5.6 * v + u * 0.63) + np.cos(u * 5.12 - v * 1.33)
    marl = np.cos(u * 1.293 - v * 0.075) * np.sin(0.603 * v + 0.51 * u) + np.sin(v * 0.238 - u * 0.338)
    return 1.1 * fiber + 1.55 * slub + 1.28 * marl


def fastener(color, x, y, layer):
    # Short tab stitched to the flap. The loose tail curls over the keeper.
    u = abs(x + 0.014 * y) - 46.0 + 0.84 * np.sin(0.047 * y + 0.081 * x)
    v = y - 3.4 + 0.007 * x
    strap = box(u - 0.017 * v, v - 3.5, 8.6, 46.0, 1.15)
    strap = np.minimum(strap, box(u, v - 42.0, 10.3, 13.0, 1.8))
    grain = weave(x * 0.85, y * 0.81)
    edge = np.minimum(8.6 - abs(u - 0.017 * v), v + 42.0)
    dark = 1.0 - 0.48 * layer * ease((4.0 - strap) / 4.0)
    color *= dark[:, None]
    value = 65.0 + grain + 6.0 * np.sin(0.143 * v) + 4.0 * np.cos(0.32 * u)
    value += 18.0 * bell(edge, 0.9, 0.72) + 7.0 * bell(edge, 2.45, 0.45) * np.cos(2.52 * v)
    value += cord(39.0 - v, u) * bell(v, 39.0, 5.0)
    value -= 26.0 * bell(v, 24.0, 1.2) + 26.0 * bell(v, -11.0, 2.4)
    hole = np.hypot(u, (v + 3.5) % 10.0 - 5.0)
    value -= 42.0 * bell(hole, 0.0, 1.25) * ease((-v - 9.0) / 3.0)
    metal = box(u, v - 2.0, 10.8, 10.0, 3.1)
    shade = ease((2.3 - metal) / 3.0) * layer
    opacity = layer * ease((0.45 - strap) / 0.9)
    color += opacity[:, None] * (value[:, None] * [1.0, 0.864, 0.72] - color)
    color *= (1.0 - 0.53 * shade)[:, None]
    d = abs(metal) - 1.32
    tongue = box(u - 0.16, v + 5.6, 1.14, 5.6, 0.79)
    d = np.minimum(d, tongue)
    d = np.minimum(d, box(u, v + 6.0, 10.1, 1.0, 0.7))
    bronze = 45.0 + 16.0 * np.cos(0.69 * u + 0.27 * v) + 7.0 * np.sin(0.56 * v) + grain
    sheen = 41.0 * bell(d, -0.81, 0.47) + 16.0 * bell(d, -1.36, 0.39)
    patina = bronze[:, None] * [1.0, 0.944, 0.826] + sheen[:, None]
    return color + (ease((0.42 - d) / 0.84) * layer)[:, None] * (patina - color)


def finish(P, _source, _normal):
    a, x, y = P[:, 3:].T
    # A shared cloth coordinate on all six charts, including both end caps.
    u = x + 0.34 * a
    v = y + 0.43 * a
    corner = ease((abs(x) - 54.0) / 24.0)
    face = ease((a - 8.0) / 11.0)
    front = face * ease((84.0 - abs(x)) / 6.0)
    side = ease((abs(x) - 76.0) / 6.0)
    flap = y - 33.0 - 3.9 * corner**3 - 0.75 * np.sin(0.053 * x)
    cover = np.minimum(flap, 78.3 - abs(x))
    lip = front * ease((cover + 0.6) / 1.2)
    light = 93.0 + weave(u, v) + 1.9 * np.sin(0.095 * u + 0.061 * v) + 1.2 * np.cos(0.295 * u - 0.087 * v)
    light += 5.4 * np.sin(0.044 * u + 0.25 * np.sin(0.069 * v)) * 0.7
    light -= 10.0 * ease((-y - 56.0) / 45.0) + 7.0 * ease((-a - 11.0) / 11.0)
    fold = abs(x) - 59.0 + 0.084 * y + 2.6 * np.sin(0.052 * y + 0.038 * x)
    light += (12.0 * bell(fold, -2.0, 4.0) - 17.0 * bell(fold, 3.0, 3.3)) * bell(y, -42.0, 52.0)
    hem = y + 86.0 + 0.064 * x + 0.019 * (abs(x) - 25.0) ** 2
    light += front * (9.0 * bell(hem, -2.0, 3.0) - 13.0 * bell(hem, 3.0, 2.8)) * bell(abs(x), 54.0, 28.0)
    # Binding along gusset, foot, then flap. The shadow follows the cut.
    seam = -box(x, y - 4.0, 73.8, 94.4, 15.0)
    light += cord(seam, y + 0.77 * x) * (1.0 - lip) * ease((abs(a) - 11.0) / 9.0)
    pleat = a + 1.2 + 1.9 * np.cos(y * 0.052) + 0.032 * y
    light += side * (
        -20.0 * bell(pleat, -4.0, 3.4) + 10.0 * bell(pleat, 1.0, 2.8) - 12.0 * bell(pleat, 7.0, 4.0)
    )
    light += side * cord(71.0 - y, a) * ease((22.0 - abs(a)) / 9.0)
    light -= 43.0 * front * bell(flap, -1.4, 8.8) * (1.0 - lip)
    light += lip * (4.0 + cord(cover, x + 0.77 * y) + 2.2 * np.cos(0.143 * x + np.sin(0.24 * y)))
    light -= 20.0 * bell(y, 98.0, 13.0) * bell(a, -5.0, 13.0) * corner
    # The strap feeds into two bound slots on the crown of the bag.
    slot = np.where(
        x > 0, box(a - 0.4 * x + 26.0, x - 65.0, 8.0, 15.2, 3.0), box(a, x + 72.0, 16.0, 4.1, 2.0)
    )
    light += ease((y - 77.0) / 19.0) * (cord(slot, a - x) - 27.0 * ease((3.0 - slot) / 4.0))
    light += bell(a, 0.0, 12.0) * side * (6.0 * bell(y, 87.0, 8.0) - 7.0 * bell(y, 69.0, 4.0))
    color = light[:, None] * [1.0, 0.886, 0.742]
    return fastener(color, x, y, front * ease((67.0 - abs(x)) / 8.0))


def webbing(actor):
    """Warp threads and narrow edge stitching. The old UV repeats 16 times."""
    from io import BytesIO

    from PIL import Image

    slot = actor.source(actor.by_name("R02Strap"))
    src = actor.g.image_bytes(slot)
    im = Image.open(BytesIO(src))
    y, x = np.indices((im.height, im.width))
    phase = 2.0 * np.pi * y / im.height
    edge = np.minimum(x, im.width - 1 - x)
    thread = 2.9 * np.cos(x * np.pi + 0.5 * np.sin(phase * 11.0)) + 0.75 * np.sin(phase * 43.0 + 0.8 * x)
    weft = 1.72 * np.sin(phase * 92.0 + 0.69 * x) + 0.7 * np.cos(phase * 57.0 - 0.38 * x)
    shadow = 11.0 * bell(edge, 0.0, 0.8) + 6.0 * bell(edge, 3.0, 0.9)
    line = bell(edge, 2.0, 0.71) * (6.0 + 7.0 * np.sin(phase * 19.0))
    lift = 4.6 * np.sin(x * 0.18 - 0.88) + 0.98 * np.sin(phase * 4.0 + 0.14 * x)
    weave = np.rint(thread + weft + line + lift - shadow)
    field = np.asarray(weave[:, :, None] + [84.0, 74.0, 60.0], dtype="uint8")
    stream = BytesIO()
    Image.fromarray(field).save(stream, "PNG", optimize=True)
    if stream.tell() > len(src):
        raise ValueError("webbing budget")
    actor.changes[actor.doc["images"][slot]["bufferView"]] = stream.getvalue()
