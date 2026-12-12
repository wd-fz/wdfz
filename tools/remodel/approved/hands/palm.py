"""Fit the hand envelope to V01. Retain calibrated articulation, not the old UVs."""
import hashlib

import cv2
import numpy as np
from scipy.spatial import Delaunay
from scipy.ndimage import distance_transform_edt
from scipy.sparse import coo_matrix

from atlas import HANDS, Template, Geometry, SHEETS, SCALE, rgb

TEMPLATES = {
    'lin':'1c926df21d63b0e96d347f109899ca2f825953ab73f024f38290bbce99a58058',
    'shen':'e19a1d8d93b64879d68431b9786faed1e090a07c2eb1e022924ad56836f7db3b',
    'qiao':'80d20912755dd499ec2e427bc190cac859aa5703452bf9ca3a16c456b1569b88',
    'xu':'9bae8bad79c2095bd7e85d53a7b8a40d48b05445c0c1d33bf5cd58c86dd29104',
}
SIZE = dict(lin=1.,shen=1.0391,qiao=.9665,xu=.9218)
# Registration in millimetres. Wrist boundaries, palm creases, then each
# finger's metacarpal, joints and tip in the right-wrist coordinate frame.
MM = np.array([[-23,0],[23,0],[-31,40],[34,40],[0,42],
               [-23,36],[-43,47],[-61,71],[-69,95],
               [-25,100],[-29,124],[-31,143],[-33,165],
               [0,99],[4,129],[6,154],[8,175],
               [19,94],[28,120],[33,141],[37,163],
               [36,84],[45,102],[50,113],[54,129]],float)
PALMS = {
    'lin':[(176,182),(235,228),(177,145),(264,200),(222,168),
           (192,145),(189,125),(202,87),(219,64),
           (231,98),(252,70),(271,55),(293,41),
           (253,110),(282,83),(303,72),(322,64),
           (273,130),(297,113),(317,103),(334,96),
           (285,159),(304,153),(317,145),(329,136)],
    'shen':[(681,189),(734,233),(682,151),(761,200),(722,167),
            (698,148),(694,124),(706,87),(719,65),
            (735,101),(754,68),(772,52),(793,40),
            (755,111),(785,82),(805,70),(824,63),
            (776,128),(799,111),(818,102),(836,96),
            (788,157),(807,149),(818,143),(828,135)],
    'qiao':[(305,505),(257,540),(308,472),(224,512),(265,486),
            (292,472),(299,444),(306,408),(320,390),
            (257,425),(242,400),(224,381),(203,365),
            (235,438),(216,411),(194,388),(172,373),
            (216,452),(197,430),(178,411),(162,396),
            (205,475),(185,455),(174,445),(162,430)],
    'xu':[(689,527),(738,568),(684,487),(767,537),(724,502),
          (696,480),(697,459),(706,427),(720,403),
          (735,440),(751,407),(767,392),(788,378),
          (753,451),(779,420),(798,406),(816,400),
          (772,466),(793,449),(812,437),(827,431),
          (785,493),(802,487),(815,477),(827,467)],
}
# Backlit fingers in V08 and unobstructed dorsal planes at the wheel (V07),
# releasing the tin (V04) and pressing the keys (V05).
DORSAL = [(647,558),(588,519),(673,531),(606,480),(638,507),
          (660,535),(675,544),(701,529),(724,522),
          (671,477),(696,467),(718,453),(739,438),
          (656,468),(682,441),(701,426),(718,414),
          (631,467),(654,441),(675,424),(692,415),
          (614,476),(627,455),(639,437),(654,423)]
PATCHES = [
    (7, [(378,243),(404,229),(361,217),(392,204),(376,210),
         (355,215),(351,199),(342,182),(336,166)]),
    (4, [(260,224),(295,199),(223,198),(279,176),(250,177),
         (221,200),(205,183),(175,173),(159,166)]),
    (5, [(552,622),(605,581),(516,584),(589,549),(552,557),
         (507,576),(497,560),(496,550),(498,541),
         (522,527),(503,504),(485,484),(469,464)]),
]
WIDTH, HEIGHT = 384, 768


