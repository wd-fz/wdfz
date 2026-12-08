"""Ears moved to where the side panel shows them (items with side_ear in items.py).

The face warp (fit_face.py) follows the face's landmarks; the ears only follow the pins on the skull. On
R02 the template's ears sat about 3 cm in front of the photo's, and after the warp one ear was still
1.5 cm forward: the side view then painted the photo's ear behind the model's and the skin of the ear onto
the hair behind it. The ears are found on the template, where they are clean and symmetric, as the
vertices standing out of a heavily smoothed head, and each moves (with the skin round it, fading out over a
few centimetres) so that its box matches the photo's ear box in height and depth."""
import numpy as np
import scipy.sparse.csgraph as cg
from scipy.spatial import cKDTree
import paths
from glbio import Glb
from meshutil import weld, adjacency, vertex_normals


def template_head():
    """The template's head (the largest piece of its skin), in the order step1_face.py keeps it."""
    g = Glb(paths.TEMPLATE)
    P = {p['material']: p for p in g.primitives()}
    Vw, Tw, _ = weld(P['Skin']['POSITION'].astype(float), P['Skin']['indices'])
    n, lab = cg.connected_components(adjacency(Tw, len(Vw)))
    big = lab == np.argmax(np.bincount(lab))
    idx = np.where(big)[0]; remap = -np.ones(len(Vw), int); remap[idx] = np.arange(len(idx))
    return Vw[idx], remap[Tw[big[Tw].all(1)]]


def find(V, T, depth=0.004, iters=60):
    """Vertex ids of each ear ('-X', '+X'): standing more than `depth` out of the head smoothed `iters` times."""
    A = adjacency(T, len(V)).astype(float)
    deg = np.asarray(A.sum(1)).ravel(); deg[deg == 0] = 1
    S = V.copy()
    for _ in range(iters):
        S = 0.5 * S + 0.5 * (A @ S) / deg[:, None]
    prom = ((V - S) * vertex_normals(S, T)).sum(1)
    out = {}
    for name, sgn in (('-X', -1), ('+X', 1)):
        sel = (prom > depth) & (sgn * V[:, 0] > 0.045) & (V[:, 1] > V[:, 1].max() - 0.22)
        ids = np.where(sel)[0]
        n, lab = cg.connected_components(A[ids][:, ids], directed=False)
        # the ear is the piece that stands furthest out to the side (the brow and cheekbones stand out too)
        big = [k for k in range(n) if (lab == k).sum() >= 30]
        k = max(big, key=lambda k: np.abs(V[ids[lab == k], 0]).mean())
        out[name] = ids[lab == k]
    # one ear can run into the cheek next to it (R03's template, on -X: 184 vertices against 107): that side
    # takes the mirror of the other ear (the templates are symmetric)
    a, b = len(out['-X']), len(out['+X'])
    if max(a, b) > 1.4 * min(a, b):
        small, big = ('-X', '+X') if a < b else ('+X', '-X')
        dist, j = cKDTree(V).query(V[out[small]] * [-1, 1, 1])
        print('ears: %s has %d vertices, %s %d: %s takes the mirror of %s (%d of %d within 3 mm)'
              % ('-X', a, '+X', b, big, small, int((dist < 0.003).sum()), len(dist)), flush=True)
        out[big] = np.unique(j[dist < 0.003])
    return out


def photo_box(view, box):
    """Height and depth range (metres) of a (row0, row1, col0, col1) box in the side panel."""
    r0, r1, c0, c1 = box
    return (view.base - r1) / view.scale, (view.base - r0) / view.scale, (c0 - view.cx) / view.scale, (c1 - view.cx) / view.scale


def align(V, T, side_view, box, inner=0.008, outer=0.035):
    Vt, Tt = template_head()
    assert len(Vt) == len(V), 'head order mismatch'
    y0, y1, z0, z1 = photo_box(side_view, box)
    target = np.array([0.5 * (y0 + y1), 0.5 * (z0 + z1)])
    D = np.zeros_like(V)
    for name, ids in find(Vt, Tt).items():
        P = V[ids]
        cur = np.array([0.5 * (P[:, 1].min() + P[:, 1].max()), 0.5 * (P[:, 2].min() + P[:, 2].max())])
        delta = target - cur
        sgn = 1 if name == '+X' else -1
        dist, _ = cKDTree(P).query(V)
        w = np.clip((outer - dist) / (outer - inner), 0, 1)
        w = w * w * (3 - 2 * w)                          # smoothstep
        w[sgn * V[:, 0] < 0.02] = 0                      # this side of the head only, away from the face's middle
        D[:, 1] += w * delta[0]; D[:, 2] += w * delta[1]
        print('ear', name, 'verts', len(ids), 'box y %.4f..%.4f z %.4f..%.4f' % (P[:, 1].min(), P[:, 1].max(), P[:, 2].min(), P[:, 2].max()),
              'moved', delta.round(4), flush=True)
    return V + D
