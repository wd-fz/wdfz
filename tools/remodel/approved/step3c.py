"""Assemble R01 geometry: fitted body + collar + camera strap + camera; fingers closed."""
import numpy as np, pickle
import trimesh
from scipy.interpolate import splprep, splev
from scipy.spatial import cKDTree
from parts import boundary_loops, collar, polo_collar, ribbon, project_to_surface, box, cylinder_z, squeeze_fingers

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
    if nm.startswith('hand'):
        P = squeeze_fingers(P)
    parts[nm] = dict(V=P, T=tt, W=W[idx])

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
under = (hv[:, 1] < np.interp(ang_h, A3, Y3) - 0.004) & (r_h > np.interp(ang_h, A3, R3) - 0.004)
keep_t = ~under[hd['T']].all(1)
used = np.unique(hd['T'][keep_t]); remap = -np.ones(len(hv), int); remap[used] = np.arange(len(used))
hd['T'] = remap[hd['T'][keep_t]]; hd['V'] = hv[used]; hd['W'] = hd['W'][used]
print('head bust removed: verts', int((~np.isin(np.arange(len(hv)), used)).sum()))
head_mesh = trimesh.Trimesh(hd['V'], hd['T'], process=False)
Pc, Tc, inner = collar(jk['V'][neck], head_mesh, gap_top=1.35)
tree = cKDTree(jk['V'])
_, nn = tree.query(Pc)
parts['collar'] = dict(V=Pc, T=Tc, W=jk['W'][nn], noproj=inner)
Pp, Tp = polo_collar(head_mesh, lc, loopP[:, 1].min() - 0.002, loopP[:, 1].min() + 0.045)
_, nnh = cKDTree(hd['V']).query(Pp)
parts['polo'] = dict(V=Pp, T=Tp, W=hd['W'][nnh])
print('collar', len(Pc), 'y', Pc[:, 1].min().round(3), Pc[:, 1].max().round(3))

# --- strap: front runs on the jacket, then around the collar at the nape
body = trimesh.Trimesh(np.vstack([jk['V'], Pc]), np.vstack([jk['T'], Tc + len(jk['V'])]), process=False)
s = 555.6195965417867
X = lambda u: (194.8 - (u - 1)) / s
Y = lambda v: (980 - v) / s
lug = {+1: (X(177.5), Y(332.5)), -1: (X(237.5), Y(332.5))}
top = {+1: (X(162.5), Y(205)), -1: (X(235.0), Y(205))}
c = jk['V'][neck].mean(0)


def front_path(sg):
    pts, dirs = [], []
    for t in np.linspace(0, 1.08, 14):          # a little past the collar point, tucked under the flap
        x = lug[sg][0] + (top[sg][0] - lug[sg][0]) * t
        y = lug[sg][1] + (top[sg][1] - lug[sg][1]) * t
        pts.append((x, y, -0.3)); dirs.append((0, 0, -1.0))
    out, nrm = project_to_surface(body, np.array(pts), np.array(dirs), offset=0.004)
    out[-2:] -= nrm[-2:] * 0.006                # last samples sink under the painted collar edge
    return out, nrm


def nape_path():
    """Over the collar at the back of the neck; the ends slip under the collar at the sides."""
    phis = np.linspace(1.75, -1.75, 40)
    pts, dirs, sink = [], [], []
    for phi in phis:
        dvec = np.array([np.sin(phi), 0, np.cos(phi)])
        y = 1.481 - 0.022 * (abs(phi) / 1.75) ** 2
        pts.append((c[0] + dvec[0] * 0.05, y, c[2] + dvec[2] * 0.05)); dirs.append(dvec)
        sink.append(np.clip((abs(phi) - 1.25) / 0.4, 0, 1))
    out, nrm = project_to_surface(body, np.array(pts), np.array(dirs), offset=0.003)
    out -= nrm * (np.array(sink)[:, None] * 0.011)
    return out, nrm


def smooth_ribbon(path, nrm, n):
    tck, u = splprep(path.T, s=1e-5, k=3)
    uu = np.linspace(0, 1, n)
    p = np.array(splev(uu, tck)).T
    nn = np.array([np.interp(uu, u, nrm[:, k]) for k in range(3)]).T
    nn /= np.linalg.norm(nn, axis=1, keepdims=True)
    return p, nn


pieces = []
for sg in (+1, -1):
    p, nn = front_path(sg)
    pieces.append(smooth_ribbon(p, nn, 60))
p, nn = nape_path()
pieces.append(smooth_ribbon(p, nn, 70))
Ps, Ts, UVs, Ls = [], [], [], 0.0
off = 0
for p, nn in pieces:
    P_, T_, UV_, L_ = ribbon(p, nn, width=0.0125)
    UV_[:, 1] *= L_
    Ps.append(P_); Ts.append(T_ + off); UVs.append(UV_); off += len(P_); Ls = max(Ls, L_)
Ps = np.vstack(Ps); Ts = np.vstack(Ts); UVs = np.vstack(UVs)
UVs[:, 1] /= Ls
tree_b = cKDTree(np.vstack([jk['V'], Pc]))
Wb = np.vstack([jk['W'], parts['collar']['W']])
_, nn = tree_b.query(Ps)
parts['strap'] = dict(V=Ps, T=Ts, W=Wb[nn], UV=UVs, length=Ls)
print('strap length', round(Ls, 3))

# --- camera: body and lens, back resting on the jacket
cx, cy = (X(179) + X(239)) / 2, (Y(330) + Y(370)) / 2
ray = trimesh.ray.ray_triangle.RayMeshIntersector(body)
loc, _, _ = ray.intersects_location([[cx, cy, -1.0]], [[0, 0, 1.0]])
zf = loc[:, 2].min()
depth = 0.026
bw = X(179) - X(239); bh = bw * 105 / 176          # keep the close-up's aspect (176 x 105 px)
Pb, Tb, Fb = box((cx, cy, zf - 0.004 - depth / 2), (bw, bh, depth))
lx, ly = X(179) - bw * 101 / 176, cy + bh / 2 - bh * 67 / 105   # lens centre as in the close-up
Pl, Tl, Kl = cylinder_z((lx, ly), 0.0222, zf - 0.004 - depth, zf - 0.004 - depth - 0.016)
_, nn = tree.query([[cx, cy, zf]])
wcam = jk['W'][nn[0]]
parts['camera_body'] = dict(V=Pb, T=Tb, W=np.repeat(wcam[None], len(Pb), 0), faces=Fb)
parts['camera_lens'] = dict(V=Pl, T=Tl, W=np.repeat(wcam[None], len(Pl), 0), kind=Kl, centre=(lx, ly), radius=0.0222)
print('camera centre', round(cx, 3), round(cy, 3), 'jacket front z', round(zf, 3))
pickle.dump(parts, open('step3c.pkl', 'wb'))
