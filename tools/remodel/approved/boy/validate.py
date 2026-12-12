import paths
from glbio import Glb
from refviews import load_views
from raster import zbuffer
import numpy as np,json,hashlib
g=Glb("class_boy_r05.glb")
orig=Glb(paths.TEMPLATE)
parts=g.primitives()
def names(g):
    return [g.doc['nodes'][x]['name'] for x in g.doc['skins'][0]['joints']]
assert names(g)==names(orig)
anims=[a['name'] for a in g.doc['animations']]
assert anims==[a['name'] for a in orig.doc['animations']]
assert len(anims)==26 and len(names(g))==23
V=[];T=[];offset=0
for p in parts:
    assert all(np.isfinite(v).all() for v in p.values() if isinstance(v,np.ndarray))
    assert p['indices'].max()<len(p['POSITION'])
    assert p['JOINTS_0'].max()<len(names(g))
    assert np.allclose(p['WEIGHTS_0'].sum(1),1,atol=1e-5)
    print(p['material'],len(p['indices']),p['TEXCOORD_0'].min(),p['TEXCOORD_0'].max())
    V.append(p['POSITION']);T.append(p['indices']+offset);offset+=len(p['POSITION'])
V=np.vstack(V);T=np.vstack(T)
print('geometry',len(V),len(T),V.min(0),V.max(0))
iou={}
for name,v in load_views().items():
    uv,z=v.project(V)
    zb,tid,_=zbuffer(uv,z,T,v.mask.shape)
    sel=tid>=0
    iou[name]=float((sel&v.mask).sum()/(sel|v.mask).sum())
print('Outline vs hand traces',iou)
assert min(iou.values())>.92
print('Clips',len(anims),'bones',len(names(g)))
print('sha256',hashlib.sha256(open('class_boy_r05.glb','rb').read()).hexdigest())
