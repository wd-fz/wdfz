"""Near-camera objects from V02–V06. Keep the world-item local axes and grip anchors."""
import cv2
import numpy as np

from atlas import Library, micro_normal, patch, rgb
from clothing import timepiece
from forms import Shapes,X,Y,Z,unit

PI = np.pi


def metal(lib):
    return lib.material('V02_Nickel','afb2ba',rough=.33,metal=.7)


def torch(lib):
    m = Shapes(lib)
    finish = patch(2,[168,408,198,397,205,413,173,426],192,112,1.05)
    woven = patch(2,[208,481,219,478,232,511,222,515],84,128,1.17)
    case = lib.material('V02_Anodized',image=finish,normal=micro_normal(finish,amount=1.82),metal=.61,rough=.73)
    grip = lib.material('V02_Knurl',image=woven,normal=micro_normal(woven,amount=2.),rough=.74,metal=.49)
    seal = lib.material('V02_O_ring','101116',rough=.84)
    switch = lib.material('V02_Silicone','2e3031',rough=.73)
    lens = lib.material('V02_K02','fff1d8',rough=.18)
    bulb = lib.material('V02_L02','ffffff')
    c = Y*40
    profile = [(-125,29),(-124.5,30.4),(-123,31),(-115,31),(-114,30),(-113,30),(-112,31),
               (-102,31),(-100,30.9),(-94,30.8),(-93,29.2),(-91,29.2),(-90,30.5),(-82,30.5),
               (-80,29),(-79,25),(-77,24.7),(-75,24.7),(-74,22),(-49,21),(-46,18.2),(-40,18),(-34,16.6),(56,16.6),(59,18),
               (63,18.5),(64,18),(65,18.6),(86,18.6),(88,19),(96,19),(97,18)]
    m.lathe(case,c,Z,profile,56,repeat=4)
    tread = [(-36,17.2),*[(h,17.7) for h in np.linspace(-35,55,51)],(56,17.2)]
    m.lathe(grip,c,Z,tread,96,repeat=8,relief=lambda a,h:.24*np.cos(24*a)*np.cos(h*.94))
    m.lathe(grip,c,Z,[(69,18.6),(70,19),(83,19),(84,18.6)],56,repeat=6)
    for z,r in [(-114,30.4),(-91,28.5),(-75,24),(-42,18),(-38,17.8),(60,18.6),(65,18.9),(87,19.1)]:
        m.lathe(seal,c,Z,[(z-1,r-.7),(z-.5,r+.2),(z+.4,r+.2),(z+1,r-.6)],48)
    m.disk(case,c+Z*97,Z,18)
    m.disk(switch,c+Z*97.25,Z,13)
    m.lathe(metal(lib),c,Z,[(-111,4),(-120,23),(-123,26),(-125,27.8),(-125,29.4)],48)
    m.disk(lens,c-Z*123.2,-Z,26)
    m.disk(bulb,c-Z*123.55,-Z,5.7)
    # Thumb switch raised on the top of the barrel.
    button = c-Z*33
    switch_axis = unit(.94*X+.34*Y)
    m.lathe(case,button,switch_axis,[(16,12),(21,12),(22.8,10.8),(23.1,9.8),(22.2,8.8)],32)
    m.cylinder(switch,button+switch_axis*20,button+switch_axis*23.3,8.7)
    # Two fine turned grooves on the lamp head and the recessed rubber switch.
    for h in (-107.,-104.8):
        m.lathe(seal,c,Z,[(h-.48,30.84),(h-.35,31.14),(h+.29,31.14),(h+.44,30.84)],56)
    m.lathe(seal,button,switch_axis,[(23.16,5.),(23.48,5.3),(23.41,5.8),(23.08,6.)],24)
    m.export('torch')


