"""Asymmetric bob from measured sections, with swept locks and individually tapered ends."""
import numpy as np
from scipy.interpolate import PchipInterpolator
from meshutil import adjacency, vertex_normals
from scipy.ndimage import gaussian_filter
from model import ease, xyz, weight, grid, part, Y

# y, left, right, front, rear, left & right inner edge, edge depth. The opening at the
# forehead is offset towards her left. Its other edge sweeps across the right temple.
PROFILE = np.array([
    [37,193.995,194.005,528,528.01,194,194,528],
    [38,183,205,517,540,194,194,517],
    [41,174,214,505,550,194,194,505],
    [46,165,221,492,558,194,194,492],
    [53,157,227,480,564,194,194,480],
    [60,151,232,472,570,196,196,472],
    [65,148,235,467,575,196,196,473],
    [71,145,237,464,578,185,204,476],
    [82,139,241,463,581,177,216,477],
    [93,136,244,471,584,173,224,485],
    [101,134,246,478,586,169,227,496],
    [108,133,247,492,587,165,228,509],
    [114,132,248,506,588,163,225,525],
    [123,132,248,520,588,160,220,537],
    [131,133,247,519,587,161,219,534],
    [138,134,245,514,585,165,218,527],
    [145,137,243,518,582,168,217,527],
    [153,145,236,519,576,169,216,524],
    [157,154,230,522,571,169,216,526],
    [160,162,225,527,565,170,217,530]
],float)
CURVE = PchipInterpolator(np.sqrt(PROFILE[:,0]-37),PROFILE[:,1:])


def surface(row, s):
    # s runs from -1 (one side of the part) to +1 (the other) around the nape.
    lo,hi,front,rear,left,right,edge = np.moveaxis(CURVE(np.sqrt(np.maximum(row-37,0))),-1,0)
    cx = (lo+hi)*.5
    rx = (hi-lo)*.5
    mid = (front+rear)*.5
    width = (rear-front)*.5
    side = np.where(s>=0,1,-1)
    opening = ease((row-60)/5)
    angle = np.arcsin(np.clip((np.where(s<0,left,right)-cx)/rx,-.89,.89))*opening
    a = (1-np.abs(s))*np.pi*side + np.abs(s)*angle
    edge_fade = ease((np.abs(s)-.82)/.18)
    x = cx + rx*np.sin(a)
    # The edge tucks back into the head instead of ending as a free vertical flap.
    z = mid-width*np.cos(a)
    z += (edge-(mid-width*np.cos(angle)))*edge_fade
    # A small forward roll of the fringe catches the light in profile.
    z -= 3*ease((row-54)/23)*ease((106-row)/22)*ease((np.abs(s)-.72)/.20)
    # Ear relief. Leave the ear-facing arc at scalp radius, then flare behind it.
    ear = np.exp(-((z-527)/20.)**2 - ((row-114)/23.)**2)
    x += (cx-x)*ear*.014
    # On her left the ear sits outside the combed section. Move those locks
    # behind the helix gradually while preserving the back of the bob.
    z += 11*ease((s-.47)/.36)*np.exp(-((row-111)/11.)**2)
    # Place the long side locks in front of the ear, and the inward turn at the nape.
    y = row + ease((row-136)/24)*(1.8*np.cos(a*2)+1.1*np.sin(11*a+.5))
    wave = np.sin(22*a+row*.072)+.64*np.sin(41*a-row*.11)
    lift = wave * ease((row-38)/35) * (.13+.25*ease((row-107)/45))
    x += np.sin(a)*lift
    z -= np.cos(a)*lift
    return xyz(x,y,z)


def norm(x):
    return x / np.maximum(np.linalg.norm(x, axis=-1,keepdims=True),1.e-12)


