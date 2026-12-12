"""Skinned jacket zip, pull and piping. The seam samples the jacket surface and blends its bone weights."""
import numpy as np
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d
from raster import zbuffer
from meshutil import vertex_normals

def unit(x):
    return x/(np.linalg.norm(x,axis=-1,keepdims=True)+1e-12)

def geometry(parts,add_prim,index, yy_start=.892, yy_end=1.399, zip_x=-.0033):
    jk=parts['jacket']
    col=parts['collar']
    tree=cKDTree(jk['V'])
    def weight(P):
        dd,ii=tree.query(P,4)
        a=1/np.maximum(dd,.001)**2
        return (jk['W'][ii]*(a/a.sum(1,keepdims=True))[:,:,None]).sum(1)
    verts=[];tris=[];weights=[];tints=[]
    def cord(pts,radius,ref,tone,W=None,N=6):
        tangent=unit(np.gradient(pts,axis=0)); side=unit(np.cross(ref,tangent)); other=np.cross(tangent,side)
        theta=np.arange(N)*2*np.pi/N
        circ=side[:,None,:]*np.cos(theta)[None,:,None]+other[:,None,:]*np.sin(theta)[None,:,None]
        V=pts[:,None,:]+np.asarray(radius).reshape(-1,1,1)*circ
        off=len(verts)
        for i in range(1,len(pts)):
            for k in range(N):
                u=off+(i-1)*N+k; v=off+(i-1)*N+(k+1)%N
                tris.extend([[u,v,v+N],[u,v+N,u+N]])
        if W is None:W=weight(pts)
        weights.extend(W.repeat(N,0));verts.extend(V.reshape(-1,3))
        tints.extend([tone]*V.reshape(-1,3).shape[0])
    def flush(offset,metal):
        V=np.asarray(verts);T=np.asarray(tris);W=np.asarray(weights);A=np.asarray(tints)
        uv=np.stack([A,np.full(len(A),.5)],axis=1)
        add_prim(V,vertex_normals(V,T),uv,T,W,index+offset)
        weights.clear();verts.clear();tris.clear();tints.clear()
    # The collar pattern goes from stand to fold to hem. Sew the piping immediately at its edge.
    ids=504+np.arange(1008).reshape((14,72))
    edgeid=ids[-1]
    hem=col['V'][edgeid]
    direction=unit(hem-col['V'][ids[-2]])
    cord(hem+direction*.00055,.00165,np.array([0,1.,0]),.795,col['W'][edgeid])
    seam=.40*col['V'][ids[-2]]+.60*hem
    seam[:,1]+=.00095
    cord(seam,.00057,np.array([0,1.,0]),.26,col['W'][edgeid])
    # Track the zip from the actual rasterized cloth, including folds. Work in a 40 mm-wide centre strip.
    V=jk['V'];T=jk['T'];ppm=3200
    z,tid,b=zbuffer(np.column_stack((72-V[:,0]*ppm,(1.45-V[:,1])*ppm)),V[:,2],T,(2070,144))
    yy=np.linspace(yy_start, yy_end,149)
    xx=zip_x-.0019*np.sin((yy-.89)*5.1)
    xi=(72-xx*ppm).astype(int)
    yi=((1.45-yy)*ppm).astype(int)
    use=tid[yi,xi]>=0
    xi=xi[use];yi=yi[use]
    teeth=np.column_stack((xx[use],yy[use],z[yi,xi]-.0025))
    W=np.sum(jk['W'][T[tid[yi,xi]]]*b[yi,xi,:,None],1)
    for s in [-1,1]:
        cord(teeth+[s*.005,0,.0005],.0023,[0.,0.,1.],.23,W)
    flush(0,False)
    # Alternating catches on both sides, slim pull at the base of the vee.
    for s in [-1.,1.]:
        offset=s*.001
        wave=(np.arange(len(teeth))%2==int(s>0)).astype(float)
        chain=teeth.copy()
        chain[:,0]+=s*(.0013+.00075*wave)
        chain[:,2]-=.00035
        cord(chain,.00132+.00043*wave,[0,0,1.],.64,W,5)
    q=teeth[-1]
    end=hem[[0,-1]].mean(0)
    for a in [0,-1]:
        m=hem[a]
        path=np.linspace(q,m,6)
        path[:,2]-=.002*np.sin(np.linspace(0,np.pi,6))
        if np.linalg.norm(m-q)>.001:
            cord(path,.00115,[0,0,1.],.64)
    for v,t,r in [([0,-.004,-.002],.006,.0026),([0,-.017,-.008],.0036,.00155)]:
        a=np.linspace(0,np.pi*2,19)
        curve=q+v+np.column_stack([np.cos(a)*t,np.sin(a)*(.007 if t>.005 else .011),.0019*np.sin(a)])
        cord(curve,r,[0,0,1.],.82,np.tile(W[-1],(len(curve),1)))
    flush(1,True)
def images(add_image,work):
    from PIL import Image
    x=np.linspace(0,1,256)
    tex=np.stack([x*.64,x*.65,x*.66],axis=1)*255
    Image.fromarray(np.tile(tex.astype('uint8')[None,:,:],(4,1,1))).save(work+'hardware.png')
    return add_image(work+'hardware.png','PNG')
def materials(t):
    return [{'name':name,'pbrMetallicRoughness':{'baseColorTexture':{'index':t},'roughnessFactor':r,'metallicFactor':m}}
     for name,r,m in [('R05_Piping',.87,.0),('R05_Slider',.52,.44)]]