def umbrella(lib):
    m = Shapes(lib)
    photo = patch(2,[362,11,458,8,480,60,367,125],256,224,1.18)
    cloth = lib.material('V02_Gore',image=photo,rough=.65,normal=micro_normal(photo,amount=1.54),both=True)
    rubber = patch(2,[420,477,440,471,452,535,431,540],85,156,1.12)
    grip = lib.material('V02_Crook',image=rubber,normal=micro_normal(rubber,amount=1.32),rough=.59)
    seam = lib.material('V02_Binding','1c2029',rough=.65)
    steel = metal(lib)
    m.lathe(steel,np.zeros(3),Y,[(28,4),(85,4),(86,4.8),(93,4.8),(94,3.7),
                                  (277,3.7),(278,3.4),(515,3.4),(526,2.7)],24)
    for y,r,h in [(48,7,8),(90,5.6,4),(272,5.1,9),(319,7.2,4),(325,8.4,14),(342,5,4)]:
        m.cylinder(steel,Y*y,Y*(y+h),r,20)
    a = np.linspace(0,PI,28)
    hook = np.c_[29*(1-np.cos(a)),-75-31*np.sin(a),np.zeros_like(a)]
    m.tube(grip,np.vstack([[0,52,0],[0,-60,0],hook,[58,-67,0],[58,-54,0]]),9.4,24,first=Z)
    m.disk(grip,[58,-54,0],Y,9.4)
    m.disk(grip,[0,52,0],Y,9.4)
    for x,y in [(0,51),(0,-60),(58,-55)]:
        m.lathe(seam,[x,y,0],Y,[(-1.3,9.28),(-.72,9.77),(.72,9.77),(1.24,9.28)])
    for k in range(8):
        start = PI*k/4
        u,v = np.meshgrid(np.linspace(0,1,17),np.linspace(.007,1,16))
        theta = start+PI/4*u
        tension = np.sin(PI*u)
        rad = 430*v*(1-.052*tension**2)
        y = 516-143*v**2+12*tension*np.sqrt(v)+tension*v**2*np.sin(u*32+v*3)*1.7
        # Each inset panel takes a different load near the outer seam.
        # sin(pi*u) vanishes on both shared ribs, keeping the joins closed.
        y += tension*v**3*(1.44*np.sin(k*2.3+13*u+9*v)+.72*np.cos(21*u-k))
        pts = np.dstack([rad*np.cos(theta),y,rad*np.sin(theta)])
        # Radial UV follows each cut; the folds stretch with the bent ribs.
        uv = np.dstack([.5+(u-.5)*(.2+.8*v),v])
        m.grid(cloth,pts,uv)
        m.tube(seam,pts[-1],1.4,6)
        m.tube(seam,pts[:,0]-Y*1.35,1.55,7)
        m.tube(steel,[Y*332,pts[10,0]-Y*1.45],1.18,6)
        m.cylinder(seam,pts[-1,0],pts[-1,0]+unit(pts[-1,0]-pts[-2,0])*6,2.4,8)
    # The hook on V02 returns towards the centre of the view.
    for shape in m.bits.values():
        shape.vertices = np.asarray(shape.vertices)*[-1.,1.,-1.]
    m.export('open_umbrella')


def phone(lib):
    m = Shapes(lib)
    dark = lib.material('V03_Rubber','11131b')
    trim = lib.material('V03_Steel','595f6b',metal=.62,rough=.31)
    rim = patch(3,[120,143,167,145,166,154,118,152],192,56,1.35)
    display = patch(3,[117,156,167,159,155,226,104,222],220,372)
    cover = lib.material('V03_Bezel',image=rim,rough=.48)
    panel = lib.material('V03_LCD',image=display,rough=.44,glow=.19)
    m.box(dark,Y*5.8,76,150,9.5,9)
    m.box(trim,Y*9.9,75.2,149.2,3.8,8.2)
    m.box(cover,Y*11.95,74,148,1.45,8.6)
    m.box(panel,Y*12.82,66.4,114.2,.47,1.4)
    m.box(dark,[0,12.91,-65],16,2.5,.7,1.15)
    m.cylinder(trim,[-16,12.6,-65],[-16,13.3,-65],2.25)
    m.cylinder(dark,[-16,13.3,-65],[-16,13.52,-65],1.6)
    m.box(trim,[0,12.83,65],19,8.2,.6,3.7)
    m.box(dark,[0,13.20,65],17.5,6.9,.71,3.3)
    for z in [-40,-19]:
        m.box(trim,[-38.,6.,z],10.,3.,1.4,1.2,-X,Z)
    m.box(trim,[38,6,-18],17,3.,1.4,1.,X,Z)
    m.cylinder(trim,[-22,1,-58],[-22,0,-58],7.4)
    m.cylinder(dark,[-22,0,-58],[-22,-.35,-58],5.7)
    # The reference screen is blank. Sink the grille in the original earpiece
    # and bevel the return at the glass edge, outside the LCD.
    for x in np.linspace(-6.4,6.4,9):
        m.box(trim,[x,13.27,-65],.52,1.46,.12,.14,steps=2)
    m.cylinder(dark,[11.8,12.69,-65],[11.8,13.01,-65],1.28,14)
    for side in [-1,1]:
        m.box(trim,[33.39*side,12.76,0],.32,111.7,.29,.12,steps=2)
    m.export('phone')