def hair(pieces):
    # Keep an extra strip on the underside joining the visible outer edge to the skull.
    # Sample arc length near the pole so the crown is round even in profile.
    sy = np.r_[37+23*np.linspace(.002,1,15)**2,np.linspace(61,160,53)]
    u = np.linspace(-1,1,101)
    U,rows = np.meshgrid(u,sy)
    p = surface(rows,U)
    turn = p[-1].copy()
    turn[:,0] *= .79
    turn[:,2] *= .85
    turn[:,1] += .0018
    inside = turn.copy()
    inside[:,0] *= .66
    inside[:,2] *= .18
    inside[:,1] += .046
    p = np.concatenate([p,turn[None],inside[None]])
    # Bevel the parting back towards the underlying scalp on a short curved arc.
    edge = p[:,[0,-1]]
    open_part = np.r_[ease((sy-64)/16),1.,1.][:,None]
    forehead = np.r_[ease((sy-62)/7)*ease((96-sy)/17),0,0][:,None]
    bends = []
    for t in np.linspace(.25,1.,4):
        q = edge.copy()
        q[:,:,0] *= 1 - .067 * open_part * np.sin(t*2.1)
        q[:,:,1] -= .0026 * open_part * np.sin(t*2.1)
        q[:,:,2] += (.00002 + .026*open_part + .02*forehead)*t**1.8
        bends.append(q)
    p = np.concatenate([q[:,0:1] for q in bends[::-1]]+[p]+[q[:,1:2] for q in bends],axis=1)
    t = grid(*p.shape[:2],wrap=False)
    v = p.reshape(-1,3)
    # Rows run from the viewer's left to right via the back, in the same orientation as grid().
    test = vertex_normals(v,t)
    if np.median(np.sum(test*(v-[0,1.57,0]),axis=1)) < 0:
        t = t[:,::-1]
    # Keep the skull under the crown. The visible forehead, cheeks and jaw stay fixed.
    head = pieces['head']['V']
    cap = ease((head[:,1]-1.593)/.078) * ease((head[:,2]+.105)/.035)
    head[:,0] *= 1-.085*cap
    head[:,2] *= 1-.080*cap
    head[:,1] -= .012*cap
    # Round just the projecting helix and lobe. The original rig's ear ends
    # abruptly at the lower edge where it used to be hidden by the bob.
    adjacent = adjacency(pieces['head']['T'],len(head))
    degree = np.asarray(adjacent.sum(axis=1)).clip(min=1)
    ear = ease((np.abs(head[:,0])-.064)/.016)*ease((.032-np.abs(head[:,2]+.009))/.013)
    ear *= ease((.042-np.abs(head[:,1]-1.554))/.014)
    for _ in range(3):
        head += (.34*ear)[:,None]*(adjacent@head/degree-head)
    lobe = ear*ease((1.548-head[:,1])/.018)
    head[:,0] *= 1-.049*lobe
    head[:,1] -= .003*lobe*ease((.086-np.abs(head[:,0]))/.015)
    # Average normals across the centre seam above the parting.
    n = vertex_normals(v,t).reshape(p.shape)
    closed = np.where(sy<=65)[0]
    n[closed,:5] = n[closed,-5:] = norm(n[closed,5]+n[closed,-6])[:,None]
    # Slightly smooth the combed section, including its downward return above the ears.
    n = norm(gaussian_filter(n,(1.18,1.5,0),mode='nearest')).reshape(-1,3)
    # The portrait shows a wide, heavy sweep over the left brow and a finer taper
    # on the opposite temple. Use elliptic sections in front of the swept-back cap.
    for side in (-1,1):
        row = np.linspace(60,127,36)
        x,z,rx,rz = temple(row,side)
        theta = np.linspace(0,2*np.pi,16,endpoint=False)[:,None]
        xx = x+rx*np.sin(theta)
        zz = z+rz*np.cos(theta)
        q = xyz(xx.T,row[:,None],zz.T).reshape(-1,3)
        tri = grid(len(row),len(theta))
        axis = xyz(x,row,z)
        radial = q-np.repeat(axis,len(theta),axis=0)
        if np.mean(np.sum(vertex_normals(q,tri)*radial,axis=1)) < 0:
            tri = tri[:,::-1]
        # Match the roots to the surrounding cap. Let the normals gradually turn
        # into the smaller swept locks along their length.
        blend = np.repeat(.4+.6*ease((row-80)/38),len(theta))[:,None]
        radial_n = norm(q-[0,1.565,-.002])
        local_n = norm(vertex_normals(q,tri)*blend+radial_n*(1-blend))
        n = np.concatenate((n,local_n))
        t = np.concatenate((t,tri+len(v)))
        v = np.concatenate((v,q))
    pieces['hair'] = part(v,t,weight(v,'Head'),N=n)


def temple(row,side):
    # Each section records the centre of a swept lock and its two radii.
    guides = np.array([
        [60,181,207,488,5,4,4],
        [67,177,212,480,8,5,5],
        [76,173,216,477,8,4,5],
        [86,168,222,477,8,3,4],
        [96,164,226,482,7,2.6,4],
        [105,159,230,491,6.7,1.9,3],
        [114,154,231,502,4.5,1.3,2],
        [122,154,229,512,1.7,.58,1],
        [127,157,226,518,.06,.05,.08]])
    a,b,z,r,s,d = PchipInterpolator(guides[:,0],guides[:,1:])(row).T
    return (a,z,r,d) if side<0 else (b,z,s,d)


