"""Compare R04 geometry against independent traces and the shipped skin/clip interface."""
import argparse
import hashlib
import io
import os
from pathlib import Path

import numpy as np
from PIL import Image

import build_xu


def stats(g):
    ps = g.primitives()
    points = np.vstack([p['POSITION'] for p in ps])
    pixels = 0
    for i in range(len(g.doc['images'])):
        with Image.open(io.BytesIO(g.image_bytes(i))) as im:
            pixels += im.width*im.height
    print('triangles', sum(len(p['indices']) for p in ps), 'texels', pixels,
          'dimensions m', np.ptp(points,axis=0).round(6))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--sheet', type=Path, required=True)
    parser.add_argument('--template', type=Path)
    args = parser.parse_args()
    work = args.work.resolve()
    os.environ['APPROVED_WORK'] = str(work)
    os.environ['APPROVED_SHEET'] = str(args.sheet.resolve())
    original = (args.template or work/'template.glb').resolve()
    os.chdir(work)
    build_xu.configure()
    from glbio import Glb
    from refviews import load_views
    from raster import silhouette
    from clearance import Rig

    out = Path('xu_r04.glb')
    g, old = Glb(out), Glb(original)
    stats(old)
    stats(g)
    def names(glb):
        return [glb.doc['nodes'][i]['name'] for i in glb.doc['skins'][0]['joints']]
    assert names(g)==names(old) and len(names(g))==59
    assert len(g.doc['animations'])==len(old.doc['animations'])==26
    for a,b in zip(g.doc['animations'],old.doc['animations']):
        assert a['name']==b['name'] and a['channels']==b['channels']
        assert len(a['samplers'])==len(b['samplers'])
        for u,v in zip(a['samplers'],b['samplers']):
            assert u.get('interpolation','LINEAR')==v.get('interpolation','LINEAR')
            for key in ('input','output'):
                assert np.array_equal(g.accessor(u[key]),old.accessor(v[key]))
    rig = Rig(g)
    primitives = g.primitives()
    assert [p['material'] for p in primitives[:3]] == ['Skin','high-poly','R04_casualsuit']
    for p in primitives:
        for k,v in p.items():
            if isinstance(v,np.ndarray):
                assert np.isfinite(v).all(), k
        assert p['indices'].max()<len(p['POSITION']) and p['JOINTS_0'].max()<59
        assert np.allclose(p['WEIGHTS_0'].sum(1),1,atol=1e-5)
        print(p['material'],len(p['indices']))
    for a in g.doc['animations']:
        for u in (0,.5,.95):
            m = rig.pose(a,u)
            for p in primitives:
                assert np.isfinite(rig.skin(p,m)).all()
    print('59 joints, 26 identical clips, 78 samples with finite posed geometry')
    for view in load_views().values():
        mask = np.zeros_like(view.mask)
        for p in primitives:
            uv,_ = view.project(p['POSITION'])
            mask |= silhouette(uv,p['indices'],mask.shape,2)>127
        print(view.name,'silhouette IoU, including accessories',round(
            np.sum(mask&view.mask)/np.sum(mask|view.mask),5))
    print(out.stat().st_size, 'bytes',hashlib.sha256(out.read_bytes()).hexdigest())


if __name__=='__main__':
    main()
