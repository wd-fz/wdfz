import numpy as np
import scipy.sparse as sp


def weld(V, T, tol=1e-6):
    """Merge coincident vertices. Returns welded V, T, and map old->new."""
    key = np.round(V / tol).astype(np.int64)
    _, idx, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = inv.reshape(-1)
    return V[idx], inv[T], inv


def vertex_normals(V, T):
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    vn = np.zeros_like(V)
    for k in range(3):
        np.add.at(vn, T[:, k], n)
    return vn / (np.linalg.norm(vn, axis=1, keepdims=True) + 1e-12)


def adjacency(T, n):
    i = np.concatenate([T[:, 0], T[:, 1], T[:, 2], T[:, 1], T[:, 2], T[:, 0]])
    j = np.concatenate([T[:, 1], T[:, 2], T[:, 0], T[:, 0], T[:, 1], T[:, 2]])
    A = sp.coo_matrix((np.ones(len(i)), (i, j)), shape=(n, n)).tocsr()
    A.data[:] = 1
    return A


def laplacian(T, n):
    A = adjacency(T, n)
    d = np.asarray(A.sum(1)).ravel()
    d[d == 0] = 1
    return sp.eye(n) - sp.diags(1 / d) @ A


def cotan_laplacian(V, T):
    n = len(V)
    I, J, W = [], [], []
    for a, b, c in ((0, 1, 2), (1, 2, 0), (2, 0, 1)):
        u = V[T[:, a]] - V[T[:, c]]
        w = V[T[:, b]] - V[T[:, c]]
        cot = (u * w).sum(1) / (np.linalg.norm(np.cross(u, w), axis=1) + 1e-12)
        cot = np.clip(cot, -10, 10) * 0.5
        I += [T[:, a], T[:, b]]; J += [T[:, b], T[:, a]]; W += [cot, cot]
    I = np.concatenate(I); J = np.concatenate(J); W = np.concatenate(W)
    Wm = sp.coo_matrix((W, (I, J)), shape=(n, n)).tocsr()
    d = np.asarray(Wm.sum(1)).ravel()
    return sp.diags(d) - Wm
