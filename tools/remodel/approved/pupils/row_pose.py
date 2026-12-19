"""Pose the R05 classmates, then isolate cloth, hard edges and strands before reduction.

Lengths are millimetres. The actions use metres and remain unmodified.
"""

from dataclasses import dataclass

import numpy as np
from finish_mesh import ease, unit
from meshutil import adjacency, vertex_normals, weld
from PIL import Image
from scipy.sparse import coo_matrix, diags
from scipy.sparse.csgraph import connected_components
from scipy.sparse.linalg import factorized
from scipy.spatial.transform import Rotation
from seated import skin_at_rest

from .shape import improve


@dataclass
class Part:
    mat: str
    v: np.ndarray
    t: np.ndarray
    normals: np.ndarray
    uv: np.ndarray
    shade: np.ndarray | None = None
    tile: Image.Image | None = None

    def take(self, idx, faces):
        return Part(self.mat, self.v[idx], faces.reshape(-1, 3), self.normals[idx], self.uv[idx])


def aim(a, b):
    cross = np.cross(unit(a), unit(b))
    angle = np.arctan2(np.linalg.norm(cross), unit(a) @ unit(b))
    return Rotation.from_rotvec(unit(cross) * angle).as_matrix()


def reach(actor):
    """A shorter reach clears the standing books. Tilt the cuff around the fingertips
    to leave room for a pen. Solve a two-bone arm without shortening either segment.
    """
    g = actor.g
    rig = skin_at_rest(g)
    skin = g.doc["skins"][0]
    bind = np.linalg.inv(
        g.accessor(skin["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1).astype(float)
    )
    joints = (rig @ bind)[:, :3, 3] * 1000.0
    tx = rig.copy()
    boy = actor.role == "class_boy"
    back = 67.0 if boy else 38.0
    for k, side in ((6, 1), (15, -1)):
        a, b, c = joints[k : k + 3]
        pole = b + [side * 11.0, 0.0, back]
        angle = (3.73 if side < 0 else 1.48) if boy else 0.0
        hand = Rotation.from_rotvec([-np.deg2rad(angle), 0.0, 0.0]).as_matrix()
        tip = np.array([side * 135.0, 763.0, -513.0])
        end = c + [0.0, 0.0, back] + (hand @ (c - tip) - (c - tip))
        distance = np.linalg.norm(end - a)
        axis = unit(end - a)
        upper = np.linalg.norm(b - a)
        lower = np.linalg.norm(c - b)
        # Intersect two spheres about the shoulder and the new wrist.
        offset = (distance**2 + upper**2 - lower**2) / (2 * distance)
        centre = a + axis * offset
        radial = unit((pole - centre) - axis * np.dot(pole - centre, axis))
        mid = centre + radial * np.sqrt(upper**2 - offset**2)
        for i, r, base, dest in [
            (k, aim(b - a, mid - a), a, a),
            (k + 1, aim(c - b, end - mid), b, mid),
            (k + 2, hand, c, end),
            (k + 3, hand, c, end),
        ]:
            tx[i] = r @ rig[i]
            tx[i, :, 3] += (dest - r @ base) * 0.001
    return tx


# Island sizes on the welded *bind* mesh, before any simplification. The two
# genders have different skulls. Both retain the same island layout on the suit.
ISLANDS = {
    "Skin": {
        6857: "head",
        6616: "head",
        3164: "crown",
        1689: "hands",
        100: "polo",
        12: "lobe",
        97: "rear",
    },
    "R05_casualsuit": {4910: "coat", 2016: "lapel", 3485: "trousers", 144: "sock", 717: "shoe"},
    "R05_Wisps": {3249: "crown", 68: "sweep"},
    "R05_Piping": {894: "tape", 432: "cord"},
    "R05_Slider": {745: "coil", 36: "stem", 108: "zip"},
    "R05_Braid": {1176: "plait", 96: "tie", 32: "tail", 588: "ridge"},
}


def pieces(actor):
    rig = reach(actor)
    result = {}
    for p in actor.parts:
        mat = p["material"]
        transform = np.einsum("ni,nijk->njk", p["WEIGHTS_0"], rig[p["JOINTS_0"]])
        rot = transform[:, :, :3]
        v = (np.einsum("nij,nj->ni", rot, p["POSITION"]) + transform[:, :, 3]) * 1000.0
        n = unit(np.einsum("nij,nj->ni", rot, p["NORMAL"]))
        t = p["indices"].astype(int)
        item = Part(mat, v, t, n, p["TEXCOORD_0"])
        if mat not in ISLANDS:
            name = {"high-poly": "eye", "teeth_base": "bite"}.get(
                mat, mat.removeprefix("R05_").lower()
            )
            result[name] = item
            continue
        u, f, back = weld(p["POSITION"].astype(float) * 1000.0, t, 0.001)
        _, labels = connected_components(adjacency(f, len(u)))
        sizes = np.bincount(labels)[labels[back]]
        if not np.isin(sizes, list(ISLANDS[mat])).all():
            raise ValueError(f"Unexpected R05 island in {mat}")
        for count, name in ISLANDS[mat].items():
            use = sizes == count
            if not use.any() or name == "ridge":
                # The three main braid bundles keep the silhouette without the six inner ridges.
                continue
            local = t[use[t[:, 0]]]
            if not use[local].all() or name in result:
                raise ValueError(f"Unrecognised boundary at {name}")
            result[name] = item.take(use, (np.cumsum(use) - 1)[local])
    return result


def settle(s):
    """Rest the long fingers just above the notebook, leaving a slight curl in
    the shorter digits. Alternate local rotations and a global position solve.
    Pin the cut along each wrist so neither sleeve opens during the fit.
    """
    v, t, b = weld(s.v, s.t, 0.001)
    _, y, z = v.T
    # The four fingers and thumb form separate branches under the knuckles
    select = y < 795.0
    a = adjacency(t, len(v))
    ids = np.where(select)[0]
    n, g = connected_components(a[select][:, select])
    sets = [ids[g == i] for i in range(n) if (g == i).sum() > 12]
    if len(sets) != 10:
        raise ValueError("Could not isolate ten fingertips")
    target_y = v[:, 1].copy()
    W = np.zeros(len(v))
    for sub in sets:
        tip = y[sub].min()
        d = tip - 763.05
        if z[sub].mean() > -401.0:
            d = min(d, 3.9)
        d = np.clip(d, -0.05, 9.0)
        target_y[sub] -= d
        W[sub] = 1.85 * ease((tip + 9.0 - y[sub]) / 9.0)
    # Fixed cuff and forearm, local rigidity through the fingers
    keep = z > -340.0
    i, j = a.nonzero()
    raw = v[i] - v[j]
    edge2 = (raw * raw).sum(1)
    weight = 6.0 / np.sqrt(3.0 + edge2)
    row = coo_matrix((weight, (i, j)), shape=(len(v), len(v))).tocsr()
    lap = diags(row.sum(1).A1) - row
    k = np.where(~keep)[0]
    arms = v[keep]
    ysolve = factorized((lap + diags(W))[k][:, k].tocsc())
    xsolve = factorized((lap + diags(W * 0.03))[k][:, k].tocsc())
    fixed = lap[k][:, keep] @ arms
    p = v.copy()
    for _ in range(48):
        rhs = np.zeros((len(v), 3, 3))
        np.add.at(rhs, i, weight[:, None, None] * (p[i] - p[j])[:, :, None] * raw[:, None, :])
        left, _, right = np.linalg.svd(rhs)
        rot = left @ right
        if np.linalg.det(rot).min() <= 0:
            raise ValueError("Finger fit reflected a joint")
        q = weight[:, None] * np.einsum("nij,nj->ni", 0.5 * (rot[i] + rot[j]), raw)
        r = np.zeros_like(p)
        np.add.at(r, i, q)
        s0 = r[k] - fixed
        p[k, 1] = ysolve(s0[:, 1] + W[k] * target_y[k])
        p[k[:, None], [0, 2]] = xsolve(s0[:, [0, 2]] + 0.03 * W[k, None] * v[k][:, [0, 2]])
    p = improve(v, t, p, 0.33)
    if not np.array_equal(p[keep], arms) or p[:, 1].min() < 762.3:
        raise ValueError("Finger fit moved the cuff or clipped the writing surface")
    s.normals = unit(s.normals + (vertex_normals(p, t) - vertex_normals(v, t))[b])
    s.v = p[b]