def folded_map(lib):
    m = Shapes(lib)
    # Correct the projective distortion of the sheet, then exclude the two thumbs.
    paper = patch(3,[132,478,372,478,398,631,105,630],512,352,.84)
    yy,xx = np.indices(paper.shape[:2],dtype=np.float32)
    # The upper edge sinks towards the actual central fold. Inverse-register
    # its two contours separately to keep the corridor off the map.
    edge = np.interp(xx,[0,80,250,405,511],[4,5,29,7,4])
    y = edge + (347-edge)*yy/351
    paper = cv2.remap(paper,xx,y.astype(np.float32),cv2.INTER_CUBIC)
    # Fill hidden corners with unprinted fibres from the same margin and
    # carry the thin border across the occlusion. Feather at the thumb edge.
    mask = np.zeros(yy.shape,np.uint8)
    for poly in [[(0,236),(27,227),(46,231),(55,243),(59,261),(43,301),(36,351),(0,351)],
                 [(453,241),(469,222),(488,228),(511,250),(511,351),(476,351),(469,315)]]:
        cv2.fillPoly(mask,[np.array(poly)],255)
    # Use the low-frequency tone of the actual paper and sample its fibre
    # contrast at the blank upper margin. Reconnect the obscured printed bands.
    rng = np.random.default_rng(3)
    fibre = paper[54:88,171:210].astype(float)
    margin = np.median(fibre,axis=(0,1)) + rng.normal(0,fibre.std()*.68,(*xx.shape,1))
    lines = (11,496,68,447)
    line = sum(np.exp(-((xx-u)/1.22)**2) for u in lines)
    line += np.exp(-((yy-333)/1.23)**2)+np.exp(-((yy-257)/1.5)**2)
    margin = rgb(margin*(1-np.minimum(.39,line*.28))[:,:,None])
    margin[(xx>18)&(yy<239)&(xx<65)] = paper[206,40]
    margin[(xx<493)&(yy<255)&(xx>453)] = paper[211,469]
    alpha = cv2.GaussianBlur(mask,(0,0),2.5)[:,:,None]/255.
    paper = rgb((1.-alpha)*paper+alpha*margin)
    ink = lib.material('V03_Map',image=paper,normal=micro_normal(paper,amount=.52),rough=.86)
    blank = lib.material('V03_Reverse','918c85')
    u,v = np.meshgrid(np.linspace(0,1,49),np.linspace(0,1,25))
    fold = np.abs((u*4)%2-1)
    h = 7*fold+1.2*np.sin(2*PI*v+u*18)+.41*np.cos(PI*v*7)
    # Rolled crease and a narrow high side along each mountain fold.
    for i in range(1,4):
        h += (-1)**i*.69*np.exp(-((u-i/4)/.029)**2)*(.83+.17*np.cos(6*v+i))
    sag = 11*(1-abs(u*2-1))*(1-v)**2
    front = np.dstack([324*u-162,h,219*v-108+.9*np.cos(22*u)+sag])
    m.grid(ink,front,np.dstack([u,v]),flip=True)
    back = front-Y*.44
    m.grid(blank,back)
    for edge in [lambda p:p[0],lambda p:p[-1,::-1],lambda p:p[::-1,0],lambda p:p[:,-1]]:
        m.grid(blank,[edge(front),edge(back)])
    m.export('open_map')


