"""Head: push the scalp out to the approved hair silhouette (hair becomes part of the head surface)."""
import numpy as np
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
    if k == 'front':
        ig[145:207, 120:270] = True
    elif k == 'back':
        ig[140:172, 135:255] = True
    elif k == 'side':
        ig[140:178, 105:205] = True
    targets[k] = v.mask; ignores[k] = ig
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
np.savez('step3b.npz', V0=V0, V=Vh, T=T, comp=comp, names=np.array(names), W=d['W'])
