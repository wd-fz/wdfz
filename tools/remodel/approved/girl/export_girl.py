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
    # Keep the brow, eye fissures, nostrils and lip landmarks fixed. Resolve the
    # occluded side of the jaw from the visible side and soften the masseter.
    radius = ease((abs(x)-.031)/.029)
    below = ease((1.546-y)/.07)
    falloff = ease((y-1.462)/.028)
    side = ease((-.032-x)/.023)
    q[:,0] += .0105*side*ease((1.535-y)/.035)*ease((y-1.420)/.057)
    # Replace the angular protrusion beside the ear with a continuous cheek arc.
    w = np.interp(y,[1.414,1.450,1.469,1.489,1.509,1.538,1.574,1.63],
                    [.050,.047,.043,.051,.059,.064,.071,.078])
    q[:,0] -= np.sign(x)*np.maximum(abs(x)-w,0)*.84*ease((-.004-z)/.055)
    q[:,2] -= .0041*np.exp(-((abs(x)-.040)/.018)**2-((y-1.527)/.034)**2)*ease((-z-.064)/.043)
    q[:,2] += .0027*np.exp(-((y-1.507)/.013)**2)*ease((.042-abs(x))/.013)*ease((-z-.096)/.022)
    q[:,1] -= .0018*ease((1.511-y)/.034)*ease((-z-.086)/.028)
    a = adjacency(h['T'],len(q)).astype(float)
    count = np.maximum(np.asarray(a.sum(1)),1.)
    relax = np.maximum(.90*radius,below*(1.-falloff)*.72)
    relax = np.maximum(relax,.95*ease((y-1.589)/.054))
    for _ in range(9):
        q += (.29*relax[:,None])*((a@q)/count-q)
    # The portrait occludes one side of the neck with the braid. Use the
    # jaw's underside as a transition into the slimmer, round neck there.
    throat = ease((1.516-y)/.052)*ease((z+.118)/.042)*ease((y-1.40)/.037)
    w = .047+.004*ease((1.465-y)/.039)
    r = np.sqrt(((x+.003)/w)**2+((z+.037)/.052)**2)
    taper = 1-throat*.90*np.maximum(1-1/np.maximum(r,.01),0)
    q[:,0] = (x+.003)*taper-.003
    q[:,2] = (z+.037)*taper-.037
    # The near and far jaw edges in the close view are 98 mm apart at
    # y=1.49. Keep the chin tip narrow, restore cheek volume ahead of
    # the ramus and round the transition under the ear, off the lip seam.
    rim = ease((abs(x)-.022)/.020)
    jaw = np.exp(-((y-1.493)/.031)**2)*ease((-.012-z)/.055)
    q[:,0] += np.sign(x)*rim*jaw*(.0024+.0008*side)
    # The loose skin below the mandible is in shade, but it still has
    # volume. Relax only the undercut and the transition to the throat.
    neck = ease((1.492-y)/.030)*ease((z+.116)/.03)
    q[:,0] += neck*ease((y-1.412)/.031)*(.001+.046*x)
    for _ in range(5):
        q += (.28*neck[:,None])*((a@q)/count-q)
    # Unfold the bottom ring into the bound opening at the top of the shirt.
    base = ease((1.44-y)/.027)*ease((-.045-z)/.036)
    q[:,1] -= .011*base
    q[:,2] -= .006*base
    # Ease the rear windbreaker over the shoulders. Maintain the hem at the waist.
    jacket = parts['jacket']['V']
    jx,jy,jz = jacket.T
    jz += .022*ease((jz-.005)/.048)*ease((jy-1.11)/.145)*ease((1.48-jy)/.080)*ease((.182-abs(jx))/.053)
    # Round off the trainers' forefoot and instep.
    for side in ('L','R'):
        for key in ('shoe','sole'):
            shoe = parts[key+side]['V']
            shoe[:,1] += .023*ease((-.032-shoe[:,2])/.073)*ease(shoe[:,1]/.05)
            shoe[:,1] -= .016*ease((shoe[:,2]+.027)/.097)*ease((.079-shoe[:,1])/.047)
            shoe[:,2] -= .008*ease((-.033-shoe[:,2])/.065)*ease(shoe[:,1]/.048)
    # The fitted front hair and undershirt are fully replaced by the new
    # parted cap and a single curved fabric insert. Keep their atlas data
    # available while computing the shared roughness masks.
    for part in ('hair','polo'):
        parts[part].pop('atlas')
    collar = parts['collar']['V'].reshape(28,72,3)
    # Lower the zip, sharpen the folded tips and open the two front leaves.
    # Collar geometry and piping keep the same 72 samples around the neck.
    for j in range(28):
        c = collar[j]
        f = ease((-c[:,2]-.019)/.044)
        u = np.abs(np.linspace(-1.,1.,72))
        along = ease((u-.65)/.35)
        if j < 14:
            turn = (j%7)/6.
            target = .006+.048*turn
            pull = .012*(1-turn)
        else:
            turn = 1-(j%7)/6.
            target = .028+.028*turn
            pull = .026*(1-turn)
        c[:,0] += np.sign(c[:,0])*(target-abs(c[:,0]))*f*along**2
        c[:,1] += (.002-pull*along**2)*f
        c[:,2] -= (.006+.01*along)*(1-turn)*f
    # Return the stand into the collar. Both of its open raw edges sit
    # behind the shirt binding, instead of continuing across the neck.
    for j in range(14):
        c = collar[j]
        tuck = ease((.047-abs(c[:,0]))/.037)*ease((1.437-c[:,1])/.029)
        c[:,2] += .025*tuck
        c[:,1] -= .016*tuck
    # Slightly narrow the stand where it folds in and cradle the neck.
    for j in range(28):
        c = collar[j]
        root = ease((c[:,1]-1.412)/.043)*ease((.081-abs(c[:,0]))/.015)
        c[:,0] *= 1-.083*root
    # The V joins the top of the real zipper and sits above the shirt panel.
    for j in (20,27):
        p = collar[j]
        for sign in (1,-1):
            r = np.arange(16) if sign==-1 else 71-np.arange(16)
            v = np.linspace(0,1,len(r))
            target = np.column_stack([sign*np.interp(v,[0,.60,1],[.009,.105,.107]),
                         np.interp(v,[0,.37,.6,1],[1.374,1.391,1.388,1.423]),
                         np.interp(v,[0,.39,.6,1],[-.117,-.109,-.099,-.056])])
            target[:,2] += .002*(j==20)
            p[r] += (target-p[r])*(1-ease((v-.58)/.42))[:,None]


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
