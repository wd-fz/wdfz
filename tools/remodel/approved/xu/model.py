"""R04 body, using absolute sheet pixels for measurements and metres for vertices."""
import pickle
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.sparse.csgraph import connected_components
from meshutil import vertex_normals, weld, adjacency
from glbio import Glb
from neckcut import clip_mesh
from smooth_face import warp_residual
from parts import boundary_loops
from eye_depth import push_eyes
from refviews import load_views
import ears
import paths

g = Glb(paths.TEMPLATE)
template = {p['material']: p for p in g.primitives()}
skin = g.doc['skins'][0]
joints = [g.doc['nodes'][j]['name'] for j in skin['joints']]
ib = g.accessor(skin['inverseBindMatrices']).reshape(-1, 4, 4)
bind = {k: np.linalg.inv(m.T)[:3, 3].astype(float) for k, m in zip(joints, ib)}
views = load_views()
f, s = views['front'], views['side']


def ease(t):
    u = np.clip(t, 0, 1)
    return u*u*(3-2*u)


def Y(row):
    return (f.base - row) / f.scale


def Z(col):
    return (col - s.cx - s.offset) / s.scale


def xyz(col, row, side):
    return np.stack(np.broadcast_arrays((f.cx+f.offset-col)/f.scale, Y(row), Z(side)), axis=-1)


def weight(p, bone):
    return np.broadcast_to(np.eye(len(joints))[joints.index(bone)], (len(p), len(joints))).copy()


def interp_weights(p, names, heights):
    w = np.zeros((len(p), len(joints)))
    for i, bone in enumerate(names):
        w[:, joints.index(bone)] = np.interp(p[:, 1], heights, np.eye(len(names))[i])
    return w


def dense(p):
    w = np.zeros((len(p['POSITION']), len(joints)))
    np.add.at(w, (np.arange(len(w))[:, None], p['JOINTS_0']), p['WEIGHTS_0'])
    return w / w.sum(1, keepdims=True)


def part(v, t, w, **extra):
    return dict(V=v, T=t.astype(int), W=w, **extra)


def join(pieces):
    offsets = np.cumsum([0]+[len(v['V']) for v in pieces])
    return part(np.vstack([p['V'] for p in pieces]), np.vstack([p['T']+o for p, o in zip(pieces, offsets)]),
                np.vstack([p['W'] for p in pieces]))


def grid(rows, cols, wrap=True):
    """Row-major. The outer surface runs from crown to floor and from -Z towards +X."""
    i, j = np.mgrid[0:rows-1, 0:cols if wrap else cols-1]
    a = (i*cols+j).ravel()
    b = (i*cols+(j+1) % cols).ravel()
    return np.vstack((np.column_stack((a,b,a+cols)), np.column_stack((b,b+cols,a+cols))))


