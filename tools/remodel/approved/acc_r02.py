"""R02's accessories: the glasses (a thin metal frame) and the canvas bag on its crossbody strap.

Glasses: the frame is the largest dark-line component around the eyes (a black-hat filter). It is painted
out of the panels, so the face is baked without it, and modelled from its outline in the close-up.
Bag and strap: found by their colour. The silhouette fit and the body bake leave those pixels out; the bag
is baked from them on its own small atlas, and the strap takes a strip straightened out of the close-up."""
import os, json
import numpy as np
import cv2
from PIL import Image
from scipy import ndimage
import paths

WORK = paths.WORK
CACHE = {}


def _u8(img):
    return np.clip(np.round(img * 255), 0, 255).astype(np.uint8)


def _landmarks(name):
    p = os.path.join(WORK, 'face_landmarks.json')
    if not os.path.exists(p):
        return None
    lm = json.load(open(p))
    return np.array(lm[name]) if name in lm else None


def _eyes(lm):
    """Centres of the two eyes (image left, image right) and their distance, from MediaPipe landmarks."""
    a = (lm[33, :2] + lm[133, :2]) / 2
    b = (lm[362, :2] + lm[263, :2]) / 2
    return a, b, float(np.linalg.norm(b - a))


def _largest(mask, min_size=30):
    lab, n = ndimage.label(mask, structure=np.ones((3, 3)))
    if n == 0:
        return np.zeros_like(mask)
    sizes = ndimage.sum(mask, lab, range(1, n + 1))
    k = int(np.argmax(sizes)) + 1
    return (lab == k) if sizes[k - 1] >= min_size else np.zeros_like(mask)


