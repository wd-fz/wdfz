"""V01 inspected arms. V02, V03, V07 and V08 supply the outside cloth and hardware."""
import cv2
import numpy as np

from atlas import patch, rgb, micro_normal
from forms import Shapes, X, Y, Z, unit
from palm import SIZE


def timepiece(lib, worn=False, ratio=1.):
    m = Shapes(lib)
    dark = lib.material('V03_Band','272830',rough=.61)
    trim = lib.material('V03_Rim','4e5257',rough=.29,metal=.64)
    hole = lib.material('V01_Slots','0e1011')
    ink = lib.material('V03_Indices','dddcdc',rough=.36,metal=.18)
    # As seen from the thumb side. u follows the arm; v spans the width.
    dial = patch(3,[718,475,768,470,774,524,724,530],160,160,1.2)
    # The physical hands and index bars sit above the crystal on this model.
    v,u = np.indices(dial.shape[:2])
    middle = np.hypot(v-80,u-80)<74
    dial[middle] = rgb(np.clip(dial[middle],18,46))
    face = lib.material('V03_Crystal',image=dial,rough=.38)
    rx,rz = (27.0,20.5) if worn else (32.7*ratio,24.8*ratio)
    t = np.linspace(0,2*np.pi,81)
    def band(u,d):
        return np.stack([(rx+d)*np.cos(u),np.zeros_like(u),(rz+d)*np.sin(u)],axis=-1)
    rows = [band(t,d)-a*Y for a,d in ((12,.0),(12,1.4),(12.5,1.9),(29.5,1.9),(30,1.4),(30,0))]
    m.grid(dark,rows)
    for a in np.linspace(-2.26,-1.18,8):
        c = band(a,2.02)-21*Y
        direction = unit(np.array([-rx*np.sin(a),0,rz*np.cos(a)]))
        outward = unit(np.cross(direction,Y))
        m.box(hole,c,1.85,3.5,.2,.65,outward,direction,steps=3)
    for a in [-1.89,-1.49]:
        v = np.linspace(a-.07,a+.07,9)
        m.grid(trim,[band(v,d)-u*Y for u,d in ((10,1.1),(10.4,3.0),(31.6,3.0),(32,1.1))])
    origin = np.array([0,-21,rz])
    for sign in (-1,1):
        for side in (-1,1):
            m.box(trim,origin+[side*16,sign*9,2.2],9.5,3.3,4.1,1.,Z)
    m.lathe(trim,origin,Z,[(-.5,15),(0,17),(1,18),(5.5,18),(6.8,17.3),(7.05,16.7),(6.5,15.7)],64)
    m.disk(face,origin+Z*6.6,Z,15.75,64,first=Y)
    m.cylinder(trim,origin+Y*17+Z*3.6,origin+Y*20+Z*3.6,2.4,20)
    for i in range(12):
        r = 2*np.pi*i/12
        v = np.array([np.cos(r),np.sin(r),0])
        m.box(ink,origin+v*13.5+Z*6.74,2.35,.36,.15,.08,Z,v,steps=1)
    for delta,z in [([8.6,9.,0],6.85),([-4.,-7.2,0],7.0)]:
        m.cylinder(ink,origin+Z*z,origin+Z*z+delta,.28,8)
    m.cylinder(trim,origin+Z*6.76,origin+Z*7.52,1.1,14)
    return m


CLOTH = {
    'lin':[(7,[67,244,95,256,72,291,44,278],1.40),(1,[168,205,204,225,185,254,150,232],1.47)],
    'shen':[(1,[631,263,686,282,671,323,616,322],1.43),(1,[658,236,705,266,695,281,644,249],1.45)],
    'qiao':[(1,[373,639,389,627,423,649,391,663],1.43),(1,[354,642,385,624,392,630,359,650],1.45)],
    'xu':[(1,[588,635,640,649,634,662,572,659],1.49),(1,[682,557,707,568,691,601,657,584],1.14)],
}
# (depth below wrist, half widths in the palm plane and across its thickness).
CUFFS = {
    'lin':[(14,24,17),(12,28,21),(13,31,23),(17,32,24),(26,33,25),(27,32,24),
           (29,33,25),(36,34,26),(41,35,27),(43,34,26),(45,36,28)],
    'shen':[(47,26,19),(46,29,22),(48,33,25),(51,34,26),(54,34,26),(55,33,25),
            (57,35,27),(62,35,27),(63,34,26),(65,36,28),(69,37,29)],
    'qiao':[(184,34,26),(181,42,35),(183,44,37),(186,44,37),(189,44,37),
            (190,45,38),(192,45,38),(193,44,37),(200,44,36),(216,42,34)],
    'xu':[(19,25,18),(18,30,23),(19,33,25),(21,33,25),(43,35,27),
          (45,35,27),(46,36,28),(47,35,27),(49,37,28)],
}


