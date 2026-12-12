"""R05 upper and lower incisors and canines behind the open, asymmetric grin."""
import numpy as np
from refviews import load_views
from bake import Close
from meshutil import vertex_normals
from PIL import Image
box=np.array([288,544,560,736])
def geometry(parts,add_prim,index,orient_outward, upper=None, lower=None,
             center=417, depth=-.129, edge_y=642, box=box):
    box=np.asarray(box)
    f=load_views()['front']
    c=Close(f)
    # Incisal edge, exposure, and width are different on both sides of the snarl.
    if upper is None: upper=[(360,656,23),(389,658,37),(428,657,39.5),(458,650,22),(481,641,24),(502,633,20)]
    if lower is None: lower=[(358,660,20),(379,659,22),(403,659,24),(427,658,24),(450,655,21),(471,650,20),(490,642,21),(508,638,17)]
    allv,allt=[],[]
    for row,crowns in enumerate((upper,lower)):
        for x,edge,width in crowns:
            h=(37 if row==0 else 31)
            sign=1 if row==0 else -1
            local=[]; tris=[]
            count=14
            for j,(t,rx,rz) in enumerate([(-1,.42,.47),(-.73,.83,.80),(-.34,.99,.98),(.35,1,1),(.80,.94,.92),(.97,.77,.68),(1,.5,.46)]):
                for k in range(count):
                    a=2*np.pi*k/count
                    u=x+width*.5*rx*np.cos(a)+sign*(1-t)*2.1
                    v=edge+sign*(t-1)*h - (u-x)*(.04 if x<center+23 else .26)
                    z=depth+.00000072*(u-center)**2+.0008*row-.0043*rz*np.sin(a)+.000042*(v-edge_y)
                    xy=c.s*(c.R@np.array([u,v]))+c.t
                    local.append([(f.cx-xy[0])/f.scale,(f.base-xy[1])/f.scale,z])
                    if j:
                        i0=(j-1)*count+k
                        i1=(j-1)*count+(k+1)%count
                        tris.extend([[i0,i1,i0+count],[i1,i1+count,i0+count]])
            for k in range(1,count-1):
                tris.extend([[0,k,k+1],[6*count,6*count+k,6*count+k+1]])
            local=np.array(local)
            tris=orient_outward(local,np.array(tris),lambda P:P-local.mean(0))
            allt.append(tris+len(allv))
            allv.extend(local.tolist())
    V=np.asarray(allv)
    T=np.vstack(allt)
    uv,_=c.project(V)
    uv=(uv-box[:2])/(box[2:]-box[:2])
    W=np.tile(parts['eyes']['W'][0],(len(V),1))
    add_prim(V,vertex_normals(V,T),uv,T,W,index)
def texture(add_image,work,box=box):
    # Select just the mouth-sized UV region, not the face sheet.
    Image.open(work+'panel_close.png').crop(list(box)).save(work+'enamel.png')
    return add_image(work+'enamel.png','PNG')
def material(tex):
    return {'name':'teeth_base','pbrMetallicRoughness':{'baseColorTexture':{'index':tex},'metallicFactor':0.,'roughnessFactor':.77},'extensions':{'KHR_materials_specular':{'specularFactor':.17}}}