def face(pieces):
    data = np.load('step1_face.npz')
    v, t = data['welded'], data['T']
    w = np.zeros((len(v), len(joints)))
    w[data['inv']] = dense(template['Skin'])
    n, labels = connected_components(adjacency(t, len(v)))
    for k in range(n):
        ids = labels == k
        idx = np.where(ids)[0]
        tri = np.searchsorted(idx, t[ids[t[:, 0]]])
        p = v[idx].copy()
        if len(p) < 3000:
            # The original fingers lean in underneath the skirt. Preserve their spread and move
            # both wrists out, rotating about Z so the fingertips follow the pleat at each hip.
            sign = np.sign(p[:, 0].mean())
            side = 'L' if sign > 0 else 'R'
            origin = bind['Hand'+side].copy()
            a = sign*.104
            r = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0,0,1]])
            def hand(x):
                q = (x-origin) @ r.T * np.array([.92,.92,.74]) + [sign*.195, Y(479), Z(512)]
                q[..., 0] += sign*(.006*ease((.88-q[...,1])/.065)-.005*ease((q[...,1]-.89)/.034))
                q[..., 2] += .014*ease((q[...,1]-.895)/.037)
                return q
            for name in ('Fingers', 'Hand'):
                bind[name+side] = hand(bind[name+side])
            q = hand(p)
            h = q[:,1]
            # Broaden the palm just below each cuff. Lower the spread of the thumb and
            # fingertips using the local width at the wrist rather than a fixed world pivot.
            centre = np.interp(h,[.72,.79,.86,.90],[.175,.198,.195,.193])
            widen = 1 + .183*ease((h-.741)/.087)*ease((.903-h)/.025)
            q[:,0] = sign*(centre + (np.abs(q[:,0])-centre)*widen)
            q[:,0] -= sign*(.001 if sign>0 else .005)*ease((h-.811)/.083)
            q[:,2] = -.044+(q[:,2]+.044)*(.78+.22*ease((h-.798)/.065))
            # Wrist weights through the opening match the cuff when the hand bends.
            blend = ease((h-.848)/.032)
            wrist = interp_weights(q, ['Hand'+side,'Elbow'+side], [.872,1.052])
            pieces['hand'+side] = part(q, tri, w[idx]*(1-blend[:,None])+wrist*blend[:,None])
            continue
        p -= warp_residual(p, tri)
        p = ears.align(p, tri, s, (102,132,154,169))
        p, e = push_eyes(p, data['eyes'], amount=.003)
        # The top of the blouse follows the neck. Trim the buried shoulders cleanly.
        p, tri, ww = clip_mesh(p, tri, w[idx], 1.431-p[:,1])
        neck = ease((1.468-p[:,1])/.025)
        p[:,0] += .0013*neck
        p[:,2] -= .003*neck
        # Tuck the cut edge inside the shirt, never through either shoulder.
        waist = ease((1.45-p[:,1])/.018)
        p[:,0] *= 1-waist*np.clip(1-.046/np.maximum(np.abs(p[:,0]),.001),0,1)
        p[:,2] *= 1-.14*waist
        ww = ww*(1-neck[:,None])+weight(p,'Chest')*neck[:,None]
        # Extend the clean cut into the V to close the throat in a three-quarter view.
        from parts import loop_order
        rim = min(boundary_loops(tri,len(p)),key=lambda a:p[a,1].mean())
        rim = np.asarray(loop_order(tri,rim))
        edge = p[rim].copy()
        edge[:, 1] -= .044
        edge[:, 2] = np.clip(edge[:,2]-.016,-.060,.034)
        edge[:, 0] *= .87
        ext = grid(2,len(rim))
        ext = np.concatenate((rim,np.arange(len(edge))+len(p)))[ext]
        p = np.vstack([p,edge])
        ww = np.vstack([ww,weight(edge,'Chest')])
        if np.mean((vertex_normals(p,ext)[rim][:,[0,2]]*p[rim][:,[0,2]]).sum(1)) < 0:
            ext = ext[:,::-1]
        tri = np.vstack((tri,ext))
        pieces['head'] = part(p, tri, ww)
        pieces['eyes'] = part(e, template['high-poly']['indices'], weight(e,'Head'))
        bind['Head'] = np.array([-.002, 1.529, -.019])


