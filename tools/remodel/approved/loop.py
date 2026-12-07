"""Loop subdivision with boundary rules; carries per-vertex attributes linearly."""
import numpy as np


def loop_subdivide(V, T, attrs=()):
    n = len(V)
    E = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1)
    opp = np.concatenate([T[:, 2], T[:, 0], T[:, 1]])
    key = E[:, 0].astype(np.int64) * n + E[:, 1]
    uk, inv, cnt = np.unique(key, return_inverse=True, return_counts=True)
    ne = len(uk)
    ea = (uk // n).astype(int); eb = (uk % n).astype(int)
    # opposite vertices per unique edge
    o1 = np.full(ne, -1); o2 = np.full(ne, -1)
    order = np.argsort(inv, kind='stable')
    first = np.ones(len(inv), bool); first[1:] = inv[order][1:] != inv[order][:-1]
    o1[inv[order][first]] = opp[order][first]
    sec = ~first
    o2[inv[order][sec]] = opp[order][sec]
    boundary = cnt == 1
    newv = 0.5 * (V[ea] + V[eb])
    inter = ~boundary
    newv[inter] = 0.375 * (V[ea[inter]] + V[eb[inter]]) + 0.125 * (V[o1[inter]] + V[o2[inter]])
    # vertex rules
    nb_sum = np.zeros_like(V); val = np.zeros(n)
    np.add.at(nb_sum, ea, V[eb]); np.add.at(nb_sum, eb, V[ea])
    np.add.at(val, ea, 1); np.add.at(val, eb, 1)
    beta = np.where(val > 3, 3.0 / (8 * np.maximum(val, 1)), 3.0 / 16)
    oldv = (1 - val * beta)[:, None] * V + beta[:, None] * nb_sum
    bsum = np.zeros_like(V); bval = np.zeros(n)
    np.add.at(bsum, ea[boundary], V[eb[boundary]]); np.add.at(bsum, eb[boundary], V[ea[boundary]])
    np.add.at(bval, ea[boundary], 1); np.add.at(bval, eb[boundary], 1)
    isb = bval > 0
    oldv[isb] = 0.75 * V[isb] + 0.125 * bsum[isb]
    NV = np.vstack([oldv, newv])
    e01 = n + inv[:len(T)]; e12 = n + inv[len(T):2 * len(T)]; e20 = n + inv[2 * len(T):]
    a, b, c = T[:, 0], T[:, 1], T[:, 2]
    NT = np.vstack([np.stack([a, e01, e20], 1), np.stack([e01, b, e12], 1),
                    np.stack([e20, e12, c], 1), np.stack([e01, e12, e20], 1)])
    out = []
    for A in attrs:
        out.append(np.vstack([A, 0.5 * (A[ea] + A[eb])]))
    return NV, NT, out
