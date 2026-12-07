"""Shared geometry: stand and shirt collars, ribbons (straps), boxes and cylinders; finger squeeze for the template hands."""
import numpy as np
import trimesh


def boundary_loops(T, n):
    E = np.sort(np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1)
    u, c = np.unique(E, axis=0, return_counts=True)
    b = u[c == 1]
    import scipy.sparse as sp, scipy.sparse.csgraph as cg
    A = sp.coo_matrix((np.ones(len(b)), (b[:, 0], b[:, 1])), shape=(n, n))
    k, lab = cg.connected_components(A + A.T)
    verts = np.unique(b)
    return [verts[lab[verts] == j] for j in np.unique(lab[verts])]


def grid_tris(rows, cols, closed=False):
    t = []
    cc = cols if closed else cols - 1
    for i in range(rows - 1):
        for j in range(cc):
            a = i * cols + j; b = i * cols + (j + 1) % cols
            t += [(a, b, b + cols), (a, b + cols, a + cols)]
    return np.array(t)


def neck_radius(head_mesh, c, phis, ys):
    """Distance from the neck axis (through c, vertical) to the skin, per (phi, y)."""
    ray = trimesh.ray.ray_triangle.RayMeshIntersector(head_mesh)
    P, Pi = np.meshgrid(phis, ys, indexing='ij')
    o = np.stack([np.full(P.size, c[0]), Pi.ravel(), np.full(P.size, c[2])], 1)
    d = np.stack([np.sin(P.ravel()), np.zeros(P.size), np.cos(P.ravel())], 1)
    loc, ri, _ = ray.intersects_location(o, d, multiple_hits=False)
    r = np.full(P.size, np.nan)
    r[ri] = np.linalg.norm((loc - o[ri])[:, [0, 2]], axis=1)
    r = r.reshape(P.shape)
    for j in range(r.shape[1]):
        col = r[:, j]; bad = np.isnan(col)
        if bad.all():
            r[:, j] = 0.06
        elif bad.any():
            col[bad] = np.interp(np.where(bad)[0], np.where(~bad)[0], col[~bad]); r[:, j] = col
    return r


def collar(neck_loop, head_mesh=None, n=72, gap=0.30, gap_top=1.05):
    """Stand collar from the jacket neckline, hugging the neck; the front opens into a V
    (narrow at the zip, about +-60 degrees at the top edge)."""
    c = neck_loop.mean(0)
    rel = neck_loop - c
    ang = np.arctan2(rel[:, 0], rel[:, 2])          # 0 = back (+Z), +pi/2 = +X, pi = front
    r = np.hypot(rel[:, 0], rel[:, 2])
    o = np.argsort(ang)
    A = np.concatenate([ang[o] - 2 * np.pi, ang[o], ang[o] + 2 * np.pi])
    R = np.tile(r[o], 3); Y = np.tile(neck_loop[o, 1], 3)
    S = np.linspace(0, 1, 7)
    u = np.linspace(-1, 1, n)
    if head_mesh is not None:
        ys_probe = np.linspace(neck_loop[:, 1].min() - 0.01, neck_loop[:, 1].max() + 0.07, 18)
        phis_probe = np.linspace(-np.pi, np.pi, 145)
        RN = neck_radius(head_mesh, c, phis_probe, ys_probe)
    rings_out, rings_in = [], []
    for s in S:
        g = gap + (gap_top - gap) * s
        phis = u * (np.pi - g)
        rr = np.interp(phis, A, R); yy = np.interp(phis, A, Y)
        front = np.abs(phis) / np.pi
        # a low stand at the sides and front: the folded-down part is already in the jacket's projected texture
        h = 0.012 + 0.022 * (1 - front) ** 2
        tilt = np.radians(8 + 10 * front ** 2)
        y = yy - 0.004 + s * h * np.cos(tilt)
        base = rr + s * h * np.sin(tilt)
        if head_mesh is not None:
            rn = np.array([np.interp(y[k], ys_probe, RN[np.argmin(np.abs(phis_probe - phis[k]))]) for k in range(n)])
            hug = rn + 0.008 + s * h * np.sin(tilt) * 0.5
            a = np.clip(s / 0.5, 0, 1); a = a * a * (3 - 2 * a)
            base = (1 - a) * base + a * np.minimum(base, hug)
        for rad, store in ((base + 0.004, rings_out), (base, rings_in)):
            store.append(np.stack([c[0] + rad * np.sin(phis), y, c[2] + rad * np.cos(phis)], -1))
    Po = np.concatenate(rings_out); Pi = np.concatenate(rings_in)
    rows = len(S)
    To = grid_tris(rows, n)
    Ti = grid_tris(rows, n)[:, ::-1] + len(Po)
    P = np.vstack([Po, Pi])
    top_o = (rows - 1) * n + np.arange(n); top_i = top_o + len(Po)
    rim = []
    for j in range(n - 1):
        rim += [(top_o[j], top_i[j], top_i[j + 1]), (top_o[j], top_i[j + 1], top_o[j + 1])]
    caps = []
    for j in (0, n - 1):
        col_o = np.arange(rows) * n + j; col_i = col_o + len(Po)
        for i in range(rows - 1):
            caps += [(col_o[i], col_i[i], col_i[i + 1]), (col_o[i], col_i[i + 1], col_o[i + 1])]
    T = np.vstack([To, Ti, np.array(rim), np.array(caps)])
    inner = np.zeros(len(P), bool); inner[len(Po):] = True
    return P, T, inner