def legs(pieces):
    leg = template['OpaqueKnit']
    v, t, inv = weld(leg['POSITION'].astype(float), leg['indices'])
    w = np.zeros((len(v),len(joints)))
    w[inv] = dense(leg)
    from loop import loop_subdivide
    v, t, (w,) = loop_subdivide(v, t, [w])
    # Follow the nearly vertical calves on the plate, preserving original gait at the hip.
    old_x = [.122,.121,.121,.118,.111,.102,.093,.086]
    new_x = [.050,.056,.065,.069,.069,.066,.062,.086]
    y = [.068,.186,.308,.383,.450,.502,.580,.713]
    def leg_shape(v):
        x,h,z = v.T
        old = np.interp(h, y, old_x)
        new = np.interp(h, y, new_x)
        target = (np.abs(x)-old)*np.interp(h,y,[.963,.825,.842,.90,.892,.881,.815,.94])+new
        v[:,0] = np.sign(x)*np.maximum(.003,target)
        v[:,2] += np.interp(h, y, [-.001,-.006,-.004,.007,.033,.039,.027,.006])
        return v
    # The rebuilt skirt is narrower than the old overskirt. Stop the liner well
    # inside it, retaining the animated hem and the full knee ring underneath.
    v = leg_shape(v.copy())
    fade = ease((v[:,1]-.606)/.126)
    v[:,0] *= 1-.18*fade
    v[:,2] -= .024*fade
    v[:,2] *= 1-.15*fade
    v,t,w = clip_mesh(v,t,w,v[:,1]-.726)
    pieces['knit'] = part(v,t,w)
    shoes = template['shoes01']
    def shoe_shape(p):
        p = p.copy()
        p[:,0] = np.sign(p[:,0])*(.049+(np.abs(p[:,0])-.123)*.866)
        p[:,1] *= 1.245
        p[:,1] += .009*ease((-.025-p[:,2])/.087)*ease(p[:,1]/.035)
        p[:,0] *= 1-.108*ease((-.028-p[:,2])/.116)
        p[:,2] += .003
        p[:,2] *= 1.027
        return p
    v, t, inv = weld(shoes['POSITION'].astype(float), shoes['indices'])
    w = np.zeros((len(v),len(joints)))
    w[inv] = dense(shoes)
    pieces['shoes'] = part(shoe_shape(v),t,w)
    for side in 'LR':
        for bone in ('Foot','Toe','Knee'):
            name = bone+side
            bind[name] = (leg_shape if bone=='Knee' else shoe_shape)(bind[name][None].copy())[0]


def pleats(pieces):
    # Keep all 36 animated cloth controls and the turned-under hem. The 13 rings have a
    # nonmonotone vertical order: first the lining goes down, then the outside comes up.
    src = template['PleatedTwill']
    v,t,inv = weld(src['POSITION'].astype(float), src['indices'])
    w = np.zeros((len(v),len(joints)))
    w[inv] = dense(src)
    x, h, z = v.T.copy()
    a = np.arctan2(x/.237,-z/.174)
    y = [.51527,.52866,.595,.712,.81,.89,.933,.951]
    hem = ease((.708-h)/.185)
    v[:,1] = Y(np.interp(h,y,[652,645,592,522,473,427,409,398]) - 11*hem*np.sin(a)**2)
    # Keep the folded return, with a slight inset in the troughs of the pleats.
    v[:,0] = x*np.interp(h,y,[.827,.827,.814,.801,.84,.844,.78,.76])
    v[:,2] = z*np.interp(h,y,[.926,.921,.911,.881,.881,.814,.796,.781])
    v[:,2] += np.interp(h,y,[-.018,-.018,-.021,-.023,-.027,-.036,-.037,-.037])
    pleat = .0029*np.sin(24*a+.4)*(.30+hem*.70)
    v[:,0] += np.sin(a)*pleat
    v[:,2] -= np.cos(a)*pleat
    pieces['skirt'] = part(v,t,w)


def loft(profile, n, rings, power=1., indent=None):
    """Interpolate the cross-sections measured on front and side. Each row gives height in
    pixels, centre column, half-width, anterior and posterior depth in side-panel pixels."""
    profile = np.array(profile,float)
    u = np.linspace(0,len(profile)-1,rings)
    y,x,r,lo,hi = PchipInterpolator(np.arange(len(profile)),profile)(u).T
    a = np.arange(n)*2*np.pi/n
    X = np.sign(np.sin(a))*np.abs(np.sin(a))**power
    Z = np.sign(np.cos(a))*np.abs(np.cos(a))**power
    xx = x[:,None]-r[:,None]*X
    zz = .5*(lo+hi)[:,None]-.5*(hi-lo)[:,None]*Z
    yy = y[:,None]+a*0
    if indent:
        xx,yy,zz = indent(xx,yy,zz,a[None,:])
    return xyz(xx,yy,zz).reshape(-1,3), grid(rings,n)


