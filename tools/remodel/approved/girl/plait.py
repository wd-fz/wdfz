"""Combed hair, loose temple strands, a three-strand braid, ties and loose ends for R05."""
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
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


def comb(parts,add_prim,index):
    locks = Locks()
    rng = locks.rng
    center = np.array([-.002,1.606,-.035])
    hair = parts['hair']
    cloud = np.vstack([hair['V'],hair['V'][hair['T']].mean(1)])-center
    rad = np.linalg.norm(cloud,axis=1)
    tree = cKDTree(unit(cloud))

    def shell(d):
        dist, indices = tree.query(unit(d),12)
        return gaussian_filter1d(np.average(rad[indices],weights=1/(.008+dist),axis=1),.58)

    def attach(q):
        return np.tile(parts['eyes']['W'][0],(len(q),1))

    # The central part fans sideways from the forehead, then is pulled back to the hair tie.
    for sign in (-1,1):
        for i in range(72):
            t = np.linspace(0.,1.,12)
            a = (i+rng.uniform(.1,.9))/72
            d = np.array([[sign*.015, .40+a*.80,-1.+1.13*a],
                          [sign*.89, .30+.69*a,-.68+.46*a],
                          [sign, -.015+.70*a,.04+.18*a],
                          [sign*.76, -.15+.49*a,.73],
                          [sign*.12, -.002,.98]])
            ray = PchipInterpolator([0,.29,.51,.73,1],d)(t)
            ray[:,1] += rng.uniform(-.048,.048)*np.sin(t*np.pi)
            ray = unit(ray)
            r = shell(ray)+np.interp(t,[0,.16,.48,.89,1],[-.004,.0025,.0032,.002,-.006])
            path = center + ray*r[:,None]
            width = rng.uniform(.00046,.00174)*(.21+.79*np.sin(t*np.pi)**.55)
            locks.lock(path,ray,width,width*.35,attach(path))
        # A few flyaways trace each cheek. Their roots sit in the shell, and
        # near the chin the wisps turn in toward the jaw without touching it.
        for i in range(18):
            t = np.linspace(0.,1.,10)
            h = rng.uniform(-.006,.008)
            drop = rng.uniform(.0,.065)
            root = [sign*rng.uniform(.009,.024),1.675,-.082]
            guide = [root,[sign*(.047+h),1.652,-.116],[sign*(.060+h),1.592,-.119],
                     [sign*(.065+h),1.521,-.107],[sign*(.061+h),1.459+drop,-.094]]
            path = PchipInterpolator([0,.26,.52,.76,1],guide)(t)
            path[:,0] += .0035*np.sin(t*6.5+rng.uniform(-1.5,1.5))
            path[:,2] += rng.uniform(-.007,.005)*t
            ray = unit(path-center)
            path[:2] = center + ray[:2]*(shell(ray[:2])+[-.006,.0003])[:,None]
            path[2:4,2] = -.116+rng.uniform(-.006,.003)
            path[1:4] = .4*path[1:4]+.3*(path[:3]+path[2:5])
            width = rng.uniform(.00018,.00082)*(1.02-t**1.40)
            locks.lock(path,ray,width,width*.60,attach(path))
        for i in range(10):
            t = np.linspace(0,1,8)
            path = np.column_stack([sign*(.078+.006*np.sin(t*4)-.004*t)+rng.uniform(-.004,.004),
                                    1.61-t*rng.uniform(.08,.157),
                                    -.066-.011*t+rng.uniform(-.009,.009)+.01*np.sin(4.1*t)])
            path[0,0] -= sign*.012
            width = rng.uniform(.0002,.0012)*(1.02-t**1.46)
            locks.lock(path,unit(path-center),width,width*.51,attach(path))
    locks.emit(add_prim,index,center)


def braid(parts,add_prim,index):
    locks = Locks()
    # Braid root and ends at back panel y=82 and 299. Independently shape the
    # centreline around the nape, the folded collar, and the curve of the jacket.
    yref = [1.18,1.234,1.302,1.373,1.43,1.483,1.533,1.561,1.589,1.607]
    zref = [.102,.103,.102,.097,.081,.071,.070,.078,.075,.057]
    path_z = PchipInterpolator(yref,zref)
    def axis(y):
        x = -.009+.004*np.sin((y-1.3)*15)
        return np.column_stack([x,y,path_z(y)])
    def weights(y):
        # Original joint order is verified in validate.py. Follow the chest below
        # the nape, the head above it, and distribute the bend over the neck.
        w = np.zeros((len(y),parts['eyes']['W'].shape[1]))
        w[:,4] = ease((y-1.47)/.111)
        w[:,3] = (1-w[:,4])*ease((y-1.38)/.152)*.59
        w[:,2] = 1.-w[:,3]-w[:,4]
        return w

    y = np.linspace(1.603,1.274,122)
    t = (y[0]-y)/(y[0]-y[-1])
    core = axis(y)
    width = (1-.36*t)*(.60+.40*ease(t/.11))*(1-.52*ease((t-.90)/.10))
    forward = np.array([0,0,1.])
    # At each crossing one strand is in front of the other two. With three
    # phases, twice the transverse frequency in depth makes a plait.
    for i in range(3):
        a = (t*2.37+i/3)*2*np.pi
        q = core+np.column_stack([.015*np.sin(a)*width,np.zeros_like(y),.008*np.sin(2*a)*width])
        locks.lock(q,forward,width*.0141,width*.0101,weights(y),sides=8)
    for y0,r in [(1.593,.023),(1.278,.0127)]:
        y = np.linspace(y0+.006,y0-.006,6)
        rr = r*(.955+.045*np.sin(np.arange(len(y))*np.pi/5))
        locks.lock(axis(y),forward,rr,rr*.86,weights(y),sides=20,tie=True)
    for i in range(26):
        t = np.linspace(0.,1.,8)
        y = 1.28-t*locks.rng.uniform(.059,.09)
        a = 2*np.pi*i/26
        r = locks.rng.uniform(.004,.020)*(.42+.68*np.sin(2.17*t))
        q = axis(y)+np.column_stack([r*np.cos(a+.48*t),np.zeros_like(t),.69*r*np.sin(a+.48*t)])
        width = locks.rng.uniform(.0025,.0054)*(1.018-t**1.36)
        locks.lock(q,forward,width,width*.73,weights(y))
    locks.emit(add_prim,index)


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