def warp(sheet, refs, xy, shade):
    """Piecewise projective registration with skin-only visibility and mip gutter."""
    count = len(refs)
    mesh = Delaunay(MM[:count])
    face = mesh.find_simplex(xy)
    active = face>=0
    uv = np.zeros((*face.shape,2),np.float32)
    index = face[active]
    affine = mesh.transform[index]
    w = np.einsum('ijk,ik->ij',affine[:,:2],xy[active]-affine[:,2])
    uv[active] = np.einsum('ij,ijk->ik',np.c_[w,1-w.sum(1)],np.array(refs)[mesh.simplices[index]])*SCALE
    image = cv2.remap(SHEETS[sheet], uv, None, cv2.INTER_CUBIC).astype(np.float32)
    r,g,b = image.transpose(2,0,1)
    valid = active & (r>b+8) & (r>g+3) & (g>b-6) & (r>60) & (b>32) & (r<245)
    valid = cv2.erode(valid.astype('uint8'),np.ones((4,4),np.uint8)).astype(bool)
    nearest = distance_transform_edt(~valid,return_distances=False,return_indices=True)
    fill = image[tuple(nearest)]
    # Equalise broad illumination but keep pigment, nail beds, palm creases and tendons.
    low = cv2.GaussianBlur(fill,(0,0),14)
    base = np.median(fill[valid],axis=0)
    # Erase the colour of the background at the thumb web and between fingers.
    residual = fill-low
    valid_detail = cv2.GaussianBlur(valid.astype(np.float32),(0,0),4)[:,:,None]
    result = shade + 1.04*residual*valid_detail + .46*(low-base)
    edge = cv2.distanceTransform(valid.astype('uint8'),cv2.DIST_L2,3)
    return np.clip(result,shade-49,shade+48),np.clip(edge/14,0,1)[:,:,None]


def complexion(role):
    """Measure each student's palm including the sides of the thumb in V01."""
    img = SHEETS[1].astype(np.int16)
    r,g,b = img.transpose(2,0,1)
    hull = cv2.convexHull(np.rint(np.asarray(PALMS[role])*SCALE).astype(np.int32))
    area = cv2.fillConvexPoly(np.zeros(r.shape,np.uint8),hull,1)
    valid = (area>0)&(r>b+12)&(r>g+5)&(g>b-5)&(b>32)
    assert valid.sum()>15000
    base = np.median(img[valid],axis=0).astype(np.float32)
    # V01 is backlit and warmer than the neutral palm. Drop the warm spill
    # once here so that the lamp can tint skin, forearm and nails together.
    return base*np.array([.952,.964,.979],np.float32)


def chart_blend(skin):
    """Fade to a common pigment and normal across actual split UV edges."""
    _,idx,counts = np.unique(skin.vertices,axis=0,return_inverse=True,return_counts=True)
    seam = counts[idx]>1
    layer = np.ones((HEIGHT,WIDTH),np.uint8)
    uv = np.rint((skin.uv*[2,1]%1)*[WIDTH,HEIGHT]).astype(np.int32)
    edges = skin.faces[:,[[0,1],[1,2],[2,0]]].reshape(-1,2)
    edges = edges[seam[edges].all(1)]
    cv2.polylines(layer,uv[edges],False,0,3)
    distance = cv2.distanceTransform(layer,cv2.DIST_L2,5)
    a = np.clip(distance/7.,0,1)
    return (a*a*(3-2*a))[:,:,None]


def project_skin(role,shade,blend):
    y,x = np.mgrid[:HEIGHT,:WIDTH].astype(np.float32)+.5
    x,y = x/WIDTH*160-82,194-y/HEIGHT*424
    xy = np.dstack([x,y])
    front, _ = warp(1,PALMS[role],xy,shade)
    back, _ = warp(8,DORSAL,xy,shade)
    for number,points in PATCHES:
        layer,mask = warp(number,points,xy,shade)
        back += (layer-back)*mask*(.62 if number==7 else .43)
    # Qiao's forearm is fully exposed in V01, including the clear skin below the strap.
    u = np.clip(x,-23,23)
    t = (y/100+1)*np.pi
    wrist = np.dstack([337-.91*u+17*np.sin(t),607+.59*u+21*np.sin(t)])*SCALE
    raw = cv2.remap(SHEETS[1],wrist.astype(np.float32), None,cv2.INTER_CUBIC).astype(float)
    skin = (raw[:,:,0]>120)&(raw[:,:,0]>raw[:,:,2]+30)
    raw[~skin] = np.median(raw[skin],axis=0)
    arm = shade+(raw-np.median(raw[skin],axis=0))*.54
    mix = np.clip((y+13)/20,0,1)[:,:,None]
    # Keep pigment variations in the two charts. Average them in the narrow
    # mip gutter so an oblique thumb never reveals a jagged colour boundary.
    neutral = .5*(back+front)
    noise = np.random.default_rng(17).normal(0,1.55,(*y.shape,1))
    result = [rgb(noise+(neutral+(m-neutral)*blend)*mix+arm*(1-mix)) for m in (back,front)]
    return np.hstack(result)


