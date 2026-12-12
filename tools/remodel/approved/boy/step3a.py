import numpy as np
from scipy import ndimage
import paths
from refviews import load_views, with_right
from regions import ignore_mask
from fit_total import fit_total
from fit_body import graph_laplacian

views = load_views()
d = np.load('step2c.npz')
V0 = d['V0']; Vc = d['V']; T = d['T']; comp = d['comp']; names = list(d['names'])
group = {nm: comp == k for k, nm in enumerate(names)}
shoes = np.zeros(len(V0), bool)
for nm in names:
    if nm.startswith(('shoe', 'sole')):
        shoes |= group[nm]
hands = group['handL'] | group['handR']
rigid = shoes | hands
free = ~rigid & ~(group['trousers'] & (V0[:, 1] < 0.10))
targets, ignores = {}, {}
for k, v in views.items():
    ig, hm = ignore_mask(v)
    targets[k] = v.mask; ignores[k] = ig
VW = {'front': 1.0, 'side': 1.0, 'back': 0.5}
if paths.CFG.get('mirror_side'):   # the +X side takes the side panel mirrored, as in step2_body.py
    views = with_right(views); targets['right'] = targets['side']; ignores['right'] = ignores['side']; VW['right'] = 1.0
mu = np.full(len(V0), 1e-4)
face = group['head'] & (V0[:, 2] < -0.085) & (V0[:, 1] > 1.47) & (V0[:, 1] < 1.66)
anchor = np.zeros(len(V0)); anchor[face] = 0.05
mu[rigid] = 1e4
# start: template for deformable parts, fitted shoes; the hands stay the template's under long sleeves (R01, R02),
# R03's bare arms keep their fit (step2c.py: rigid, to the sheet's skin), or the wide trousers swallow the hands
V = V0.copy()
# Use the average of both sides to fit the two shoes, match both soles to the floor.
shoe_scale, shoe_angle, shoe_x, shoe_z = paths.CFG.get('shoe_fit', ([1.02,1.0,1.025], -.245, .134, -.047))
for side,sign in [('L',1),('R',-1)]:
    from scipy.spatial.transform import Rotation
    sel=group['shoe'+side] | group['sole'+side]
    pts=V0[sel].copy()
    cen=pts.mean(0);cen[1]=0
    new= ((pts-cen)*shoe_scale)@Rotation.from_rotvec([0,shoe_angle*sign,0]).as_matrix().T
    new+=np.array([shoe_x*sign,0,shoe_z])
    new[:,1]-=new[:,1].min()
    V[sel]=new
    print(side,'shoe',cen.round(4),new.min(0).round(4),new.max(0).round(4),flush=True)
if paths.CFG.get('rigid_arms'):
    V[hands] = Vc[hands]
    # where the sheet's hand lies against the thigh its outline has no gap there, and the fit pushed the trousers
    # out round the hand to its far edge: the fit leaves out the pixels where an arm is in front and a few round
    # them (an arm behind the body keeps the body's outline)
    from raster import zbuffer
    arm_tri = hands[T].all(1)
    for k, v in views.items():
        uv, depth = v.project(V)
        _, tid, _ = zbuffer(uv, depth, T, v.mask.shape)
        seen = (tid >= 0) & arm_tri[np.maximum(tid, 0)]
        ignores[k] = ignores[k] | ndimage.binary_dilation(seen, iterations=paths.CFG.get('arm_ignore_px', 5))
# hands: translate with the mean displacement of the sleeve cuff vertices near them (computed after fit)
keep = None
if paths.CFG.get('rigid_arms'):
    # the smoothing ties each vertex to the nearby ones of other parts: the template's arms hang against the
    # trousers and the T-shirt's sides, and moved with the fit, they dragged those out to the hands. A bare
    # arm keeps its ties only to the sleeve round it (from the sleeve's opening up)
    from parts import boundary_loops
    loops = boundary_loops(T[group['jacket'][T].all(1)], len(V0))
    sleeves = sorted(loops, key=lambda l: -abs(V0[l, 0].mean()))[:2]
    sleeve_y = min(V0[l, 1].min() for l in sleeves) - 0.01
    arm_top = hands & (V0[:, 1] > sleeve_y)
    jacket = group['jacket']

    def keep(p):
        a, b = p[:, 0], p[:, 1]
        return ~(hands[a] | hands[b]) | (arm_top[a] & jacket[b]) | (arm_top[b] & jacket[a])
    print('bare arms: tied to the sleeves above y %.3f' % sleeve_y, flush=True)
