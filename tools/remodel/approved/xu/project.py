"""Unwrap with xatlas. Project the R04 views in blocks, with per-fabric visibility masks."""
from functools import lru_cache
import pickle

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage as nd

import paths
from bake import Close, unwrap, uv_raster, push_pull_fill
from meshutil import vertex_normals
from model import views, ease, g, f, s
from template_tex import skin_primitive, hand_corner_uvs, sample

close = Close(f)
hand, hand_image = skin_primitive(g)
hand_uv = hand_corner_uvs(np.load('step1_face.npz'), hand)


def read(img, uv):
    xy = (uv-.5).astype(np.float32).reshape(-1,256,2) if len(uv)%256 == 0 else None
    if xy is None:
        xy = np.pad(uv-.5, ((0,256-len(uv)%256),(0,0)), mode='edge').astype(np.float32).reshape(-1,256,2)
    return cv2.remap(img,xy,None,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE).reshape(-1,3)[:len(uv)]


def polygon(shape, points, offset):
    m = np.zeros(shape,np.uint8)
    cv2.fillPoly(m,[np.asarray(points,np.int32)-np.array([offset,0],np.int32)],1)
    return m.astype(bool)


@lru_cache(maxsize=20)
def swatch(kind,view):
    """Never project the white sleeves onto the vest, nor fingers/headphones into the fabric."""
    v = close if view=='close' else views[view]
    h,w = v.image.shape[:2]
    y,x = np.mgrid[:h,:w]
    x += paths.PANELS[view][0]
    r,g,b = np.moveaxis(v.image*255,2,0)
    plate = nd.binary_erosion(v.mask,iterations=2) if view!='close' else np.ones((h,w),bool)
    if kind=='hair':
        if view=='close':
            plate = polygon((h,w),[(87,322),(101,224),(124,165),(165,107),(209,80),(257,64),
                (291,62),(323,71),(369,99),(398,145),(429,211),(450,321),(434,397),(369,444),
                (366,414),(391,361),(413,341),(426,281),(422,262),(412,260),(398,278),
                (377,234),(343,186),(320,162),(296,148),(265,153),(235,176),(222,214),
                (206,242),(194,282),(159,323),(138,351),(117,270),(113,310),(146,367),
                (170,370),(196,440),(148,443),(114,412)],0)
        else:
            plate &= y<160
            if view=='front':
                plate &= (y<61) | (x<np.interp(y,[61,80,98,115,145,160],[188,173,163,148,151,162])) | (x>np.interp(y,[61,80,98,115,145,160],[200,216,229,242,233,231]))
            if view=='side':
                plate &= (y<68)|(x>np.interp(y,[68,80,90,100,105,112,124,135,150],[475,483,495,505,508,533,535,531,526]))
        plate &= (g<85)&(r<94)&(b<91) if view=='close' else (g<62)&(r<69)&(b<67)
    elif kind=='vest':
        if view=='close':
            plate &= (y>=523)&(y<1024)&(x>1068)&(r>g*1.05)&(g<115)
            plate |= (y>563)&(x>1249)&(x<1342)&(r>87)&(g>66)
        else:
            plate &= (y>178)&(y<(430 if view=='back' else 422))&(r>g*1.07)&(g<115)
            if view=='front':
                plate |= (y>192)&(y<245)&(x>184)&(x<206)&(g>95)
            if view=='side':
                plate &= (y>190)
    elif kind=='sleeve':
        plate &= (y>201)&(y<490)&(g>79)&(r<1.29*g)
    elif kind=='skirt':
        plate &= (y>(433 if view=='back' else 422))&(y<646)&(g<65)&(r<=1.14*b)
    elif kind=='knit':
        plate &= (y>661)&(y<897)&(g<55)
    elif kind=='shoes':
        plate &= (y>901)&(r>1.035*g)
    elif kind=='head':
        if view=='side':
            plate &= (y<181)&(y>76)&(r>65)&(g>36)&(x<540)
        elif view=='close':
            plate &= (y>131)&(y<586)&(r>63)&(g>35)&(x>1165)&(x<1425)
    else:
        raise ValueError(kind)
    if not plate.any():
        raise ValueError((kind,view))
    if kind in ('vest','skirt','sleeve','shoes'):
        plate = nd.binary_opening(plate)
    iy,ix = nd.distance_transform_edt(~plate,return_distances=False,return_indices=True)
    return v.image[iy,ix]