def tin(lib):
    m = Shapes(lib)
    lid = patch(4,[84,96,150,104,143,141,72,133],256,174,1.22)
    wall = patch(4,[74,138,141,146,139,160,77,151],224,60,1.25)
    steel = lib.material('V04_Brushed',image=wall,normal=micro_normal(wall,amount=.73),metal=.46,rough=.6)
    tinplate = lib.material('V04_Lid',image=lid,normal=micro_normal(lid,amount=1.38),metal=.38,rough=.61)
    crack = lib.material('V04_Joint','29282a')
    rolled = lib.material('V04_Lip','89878a',rough=.5,metal=.63)
    m.box(steel,Y*14,96,62,28,3.2)
    m.box(rolled,Y*1.3,96.4,62.4,1.5,3.5)
    m.box(crack,Y*28.,96.5,62.5,1.9,3.)
    m.box(steel,Y*34.5,98,64,11.6,3.7,cap=tinplate)
    m.box(rolled,Y*29.,98.1,64.1,1.65,3.4)
    a = np.linspace(0,PI,18)
    m.tube(rolled,np.c_[8.4*np.cos(a),28-4.1*np.sin(a),31.9+0*a],.91,8)
    m.box(steel,[0,24.8,31.36],12.,8.4,.68,1.2,Z)
    m.box(rolled,[0,23.9,31.76],9.4,1.6,.56,.59,Z)
    for x in (-35,24):
        m.cylinder(rolled,[x,28,-31.6],[x+12,28,-31.6],1.45,12)
    # Single pressed perimeter inside the folded lip of the lid.
    pts = []
    for i,(sx,sz) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        for t in np.linspace(i*PI/2,(i+1)*PI/2,6):
            pts.append([42*sx+3.4*np.cos(t),40.26,25*sz+3.4*np.sin(t)])
    m.tube(rolled,np.array(pts+pts[:1]),.27,6)
    m.export('chalk_box')


def usb(lib):
    m = Shapes(lib)
    steel = metal(lib)
    black = lib.material('V05_Ports','111218')
    brushed = patch(5,[793,466,815,470,810,480,791,477],104,76,1.48)
    casing = lib.material('V05_Swivel',image=brushed,rough=.43,metal=.5)
    # With the stock pinch, all four index pads reach x = -16 ± 0.5 mm
    # and the thumb reaches y = 3.3–3.5 mm. Seat the swivel between them.
    m.box(black,[-3.5,7.4,0],26.8,18,8.1,3.3)
    m.box(casing,[-3.1,11.7,0],25.4,17.1,1.8,3.1)
    m.box(casing,[-3.1,3.7,0],25.4,17.1,1.1,3.1)
    # Fold the USB housing around a recessed insulator and four contacts.
    # Keep the front at x=25 so the gameplay plug meets the port as before.
    m.box(black,[14.,6.4,0],13.8,13.4,7.,.86)
    for dz in (-6.81,6.81):
        m.box(steel,[16.,6.4,dz],18,.38,7.3,.12)
    for dy in (2.8,10.):
        m.box(steel,[16.,dy,0],18,13.84,.4,.16)
    m.box(black,[22.,5.,0],5.3,12.86,3.6,.36)
    contact = lib.material('V05_Pins','b59661',rough=.46,metal=.69)
    for z in [-4.5,-1.5,1.5,4.5]:
        m.box(contact,[22.,6.8,z],4.2,1.1,.18,.21)
    for z in [-3.7,3.7]:
        m.box(black,[19,10.3,z],3.45,2.48,.33,.3)
    m.cylinder(steel,[-5,12.5,0],[-5,13.1,0],5.6)
    m.cylinder(black,[-5,13.1,0],[-5,13.3,0],4.45)
    # The worn swivel is hollow, with a rolled rim around the pin.
    m.lathe(steel,[-5,0,0],Y,[(13.04,4.63),(13.37,4.52),(13.5,4.04),(13.18,3.84)],32)
    m.box(black,[-12.3,12.65,0],1.6,6.4,.33,.68)
    m.export('usb')