L = graph_laplacian(T, V0, comp, cross_w=0.15, keep=keep)
import sys
lam = (float(sys.argv[1]), float(sys.argv[2])) if len(sys.argv) > 2 else (40.0, 8.0)
V = fit_total(V0, V, T, comp, views, targets, ignores, iterations=10, lam=lam, mu=mu, anchor=anchor,
              view_w=VW, free=free, L=L)


def ease_loop(V, V0, T, cloth, loop, Q, reach):
    """Move an opening (a boundary loop of the cloth, in order) to Q; the cloth round it follows, the change fading
    out over `reach` of the template's surface (a harmonic extension)."""
    import scipy.sparse as sp
    from scipy.sparse.linalg import spsolve
    from scipy.spatial import cKDTree
    from meshutil import adjacency
    ct = T[cloth[T].all(1)]
    A = adjacency(ct, len(V)).tocsr().astype(float)
    V = V.copy()
    dist, _ = cKDTree(V0[loop]).query(V0)
    region = cloth & (dist < reach)
    region[loop] = False
    u = np.where(region)[0]
    M = sp.diags(np.asarray(A[u].sum(1)).ravel()) - A[u][:, u]
    rhs = A[u][:, loop] @ (Q - V[loop])
    V[u] += np.column_stack([spsolve(M.tocsc(), rhs[:, k]) for k in range(3)])
    V[loop] = Q
    return V


def even_hems(V, V0, T, cloth, hems, reach=0.05):
    """Lay each opening back on its plane and even it out along the loop (ease_loop)."""
    from parts import loop_order
    ct = T[cloth[T].all(1)]
    for hem in hems:
        hem = loop_order(ct, hem)
        P = V[hem]
        c = P.mean(0); n = np.linalg.svd(P - c)[2][2]
        dev = (P - c) @ n
        Q = P - np.outer(dev, n)
        for _ in range(3):                         # Taubin: evened out without shrinking
            for f in (0.5, -0.53):
                Q = Q + f * (0.5 * (np.roll(Q, 1, 0) + np.roll(Q, -1, 0)) - Q)
        V = ease_loop(V, V0, T, cloth, hem, Q, reach)
        print('hem at x %.3f: off its plane by up to %.4f, moved up to %.4f' % (c[0], np.abs(dev).max(),
              np.linalg.norm(Q - P, axis=1).max()), flush=True)
    return V


def even_neck(V, V0, T, cloth, neck, reach=0.06):
    """Lay the neckline symmetric about x = 0 (ease_loop): each point goes halfway to the mirror image of the point
    at the mirrored angle round the vertical axis through the loop's centre (x = 0)."""
    from parts import loop_order
    ct = T[cloth[T].all(1)]
    neck = loop_order(ct, neck)
    P = V[neck]
    zc = P[:, 2].mean()
    ang = np.arctan2(P[:, 0], P[:, 2] - zc)
    o = np.argsort(ang)
    Pm = np.stack([np.interp(-ang, ang[o], P[o, k], period=2 * np.pi) for k in range(3)], 1) * [-1, 1, 1]
    Q = 0.5 * (P + Pm)
    side = lambda X, s: X[s * P[:, 0] > 0.03, 1]
    print('neckline: height at -X %.3f..%.3f, +X %.3f..%.3f -> %.3f..%.3f; moved up to %.4f' % (
          side(P, -1).min(), side(P, -1).max(), side(P, 1).min(), side(P, 1).max(), side(Q, 1).min(), side(Q, 1).max(),
          np.linalg.norm(Q - P, axis=1).max()), flush=True)
    return ease_loop(V, V0, T, cloth, neck, Q, reach)


