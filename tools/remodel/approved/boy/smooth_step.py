"""Take the high-frequency part of the face warp off the cheeks, jaw and temples (step3b -> step3b_s)."""
import numpy as np
import paths
from smooth_face import warp_residual

d = np.load('step3b.npz'); V0 = d['V0']; V = d['V']; T = d['T']; comp = d['comp']; names = list(d['names'])
Vn = V.copy()
if 'hair' not in names:      # with a hair shell (hair.py) step3b took it off already, before laying the shell
    head = comp == names.index('head')
    idx = np.where(head)[0]; remap = -np.ones(len(V), int); remap[idx] = np.arange(len(idx))
    Th = remap[T[head[T].all(1)]]
    R = warp_residual(V0[idx], Th)
    print('residual max', np.abs(R).max().round(4), 'mean', np.linalg.norm(R, axis=1).mean().round(5))
    Vn[idx] -= R
    if paths.CFG.get('side_ear'):     # the ears where the side panel shows them (ears.py), once the residual is off
        import ears
        from refviews import load_views
        Vn[idx] = ears.align(Vn[idx], Th, load_views()['side'], paths.CFG['side_ear'])
np.savez_compressed('step3b_s.npz', V0=V0, V=Vn, T=T, comp=comp, names=np.array(names), W=d['W'])