def frame_mask(name, img):
    """Pixels of the glasses frame in a panel (close-up, front or side); empty where it is not found."""
    if name in CACHE:
        return CACHE[name]
    g = cv2.cvtColor(_u8(img), cv2.COLOR_RGB2GRAY)
    h, w = g.shape
    band = np.zeros((h, w), bool)
    if name in ('close', 'front'):
        lm = _landmarks(name)
        if lm is None:
            return np.zeros((h, w), bool)
        a, b, D = _eyes(lm)
        r0 = int(min(a[1], b[1]) - 0.42 * D); r1 = int(max(a[1], b[1]) + 0.42 * D)
        c0 = int(min(a[0], b[0]) - 0.80 * D); c1 = int(max(a[0], b[0]) + 0.80 * D)
        band[max(r0, 0):r1, max(c0, 0):c1] = True
        k = 13 if name == 'close' else 5
        thr = 34 if name == 'close' else 16
    elif name == 'side':
        lm = _landmarks('front')
        if lm is None:
            return np.zeros((h, w), bool)
        reg = json.load(open(os.path.join(WORK, 'registration.json')))
        f, s = reg['front'], reg['side']
        a, b, D = _eyes(lm)
        eye_y = (f['bottom'] + 1 - (a[1] + b[1]) / 2) / f['scale']           # metres
        row = s['bottom'] + 1 - eye_y * s['scale']
        person = np.where(_side_mask()[int(row)])[0]
        front_col = person.min()                                              # the face's front at eye level
        band[int(row - 0.016 * s['scale']):int(row + 0.016 * s['scale']),
             int(front_col):int(front_col + 0.11 * s['scale'])] = True
        k, thr = 5, 16
    else:
        return np.zeros((h, w), bool)
    bh = cv2.morphologyEx(g, cv2.MORPH_BLACKHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    m = _largest((bh > thr) & band)
    CACHE[name] = m
    return m


def _side_mask():
    m1 = np.asarray(Image.open(os.path.join(WORK, 'mask_isnet-general-use_side.png'))).astype(np.float32) / 255
    m2 = np.asarray(Image.open(os.path.join(WORK, 'mask_u2net_human_seg_side.png'))).astype(np.float32) / 255
    return (0.6 * m1 + 0.4 * m2) > 0.5


def _proj_mask(name):
    p = os.path.join(WORK, f'glasses_proj_{name}.png')
    return (np.asarray(Image.open(p)) > 0) if os.path.exists(p) else None


def clean(name, img):
    """The panel with the glasses frame painted over (cached in the work folder, with the mask). Once the
    frame is modelled (step3c), the front and side panels also lose what lies along its projection there:
    the dark-line filter alone misses parts of the rims and of the temple in those small panels."""
    pm = _proj_mask(name) if name in ('front', 'side') else None
    tag = '_g' if pm is not None else ''
    path = os.path.join(WORK, f'clean_{name}{tag}.png')
    if os.path.exists(path):
        return np.asarray(Image.open(path).convert('RGB')).astype(np.float32) / 255
    m = frame_mask(name, img)
    u8 = _u8(img)
    if pm is not None:
        g = cv2.cvtColor(u8, cv2.COLOR_RGB2GRAY)
        bh = cv2.morphologyEx(g, cv2.MORPH_BLACKHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
        if name == 'front':        # the frame was modelled from the close-up through the face fit: it lines up here
            m = m | ndimage.binary_dilation(pm, iterations=1)
        else:                      # the profile only roughly: take the dark line near the temple's projection too,
            cols = np.where(pm.any(0))[0]      # but not around the eye, at the front of the frame
            behind = np.zeros_like(pm); behind[:, cols.min() + 14:] = True
            m = m | ndimage.binary_dilation(pm, iterations=2) | (ndimage.binary_dilation(pm, iterations=5) & (bh > 16) & behind)
    if m.any():
        grow = 3 if name == 'close' else 1
        hole = ndimage.binary_dilation(m, iterations=grow)
        u8 = cv2.inpaint(u8, hole.astype(np.uint8), 5 if name == 'close' else 3, cv2.INPAINT_TELEA)
        Image.fromarray((hole * 255).astype(np.uint8)).save(os.path.join(WORK, f'glasses_mask_{name}{tag}.png'))
    if _landmarks('close') is not None:      # cache only once the landmarks exist
        Image.fromarray(u8).save(path)
    return u8.astype(np.float32) / 255


# ---------- bag and strap by colour
def mask(view):
    """Bag and strap pixels of a panel: olive canvas hue, below the collar."""
    key = 'acc_' + view.name
    if key in CACHE:
        return CACHE[key]
    hsv = cv2.cvtColor(_u8(view.image), cv2.COLOR_RGB2HSV).astype(int)
    m = (hsv[..., 0] >= 12) & (hsv[..., 0] <= 26) & (hsv[..., 1] >= 38) & (hsv[..., 2] >= 30) & (hsv[..., 2] <= 170)
    m &= view.mask
    m[:paths.CFG['acc_top'][view.name]] = False
    m = ndimage.binary_opening(m, iterations=1)
    lab, n = ndimage.label(m)
    sizes = ndimage.sum(m, lab, range(1, n + 1))
    m = np.isin(lab, 1 + np.where(sizes > 150)[0])
    m = ndimage.binary_closing(m, iterations=2)
    m = ndimage.binary_dilation(m, iterations=2)
    CACHE[key] = m
    return m


# ---------- geometry
BAG = dict(theta=30.0, c=(-0.154, 0.89, 0.126), W=0.18, D=0.05, H=0.21, gap=0.006)
STRAP_W = 0.032          # metres; the strap reads about 18 px wide across its run in the front and back panels
OFF = 0.0035             # strap above the jacket


def _raw(name):
    from refviews import SHEET
    a, b = paths.PANELS[name]
    return np.asarray(Image.open(SHEET).convert('RGB').crop((a, 0, b + 1, 1024))).astype(np.float32) / 255


def _joints():
    from glbio import Glb
    g = Glb(paths.TEMPLATE)
    return [g.doc['nodes'][j]['name'] for j in g.doc['skins'][0]['joints']]


def _cast(mesh, O, D):
    """First hit of each ray (nan where it misses) and the face normal there, turned toward the ray origin."""
    loc, ri, ti = mesh.ray.intersects_location(O, D, multiple_hits=True)
    P = np.full((len(O), 3), np.nan); N = np.zeros((len(O), 3))
    if len(ri):
        dist = ((loc - O[ri]) * D[ri]).sum(1)
        order = np.lexsort((dist, ri))
        ri, loc, ti = ri[order], loc[order], ti[order]
        first = np.r_[True, ri[1:] != ri[:-1]]
        P[ri[first]] = loc[first]
        n = mesh.face_normals[ti[first]]
        n *= np.where((n * D[ri[first]]).sum(1) > 0, -1.0, 1.0)[:, None]
        N[ri[first]] = n
    return P, N


def _close_to_metric(close, xy):
    """Close-up pixels -> metric (X, Y) through the face similarity onto the front panel."""
    f = close.front
    uv = close.s * (xy @ close.R.T) + close.t
    return np.column_stack([-(uv[:, 0] - f.cx) / f.scale, (f.base - uv[:, 1]) / f.scale])


def _orient(V, T, spine):
    """Turn every triangle of a thin tube so it faces away from its spine."""
    from scipy.spatial import cKDTree
    c = V[T].mean(1)
    _, k = cKDTree(spine).query(c)
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    T = T.copy()
    flip = (n * (c - spine[k])).sum(1) < 0
    T[flip] = T[flip][:, ::-1]
    return T


def _band(rings):
    """Close a list of k rings (each N x 3, same N) into a tube of quads: ring i joins ring (i + 1) % k."""
    k, N = len(rings), len(rings[0])
    V = np.vstack(rings); T = []
    for r in range(k):
        a, b = r * N, ((r + 1) % k) * N
        for i in range(N):
            j = (i + 1) % N
            T += [(a + i, b + i, b + j), (a + i, b + j, a + j)]
    return V, np.array(T)


def _tube(path, w, h, up):
    """Rectangular tube (w across, h along `up`) along a path, with end caps."""
    n = len(path)
    t = np.gradient(path, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True)
    side = np.cross(t, up); side /= np.linalg.norm(side, axis=1, keepdims=True)
    upv = np.cross(side, t)
    V = np.vstack([path + side * (cx * w / 2) + upv * (cy * h / 2) for cx, cy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    T = []
    for c in range(4):
        a, b = c * n, ((c + 1) % 4) * n
        for k in range(n - 1):
            T += [(a + k, b + k, b + k + 1), (a + k, b + k + 1, a + k + 1)]
    for k in (0, n - 1):
        q = [c * n + k for c in range(4)]
        T += [(q[0], q[1], q[2]), (q[0], q[2], q[3])]
    return V, np.array(T)


def _superellipse(a, r, at):
    """Fit r(a) = (|cos(a - t)/w|^p + |sin(a - t)/h|^p)^(-1/p) to traced radii; evaluate at `at`."""
    from scipy.optimize import least_squares

    def model(q, a):
        w, h, p, t = q
        return (np.abs(np.cos(a - t) / w) ** p + np.abs(np.sin(a - t) / h) ** p) ** (-1.0 / p)

    q0 = [np.percentile(r, 80), np.percentile(r, 30), 4.0, 0.0]
    res = least_squares(lambda q: model(q, a) - r, q0, loss='soft_l1', f_scale=1.5,
                        bounds=([1, 1, 2.0, -0.2], [400, 400, 10.0, 0.2]))
    return model(res.x, at)


def glasses(close, head_mesh):
    """The frame: two rims from the close-up outline, a bridge, and temples along the head back to the ears.
    Every rim vertex stays at least 3 mm in front of the face behind it."""
    m = frame_mask('close', _raw('close'))
    filled = ndimage.binary_fill_holes(m)
    lab, n = ndimage.label(filled & ~m)
    sizes = ndimage.sum(np.ones_like(lab), lab, range(1, n + 1))
    lenses = sorted((1 + np.argsort(sizes)[-2:]).tolist(), key=lambda k: ndimage.center_of_mass(lab == k)[1])
    N = 72
    ang = np.linspace(0, 2 * np.pi, N, endpoint=False)
    outlines = []
    for k in lenses:
        cy, cx = ndimage.center_of_mass(lab == k)
        r_in = np.full(N, np.nan); r_out = np.zeros(N)
        for i, a in enumerate(ang):
            d = np.array([np.cos(a), np.sin(a)])
            r, hit = 0.0, None
            while r < 260:
                x, y = int(round(cx + d[0] * r)), int(round(cy + d[1] * r))
                if not (0 <= y < m.shape[0] and 0 <= x < m.shape[1]):
                    break
                if hit is None and m[y, x]:
                    hit = r
                elif hit is not None and not m[y, x]:
                    break
                r += 0.5
            if hit is not None:
                r_in[i] = hit
            r_out[i] = r
        ok = ~np.isnan(r_in)
        # a thin metal frame, as even as in the photo (the median skips the bridge and hinge runs)
        width = 0.75 * np.median(np.clip(r_out[ok] - r_in[ok], 3.0, 9.0))
        # the traced outline wobbles where the frame's edge is soft and dents where a nose pad sits inside the
        # rim: the lens is a rounded rectangle (a superellipse), fitted with a robust loss
        r_in = _superellipse(ang[ok], r_in[ok], ang)
        inner = np.column_stack([cx + np.cos(ang) * (r_in - 0.5), cy + np.sin(ang) * (r_in - 0.5)])
        outer = np.column_stack([cx + np.cos(ang) * (r_in + width), cy + np.sin(ang) * (r_in + width)])
        outlines.append((_close_to_metric(close, inner), _close_to_metric(close, outer)))
    allxy = np.vstack([np.vstack(o) for o in outlines])
    xc = allxy[:, 0].mean()
    depth = 0.0024

    def face_z(xy):
        O = np.column_stack([xy, np.full(len(xy), -1.0)])
        P, _ = _cast(head_mesh, O, np.tile([0, 0, 1.0], (len(xy), 1)))
        return P[:, 2]

    # the lens plane: just in front of the most forward point of the face inside both rims, wrapping back
    # toward the hinges like the frame in the profile
    inside_pts = []
    for inner, _ in outlines:
        c = inner.mean(0)
        for s in (0.2, 0.5, 0.8, 1.0):
            inside_pts.append(c + (inner - c) * s)
    zf_in = face_z(np.vstack(inside_pts))
    z0 = np.nanmin(zf_in) - 0.003 - depth
    wrap = lambda x: 1.8 * (x - xc) ** 2
    Vs, Ts, spines, off = [], [], [], 0
    rims = []
    for inner, outer in outlines:
        zfront = []
        for o in (inner, outer):
            behind = face_z(o)
            z = np.minimum(z0 + wrap(o[:, 0]), np.nan_to_num(behind, nan=np.inf) - 0.003 - depth)
            zfront.append(ndimage.gaussian_filter1d(z, 2.0, mode='wrap'))
        zfront = np.minimum(zfront[0], zfront[1])          # inner and outer edge at the same depth: a flat rim
        ring = [np.column_stack([inner, zfront]), np.column_stack([outer, zfront]),
                np.column_stack([outer, zfront + depth]), np.column_stack([inner, zfront + depth])]
        V, T = _band(ring)
        spine = np.column_stack([(inner + outer) / 2, zfront + depth / 2])
        Vs.append(V); Ts.append(_orient(V, T, spine) + off); spines.append(spine); off += len(V)
        rims.append((inner, outer, zfront))
    # bridge: from the inner top of one rim to the other, arched a little, in front of the nose
    (iL, oL, zL), (iR, oR, zR) = rims
    def inner_top(o, z, toward):
        cand = np.where(o[:, 1] > np.percentile(o[:, 1], 70))[0]
        k = cand[np.argmin(np.abs(o[cand, 0] - toward))]
        return np.array([o[k, 0], o[k, 1] - 0.0015, z[k] + depth / 2])
    pa, pb = inner_top(oL, zL, xc), inner_top(oR, zR, xc)
    t = np.linspace(0, 1, 11)
    br = pa[None] * (1 - t[:, None]) + pb[None] * t[:, None]
    br[:, 1] += 0.0025 * np.sin(np.pi * t)
    nose = face_z(br[:, :2])
    br[:, 2] = np.minimum(br[:, 2], np.nan_to_num(nose, nan=np.inf) - 0.0035)
    V, T = _tube(br, 0.0018, 0.0026, np.array([0, 0, -1.0]))
    Vs.append(V); Ts.append(_orient(V, T, br) + off); spines.append(br); off += len(V)
    # temples: from the hinge (the rim's outermost upper point) straight back, kept outside the head
    for inner, outer, zfront in rims:
        upper = np.where(outer[:, 1] > np.median(outer[:, 1]))[0]
        k = upper[np.argmax(np.abs(outer[upper, 0] - xc))]
        side = 1.0 if outer[k, 0] > xc else -1.0
        h = np.array([outer[k, 0], outer[k, 1] - 0.002, zfront[k] + depth / 2])
        zz = np.linspace(h[2], h[2] + 0.105, 28)
        yy = h[1] - 0.008 * ((zz - h[2]) / 0.105) ** 1.5
        O = np.column_stack([np.full(len(zz), 0.4 * side), yy, zz])
        S, _ = _cast(head_mesh, O, np.tile([-side, 0, 0], (len(zz), 1)))
        xs = np.abs(S[:, 0])
        xs_ok = np.where(np.isnan(xs), 0.0, xs)
        x_end = np.nanmax(xs[-10:]) + 0.0025 if np.isfinite(xs[-10:]).any() else abs(h[0])
        xline = abs(h[0]) + (x_end - abs(h[0])) * np.clip((zz - h[2]) / 0.03, 0, 1)
        xt = ndimage.gaussian_filter1d(np.maximum(xline, xs_ok + 0.0025), 1.0, mode='nearest')
        xt[0] = abs(h[0])
        path = np.column_stack([side * xt, yy, zz])
        V, T = _tube(path, 0.0015, 0.0034, np.array([0, 1.0, 0]))
        Vs.append(V); Ts.append(_orient(V, T, path) + off); spines.append(path); off += len(V)
    V = np.vstack(Vs); T = np.vstack(Ts)
    print('glasses: verts', len(V), 'lens plane z', round(z0, 4), 'width', round(np.ptp(V[:, 0]), 4))
    return V, T


def _project_glasses(views, V, T, head_V, head_T):
    """Where the modelled frame lands in the front and side panels (hidden parts left out); saved for clean()."""
    import cv2
    from bake import view_depth
    for name in ('front', 'side'):
        view = views[name]
        zb, sub = view_depth(view, head_V, head_T)
        uv, d = view.project(V)
        S = 4
        canvas = np.zeros((view.h * S, view.w * S), np.uint8)
        for tri in T:
            c_uv = uv[tri].mean(0); c_d = d[tri].mean()
            ix = int(np.clip(c_uv[0] * sub, 0, view.w * sub - 1)); iy = int(np.clip(c_uv[1] * sub, 0, view.h * sub - 1))
            if c_d > zb[iy, ix] + 0.004:
                continue
            cv2.fillConvexPoly(canvas, np.round(uv[tri] * S).astype(np.int32), 255)
        m = cv2.resize(canvas, (view.w, view.h), interpolation=cv2.INTER_AREA) > 40
        Image.fromarray((m * 255).astype(np.uint8)).save(os.path.join(WORK, f'glasses_proj_{name}.png'))
        # the panel cleaned along an earlier projection is out of date now: clean() makes it again
        for old in (f'clean_{name}_g.png', f'glasses_mask_{name}_g.png'):
            if os.path.exists(os.path.join(WORK, old)):
                os.remove(os.path.join(WORK, old))
        print('glasses in', name, 'panel: px', int(m.sum()))


def _centreline(view, rows, flip_x):
    """Strap centre per panel row, following the run nearest the previous rows."""
    m = mask(view)
    pts, prev = [], None
    for r in rows:
        cols = np.where(m[r])[0]
        if len(cols) == 0:
            continue
        cuts = np.where(np.diff(cols) > 1)[0]
        runs = np.split(cols, cuts + 1)
        cent = np.array([0.5 * (a[0] + a[-1]) for a in runs])
        wid = np.array([a[-1] - a[0] + 1 for a in runs])
        if prev is None:
            k = int(np.argmax(wid))
        else:
            guess = prev[-1] + (prev[-1] - prev[-2] if len(prev) > 1 else 0)
            k = int(np.argmin(np.abs(cent - guess)))
            if abs(cent[k] - guess) > 12:
                continue
        prev = (prev or []) + [cent[k]]
        X = (view.cx - cent[k]) / view.scale if flip_x else (cent[k] - view.cx) / view.scale
        pts.append((X, (view.base - r) / view.scale))
    P = np.array(pts)
    # a straight band: smooth the centres along the rows
    P[:, 0] = ndimage.gaussian_filter1d(P[:, 0], 2.0, mode='nearest')
    return P


def _bag_frame():
    th = np.radians(BAG['theta'])
    n = np.array([-np.cos(th), 0, np.sin(th)])      # outward face (the flap)
    w = np.array([np.sin(th), 0, np.cos(th)])       # across the bag, front to back
    return n, w


def bag(body_pts):
    """Canvas bag: a rounded box behind the left hip, its face turned 30 degrees from the side toward the back
    (the side panel shows it 0.2 m wide, the back panel 0.12 m), moved out along its face normal until it
    clears the trousers, the jacket and the left hand by 6 mm. Weighted to Hips like the old bag."""
    n, w = _bag_frame()
    c = np.array(BAG['c'], float)
    W, D, H, gap = BAG['W'], BAG['D'], BAG['H'], BAG['gap']
    q = body_pts - c
    a, b, y = q @ w, q @ n, q[:, 1]
    near = (np.abs(a) < W / 2 + gap) & (np.abs(y) < H / 2 + gap)
    inner = near & (b < D / 2 + gap)
    shift = max(0.0, float((b[inner] + D / 2 + gap).max())) if inner.any() else 0.0
    c = c + n * shift
    print('bag: moved out', round(shift, 4), 'centre', c.round(3))
    r, seg = 0.012, 4
    corners = [(W / 2 - r, D / 2 - r, 0.0), (-(W / 2 - r), D / 2 - r, np.pi / 2), (-(W / 2 - r), -(D / 2 - r), np.pi), (W / 2 - r, -(D / 2 - r), 1.5 * np.pi)]
    ring2 = []
    for ca, cb, a0 in corners:
        for s in range(seg + 1):
            t = a0 + s * (np.pi / 2) / seg
            ring2.append((ca + r * np.cos(t), cb + r * np.sin(t)))
    ring2 = np.array(ring2)
    ys = np.linspace(-H / 2, H / 2, 9)
    rings = []
    for yv in ys:
        taper = 1.0 - 0.06 * np.clip((yv - H / 4) / (H / 4), 0, 1)       # the flap's top is a little narrower
        P = c[None] + ring2[:, 0:1] * taper * w[None] + ring2[:, 1:2] * n[None] + np.array([0, yv, 0])[None]
        rings.append(P)
    K = len(ring2)
    V = np.vstack(rings); T = []
    for i in range(len(ys) - 1):
        a0, b0 = i * K, (i + 1) * K
        for k in range(K):
            k2 = (k + 1) % K
            T += [(a0 + k, b0 + k, b0 + k2), (a0 + k, b0 + k2, a0 + k2)]
    for i, sgn in ((0, -1), (len(ys) - 1, 1)):
        ci = len(V); V = np.vstack([V, (c + np.array([0, sgn * H / 2, 0]))[None]])
        for k in range(K):
            T.append((i * K + k, i * K + (k + 1) % K, ci))
    V = np.asarray(V); T = np.array(T)
    cen = np.vstack([c + np.array([0, yv, 0]) for yv in np.linspace(-H / 2 + 0.02, H / 2 - 0.02, 20)])
    T = _orient(V, T, cen)
    ends = {'front': c - w * (W / 2 - 0.006) + np.array([0, H / 2 - 0.004, 0]),
            'back': c + w * (W / 2 - 0.006) * (1 - 0.06) + np.array([0, H / 2 - 0.004, 0])}
    return V, T, c, ends


def strap(views, body, Wbody, Pbody, ends, hips):
    """The strap: from the bag's front end, up the chest along the front panel's line, over the right
    shoulder, down the back along the back panel's line, to the bag's back end; laid 3.5 mm above the clothes."""
    import trimesh
    from scipy.spatial import cKDTree
    fv, bv = views['front'], views['back']
    top_y = BAG['c'][1] + BAG['H'] / 2
    rows_f = np.arange(222, int(fv.base - (top_y + 0.025) * fv.scale), 3)
    rows_b = np.arange(186, int(bv.base - (top_y + 0.04) * bv.scale), 3)
    F = _centreline(fv, rows_f, flip_x=True)      # top to bottom
    B = _centreline(bv, rows_b, flip_x=False)
    Pf, Nf = _cast(body, np.column_stack([F, np.full(len(F), -1.0)]), np.tile([0, 0, 1.0], (len(F), 1)))
    Pb, Nb = _cast(body, np.column_stack([B, np.full(len(B), 1.0)]), np.tile([0, 0, -1.0], (len(B), 1)))
    okf = ~np.isnan(Pf[:, 0]); okb = ~np.isnan(Pb[:, 0])
    Pf, Pb = Pf[okf], Pb[okb]
    # over the shoulder: rays toward an axis under the shoulder top, sweeping from the front point to the back one
    A = np.array([0.5 * (Pf[0, 0] + Pb[0, 0]), min(Pf[0, 1], Pb[0, 1]) - 0.07, 0.5 * (Pf[0, 2] + Pb[0, 2])])
    phi = lambda p: np.arctan2(p[1] - A[1], -(p[2] - A[2]))
    p0, p1 = phi(Pf[0]), phi(Pb[0])
    ts = np.linspace(0, 1, 16)[1:-1]
    sh = []
    for t in ts:
        f = p0 + (p1 - p0) * t
        d = np.array([0, np.sin(f), -np.cos(f)])
        o = A + d * 0.4; o[0] = Pf[0, 0] + (Pb[0, 0] - Pf[0, 0]) * t
        P_, _ = _cast(body, o[None], -d[None])
        if not np.isnan(P_[0, 0]):
            sh.append(P_[0])
    path = np.vstack([ends['front'][None], Pf[::-1], np.array(sh), Pb, ends['back'][None]])
    # resample by length, then smooth and keep clear of the clothes (the ends stay on the bag)
    def resample(P, step=0.008):
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        s = np.linspace(0, L[-1], max(int(L[-1] / step), 8))
        return np.column_stack([np.interp(s, L, P[:, k]) for k in range(3)])
    path = resample(path)
    pq = trimesh.proximity.ProximityQuery(body)
    for it in range(4):
        sm = ndimage.gaussian_filter1d(path, 2.5, axis=0, mode='nearest')
        sm[:2] = path[:2]; sm[-2:] = path[-2:]
        cp, dist, tid = pq.on_surface(sm)
        nrm = body.face_normals[tid]
        side = ((sm - cp) * nrm).sum(1)
        lift = np.where(side < OFF, OFF - side, 0.0)
        lift[:2] = 0; lift[-2:] = 0
        path = sm + nrm * lift[:, None]
    cp, dist, tid = pq.on_surface(path)
    nrm = body.face_normals[tid]
    # the free run near the bag faces outward from the bag's middle instead
    n_bag, _ = _bag_frame()
    free = np.clip((dist - 0.006) / 0.02, 0, 1)
    nrm = nrm * (1 - free[:, None]) + n_bag[None] * free[:, None]
    nrm = ndimage.gaussian_filter1d(nrm, 2.0, axis=0, mode='nearest')
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    from parts import ribbon
    P, T, UV, L = ribbon(path, nrm, width=STRAP_W)
    # weights: the nearest clothes vertex; toward the bag, Hips
    _, k = cKDTree(Pbody).query(P)
    Wt = Wbody[k].copy()
    m = len(path)
    dl = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    to_end = np.minimum(dl, dl[-1] - dl)
    hb = np.clip(1 - to_end / 0.10, 0, 1) * np.clip(free * 2, 0, 1)
    hb = np.concatenate([hb, hb])
    Wt *= (1 - hb)[:, None]; Wt[:, hips] += hb
    print('strap: length', round(L, 3), 'points', m)
    return P, T, UV, L, Wt


def build(parts, jk, neck, Pc, Tc, tree):
    import trimesh
    from refviews import load_views
    from bake import Close
    views = load_views()
    jn = _joints()
    NJ = parts['head']['W'].shape[1]
    hj, hips = jn.index('Head'), jn.index('Hips')
    head_mesh = trimesh.Trimesh(parts['head']['V'], parts['head']['T'], process=False)
    # glasses
    V, T = glasses(Close(views['front']), head_mesh)
    W = np.zeros((len(V), NJ)); W[:, hj] = 1.0
    parts['glasses'] = dict(V=V, T=T, W=W, occlude=False)
    _project_glasses(views, V, T, parts['head']['V'], parts['head']['T'])
    # bag
    body_names = [k for k in ('trousers', 'jacket', 'handR', 'handL') if k in parts]
    pts = np.vstack([parts[k]['V'] for k in body_names])
    Vb, Tb, c, ends = bag(pts)
    Wb = np.zeros((len(Vb), NJ)); Wb[:, hips] = 1.0
    parts['bag'] = dict(V=Vb, T=Tb, W=Wb, acc=True)
    # strap on the jacket's body (not the sleeves: it passes between the left arm and the side, hidden by the
    # arm as in the side panel), the collar and the trousers
    jkt = parts['jacket']
    armw = jkt['W'][:, [jn.index(n) for n in jn if n.startswith(('Arm', 'Elbow', 'Hand', 'Fingers'))]].sum(1)
    torso_T = jkt['T'][(armw[jkt['T']] < 0.5).all(1)]
    cl = [dict(V=jkt['V'], T=torso_T, W=jkt['W']), parts['collar'], parts['trousers']]
    Vc = np.vstack([p['V'] for p in cl]); Wc = np.vstack([p['W'] for p in cl])
    Tcat, o = [], 0
    for p in cl:
        Tcat.append(p['T'] + o); o += len(p['V'])
    body = trimesh.Trimesh(Vc, np.vstack(Tcat), process=False)
    Ps, Ts, UVs, Ls, Ws = strap(views, body, Wc, Vc, ends, hips)
    parts['strap'] = dict(V=Ps, T=Ts, W=Ws, UV=UVs, length=Ls)


# the bag gets its own small atlas, baked from its pixels only (step4)
ATLASES = {'bag': (['bag'], {}, 1024)}


# ---------- textures
def frame_colour():
    img = _raw('close')
    m = ndimage.binary_erosion(frame_mask('close', img), iterations=1)
    return np.median(img[m], 0)


def strap_texture():
    """Straighten the strap of the close-up (its colour mask, along its main axis) into a 32 x 256 strip."""
    import cv2
    img = _raw('close')
    hsv = cv2.cvtColor(_u8(img), cv2.COLOR_RGB2HSV).astype(int)
    # darker and greyer than the skin of the neck, below the collar
    m = (hsv[..., 0] >= 12) & (hsv[..., 0] <= 30) & (hsv[..., 1] >= 22) & (hsv[..., 1] <= 90) & (hsv[..., 2] >= 30) & (hsv[..., 2] <= 115)
    m[:620] = False
    # a wide opening drops the thin shadow under the collar that touches the strap
    m = _largest(ndimage.binary_opening(m, structure=np.ones((3, 3)), iterations=7), 500)
    ys, xs = np.nonzero(m)
    P = np.column_stack([xs, ys]).astype(float)
    c = P.mean(0)
    U, S, Vt = np.linalg.svd(P - c, full_matrices=False)
    ax = Vt[0] if Vt[0][1] > 0 else -Vt[0]
    s = (P - c) @ ax
    lo, hi = np.percentile(s, 25), np.percentile(s, 85)     # clear of the collar above and the dark hem below
    nrm = np.array([-ax[1], ax[0]])
    across = (P - c) @ nrm
    c = c + nrm * np.median(across)
    across = (P - c) @ nrm
    half = 0.5 * (np.percentile(across, 92) - np.percentile(across, 8))
    t = np.linspace(lo, hi, 256); u = np.linspace(-half * 0.78, half * 0.78, 32)
    pts = c[None, None, :] + t[:, None, None] * ax[None, None, :] + u[None, :, None] * nrm[None, None, :]
    strip = cv2.remap(img.astype(np.float32), pts[..., 0].astype(np.float32), pts[..., 1].astype(np.float32), cv2.INTER_LINEAR)
    # tile seamlessly along the strap: cross-fade the last eighth into the start
    k = 32
    a = np.linspace(0, 1, k)[:, None, None]
    strip[-k:] = strip[-k:] * (1 - a) + strip[:k] * a
    print('strap in the close-up: px', int(m.sum()), 'length px', round(hi - lo, 1), 'width px', round(2 * half, 1))
    return strip, (hi - lo), 2 * half


def textures():
    strip, length_px, width_px = strap_texture()
    Image.fromarray((np.clip(strip, 0, 1) * 255).astype(np.uint8)).save('tex_strap.png')
    json.dump({'tile': float(STRAP_W * length_px / width_px), 'frame': frame_colour().tolist()}, open('acc_r02.json', 'w'))


def prims(parts, add_prim, first, orient_outward):
    from meshutil import vertex_normals
    info = json.load(open(os.path.join(WORK, 'acc_r02.json')))
    g = parts['glasses']
    add_prim(g['V'], vertex_normals(g['V'], g['T']), np.zeros((len(g['V']), 2)), g['T'], g['W'], first)
    b = parts['bag']; vm = b['vmap']
    add_prim(b['V'][vm], vertex_normals(b['V'], b['T'])[vm], np.stack([b['uv'][:, 0], 1 - b['uv'][:, 1]], 1), b['Tuv'], b['W'][vm], first + 1)
    st = parts['strap']
    Ts_ = st['T']                      # the ribbon's triangles face along the normals it was laid with
    uvs = np.stack([st['UV'][:, 0], st['UV'][:, 1] * st['length'] / info['tile']], 1)
    add_prim(st['V'], vertex_normals(st['V'], Ts_), uvs, Ts_, st['W'], first + 2)


def images(add_image, work):
    return [add_image(work + 'tex_bag.png'), add_image(work + 'tex_strap.png', 'PNG')]


def materials(tex):
    t_bag, t_strap = tex
    info = json.load(open(os.path.join(WORK, 'acc_r02.json')))
    srgb = np.asarray(info['frame'], float)
    col = [float(x) for x in np.where(srgb <= 0.04045, srgb / 12.92, ((srgb + 0.055) / 1.055) ** 2.4)] + [1.0]
    return [
        {'name': 'R02Glasses', 'pbrMetallicRoughness': {'baseColorFactor': col, 'metallicFactor': 0.6, 'roughnessFactor': 0.35}},
        {'name': 'R02Bag', 'pbrMetallicRoughness': {'baseColorTexture': {'index': t_bag}, 'metallicFactor': 0.0, 'roughnessFactor': 0.85}},
        {'name': 'R02Strap', 'doubleSided': True, 'pbrMetallicRoughness': {'baseColorTexture': {'index': t_strap}, 'metallicFactor': 0.0, 'roughnessFactor': 0.8}},
    ]
