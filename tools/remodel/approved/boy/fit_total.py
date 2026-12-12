"""Silhouette fit that regularises the accumulated displacement (V - V0), not each increment."""
import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import splu
from fit_body import contour_targets, graph_laplacian


def fit_total(V0, Vstart, T, comp, views, targets, ignores, iterations=10, lam=(20.0, 5.0), mu=None,
              view_w=None, free=None, L=None, anchor=None):
    """anchor: optional (n,) weights pulling the total displacement toward zero (keeps detail regions)."""
    V = Vstart.copy()
    if L is None:
        L = graph_laplacian(T, V0, comp)
    LtL = (L.T @ L).tocsr()
    n = len(V)
    mu = np.full(n, 1e-3) if mu is None else mu
    anchor = np.zeros(n) if anchor is None else anchor
    view_w = view_w or {k: 1.0 for k in views}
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
        Dacc = V - V0
        for axis in range(3):
            A = lam_it * LtL + sp.diags(mu + anchor + Wd[:, axis])
            rhs = B[:, axis] - lam_it * (LtL @ Dacc[:, axis]) - anchor * Dacc[:, axis]
            d = splu(A.tocsc(),permc_spec="MMD_AT_PLUS_A",diag_pivot_thresh=0.0).solve(rhs)
            V[:, axis] += d
        print('iteration', it, 'constraints', total, 'lambda', round(lam_it, 2), flush=True)
    return V
