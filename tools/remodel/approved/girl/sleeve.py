"""One ragged tear on the exposed forearm. Trace its outline in the profile."""
import numpy as np
from PIL import Image
from meshutil import vertex_normals
from raster import zbuffer

BOX = (352,328,408,382)

def geometry(parts,add_prim,material):
    # Each vertex follows its hit triangle's interpolated joint weights. Project
    # along the bisector so the rolled edge is visible both in front and in profile.
    jacket = parts['jacket']
    v,t = jacket['V'],jacket['T']
    centre = np.array([-.228,1.088,-.055])
    normal = np.array([-.84,0.,-.5425864])
    side = np.cross(normal,[0.,-1.,0.])
    scale = 5000.
    def coords(q):
        return 280+scale*np.column_stack([(q-centre)@side,centre[1]-q[:,1]])
    z,hit,bary = zbuffer(coords(v),-(v-centre)@normal,t,(560,560))

    outline = np.array([(370,338),(374,338),(378,337),(380,339),(383,338),(387,339),
                        (391,337),(392,340),(397,341),(396,345),(400,347),(397,351),
                        (394,353),(392,355),(390,359),(385,361),(380,362),(377,365),
                        (374,364),(371,369),(368,368),(365,372),(359,371),(362,366),
                        (366,362),(362,361),(368,357),(370,355),(369,350),(370,348),
                        (368,345),(372,342),(369,341)],float)
    centre_px = np.array([381.,353.])
    rng = np.random.default_rng(7415)
    raised = rng.uniform(.0017,.0063,len(outline))
    rings, lifts = [], []
    for size,lift in [(0.,.00085),(.27,.001),(.52,.001),(.73,.0011),(.81,raised),(.93,raised+.0009),(1.,.0009)]:
        rings.append(centre_px+(outline-centre_px)*size)
        lifts.append(np.broadcast_to(lift,(len(outline),)))
    xy = np.vstack(rings)
    lift = np.hstack(lifts)
    ii,jj = np.clip(np.floor((xy-centre_px)*scale*.00176+280).astype(int),0,559).T
    if (hit[jj,ii]<0).any():
        raise ValueError('Sleeve patch projects outside the cuff')
    tri = t[hit[jj,ii]]
    barycentric = bary[jj,ii,:,None]
    p = (v[tri]*barycentric).sum(1)+normal*lift[:,None]
    w = (jacket['W'][tri]*barycentric).sum(1)
    k = np.arange(len(p)).reshape(-1,len(outline))[:-1]
    a = np.roll(k,-1,axis=1)
    n = len(outline)
    f = np.vstack([np.stack([k,a,k+n],-1)[1:].reshape(-1,3),
                   np.stack([k+n,a,a+n],-1).reshape(-1,3)])
    # Share the centre of the fan. Preserve a single continuous edge around the sleeve.
    f[f<n] = 0
    faces = p[f]
    flip = np.cross(faces[:,1]-faces[:,0],faces[:,2]-faces[:,0])@normal<0
    f[flip] = f[flip,::-1]
    keep,f = np.unique(f,return_inverse=True)
    f = f.reshape(-1,3)
    uv = (xy-BOX[:2])/(np.array(BOX[2:])-BOX[:2])
    add_prim(p[keep],vertex_normals(p[keep],f),uv[keep],f,w[keep],material)

def image(add_image,work):
    Image.open(work+'panel_side.png').crop(BOX).save(work+'fray.png')
    return add_image(work+'fray.png','PNG')

def material(tex):
    return {'name':'R05_FrayedSleeve','pbrMetallicRoughness':{'baseColorTexture':{'index':tex},
            'metallicFactor':0.,'roughnessFactor':.94},'doubleSided':True}
