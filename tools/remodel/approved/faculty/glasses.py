"""Close the two hinges and set the metal nose pads just off the nose."""

import numpy as np
import trimesh
from finish_mesh import bell, ease, unit
from meshutil import adjacency, vertex_normals
from pupils.zipper import sample
from scipy.sparse.csgraph import connected_components


def fix(v, t):
    m = trimesh.Trimesh(v, t, process=False)
    trimesh.repair.fix_winding(m)
    m = np.asarray(m.faces)
    q = m[:, 0] != t[:, 0]
    if q.sum() > len(q) // 2:
        q = ~q
    ret = t.copy()
    ret[q] = ret[q, ::-1]
    return ret, q


def rings(p):
    v = p["POSITION"].astype(float) * 1000
    t = p["indices"].astype(int)
    n, l = connected_components(adjacency(t, len(v)))
    for i in range(n):
        m = l == i
        j = np.flatnonzero(m)
        assert np.ptp(j) + 1 == len(j)
        g = np.where(m[t[:, 0]])[0]
        yield j, v[j], t[g] - j[0], g


def pads(v, t, old):
    mask = ((v[t, 2] < -102.0) & (abs(v[t, 0]) < 22.0) & (abs(v[t, 1] - 1614.0) < 15.0)).any(1)
    f = t[mask]
    p = old.reshape(4, 2, 3).mean((0, 1))
    z, tri, weights = sample(v, f, p[None, :2])
    p[2] = z[0]
    n = unit(weights[0] @ vertex_normals(v, t)[tri[0]])
    u = unit(np.cross(n, [0, 1, 0]))
    w = np.cross(-n, u)
    q = np.stack([x * u * 1.28 + z * (-n) * 0.54 for x, z in [(-1, -1), (1, -1), (1, 1), (-1, 1)]])
    q = (q[:, None] + np.array([-2.58, 2.58])[None, :, None] * w).reshape(-1, 3)
    pos = p + 0.82 * n + q
    # Allow the pad to lie on the sloping bridge and sit just proud of its skin.
    for _ in range(4):
        a = pos.reshape(4, 2, 3)[2:, :]
        x, y = np.indices((9, 9)) / 8.0
        pts = (
            (1 - x)[..., None] * ((1 - y)[..., None] * a[0, 0] + y[..., None] * a[0, 1])
            + x[..., None] * ((1 - y)[..., None] * a[1, 0] + y[..., None] * a[1, 1])
        ).reshape(-1, 3)
        gap = sample(v, f, pts[:, :2])[0] - pts[:, 2]
        pos += n * (0.14 - gap.min()) * abs(n[2])
    return pos


def alter(frame, glass, v, t):
    verts = frame["POSITION"].astype(float) * 1000.0
    face = frame["indices"].copy().astype(int)
    lens = glass["POSITION"].astype(float) * 1000.0
    for i, side in enumerate([1.0, -1.0]):
        base = i * 516
        ring = verts[base : base + 340].reshape(4, 85, 3)
        path = ring.mean(0)
        # Leave a joint under each hinge, rather than two coincident end caps.
        delta = ring - path
        delta[:, 0] = delta[:, -1] = (delta[:, 0] + delta[:, -1]) * 0.5
        ring[:] = path + delta * 0.924
        ring[:, 0] += 0.21 * unit(path[1] - path[-2])
        ring[:, -1] -= 0.21 * unit(path[1] - path[-2])
        outward = unit((delta[0] + delta[3])[:84, :2]) * side
        disk = lens[1 + i * 85 : (i + 1) * 85]
        disk[:, :2] -= 0.531 * outward
        # Hinge and temple return.
        arm = verts[base + 340 : base + 480].reshape(4, 35, 3)
        line = arm.mean(0)
        edge = arm - line
        d = line[:, 2]
        lift = 0.92 * bell(d, -15.0, 14.0)
        bend = (
            0.54 * bell(d, -108.65, 0.7) + 2.51 * bell(d, -54.0, 17.0) + 2.72 * bell(d, -23.0, 18.0)
        )
        line[:, 0] += side * bend
        line[:, 1] += lift - 0.46 * bell(d, -46.0, 19.0)
        arm[:] = line + edge * (0.87 + 0.27 * ease((d + 30.0) / 26.0))[None, :, None]
        pad = verts[base + 508 : base + 516]
        pad[:] = pads(v, t, pad)
        stem = verts[base + 492 : base + 508].reshape(4, 4, 3)
        start = stem[:, 0].mean(0) + [0.0, 0.0, 0.69]
        end = pad.mean(0)
        axis = unit(end - start)
        u = unit(np.cross([0.0, 1.0, 0.0], axis))
        w = unit(np.cross(u, axis))
        route = np.linspace(start, end, 4)
        stem[:] = route + (0.51 * np.array([u + w, -u + w, -u - w, u - w]))[:, None]
    bridge = verts[-48:].reshape(4, 12, 3)
    bridge[:, 0, 2] -= 0.56
    bridge[:, -1, 2] -= 0.56
    return verts, lens, face


def dress(a, head, t):
    frame, glass = [a.by_name(k) for k in ("R06_Gunmetal", "ClearPrescriptionGlass")]
    v, x, f = alter(frame, glass, head, t)
    for j, q, g, i in rings(frame):
        t0, flag = fix(v[j], g)
        u, r, s = v[j][t0].transpose(1, 0, 2)
        if (u * np.cross(r, s)).sum() < 0:
            t0 = t0[:, ::-1]
        f[i] = t0 + j[0]
    for part, verts, idx in [(frame, v, f), (glass, x, glass["indices"])]:
        part["POSITION"][:] = verts * 0.001
        part["indices"][:] = idx
        part["NORMAL"][:] = vertex_normals(verts, idx)