def medicine(lib):
    bottle = Shapes(lib)
    plastic = patch(6,[349,253,391,248,390,290,352,294],152,152,1.65)
    shade = rgb(np.clip(plastic.astype(float)*.42+82,94,188))
    mat = lib.material('V06_HDPE',image=shade,rough=.64)
    pill = patch(6,[503,164,513,164,513,174,503,174],84,84,1.19)
    chalky = lib.material('V06_Tablet',image=pill,rough=.85)
    hollow = lib.material('V06_Score','938e88')
    bottle.lathe(mat,[0,0,0],Y,[(1,17),(1.2,18.6),(2.1,19.5),(4,20),(46,20),(49,19.6),(51,18.7),
                                       (53,16.7),(54,14),(56,13.3),(65,13.3),(66,12.9),(66,11.9),
                                       (65,11.3),(55,11.3),(50,15.4),(45,17.7),(5,17.7)],48)
    bottle.disk(mat,[0,1,0],-Y,17)
    bottle.disk(mat,[0,5,0],Y,17.8)
    t = np.linspace(0,5.2*PI,94)
    thread = np.c_[13.44*np.cos(t),56.6+t*.48,13.44*np.sin(t)]
    bottle.tube(mat,thread,.69,6)
    for x,z,h in [(-5,1,41),(5,-5,45),(4,6,47),(-6,-6,46)]:
        bottle.cylinder(chalky,[x,h,z],[x,h+3.4,z],5.,16)
    bottle.lathe(mat,[0,0,0],Y,[(54.,13.96),(54.21,14.7),(55.,14.7),(55.34,13.27)],48)
    bottle.export('medicine_bottle')
    m = Shapes(lib)
    m.lathe(mat,[0,0,0],Y,[(-6,14.2),(-6,15.7),(-5.3,16.2),(5.,16.2),(6.,15.8),(6.3,15.)],96,
            relief=lambda a,h:.26*np.cos(48*a))
    m.disk(mat,[0,6.3,0],Y,15)
    m.disk(mat,[0,4.4,0],-Y,14.2)
    m.lathe(mat,[0,0,0],Y,[(4.4,14.2),(-6,14.2)],48)
    # Inside return of the closure, just inside the moulded wall.
    t = np.linspace(0,PI*4.6,61)
    m.tube(mat,np.c_[14.14*np.cos(t),-4.3+t*.48,14.14*np.sin(t)],.27,6)
    m.export('bottle_cap')
    m = Shapes(lib)
    m.lathe(chalky,[0,0,0],Y,[(-2.4,4.9),(-2.24,5.32),(-2.,5.6),(-1.45,5.85),(-.11,5.85),(0,5.79),(.11,5.85),(1.45,5.85),(2.,5.6),(2.24,5.32),(2.4,4.9)],36)
    for sign in (-1,1):
        m.disk(chalky,Y*(2.4*sign),Y*sign,4.9)
        m.box(hollow,Y*(2.42*sign),9.84,.42,.09,.08)
    m.export('loose_pill')