def refine(points, weights, faces):
    """Split each triangle and smooth in the continuous, pre-UV domain."""
    n = len(points)
    edges = faces[:,[[0,1],[1,2],[2,0]]].reshape(-1,2)
    edges, inverse = np.unique(np.sort(edges,axis=1),axis=0,return_inverse=True)
    i,j,k = faces.T
    a,b,c = (n+inverse.reshape(-1,3)).T
    sub = np.vstack([np.c_[i,a,c],np.c_[j,b,a],np.c_[k,c,b],np.c_[a,b,c]])
    values = np.hstack([points,weights])
    values = np.vstack([values,values[edges].mean(1)])
    adj = coo_matrix((np.ones(sub.size),(sub.ravel(),np.roll(sub,1,1).ravel())),shape=(len(values),)*2)
    adj = (adj+adj.T).tocsr()
    mean = (adj@values)/np.maximum(1,np.asarray(adj.sum(1)))
    weight = np.where(np.arange(len(values))<n,.32,.62)[:,None]
    values += weight*(mean-values)
    return values[:,:3],values[:,3:],sub


def finger_radii(role):
    """Sample both edges at the middle phalanges. Moderate perspective foreshortening."""
    raw = SHEETS[1].astype('int16')
    r,g,b = raw.transpose(2,0,1)
    visible = (r>b+12)&(r>g+5)&(g>b-5)
    pts = np.asarray(PALMS[role],float)
    scale = np.linalg.norm(pts[16]-pts[:2].mean(0))/179
    radii = []
    for a,b in pts[5:].reshape(5,4,2)[:,1:3]:
        v = b-a
        direction = np.array([-v[1],v[0]])/np.linalg.norm(v)
        pairs = []
        for f in (.15,.35,.55,.75):
            samples = (a+f*v + np.arange(-22,23)[:,None]*direction)*SCALE
            match = visible[tuple(np.rint(samples).astype(int).T[::-1])]
            sides = [np.argmax(np.r_[~side,True]) for side in (match[22:],match[22::-1])]
            pairs.append((sum(sides)-1)/scale/2)
        radii.append(np.median(pairs))
    return np.clip(np.array(radii)/[11.8,10.5,10.9,10.1,9.15],.92,1.12)


