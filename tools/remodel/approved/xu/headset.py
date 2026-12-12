"""R04 articulated earcups, pleated foam, continuous band, and fine surface detail."""
import numpy as np
from PIL import Image
from scipy.interpolate import PchipInterpolator
import paths
from meshutil import vertex_normals

SKIN_ATLAS_ROUGHNESS = {'hair': .87}


def headset():
    from model import grid, weight, part, join, Y, Z
    items = []
    n = 48
    theta = np.arange(n)*np.pi*2/n
    for sign in [-1,1]:
        centre = np.array([sign*.0475-.003, Y(206.5), Z(490)])
        axis = np.array([.792*sign,-.253,-.556])
        axis /= np.linalg.norm(axis)
        right = np.array([.556*sign,0,.792])
        right /= np.linalg.norm(right)
        up = np.cross(right,axis)*sign
        # Depth across the cup, radius, palette index and amplitude of the cushion seams (mm).
        section = [(-15,.05,0,0),(-16,15,0,0),(-22,21,0,.10),(-25,25,1,.44),
                   (-24,29,2,.73),(-20,33,1,.65),(-13,35,2,.65),(-9,35,1,.33),
                   (-8,34,1,0),(-7.5,34,0,0),(-7,34,2,0),(-6,35,2,0),
                   (-5,35.6,3,0),(-4.4,35.6,3,0),(-3.6,35,1,0),(-3,34,0,0),
                   (-2.4,34,2,0),(-1.8,34.9,3,0),(3,35,3,0),(9,34,3,0),
                   (13,31,3,0),(14,29,3,0),(14.2,27,1,0),(13,26,0,0),
                   (13,25,2,0),(15,25,3,0),(16,24,3,0),(17,21,2,0),
                   (18,10,2,0),(18,.04,2,0)]
        points = []
        palette = []
        for z,r,col,pleat in section:
            radius = .001*(r+pleat*np.cos(19*theta+z*.042))
            points.append(centre + .001*z*axis + radius[:,None]*(
                .96*np.cos(theta[:,None])*right + 1.04*np.sin(theta[:,None])*up))
            palette.extend([col]*n)
        v = np.vstack(points)
        t = grid(len(section),n)
        if sign > 0:
            t = t[:,::-1]
        # Winding is fixed by the centre disc, including the inset ring at the rim.
        if np.mean(vertex_normals(v,t)[-n:]@axis) < 0:
            t = t[:,::-1]
        items.append(part(v,t,weight(v,'Chest'),palette=palette))
    # Rectangular padded headband with radiused edges and a thinner black joint at each end.
    controls = [(38,198,486),(42,195,490),(45,189,501),(44,182,516),(41,177,534),
                (33,173,550),(21,170,562),(0,169,566)]
    controls += [(-x,y,z) for x,y,z in controls[-2::-1]]
    cols,row,side = PchipInterpolator(np.arange(len(controls)),controls)(np.linspace(0,14,91)).T
    c = np.stack((cols/550-.002, Y(row), Z(side)),1)
    tangent = np.gradient(c,axis=0)
    tangent /= np.linalg.norm(tangent,axis=1)[:,None]
    normal = np.cross(tangent,[0,1,0])
    normal /= np.linalg.norm(normal,axis=1)[:,None]
    up = np.cross(normal,tangent)
    cross = [(-2,-11,2),(-3,-10,3),(-3,9,3),(-2,11,3),(-1,11.5,4),(2,11,3),
             (3,10,3),(3,9,2),(3,-9,2),(2,-11,3),(-1,-11.4,4)]
    q = []
    for x,y,col in cross:
        q.append(c+.001*(x*normal+y*up))
    v = np.stack(q,axis=1).reshape(-1,3)
    t = grid(len(c),len(cross))
    if np.mean((vertex_normals(v,t)*(v-np.repeat(c,len(cross),axis=0))).sum(1)) < 0:
        t = t[:,::-1]
    items.append(part(v,t,weight(v,'Chest'),palette=[k[2] for k in cross]*len(c)))
    p = join(items)
    p['palette'] = np.concatenate([item['palette'] for item in items])
    return p


def prims(parts,add_prim,first,orient_outward):
    import bob
    bob.strands(parts,add_prim,first)
    p = headset()
    v,t = p['V'],p['T']
    u = (p['palette']+.5)/5
    uv = np.column_stack((u,.5+.45*np.sin(v[:,1]*103+v[:,2]*60)))
    add_prim(v,vertex_normals(v,t),uv,t,p['W'],first+1)


def images(add_image,work):
    im = Image.open(paths.SHEET).convert('RGB')
    im.crop((1151,190,1188,274)).save(work+'locks.png')
    # Preserve transitions between black trim, pad and housing as measured on the portrait.
    rgb = np.asarray(im,dtype=float)
    samples = [(1236,616),(1230,609),(1191,606),(1192,567),(1160,518)]
    plate = np.vstack([np.median(rgb[y-4:y+4,x-4:x+4],axis=(0,1)) for x,y in samples])
    plate = np.clip(plate,[11,11,13],[68,70,79])
    plate = np.sort(plate,axis=0)
    grain = .98+.04*np.sin(np.arange(64)[:,None,None]*2.4)
    tex = np.repeat(plate[None],16,axis=1)*grain
    Image.fromarray(tex.astype(np.uint8)).save(work+'earcup.png')
    return dict(locks=add_image(work+'locks.png'), headset=add_image(work+'earcup.png','PNG'))


def detail(parts,work,acc,add_image):
    from raster import silhouette
    from surfaces.inject import inject
    from scipy.ndimage import binary_dilation
    base = work+'tex_cloth_normal.png'
    size = Image.open(base).width
    def mask(names):
        m = np.zeros((size,size),bool)
        for k in names:
            p = parts[k]
            uv = p['uv'].copy()
            uv[:,1] = 1-uv[:,1]
            m |= silhouette(uv*size,p['Tuv'],m.shape,sub=1) > 0
        return binary_dilation(m,iterations=2)
    inject(base, mask(['sleeveL','sleeveR','collar']), 'I02', strength=.38)
    inject(base, mask(['skirt']), 'I05', strength=.37)
    skin = work+'tex_skin_normal.png'
    Image.new('RGB',(size,size),(128,128,255)).save(skin)
    inject(skin, mask(['head','handL','handR']), 'H04', strength=.25)
    inject(skin, mask(['hair']), 'H09', strength=.31)
    acc['skin_normal'] = add_image(skin)


def materials(tex):
    def make(name,index,rough,spec):
        return {'name':name,'pbrMetallicRoughness':{
                'baseColorTexture':{'index':index}, 'metallicFactor':0., 'roughnessFactor':rough},
                'extensions':{'KHR_materials_specular':{'specularFactor':spec}}}
    return [make('R04_Locks',tex['locks'],.79,.15),make('R04_Headphones',tex['headset'],.64,.41)]
