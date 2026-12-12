import paths
import numpy as np, json
from glbio import Glb
from meshutil import weld, adjacency
import scipy.sparse.csgraph as cg
from loop import loop_subdivide

g = Glb(paths.TEMPLATE)
P = {p['material']: p for p in g.primitives()}
NJ = len(g.doc['skins'][0]['joints'])


def dense_weights(p):
    J = p['JOINTS_0'].astype(int); W = p['WEIGHTS_0'].astype(float)
    D = np.zeros((len(J), NJ))
    for k in range(4):
        np.add.at(D, (np.arange(len(J)), J[:, k]), W[:, k])
    return D / D.sum(1, keepdims=True)


s1 = np.load('step1_face.npz')
parts = []  # (name, V, T, weights)
# skin: head and hands
skin = P['Skin']
Vs, Ts, inv = s1['welded'], s1['T'], s1['inv']
Ws = np.zeros((len(Vs), NJ)); Ws[inv] = dense_weights(skin)
n, lab = cg.connected_components(adjacency(Ts, len(Vs)))
for k in range(n):
    sel = lab == k
    idx = np.where(sel)[0]; remap = -np.ones(len(Vs), int); remap[idx] = np.arange(len(idx))
    tt = Ts[sel[Ts[:, 0]]]
    name = 'head' if sel.sum() > 3000 else ('handL' if Vs[idx, 0].mean() > 0 else 'handR')
    parts.append((name, Vs[idx], remap[tt], Ws[idx]))
# clothes: the top (called the jacket here, R03's is a T-shirt) and the trousers, subdivided once. Most
# templates keep both in one material; R03's T-shirt has a material of its own (items.py 'cloth')
for cm in paths.CFG.get('cloth', ('male_casualsuit02',)):
    c = P[cm]
    Vc, Tc, invc = weld(c['POSITION'].astype(float), c['indices'])
    Wc = np.zeros((len(Vc), NJ)); Wc[invc] = dense_weights(c)
    n, lab = cg.connected_components(adjacency(Tc, len(Vc)))
    for k in range(n):
        sel = lab == k
        idx = np.where(sel)[0]; remap = -np.ones(len(Vc), int); remap[idx] = np.arange(len(idx))
        tt = remap[Tc[sel[Tc[:, 0]]]]
        v, t, (w,) = loop_subdivide(Vc[idx], tt, (Wc[idx],))
        name = 'jacket' if Vc[idx, 1].mean() > 0.9 else 'trousers'
        parts.append((name, v, t, w))
# shoes
sh = P[paths.CFG['shoes']]
Vh, Th, invh = weld(sh['POSITION'].astype(float), sh['indices'])
Wh = np.zeros((len(Vh), NJ)); Wh[invh] = dense_weights(sh)
n, lab = cg.connected_components(adjacency(Th, len(Vh)))
for k in range(n):
    sel = lab == k
    idx = np.where(sel)[0]; remap = -np.ones(len(Vh), int); remap[idx] = np.arange(len(idx))
    tt = remap[Th[sel[Th[:, 0]]]]
    side = 'L' if Vh[idx, 0].mean() > 0 else 'R'
    kind = 'shoe' if len(idx) > 300 else 'sole'
    parts.append((kind + side, Vh[idx], tt, Wh[idx]))
for p in parts:
    print(p[0], len(p[1]), len(p[2]))

V = np.concatenate([p[1] for p in parts]); off = 0; T = []; comp = []
for k, p in enumerate(parts):
    T.append(p[2] + off); off += len(p[1]); comp += [k] * len(p[1])
T = np.concatenate(T); comp = np.array(comp)
np.savez_compressed('step2_body.npz', V0=V, V=V, T=T, comp=comp, names=np.array([p[0] for p in parts]),
         W=np.concatenate([p[3] for p in parts]))