def anatomy(role):
    path = HANDS/'articulated'/f'{role}_R.glb'
    if hashlib.sha256(path.read_bytes()).hexdigest()!=TEMPLATES[role]:
        raise ValueError('Unexpected hand template '+role)
    src = Template(path)
    prim = src.doc['meshes'][0]['primitives'][0]
    def attr(name): return src.arr(prim['attributes'][name])
    s = SIZE[role]
    points,ix,inv = np.unique(np.round(attr('POSITION').astype(float)*1000/s,4),axis=0,return_index=True,return_inverse=True)
    weights = np.zeros((len(ix),18))
    np.add.at(weights,(np.arange(len(ix))[:,None],attr('JOINTS_0')[ix]),attr('WEIGHTS_0')[ix])
    faces = inv[src.arr(prim['indices']).reshape(-1,3)]
    faces = faces[points[faces,1].min(1)>-20.]
    # Fit the wrist and forearm as continuous annuli. Keep the original wrist edge
    # indices, otherwise elbow flexion opens the seam immediately behind the palm.
    ed = faces[:,[[0,1],[1,2],[2,0]]].reshape(-1,2)
    _,idx,counts = np.unique(np.sort(ed,axis=1),axis=0,return_index=True,return_counts=True)
    boundary = ed[idx[counts==1]]
    ring = np.unique(boundary)
    assert len(ring)==len(boundary) and points[ring,1].max()<0
    angle = np.arctan2(points[ring,2]/18.,points[ring,0]/23.)
    levels = [(25,25,19),(36,26,20),(53,28,21),(75,30,23)]
    if role=='qiao': levels += [(100,33,26),(132,36,29),(164,38,30),(182,38,30),(191,34,26),(207,32,24)]
    for depth,rx,rz in levels:
        link = dict(zip(ring,np.arange(len(points),len(points)+len(ring))))
        a,b = boundary.T
        u,v = np.vectorize(link.get)(boundary).T
        faces = np.vstack([faces,np.c_[b,a,u],np.c_[b,u,v]])
        row = np.c_[rx*np.cos(angle),-np.ones(len(ring))*depth,rz*np.sin(angle)]
        points = np.vstack([points,row])
        weights = np.vstack([weights,np.eye(18)[np.ones(len(ring),int)]])
        boundary,ring = np.c_[u,v],np.array(list(link.values()))
    ix,faces = np.unique(faces,return_inverse=True)
    p,w,f = refine(points[ix],weights[ix],faces.reshape(-1,3))
    factors = finger_radii(role)
    for finger,scale in enumerate(factors):
        line = MM[5+finger*4:9+finger*4]
        x = np.interp(p[:,1],line[:,1],line[:,0])
        amount = w[:,3+3*finger:6+3*finger].sum(1)
        p[:,0] += (p[:,0]-x)*(scale-1)*amount*.64
    # Add the paired thenar and hypothenar pads and raised dorsal extensor tendons.
    x,y,z = p.T
    soft = np.clip((y+15)/32,0,1)*np.clip((100-y)/35,0,1)
    dorsal = np.clip((z+6)/13,0,1)
    tendon = sum(np.exp(-((x-(n*y/95)) / 3.3)**2) for n in (-23,0,18,33))
    pads = np.exp(-((x+21)/16)**2-((y-43)/28)**2)+.58*np.exp(-((x-24)/13)**2-((y-38)/23)**2)
    p[:,2] += soft*(1.16*tendon*dorsal-1.88*pads*(1-dorsal))
    # Round the dorsal knuckle heads where the tendons meet the proximal
    # phalanges. The contact side of the palm retains the wheel and tool pads.
    mound = np.zeros(len(p))
    for cx,cy in MM[9::4]:
        mound += np.exp(-((x-cx)/8.3)**2-((y-cy+4.)/10.8)**2)
    p[:,2] += 1.82*mound*np.clip((z+9)/9,0,1)
    # Sculpt in each finger's own longitudinal frame. The V05 pinch
    # sits on the volar pads, so only raise / hollow the dorsal surface.
    relief = dict(lin=.94,shen=1.10,qiao=.85,xu=.76)[role]
    for finger in range(1,5):
        joints = MM[5+4*finger:9+4*finger]
        active = w[:,3+3*finger:6+3*finger].sum(axis=1)
        for i,width in ((1,6.3),(2,5.1)):
            direction = joints[i+1]-joints[i-1]
            u,v = direction/np.linalg.norm(direction)
            dx,dy = x-joints[i,0],y-joints[i,1]
            lateral = dx*v-dy*u
            along = dx*u+dy*v + .045*lateral**2
            ridge = np.exp(-(lateral/width)**2)
            crown = .85*np.exp(-(along/5.1)**2)
            fold = .52*np.exp(-((along-1.8)/1.2)**2)+.36*np.exp(-((along+1.2)/1.1)**2)
            p[:,2] += (crown-fold)*active*ridge*relief*np.clip((z+3)/7,0,1)
    # Cross-palm hollow at the thumb saddle and the two carpal prominences.
    saddle = np.exp(-((x+16.)/8.)**2-((y-69.+.19*x)/18.)**2)
    p[:,2] -= relief*saddle*soft*dorsal
    p[:,2] += relief*np.exp(-((x-18)/6)**2-((y+2)/10)**2)*np.clip(z/8,0,1)
    # Converging extensor and flexor tendons continue below the base of the palm.
    raised = np.exp(-((x+.12*y+5)/3.4)**2)+.62*np.exp(-((x-.10*y-8)/3.9)**2)
    p[:,2] += .84*np.exp(-((y+13)/33)**2)*raised*np.tanh(z/8)
    wrist = np.exp(-((y+7)/23)**2)
    p[:,0] *= 1+.052*wrist
    p[:,2] *= 1+.042*wrist
    joints = np.argsort(-w,axis=1)[:,:4]
    weights = np.take_along_axis(w,joints,axis=1)
    weights /= weights.sum(1)[:,None]
    # Split the two projection charts after refinement, keep common normals at seams.
    normal = np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]])
    ids,faces = np.unique(f+(normal[:,2:3]<0)*len(p),return_inverse=True)
    geo = Geometry()
    ids0 = ids%len(p)
    geo.vertices = p[ids0]*s*.001
    geo.uv = np.c_[((p[ids0,0]+82)/160+(ids>=len(p)))*.5,(194-p[ids0,1])/424]
    geo.joints,geo.weights = joints[ids0],weights[ids0]
    geo.faces = faces.reshape(-1,3)
    print(role,len(geo.faces),'skin triangles, measured phalanx ratios',np.round(factors,3))
    return geo
