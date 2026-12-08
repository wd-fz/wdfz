import paths
import numpy as np
import scipy.sparse as sp
from refviews import load_views, with_right
from regions import ignore_mask
from fit_body import fit, graph_laplacian
from fit_rigid import fit_group, window_sil
from scipy import ndimage

views = load_views()
d = np.load('step2_body.npz')
V0 = d['V0']; T = d['T']; comp = d['comp']; names = list(d['names']); Wts = d['W']
group = {nm: comp == k for k, nm in enumerate(names)}
rigid = np.zeros(len(V0), bool)
for nm in names:
    if nm.startswith(('hand', 'shoe', 'sole')):
        rigid |= group[nm]
free = ~rigid & ~(group['trousers'] & (V0[:, 1] < 0.10))
targets, ignores = {}, {}
for k, v in views.items():
    ig, hm = ignore_mask(v)
    targets[k] = v.mask; ignores[k] = ig
mu = np.full(len(V0), 1e-3)
face = group['head'] & (V0[:, 2] < -0.085) & (V0[:, 1] > 1.47) & (V0[:, 1] < 1.66)
mu[face] = 0.08
mu[rigid] = 1e3
V = V0.copy()
VW = {'front': 1.0, 'side': 1.0, 'back': 0.5}
# the +X side takes the side panel mirrored, as in step2_body.py (items.py 'mirror_side')
if paths.CFG.get('mirror_side'):
    views = with_right(views); targets['right'] = targets['side']; ignores['right'] = ignores['side']; VW['right'] = 1.0


def skin(view):
    img = view.image
    r, g, b = img[..., 0], img[..., 1], img[..., 2]
    m = (r > 0.25) & (r > b * 1.08) & (r > g * 1.0) & (g >= r * paths.CFG.get('skin_gr', 0.0)) & view.mask   # bake.SKIN_GR
    return ndimage.binary_opening(m, iterations=1)


def win_of(V, idx, view, pad=22):
    uv, _ = view.project(V[idx])
    x0, y0 = np.floor(uv.min(0) - pad).astype(int); x1, y1 = np.ceil(uv.max(0) + pad).astype(int)
    return (max(x0, 0), max(y0, 0), min(x1, view.w), min(y1, view.h))


def sub_tris(T, sel):
    idx = np.where(sel)[0]; remap = -np.ones(len(sel), int); remap[idx] = np.arange(len(idx))
    return idx, remap[T[sel[T].all(1)]]


def fit_hands_and_shoes(V):
    jidx, jtt = sub_tris(T, group['jacket'])
    for nm, side_visible in (('handR', True), ('handL', False)):
        idx, tt = sub_tris(T, group[nm])
        pivot = V[idx][V[idx, 1].argmax()]
        vt = []; occ = {}
        # the +X arm has no panel from its side. Under short sleeves (R03, rigid_arms) it takes the side panel's
        # arm as well, as if it hung like the -X arm (a side view's outline is the same from either side): with
        # the front and back panels alone its depth was free, and it hung 4 cm back, 8 cm behind the other arm
        if paths.CFG.get('rigid_arms'):
            side_visible = True
        for vn in (['front', 'back'] + (['side'] if side_visible else [])):
            view = views[vn]
            win = win_of(V, idx, view)
            x0, y0, x1, y1 = win
            vt.append((view, skin(view)[y0:y1, x0:x1].astype(float), win, 1.0 if vn != 'back' else 0.5))
            occ[vn] = window_sil(V[jidx], jtt, view, win)
        newV, res = fit_group(V[idx], tt, pivot, vt, mode='hand', occluders=occ)
        print(nm, 'hand cost', round(res.fun, 4), 'theta', np.round(res.x, 3), flush=True)
        V[idx] = newV
    for side in 'LR':
        sel = group['shoe' + side] | group['sole' + side]
        idx, tt = sub_tris(T, sel)
        pivot = V[idx].mean(0); pivot[1] = 0.0
        oidx, ott = sub_tris(T, ~sel & (V[:, 1] < 0.35))
        vt = []; static = {}
        for vn in ['front', 'side', 'back']:
            view = views[vn]
            win = win_of(V, idx, view, pad=14)
            x0, y0, x1, y1 = win
            vt.append((view, view.mask[y0:y1, x0:x1].astype(float), win, 1.0 if vn != 'back' else 0.5))
            static[vn] = window_sil(V[oidx], ott, view, win)
        newV, res = fit_group(V[idx], tt, pivot, vt, mode='shoe', static=static,
                              scale_reg=paths.CFG.get('shoe_scale_reg', 0.0))
        print('shoe', side, 'cost', round(res.fun, 4), 'theta', np.round(res.x, 3), flush=True)
        V[idx] = newV
    return V


V, _ = fit(V, T, comp, views, targets, ignores, iterations=8, lam=(3.0, 0.4), mu=mu, view_w=VW, free=free)
V = fit_hands_and_shoes(V)
V, _ = fit(V, T, comp, views, targets, ignores, iterations=6, lam=(1.0, 0.3), mu=mu, view_w=VW, free=free)
# smooth the free-form displacement field
L = graph_laplacian(T, V0, comp)
A = (sp.eye(len(V0)) - L)  # neighbour average operator
Dsp = V - V0
movable = ~rigid
for _ in range(6):
    Dn = A @ Dsp
    Dsp[movable] = 0.5 * Dsp[movable] + 0.5 * Dn[movable]
V = V0 + Dsp
V, _ = fit(V, T, comp, views, targets, ignores, iterations=3, lam=(0.35, 0.3), mu=mu, view_w=VW, free=free)
V = fit_hands_and_shoes(V)
np.savez('step2c.npz', V0=V0, V=V, T=T, comp=comp, names=np.array(names), W=Wts)
