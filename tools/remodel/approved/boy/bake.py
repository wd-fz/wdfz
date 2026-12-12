"""UV atlases (xatlas) and multi-view projection bake from the item's approved sheet."""
import paths
import numpy as np
from template_tex import sample as sample_template
import xatlas
import cv2
from scipy import ndimage, sparse
from scipy.sparse import csgraph
from raster import zbuffer
from meshutil import vertex_normals
from refviews import load_views, View, PANELS, SHEET, clean, accessory_mask
from PIL import Image
import json


def unwrap(meshes, size=2048, padding=6):
    """meshes: list of (V, T, scale). Returns list of (vmapping, T_new, uv in [0,1])."""
    atlas = xatlas.Atlas()
    for V, T, sc in meshes:
        atlas.add_mesh((V * sc).astype(np.float32), T.astype(np.uint32))
    co = xatlas.ChartOptions()
    co.max_iterations = 2
    po = xatlas.PackOptions()
    po.resolution = size
    po.padding = padding
    po.bilinear = True
    po.bruteForce = False
    atlas.generate(chart_options=co, pack_options=po)
    print("atlas pages", atlas.atlas_count, "utilization", atlas.utilization)
    return [atlas.get_mesh(i) for i in range(len(meshes))]


def uv_raster(uv, T, size):
    """Per-texel triangle id and barycentrics for triangles in UV space (uv in [0,1], v up)."""
    px = np.stack([uv[:, 0] * size, (1 - uv[:, 1]) * size], 1)
    zb, tid, bary = zbuffer(px, np.zeros(len(uv)), T, (size, size))
    return tid, bary


class Close:
    """Close-up panel mapped through the face similarity onto front-panel pixels."""
    def __init__(self, front):
        lm = json.load(open('face_landmarks.json'))
        F = np.array(lm['front']); C = np.array(lm['close'])
        A = C[:468, :2]; B = F[:468, :2]
        ma, mb = A.mean(0), B.mean(0)
        U, S, Vt = np.linalg.svd((A - ma).T @ (B - mb))
        self.R = (U @ Vt).T
        self.s = S.sum() / ((A - ma) ** 2).sum()
        self.t = mb - self.s * self.R @ ma
        a, b = PANELS['close']
        self.image = clean('close', np.asarray(Image.open(SHEET).convert('RGB').crop((a, 0, b + 1, 1024))).astype(np.float32) / 255)
        self.front = front
        self.h, self.w = self.image.shape[:2]

    def hair_core(self):
        """The close-up's hair core (hair_core): dark pixels of the person above the chin."""
        from types import SimpleNamespace
        from regions import hair_mask
        m1 = np.asarray(Image.open(f'{paths.WORK}/mask_isnet-general-use_close.png')).astype(np.float32) / 255
        m2 = np.asarray(Image.open(f'{paths.WORK}/mask_u2net_human_seg_close.png')).astype(np.float32) / 255
        chin = int(json.load(open('face_landmarks.json'))['close'][152][1])
        v = SimpleNamespace(image=self.image, mask=(0.6 * m1 + 0.4 * m2) > 0.5, matte=m1)
        return hair_core(self.image, hair_mask(v, neck_row=chin))

    def project(self, P):
        uv, d = self.front.project(P)
        xy = ((uv - self.t) @ self.R) / self.s   # inverse similarity (R orthonormal)
        return xy, d


def bilinear(img, xy):
    x = np.clip(xy[:, 0] - 0.5, 0, img.shape[1] - 1.001); y = np.clip(xy[:, 1] - 0.5, 0, img.shape[0] - 1.001)
    x0 = np.floor(x).astype(int); y0 = np.floor(y).astype(int)
    fx = (x - x0)[:, None]; fy = (y - y0)[:, None]
    if img.ndim == 2:
        img = img[..., None]
    c = (img[y0, x0] * (1 - fx) * (1 - fy) + img[y0, x0 + 1] * fx * (1 - fy) +
         img[y0 + 1, x0] * (1 - fx) * fy + img[y0 + 1, x0 + 1] * fx * fy)
    return c


