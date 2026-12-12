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
        self.axes = []

    def lock(self, path, normal, width, thick, weights, sides=4, tie=False, spine=None):
        t = unit(np.gradient(path, axis=0))
        s = unit(np.cross(t,normal))
        n = np.cross(s,t)
        angles = np.arange(sides)*np.pi*2/sides
        x, z = np.cos(angles), np.sin(angles)
        offsets = (s*np.reshape(width,(-1,1)))[:,None,:]*x[None,:,None]
        offsets += (n*np.reshape(thick,(-1,1)))[:,None,:]*z[None,:,None]
        vertices = path[:,None,:]+offsets
        if spine is not None:
            self.axes.append(unit(vertices-spine[:,None,:]).reshape(-1,3))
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
            if p[:,1].max()>1.704:
                p[:,1] += (1.7103608-p[:,1].max())*ease((p[:,1]-1.666)/.04)
            # Orient the fine filaments with their parent locks. Avoid a
            # highlight at every side of every strand on a dark scalp.
            normal = unit((p-normal_center)/RADII**2)
            normal[:,2] -= .28*ease((-.03-p[:,2])/.04)
            n = unit(.27*n+.88*normal)
        else:
            # A plait has a common highlight along its envelope. Individual
            # sweeps contribute just the residual curvature at each crossing.
            axis = np.vstack(self.axes)
            n = unit(.54*n+.65*axis)
        add_prim(p,n,np.vstack(self.uvs),t,np.vstack(self.weights),material)


def texture(add_image,work):
    # Dark hair from the portrait and the narrow tie from the full back view.
    # Strand flow follows the length of a sweep. Draw fibre contrast
    # from the dark, combed strip beside the centre part.
    sample = Image.open(work+'panel_close.png')
    swatch = sample.transform((204,256), Image.Transform.QUAD,
        (165,9,74,180,132,180,239,9), Image.Resampling.BICUBIC)
    tie = Image.open(work+'panel_back.png').crop((369,79,385,84)).resize((52,256))
    atlas = Image.new('RGB',(256,256))
    # Low albedo variation follows each strand continuously around the
    # three sweeps. A single texture works on the crown and the loose ends.
    rng = np.random.default_rng(118)
    v,u = np.mgrid[:256,:204]
    grain = rng.uniform(-.25,.25,204)[(u+np.rint(1.7*np.sin(v/68+u*.035)).astype(int))%204]
    sheen = (.88+.12*np.cos(v*.064+u*.045)+grain)[:,:,None]
    fibers = np.clip((np.asarray(swatch)*1.05+6.)*sheen,9,48)
    atlas.paste(Image.fromarray(fibers.astype('uint8')),(0,0))
    atlas.paste(tie,(204,0))
    atlas.save(work+'locks.png')
    return add_image(work+'locks.png','PNG')


def flyaways(add_image,work):
    # A continuous transparency taper keeps the smallest locks from
    # breaking into isolated black pixels at handheld resolutions.
    h = np.linspace(0.,1.,96)
    alpha = 99.*ease(h/.14)*ease((1-h)/.50)
    rgba = np.empty((96,16,4),dtype=np.uint8)
    rgba[:,:,:3] = np.linspace([13,12,12],[24,22,23],16).astype('uint8')
    rgba[:,:,3] = alpha[:,None]
    Image.fromarray(rgba).save(work+'loose.png')
    return add_image(work+'loose.png','PNG')


def material(name, tex):
    return {'name':name, 'pbrMetallicRoughness':{'baseColorTexture':{'index':tex},
            'metallicFactor':0., 'roughnessFactor':.855},
            'extensions':{'KHR_materials_specular':{'specularFactor':.09}}}

# The outer silhouette and the frontal part are independent of the template's bangs.
ORIGIN = np.array([-.0008, 1.597, -.036])
RADII = np.array([.091, .112, .112])
LINE = PchipInterpolator([0,.14,.36,.55,.69,.84,1.13,1.4,1.72,1.99,2.34,2.78,np.pi],
                         [.538,.501,.403,.228,-.026,-.18,-.32,-.215,-.265,-.39,-.65,-.86,-.96])


