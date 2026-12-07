import numpy as np
from refviews import load_views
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
mu = np.full(len(V0), 1e-4)
face = group['head'] & (V0[:, 2] < -0.085) & (V0[:, 1] > 1.47) & (V0[:, 1] < 1.66)
anchor = np.zeros(len(V0)); anchor[face] = 0.05
mu[rigid] = 1e4
# start: template for deformable parts, fitted shoes; hands follow later
V = V0.copy(); V[shoes] = Vc[shoes]
# hands: translate with the mean displacement of the sleeve cuff vertices near them (computed after fit)
L = graph_laplacian(T, V0, comp, cross_w=0.15)
import sys
lam = (float(sys.argv[1]), float(sys.argv[2])) if len(sys.argv) > 2 else (40.0, 8.0)
V = fit_total(V0, V, T, comp, views, targets, ignores, iterations=10, lam=lam, mu=mu, anchor=anchor,
              view_w={'front': 1.0, 'side': 1.0, 'back': 0.5}, free=free, L=L)
np.savez('step3a.npz', V0=V0, V=V, T=T, comp=comp, names=np.array(names), W=d['W'])