def view_depth(view, V, T, mirror=False, sub=2):
    """Z-buffer of the whole model in the view's pixel frame, supersampled."""
    P = V.copy()
    if mirror:
        P[:, 0] = -P[:, 0]
    uv, d = view.project(P)
    zb, tid, bary = zbuffer(uv * sub, d, T, (view.h * sub, view.w * sub))
    return zb, sub


def push_pull_fill(img, valid, grow=3):
    """Fill invalid texels from valid ones by a multiresolution push-pull. The first `grow` texels round
    each chart take their nearest valid texel instead, so bilinear sampling at a chart edge picks up the
    edge's own colour, not a blur of the neighbourhood (that left dotted lines along chart seams)."""
    if grow:
        dist, (iy, ix) = ndimage.distance_transform_edt(~valid, return_indices=True)
        near = (~valid) & (dist <= grow)
        img = img.copy()
        img[near] = img[iy[near], ix[near]]
        valid = valid | near
    levels = []
    c = img * valid[..., None]; w = valid.astype(np.float32)
    while min(w.shape) > 4:
        levels.append((c, w))
        c2 = cv2.resize(c, (c.shape[1] // 2, c.shape[0] // 2), interpolation=cv2.INTER_AREA) * 4
        w2 = cv2.resize(w, (w.shape[1] // 2, w.shape[0] // 2), interpolation=cv2.INTER_AREA) * 4
        c, w = c2, w2
    est = c / np.maximum(w, 1e-6)[..., None]
    for c, w in reversed(levels):
        up = cv2.resize(est, (c.shape[1], c.shape[0]), interpolation=cv2.INTER_LINEAR)
        a = np.clip(w, 0, 1)[..., None]
        est = (c / np.maximum(w, 1e-6)[..., None]) * a + up * (1 - a)
    return est


def hair_core(img, hm, depth=4):
    """Every pixel takes the colour of the nearest pixel well inside the hair. The hair shell's rim lies on
    the panels' silhouettes, where the hair blends into the backdrop: sampled as it is, it painted the rim grey."""
    core = ndimage.binary_erosion(hm, iterations=depth)
    if not core.any():
        return img
    _, (iy, ix) = ndimage.distance_transform_edt(~core, return_indices=True)
    return img[iy, ix]


# skin is reddish; an item in red clothes (R03's T-shirt) sets a floor on green over red as well: skin keeps
# 0.72-0.85 of the red, the T-shirt 0.40-0.56 (items.py 'skin_gr'; 0 leaves the rule as it was)
SKIN_GR = paths.CFG.get('skin_gr', 0.0)


def skin_rule(img, mask=None, lo=0.12):
    r, g, b_ = img[..., 0], img[..., 1], img[..., 2]
    m = (r > lo) & (r > b_ * 0.99) & (r > g * 1.02) & (g >= r * SKIN_GR)
    if mask is not None:
        m &= mask
    m = ndimage.binary_opening(m, iterations=1)
    m = ndimage.binary_erosion(m, iterations=2)
    return ndimage.gaussian_filter(m.astype(np.float32), 1.0)


def skin_mask(view, lo=0.12):
    return skin_rule(view.image, view.mask, lo)


def skin_cover(img, mask=None, lo=0.16, min_width=0):
    """Where the sheet shows skin, generously (no erosion, grown by a few pixels): cloth must not take it.
    min_width: skin-coloured lines thinner than about twice this many pixels are left out (R03: the piping
    along the T-shirt's raglan seams, cream, takes the skin rule)."""
    r, g, b_ = img[..., 0], img[..., 1], img[..., 2]
    m = (r > lo) & (r > b_ * 0.99) & (r > g * 1.02) & (g >= r * SKIN_GR)
    if mask is not None:
        m &= mask
    m = ndimage.binary_opening(m, iterations=1)
    if min_width:
        m &= ndimage.binary_dilation(ndimage.binary_opening(m, iterations=min_width), iterations=min_width + 1)
    m = ndimage.binary_dilation(m, iterations=3)
    return ndimage.gaussian_filter(m.astype(np.float32), 1.0)


def bake(V_all, T_all, atlas_parts, size, views, close=None, close_sel=None, power=2.0, band=0.012):
    """atlas_parts: list of dict(V, T(new), uv, vmap) already in one atlas.
    band: metres of surface over which the projected colour fades into the filled one at the edge of coverage.
    Returns colour atlas (size,size,3) and coverage."""
    # geometry per texel
    UV = []; TT = []; PV = []; NV = []; off = 0; SEL = []
    for p in atlas_parts:
        Vp = p['V'][p['vmap']]
        N = (p['Nsrc'] if p.get('Nsrc') is not None else vertex_normals(p['Vsrc'], p['Tsrc']))[p['vmap']]
        UV.append(p['uv']); TT.append(p['T'] + off); PV.append(Vp); NV.append(N)
        SEL.append(np.full(len(Vp), p.get('close', False)))
        off += len(Vp)
    UV = np.vstack(UV); TT = np.vstack(TT); PV = np.vstack(PV); NV = np.vstack(NV); SEL = np.concatenate(SEL)
    tid, bary = uv_raster(UV, TT, size)
    ok = tid >= 0
    t = tid[ok]; b = bary[ok]
    P = (PV[TT[t]] * b[..., None]).sum(1)
    N = (NV[TT[t]] * b[..., None]).sum(1); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
    closeable = (SEL[TT[t]] * b).sum(1) > 0.5
    CL = np.concatenate([np.full(len(p['vmap']), p.get('close_low', False)) for p in atlas_parts])
    close_low = (CL[TT[t]] * b).sum(1) > 0.5
    NP = np.concatenate([(p['noproj'] if p.get('noproj') is not None else np.zeros(len(p['Vsrc']), bool))[p['vmap']] for p in atlas_parts])
    NOPROJ = (NP[TT[t]] * b).sum(1) > 0.5
    HS = np.concatenate([np.full(len(p['vmap']), p.get('hand', False)) for p in atlas_parts])
    handsel = (HS[TT[t]] * b).sum(1) > 0.5
    handsel = handsel if handsel.any() else None
    NS = np.concatenate([np.full(len(p['vmap']), p.get('noskin', False)) for p in atlas_parts])
    clothsel = (NS[TT[t]] * b).sum(1) > 0.5
    clothsel = clothsel if clothsel.any() else None
    AC = np.concatenate([np.full(len(p['vmap']), p.get('acc', False)) for p in atlas_parts])
    accsel = (AC[TT[t]] * b).sum(1) > 0.5          # an accessory's own atlas (R02: the bag)
    MR = np.concatenate([np.full(len(p['vmap']), p.get('mirror', False)) for p in atlas_parts])
    mirrorsel = (MR[TT[t]] * b).sum(1) > 0.5       # one that looks the same from both sides (R03: the ponytail)
    HR = np.concatenate([np.full(len(p['vmap']), p.get('hair', False)) for p in atlas_parts])
    hairsel = (HR[TT[t]] * b).sum(1) > 0.5         # a hair shell of its own (hair.py)
    hairsel = hairsel if hairsel.any() else None
    # owning part and local triangle of every texel
    PT = np.concatenate([np.full(len(p['T']), i) for i, p in enumerate(atlas_parts)])
    LT = np.concatenate([np.arange(len(p['T'])) for p in atlas_parts])
    tpart, tloc = PT[t], LT[t]
    # the ears (items with side_ear) take only skin-coloured pixels from the front, the sides and the
    # close-up, where the hair behind them would print on them. The back panel is taken as it is: there the
    # hair covers the backs of the ears, and skin-coloured ears stood out of the hair seen from behind
    earsel = np.zeros(len(t), bool)
    for i, p in enumerate(atlas_parts):
        if p.get('ear') is not None:
            y0, y1, z0, z1 = p['ear']
            earsel |= ((tpart == i) & (np.abs(P[:, 0]) > 0.055) & (P[:, 1] > y0 - 0.006) & (P[:, 1] < y1 + 0.006)
                       & (P[:, 2] > z0 - 0.006) & (P[:, 2] < z1 + 0.012))
    earsel = earsel if earsel.any() else None
    # parts that take only some of a panel's pixels (R03: the crew band takes only the T-shirt's red); a part's
    # rule gives the pixels it may take, from the panel's image and mask (no mask for the close-up), and
    # 'take_mirror', if given, those it takes from the mirrored side panel
    takes = [(tpart == i, p['take'], p.get('take_mirror') or p['take'])
             for i, p in enumerate(atlas_parts) if p.get('take') is not None]
    # boxes of the front panel where loose strands hang beside the face over the backdrop (items with
    # front_strands): the head takes neither the front panel nor the close-up there, the side panels give it
    strand = None
    boxes = [bx for p in atlas_parts for bx in (p.get('strands') or [])]
    if boxes:
        fv = views['front']
        sm = np.zeros(fv.mask.shape, np.float32)
        for r0, r1, c0, c1 in boxes:
            sm[r0:r1, c0:c1] = 1.0
        sm = np.clip(2 * ndimage.gaussian_filter(sm, 2.0), 0, 1)
        owner = np.zeros(len(t), bool)
        for i, p in enumerate(atlas_parts):
            if p.get('strands'):
                owner |= tpart == i
        strand = np.where(owner, bilinear(sm, fv.project(P)[0])[:, 0], 0.0)
    # parts that keep the template's texture (hands): sample it, then match its colour to the sheet
    TM = np.zeros(len(t), bool); tcol = np.zeros((len(t), 3))
    photo = []
    for i, p in enumerate(atlas_parts):
        if p.get('tmpl') is None:
            continue
        sel = tpart == i
        uvt = (p['tmpl']['uv'][tloc[sel]] * b[sel][..., None]).sum(1)
        tcol[sel] = sample_template(p['tmpl']['img'], uvt); TM[sel] = True
        photo.append(p['tmpl']['photo'])
    if TM.any():
        mt, st = tcol[TM].mean(0), tcol[TM].std(0) + 1e-6
        mp = np.mean([m for m, _ in photo], 0); sp = np.mean([sd for _, sd in photo], 0)
        tcol[TM] = np.clip((tcol[TM] - mt) * 0.9 + mp, 0, 1)   # shift the tone, keep the template's own contrast
        print('template texels', int(TM.sum()), 'colour', mt.round(3), '->', mp.round(3), flush=True)
    # skin-only band (the neck under the jaw): only skin-coloured pixels may land there
    NY = np.full(len(t), -np.inf)
    for i, p in enumerate(atlas_parts):
        if p.get('neck_y') is not None:
            NY[tpart == i] = p['neck_y']
    below = P[:, 1] < NY
    ramp_n = np.clip((NY - P[:, 1]) / 0.015, 0, 1)[below][:, None] if below.any() else None   # fade in under the jaw
    acc = np.zeros((len(P), 3)); wsum = np.zeros(len(P))
    dirs = {'front': np.array([0, 0, -1.]), 'back': np.array([0, 0, 1.]), 'side': np.array([-1., 0, 0]),
            'right': np.array([1., 0, 0])}
    for name in ('front', 'back', 'side', 'right'):
        view = views['side' if name == 'right' else name]
        mirror = name == 'right'
        zb, sub = view_depth(view, V_all, T_all, mirror=mirror)
        Q = P.copy()
        if mirror:
            Q[:, 0] = -Q[:, 0]
        uv, d = view.project(Q)
        ix = np.clip((uv[:, 0] * sub).astype(int), 0, view.w * sub - 1)
        iy = np.clip((uv[:, 1] * sub).astype(int), 0, view.h * sub - 1)
        facing = np.clip(N @ dirs[name], 0, 1)
        # soft visibility (3x3 depth samples): a hard test toggled texel by texel along occlusion edges,
        # e.g. where the collar hides the neck in the side view, and left a dotted line there
        bias = 0.0025 + 0.0045 * (1 - facing)
        vis = np.zeros(len(P))
        for ox in (-1, 0, 1):
            for oy in (-1, 0, 1):
                jx = np.clip(ix + ox, 0, view.w * sub - 1); jy = np.clip(iy + oy, 0, view.h * sub - 1)
                vis += d <= zb[jy, jx] + bias
        vis /= 9.0
        inside = ndimage.distance_transform_edt(view.mask)
        di = bilinear(inside.astype(np.float32), uv)[:, 0]
        # the head keeps further from the silhouette than the body; blended over rows 140-160 (the neck),
        # a hard switch at one row put a step across the neck
        hr = np.clip((160.0 - uv[:, 1]) / 20.0, 0, 1)
        edge = hr * np.clip((di - 5.0) / 5.0, 0, 1) + (1 - hr) * np.clip((di - 1.5) / 3.0, 0, 1)
        w = facing ** power * vis * edge * ~NOPROJ
        if hairsel is not None:            # the hair shell takes the hair's core colours (hair_core): no fade at the edge
            w[hairsel] = (facing ** power * vis * ~NOPROJ)[hairsel]
        if earsel is not None and name != 'back':
            w[earsel] *= bilinear(skin_mask(view, lo=0.12), uv)[earsel, 0]
        if handsel is not None:
            w[handsel] *= bilinear(skin_mask(view), uv)[handsel, 0]
        if clothsel is not None:            # a hand resting on the thigh in the sheet must not print on the trousers
            w[clothsel] *= 1 - bilinear(skin_cover(view.image, view.mask), uv)[clothsel, 0]
        if below.any():
            g_ = bilinear(skin_mask(view, lo=0.12), uv)[below]      # shadowed skin under the chin still counts
            w[below] *= ((1 - ramp_n) + ramp_n * g_)[:, 0]
        w[TM] = 0
        for sel, rule, rule_m in takes:
            w[sel] *= bilinear((rule_m if mirror else rule)(view.image, view.mask).astype(np.float32), uv[sel])[:, 0]
        am = accessory_mask(view)          # the bag or a strap in the panel must not print on the body,
        if am is not None:                 # and an accessory's own atlas takes only those pixels
            a_ = bilinear(am.astype(np.float32), uv)[:, 0]
            w *= np.where(accsel, a_, 1 - a_)
        if name == 'right':
            w *= 0.9
            w[accsel & ~mirrorsel] = 0     # the accessories are on one side only, but for those on the centre line
        if close is not None:
            w[closeable] *= 0.25 if name == 'front' else 1.0
        if strand is not None and name == 'front':
            w *= 1 - strand
        col = bilinear(view.image, uv)
        if hairsel is not None:
            from regions import hair_mask
            col[hairsel] = bilinear(hair_core(view.image, hair_mask(view)), uv[hairsel])
        if name == 'front' and clothsel is not None:
            # The physical folded collar sits over the shoulders. Fill its underlayer with adjacent jacket fabric.
            shift=np.clip((208-uv[:,1])/24,0,1)*np.clip((.154-np.abs(P[:,0]))/.025,0,1)
            sel=shift>0
            puv=uv[sel].copy()
            puv[:,1]=np.maximum(puv[:,1],207)+(puv[:,1]-186)*.22
            col[sel]+=shift[sel,None]*(bilinear(view.image,puv)-col[sel])
        acc += w[:, None] * col; wsum += w
        print('view', name, 'texels weighted', int((w > 0.05).sum()), flush=True)
    if close is not None:
        f = views['front']
        zb, sub = view_depth(f, V_all, T_all)
        uv, d = f.project(P)
        ix = np.clip((uv[:, 0] * sub).astype(int), 0, f.w * sub - 1)
        iy = np.clip((uv[:, 1] * sub).astype(int), 0, f.h * sub - 1)
        vis = d <= zb[iy, ix] + 0.006
        xy, _ = close.project(P)
        inb = (xy[:, 0] > 2) & (xy[:, 1] > 2) & (xy[:, 0] < close.w - 3) & (xy[:, 1] < close.h - 3)
        ramp = np.clip((P[:, 1] - 1.435) / 0.04, 0, 1)
        ramp[close_low] = 1.0
        central=np.clip((0.075-abs(P[:,0]))/.017,0,1)*np.clip((-.068-P[:,2])/.025,0,1)
        w = 10.0 * np.maximum(np.clip(N @ dirs['front'], 0, 1) ** power,central*0.64) * vis * inb * closeable * ramp * ~NOPROJ
        margin=np.minimum(np.minimum(xy[:,0],close.w-xy[:,0]),np.minimum(xy[:,1],close.h-xy[:,1]))
        # Feather into the profile across the temples and top, not just along the last texel.
        from tailor import ease
        edgefade=ease((margin-5)/95)*ease((-P[:,2]-.050)/.048)
        edgefade*=1.0-.95*ease((np.abs(P[:,0])-.054)/.017)
        w*=edgefade**2
        if below.any():
            g_ = bilinear(skin_rule(close.image, lo=0.12), xy)[below]
            w[below] *= ((1 - ramp_n) + ramp_n * g_)[:, 0]
        w[TM] = 0
        if earsel is not None:
            w[earsel] *= bilinear(skin_rule(close.image, lo=0.12), xy)[earsel, 0]
        for sel, rule, _ in takes:
            w[sel] *= bilinear(rule(close.image).astype(np.float32), xy[sel])[:, 0]
        if strand is not None:
            w *= 1 - strand
        col = bilinear(close.image, xy)
        if hairsel is not None:
            col[hairsel] = bilinear(close.hair_core(), xy[hairsel])
        acc += w[:, None] * col; wsum += w
        print('view close texels weighted', int((w > 0.05).sum()), flush=True)
    # fallback for the crown: grazing projections (front/back/side) stretch the strands front to back
    HD = np.concatenate([np.full(len(p['vmap']), p.get('crown', False)) for p in atlas_parts])
    crown = ((HD[TT[t]] * b).sum(1) > 0.5) & (P[:, 1] > 1.64) & (wsum < 0.15)
    if crown.any():
        acc2 = np.zeros((crown.sum(), 3)); w2 = np.zeros(crown.sum())
        for name in ('front', 'back', 'side', 'right'):
            view = views['side' if name == 'right' else name]
            Q = P[crown].copy()
            if name == 'right':
                Q[:, 0] = -Q[:, 0]
            uv, d = view.project(Q)
            inside = bilinear(ndimage.binary_erosion(view.mask, iterations=8).astype(np.float32), uv)[:, 0] > 0.5
            ww = (np.clip(N[crown] @ dirs[name], 0, 1) + 0.05) * inside
            acc2 += ww[:, None] * bilinear(view.image, uv); w2 += ww
        good = w2 > 0
        sel = np.where(crown)[0]
        proj = np.zeros((len(sel), 3)); proj[good] = acc2[good] / w2[good][:, None]
        # hair from the back of the head, laid over the crown (strands run front to back)
        bv = views['back']
        Pc = P[sel]
        hm = ndimage.binary_erosion(bv.mask, iterations=8)
        rows = np.where(hm[:, int(bv.cx)])[0]
        v_top = rows[0] + 6
        zb_max = 0.04
        u = bv.cx + Pc[:, 0] * bv.scale * 0.92
        v = v_top + np.clip(zb_max - Pc[:, 2], 0, None) * bv.scale * 0.55
        synth = bilinear(bv.image, np.stack([u, v], 1))
        up = np.clip(N[sel, 1], 0, 1)
        mix = np.clip((up - 0.35) / 0.4, 0, 1)
        mix[~good] = 1.0
        acc[sel] = proj * (1 - mix[:, None]) + synth * mix[:, None]
        wsum[sel] = 1.0
    if close is not None:
        # The cheek is convex. Blend in object space here to keep the projection stable through grazing angles.
        from tailor import ease
        for i,p in enumerate(atlas_parts):
            if p.get('kind')!='head': continue
            sel=(tpart==i)&(P[:,2]<-.047)&(P[:,1]>1.412)&(P[:,1]<1.630)
            Q=P[sel]
            x,y,z=np.abs(Q[:,0]),Q[:,1],Q[:,2]
            xy,_=close.project(Q)
            front=bilinear(close.image,xy)
            sideuv,_=views['side'].project(Q)
            side=bilinear(views['side'].image,sideuv)
            ax=ease((-z-.067)/.050)*ease((.076-x)/.009)
            ax*=ease((xy[:,1]-15)/55)*ease((close.h-xy[:,1]-4)/95)
            gain=ease((x-.017)/.019)*ease((-.045-z)/.020)*ease((1.630-y)/.041)*ease((y-1.414)/.037)
            gain=np.maximum(gain,ease((-.107-z)/.022)*ease((1.630-y)/.028))
            mix=front*ax[:,None]+side*(1-ax[:,None])
            acc[sel]=acc[sel]*(1-gain[:,None])+mix*gain[:,None]
            wsum[sel]=wsum[sel]*(1-gain)+gain
        # Keep the irises visible when the gaze is seen beneath the brow.
        for i,p in enumerate(atlas_parts):
            if p.get('kind')!='eyes':continue
            sel=tpart==i
            xy,_=close.project(P[sel])
            iris=bilinear(close.image,xy)
            acc[sel]=np.minimum(1.,iris*1.12)
            wsum[sel]=1.
        if earsel is not None:
            side=views['side']
            sel=earsel & (np.abs(P[:,0])>.062)
            uv,_=side.project(P[sel])
            sample=bilinear(side.image,uv)
            weight_top=ease((1.613-P[sel,1])/.024)*ease((np.abs(P[sel,0])-.062)/.009)
            acc[sel]=acc[sel]*(1-weight_top[:,None])+sample*1.055*weight_top[:,None]
            wsum[sel]=wsum[sel]*(1-weight_top)+weight_top
    acc[TM] = tcol[TM]; wsum[TM] = 1.0
    # parts with a flat cloth colour (the stand collar): navy sampled at the nape in the back view
    FL = np.concatenate([np.full(len(p['vmap']), p.get('flat') is not None) for p in atlas_parts])
    flat = (FL[TT[t]] * b).sum(1) > 0.5
    if flat.any():
        colr = [p['flat'] for p in atlas_parts if p.get('flat') is not None][0]
        acc[flat] = np.asarray(colr)[None, :] * (0.94 + 0.06 * np.clip(P[flat, 1] - 1.42, 0, 0.08)[:, None] / 0.08)
        wsum[flat] = 1.0
    for ip,p in enumerate(atlas_parts):
        if p.get('kind')=='polo':
            sel=tpart==ip
            xyz=P[sel]
            x,y,z=xyz.T
            u=378+x*570+4*np.sin(294*y)
            v=188+330*(y-1.4)
            cloth=bilinear(views['back'].image,np.stack([u,v],axis=1))
            shade=.89+.032*np.sin(x*223-y*125)+.026*np.sin(x*1627+y*278)+.066*np.sin((y-1.4)*117)
            acc[sel]=(.36*acc[sel]+.64*cloth)*shade[:,None]
        if p.get('kind')=='collar':
            sel=tpart==ip
            front2=views['front']
            close2=Close(front2)
            xyz=P[sel]
            # Sample the fold's material along the visible edge of the original tall-collar portrait.
            u=47+31*np.sin(xyz[:,0]*59+xyz[:,2]*37)
            v=894+48*np.cos((xyz[:,1]-1.4)*103+xyz[:,2]*26)
            swatch=bilinear(close2.image,np.stack((u,v),axis=1))
            acc[sel]=.42*np.minimum(swatch,.19)+.58*acc[sel]
    img = np.zeros((size, size, 3), np.float32); wimg = np.zeros((size, size), np.float32)
    col = acc / np.maximum(wsum, 1e-6)[:, None]
    img[ok] = col
    wimg[ok] = wsum
    valid = wimg > 0.02
    # mesh-space fill: colours of seen texels -> vertices of the source mesh -> diffuse over the surface
    VM = np.concatenate([p['vmap'] + p_off for p, p_off in zip(atlas_parts, np.cumsum([0] + [len(p['Vsrc']) for p in atlas_parts])[:-1])])
    nsrc = sum(len(p['Vsrc']) for p in atlas_parts)
    from meshutil import adjacency
    Tsrc = np.vstack([p['Tsrc'] + o for p, o in zip(atlas_parts, np.cumsum([0] + [len(p['Vsrc']) for p in atlas_parts])[:-1])])
    A = adjacency(Tsrc, nsrc).astype(np.float64)
    vsum = np.zeros((nsrc, 3)); vw = np.zeros(nsrc)
    vok = valid[ok]
    for k in range(3):
        ids = VM[TT[t[vok], k]]
        np.add.at(vsum, ids, b[vok, k:k + 1] * col[vok]); np.add.at(vw, ids, b[vok, k])
    known = vw > 0.5
    vcol = np.where(known[:, None], vsum / np.maximum(vw, 1e-9)[:, None], 0)
    have = known.astype(np.float64)
    for _ in range(400):
        if have.min() > 0:
            break
        s = A @ (vcol * have[:, None]); c = A @ have
        upd = (have == 0) & (c > 0)
        vcol[upd] = s[upd] / c[upd][:, None]; have[upd] = 1
    # soften the filled colours a little so seams between fill and projection are gentle
    deg = np.asarray(A.sum(1)).ravel(); deg[deg == 0] = 1
    for _ in range(3):
        sm = (A @ vcol) / deg[:, None]
        vcol[~known] = sm[~known]
    fillc = (vcol[VM[TT[t]]] * b[..., None]).sum(1)
    if band > 0:
        # fade the projection into the fill over `band` metres of surface instead of stopping at a hard
        # edge: the step from projected to filled colour read as a seam (it ran right across the neck)
        conf = np.clip(wsum / 0.25, 0, 1)
        cs = np.zeros(nsrc); cw = np.zeros(nsrc)
        for k in range(3):
            ids = VM[TT[t, k]]
            np.add.at(cs, ids, b[:, k] * conf); np.add.at(cw, ids, b[:, k])
        cv = cs / np.maximum(cw, 1e-9)
        Vs = np.vstack([p['Vsrc'] for p in atlas_parts])
        E = np.vstack([Tsrc[:, [0, 1]], Tsrc[:, [1, 2]], Tsrc[:, [2, 0]]])
        L = np.linalg.norm(Vs[E[:, 0]] - Vs[E[:, 1]], axis=1) + 1e-7
        G = sparse.coo_matrix((L, (E[:, 0], E[:, 1])), shape=(nsrc, nsrc)).tocsr()
        src = np.where((cv < 0.5) & (cw > 0))[0]
        dist = csgraph.dijkstra(G, directed=False, indices=src, min_only=True, limit=band) if len(src) else np.full(nsrc, np.inf)
        av = np.clip(np.nan_to_num(dist, posinf=band) / band, 0, 1)
        alpha = np.minimum((av[VM[TT[t]]] * b).sum(1), conf)
        col2 = alpha[:, None] * col + (1 - alpha[:, None]) * fillc
        print('edge fade: texels', int(((alpha > 0) & (alpha < 1)).sum()), 'sources', len(src), flush=True)
    else:
        col2 = np.where(vok[:, None], col, fillc)
    img[ok] = col2
    filled = push_pull_fill(img, ok)
    return filled, ok, valid, (UV, TT)
