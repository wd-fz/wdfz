"""Combed hair, loose temple strands, a three-strand braid, ties and loose ends for R05."""
import numpy as np
from PIL import Image
from scipy.interpolate import PchipInterpolator
from meshutil import vertex_normals
from tailor import ease


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True),1e-12)


class Locks:
    """Solid tapered locks. Keep one set of skin weights on each cross section."""

    def __init__(self):
        self.vertices, self.tris, self.uvs, self.weights = [], [], [], []
        self.rng = np.random.default_rng(5352)
        self.count = 0

    def lock(self, path, normal, width, thick, weights, sides=4, tie=False):
        t = unit(np.gradient(path, axis=0))
        s = unit(np.cross(t,normal))
        n = np.cross(s,t)
        angles = np.arange(sides)*np.pi*2/sides
        x, z = np.cos(angles), np.sin(angles)
        offsets = (s*np.reshape(width,(-1,1)))[:,None,:]*x[None,:,None]
        offsets += (n*np.reshape(thick,(-1,1)))[:,None,:]*z[None,:,None]
        vertices = path[:,None,:]+offsets
        k = np.arange(len(path)*sides).reshape(-1,sides)[:-1]
        r = np.roll(k,-1,axis=1)
        faces = np.stack([np.stack([k,r,k+sides],2),np.stack([r,r+sides,k+sides],2)],2).reshape(-1,3)
        local = vertices.reshape(-1,3)[faces]
        outward = offsets.reshape(-1,3)[faces].mean(1)
        normals = np.cross(local[:,1]-local[:,0],local[:,2]-local[:,0])
        flip = (normals*outward).sum(1)<0
        faces[flip] = faces[flip,::-1]
        self.tris.append(faces+self.count)
        self.count += vertices.size//3
        self.vertices.append(vertices.reshape(-1,3))
        self.weights.append(np.repeat(weights,sides,axis=0))
        uv = np.empty((*vertices.shape[:2],2))
        uv[:,:,0] = (.903 if tie else self.rng.uniform(.09,.717)) + .054*x
        uv[:,:,1] = np.linspace(self.rng.uniform(.03,.21),self.rng.uniform(.78,.98),len(path))[:,None]
        self.uvs.append(uv.reshape(-1,2))

    def emit(self,add_prim,material,normal_center=None):
        p = np.vstack(self.vertices)
        t = np.vstack(self.tris)
        n = vertex_normals(p,t)
        if normal_center is not None:
            p[:,1] += (1.7103608-p[:,1].max())*ease((p[:,1]-1.666)/.04)
            n = unit(n*.48+unit(p-normal_center)*.75)
        add_prim(p,n,np.vstack(self.uvs),t,np.vstack(self.weights),material)


def texture(add_image,work):
    # Dark hair from the portrait and the narrow tie from the full back view.
    swatch = Image.open(work+'panel_close.png').crop((80,12,168,204)).resize((204,256))
    tie = Image.open(work+'panel_back.png').crop((369,79,385,84)).resize((52,256))
    atlas = Image.new('RGB',(256,256))
    atlas.paste(swatch,(0,0))
    atlas.paste(tie,(204,0))
    atlas.save(work+'locks.png')
    return add_image(work+'locks.png','PNG')


def material(name, tex):
    return {'name':name, 'pbrMetallicRoughness':{'baseColorTexture':{'index':tex},
            'metallicFactor':0., 'roughnessFactor':.855},
            'extensions':{'KHR_materials_specular':{'specularFactor':.09}}}

# The outer silhouette and the frontal part are independent of the template's bangs.
ORIGIN = np.array([-.0008, 1.597, -.036])
RADII = np.array([.087, .112, .112])
LINE = PchipInterpolator([0,.14,.36,.55,.69,.84,1.13,1.4,1.72,1.99,2.34,2.78,np.pi],
                         [.438,.418,.34,.187,.042,-.132,-.225,-.20,-.227,-.39,-.65,-.86,-.96])