def cloth_image(role, cuff):
    sheet, patch_pts, multiplier = CLOTH[role][int(cuff)]
    image = patch(sheet,patch_pts,174,128,gain=multiplier)
    # Reflect along the hidden side to avoid a hard cut at the underarm seam.
    image = cv2.resize(np.hstack([image,image[:,::-1]]),(512,176 if cuff else 352))
    h,w = image.shape[:2]
    y,x = np.mgrid[:h,:w]
    img = image.astype(float)
    if not cuff and role=='lin':
        # V08 shows the twin tapes at the outer edge; project their woven texture separately.
        trim = patch(3,[557,505,565,496,624,488,627,498],70,88,1.13)
        base = patch(1,[117,263,126,239,184,255,184,282],240,195,1.56)
        base = cv2.resize(base,(w,h))
        img = .6*base+.4*img
        for center in (w*.24,w*.76):
            for u in ((center-11,center+9) if center<w*.5 else (center-20,)):
                q = np.clip((7.2 if center<w*.5 else 5.1)-abs(x-u),0,1)[:,:,None]
                img = img*(1-q)+cv2.resize(trim,(w,h))*q
    if not cuff and role=='shen':
        trim = patch(1,[574,307,596,290,598,314,574,328],96,120,1.26)
        band = cv2.resize(trim,(w,h))
        for center in (w*.27,w*.73):
            q = np.clip(33-abs(x-center),0,1)[:,:,None]
            img = img*(1-q)+band*q
    if cuff:
        yy = np.abs(y-h/2)/(h/2)
        thread = (np.abs(yy-.79)<.024)&((x%9)<6)
        img[thread]*=1.16
    knit = np.sin(x*np.pi*.87)*np.sin(y*np.pi*.55)*.048
    rib = np.sin(x*np.pi*2/8)*(.11 if cuff and role!='xu' else .02)
    factor = dict(lin=.81,shen=.84,qiao=.87,xu=.92)[role]
    return rgb(img*(1.+knit+rib)[:,:,None]*factor)


def sew(lib,role,mirror,stock):
    m = Shapes(lib)
    def band(material,levels,count=96,mode='body'):
        a,d = np.meshgrid(np.linspace(0,2*np.pi,count+1),np.array(levels)[:,0])
        rx,rz = (np.array(levels)[:,i:i+1] for i in [1,2])
        if mode=='cuff':
            amp = dict(lin=.014,shen=.032,xu=.0025,qiao=.003)[role]
            radius = 1+amp*np.cos((46 if role=='lin' else 32)*a+.11*d)+.006*np.sin(12*a-.07*d)
        else:
            # Compression folds buckle towards the seam rather than parallel cylinders.
            pleats = .064*np.cos(9*a-.09*d)+.035*np.cos(13*a+.133*d)
            tension = np.exp(-(d-d.min())/62)
            radius = 1+(.022+.024*tension)*np.sin(6*a+d*.057)+tension*pleats
            radius += .038*np.sin(.127*d+1.68*np.sin(3*a)+.62*np.sin(5*a))
        uv = np.dstack([a/(2*np.pi),(d-d.min())/(np.ptp(d) if mode=='cuff' else 186)])
        points = np.dstack([rx*radius*np.cos(a),-d,rz*radius*np.sin(a)])
        m.grid(material,points,uv,smooth=True)
    for cuff in (True,False):
        image = cloth_image(role,cuff)
        detail = micro_normal(image,stock if cuff else None,amount=1.22)
        mat = lib.material('Sewn cuff' if cuff else 'School sleeve',image=image,rough=.89,normal=detail,both=True)
        if cuff:
            band(mat,CUFFS[role],144,mode='cuff')
        else:
            start = dict(lin=44,shen=68,qiao=195,xu=99)[role]
            rx,rz = (45,38) if role=='qiao' else ((41,34) if role=='xu' else (35,27))
            levels = [(start+2,rx-2,rz-2),(start-1,rx+1,rz+1),(start+1,rx+4,rz+4)]
            for d in sorted(set(range(start+4,280,8)) | set(range(280,631,16))):
                ax = np.interp(d,[start,start+15,220,340,475,630],[rx+6,rx+10,51,57,63,71])
                levels.append((d,ax,ax-7))
            if levels[-1][0]<630: levels.append((630,71,64))
            band(mat,levels,48)
    if role=='xu':
        ivory = patch(1,[652,602,689,616,679,642,624,625],180,160,1.18)
        mat = lib.material('V01_Poplin',image=ivory,rough=.88)
        band(mat,[(47,35,28),(50,37,29),(55,40,32),(64,41,34),(75,43,35),
                  (83,43,34),(89,44,35),(99,43,35),(108,43,35)],80)
        button = lib.material('V01_Pearl','c2ad8d',rough=.39)
        thread = lib.material('V01_Thread','e7d9bb')
        center = np.array([21.,-33.,-20.])
        axis = unit(np.array([.54,0.,-.84]))
        m.lathe(button,center,axis,[(-.9,3.4),(.2,4.2),(1.3,4.2),(1.75,3.8),(1.7,3.25),(1.2,2.9)])
        m.disk(button,center+axis*1.2,axis,3.1)
        for d in [-.45,.45]:
            p = center+axis*1.6+d*np.cross(axis,Y)
            m.cylinder(thread,p-Y,p+Y,.24,6)
    m.attach(mirror,SIZE[role])
    if role=='qiao' and mirror<0:
        timepiece(lib,True).attach(mirror,SIZE[role])
