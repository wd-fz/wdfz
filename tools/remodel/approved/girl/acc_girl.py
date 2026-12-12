"""R05 girl. Isolate the braid and torn sleeve before the symmetric projection."""
import cv2
import numpy as np
import paths

SKIN_ATLAS_ROUGHNESS = {'polo':.93, 'hair':.97}

def mask(view):
    name = 'side' if view.name == 'right' else view.name
    if name == 'side':
        return cv2.imread(f'{paths.WORK}/braid_{name}.png',0) > 127

def clean(name, img):
    # The back and profile agree on a centred braid at the nape, the front
    # drapes it across one shoulder. Sample the unobstructed opposite panel
    # half to recover jacket fabric behind it. Never smear hair into the collar.
    if name in ('front','back'):
        m = cv2.imread(f'{paths.WORK}/braid_{name}.png',0).astype(np.float32)/255
        y,x = np.mgrid[:img.shape[0], :img.shape[1]]
        if name == 'front':
            src = np.clip(769-x,0,img.shape[1]-1)
        else:
            m[:140] = 0
            src = x+35
        take = cv2.GaussianBlur(m,(7,7),1.4)>0
        a = cv2.GaussianBlur(m,(11,11),2.3)[take,None]
        img[take] += a*(img[y[take],src[take]]-img[take])
        if name == 'front':
            # The real collar is folded independently. Continue the white
            # shoulder yoke beneath it with samples from just below its edge.
            rows,cols = np.mgrid[162:231,302:466]
            alpha = np.clip((226-rows)/8.,0.,1.)*np.clip((72.-abs(cols-385))/11.,0.,1.)
            donor = img[223+(rows-199)//4,cols]
            img[rows,cols] += alpha[...,None]*(donor-img[rows,cols])
    # Left sleeve only. Continue the stripes through the missing area before
    # projecting to the right sleeve. The frayed edge and lining are separate.
    for key, x0,x1,y0,y1,dx in [('side',352,410,335,379,6),('front',476,513,336,383,-5)]:
        if key == name:
            block = img[y0:y1,x0:x1]
            yy,xx = np.ogrid[-1:1:len(block)*1j,-1:1:block.shape[1]*1j]
            blend = np.clip((1.-xx**2-yy**2)*3,0,1)[...,None]
            block += (img[y0-44:y1-44,x0+dx:x1+dx]-block)*blend
    return img

def build(parts,jk,neck,Pc,Tc,tree):
    """No separate unweighted pieces. prims builds the accessories against the final skin."""

def textures():
    """images writes the accessory textures directly into the GLB at export time."""

# The old Skin mesh has an open mouth. A curved lining behind both rows
# stops a ray through the corners of the grin from reaching the skull.
MOUTH = np.array([280,485,642,742])

def mouth(parts,add_prim,index,orient_outward):
    from refviews import load_views
    from bake import Close
    from meshutil import vertex_normals
    import dental
    front = load_views()['front']
    portrait = Close(front)
    x,y = np.meshgrid(np.linspace(327,600,18), np.linspace(532,681,12))
    xy = np.column_stack([x.ravel(),y.ravel()])
    z = -.088+.00000175*(xy[:,0]-449)**2+.00000115*(xy[:,1]-610)**2
    q = portrait.s*(xy@portrait.R.T)+portrait.t
    v = np.column_stack([(front.cx-q[:,0])/front.scale,(front.base-q[:,1])/front.scale,z])
    k = np.arange(len(v)).reshape(x.shape)[:-1,:-1].ravel()
    t = np.vstack([np.column_stack([k,k+18,k+1]),np.column_stack([k+18,k+19,k+1])])
    uv = (xy-MOUTH[:2])/(MOUTH[2:]-MOUTH[:2])
    w = np.tile(parts['eyes']['W'][0],(len(v),1))
    chunk = [(v,vertex_normals(v,t),uv,t,w)]
    def enamel(p,n,uv,t,w,material):
        chunk.append((p,n,uv,t+len(v),w))
    dental.geometry(parts,enamel,index,orient_outward,
                    upper=[(378,641,24),(407,639,33),(442,634,37),(473,626,23),(496,613,22),(518,604,19)],
                    lower=[(382,642,21),(403,641,20),(425,639,23),(448,636,23),(471,629,21),(492,618,20),(510,608,19)],
                    center=442,depth=-.1125,edge_y=632,box=MOUTH)
    add_prim(*(np.vstack(group) for group in zip(*chunk)),index)


def prims(parts,add_prim,first,orient_outward):
    import trim, plait, sleeve
    mouth(parts,add_prim,first,orient_outward)
    plait.comb(parts,add_prim,first+1)
    plait.braid(parts,add_prim,first+2)
    trim.geometry(parts,add_prim,first+3,yy_start=.862,yy_end=1.375,zip_x=-.0006)
    sleeve.geometry(parts,add_prim,first+5)
    underlayer(parts,add_prim,first+6)


def images(add_image,work):
    import dental, trim, plait, sleeve
    from PIL import Image
    # Narrow diagonal strip of the original knit including the bound rim.
    sample = Image.open(work+'panel_close.png')
    sample.transform((64,128), Image.Transform.QUAD,
                     (228,894,276,1020,316,1020,251,894),
                     Image.Resampling.BICUBIC).save(work+'jersey.png')
    return {'Shirt':add_image(work+'jersey.png','PNG'), 'Teeth':dental.texture(add_image,work,MOUTH), 'Hair':plait.texture(add_image,work),
            'Loose':plait.flyaways(add_image,work), 'Trim':trim.images(add_image,work), 'Sleeve':sleeve.image(add_image,work)}


def materials(tex):
    import dental, trim, plait, sleeve
    return [dental.material(tex['Teeth']),plait.material('R05_Wisps',tex['Hair']),
            plait.material('R05_Braid',tex['Hair'])] + trim.materials(tex['Trim']) + [sleeve.material(tex['Sleeve']),
            {'name':'R05_Jersey','pbrMetallicRoughness':{'baseColorTexture':{'index':tex['Shirt']},
            'metallicFactor':0., 'roughnessFactor':.95},'doubleSided':True},
            dict(plait.material('R05_Flyaways',tex['Loose']),alphaMode='BLEND')]


def underlayer(parts, add_prim, index):
    from scipy.spatial import cKDTree
    from meshutil import vertex_normals
    from tailor import ease
    # A single U-shaped neck binding. The inner edge turns behind the neck
    # on both sides. The hem sits under both lapels, above the zipper stop.
    cols = 81
    t,v = np.meshgrid(np.linspace(-1,1,cols), np.linspace(0,1,20))
    a = t*1.77
    x = (.062-.011*v)*np.sin(a)
    depth = .070-.011*v
    z = -.041-depth*np.cos(a)
    y = 1.376+.029*v+(.049+.017*v)*(1-np.cos(a))*.65
    # Turn the inside lip down towards the body. The outside rib projects
    # in front of the throat instead of spanning the placket as a flat card.
    piping = .0023*np.exp(-((v-.91)/.055)**2)-.0020*ease((v-.96)/.04)
    fold = .0013*np.sin(16*a+v)*np.cos(a)*(1.-v)
    x += np.sin(a)*(piping+fold)
    z -= np.cos(a)*(piping+fold)
    p = np.column_stack([x.ravel(),y.ravel(),z.ravel()])
    k = np.arange(len(p)).reshape(t.shape)[:-1,:-1].ravel()
    tri = np.vstack([np.column_stack([k,k+cols,k+1]), np.column_stack([k+1,k+cols,k+cols+1])])
    uv = np.column_stack([(.03+.94*abs(np.mod(4.25*t,2)-1)).ravel(),(.97-.94*v).ravel()])
    # Blend the collar and jacket weights near the shoulders.
    anchors = np.vstack([parts[key]['V'] for key in ('jacket','collar')])
    weights = np.vstack([parts[key]['W'] for key in ('jacket','collar')])
    d,j = cKDTree(anchors).query(p,8)
    weight = 1/np.maximum(d,.001)**2
    w = (weights[j]*weight[...,None]).sum(1)/weight.sum(1,keepdims=True)
    add_prim(p,vertex_normals(p,tri),uv,tri,w,index)
