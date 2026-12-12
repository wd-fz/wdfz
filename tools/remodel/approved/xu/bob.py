"""Asymmetric bob from measured sections, with swept locks and individually tapered ends."""
import numpy as np
from scipy.interpolate import PchipInterpolator
from meshutil import vertex_normals
from model import ease, xyz, weight, grid, part, Y

# y, left, right, front, rear, left & right inner edge, edge depth. The opening at the
# forehead is offset towards her left. Its other edge sweeps across the right temple.
PROFILE = np.array([
    [37,193.9,194.1,528,528.2,194,194,528],
    [38,183,205,517,540,194,194,517],
    [41,174,214,505,550,194,194,505],
    [46,165,221,492,558,194,194,492],
    [53,157,227,480,564,194,194,480],
    [60,152,232,472,570,194,194,472],
    [65,149,235,467,575,193,197,483],
    [71,146,237,464,578,182,205,481],
    [82,140,241,463,581,175,214,478],
    [93,136,244,465,584,170,220,478],
    [103,134,246,469,586,165,225,485],
    [115,132,248,482,588,157,229,504],
    [126,133,248,507,588,155,228,524],
    [135,134,247,516,585,158,227,528],
    [145,137,243,518,582,163,223,527],
    [153,145,236,519,576,165,221,524],
    [157,154,230,522,571,167,220,526],
    [160,162,225,527,565,170,217,530]
],float)
CURVE = PchipInterpolator(PROFILE[:,0],PROFILE[:,1:])


def surface(row, s):
    # s runs from -1 (one side of the part) to +1 (the other) around the nape.
    lo,hi,front,rear,left,right,edge = np.moveaxis(CURVE(row),-1,0)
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
    z -= 12*ease((row-52)/20)*ease((108-row)/19)*ease((np.abs(s)-.77)/.18)
    # Ear relief. Leave the ear-facing arc at scalp radius, then flare behind it.
    ear = np.exp(-((z-527)/9.)**4 - ((row-116)/14.)**4)
    x += (cx-x)*ear*.245
    # Place the long side locks in front of the ear, and the inward turn at the nape.
    y = row + ease((row-136)/24)*(3*np.cos(a*2)+1.8*np.sin(11*a+.5))
    wave = np.sin(22*a+row*.072)+.64*np.sin(41*a-row*.11)
    lift = wave * ease((row-38)/35) * (.24+.35*ease((row-107)/45))
    x += np.sin(a)*lift
    z -= np.cos(a)*lift
    return xyz(x,y,z)


def norm(x):
    return x / np.maximum(np.linalg.norm(x, axis=-1,keepdims=True),1.e-12)


def hair(pieces):
    # Keep an extra strip on the underside joining the visible outer edge to the skull.
    sy = np.r_[np.linspace(37,60,9),np.linspace(61,160,38)]
    u = np.linspace(-1,1,79)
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
    q = p[:,[0,-1]].copy()
    q[:,:,0] *= .79
    q[:,:,2] *= .735
    q[:,:,1] -= .003
    p = np.concatenate((q[:,0:1],p,q[:,1:2]),axis=1)
    t = grid(*p.shape[:2],wrap=False)
    v = p.reshape(-1,3)
    # Rows run from the viewer's left to right via the back, in the same orientation as grid().
    test = vertex_normals(v,t)
    if np.median(np.sum(test*(v-[0,1.57,0]),axis=1)) < 0:
        t = t[:,::-1]
    # Keep the skull under the crown. The visible forehead, cheeks, ears and jaw stay fixed.
    head = pieces['head']['V']
    cap = ease((head[:,1]-1.593)/.078) * ease((head[:,2]+.105)/.035)
    head[:,0] *= 1-.085*cap
    head[:,2] *= 1-.080*cap
    head[:,1] -= .012*cap
    pieces['hair'] = part(v,t,weight(v,'Head'))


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
    for i in range(240):
        u = np.linspace(0,1,10)
        sign = 1 if i%2 else -1
        tip = rng.uniform(.025,.994)
        start = rng.uniform(.057,.997)
        if i<125:
            rows = rng.uniform(38.5,57) + u*rng.uniform(42,84)
            start = tip + rng.uniform(0,.091)
        else:
            top = rng.uniform(66,112)
            rows = top + u*(159.6-top)
            start = tip + rng.uniform(-.074,.083)
        dirs = np.clip(tip*u + start*(1-u)+.028*np.sin(u*np.pi*1.5),.001,.995)
        p = surface(rows,dirs*sign)
        lift = np.interp(u,[0,.23,.68,1],[-.005,.0021,.0025,.0004])
        p += norm(p-[0,1.562,-.013])*lift[:,None]*rng.uniform(.32,.92)
        if i>=125:
            p[-2:,1] -= rng.uniform(.001,.010)*np.array([.3,1])
        lock(p,rng.uniform(.0004,.0021))
    # Wind-swept wisps at each cheek, broken up near the eye and curling back towards the jaw.
    for sign in (-1,1):
        for i in range(18):
            u = np.linspace(0,1,13)
            end = rng.uniform(105,148)
            row = 55+(end-55)*u
            path = surface(row,sign*(rng.uniform(.90,.98)+.012*np.sin(u*5)))
            path += norm(path-[0,1.55,0]) * ((-.003+.0055*ease(u/.17))[:,None])
            path[:,0] += sign*rng.uniform(.001,.011)*u**1.3
            path[:,2] -= rng.uniform(0,.012)*ease((u-.4)/.6)
            lock(path,rng.uniform(.00035,.00135))
    # Long, face-framing strands pass in front of each ear, leaving the lobes visible.
    for sign in (-1,1):
        for i in range(12):
            u = np.linspace(0,1,12)
            x0 = rng.uniform(16,23)
            x1 = rng.uniform(34,41)
            y0 = rng.uniform(59,79)
            y1 = rng.uniform(115,145)
            x = 194+sign*(x0+(x1-x0)*ease(u/.87)+1.6*np.sin(4*u))
            y = y0 + (y1-y0)*u
            z = np.interp(u,[0,.23,.55,.82,1],[478,476,485,499,508])+rng.uniform(-3,3)
            path = xyz(x,y,z)
            path[:3] = surface(y[:3],sign*np.array([.855,.897,.94]))
            lock(path,rng.uniform(.00022,.00082))
    # Break up the centre part with short wisps curving down onto the forehead.
    for sign in (-1,1):
        for i in range(9):
            u = np.linspace(0,1,9)
            x = 195 + sign*(rng.uniform(0,3)+rng.uniform(15,23)*u)
            y = 55 + u*rng.uniform(15,26) - 3*np.sin(2.8*u)
            z = 480 - 7*np.sin(u*3.2) + rng.uniform(-2,2)
            path = xyz(x,y,z)
            path[:2] = surface(y[:2],sign*np.array([.889,.919]))
            lock(path,rng.uniform(.00013,.00052))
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
            lock(path,.00022 if upper else .000145)
    v,t = np.asarray(vv),np.asarray(tt)
    v[:,1] = np.minimum(v[:,1],Y(37.02))
    n = norm(.53*vertex_normals(v,t)+.84*norm(v-[0,1.556,-.015]))
    add_prim(v,n,np.asarray(uv),t,weight(v,'Head'),index)
