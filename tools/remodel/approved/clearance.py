"""Pose a character GLB with its own clips and measure, frame by frame, how far one part goes into others.

For every clip, `--frames` evenly spaced frames: the part's points (below `--below` metres in the bind pose, if
given) are matched to the nearest point of the other parts' surfaces (triangle centres and corners, each with its
triangle's normal); a point within 5 cm and behind that surface is inside it by its distance along the normal.
Prints, per clip, the deepest point and how many points are more than 2 mm in, then the edges of the part that
stretch or shrink the most (the skin weights pull a part apart where they change quickly).

  python3 tools/remodel/approved/clearance.py <glb> <part material> <other materials, comma-separated> [--below Y]

R03: `clearance.py qiao.glb R03Ponytail R03_casualsuit,Skin --below 1.5` (the ponytail's hanging part against the
T-shirt and the neck). The skinning is glTF's linear blend, sampled the glTF way (LINEAR, STEP); Godot plays the
same clips."""
import argparse
import os
import sys

import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation, Slerp

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glbio import Glb


class Rig:
    def __init__(self, g):
        self.g = g
        nodes = g.doc['nodes']
        self.parent = {c: i for i, n in enumerate(nodes) for c in n.get('children', [])}
        skin = g.doc['skins'][0]
        self.joints = skin['joints']
        # glTF matrices are column-major
        self.ibm = g.accessor(skin['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
        self.rest = []
        for n in nodes:
            if 'matrix' in n:
                M = np.array(n['matrix'], float).reshape(4, 4).T
                s = np.linalg.norm(M[:3, :3], axis=0)
                self.rest.append([M[:3, 3].copy(), Rotation.from_matrix(M[:3, :3] / s).as_quat(), s])
            else:
                self.rest.append([np.array(n.get('translation', [0, 0, 0]), float),
                                  np.array(n.get('rotation', [0, 0, 0, 1]), float),
                                  np.array(n.get('scale', [1, 1, 1]), float)])

    def pose(self, anim, u):
        """Joint matrices at fraction u of the clip."""
        g = self.g
        local = [list(x) for x in self.rest]
        dur = max(float(g.accessor(s['input']).max()) for s in anim['samplers'])
        t = u * dur
        for ch in anim['channels']:
            node, path = ch['target'].get('node'), ch['target']['path']
            if node is None or path not in ('translation', 'rotation', 'scale'):
                continue
            s = anim['samplers'][ch['sampler']]
            T = g.accessor(s['input'])[:, 0]
            V = g.accessor(s['output']).astype(float)
            k = int(np.clip(np.searchsorted(T, t, side='right') - 1, 0, len(T) - 1))
            k1 = min(k + 1, len(T) - 1)
            a = 0.0 if k1 == k else float(np.clip((t - T[k]) / (T[k1] - T[k]), 0, 1))
            if s.get('interpolation', 'LINEAR') == 'STEP':
                a = 0.0
            if path == 'rotation':
                local[node][1] = Slerp([0, 1], Rotation.from_quat([V[k], V[k1]]))(a).as_quat() if k1 != k else V[k]
            else:
                local[node][0 if path == 'translation' else 2] = (1 - a) * V[k] + a * V[k1]
        G = {}

        def world(i):
            if i not in G:
                t_, r_, s_ = local[i]
                M = np.eye(4)
                M[:3, :3] = Rotation.from_quat(r_).as_matrix() * np.asarray(s_)[None, :]
                M[:3, 3] = t_
                G[i] = world(self.parent[i]) @ M if i in self.parent else M
            return G[i]
        return np.stack([world(j) for j in self.joints]) @ self.ibm

    @staticmethod
    def skin(p, M):
        J = p['JOINTS_0'].astype(int)
        W = p['WEIGHTS_0'].astype(float)
        W = W / W.sum(1, keepdims=True)
        X = np.c_[p['POSITION'], np.ones(len(p['POSITION']))]
        return np.einsum('vij,vj->vi', np.einsum('vk,vkij->vij', W, M[J]), X)[:, :3]


def surface(prims, M):
    """Sample points of the posed surfaces with their triangles' normals."""
    P, N = [], []
    for p in prims:
        X = Rig.skin(p, M)
        T = p['indices']
        n = np.cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]])
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        for pts in (X[T].mean(1), X[T[:, 0]], X[T[:, 1]], X[T[:, 2]]):
            P.append(pts)
            N.append(n)
    return np.vstack(P), np.vstack(N)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('glb')
    ap.add_argument('part')
    ap.add_argument('others')
    ap.add_argument('--below', type=float, default=None)
    ap.add_argument('--frames', type=int, default=24)
    a = ap.parse_args()
    g = Glb(a.glb)
    rig = Rig(g)
    prims = g.primitives()
    part = [p for p in prims if p['material'] == a.part]
    others = [p for p in prims if p['material'] in a.others.split(',')]
    if not part or not others:
        sys.exit('materials: ' + ', '.join(p['material'] for p in prims))
    keep = [np.ones(len(p['POSITION']), bool) if a.below is None else p['POSITION'][:, 1] < a.below for p in part]
    edges = []
    for p in part:
        T = p['indices']
        E = np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
        L0 = np.linalg.norm(p['POSITION'][E[:, 0]] - p['POSITION'][E[:, 1]], axis=1)
        edges.append((E[L0 > 1e-4], L0[L0 > 1e-4]))
    print(f'{os.path.basename(a.glb)}: {a.part} ({sum(int(k.sum()) for k in keep)} points) into {a.others}, '
          f'{a.frames} frames a clip')
    deepest, longest, shortest = 0.0, 1.0, 1.0
    for anim in g.doc['animations']:
        d_best, d_at, d_n, hi, lo = 0.0, None, 0, 1.0, 1.0
        for u in np.linspace(0, 1, a.frames, endpoint=False):
            M = rig.pose(anim, u)
            X = [Rig.skin(p, M) for p in part]
            H = np.vstack([x[k] for x, k in zip(X, keep)])
            P, N = surface(others, M)
            dist, i = cKDTree(P).query(H)
            sd = np.einsum('ij,ij->i', H - P[i], N[i])
            depth = np.where((dist < 0.05) & (sd < 0), -sd, 0.0)
            if depth.max() > d_best:
                d_best, d_at, d_n = float(depth.max()), u, int((depth > 0.002).sum())
            for x, (E, L0) in zip(X, edges):
                r = np.linalg.norm(x[E[:, 0]] - x[E[:, 1]], axis=1) / L0
                hi, lo = max(hi, float(r.max())), min(lo, float(r.min()))
        line = f'  {anim.get("name", "?"):18s} deepest {d_best * 1000:5.1f} mm'
        line += f' at {d_at:.2f}, {d_n} points over 2 mm' if d_at is not None else ''
        print(line + f'; edges x{lo:.2f}..x{hi:.2f}')
        deepest, longest, shortest = max(deepest, d_best), max(longest, hi), min(shortest, lo)
    print(f'all clips: deepest {deepest * 1000:.1f} mm; edges x{shortest:.2f}..x{longest:.2f}')


if __name__ == '__main__':
    main()
