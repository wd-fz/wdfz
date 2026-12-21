"""Structural checks for all V01–V08 hand and object glTF files."""
import argparse
from hashlib import sha256
from pathlib import Path

import numpy as np
from atlas import Template, HANDS, DEST
from palm import SIZE


def arrays(model):
    points = []
    triangles = 0
    for mesh in model.doc['meshes']:
        for primitive in mesh['primitives']:
            attrs = {k:model.arr(v) for k,v in primitive['attributes'].items()}
            pos = attrs['POSITION']
            points.append(pos)
            assert all(len(v)==len(pos) and np.isfinite(v).all() for v in attrs.values())
            assert np.allclose(np.linalg.norm(attrs['NORMAL'],axis=1),1.,atol=1e-4)
            if 'JOINTS_0' in attrs:
                assert attrs['JOINTS_0'].max()<18
                assert np.allclose(attrs['WEIGHTS_0'].sum(1),1.,atol=1e-5)
            f = model.arr(primitive['indices']).reshape(-1,3)
            assert f.max()<len(pos)
            area = np.cross(pos[f[:,1]]-pos[f[:,0]],pos[f[:,2]]-pos[f[:,0]])
            assert np.linalg.norm(area,axis=1).min()>1e-13
            triangles += len(f)
    return triangles,np.ptp(np.vstack(points),axis=0)*1000


def compare_rig(m,ref):
    a,b = m.doc,ref.doc
    assert len(a['skins'][0]['joints'])==18
    assert len(a['animations'])==12
    assert a['nodes']==b['nodes']
    assert a['skins'][0]['joints']==b['skins'][0]['joints']
    def binds(t):
        return t.arr(t.doc['skins'][0]['inverseBindMatrices'])
    assert np.array_equal(binds(m),binds(ref))
    for clip,old in zip(a['animations'],b['animations'],strict=True):
        assert clip['name']==old['name'] and clip['channels']==old['channels']
        for v,w in zip(clip['samplers'],old['samplers'],strict=True):
            for key in ['input','output']:
                assert np.array_equal(m.arr(v[key]),ref.arr(w[key]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=DEST)
    parser.add_argument('--baseline',type=Path,default=HANDS/'articulated',
                        help='Directory with the original eight rigged GLBs')
    args = parser.parse_args()
    for role in SIZE:
        for side in ('L','R'):
            path = args.output/f'{role}_{side}.glb'
            m = Template(path)
            ref = Template(args.baseline/path.name)
            compare_rig(m,ref)
            count,bounds = arrays(m)
            print(path.name,count,'triangles, AABB (mm)',np.round(bounds,1),'baseline',np.round(arrays(ref)[1],1),
                  'SHA-256',sha256(path.read_bytes()).hexdigest())
    path = args.output/'gesture_objects.glb'
    collection = Template(path)
    required = {'open_umbrella','open_map','chalk_box','medicine_bottle','bottle_cap','loose_pill','open_medkit',
                'used_medkit','dressing','foil_tab','open_snack','strap_watch','torch','phone','card','medkit','snack','usb','chalk'}
    assert {n['name'] for n in collection.doc['nodes'] if 'mesh' in n} == required
    assert {'V02_K02','V02_L02'} <= {m['name'] for m in collection.doc['materials']}
    print(path.name,arrays(collection)[0],'triangles, 19 objects, SHA-256',sha256(path.read_bytes()).hexdigest())


if __name__=='__main__':
    main()