def wrapper(lib):
    wrapper = patch(6,[812,158,857,181,838,226,790,199],168,196,1.01)
    crumb = patch(6,[841,131,853,135,845,163,828,155],140,136,1.16)
    film = lib.material('V06_Foil',image=wrapper,normal=micro_normal(wrapper,amount=1.14),rough=.54,both=True)
    pastry = lib.material('V06_Biscuit',image=crumb,normal=micro_normal(crumb,amount=2.6),rough=.85)
    edge = lib.material('V06_Crimp','86858a',rough=.64)
    baked = lib.material('V06_Crumb','886742',rough=.92)
    for opened in (True,False):
        m = Shapes(lib)
        length = 14 if opened else 67
        m.box(pastry,[27 if opened else 0,7.,0],91 if opened else 101,31,12.4,4)
        if opened:
            for x in [20,32,44,56,68]:
                for z in [-9,0,9]:
                    m.lathe(baked,[x,13.21,z],Y,[(0,.95),(.21,.72),(.04,.51)],10)
                    m.disk(baked,[x,13.25,z],Y,.51,10)
        u,a = np.meshgrid(np.linspace(0,1,17),np.linspace(0,2*PI,53))
        def curve(t): return np.sign(t)*np.abs(t)**.46
        x = -66.+(length+66)*u
        crimp = np.clip((x+59)*.115,.04,1.)
        if not opened: crimp *= np.clip((59-x)*.115,.04,1.)
        z = curve(np.cos(a))*(18.6+(1-crimp)*3.)
        serration = np.cos(z*2.44)
        x[:,0] += serration[:,0]*.9
        x[:,-1] -= serration[:,-1]*1.25
        y = 7.+curve(np.sin(a))*(.65+8.6*crimp)+.45*serration*(1-crimp)
        v = np.sin(a*9+x*.16)*np.cos(x*.17+a*2)+.7*np.sin(a*4-x*.22)
        # Thin folds fan from each heat seal, with a longer torn side.
        tension = np.sin(u*PI)*np.exp(-5*np.minimum(u,1-u))
        y += crimp*v*.84+tension*np.sin(a*11+u*(12 if opened else 7))*2.6
        z += crimp*np.sin(x*.34+a*6)*.73
        uv = np.dstack([a/PI,u])
        m.grid(film,np.dstack([x,y,z]),uv)
        for u0 in ([1] if opened else [1,-2]):
            m.tube(edge,np.stack([x[:,u0],y[:,u0],z[:,u0]],axis=1),.47,5)
        m.export('open_snack' if opened else 'snack')
    m = Shapes(lib)
    u,v = np.meshgrid(np.linspace(0,1,11),np.linspace(0,1,32))
    m.grid(film,np.dstack([-13+14*u+1.24*np.sin(v*PI*17),3.2*np.sin(PI*u)+1.2*np.sin(v*PI*4)-u*4+.48*np.cos(19*u+6*v),-13+25*v]))
    m.export('foil_tab')


