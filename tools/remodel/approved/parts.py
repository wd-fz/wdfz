"""Shared geometry: stand, folded and shirt collars, ribbons (straps), boxes and cylinders; finger squeeze for the template hands."""
import numpy as np
import trimesh
from scipy import ndimage


def boundary_loops(T, n):
    E = np.sort(np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1)
    u, c = np.unique(E, axis=0, return_counts=True)
    b = u[c == 1]
    import scipy.sparse as sp, scipy.sparse.csgraph as cg
    A = sp.coo_matrix((np.ones(len(b)), (b[:, 0], b[:, 1])), shape=(n, n))
    k, lab = cg.connected_components(A + A.T)
    verts = np.unique(b)
    return [verts[lab[verts] == j] for j in np.unique(lab[verts])]


def loop_order(T, verts):
    """The vertices of one boundary loop of T (as boundary_loops gives them), in order round it."""
    E = np.sort(np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1)
    u, cnt = np.unique(E, axis=0, return_counts=True)
    keep = set(int(v) for v in verts)
    nb = {}
    for a, b in u[cnt == 1]:
        if int(a) in keep:
            nb.setdefault(int(a), []).append(int(b)); nb.setdefault(int(b), []).append(int(a))
    start = int(verts[0]); order = [start]; prev, cur = None, start
    while True:
        nxt = [v for v in nb[cur] if v != prev]
        if not nxt or nxt[0] == start:
            break
        prev, cur = cur, nxt[0]
        order.append(cur)
    assert len(order) == len(verts), ('not one simple loop', len(order), len(verts))
    return np.array(order)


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


