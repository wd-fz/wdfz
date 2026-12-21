"""R01 suspended camera. The front projection and the dedicated mesh used
to draw the same camera twice. Restore the underlying weave, zipper and
folds across UV seams, including the normal map.
"""

from io import BytesIO

import numpy as np
from finish_mesh import bell, ease
from meshutil import vertex_normals
from PIL import Image
from scipy import ndimage as ndi


def fastening(actor):
    # Strap on the camera is rigid at the lug. Ease onto the chest,
    # then over the clavicle without nearest-vertex jumps in the weights.
    p = actor.by_name("R01Strap")
    camera = actor.by_name("R01Camera")
    n = len(actor.doc["skins"][0]["joints"])
    ids = p["JOINTS_0"].reshape(4, 60, 4)
    base = p["WEIGHTS_0"].reshape(4, 60, 4)
    influence = np.eye(n)[ids]
    dense = (base[:, :, :, None] * influence).sum(2)
    present = np.any(influence > 0, axis=2)
    rigid = np.zeros(n)
    rigid[camera["JOINTS_0"][0]] = camera["WEIGHTS_0"][0]
    # Blend the rails, while retaining the different weights across the width.
    other = np.array([1, 0, 3, 2])
    curve = ndi.gaussian_filter1d(0.70 * dense + 0.30 * dense[other], 3.1, axis=1, mode="nearest")
    distance = np.arange(60)[None, :, None]
    # Smooth curves over the full region of support of each existing joint.
    curve[:, :, 0] = rigid[0] * np.clip(1.0 - distance[0, :, 0] / 18.0, 0.0, 1.0)
    rails = p["POSITION"].reshape(4, 60, 3)
    length = np.linalg.norm(np.diff(rails, axis=1), axis=-1)
    cumulative = np.cumsum(np.c_[np.zeros(4), length], axis=1)
    limit = cumulative[np.arange(4), [29, 29, 26, 26]]
    curve[:, :, 1] = rigid[1] * np.clip(1.0 - cumulative / limit[:, None], 0.0, 1.0)
    curve[:, :, 3] *= ease((distance[0, :, 0] - 43.0) / 7.0)
    for joint in [5, 14]:
        curve[:, :, joint] *= ease((distance[0, :, 0] - 13.0) / 6.0)
    for joint in [6, 15]:
        curve[:, :, joint] *= ease((distance[0, :, 0] - 24.0) / 26.0)
    curve *= present
    curve[:, :, 2] += 1.0 - curve.sum(2)
    assert (ids == 2).sum() == len(p["POSITION"])
    assert np.min(curve) > -1e-6
    w = np.take_along_axis(curve, ids, axis=2)
    p["WEIGHTS_0"][:] = w.reshape(-1, 4)


def leather(actor):
    from boy.raster import zbuffer

    p = actor.by_name("R01Strap")
    v = p["POSITION"].astype(float).reshape(2, 2, 60, 3) * 1000
    c = v.mean(axis=1, keepdims=True)
    edge = v - c
    t = np.arange(60)[None, None, :, None]
    # Set the leather ends against the top plate and curve to the chest.
    anchor = np.array([[26.9, 1219.7, -173.5], [-74.4, 1219.7, -173.5]])[:, None, None, :]
    shift = anchor - c[:, :, :1]
    delta = (1.0 - ease(t / 22.0)) * shift
    v += delta - 0.43 * (1.0 - ease((t - 1) / 7)) * edge
    # Keep the ribbon above the chest until immediately under each lapel.
    pcloth = actor.by_name("R01_casualsuit")
    cloth = pcloth["POSITION"].astype(float) * 1000
    uv = cloth[:, [0, 1]] * [4.0, -4.0] + [800, 6200]
    depth, _, _ = zbuffer(uv, cloth[:, 2], pcloth["indices"], (1800, 1600))
    q = v[:, :, 39:, :]
    x, y, z = q.transpose(3, 0, 1, 2)
    raw = ndi.map_coordinates(depth, [6199.5 - 4 * y, 799.5 + 4 * x], order=1)
    assert np.isfinite(raw).all()
    znew = raw - 3.2 + 6.0 * ease((y - 1397.0) / 10.0)
    z += ease((y - 1344.0) / 38.0) * (znew - z)
    # Make room for the shoulder rolling forward during a two-handed reach.
    height = v[0, :, :, 1]
    v[0, :, :, 2] -= 1.95 * ease((height - 1328.0) / 49.0) * ease((1410.0 - height) / 16.0)
    p["POSITION"][:] = v.reshape(-1, 3) / 1000
    p["NORMAL"][:] = vertex_normals(p["POSITION"].astype(float), p["indices"])
    # Aniline leather, a darker edge, two shallow longitudinal stitches.
    slot = actor.source(p)
    tex = Image.open(BytesIO(actor.g.image_bytes(slot)))
    h, w = tex.height, tex.width
    v, u = np.mgrid[0:h, 0:w]
    edge = np.minimum(u, w - 1 - u)
    grain = 1.1 * np.cos(2.1 * u + 0.081 * v) + 1.2 * np.sin(0.163 * v - 0.31 * u)
    grain += np.random.default_rng(1441).normal(0, 1.25, (h, w))
    stitch = bell(edge, 2.0, 0.65) * ease((np.cos(v * np.pi / 3.7) + 0.49) / 0.8)
    tone = grain + 16 * stitch - 16 * bell(edge, 0.0, 0.94) + 3 * bell(edge, 1.5, 0.9)
    field = np.rint(np.clip(np.array([64.0, 45.0, 35.0]) + tone[:, :, None], 0, 255)).astype(
        np.uint8
    )
    out = BytesIO()
    Image.fromarray(field).save(out, "PNG", optimize=True)
    actor.changes[actor.doc["images"][slot]["bufferView"]] = out.getvalue()