def lift_neck(V, V0, T, group, neck, views, acc, band=0.004, gap=0.004, reach=0.06):
    """Lift the neckline to `band` under the sheet's (acc.sheet_neckline) where it is lower, onto the neck: `gap`
    off the skin there (ease_loop). Where it is not lifted it stays."""
    import trimesh
    from parts import loop_order
    cloth = group['jacket']
    neck = loop_order(T[cloth[T].all(1)], neck)
    P = V[neck]
    head_mesh = trimesh.Trimesh(V, T[group['head'][T].all(1)], process=False)
    c = acc._neck_axis({'V': V[group['head']]}, P)
    phis = np.linspace(-np.pi, np.pi, 64, endpoint=False)
    y_sheet = acc.sheet_neckline(head_mesh, c, phis, views)
    ang = np.arctan2(P[:, 0] - c[0], P[:, 2] - c[2])
    y_t = np.maximum(P[:, 1], np.interp(ang, phis, y_sheet, period=2 * np.pi) - band)
    r = np.hypot(P[:, 0] - c[0], P[:, 2] - c[2])
    r_neck = acc._hits(head_mesh, c, ang, y_t) + gap
    w = np.clip((y_t - P[:, 1]) / 0.005, 0, 1) * np.isfinite(r_neck)
    r_t = r + w * (np.nan_to_num(r_neck, nan=0.0) - r)
    Q = np.column_stack([c[0] + r_t * np.sin(ang), y_t, c[2] + r_t * np.cos(ang)])
    # the neck's base is skewed (wider to the side at -X, to the back at +X): laid symmetric as in even_neck. Where
    # the skin then stands outside the neckline step3c.py cuts it away, where it is inside the band covers the gap
    zc = Q[:, 2].mean()
    a2 = np.arctan2(Q[:, 0], Q[:, 2] - zc); o = np.argsort(a2)
    Qm = np.stack([np.interp(-a2, a2[o], Q[o, k], period=2 * np.pi) for k in range(3)], 1) * [-1, 1, 1]
    Q = 0.5 * (Q + Qm)
    r_t = np.hypot(Q[:, 0] - c[0], Q[:, 2] - c[2]); y_t = Q[:, 1]
    at = lambda a: int(np.argmin(np.abs(np.angle(np.exp(1j * (ang - a))))))
    print('neckline lifted to the sheet: front %.3f -> %.3f, side %.3f -> %.3f, back %.3f -> %.3f; radius in by up '
          'to %.4f, out by up to %.4f' % (P[at(np.pi), 1], y_t[at(np.pi)], P[at(-np.pi / 2), 1], y_t[at(-np.pi / 2)],
                                          P[at(0.0), 1], y_t[at(0.0)], max(0, (r - r_t).max()), max(0, (r_t - r).max())),
          flush=True)
    return ease_loop(V, V0, T, cloth, neck, Q, reach)


def level_hem(V, V0, T, group, hem, views, acc, reach=0.10, gap=0.004):
    """Lay the hem at the sheet's height (acc.sheet_hem) all round, the cloth round it following over `reach`
    (ease_loop); the hem and the cloth it moves keep `gap` off the trousers."""
    import trimesh
    from parts import loop_order
    from scipy.spatial import cKDTree
    cloth = group['jacket']
    hem = loop_order(T[cloth[T].all(1)], hem)
    P = V[hem]
    c = P.mean(0)
    phi = np.arctan2(P[:, 0] - c[0], P[:, 2] - c[2])
    y_t = acc.sheet_hem(P, phi, views)
    trousers = trimesh.Trimesh(V, T[group['trousers'][T].all(1)], process=False)

    def off_trousers(X, g):
        # distance from the vertical axis through c to the trousers along each point's direction, plus g
        a = np.arctan2(X[:, 0] - c[0], X[:, 2] - c[2])
        r_tr = acc._hits(trousers, c, a, X[:, 1]) + g
        r = np.hypot(X[:, 0] - c[0], X[:, 2] - c[2])
        k = np.where(np.isfinite(r_tr), np.maximum(r, r_tr) / np.maximum(r, 1e-9), 1.0)
        X = X.copy(); X[:, 0] = c[0] + (X[:, 0] - c[0]) * k; X[:, 2] = c[2] + (X[:, 2] - c[2]) * k
        return X
    Q = P.copy(); Q[:, 1] = y_t
    for _ in range(3):                         # Taubin: evened out without shrinking
        for f in (0.5, -0.53):
            Q = Q + f * (0.5 * (np.roll(Q, 1, 0) + np.roll(Q, -1, 0)) - Q)
    Q = off_trousers(Q, gap)
    V = ease_loop(V, V0, T, cloth, hem, Q, reach)
    dist, _ = cKDTree(V0[hem]).query(V0)
    near = np.where(cloth & (dist < reach))[0]
    before = V[near].copy()
    V[near] = off_trousers(V[near], 0.5 * gap)
    at = lambda a: int(np.argmin(np.abs(np.angle(np.exp(1j * (phi - a))))))
    print('hem laid at the sheet\'s: front %.3f -> %.3f, -X %.3f -> %.3f, +X %.3f -> %.3f, back %.3f -> %.3f; '
          'cloth pushed off the trousers: %d verts, up to %.4f' % tuple(
              [v for a in (np.pi, -np.pi / 2, np.pi / 2, 0.0) for v in (P[at(a), 1], Q[at(a), 1])]
              + [int((np.abs(V[near] - before).sum(1) > 1e-6).sum()), np.linalg.norm(V[near] - before, axis=1).max()]),
          flush=True)
    return V


