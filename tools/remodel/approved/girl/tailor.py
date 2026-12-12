"""Adjust cuffs, wrists and hems to the lower row's fit before unwrapping."""
import numpy as np


def ease(t):
    t = np.clip(t, 0, 1)
    return t*t*(3-2*t)


def rest(parts):
    # The wrists hang near the front of the trousers in the profile. Fold the fingers
    # inward around the palm without letting their knuckles enter the thighs.
    for name, sign in (('handL',1), ('handR',-1)):
        p = parts[name]['V']
        palm = ease((.87-p[:,1])/.135)
        fingertip = ease((.77-p[:,1])/.10)
        p[:,0] += sign*(.009 + .018*palm - .006*fingertip)
        p[:,1] += .014 + .037*fingertip
        p[:,2] = p[:,2]*(1-.43*palm) - .071 - .015*palm

    jacket = parts['jacket']
    p = jacket['V']
    # Shape only the sleeve, even when it rests on the outer edge of the jacket.
    arm = ease(jacket['W'][:,[6,7,8,15,16,17]].sum(1)) * ease((1.37-p[:,1])/.48)
    wrist = arm*ease((.93-p[:,1])/.085)
    p[:,2] -= .062*arm
    p[:,0] += np.sign(p[:,0])*(.011*wrist - .003*arm)
    p[:,1] += .009*wrist
    hem = (1-arm) * ease((1.075-p[:,1])/.172)
    p[:,1] -= (.038 + .013*ease((p[:,2]+.08)/.14))*hem
    p[:,0] *= 1 - .095*hem
    # The profile measures both the jacket and the plait. Allow for the plait
    # behind the shoulder blades and ease the heavy jacket front back toward the chest.
    cut = ease((p[:,1]-1.10)/.17)*ease((1.485-p[:,1])/.12)
    p[:,2] -= (.004+.034*cut)*ease((p[:,2]-.006)/.083)
    p[:,2] += .008*ease((-p[:,2]-.105)/.046)
    p[:,1] -= .017*ease((p[:,1]-1.315)/.12)*ease((-.031-p[:,2])/.054)
    p[:,0] += np.sign(p[:,0])*.0025*ease((p[:,1]-1.04)/.13)*arm

    p = parts['trousers']['V']
    p[:,0] *= 1 - .15*ease((p[:,1]-.57)/.18)
    p[:,2] *= 1 - .10*ease((p[:,1]-.78)/.075)
    ankle = ease((.17-p[:,1])/.10)
    p[:,1] += .014*ankle
    p[:,0] += .009*ankle*np.sign(p[:,0])
    p[:,2] += .012*ease((p[:,1]-.45)/.12)*ease((.768-p[:,1])/.082)
    p[:,2] -= (.008+.014*ease((p[:,2]-.016)/.065))*ease((.395-p[:,1])/.20)
    p[:,0] += np.sign(p[:,0])*.004*ease((p[:,1]-.51)/.18)*ease((.81-p[:,1])/.10)

    p = parts['hair']['V']
    p[:,1] -= .002*ease((p[:,1]-1.665)/.04)
    # Reduce the overhanging portion of the shell beside the part, with
    # uncovered scalp as the inner bound. Keep the loose strands independent.
    from scipy.spatial import cKDTree
    scalp = parts['head']['V']
    center = np.array([-.003,1.597,-.036])
    direction = p-center
    r = np.linalg.norm(direction,axis=1)
    direction /= r[:,None]
    delta = scalp-center
    lengths = np.linalg.norm(delta,axis=1)
    tree = cKDTree(delta/lengths[:,None])
    _, inds = tree.query(direction,4)
    reach = np.maximum(r-lengths[inds].mean(1)-.004,0)
    weight = ease((-p[:,2]-.072)/.032)*ease((1.683-p[:,1])/.065)
    p -= direction*(.93*reach*weight)[:,None]


def polo(piece):
    p = piece['V']
    wide = ease((abs(p[:,0])-.01)/.05)
    p[:,1] += -.022+.016*wide
    p[:,2] -= .002*(1-wide)
    p[:,0] *= 1-.09*wide