def fall_collar(neck_loop, head_mesh, jacket_mesh, shape, n=72, rings=7, fall_rows=8, thick=0.0025, max_drop=0.06):
    """A folded jacket collar (R02, `collar_shape` in items.py): the stand rises from the neckline to the fold,
    hugging the neck; the fall turns over at the fold and comes down outside it onto the shoulders and the chest.
    Open at the front: the opening is narrow at the neckline and at the fall's edge and wide at the fold.

    shape: 'fold', 'spread' and 'drop' are (back, side, front corner) in metres: the fold's height above the
    neckline, how far the fall reaches out past the neckline and at most how far its edge comes down below the
    fold (it ends on the jacket if that is higher); 'gap' is the half-opening (radians from the front) at the
    neckline, the fold and the fall's edge. Returns P, T and `inner`: the stand's inner face, `rings` rows of n
    from the neckline up to the fold (follow_collar keeps the neck inside it)."""
    c = neck_loop.mean(0)
    rel = neck_loop - c
    ang = np.arctan2(rel[:, 0], rel[:, 2])          # 0 = back (+Z), +pi/2 = +X, pi = front
    r = np.hypot(rel[:, 0], rel[:, 2])
    o = np.argsort(ang)
    A = np.concatenate([ang[o] - 2 * np.pi, ang[o], ang[o] + 2 * np.pi])
    R = np.tile(r[o], 3); Y = np.tile(neck_loop[o, 1], 3)
    knots = [0.0, 0.45, 0.7]                         # back, side, front corner (|phi| / pi)

    def prof(phis, key):
        return np.interp(np.abs(phis) / np.pi, knots, shape[key])

    ys_probe = np.linspace(neck_loop[:, 1].min() - 0.01, neck_loop[:, 1].max() + 0.07, 18)
    phis_probe = np.linspace(-np.pi, np.pi, 145)
    RN = neck_radius(head_mesh, c, phis_probe, ys_probe)
    down = trimesh.ray.ray_triangle.RayMeshIntersector(jacket_mesh)
    u = np.linspace(-1, 1, n)
    g_neck, g_fold, g_edge = shape['gap']

    def ring(rr_, yy_, phis):
        return np.stack([c[0] + rr_ * np.sin(phis), yy_, c[2] + rr_ * np.cos(phis)], -1)

    # the stand: neckline up to the fold, leaning in to 8 mm off the neck
    stand, fold_r, fold_y = [], None, None
    for s in np.linspace(0, 1, rings):
        phis = u * (np.pi - (g_neck + (g_fold - g_neck) * s))
        rr = np.interp(phis, A, R); yy = np.interp(phis, A, Y)
        y = yy - 0.004 + s * prof(phis, 'fold')
        hug = np.array([np.interp(y[k], ys_probe, RN[np.argmin(np.abs(phis_probe - phis[k]))]) for k in range(n)]) + 0.008
        a = s * s * (3 - 2 * s)
        rad = (1 - a) * rr + a * hug
        stand.append(ring(rad, y, phis))
        fold_r, fold_y = rad, y
    # the fall: from the fold, out and down onto the jacket (a quadratic curve that leaves the fold outwards and
    # meets the jacket from above), its edge 4 mm off the jacket
    fall = []
    for t in np.linspace(0, 1, fall_rows):
        phis = u * (np.pi - (g_fold + (g_edge - g_fold) * t))
        rr = np.interp(phis, A, R); yy = np.interp(phis, A, Y)
        fr = np.interp(phis, u * (np.pi - g_fold), fold_r); fy = np.interp(phis, u * (np.pi - g_fold), fold_y)
        er = np.maximum(rr + prof(phis, 'spread'), fr + 0.003)
        # straight down onto the jacket; where that misses (in front of the chest) a little further in
        ey = np.full(n, np.nan)
        for k in range(12):
            miss = np.where(np.isnan(ey))[0]
            if not len(miss):
                break
            er[miss] = np.maximum(er[miss] - (0.004 if k else 0.0), fr[miss] + 0.003)
            loc, ri, _ = down.intersects_location(ring(er[miss], fy[miss] + 0.05, phis[miss]),
                                                  np.tile([0, -1.0, 0], (len(miss), 1)), multiple_hits=False)
            near = loc[:, 1] > fy[miss[ri]] - max_drop            # not the chest far below
            ey[miss[ri[near]]] = loc[near, 1] + 0.004
        ey[np.isnan(ey)] = (yy - 0.01)[np.isnan(ey)]
        ey = np.clip(ey, fy - prof(phis, 'drop'), fy - 0.006)
        # the edge runs smoothly along the collar (single rays catch the jacket's folds)
        er = ndimage.gaussian_filter1d(er, 2.0, mode='nearest'); ey = ndimage.gaussian_filter1d(ey, 2.0, mode='nearest')
        cr, cy = er + 0.003, fy + 0.002
        rad = (1 - t) ** 2 * fr + 2 * t * (1 - t) * cr + t ** 2 * er
        y = (1 - t) ** 2 * fy + 2 * t * (1 - t) * cy + t ** 2 * ey
        fall.append(ring(rad, y, phis))
    stand = np.stack(stand); fall = np.stack(fall)               # (rows, n, 3)
    sheet = np.concatenate([stand, fall[1:]])                    # one sheet: up the stand, over the fold, down the fall
    rows = len(sheet)
    # the sheet's outward side (away from the neck on the stand, away from the body on the fall)
    d_row = np.gradient(sheet, axis=0); d_col = np.gradient(sheet, axis=1)
    nrm = np.cross(d_col, d_row)
    radial = sheet - c; radial[..., 1] = 0
    # one orientation for the whole sheet, taken on the stand where outwards is plainly away from the neck
    flip = np.sign((nrm[:rings - 1] * radial[:rings - 1]).sum())
    nrm = nrm * flip / (np.linalg.norm(nrm, axis=-1, keepdims=True) + 1e-12)
    outer = sheet + 0.5 * thick * nrm; inner_s = sheet - 0.5 * thick * nrm
    Po = outer.reshape(-1, 3); Pi = inner_s.reshape(-1, 3)
    To = grid_tris(rows, n)
    # wind the outer face outwards
    tri = Po[To]; fn = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    if (fn * nrm.reshape(-1, 3)[To[:, 0]]).sum() < 0:
        To = To[:, ::-1]
    Ti = To[:, ::-1] + len(Po)
    P = np.vstack([Po, Pi])
    # close the sheet's edges (the neckline row, the fall's edge row and the two ends), each strip facing away
    # from the sheet
    rim, away = [], []
    for row, sgn in ((0, -1), (rows - 1, 1)):
        ids = row * n + np.arange(n)
        for j in range(n - 1):
            a, b = ids[j], ids[j + 1]
            rim += [(a, b + len(Po), b), (a, a + len(Po), b + len(Po))]
            away += [sgn * d_row.reshape(-1, 3)[a]] * 2
    for j, sgn in ((0, -1), (n - 1, 1)):
        ids = np.arange(rows) * n + j
        for i in range(rows - 1):
            a, b = ids[i], ids[i + 1]
            rim += [(a, b, b + len(Po)), (a, b + len(Po), a + len(Po))]
            away += [sgn * d_col.reshape(-1, 3)[a]] * 2
    rim = np.array(rim); away = np.array(away)
    fn = np.cross(P[rim[:, 1]] - P[rim[:, 0]], P[rim[:, 2]] - P[rim[:, 0]])
    bad = (fn * away).sum(1) < 0
    rim[bad] = rim[bad][:, ::-1]
    T = np.vstack([To, Ti, rim])
    inner = np.zeros(len(P), bool)
    inner[len(Po) + np.arange(rings * n)] = True                 # the stand's inner face, rows from the neckline up
    order = np.concatenate([len(Po) + np.arange(rings * n), np.setdiff1d(np.arange(len(P)), len(Po) + np.arange(rings * n))])
    # put the stand's inner face first so that P[inner] keeps its row order (follow_collar reshapes it)
    remap = np.empty(len(P), int); remap[order] = np.arange(len(P))
    P = P[order]; T = remap[T]; inner = inner[order]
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