def seam(actor):
    """Land each strip below the white piping, over the final moving jacket."""
    from boy.raster import zbuffer

    strap = actor.by_name("R01Strap")
    cloth = actor.by_name("R01_casualsuit")
    v = strap["POSITION"].reshape(4, 60, 3).astype(float) * 1000.0
    faces = cloth["indices"]
    screen = cloth["POSITION"][:, [0, 1]].astype(float) * [8000.0, -8000.0] + [800.0, 11520.0]
    depth, winner, bary = zbuffer(
        screen, cloth["POSITION"][:, 2].astype(float) * 1e3, faces, (1040, 1600)
    )
    # The two hems are not level. Each rail has its own measured endpoint.
    bound = np.array([1399.0, 1397.1, 1398.9, 1401.0])[:, None]
    s = np.arange(60)[None, :]
    v[:, :, 1] -= ease((s - 37.0) / 22.0) * (v[:, 59:, 1] - bound)
    sy = (11520.0 - v[:, :, 1] * 8.0).astype(int)
    sx = (800.0 + v[:, :, 0] * 8.0).astype(int)
    use = np.broadcast_to(s >= 38, sx.shape)
    pixels = sy[use], sx[use]
    if not np.isfinite(depth[pixels]).all() or np.min(winner[pixels]) < 0:
        raise ValueError("R01 missing cloth under a camera strap")
    # Transfer the underlying fabric motion. Retain the four existing
    # joint slots and the rigid camera attachment at the opposite ends.
    joints = len(actor.doc["skins"][0]["joints"])
    weights = (np.eye(joints)[cloth["JOINTS_0"]] * cloth["WEIGHTS_0"][:, :, None]).sum(1)
    target = np.einsum("ij,ijk->ik", bary[pixels], weights[faces[winner[pixels]]])
    ids = strap["JOINTS_0"].reshape(4, 60, 4)[use]
    read = np.take_along_axis(target, ids, axis=1)
    read /= read.sum(1, keepdims=True)
    w = strap["WEIGHTS_0"].reshape(4, 60, 4)
    follow = np.broadcast_to(ease((s - 39.0) / 17.0), sx.shape)[use]
    w[use] = w[use] + follow[:, None] * (read - w[use])
    drape = np.broadcast_to(ease((s - 38.0) / 9.0), sx.shape)[use]
    off = np.broadcast_to(1.64 + 2.15 * ease((59.0 - s) / 9.0), sx.shape)[use]
    v[use, 2] += drape * (depth[pixels] - off - v[use, 2])
    strap["POSITION"][:] = v.reshape(-1, 3) * 0.001
    strap["NORMAL"][:] = vertex_normals(strap["POSITION"].astype(float), strap["indices"])


def weave(c, src):
    x, y, z = c.T
    # Use the jacket's centre line, taking out the exposed camera imprint
    # and its shadow while leaving the actual hanging model unobstructed.
    mask = ease((x + 107.0) / 19.0) * ease((66.0 - x) / 24.0) * ease((-z - 75.0) / 37.0)
    mask *= ease((y - 1043.0) / 37.0) * ease((1204.0 - y) / 30.0)
    seam = x + 10.0 + 0.019 * (y - 1150)
    # Soft lengthwise tension folds following the zipper and the lower hem.
    shade = 1.8 * np.sin(x * 0.115 + 0.4 * np.sin(0.028 * y)) + 1.4 * np.cos(0.209 * x - 0.031 * y)
    shade += 0.044 * (y - 1151.0) - 7 * bell(x, -56.0, 13.0) * bell(y, 1126.0, 49.0)
    shade -= 3 * bell(x, -4.0, 16.0) + 2.6 * bell(x, 41.0, 8.0)
    shade += np.sin(np.sin(2.0 * x + z * 4.0) * 16.0 + y * 3.91) * 1.91
    base = np.array([33.0, 39.0, 56.0]) + shade[:, None]
    zipper = np.array([28.0, 34.0, 48.0]) + shade[:, None] * 0.38
    for side in (-1.0, 1.0):
        r = side * seam
        tooth = bell(r, 1.25, 1.3) * (0.56 + 0.44 * np.sin(2.55 * y + side * 1.54))
        zipper += (22.0 * tooth + 7.0 * bell(r, 5.2, 0.83) - 6 * bell(r, 6.6, 0.9))[:, None]
    base += (zipper - base) * ease((8.7 - abs(seam)) / 3.5)[:, None]
    return src + mask[:, None] * (base - src)


