"""Unwrap and bake the item's skin and cloth textures from its approved sheet."""
import paths
import numpy as np, pickle, importlib
from PIL import Image
from glbio import Glb
from refviews import load_views
from bake import unwrap, bake, Close, skin_mask
from template_tex import skin_primitive, hand_corner_uvs, photo_skin_stats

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
Wh = np.zeros((len(E), NJ))
Wh[:, [g.doc['nodes'][j]['name'] for j in g.doc['skins'][0]['joints']].index('Head')] = 1.0
from eye_depth import push_eyes
parts['head']['V'], E2 = push_eyes(parts['head']['V'], E + shift)
parts['eyes'] = dict(V=E2, T=eyeT, W=Wh)

# what may hide the body from a panel: everything but parts painted out of the panels (R02: the glasses)
order = [k for k in parts if parts[k].get('occlude', True)]
V_all = np.vstack([parts[k]['V'] for k in order])
T_all = []; off = 0
for k in order:
    T_all.append(parts[k]['T'] + off); off += len(parts[k]['V'])
T_all = np.vstack(T_all)

close = Close(views['front'])
# hands: the template's own texture coordinates and skin, coloured like the hands in the sheet
skin_prim, skin_img = skin_primitive(g)
hand_uv = hand_corner_uvs(np.load('step1_face.npz'), skin_prim)
tmpl = {}
for h in ('handL', 'handR'):
    assert len(hand_uv[h]) == len(parts[h]['T']), (h, len(hand_uv[h]), len(parts[h]['T']))
    tmpl[h] = dict(uv=hand_uv[h], img=skin_img, photo=photo_skin_stats(views, parts[h]['V'], skin_mask))
    print(h, 'sheet skin', tmpl[h]['photo'][0].round(3))
# the neck under the jaw takes only skin-coloured pixels (the collar in the sheet sits higher than ours)
hv = parts['head']['V']
chin = (np.abs(hv[:, 0]) < 0.012) & (hv[:, 2] < -0.075) & (hv[:, 1] > 1.3) & (hv[:, 1] < 1.6)
neck_y = 1.465
print('neck below', round(neck_y, 4))
# the stand collar takes one flat colour, sampled where the sheet shows it plain
navy = None
if 'collar' in parts:
    vn, (r0, r1), (c0, c1) = paths.CFG['collar_colour']
    cv_ = views[vn]
    navy = cv_.image[r0:r1, int(cv_.cx) + c0:int(cv_.cx) + c1].reshape(-1, 3).mean(0)
    print('collar navy', navy.round(3))
# the photo's ear (items with side_ear): the ears take only skin there (bake.py)
ear = None
if paths.CFG.get('side_ear'):
    import ears
    ear = ears.photo_box(views['side'], paths.CFG['side_ear'])
atlases = {
    # the shirt collar wraps the front of the neck: baked with the neck from the close-up, it shows the same
    # skin where the two meet (from the cloth atlas, without the close-up, its top edge showed as a line)
    'skin': ([m for m in ('head', 'eyes', 'handL', 'handR', 'polo', 'hair', 'crew') if m in parts],
             {'head': 1.7, 'eyes': 1.7, 'polo': 1.7, 'hair': 1.3, 'crew': 1.7}, 2048),
    'cloth': ([m for m in ('jacket', 'trousers', 'collar', 'shoeL', 'shoeR', 'soleL', 'soleR') if m in parts], {}, 2048),
}
acc_mod = importlib.import_module(paths.CFG['accessories'])
atlases.update(getattr(acc_mod, 'ATLASES', {}))   # R02: the bag
# cloth must not take the sheet's skin: a hand resting on the thigh would print on the trousers
out = {}
for aname, (members, scale, size) in atlases.items():
    res = unwrap([(parts[m]['V'], parts[m]['T'], scale.get(m, 1.0)) for m in members], size=size)
    aparts = []
    for m, (vmap, tnew, uv) in zip(members, res):
        aparts.append(dict(V=parts[m]['V'], Vsrc=parts[m]['V'], Tsrc=parts[m]['T'], Nsrc=parts[m].get('N'), T=tnew.astype(int),
                           uv=uv, vmap=vmap.astype(int), close=m in ('head', 'eyes', 'polo', 'hair', 'crew'), close_low=m in ('polo', 'crew'),
                           hand=m.startswith('hand'), crown=m in ('head', 'hair'),
                           noproj=parts[m].get('noproj'), flat=navy if m == 'collar' else (np.array([.523,.505,.474]) if m=='polo' else None), kind=m,
                           tmpl=tmpl.get(m), neck_y=neck_y if m == 'head' else None,
                           noskin=aname == 'cloth' and not parts[m].get('take'),
                           acc=parts[m].get('acc', False), mirror=parts[m].get('mirror', False), hair=m == 'hair',
                           ear=ear if m == 'head' else None,
                           strands=paths.CFG.get('front_strands') if m == 'head' else None,
                           take=getattr(acc_mod, parts[m]['take']) if parts[m].get('take') else None,
                           take_mirror=getattr(acc_mod, parts[m]['take_mirror']) if parts[m].get('take_mirror') else None))
        parts[m]['atlas'] = aname; parts[m]['vmap'] = vmap.astype(int); parts[m]['Tuv'] = tnew.astype(int)
        parts[m]['uv'] = uv
    img, ok, valid, _ = bake(V_all, T_all, aparts, size, views, close=close if aname == 'skin' else None, power=4.0 if aname == 'skin' else 3.0)
    im = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    im.save(f'tex_{aname}.png')
    Image.fromarray((valid * 255).astype(np.uint8)).save(f'tex_{aname}_valid.png')
    print(aname, 'coverage', ok.mean().round(3), 'baked', valid.sum() / max(ok.sum(), 1))
pickle.dump(parts, open('step4.pkl', 'wb'))
