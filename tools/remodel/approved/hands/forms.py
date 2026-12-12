"""Indexed UV grids. All profile dimensions are in millimetres."""
from collections import defaultdict
import numpy as np

from atlas import Geometry, emit

X,Y,Z = np.eye(3)


def unit(p):
    return p/np.maximum(np.linalg.norm(p,axis=-1,keepdims=True),1e-10)


def frame(axis, first=None):
    axis = unit(np.array(axis,dtype=float))
    if first is None:
        first = X if abs(axis@X)<.88 else Y
    b = unit(np.cross(axis,first))
    return np.cross(b,axis),b,axis


class Shapes:
    def __init__(self, lib):
        self.lib = lib
        self.bits = defaultdict(Geometry)

    def grid(self, mat, points, uv=None, flip=False, smooth=False):
        shape = self.bits[mat]
        pts = np.asarray(points,dtype=float)
        h,w,_ = pts.shape
        if uv is None:
            uv = np.stack(np.meshgrid(np.linspace(0,1,w),np.linspace(0,1,h)),2)
        assert pts.shape[:2]==uv.shape[:2]
        first = len(shape.vertices)
        shape.vertices.extend(pts.reshape(-1,3)*.001)
        shape.uv.extend(uv.reshape(-1,2))
        i = np.arange(first,first+h*w).reshape(h,w)[:-1,:-1].ravel()
        tri = np.vstack([np.c_[i,i+1,i+w+1],np.c_[i,i+w+1,i+w]])
        shape.faces.extend(tri[:,::-1] if flip else tri)
        if smooth:
            alpha = np.clip((-pts.reshape(-1,3)[:,1]-220)/45,0,1)
            shape.weights.extend(np.c_[1-alpha,alpha,alpha*0,alpha*0])
            shape.joints.extend([[1,2,0,0]]*len(alpha))

    def lathe(self, mat, center, axis, profile, steps=32, first=None, repeat=1., relief=None):
        a,b,d = frame(axis,first)
        t,h = np.meshgrid(np.linspace(0,np.pi*2,steps+1),np.asarray(profile)[:,0])
        r = np.broadcast_to(np.asarray(profile)[:,1:2],h.shape)
        if relief is not None:
            r = r+relief(t,h)
        pos = center + d*h[:,:,None] + (a*np.cos(t)[:,:,None]+b*np.sin(t)[:,:,None])*r[:,:,None]
        uv = np.dstack([t/(2*np.pi)*repeat,1-(h-h.min())/max(.01,np.ptp(h))])
        self.grid(mat,pos,uv)

    def disk(self,mat,center,axis,radius,steps=48,first=None,flip=False):
        a,b,_ = frame(axis,first)
        t = np.linspace(0,np.pi*2,steps+1)
        ring = np.c_[np.cos(t),np.sin(t)]
        pos = np.array(center)+radius*(ring@np.stack([a,b]))
        shape = self.bits[mat]
        start = len(shape.vertices)
        shape.vertices.extend(np.vstack([center,pos])*.001)
        shape.uv.extend(np.vstack([[.5,.5],.5+ring*[.5,-.5]]))
        j = np.arange(start+1,start+1+steps)
        f = np.c_[j*0+start,j,j+1]
        shape.faces.extend(f[:,::-1] if flip else f)

    def cylinder(self,mat,base,tip,radius,steps=24,cap=None,first=None):
        d = np.array(tip)-base
        self.lathe(mat,base,d,[(0,radius),(np.linalg.norm(d),radius)],steps,first)
        self.disk(mat,tip,d,radius,steps,first)
        self.disk(mat,base,d,radius,steps,first,True)

    def tube(self,mat,path,radius,steps=10,first=None):
        centers = np.asarray(path,dtype=float)
        directions = unit(np.gradient(centers,axis=0))
        t = np.linspace(0,np.pi*2,steps+1)[:,None]
        points = []
        for c,d in zip(centers,directions):
            first,b,_ = frame(d,first)
            points.append(c+radius*(np.cos(t)*first+np.sin(t)*b))
        self.grid(mat,points)

    def box(self,mat,center,width,height,depth,r=1.,axis=Y,first=None,cap=None,steps=5):
        """Rounded case extruded about its centre. The upper plane gets its own image."""
        a,b,d = frame(axis,first)
        o = np.array(center)
        bevel = min(.42*depth,.55*r,.9)
        def perimeter(inset):
            result = []
            for i,(sx,sy) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]):
                u = np.linspace(i,i+1,steps+1)*np.pi*.5
                result.extend(np.c_[sx*(width/2-r)+(r-inset)*np.cos(u),
                                    sy*(height/2-r)+(r-inset)*np.sin(u)])
            return np.array(result+[result[0]])
        basis = np.stack([a,b])
        ring = perimeter(0)@basis
        lip = perimeter(bevel)
        inner = lip@basis
        ends = [-depth*.5,depth*.5]
        self.grid(mat,[o+inner+d*ends[0],o+ring+d*(ends[0]+bevel),
                       o+ring+d*(ends[1]-bevel),o+inner+d*ends[1]])
        for top in (False,True):
            face = self.bits[cap if top and cap is not None else mat]
            k = len(face.vertices)
            face.vertices.extend((o+d*ends[top]+np.vstack([[0,0,0],inner]))*.001)
            face.uv.extend(np.vstack([[.5,.5],.5+lip/[width,-height]]))
            j = np.arange(k+1,k+len(lip))
            f = np.c_[j*0+k,j,j+1]
            face.faces.extend(f if top else f[:,::-1])

    def attach(self,mirror,scale=1.,joint=1):
        for mat,shape in self.bits.items():
            shape.vertices = np.asarray(shape.vertices)*scale
            if not shape.joints:
                shape.joints = [[joint,0,0,0]]*len(shape.vertices)
                shape.weights = [[1.,0.,0.,0.]]*len(shape.vertices)
            emit(self.lib,shape,mat,mirror)

    def export(self,name):
        lib = self.lib
        g = lib.doc
        g['nodes'][0]['children'].append(len(g['nodes']))
        g['nodes'].append(dict(name=name,mesh=len(g['meshes'])))
        primitives = []
        for mat,shape in self.bits.items():
            p,uv,f = map(np.asarray,(shape.vertices,shape.uv,shape.faces))
            n = np.cross(p[f[:,1]]-p[f[:,0]], p[f[:,2]]-p[f[:,0]])
            ok = np.linalg.norm(n,axis=1)>1e-13
            f,n = f[ok],n[ok]
            normals = np.zeros_like(p)
            for ii in f.T: np.add.at(normals,ii,unit(n))
            # Smooth duplicate vertices across cylindrical UV cuts only.
            # The planar caps of the LCD, card, tin and blister packets meet
            # bevels at the same position. Welding those normals produces a
            # triangular highlight across an otherwise flat face.
            # A grid or a cap has an independent index range. Recover its
            # bounds from crossed index intervals even for flipped triangles.
            changes = np.zeros(len(p)+1,int)
            np.add.at(changes,f.min(1),1)
            np.add.at(changes,f.max(1),-1)
            islands = np.cumsum(np.r_[0,np.cumsum(changes)[:-2]==0])
            _,inverse = np.unique(np.c_[np.round(p,7),islands],axis=0,return_inverse=True)
            merged = np.zeros_like(p)
            np.add.at(merged,inverse,normals)
            norm = unit(merged[inverse])
            assert len(p)<65536 and np.isfinite(norm).all()
            attr = dict(POSITION=lib.array(p,'VEC3',bounds=True),NORMAL=lib.array(norm,'VEC3'),
                        TEXCOORD_0=lib.array(uv,'VEC2'))
            primitives.append(dict(attributes=attr,indices=lib.array(f.ravel(),'SCALAR','H'),material=mat))
        g['meshes'].append(dict(name=name,primitives=primitives))
        print(name,sum(len(v.faces) for v in self.bits.values()),'triangles')