def pack(lib):
    cloth = patch(6,[420,609,601,606,599,630,419,633],260,64,1.15)
    net = patch(6,[439,510,558,497,556,521,438,533],184,77,1.27)
    tape = patch(6,[577,570,596,565,604,584,582,592],128,120,.99)
    gauze = patch(6,[434,555,505,548,507,574,437,579],174,96,.92)
    fabric = lib.material('V06_Canvas',image=cloth,normal=micro_normal(cloth,amount=1.88),rough=.86,both=True)
    lining = lib.material('V06_Lining','232631',rough=.9)
    mesh = lib.material('V06_Web',image=net,normal=micro_normal(net,amount=1.6),rough=.83)
    teeth = lib.material('V06_Zipper','696b78',metal=.44,rough=.53)
    plaster = lib.material('V06_Plasters',image=gauze,rough=.79)
    paper = lib.material('V06_Sachet',image=patch(6,[524,551,542,549,552,584,534,587],94,112,.92))
    cotton = lib.material('V06_Linen',image=tape,rough=.85)
    a = np.linspace(0,2*PI,65)
    def curve(t): return np.sign(t)*np.abs(t)**.45
    def rim(u,v,h):
        return np.c_[u*curve(np.cos(a)),h+1.37*np.cos(3*a),-v*curve(np.sin(a))]
    def lid(s,t):
        return np.stack([s*(100-4*t),47+t*(93-11*s*s)+1.35*np.cos(5*s),-60-41*t+6*s*s+5*np.sin(t*PI)],-1)
    for state in ('medkit','open_medkit','used_medkit'):
        m = Shapes(lib)
        rows = [rim(*dims) for dims in [(89,55,2),(99,62,6),(102,65,14),(104,66,31),(102,64,44),
                                       (101,63,47),(97,59,48),(92,56,41),(88,54,9)]]
        m.grid(fabric,rows)
        m.box(lining,Y*7,178,111,9,16)
        # Tension welt at the foot of the pouch follows its rounded contour.
        m.tube(lining,rows[2],1.22,6)
        m.tube(lining,rows[4],2.25,8)
        m.tube(teeth,rows[5],1.16,7)
        for t in np.linspace(-78,78,37):
            z = 63*(1-(abs(t)/101)**4.44)**.225
            m.box(teeth,[t,47.8,z],1.8,3.3,1.75,.4,steps=1)
        if state=='medkit':
            m.box(fabric,Y*48.,201,127,9.,14.)
            m.tube(lining,rows[5]+Y*3.3,1.65,6)
        else:
            u,v = np.meshgrid(np.linspace(-1,1,21),np.linspace(0,1,12))
            flap = lid(u,v)
            m.grid(fabric,flap)
            m.grid(mesh,lid(u*.89,v*.43+.084)+Z*3.)
            m.tube(teeth,flap[-1],1.57,7)
            for s in np.linspace(-.95,.95,45):
                m.box(teeth,lid(s,1.)+Z,1.73,2.86,2.2,.31,Z,steps=1)
            for side in (0,-1):
                m.tube(lining,flap[:,side],2.65,8)
            m.tube(lining,lid(u[0]*.9,v[0]+.54)+Z*3.,2.3,7)
            for direction in (-1,1):
                for j in np.arange(-.88,.91,.09):
                    u0 = j+direction*np.linspace(0,.30,6)
                    v0 = np.linspace(.11,.52,6)
                    mask = np.abs(u0)<.89
                    if mask.sum()>1:
                        m.tube(lining,lid(u0[mask],v0[mask])+Z*3.5,.5,4)
            pull = lid(.81,.965)+Z*3
            m.box(teeth,pull,8,5,6,1.)
            m.tube(teeth,[pull,pull+X*8,pull+X*14-Y*3,pull+X*12-Y*7,pull+X*3-Y*3,pull],1.,6)
            for i in range(3):
                m.box(cotton,[-33+22*i,30+3*i,0],77,90,3,2,cap=paper,first=unit(X+Z*(.12*i-.13)))
            for i in range(3):
                m.box(cotton,[-28-i*3,39+i*1.3,-25+24*i],72,31,1.2,1.5,cap=plaster)
            if state=='open_medkit':
                m.cylinder(cotton,[72,34,-8],[72,34,32],15,24)
                for z in [-6,4,14,24]: m.cylinder(plaster,[72,34,z],[72,34,z+.6],15.4)
        m.export(state)
    m = Shapes(lib)
    m.cylinder(cotton,-Y*18,Y*18,14.5)
    for y in range(-15,17,4): m.cylinder(plaster,Y*y,Y*(y+.37),14.71)
    t = np.linspace(0.,5.6*PI,81)
    r = np.linspace(4.5,13.66,len(t))
    for end in (-1,1):
        m.tube(plaster,np.c_[r*np.cos(t),np.full_like(t,end*18.),r*np.sin(t)],.28,5)
    m.export('dressing')


def small_items(lib):
    m = Shapes(lib)
    white = patch(6,[107,430,127,438,124,445,105,436],128,60,1.05)
    mat = lib.material('V06_Chalk',image=white,normal=micro_normal(white,amount=2.),rough=.94)
    m.lathe(mat,Y*5,Z,[(-34,4.5),(-33.4,5),(26,4.8),(32.7,4.6),(34,3.4)],28,
            relief=lambda a,h:.12*np.sin(a*7+h*.3)-.29*np.exp(-((h-32)/3.)**2)*np.cos(3*a)**4)
    m.disk(mat,[0,5,34],Z,3.55)
    m.disk(mat,[0,5,-34],-Z,4.62)
    m.export('chalk')
    m = Shapes(lib)
    surface = patch(6,[761,443,810,435,813,474,766,479],176,136,.99)
    mat = lib.material('V06_Card',image=surface,rough=.73)
    m.box(mat,Y*2.4,90,60,.76,4.1)
    # Both broad faces of the white pass stay unprinted, as in V06f.
    # Pale laminate projects by a tenth of a millimetre around the dark core.
    laminate = lib.material('V06_Laminate','787a82',rough=.62)
    for d in (-1.,1.):
        m.box(laminate,Y*(2.4+d*.27),90.22,60.22,.17,4.18)
    m.export('card')


def build_objects(path):
    lib = Library()
    for make in (torch,umbrella,phone,folded_map,tin,usb,medicine,wrapper,pack,small_items):
        make(lib)
    timepiece(lib).export('strap_watch')
    lib.save(path)
