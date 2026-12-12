"""Remove the high-frequency part of the face warp on the cheeks, jaw and temples."""
import paths
import numpy as np
from glbio import Glb
from meshutil import weld, adjacency


def warp_residual(V0_head, T_head):
    g = Glb(paths.TEMPLATE)
    P = {p['material']: p for p in g.primitives()}
    sk = P['Skin']
    Vt, Tt, _ = weld(sk['POSITION'].astype(float), sk['indices'])
    s1 = np.load(paths.WORK + '/step1_face.npz')
    Vw = s1['welded']
    # head component vertex order = sorted welded indices of the big component
    import scipy.sparse.csgraph as cg
    n, lab = cg.connected_components(adjacency(s1['T'], len(Vw)))
    big = np.argmax(np.bincount(lab))
    idx = np.where(lab == big)[0]
    assert np.allclose(Vw[idx], V0_head), 'head order mismatch'
    Dw = Vw[idx] - Vt[idx]
    A = adjacency(T_head, len(V0_head)).astype(float)
    deg = np.asarray(A.sum(1)).ravel(); deg[deg == 0] = 1
    x, y, z = V0_head.T
    feature = (np.abs(x) < 0.040) & (y > 1.50) & (y < 1.645) & (z < -0.09)
    alpha = np.ones(len(V0_head))
    # soft border around the feature box
    dx = np.clip((np.abs(x) - 0.040) / 0.012, 0, 1)
    dy = np.maximum(np.clip((1.50 - y) / 0.012, 0, 1), np.clip((y - 1.645) / 0.012, 0, 1))
    alpha = np.maximum(dx, dy)
    alpha[z > -0.06] = 1.0
    Ds = Dw.copy()
    for _ in range(60):
        avg = (A @ Ds) / deg[:, None]
        Ds = Ds + 0.5 * alpha[:, None] * (avg - Ds)
    return Dw - Ds   # high-frequency residual to subtract