def polo_collar(head_mesh, c, y0, y1, half_angle=1.45, gap=0.10, n=40):
    """White shirt collar hugging the front of the neck inside the jacket collar."""
    phis = np.concatenate([np.linspace(np.pi - half_angle, np.pi - gap, n // 2),
                           np.linspace(np.pi + gap, np.pi + half_angle, n // 2)])
    ys = np.linspace(y0, y1, 5)
    RN = neck_radius(head_mesh, c, phis, ys)
    P = []
    for j, y in enumerate(ys):
        r = RN[:, j] + 0.003 - 0.002 * j / (len(ys) - 1)     # 3 mm off the neck at the bottom, 1 mm at the top edge
        P.append(np.stack([c[0] + r * np.sin(phis), np.full(n, y), c[2] + r * np.cos(phis)], 1))
    P = np.concatenate(P)
    T = []
    for i in range(len(ys) - 1):
        for j in range(n - 1):
            if j == n // 2 - 1:
                continue                      # the placket opening
            a = i * n + j; b = a + 1
            T += [(a, b, b + n), (a, b + n, a + n)]
    return P, np.array(T)


def ribbon(path, normals, width=0.012, samples=None):
    """Flat strap along a polyline; normals give the facing direction (away from the body)."""
    path = np.asarray(path, float)
    tang = np.gradient(path, axis=0)
    tang /= np.linalg.norm(tang, axis=1, keepdims=True)
    side = np.cross(tang, normals)
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    P = np.vstack([path - side * width / 2, path + side * width / 2])
    m = len(path)
    T = []
    for i in range(m - 1):
        T += [(i, m + i, m + i + 1), (i, m + i + 1, i + 1)]
    uv = np.vstack([np.stack([np.zeros(m), L / L[-1]], 1), np.stack([np.ones(m), L / L[-1]], 1)])
    return P, np.array(T), uv, L[-1]


def project_to_surface(mesh, pts, dirs, offset=0.004):
    """Cast rays from pts along -dirs... return surface point + offset*normal (closest hit)."""
    ray = trimesh.ray.ray_triangle.RayMeshIntersector(mesh)
    out = pts.copy(); nrm = np.zeros_like(pts)
    for k, (p, d) in enumerate(zip(pts, dirs)):
        origin = p + d * 0.3
        loc, ri, ti = ray.intersects_location([origin], [-d])
        if len(loc) == 0:
            nrm[k] = d
            continue
        j = np.argmin(np.linalg.norm(loc - origin, axis=1))
        nn = mesh.face_normals[ti[j]]
        if nn @ d < 0:
            nn = -nn
        out[k] = loc[j] + nn * offset; nrm[k] = nn
    return out, nrm


def box(c, size):
    """Axis-aligned box as 6 separate quads (for per-face UVs). Returns P, T, face id per vertex."""
    sx, sy, sz = np.asarray(size) / 2
    faces = {
        'front': [(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1)],   # -Z (toward viewer)
        'back': [(1, -1, 1), (-1, -1, 1), (-1, 1, 1), (1, 1, 1)],
        'top': [(-1, 1, -1), (1, 1, -1), (1, 1, 1), (-1, 1, 1)],
        'bottom': [(-1, -1, 1), (1, -1, 1), (1, -1, -1), (-1, -1, -1)],
        'left': [(1, -1, -1), (1, -1, 1), (1, 1, 1), (1, 1, -1)],        # +X
        'right': [(-1, -1, 1), (-1, -1, -1), (-1, 1, -1), (-1, 1, 1)],   # -X
    }
    P, T, F = [], [], []
    for name, q in faces.items():
        base = len(P)
        for v in q:
            P.append((c[0] + v[0] * sx, c[1] + v[1] * sy, c[2] + v[2] * sz))
            F.append(name)
        T += [(base, base + 2, base + 1), (base, base + 3, base + 2)]
    return np.array(P), np.array(T), np.array(F)


def cylinder_z(c, radius, z0, z1, n=32):
    """Lens barrel along -Z from z0 (body) to z1 (front); front cap is a fan."""
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    ring = np.stack([c[0] + radius * np.cos(a), c[1] + radius * np.sin(a)], 1)
    P = np.vstack([np.column_stack([ring, np.full(n, z0)]), np.column_stack([ring, np.full(n, z1)]),
                   np.column_stack([ring, np.full(n, z1)]), [[c[0], c[1], z1]]])
    T = []
    for j in range(n):
        k = (j + 1) % n
        T += [(j, n + j, n + k), (j, n + k, k)]
    centre = 3 * n
    for j in range(n):
        k = (j + 1) % n
        T.append((2 * n + j, centre, 2 * n + k))
    kind = np.array(['barrel'] * (2 * n) + ['cap'] * (n + 1))
    return P, np.array(T), kind


def squeeze_fingers(P, knuckle_y=0.80, span=0.09, amount=0.42):
    z_c = np.median(P[(P[:, 1] > knuckle_y - 0.04) & (P[:, 1] < knuckle_y), 2])
    s = 1 - amount * np.clip((knuckle_y - P[:, 1]) / span, 0, 1)
    Q = P.copy(); Q[:, 2] = z_c + (P[:, 2] - z_c) * s
    return Q
