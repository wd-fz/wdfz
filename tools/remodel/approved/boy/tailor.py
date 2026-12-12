import numpy as np
from scipy.spatial import cKDTree
from meshutil import adjacency

def ease(t):
    s=np.clip(t,0.,1.)
    return s*s*(3-2*s)

def rest(parts):
    # Curl fingers slightly and free them of the track pants. Move cuffs with the wrists.
    for hand,sign in [('handL',1.),('handR',-1.)]:
        V=parts[hand]['V']
        u=V[:,0]*sign
        y=V[:,1].copy()
        z=V[:,2].copy()
        palm=ease((.87-y)/.125)
        reach=ease((.82-y)/.145)
        finger=ease((.746-y)/.072)
        u+=.010+.015*palm+.009*reach-.004*finger
        V[:,0]=u*sign
        V[:,1]+=.032+.006*reach+.017*finger
        V[:,2]=z*(1-.21*palm)-.015-.008*palm
    V=parts['jacket']['V']
    x=np.abs(V[:,0])
    arm=ease((x-.145)/.045)*ease((1.105-V[:,1])/.23)
    V[:,0]+=(.010+.23*np.clip(.194-np.abs(V[:,0]),0,.026))*np.sign(V[:,0])*arm
    V[:,1]+=.031*np.maximum(arm,ease((x-.133)/.027)*ease((1.-V[:,1])/.14))
    V[:,2]-=.014*arm
    V=parts['trousers']['V']
    V[:,0]*=1-.067*ease((V[:,1]-.52)/.20)*ease((.94-V[:,1])/.105)
    # Gently close the ankles around the shoes, without squeezing the folds above the cuffs.
    a=ease((.18-V[:,1])/.11)
    V[:,0]+=.006*a*np.sign(V[:,0])
    V[:,2]+=.011*a
    V[:,1]+=.013*a
    # Follow the actual jaw while keeping the corners from tapering inward too quickly.
    V=parts['head']['V']
    V[:,0]*=1+.062*ease((1.585-V[:,1])/.063)*ease((V[:,1]-1.458)/.037)*ease((-V[:,2]-.060)/.049)
    # Keep the ear profile round without moving the jaw or temples.
    ear=ease((np.abs(V[:,0])-.069)/.013)*ease((V[:,2]+.096)/.036)*ease((1.635-V[:,1])/.023)
    V[:,0]-=np.sign(V[:,0])*.003*ear
    V[:,1]-=.004*ear
    # Sweep the leading bulk of the fringe back, allowing space for distinct wisps.
    h=parts['hair']['V']
    h[:,2]+=.007*ease((-h[:,2]-.143)/.052)*ease((1.693-h[:,1])/.055)
    upper=ease((h[:,1]-1.627)/.05)
    h[:,1]-=.0030*upper
    h[:,0]-=.0024*upper
    # Relax the raised front rim of the hairstyle before grooming.
    s=ease((-h[:,2]-.137)/.045)*ease((1.641-h[:,1])/.045)
    h[:,1]-=.004*s
    # Thin the locks at the ears to avoid a rectangular sideburn above the jaw.
    edge=ease((1.589-h[:,1])/.031)*ease((h[:,0]-.05)/.013)*ease((-h[:,2]-.04)/.028)
    h[:,0]+=(.065-h[:,0])*.66*edge
    h[:,2]+=(.0045+.3*(-.081-h[:,2]))*edge
    h[:,1]+=.009*edge
    # Match jacket centre opening to the gap in the pale undershirt.
def polo(p):
    V=p['V']
    width=ease((abs(V[:,0])-.006)/.059)
    V[:,1]-=.010*(1-width)
    V[:,1]+=.023*width
    V[:,2]-=.005
    V[:,0]*=1.013
    V[:,0]-=np.sign(V[:,0])*.007*ease((.03-abs(V[:,0]))/.017)
    V[:,1]-=.019*ease((np.abs(V[:,0])-.037)/.03)
    V[:,2]+=.009*ease((np.abs(V[:,0])-.037)/.03)
    V[:,0]*=1-.17*ease((np.abs(V[:,0])-.043)/.038)
    p['V']=V