def shirt(pieces):
    # The knitted vest is widest across the shoulders, narrows at the armscyes and
    # stands away from the waistband. The sleeves are separate so that a lifted arm
    # doesn't drag the ribbed hem into the skirt.
    def shape(x,y,z,a):
        fold = np.sin(a*13 + y*.018)*np.sin(a*4-y*.077)
        strength = .7+1.4*ease((y-256)/85)*ease((392-y)/24)
        neckline = 20*np.maximum(np.cos(a),0)**2.5 * np.clip((209-y)/36,0,1)
        return x-strength*np.sin(a)*fold, y+(.8*fold+3*np.cos(a))*ease((y-380)/40)+neckline, z-strength*np.cos(a)*fold
    profile = [(173,193,27,506,563),(178,193,30,503,565),(184,193,39,500,566),
               (188,193,49,498,568),(194,193,68,496,571),(201,193,84,491,574),
               (208,193,85,490,577),(218,193,83,488,579),(235,193,79,481,581),
               (257,193,74,466,583),(278,193,72,457,583),(308,192,70,454,583),
               (334,192,69,451,583),(358,192,71,447,581),(373,191,74,442,572),
               (382,191,72,444,568),(388,191,70,448,571),(394,191,70,449,574),
               (413,191,76,449,575),(419,191,77,448,576),(421,191,76,449,575),
               (420,191,72,452,572)]
    v,t = loft(profile,64,50,.915,shape)
    w = interp_weights(v,['Hips','Spine','Chest'],[.985,1.087,1.322])
    pieces['vest'] = part(v,t,w)
    profile = [(201,112,1,531,546),(204,112,11,525,551),(215,112,15,517,562),
               (232,108,17,513,568),(256,106,19,510,569),(285,103,20,510,566),
               (318,100,21,507,561),(338,99,23,507,560),(351,99,21,505,561),
               (365,96,23,507,559),(374,94,22,510,559),(388,92,22,504,556),
               (411,90,22,503,551),(435,87,21,497,545),(452,86,18,498,541),
               (457,86,15,499,538),(460,86,16,498,537),(483,84,16,492,531),
               (489,84,16,491,529),(490,84,15,492,528),(489,84,12,495,525)]
    def puff(x,y,z,a):
        f = .7*np.cos(8*a+.03*y)+1.2*np.sin(6*a-.14*y)*np.sin(.055*y)
        f *= ease((y-205)/18)*ease((460-y)/8)
        return x-f*np.sin(a),y-f*.80 + np.cos(a)*3*ease((y-427)/37),z-f*np.cos(a)
    v, t = loft(profile,32,45,.97,puff)
    for sign, side in ((1,'L'),(-1,'R')):
        q = v*[sign,1,1]
        q[:,0] -= sign*(.002 if sign>0 else .0085)*ease((1.154-q[:,1])/.22)
        ww = interp_weights(q, ['Hand'+side,'Elbow'+side,'Arm'+side,'Clavicle'+side],
                             [.872,1.052,1.195,1.47])
        top = ease((q[:,1]-1.317)/.08)
        ww = ww * (1-top[:,None]) + weight(q,'Chest') * top[:,None]
        pieces['sleeve'+side] = part(q,t if sign==1 else t[:,::-1],ww)
        bind['Elbow'+side] = [sign*.174,Y(356),Z(533)]
    # Close the V at the throat with a folded white blouse collar.
    a = np.linspace(.19,2*np.pi-.19,64)
    col = []
    for r, row, rise in ((26,192,9),(27,179,9),(28,170,19),(29,169,20),
                         (32,173,21),(35,187,18),(35,189,20),(34,188,21)):
        front = np.maximum(np.cos(a),0)**2.7
        col.append(xyz(193-r*np.sin(a),row+rise*front+5*front**5,533-(r+2)*np.cos(a)-5*front))
    v = np.vstack(col)
    pieces['collar'] = part(v,grid(len(col),len(a),False),weight(v,'Chest'))


def assemble():
    pieces = {}
    face(pieces)
    shirt(pieces)
    legs(pieces)
    pleats(pieces)
    import bob
    bob.hair(pieces)
    for k,p in pieces.items():
        print(k, len(p['V']),len(p['T']),p['V'].min(0).round(4),p['V'].max(0).round(4))
        assert np.allclose(p['W'].sum(1),1)
    with open('mesh.pkl','wb') as fp:
        pickle.dump((pieces,bind), fp)


def write():
    from boy import export_glb
    with open('paint.pkl','rb') as fp:
        pieces, positions = pickle.load(fp)
    print('bytes', export_glb.build(pieces,positions,'xu_r04.glb',tex_quality=94))
