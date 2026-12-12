"""Assemble the fitted parts: body, jacket collar (a low stand, or folded with `collar_shape`) and shirt collar
(neither for a crew neck, `collar='none'`); then the item's own accessories."""
import numpy as np, pickle, importlib
import paths
import trimesh
from scipy.spatial import cKDTree
from parts import boundary_loops, collar, polo_collar
from neckcut import clip_mesh, follow_collar

d = np.load('step3b_s.npz')
V = d['V'].copy(); T = d['T']; comp = d['comp']; names = list(d['names']); W = d['W']
group = {nm: comp == k for k, nm in enumerate(names)}


def sub(sel):
    idx = np.where(sel)[0]; remap = -np.ones(len(V), int); remap[idx] = np.arange(len(idx))
    return idx, remap[T[sel[T].all(1)]]


parts = {}
for nm in names:
    idx, tt = sub(group[nm])
    P = V[idx].copy()
    parts[nm] = dict(V=P, T=tt, W=W[idx])

import tailor
tailor.rest(parts)
# --- collar on the jacket neckline
jk = parts['jacket']
loops = boundary_loops(jk['T'], len(jk['V']))
neck = max(loops, key=lambda l: jk['V'][l, 1].mean())

# drop the head's bust where it lies outside the neckline (under the jacket); keeps the neck and the V
hd = parts['head']
loopP = jk['V'][neck]; lc = loopP.mean(0)
ang_l = np.arctan2(loopP[:, 0] - lc[0], loopP[:, 2] - lc[2]); r_l = np.hypot(loopP[:, 0] - lc[0], loopP[:, 2] - lc[2])
o = np.argsort(ang_l)
A3 = np.concatenate([ang_l[o] - 2 * np.pi, ang_l[o], ang_l[o] + 2 * np.pi]); R3 = np.tile(r_l[o], 3)
hv = hd['V']
ang_h = np.arctan2(hv[:, 0] - lc[0], hv[:, 2] - lc[2]); r_h = np.hypot(hv[:, 0] - lc[0], hv[:, 2] - lc[2])
Y3 = np.tile(loopP[o, 1], 3)
# also anything wider than the neckline below the jaw: the template's shoulders would poke through the jacket there
face = (np.abs(hv[:, 0]) < 0.012) & (hv[:, 2] < -0.075) & (hv[:, 1] > 1.3) & (hv[:, 1] < 1.6)
chin_y = hv[face, 1].min()
# what lies outside the neckline and below it (or low under the jaw) goes; cut along that level set
# (min/max keep it continuous) so the edge is smooth instead of ragged whole triangles
f_below = (np.interp(ang_h, A3, Y3) - 0.004) - hv[:, 1]
f_low = (chin_y - 0.025) - hv[:, 1]
f_wide = r_h - (np.interp(ang_h, A3, R3) - 0.004)
n_before = len(hv)
hd['V'], hd['T'], hd['W'] = clip_mesh(hv, hd['T'], hd['W'], np.minimum(np.maximum(f_below, f_low), f_wide))
print('head bust cut: verts', n_before, '->', len(hd['V']))
head_mesh = trimesh.Trimesh(hd['V'], hd['T'], process=False)
tree = cKDTree(jk['V'])
Pc = Tc = None
if paths.CFG.get('collar') != 'none':              # R03's crew neck has neither collar nor shirt collar
    if paths.CFG.get('collar_shape'):                 # a folded collar (R02)
        from parts import fall_collar
        Pc, Tc, inner = fall_collar(jk['V'][neck], head_mesh, trimesh.Trimesh(jk['V'], jk['T'], process=False),
                                    paths.CFG['collar_shape'])
    else:                                                # a low stand collar (R01)
        Pc, Tc, inner = collar(jk['V'][neck], head_mesh, gap_top=1.35)
    _, nn = tree.query(Pc)
    parts['collar'] = dict(V=Pc, T=Tc, W=jk['W'][nn], noproj=inner)
    # the neck inside the collar moves with it and keeps clear of its inner face
    hd['V'], hd['W'], n_pull, n_follow = follow_collar(hd['V'], hd['W'], Pc, parts['collar']['W'], inner, lc, rings=7)
    print('neck in collar: pulled', n_pull, 'reweighted', n_follow)
    head_mesh = trimesh.Trimesh(hd['V'], hd['T'], process=False)
    Pp, Tp = polo_collar(head_mesh, lc, loopP[:, 1].min() - 0.002, loopP[:, 1].min() + paths.CFG.get('polo_top', 0.045))
    _, nnh = cKDTree(hd['V']).query(Pp)
    # the collar lies on the neck: it takes the neck's normals, or its band shades unlike the skin above its edge
    parts['polo'] = dict(V=Pp, T=Tp, W=hd['W'][nnh], N=head_mesh.vertex_normals[nnh])
    print('collar', len(Pc), 'y', Pc[:, 1].min().round(3), Pc[:, 1].max().round(3))

tailor.polo(parts["polo"])
# --- the item's accessories (R01: camera and strap)
importlib.import_module(paths.CFG['accessories']).build(parts, jk, neck, Pc, Tc, tree)
pickle.dump(parts, open('step3c.pkl', 'wb'))
