"""Build V01–V08 from the approved RGB sheets and the shipped metric hand rigs."""
import argparse
from pathlib import Path
import numpy as np

from atlas import DEST, HANDS, Geometry, Library, Template, emit, micro_normal, patch, rgb, verify
from clothing import sew
from forms import unit
from palm import SIZE, MM, anatomy, chart_blend, complexion, project_skin


def manicure(lib,skin,role,mirror,shade):
    # Fit a curved nail bed to each distal phalanx. Raycast in its local frame
    # so the plate follows the skin instead of floating as a disc at a joint.
    geo = Geometry()
    points = skin.vertices*1000/SIZE[role]
    for i in range(5):
        joint = 5+i*3
        selected = ((skin.joints==joint)&(skin.weights>.4)).any(1)
        faces = skin.faces[selected[skin.faces].all(1)]
        tip = np.array([*MM[8+4*i],[-51,-35,-34,-31,-29][i]])
        base = np.array([*MM[7+4*i],[-40,-22,-22,-18,-19][i]])
        forward = unit(tip-base)
        side = unit(np.cross(forward,np.array([-.85 if i==0 else 0,0.,1.])))
        top = np.cross(side,forward)
        axes = np.array([side,forward,top])
        local = (points-tip)@axes.T
        outline = local[selected]
        mid_u = np.median(outline[:,0])
        span = [4.35,3.75,3.94,3.58,2.9][i]
        length = [6.8,5.6,5.85,5.45,4.4][i]
        last = np.max(outline[:,1])-1.65
        center = [mid_u,last-length]
        theta,r = np.meshgrid(np.linspace(0,2*np.pi,32,endpoint=False),np.linspace(.13,1,6))
        def curve(t): return np.sign(t)*np.abs(t)**.64
        norm = np.c_[curve(np.cos(theta.ravel())),curve(np.sin(theta.ravel()))]*r.ravel()[:,None]
        norm = np.vstack([[0.,0.],norm])
        # Narrow the lunula end. The tips turn very slightly towards
        # the middle finger, with a shorter little-finger free edge.
        u,v = norm.T
        arc = u*(1-.095*np.maximum(-v,0)**2)
        arc += (.013,.044,.012,-.035,-.060)[i]*v
        xy = center+np.c_[arc*span,(v-.062*u*u)*length]
        tri = local[faces]
        v = tri[:,1:,:2]-tri[:,:1,:2]
        ok = np.abs(np.linalg.det(v))>1e-6
        tri = tri[ok]
        bary = np.einsum('fpi,fij->fpj',xy-tri[:,:1,:2],np.linalg.inv(v[ok]))
        bary = np.dstack([1-bary.sum(2),bary])
        z = np.einsum('fpi,fi->fp',bary,tri[:,:,2])
        z[bary.min(2)<-.035] = -1.e5
        hits = z.max(0)>-100
        winner = z.argmax(0)
        # Shrink edge samples that just miss the fingertip.
        if not hits[0]: raise ValueError('Nail centre missed skin')
        for index in np.flatnonzero(~hits):
            prev = max(index-32,0)
            xy[index] = xy[prev]
            winner[index] = winner[prev]
            z[:,index] = z[:,prev]
        # Transverse arch, tucked cuticle and the thin translucent lip.
        u,v = norm.T
        lift = .082+.205*(1-u*u)*(1-.59*v*v)+.094*np.maximum(v,0)**5
        pos = tip + np.c_[xy,z.max(0)+lift]@axes
        start = len(geo.vertices)
        for p,uv in zip(pos,norm):
            geo.solid(p*.001*SIZE[role],.5+uv*[.5,-.5],joint)
        for t in range(32):
            a = start+1+t
            b = start+1+(t+1)%32
            geo.faces.append([start,a,b])
            for j in range(5):
                geo.quad(a,a+32,b+32,b)
                a += 32
                b += 32
    image = patch(2,[188,518,202,514,206,530,193,532],96,144)
    image = rgb((image.astype(float)-np.median(image,axis=(0,1)))*.73+shade+[14,6,12])
    # Curve the free edge around the bed and soften its transition into the plate.
    y,x = np.indices(image.shape[:2])
    lip = np.clip((11.+13.*(x/48.-1)**2-y)/4.,0,1)[:,:,None]
    image = rgb(image+lip*(shade+[38,43,45]-image)*.61)
    lunula = np.clip((y-121-19*(x/48-1)**2)/5.,0,1)
    image = rgb(image+lunula[:,:,None]*[5,9,10])
    material = lib.material('Natural nail',image=image,rough=.48)
    emit(lib,geo,material,mirror)


def build_role(role,output,finish):
    skin = anatomy(role)
    shade = complexion(role)
    blend = chart_blend(skin)
    pigment = project_skin(role,shade,blend)
    relief = micro_normal(pigment,finish/'H05_normal.png',amount=2.)
    flat = np.array([127.5,127.5,255.])
    relief = rgb(flat+(relief-flat)*np.hstack([blend,blend]))
    for side,mirror in [('L',-1),('R',1)]:
        lib = Library()
        template = Template(HANDS/'articulated'/f'{role}_{side}.glb')
        template.transfer_rig(lib)
        material = lib.material('Hand skin',image=pigment,rough=.72,normal=relief)
        emit(lib,skin,material,mirror)
        manicure(lib,skin,role,mirror,shade)
        sew(lib,role,mirror,finish/'I06_normal.png')
        lib.save(output/f'{role}_{side}.glb')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sheets',type=Path,help='Directory containing V01…V08 PNGs')
    parser.add_argument('--output',type=Path,default=DEST)
    parser.add_argument('--finish',type=Path,default=HANDS.parent/'finishes/maps')
    parser.add_argument('--only',choices=[*SIZE,'objects'])
    args = parser.parse_args()
    verify(args.sheets)
    args.output.mkdir(exist_ok=True,parents=True)
    for role in SIZE:
        if args.only in (None,role): build_role(role,args.output,args.finish)
    if args.only in (None,'objects'):
        from objects import build_objects
        build_objects(args.output/'gesture_objects.glb')


if __name__=='__main__':
    main()
