"""Unwrap and bake R01 textures from the approved sheet."""
import paths
import numpy as np, pickle
from PIL import Image
from glbio import Glb
from refviews import load_views
from bake import unwrap, bake, Close

views = load_views()
parts = pickle.load(open('step3c.pkl', 'rb'))
d = np.load('step3b_s.npz')
# eyes: template eyeballs after the face warp, moved with the local eyelid displacement
g = Glb(paths.TEMPLATE)
P = {p['material']: p for p in g.primitives()}
eyeT = P['high-poly']['indices'].reshape(-1, 3)
E = np.load('step1_face.npz')['eyes']
comp = d['comp']; names = list(d['names']); head = comp == names.index('head')
V0h, Vh = d['V0'][head], d['V'][head]
near = np.linalg.norm(V0h[:, None, :] - E.mean(0)[None, None, :], axis=2).ravel() < 0.05
shift = (Vh - V0h)[near].mean(0)
print('eye shift', shift.round(4))
NJ = parts['head']['W'].shape[1]
Wh = np.zeros((len(E), NJ)); Wh[:, 4] = 1.0   # Head bone
from eye_depth import push_eyes
parts['head']['V'], E2 = push_eyes(parts['head']['V'], E + shift)
parts['eyes'] = dict(V=E2, T=eyeT, W=Wh)

order = list(parts.keys())
V_all = np.vstack([parts[k]['V'] for k in order])
T_all = []; off = 0
for k in order:
    T_all.append(parts[k]['T'] + off); off += len(parts[k]['V'])
T_all = np.vstack(T_all)

close = Close(views['front'])
bv = views['back']
navy = bv.image[150:162, int(bv.cx) - 30:int(bv.cx) - 12].reshape(-1, 3).mean(0)   # collar at the nape, left of the strap
print('collar navy', navy.round(3))
atlases = {
    'skin': (['head', 'eyes', 'handL', 'handR'], {'head': 1.7, 'eyes': 1.7}, 2048),
    'cloth': (['jacket', 'trousers', 'collar', 'polo', 'shoeL', 'shoeR', 'soleL', 'soleR'], {}, 2048),
}
out = {}
for aname, (members, scale, size) in atlases.items():
    res = unwrap([(parts[m]['V'], parts[m]['T'], scale.get(m, 1.0)) for m in members], size=size)
    aparts = []
    for m, (vmap, tnew, uv) in zip(members, res):
        aparts.append(dict(V=parts[m]['V'], Vsrc=parts[m]['V'], Tsrc=parts[m]['T'], T=tnew.astype(int),
                           uv=uv, vmap=vmap.astype(int), close=m in ('head', 'eyes'), hand=m.startswith('hand'), crown=m == 'head',
                           noproj=parts[m].get('noproj'), flat=navy if m == 'collar' else None))
        parts[m]['atlas'] = aname; parts[m]['vmap'] = vmap.astype(int); parts[m]['Tuv'] = tnew.astype(int)
        parts[m]['uv'] = uv
    img, ok, valid, _ = bake(V_all, T_all, aparts, size, views, close=close if aname == 'skin' else None, power=4.0 if aname == 'skin' else 3.0)
    im = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    im.save(f'tex_{aname}.png')
    Image.fromarray((valid * 255).astype(np.uint8)).save(f'tex_{aname}_valid.png')
    print(aname, 'coverage', ok.mean().round(3), 'baked', valid.sum() / max(ok.sum(), 1))
pickle.dump(parts, open('step4.pkl', 'wb'))
