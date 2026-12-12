"""Measure the shoulder plait against skinned clothing and neck triangles (python-fcl)."""
import argparse
from pathlib import Path
import sys

import fcl
import numpy as np

sys.path.insert(1, str(Path(__file__).resolve().parent.parent))
from clearance import Glb, Rig


class Surface:
    def __init__(self, prim, bounds):
        p = prim['POSITION']
        faces = prim['indices']
        triangles = faces[bounds(p)[faces].any(1)]
        keep, compact = np.unique(triangles.ravel(), return_inverse=True)
        self.tri = compact.reshape(-1, 3).astype(np.int32)
        self.part = {k: prim[k][keep] for k in ('POSITION', 'JOINTS_0', 'WEIGHTS_0')}

    def posed(self, m):
        b = fcl.BVHModel()
        b.beginModel(len(self.tri), len(self.part['POSITION']))
        b.addSubModel(Rig.skin(self.part, m), self.tri)
        b.endModel()
        return fcl.CollisionObject(b)


def measure(actor, frames, debug=False):
    g = Glb(actor)
    rig = Rig(g)
    parts = {p['material']: p for p in g.primitives()}
    # Exclude the knot embedded in the hair cap itself. Keep the curve round
    # the neck, the entire turn above the shoulder and all loose ends.
    braid = Surface(parts['R05_Braid'], lambda p: p[:, 1] < 1.552)
    body = {k: Surface(parts[k], lambda p: p[:, 1] > .70)
            for k in ('Skin', 'R05_casualsuit', 'R05_Jersey', 'R05_Piping')}
    least = float('inf')
    for anim in g.doc['animations']:
        bounds = dict.fromkeys(body, float('inf'))
        for u in np.linspace(0,1,frames,endpoint=False):
            m = rig.pose(anim,u)
            b = braid.posed(m)
            for k,v in body.items():
                obj = v.posed(m)
                d = fcl.distance(b, obj)
                if debug and d <= 0 and bounds[k] > 0:
                    result = fcl.CollisionResult()
                    fcl.collide(b, obj, fcl.CollisionRequest(num_max_contacts=300,enable_contact=True), result)
                    points = np.array([c.pos for c in result.contacts])
                    if len(points):
                        chest = np.linalg.inv(m[2])
                        points = points@chest[:3,:3].T + chest[:3,3]
                        print(k,round(u,3),np.round(points.min(0)*1000,1),np.round(points.max(0)*1000,1))
                bounds[k] = min(bounds[k],d)
        print(anim['name'],*(round(1000*d,3) for d in bounds.values()),flush=True)
        least = min(least,*bounds.values())
    print(len(g.doc['animations'])*frames,'poses, minimum gap in millimetres',round(1000*least,3))
    if least <= 0:
        raise ValueError('Plait touches or crosses a skinned triangle')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('glb')
    parser.add_argument('--frames', default=24,type=int)
    parser.add_argument('--debug', action='store_true')
    args = parser.parse_args()
    measure(args.glb,args.frames,args.debug)
