"""Relax the jaw beneath the plane of the loose strands, keeping face UVs attached."""
import pickle
import numpy as np
import paths
from export_glb import build, joint_positions
from tailor import ease
from meshutil import adjacency


def refine(parts):
    h = parts['head']
    q = h['V']
    x,y,z = q.T
    # An overlapping lock in the sheet pulls the -X outline out near the jaw.
    # Blend the excess toward the width at the unobscured side of the chin.
    jaw = ease((1.517-y)/.029)*ease((y-1.428)/.039)*ease((-x-.024)/.030)
    q[:,0] += .016*jaw
    # Relax only the temples and the angle of the jaw. The eyelids, lips,
    # nose and the cut line next to the collar remain pinned.
    radius = ease((abs(x)-.040)/.023)
    relax = np.maximum(radius*ease((y-1.438)/.051),jaw)
    a = adjacency(h['T'],len(q)).astype(float)
    count = np.maximum(np.asarray(a.sum(1)),1)
    for _ in range(6):
        q += (.36*relax[:,None])*((a@q)/count-q)
    # Fold the undershirt corners toward the throat.
    collar = parts['polo']['V']
    collar[:,0] *= 1-.10*ease((abs(collar[:,0])-.026)/.024)


if __name__ == '__main__':
    with open('step4.pkl','rb') as f:
        parts = pickle.load(f)
    joints = joint_positions(parts)
    # Only one knee is visible in the side panel. Its unseen counterpart
    # drifted back by 25 mm, which becomes a 29 mm shoe drop when the thighs
    # rotate into the seat. Use the same sagittal pivot on both sides.
    for joint in ('KneeL','KneeR'):
        joints[joint][1:] = [.4619,-.0355]
    refine(parts)
    print('GLB bytes',build(parts,joints,paths.WORK+'/class_girl_r05.glb'))