def cap(lon, lat):
    x = np.sin(lon)*np.cos(lat)
    y = np.sin(lat)
    z = -np.cos(lon)*np.cos(lat)
    # A shallow, slightly meandering centre part with a raised bank on each side.
    dx = x - .020*np.sin(4.1*z)
    lift = .0015*np.exp(-((abs(dx)-.17)/.13)**2) - .00125*np.exp(-(dx/.028)**2)
    lift *= ease((y-.13)/.36)
    p = np.stack([x,y,z],axis=-1)*(RADII+lift[...,None])
    p[...,0] *= 1-.16*ease((-.1-y)/.7)
    p[...,2] += .009*ease((z-.01)/.87)*ease((.56-y)/.7)
    return ORIGIN+p


def comb(parts,add_prim,index):
    # Fill the scalp with a continuous surface, then comb fine locks along it.
    locks = Locks()
    rng = locks.rng
    def attach(path):
        return np.tile(parts['eyes']['W'][0],(len(path),1))
    lon = np.linspace(-np.pi,np.pi,113)
    apex = np.pi*.5
    base = LINE(abs(lon))
    lat = base + (apex-base)*np.linspace(0,1,29)[:,None]
    dome = cap(lon,lat)
    p = dome.reshape(-1,3)
    p = p[:-112]
    k = np.arange(dome.size//3).reshape(lat.shape)[:-1,:-1].ravel()
    step = len(lon)
    tri = np.vstack([np.column_stack([k,k+1,k+step]),np.column_stack([k+step,k+1,k+step+1])])
    tri = np.minimum(tri,len(p)-1)
    tri = tri[tri[:,0]!=tri[:,2]]
    n = unit((p-ORIGIN)/RADII**2)
    uv = np.column_stack([.35+.225*np.sin(lon*4)[None,:].repeat(len(lat),0).ravel()[:len(p)],
                          .06+.77*np.cos(lat).ravel()[:len(p)]])
    locks.vertices.append(p)
    locks.tris.append(tri[:,::-1])
    locks.uvs.append(uv)
    locks.weights.append(attach(p))
    locks.count = len(p)
    for sign in (-1,1):
        for i in range(64):
            t = np.linspace(0.,1.,17)
            f = (i+rng.random())/64
            # Start along the part, follow the temple and gather at the nape.
            root = .43+1.09*f
            path_lon = sign*PchipInterpolator([0,.2,.41,.6,.78,1],
                [.006,.41+.43*f,.87+.63*f,1.57+.43*f,2.25+.37*f,3.10])(t)
            path_lat = PchipInterpolator([0,.2,.41,.6,.78,1],
                [root,.31+1.02*f,-.036+.98*f,-.24+.88*f,-.37+.71*f,-.24])(t)
            path_lat += rng.uniform(-.023,.023)*np.sin(t*np.pi)
            path_lat = np.maximum(path_lat,LINE(abs(path_lon)) - rng.uniform(.00,.065))
            path = cap(path_lon,path_lat)
            ray = unit(path-ORIGIN)
            path += ray*(rng.uniform(.0009,.0024)*np.sin(t*np.pi)**.48-.0005)[:,None]
            width = rng.uniform(.00049,.00205)*(.22+.78*np.sin(t*np.pi)**.53)
            locks.lock(path,ray,width,width*.32,attach(path))
        # Soft locks split into separate flyaways in front of the ears.
        for i in range(26):
            t = np.linspace(0.,1.,15)
            h = rng.uniform(-.0062,.008)
            r = rng.uniform(-.003,.004)
            end = rng.uniform(.0,.058)
            guide = [[sign*.013,1.679,-.100],[sign*(.039+h),1.643,-.130+r],
                     [sign*(.053+h),1.591,-.128+r],[sign*(.067+h),1.532,-.111+r],
                     [sign*(.058+h),1.454+end,-.096+r]]
            path = PchipInterpolator([0,.22,.51,.79,1],guide)(t)
            path[:,0] += .0031*np.sin(t*8.3+rng.uniform(-2.,2.))
            path[:,2] += rng.uniform(-.008,.004)*t
            width = rng.uniform(.00016,.00077)*(1.02-t**1.4)
            locks.lock(path,unit(path-ORIGIN),width,width*.55,attach(path))
        for i in range(19):
            t = np.linspace(0,1,12)
            path = np.column_stack([sign*(.074+.006*np.sin(t*4)-.014*t)+rng.uniform(-.003,.005),
                                    1.61-t*rng.uniform(.087,.168),
                                    -.074-.006*t+rng.uniform(-.011,.010)+.01*np.sin(4.1*t)])
            path[0,0] -= sign*.009
            width = rng.uniform(.00026,.0011)*(1.024-t**1.28)
            locks.lock(path,unit(path-ORIGIN),width,width*.52,attach(path))
    locks.emit(add_prim,index,ORIGIN)


def braid(parts,add_prim,index):
    # A single continuous plait travels from the nape over the left shoulder.
    # Its free length follows the portrait and the front, not the rear panel.
    locks = Locks()
    guide = np.array([[0,1.589,.057],[-.015,1.560,.080],[-.045,1.522,.058],
                      [-.065,1.500,.016],[-.077,1.491,-.034],[-.087,1.464,-.079],
                      [-.095,1.411,-.116],[-.102,1.382,-.123],[-.109,1.344,-.124],
                      [-.118,1.312,-.129],[-.123,1.272,-.141]])
    dist = np.r_[0,np.cumsum(np.linalg.norm(np.diff(guide,axis=0),axis=1))]
    line = PchipInterpolator(dist/dist[-1],guide)
    def frame(t):
        core = line(t)
        tangent = unit(line.derivative()(t))
        cross = unit(np.cross(tangent,[1.,0.,0.]))
        side = unit(np.cross(cross,tangent))
        return core,side,cross
    def weights(t):
        w = np.zeros((len(t),parts['eyes']['W'].shape[1]))
        w[:,4] = 1.-ease((t-.056)/.35)
        w[:,3] = (1-w[:,4])*(1-ease((t-.20)/.39))*.79
        w[:,2] = 1.-w[:,3]-w[:,4]
        return w
    t = np.linspace(0,.887,147)
    center,side,cross = frame(t)
    width = (.92-.31*t)*(.64+.36*ease(t/.12))*(1-.40*ease((t-.805)/.08))
    for i in range(3):
        a = (t*3.32+i/3)*2*np.pi
        q = center + side*(.014*np.sin(a)*width)[:,None] + cross*(.0082*np.sin(2*a)*width)[:,None]
        locks.lock(q,cross,width*.0133,width*.0109,weights(t),sides=8)
    for u,r in [(.084,.021),(.88,.013)]:
        t = np.linspace(u-.012,u+.012,6)
        center,side,cross = frame(t)
        rr = r*(.96+.04*np.sin(np.arange(len(t))*np.pi/5))
        locks.lock(center,cross,rr,rr*.84,weights(t),sides=16,tie=True)
    for i in range(30):
        t = np.linspace(.875,locks.rng.uniform(.94,1.018),8)
        f = (t-t[0])/(t[-1]-t[0])
        center,side,cross = frame(t)
        a = 2*np.pi*i/30+.59*f
        r = locks.rng.uniform(.005,.021)*(.39+.69*np.sin(2.21*f))
        q = center + side*(r*np.cos(a))[:,None] + cross*(.6*r*np.sin(a))[:,None]
        width = locks.rng.uniform(.0024,.0052)*(1.018-f**1.32)
        locks.lock(q,cross,width,width*.73,weights(t))
    locks.emit(add_prim,index)
