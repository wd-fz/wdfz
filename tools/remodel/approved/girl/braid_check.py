"""Conservative separation of the hanging braid from the back and collar.

The nearest-sample normal heuristic in clearance.py can flag a folded collar
whose nearest sample faces inward, even when the sample is 3 cm from the hair.
Project entire triangle intervals on the chest's local Z axis. In each 10 mm
horizontal slice, compare the frontmost braid triangle with the rearmost body
triangle whose horizontal range overlaps the braid. A positive result proves
separation at this pose. A nonpositive bound needs closer examination.
"""
import argparse
from pathlib import Path
import sys
import numpy as np
from scipy.sparse import csr_matrix
sys.path.insert(1,str(Path(__file__).resolve().parent.parent))
from clearance import Glb, Rig


class Surface:
    def __init__(self, prim, joints, below=None):
        self.triangles = prim['indices']
        p = prim['POSITION']
        if below is not None:
            self.triangles = self.triangles[p[self.triangles,1].min(1)<below]
        w = prim['WEIGHTS_0'].astype(float)
        w /= w.sum(1,keepdims=True)
        coeffs = w[:,:,None]*np.column_stack([p,np.ones(len(p))])[:,None,:]
        indices = 4*prim['JOINTS_0'].astype(int)[:,:,None]+np.arange(4)
        self.matrix = csr_matrix((coeffs.ravel(),indices.ravel(),np.arange(0,16*len(p)+1,16)),
                                 shape=(len(p),4*joints))

    def bounds(self, m):
        world = self.matrix @ m
        corners = world[self.triangles.T]
        return corners.min(0), corners.max(0)


def gap(hair, skin, cloth, matrices):
    m = matrices[:,:3,:].transpose(0,2,1).reshape(-1,3)
    lo,hi = hair.bounds(m)
    left,right = lo[:,0].min(),hi[:,0].max()
    base,top = lo[:,1].min(),hi[:,1].max()
    low,high = [np.vstack(pair) for pair in zip(skin.bounds(m),cloth.bounds(m))]
    near = ((high[:,1]>=base) & (low[:,1]<=top) & (low[:,0]<=right) & (high[:,0]>=left))
    low,high = low[near],high[near]
    margin = np.inf
    for y in np.arange(base,top+.001,.010):
        select = (hi[:,1]>=y) & (lo[:,1]<=y+.010)
        if not select.any():
            continue
        left = lo[select,0].min()
        right = hi[select,0].max()
        body = (high[:,1]>=y) & (low[:,1]<=y+.010) & (low[:,0]<=right) & (high[:,0]>=left)
        if body.any():
            margin = min(margin,lo[select,2].min()-high[body,2].max())
    if not np.isfinite(margin):
        raise ValueError("No torso surface for this pose")
    return margin


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('glb')
    ap.add_argument('--frames',default=24,type=int)
    args = ap.parse_args()
    g = Glb(args.glb)
    rig = Rig(g)
    joint_names = [g.doc['nodes'][j]['name'] for j in rig.joints]
    chest = joint_names.index('Chest')
    parts = {p['material']:p for p in g.primitives()}
    braid = Surface(parts['R05_Braid'],len(rig.joints),below=1.5)
    skin,cloth = [Surface(parts[key],len(rig.joints)) for key in ('Skin','R05_casualsuit')]
    minima = []
    for anim in g.doc['animations']:
        margins = []
        for u in np.linspace(0,1,args.frames,endpoint=False):
            m = rig.pose(anim,u)
            margins.append(gap(braid,skin,cloth,np.linalg.inv(m[chest])@m))
        minima.append(min(margins))
        print(anim['name'],round(min(margins)*1000,3),'mm',flush=True)
    print(len(minima)*args.frames,'poses, smallest lower bound',round(min(minima)*1000,3),'mm')
    if min(minima)<=0:
        raise ValueError('Inconclusive separation, inspect this clip')

if __name__ == '__main__':
    main()
