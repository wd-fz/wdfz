"""Head: the hair from the approved silhouettes. R01 pushes the scalp out to the hair silhouette (the hair
becomes part of the head surface); items with hair='shell' in items.py get a hair shell of their own (hair.py)."""
import numpy as np
import paths
import cv2
from refviews import load_views
from regions import ignore_mask, hair_mask
from fit_total import fit_total
from fit_body import graph_laplacian

views = load_views()
d = np.load('step3a.npz')
V0 = d['V0']; V = d['V'].copy(); T = d['T']; comp = d['comp']; names = list(d['names'])
group = {nm: comp == k for k, nm in enumerate(names)}
head = group['head']
targets, ignores = {}, {}
for k, v in views.items():
    ig = np.zeros(v.mask.shape, bool)
    for r0, r1, c0, c1 in paths.CFG.get('scalp_ignore', {}).get(k, []):
        ig[r0:r1, c0:c1] = True
    targets[k] = v.mask; ignores[k] = ig

if paths.CFG.get('hair') == 'shell':
    import hair
    from smooth_face import warp_residual
    from parts import boundary_loops
    Wd = d['W']
    idx = np.where(head)[0]; remap = -np.ones(len(V), int); remap[idx] = np.arange(len(idx))
    Th = remap[T[head[T].all(1)]]
    # the face warp's high-frequency residual comes off the head first (for R01, smooth_step.py takes it off
    # after the scalp fit): the shell is laid on the head as it will be
    V[idx] -= warp_residual(V0[idx], Th)
    if paths.CFG.get('side_ear'):                    # the ears where the side panel shows them (ears.py)
        import ears
        V[idx] = ears.align(V[idx], Th, views['side'], paths.CFG['side_ear'])
    lab = hair.tidy(hair.label(V[idx], Th, views), Th)
    import ears
    eid = np.concatenate(list(ears.find(*ears.template_head()).values()))
    near_ear = np.zeros(len(idx), bool); near_ear[eid] = True
    near_ear[np.unique(Th[near_ear[Th].any(1)])] = True       # and one ring round them
    Th_skull = Th[~near_ear[Th].any(1)]                       # the head without its ears
    Vs, Ts, Ws = hair.shell(V[idx], Th, Wd[idx], lab)
    Vs = hair.smooth_edge(Vs, Ts, V[idx], Th_skull)
    print('hair shell: verts', len(Vs), 'tris', len(Ts), 'head verts under hair', int(lab.sum()), 'of', len(idx), flush=True)
    n0 = len(V)
    Va = np.vstack([V, Vs]); Ta = np.vstack([T, Ts + n0]); ca = np.concatenate([comp, np.full(len(Vs), len(names))])
    hs = ca == len(names)
    fv = hair.with_right(views)
    targets['right'] = targets['side']; ignores['right'] = ignores['side']
    # only the shell moves; its edge is held loosely so it stays on the head where the hair is thin
    mu = np.full(len(Va), 1e4); mu[hs] = 1e-4
    anchor = np.zeros(len(Va))
    for loop in boundary_loops(Ts, len(Vs)):
        anchor[n0 + np.asarray(loop)] = 0.05
    L = graph_laplacian(Ta, Va, ca, cross_w=0.0)
    # front and back draw the same outline from opposite sides; where the two panels disagree (R02: the back's
    # hair is 1.5 cm wider on one side) the front, which shows the face, decides the width
    Vf = fit_total(Va, Va, Ta, ca, fv, targets, ignores, iterations=10, lam=(20.0, 4.0), mu=mu, anchor=anchor,
                   view_w={'front': 1.0, 'side': 1.0, 'back': paths.CFG.get('hair_back_w', 1.0), 'right': 1.0},
                   free=hs, L=L)
    Vf[hs] = hair.taper(Vf[hs], Ts, V[idx], Th_skull, lift=0.0025)
    V[idx] = hair.tuck(V[idx], Th, lab, Vf[hs], Ts)
    Vs, Ts, Ws = hair.skirt(Vf[hs], Ts, Ws, V[idx], Th_skull)
    Vh = np.vstack([V, Vs]); Ta = np.vstack([T, Ts + n0]); ca = np.concatenate([comp, np.full(len(Vs), len(names))])
    # the shell's rest position is where it was fitted: the joints follow the body, not the hair's volume
    np.savez_compressed('step3b.npz', V0=np.vstack([V0, Vs]), V=Vh, T=Ta, comp=ca, names=np.array(names + ['hair']),
             W=np.vstack([Wd, Ws]))
else:
    # only the head is deformable here; everything else pinned
    mu = np.full(len(V0), 1e4); mu[head] = 1e-4
    anchor = np.zeros(len(V0))
    face = head & (V0[:, 2] < -0.10) & (V0[:, 1] > 1.47) & (V0[:, 1] < 1.635)
    anchor[face] = 0.2
    neck = head & (V0[:, 1] < 1.50)
    anchor[neck] = 0.2
    free = head & ~neck
    L = graph_laplacian(T, V0, comp, cross_w=0.0)
    Vh = fit_total(V, V, T, comp, views, targets, ignores, iterations=10, lam=(20.0, 4.0), mu=mu, anchor=anchor,
                   view_w={'front': 1.0, 'side': 1.0, 'back': 1.0}, free=free, L=L)
    np.savez_compressed('step3b.npz', V0=V0, V=Vh, T=T, comp=comp, names=np.array(names), W=d['W'])
