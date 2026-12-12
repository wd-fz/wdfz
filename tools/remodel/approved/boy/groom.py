"""R05 layered crown and fringe in three dimensions, following the sculpted shell."""
import numpy as np
import cv2
from scipy.ndimage import gaussian_filter1d, map_coordinates
from scipy.spatial import cKDTree
from refviews import load_views
from bake import Close
from raster import zbuffer
from meshutil import vertex_normals
from PIL import Image

def norm(v):
    return v / (np.linalg.norm(v,axis=-1,keepdims=True)+1e-12)
def geometry(parts,add_prim,index,orient_outward):
    rng=np.random.default_rng(872111)
    V=[]; T=[]; UV=[]
    p=parts['hair']; scalp=p['V']; shtri=p['T']
    f=load_views()['front']; c=Close(f)
    center=np.array([.003,1.608,-.068])
    def tuft(q,out,width,thickness,curl):
        nonlocal V, T, UV
        q=np.array(q)
        n=len(q)
        u=np.linspace(0,1,n)
        vec=norm(np.gradient(q,axis=0))
        side=norm(np.cross(vec,out))
        out=norm(np.cross(side,vec))
        a=u[:,None]*curl
        s=np.cos(a)*side+np.sin(a)*out
        o=np.cos(a)*out-np.sin(a)*side
        xt=rng.uniform(.08,.92)
        yt=rng.uniform(.03,.24)
        base=len(V)
        pts=[]
        for i in range(n):
            w=(.02+(.98-.25*(1-u[i])**3)*(1-u[i]**1.65)**.89)
            for j in range(4):
                th=2*np.pi*j/4
                pts.append(q[i]+(np.cos(th)*width*s[i]+np.sin(th)*thickness*o[i])*w)
                UV.append([xt+.032*np.cos(th)*w,yt+.74*u[i]])
                if i:
                    b=base+4*(i-1)
                    m=b+j; m1=b+(j+1)%4
                    T.extend([[m,m1,m+4],[m+4,m1,m1+4]])
        V.extend(pts)
    # Rear and temples: sample radii on the fitted head, respecting the asymmetric crown.
    surface=np.vstack([scalp,scalp[shtri].mean(1)])
    D=surface-center; r=np.linalg.norm(D,axis=1)
    tree=cKDTree(norm(D))
    def emit(a0,start,end,drift,w,rise,tuft_class=0):
        u=np.linspace(0,1,8)
        a=a0+drift*u+.105*np.sin(1.22*np.pi*u+2.5*a0)
        alpha=start+(end-start)*u
        vec=np.stack([np.sin(alpha)*np.sin(a),np.cos(alpha),-np.sin(alpha)*np.cos(a)],1)
        ds,idx=tree.query(vec,10)
        rad=np.average(r[idx],axis=1,weights=1/(ds+.028))
        rad=gaussian_filter1d(rad,.78)
        rad+=rise*np.sin(np.pi*u*.78)-.016*(1-u)**4
        path=center+vec*rad[:,None]
        path[-1]+=np.array([0,-.004,0])
        tuft(path,vec,w,w*.33,rng.uniform(-.65,.72))
    for i in range(175):
        a=rng.uniform(-np.pi,np.pi)
        h=.62+.26*np.cos(2*a)
        end=1.66-.256*np.cos(a)+rng.uniform(-.115,.115)
        if abs(a)<.86:end-=.115
        if i%3==0:
            end=rng.uniform(.74,1.30)
            start=rng.uniform(.035,.25)
        else:
            start=rng.uniform(.45,.85)
        emit(a,start,end,rng.uniform(-.28,.25),rng.uniform(.00075,.00355),rng.uniform(.0025,.0058))
    # New short locks follow the crown from the part toward the temples.
    for i in range(69):
        a=rng.uniform(-np.pi,np.pi)
        u=np.linspace(0,1,8)
        phi=a+.22*u
        theta=rng.uniform(.035,.21)+u*rng.uniform(.41,.93)
        vec=np.stack([np.sin(theta)*np.sin(phi),np.cos(theta),-np.sin(theta)*np.cos(phi)],1)
        ds,idx=tree.query(vec,12)
        rad=np.average(r[idx],axis=1,weights=1/(ds+.014))
        rad=gaussian_filter1d(rad,.58)+np.interp(u,[0,.26,.51,1],[-.004,.0027,.004,.002])
        loc=center+vec*rad[:,None]
        tuft(loc,vec,rng.uniform(.001,.0037),rng.uniform(.00059,.0014),rng.uniform(-.7,.54))
    # The free ends of the bangs are matched to the gaps over the eyes in the close view.
    depth=np.full((1200,1140),np.inf)
    for item in ('head','hair'):
        p=parts[item]; uv,d=c.project(p['V'])
        z,_,_=zbuffer(uv+[182,350],d,p['T'],depth.shape)
        depth=np.minimum(z,depth)
    depth=cv2.erode(np.clip(depth,-.22,-.075).astype('float32'),np.ones((19,19),np.uint8))
    depth=cv2.GaussianBlur(depth,(33,33),9)
    tips=[(86,396,-65),(109,408,-55),(114,373,-65),(140,310,-56),(178,323,-71),(213,297,-51),(258,316,-24),(279,305,-86),(302,318,-28),(339,333,-63),(371,353,-32),(398,338,-29),(430,302,-11),(459,349,-19),(482,331,21),(498,316,38),(532,304,66),(565,317,51),(604,310,71),(633,296,65),(648,323,58),(671,356,51),(684,381,82),(704,402,56)]
    for j,(x,y,sl) in enumerate(tips):
        for k in range(4):
            u=np.linspace(0,1,9)
            tip=x+rng.normal(0,7.5)
            end=y-8+rng.normal(0,15)
            begin=rng.uniform(-103,35)
            sign=1 if sl>0 else -1
            xx=tip+(sl+rng.normal(0,9))*(1-u)+sign*rng.uniform(12,37)*np.sin(u*np.pi*1.24)
            yy=begin+(end-begin)*u
            xy=np.stack([xx,yy],1)
            proj=c.s*(xy@c.R.T)+c.t
            zz=map_coordinates(depth,[yy+350,xx+182],order=1)
            zz=gaussian_filter1d(zz,.72)
            zz-=rng.uniform(.00045,.004)*np.sin(u*np.pi*.82)
            zz[0]+=.017
            zz[1]+=.006
            zz[-1]=min(zz[-1],zz[-2]+.008)
            q=np.column_stack([(f.cx-proj[:,0])/f.scale,(f.base-proj[:,1])/f.scale,zz])
            # Clamp the roots in a radial frame, including at the silhouettes where the depth ray can miss.
            dirs=norm(q-center)
            ds,idx=tree.query(dirs,7)
            radii=np.average(r[idx],axis=1,weights=1/(ds+.007))
            delta=np.linalg.norm(q-center,axis=1)-radii
            q[:3]=center+dirs[:3]*(radii[:3]+np.array([-.006,.0007,.002]))[:,None]
            for m in [3,4,5]:
                q[m]-=dirs[m]*max(0,delta[m]-.006)
            w=rng.uniform(.0016,.0035) if k==0 else rng.uniform(.00025,.00125)
            tuft(q,norm(q-center),w,.38*w,rng.uniform(-.53,.36))
    # Tiny locks at the temples, based at the edge of the shell.
    for s in [-1.,1.]:
        for j in range(14):
            t=np.linspace(0.,1.,7)
            u=rng.uniform(0,1.)
            y0=1.629-.012*u
            y1=1.560+.017*(1.-u)+rng.uniform(-.004,.005)
            x=(.09-.027*t**1.4+rng.normal(0,.002))*s
            z=(-.108+.024*u)+.009*t+.004*np.sin(4*t)
            path=np.stack((x,y0+(y1-y0)*t,z),1)
            path[0,0]-=.009*s
            tuft(path,norm(path-center),rng.uniform(.00059,.0023),.00059,rng.uniform(-.5,.5))
    V=np.asarray(V);T=np.asarray(T);UV=np.asarray(UV)
    # Preserve the height of the gameplay template with a gradual falloff below the crown.
    V[:,1]+=(1.7236325-V[:,1].max())*np.clip((V[:,1]-1.676)/.042,0,1)
    # Each tuft is a four-sided taper, wind relative to its local curved centreline.
    centers=V.reshape(-1,4,3).mean(1)
    outward=(V-centers[np.arange(len(V))//4])[T].mean(1)
    raw=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]])
    neg=np.sum(raw*outward,axis=1)<0
    T[neg]=T[neg,::-1]
    N=norm(vertex_normals(V,T)*.52+norm(V-center)*.84)
    W=np.tile(parts['eyes']['W'][0],(len(V),1))
    add_prim(V,N,UV,T,W,index)
    print('Groom',len(V),len(T),'height',V[:,1].max())
def texture(add_image,work):
    Image.open(work+'panel_close.png').crop((72,3,696,162)).save(work+'strands.png')
    return add_image(work+'strands.png')
def material(tex):
    return {'name':'R05_Fringe','pbrMetallicRoughness':{'baseColorTexture':{'index':tex},'metallicFactor':0.,'roughnessFactor':.79},'extensions':{'KHR_materials_specular':{'specularFactor':.08}}}
