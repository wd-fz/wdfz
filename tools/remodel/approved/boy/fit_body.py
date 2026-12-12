"""Silhouette fit: push contour vertices to the approved outline, regularised by a smooth field."""
import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import splu
from scipy.spatial import cKDTree
from scipy import ndimage
from raster import zbuffer
from meshutil import adjacency


def graph_laplacian(T, V, comp, radius=0.025, cross_w=0.5, keep=None):
    """keep: optional filter on the pairs of nearby vertices of different parts that are tied together
    (a function of the (m, 2) pairs giving a mask of those to keep)."""
    n = len(V)
    A = adjacency(T, n).astype(float)
    tree = cKDTree(V)
    pairs = tree.query_pairs(radius, output_type='ndarray')
    pairs = pairs[comp[pairs[:, 0]] != comp[pairs[:, 1]]]
    if keep is not None:
        pairs = pairs[keep(pairs)]
    if len(pairs):
        C = sp.coo_matrix((np.full(len(pairs), cross_w), (pairs[:, 0], pairs[:, 1])), shape=(n, n))
        A = A + C + C.T
    d = np.asarray(A.sum(1)).ravel(); d[d == 0] = 1
    return sp.eye(n) - sp.diags(1 / d) @ A


def contour_targets(V, T, view, target, ignore, max_px=24, min_px=0.6, free_tri=None):
    """Return vertex ids and metric displacement vectors (3) with a weight per constraint."""
    uv, depth = view.project(V)
    H, W = target.shape
    zb, tid, bary = zbuffer(uv, depth, T, (H, W))
    sil = tid >= 0
    inner = sil & ~ndimage.binary_erosion(sil)
    sd = ndimage.distance_transform_edt(~sil) - ndimage.distance_transform_edt(sil)
    sd = ndimage.gaussian_filter(sd, 1.0)
    gy, gx = np.gradient(sd)
    ys, xs = np.nonzero(inner)
    nx = gx[ys, xs]; ny = gy[ys, xs]
    nl = np.hypot(nx, ny) + 1e-9
    nx /= nl; ny /= nl
    ids, disp = [], []
    for k in range(len(ys)):
        y, x = ys[k], xs[k]
        if ignore[y, x]:
            continue
        inside = target[y, x]
        found = None
        for step in np.arange(0.5, max_px, 0.5):
            sgn = 1 if inside else -1
            px = x + 0.5 + sgn * step * nx[k]; py = y + 0.5 + sgn * step * ny[k]
            ix, iy = int(px), int(py)
            if ix < 0 or iy < 0 or ix >= W or iy >= H:
                break
            if ignore[iy, ix]:
                break
            if target[iy, ix] != inside:
                found = sgn * (step - 0.5)
                break
        if found is None or abs(found) < min_px:
            if found is not None:
                pass
            continue
        t = tid[y, x]
        if free_tri is not None and not free_tri[t]:
            continue
        tri = T[t]
        # vertex of the hit triangle closest to the boundary pixel
        dv = np.hypot(uv[tri, 0] - (x + 0.5), uv[tri, 1] - (y + 0.5))
        vi = tri[np.argmin(dv)]
        du, dvv = found * nx[k], found * ny[k]
        ids.append(vi); disp.append((du, dvv))
    if not ids:
        return np.zeros(0, int), np.zeros((0, 3))
    ids = np.array(ids); disp = np.array(disp)
    # pixel displacement -> metric displacement in this view's axes
    s = view.scale
    D = np.zeros((len(ids), 3)); M = np.zeros((len(ids), 3))
    if view.name == 'front':
        D[:, 0] = -disp[:, 0] / s; M[:, 0] = 1
    elif view.name == 'back':
        D[:, 0] = disp[:, 0] / s; M[:, 0] = 1
    else:
        D[:, 2] = disp[:, 0] / s; M[:, 2] = 1
    D[:, 1] = -disp[:, 1] / s; M[:, 1] = 1
    # average duplicates
    uniq, inv = np.unique(ids, return_inverse=True)
    Ds = np.zeros((len(uniq), 3)); Ms = np.zeros((len(uniq), 3)); cnt = np.zeros(len(uniq))
    np.add.at(Ds, inv, D * M); np.add.at(Ms, inv, M); np.add.at(cnt, inv, 1)
    Ds = Ds / np.maximum(Ms, 1)
    return uniq, Ds, (Ms > 0)


def fit(V, T, comp, views, targets, ignores, iterations=10, lam=(3.0, 0.3), mu=None, view_w=None, free=None):
    V = V.copy()
    L = graph_laplacian(T, V, comp)
    LtL = (L.T @ L).tocsc()
    n = len(V)
    mu = np.full(n, 1e-3) if mu is None else mu
    view_w = view_w or {k: 1.0 for k in views}
    log = []
    for it in range(iterations):
        lam_it = lam[0] * (lam[1] / lam[0]) ** (it / max(1, iterations - 1))
        Wd = np.zeros((n, 3)); B = np.zeros((n, 3))
        total = 0
        for name, view in views.items():
            ids, D, M = contour_targets(V, T, view, targets[name], ignores[name],
                                        free_tri=None if free is None else free[T].all(1))
            total += len(ids)
            w = view_w[name]
            Wd[ids] += w * M; B[ids] += w * M * D
        for axis in range(3):
            A = lam_it * LtL + sp.diags(mu + Wd[:, axis])
            solve = splu(A.tocsc(),permc_spec="MMD_AT_PLUS_A",diag_pivot_thresh=0.0)
            d = solve.solve(B[:, axis])
            V[:, axis] += d
        log.append((it, total, lam_it))
        print('iteration', it, 'constraints', total, 'lambda', round(lam_it, 3), flush=True)
    return V, log