def even_neck_skin(V, T, head, acc, y0=1.462, y1=1.478):
    """Lay the neck's base symmetric about x = 0 below the jaw: each skin point goes radially halfway to the skin's
    distance from the neck's axis at the mirrored angle, fully up to y0, fading out to nothing at y1."""
    import trimesh
    hm = trimesh.Trimesh(V, T[head[T].all(1)], process=False)
    c = acc._neck_axis({'V': V[head]}, V[head]); c[0] = 0.0
    sel = np.where(head & (V[:, 1] < y1))[0]
    P = V[sel]
    ang = np.arctan2(P[:, 0], P[:, 2] - c[2]); r = np.hypot(P[:, 0], P[:, 2] - c[2])
    rm = acc._hits(hm, c, -ang, P[:, 1])
    t = np.clip((y1 - P[:, 1]) / (y1 - y0), 0, 1)
    r_new = r + np.where(np.isfinite(rm), t * t * (3 - 2 * t) * 0.5 * (np.nan_to_num(rm) - r), 0.0)
    V = V.copy()
    k = r_new / np.maximum(r, 1e-9)
    V[sel, 0] = P[:, 0] * k; V[sel, 2] = c[2] + (P[:, 2] - c[2]) * k
    side = lambda s, y: sel[(np.abs(P[:, 1] - y) < 0.003) & (s * P[:, 0] > 0) & (np.abs(P[:, 2] - c[2]) < 0.02)]
    print('neck base laid symmetric: at y 1.455 the sides at x %.3f / %.3f -> %.3f / %.3f; moved up to %.4f' % (
          P[np.isin(sel, side(-1, 1.455)), 0].min(), P[np.isin(sel, side(1, 1.455)), 0].max(),
          V[side(-1, 1.455), 0].min(), V[side(1, 1.455), 0].max(), np.abs(r_new - r).max()), flush=True)
    return V


if paths.CFG.get('rigid_arms'):
    # the sleeves' openings get few silhouette pixels (those next to the arms are left out) and the fit left them
    # wavy, up to 1 cm off their planes
    V = even_hems(V, V0, T, group['jacket'], sleeves)
if paths.CFG.get('mirror_side'):
    # the neckline still came out up to 1.3 cm lower on the +X side at the front, and the crew band stood up there
    # (acc_r03.py): it is laid symmetric, the T-shirt round it following
    from parts import boundary_loops
    loops = boundary_loops(T[group['jacket'][T].all(1)], len(V0))
    V = even_neck(V, V0, T, group['jacket'], max(loops, key=lambda l: V0[l, 1].mean()))
if paths.CFG.get('lift_neckline'):
    # the template's neckline is up to 2 cm lower than the sheet's at the sides and the back: the crew band that
    # closed the gap stood 2 cm up the neck like a stand-up collar. The neckline is lifted to the sheet's, the
    # band left a thin rib on it (acc_r03.py)
    # The template's neck base is skewed, wider to the side at -X and to the back at +X: on the +X side the band
    # lay flat across a 1.8 cm gap to the skin. It is laid symmetric first
    import importlib
    from parts import boundary_loops
    acc = importlib.import_module(paths.CFG['accessories'])
    V = even_neck_skin(V, T, group['head'], acc)
    loops = boundary_loops(T[group['jacket'][T].all(1)], len(V0))
    V = lift_neck(V, V0, T, group, max(loops, key=lambda l: V0[l, 1].mean()), views, acc)
if paths.CFG.get('level_hem'):
    # the template's hem is 2-3.5 cm lower than the sheet's at the front and 4.5 cm higher at the back: the
    # bake printed the trousers' blue on the T-shirt's front and its red on the trousers' seat, with dark smears
    # where the two met. It is laid at the sheet's hem
    import importlib
    from parts import boundary_loops
    loops = boundary_loops(T[group['jacket'][T].all(1)], len(V0))
    hem = min(loops, key=lambda l: V0[l, 1].mean())
    V = level_hem(V, V0, T, group, hem, views, importlib.import_module(paths.CFG['accessories']))
np.savez_compressed('step3a.npz', V0=V0, V=V, T=T, comp=comp, names=np.array(names), W=d['W'])