def cap(lon, lat):
    x = np.sin(lon)*np.cos(lat)
    y = np.sin(lat)
    z = -np.cos(lon)*np.cos(lat)
    # A shallow, slightly meandering centre part with a raised bank on each side.
    dx = x - .020*np.sin(4.1*z)
    lift = .0015*np.exp(-((abs(dx)-.17)/.13)**2) - .00125*np.exp(-(dx/.028)**2)
    lift *= ease((y-.13)/.36)
    p = np.stack([x,y,z],axis=-1)*(RADII+lift[...,None])
    # Under the ridge the hair turns inward and follows the temple.
    roll = ease((.52-y)/.58)*ease((.12-z)/.48)
    p[...,0] *= 1-.16*ease((-.1-y)/.7)-.038*roll
    p[...,2] += .003*roll
    p[...,1] -= .0012*roll*np.sin(12*lon+.8)
    p[...,0] += .0012*np.sin(14*lon+6*lat)*np.cos(lat)**2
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
    # The lower edge turns into the head. This strip is connected to
    # the skinning of the crown at every point, including the parting.
    rim = dome[0]
    ring = np.arange(len(rim)-1)
    start = locks.count
    tuck = rim.copy()
    tuck[:,0] *= .75
    tuck[:,2] = ORIGIN[2]+(tuck[:,2]-ORIGIN[2])*.79
    tuck[:,1] -= .001
    faces = np.vstack([np.column_stack([ring,ring+1,ring+start]),
                       np.column_stack([ring+start,ring+1,ring+1+start])])
    locks.vertices.append(tuck)
    locks.tris.append(faces)
    locks.uvs.append(uv[:len(tuck)]*[1,.96])
    locks.weights.append(attach(tuck))
    locks.count += len(tuck)
    loose = Locks()
    for sign in (-1,1):
        for i in range(64):
            t = np.linspace(0.,1.,17)
            f = (i+rng.random())/64
            # Start along the part, follow the temple and gather at the nape.
            root = .49+1.03*f
            path_lon = sign*PchipInterpolator([0,.2,.41,.6,.78,1],
                [.006,.41+.43*f,.87+.63*f,1.57+.43*f,2.25+.37*f,3.10])(t)
            path_lat = PchipInterpolator([0,.2,.41,.6,.78,1],
                [root,.31+1.02*f,-.036+.98*f,-.24+.88*f,-.37+.71*f,-.24])(t)
            path_lat += (rng.uniform(-.055,.055)+.012*np.sin(11*t+13*f))*np.sin(t*np.pi)
            path_lat = np.maximum(path_lat,LINE(abs(path_lon)) - rng.uniform(.00,.043))
            path = cap(path_lon,path_lat)
            ray = unit(path-ORIGIN)
            path += ray*(rng.uniform(.00065,.00172)*np.sin(t*np.pi)**.48-.0005)[:,None]
            width = rng.uniform(.00044,.00142)*(.22+.78*np.sin(t*np.pi)**.53)
            locks.lock(path,ray,width,width*.32,attach(path))
        # The longer locks share a single, curved contour at the temples.
        # Their roots are inside the crown, the tips separate over the cheek.
        for i in range(28):
            t = np.linspace(0.,1.,18)
            group, local = divmod(i,7)
            f = (local+rng.random())/7.
            h = rng.uniform(-.0022,.0022)+.0058*(group-1)+.002*(f-.5)
            r = rng.uniform(-.0035,.002)
            end = rng.uniform(.003,.054)
            guide = [[sign*.009,1.687,-.097],[sign*(.039+h),1.637,-.128+r],
                     [sign*(.055+h),1.587,-.124+r],[sign*(.064+h),1.534,-.108+r],
                     [sign*(.057+h),1.445+end,-.091+r]]
            path = PchipInterpolator([0,.22,.51,.78,1],guide)(t)
            path[:,0] += .0033*np.sin(t*8.3+group*.89+f*.62)
            path[:,2] += rng.uniform(-.008,.004)*t
            width = rng.uniform(.00028,.00068)*(1.02-.59*t**1.4)
            loose.lock(path,unit(path-ORIGIN),width,width*.55,attach(path))
        for i in range(14):
            t = np.linspace(0.,1.,15)
            phase = rng.uniform(.0,1.8)
            path = np.column_stack([
                sign*(.071+.009*np.sin(t*4+phase)-.012*t)+rng.uniform(-.005,.005),
                1.612-t*rng.uniform(.09,.164),
                -.074-.006*t+rng.uniform(-.014,.011)+.012*np.sin(4.1*t+phase)])
            path[0,0] -= sign*.008
            width = rng.uniform(.00029,.00069)*(1.024-.55*t**1.28)
            loose.lock(path,unit(path-ORIGIN),width,width*.52,attach(path))
    locks.emit(add_prim,index,ORIGIN)
    for uv in loose.uvs:
        uv[:,1] = np.repeat(np.linspace(.006,.994,len(uv)//4),4)
    loose.emit(add_prim,index+6,ORIGIN)


def braid(parts,add_prim,index):
    # A single continuous plait travels from the nape over the left shoulder.
    # Its free length follows the portrait and the front, not the rear panel.
    locks = Locks()
    guide = np.array([[0,1.589,.057],[-.015,1.560,.080],[-.045,1.522,.058],
                      [-.068,1.503,.016],[-.079,1.490,-.034],[-.086,1.462,-.079],
                      [-.093,1.411,-.116],[-.101,1.382,-.123],[-.109,1.344,-.124],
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
        a = (t*3.63+i/3)*2*np.pi
        q = center + side*(.0127*np.sin(a)*width)[:,None] + cross*(.0074*np.sin(2*a)*width)[:,None]
        locks.lock(q,cross,width*.0140,width*.0118,weights(t),sides=8,spine=center)
        # Fine ridges run along each strand, not across every crossing.
        # They stay below the outer 2 mm envelope used for clearance.
        for sign in (-1,1):
            phase = a*2+.55*sign
            ridge = q + (width*.0135*np.cos(phase))[:,None]*side
            ridge += (width*.0115*np.sin(phase))[:,None]*cross
            locks.lock(ridge,cross,width*.0009,width*.00058,weights(t),spine=center)
    for u,r in [(.084,.021),(.88,.013)]:
        t = np.linspace(u-.012,u+.012,6)
        center,side,cross = frame(t)
        rr = r*(.96+.04*np.sin(np.arange(len(t))*np.pi/5))
        locks.lock(center,cross,rr,rr*.84,weights(t),sides=16,tie=True,spine=center)
    for i in range(30):
        t = np.linspace(.875,locks.rng.uniform(.94,1.018),8)
        f = (t-t[0])/(t[-1]-t[0])
        center,side,cross = frame(t)
        a = 2*np.pi*i/30+.59*f
        r = locks.rng.uniform(.005,.021)*(.39+.69*np.sin(2.21*f))
        q = center + side*(r*np.cos(a))[:,None] + cross*(.6*r*np.sin(a))[:,None]
        width = locks.rng.uniform(.0024,.0052)*(1.018-f**1.32)
        locks.lock(q,cross,width,width*.73,weights(t),spine=center)
    locks.emit(add_prim,index)