def strands(parts,add_prim,index):
    """Extra swept locks. Their UVs run along a dark lock from the detailed portrait."""
    rng = np.random.default_rng(74603)
    vv,tt,uv = [],[],[]
    def lock(path, width):
        d = norm(np.gradient(path,axis=0))
        n = norm(path-[0,1.545,.002])
        across = norm(np.cross(n,d))
        n = norm(np.cross(d,across))
        u = np.linspace(0,1,len(path))
        r = width*(.05+.95*(1-u**1.55))*(.56+.44*ease(u/.19))
        a = np.arange(4)*np.pi*.5
        q = path[:,None,:]+r[:,None,None]*(np.cos(a)[None,:,None]*across[:,None,:]+
                                             .42*np.sin(a)[None,:,None]*n[:,None,:])
        off = len(vv)
        vv.extend(q.reshape(-1,3))
        t = grid(len(path),4)
        outward = (q-path[:,None]).reshape(-1,3)[t].mean(1)
        points = q.reshape(-1,3)
        normals = np.cross(points[t[:,1]]-points[t[:,0]],points[t[:,2]]-points[t[:,0]])
        t[np.sum(normals*outward,axis=1)<0] = t[np.sum(normals*outward,axis=1)<0,::-1]
        tt.extend(t+off)
        uv.extend(np.stack(np.broadcast_arrays(rng.uniform(.13,.87)+.09*np.cos(a),.1+.81*u[:,None]),-1).reshape(-1,2))
    # Keep the swept locks close to the scalp. The cheek wisps run a longer arc,
    # with just a few tips leaving the outer silhouette below the ears.
    for sign in (-1,1):
        for i in range(42):
            u = np.linspace(0,1,15)
            tip = rng.uniform(.01,.994)
            top = rng.uniform(77,124)
            rows = top + u*(159.4-top)
            dirs = tip + rng.uniform(-.023,.023)*np.sin(np.pi*u)
            path = surface(rows,dirs*sign)
            lift = -.0017 + .0017*ease((u-.38)/.45)
            path += norm(path-[0,1.562,-.013])*lift[:,None]
            path[:,1] -= rng.uniform(.002,.008)*u**6
            lock(path,rng.uniform(.00014,.00040))
        # Face-framing pieces curve down from the part and over the temples.
        # Each root is embedded in the crown and the tips turn behind the ear.
        for i in range(6):
            u = np.linspace(0,1,28)
            row = 90 + (rng.uniform(117,129)-90)*u
            x,z,r,d = temple(np.minimum(row,127),sign)
            drift = rng.uniform(-2.5,3.0)*ease(u/.8)
            path = xyz(x+sign*(rng.uniform(-1.1,.70)*r+drift),row,z-d*.68-drift)
            lock(path,rng.uniform(.00012,.00029))
    # Trace individual lashes from the portrait curves onto the warped lids. Read the
    # nearest depth of cornea or eyelid at each root, keeping the base slightly embedded.
    import json
    import cv2
    from pathlib import Path
    from raster import zbuffer
    from bake import Close
    from model import f
    close = Close(f)
    lm = np.asarray(json.loads(Path('face_landmarks.json').read_text())['close'])
    depth = np.full((close.h,close.w),np.inf)
    for name in ['head','eyes']:
        src = parts[name]
        xy, d = close.project(src['V'])
        depth = np.minimum(depth,zbuffer(xy,d,src['T'],depth.shape)[0])
    depth = cv2.erode(depth.astype(np.float32), np.ones((3,3),np.uint8))
    for ids,direction,upper in [
        ([33,246,161,160,159,158,157,173,133],1,True),
        ([33,7,163,144,145,153,154,155,133],1,False),
        ([263,466,388,387,386,385,384,398,362],-1,True),
        ([263,249,390,373,374,380,381,382,362],-1,False)
    ]:
        curve = PchipInterpolator(np.arange(9),lm[ids,:2])
        for t in np.linspace(1.05,6.15,27 if upper else 16):
            x,y = curve(t+rng.uniform(-.06,.06))
            y += -1.45 if upper else .85
            z = depth[int(y),int(x)]
            if not np.isfinite(z):
                continue
            xy = close.s*close.R@np.array([x,y])+close.t
            root = np.array([(f.cx-xy[0])/f.scale,(f.base-xy[1])/f.scale,z+.0014])
            u = np.linspace(0,1,4)
            length = rng.uniform(.0036,.0057) if upper else rng.uniform(.0027,.0041)
            tilt = direction*(.46-.066*t+rng.uniform(-.05,.07))
            path = root + length*np.stack([u*tilt,u*u*(.29 if upper else -.26),-u],axis=1)
            lock(path,.00014 if upper else .000085)
    v,t = np.asarray(vv),np.asarray(tt)
    v[:,1] = np.minimum(v[:,1],Y(37.02))
    n = norm(.53*vertex_normals(v,t)+.84*norm(v-[0,1.556,-.015]))
    add_prim(v,n,np.asarray(uv),t,weight(v,'Head'),index)