def project(kind,p,n,tri,bary):
    x,y,z = p.T
    front=f.project(p)[0]
    back=views['back'].project(p)[0]
    side=s.project(p)[0]
    if kind.startswith('hand'):
        uv = (hand_uv[kind][tri]*bary[:,:,None]).sum(1)
        color = sample(hand_image,uv)
        return .85*(color-[.506,.443,.421])+[.522,.392,.339]
    if kind=='eyes':
        return 1.085*read(close.image,close.project(p)[0])
    if kind=='head':
        xy = close.project(p)[0]
        face = read(swatch('head','close'),xy)
        lat = read(swatch('head','side'),side)
        # Controlled falloff across the cheekbones. The profile loses the eye region first.
        l = ease((.076-np.abs(x))/.018)*ease((-.043-z)/.04)
        l = np.maximum(l,ease((-.073-z)/.025)*ease((.069-np.abs(x))/.014))
        l *= ease((1.657-y)/.017)
        skin = face*l[:,None]+lat*(1-l[:,None])
        neck = ease((1.479-y)/.035)
        under = read(close.image,np.column_stack((286+x*1000,504+(1.47-y)*1000)))
        return skin*(1-neck[:,None])+under*neck[:,None]
    if kind=='collar':
        ivory = read(views['front'].image, np.column_stack((100+8*np.sin(30*x+32*z),267+24*np.sin(y*23))))*1.085
        return ivory * (.88+.12*ease((y-1.389)/.028))[:,None]
    if kind.startswith('sleeve'):
        kind = 'sleeve'
    if kind=='vest':
        # The opposite sleeve occludes the middle of the side panel. Continue the knit
        # from its visible ribbed edge instead of projecting the white stripe across it.
        side[:,0] = np.where(side[:,0]<165, np.minimum(side[:,0],125), np.maximum(side[:,0],205))
        back[:,0] = np.clip(back[:,0],126,238)
        front[:,0] = np.clip(front[:,0],124,254)
    if kind=='skirt':
        side[:,0] = np.where(side[:,0]<163,np.minimum(side[:,0],108),np.maximum(side[:,0],198))
        front[:,0] = np.clip(front[:,0],110,267)
        back[:,0] = np.clip(back[:,0],111,251)
    a = read(swatch(kind,'front'),front)
    b = read(swatch(kind,'back'),back)
    c = read(swatch(kind,'side'),side)
    nx,ny,nz = n.T
    if kind=='skirt':
        # The hem returns underneath the skirt. Weight by radial orientation instead of the
        # discontinuous normals of the pleat troughs, keeping adjacent stripes continuous.
        nx,nz = x/.196,(z+.012)/.156
    if kind=='hair':
        xy = np.empty_like(front)
        # Register the crown and temples independently of the slight facial roll.
        # Retain the close-up flow of the forelocks where the silhouette turns sideways.
        xy[:,0] = 275 - 1740*x
        xy[:,1] = 57 + (1.7006721-y)*1760
        d = read(swatch('hair','close'),xy)
        k = ease((.046-z)/.045)*ease((.107-np.abs(x))/.014)
        a = d*k[:,None]+a*(1-k[:,None])
        nx,nz = x/.102,(z-.022)/.082
    if kind=='vest':
        xy = close.project(p)[0]
        d = read(swatch('vest','close'),xy)
        k = ease((316-front[:,1])/47)*ease((.148-np.abs(x))/.042)
        a = d*k[:,None]+a*(1-k[:,None])
        # Continue the knit behind each cup. Allow the white placket into the vee.
        uv = np.column_stack((180+x*150,710+y*34))
        panel = read(close.image, uv)
        vee = ease((241-front[:,1]-np.abs(front[:,0]-192)*1.2)/4)
        fill = read(close.image,np.column_stack((285+18*np.sin(x*94),660+14*np.cos(z*157))))
        patch = (ease((223-front[:,1])/22)*ease((.093-np.abs(x))/.023))[:,None]
        a = a*(1-patch) + (fill*vee[:,None]+panel*(1-vee[:,None]))*patch
        # Use the high-resolution shirt placket and fasteners along the narrow centre.
        central = ease((.022-np.abs(x+.004))/.008)*ease((245-front[:,1])/7)
        pat = np.column_stack((286-1260*(x+.003),np.clip(xy[:,1],592,727)))
        a = a*(1-central[:,None])+read(close.image,pat)*central[:,None]
    wa = np.maximum(-nz,0)**3
    wb = np.maximum(nz,0)**3
    wc = np.abs(nx)**3
    # A stable fallback for the flat sole and crown.
    wc += .002
    col = (wa[:,None]*a+wb[:,None]*b+wc[:,None]*c)/(wa+wb+wc)[:,None]
    if kind in ('vest','skirt'):
        fold = read(views['back'].image,np.column_stack((182+42*np.sin(z*11),np.clip(front[:,1],208,419))))
        k = ease((np.abs(x)-.093)/.035)*ease((front[:,1]-195)/25)
        if kind=='vest':
            col = col*(1-k[:,None])+fold*k[:,None]
        else:
            k = ease((.071-np.abs(z))/.03)*ease((570-front[:,1])/30)
            uv = np.column_stack((191+z*350, np.clip(front[:,1],434,643)))
            col = col*(1-k[:,None])+read(views['front'].image,uv)*k[:,None]
    return col


def bake(size=2048):
    with open('mesh.pkl','rb') as fp:
        parts,positions = pickle.load(fp)
    for name,members in [('skin',['head','eyes','hair','handL','handR']),
                         ('cloth',['vest','collar','sleeveL','sleeveR','shoes','knit','skirt'])]:
        scales = dict(head=1.9,eyes=1.5,hair=1.4,knit=.78)
        charts = unwrap([(parts[k]['V'],parts[k]['T'],scales.get(k,1)) for k in members],size=size)
        img = np.zeros((size,size,3),np.float32)
        occupied = np.zeros((size,size),bool)
        for k,(vm,tt,uv) in zip(members,charts):
            a=parts[k]
            a.update(vmap=vm.astype(int),Tuv=tt.astype(int),uv=uv,atlas=name)
            v,t = a['V'],a['T']
            n = vertex_normals(v,t)
            tid,b = uv_raster(uv,tt,size)
            iy,ix = np.where(tid>=0)
            print(k,len(iy),flush=True)
            occupied[iy,ix]=True
            for i in range(0,len(iy),65536):
                rows,cols = iy[i:i+65536],ix[i:i+65536]
                tri,bary = tid[rows,cols],b[rows,cols]
                ids = vm[tt[tri]]
                pos = (v[ids]*bary[:,:,None]).sum(1)
                normal = (n[ids]*bary[:,:,None]).sum(1)
                col = project(k,pos,normal,tri,bary)
                img[rows,cols] = col
            del tid,b
        swatch.cache_clear()
        img = push_pull_fill(img,occupied)
        Image.fromarray((np.clip(img,0,1)*255).astype('uint8')).save('tex_'+name+'.png')
    with open('paint.pkl','wb') as fp:
        pickle.dump((parts,positions),fp)