def twill(s, src):
    x, y, z, k = s.T
    # A single navy lining, with the selvedge lit along the fold.
    rear = (
        35.0
        + 1.4 * np.sin(x * 0.56 + y * 0.078)
        + 1.8 * np.sin(z * 0.31 + y * 0.25)
        + 0.9 * np.cos(3 * x - 1.6 * y)
    )
    height = ease((y - 1439.0) / 47.0)
    lining = np.array([0.81, 0.93, 1.34]) * ((rear + 6.0 * height)[:, None])
    field = src + 0.88 * k[:, None] * (lining - src)
    # Remove the photographed shadow of the old neckline. The light cast by
    # the new folded mesh is handled by the renderer.
    centre = (
        ease((y - 1409.0) / 14.0)
        * ease((38.0 - abs(x + 5.0)) / 16.0)
        * ease((-z - 37.0) / 17.0)
        * (1.0 - k)
    )
    colour = (
        np.array([141.0, 113.0, 97.0])
        * (1.0 - 0.095 * ease((z + 75.0) / 54.0) + 0.036 * bell(abs(x + 2.0), 23.0, 10.0))[:, None]
    )
    field += centre[:, None] * (colour - field)
    return field


def ridges(c, src):
    x, y, z, k = c.T
    mask = ease((x + 107.0) / 19.0) * ease((66.0 - x) / 24.0) * ease((-z - 75.0) / 37.0)
    mask *= ease((y - 1043.0) / 37.0) * ease((1204.0 - y) / 30.0)
    seam = x + 10.0 + 0.019 * (y - 1151.0)
    offset = 6.0 * np.sin(x * 2.92 + 0.61 * y)
    # Fine angle of the twill and a low lip along the zipper binding.
    field = np.c_[
        128.0 + offset + 9.0 * np.sin(seam * 0.92) * bell(seam, 0.0, 6.2),
        128.0 + np.cos(0.77 * x + 2.4 * y) * 4.0,
        np.full(len(x), 254.0),
    ]
    mask = np.maximum(0.81 * k, mask)
    return src + mask[:, None] * (field - src)


def tailor(actor, normal=False):
    from boy.raster import zbuffer

    p = actor.by_name("R01_casualsuit")
    slot = actor.source(p)
    if normal:
        slot = actor.doc["textures"][actor.mats[p["material"]]["normalTexture"]["index"]]["source"]
    raw = actor.g.image_bytes(slot)
    tex = Image.open(BytesIO(raw))
    from .collar import collar

    _, _, _, inverse, at = collar(actor)
    folded = np.isin(inverse, at.ravel()).astype(float)
    q = np.c_[p["POSITION"].astype(float) * 1000, folded]
    s = np.asarray(tex).copy()
    t = p["indices"]
    _, idx, bar = zbuffer(p["TEXCOORD_0"] * tex.size, np.zeros(len(q)), t, (tex.height, tex.width))
    valid = idx >= 0
    coord = np.einsum("ij,ijk->ik", bar[valid], q[t[idx[valid]]])
    inside = (
        (coord[:, 1] > 1040)
        & ((coord[:, 1] < 1210) | (coord[:, 1] > 1404))
        & (abs(coord[:, 0]) < 120)
    )
    row, col = np.where(valid)
    r, c = row[inside], col[inside]
    src = s[r, c].astype(float)
    field = (
        ridges(coord[inside], src)
        if normal
        else twill(coord[inside], weave(coord[inside, :3], src))
    )
    s[r, c] = np.rint(np.clip(field, 0, 255)).astype(np.uint8)
    pad, ref = ndi.distance_transform_edt(~valid, return_indices=True)
    j, i = np.where((pad > 0) & (pad < 8))
    r, c = ref[:, j, i]
    diff = np.any(s[r, c] != np.asarray(tex)[r, c], axis=1)
    s[j[diff], i[diff]] = s[r[diff], c[diff]]
    im = Image.fromarray(s)
    im.format, im.layer, im.quantization = tex.format, tex.layer, tex.quantization
    for quality in ["keep", 89, 88, 87, 86, 85]:
        out = BytesIO()
        im.save(out, "JPEG", quality=quality, progressive=True, optimize=True, subsampling="keep")
        if out.tell() <= len(raw):
            print("cloth", quality, out.tell(), len(raw))
            actor.changes[actor.doc["images"][slot]["bufferView"]] = out.getvalue()
            break
    else:
        raise ValueError("Jacket budget")
