"""UV atlases (xatlas) and multi-view projection bake from the approved R01 sheet."""
import paths
import numpy as np
import xatlas
import cv2
from scipy import ndimage
from raster import zbuffer
from meshutil import vertex_normals
from refviews import load_views, View, PANELS, SHEET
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
        self.image = np.asarray(Image.open(SHEET).convert('RGB').crop((a, 0, b + 1, 1024))).astype(np.float32) / 255
        self.front = front
        self.h, self.w = self.image.shape[:2]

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


def push_pull_fill(img, valid):
    """Fill invalid texels from valid ones by a multiresolution push-pull."""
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


def skin_mask(view):
    img = view.image
    r, g, b_ = img[..., 0], img[..., 1], img[..., 2]
    m = (r > 0.25) & (r > b_ * 1.12) & (r > g * 1.02) & view.mask
    m = ndimage.binary_opening(m, iterations=1)
    m = ndimage.binary_erosion(m, iterations=2)
    return ndimage.gaussian_filter(m.astype(np.float32), 1.0)


def bake(V_all, T_all, atlas_parts, size, views, close=None, close_sel=None, power=2.0):
    """atlas_parts: list of dict(V, T(new), uv, vmap) already in one atlas.
    Returns colour atlas (size,size,3) and coverage."""
    # geometry per texel
    UV = []; TT = []; PV = []; NV = []; off = 0; SEL = []
    for p in atlas_parts:
        Vp = p['V'][p['vmap']]
        N = vertex_normals(p['Vsrc'], p['Tsrc'])[p['vmap']]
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
    NP = np.concatenate([(p['noproj'] if p.get('noproj') is not None else np.zeros(len(p['Vsrc']), bool))[p['vmap']] for p in atlas_parts])
    NOPROJ = (NP[TT[t]] * b).sum(1) > 0.5
    HS = np.concatenate([np.full(len(p['vmap']), p.get('hand', False)) for p in atlas_parts])
    handsel = (HS[TT[t]] * b).sum(1) > 0.5
    handsel = handsel if handsel.any() else None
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
        vis = d <= zb[iy, ix] + 0.0025 + 0.0045 * (1 - facing)
        inside = ndimage.distance_transform_edt(view.mask)
        di = bilinear(inside.astype(np.float32), uv)[:, 0]
        head_rows = uv[:, 1] < 150
        edge = np.where(head_rows, np.clip((di - 5.0) / 5.0, 0, 1), np.clip((di - 1.5) / 3.0, 0, 1))
        w = facing ** power * vis * edge * ~NOPROJ
        if handsel is not None:
            sk = skin_mask(view)
            w[handsel] *= bilinear(sk, uv)[handsel, 0]
        if name == 'right':
            w *= 0.9
        if close is not None:
            w[closeable] *= 0.25 if name == 'front' else 1.0
        col = bilinear(view.image, uv)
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
        ramp = np.clip((P[:, 1] - 1.47) / 0.03, 0, 1)
        w = 4.0 * np.clip(N @ dirs['front'], 0, 1) ** power * vis * inb * closeable * ramp * ~NOPROJ
        col = bilinear(close.image, xy)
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
    # parts with a flat cloth colour (the stand collar): navy sampled at the nape in the back view
    FL = np.concatenate([np.full(len(p['vmap']), p.get('flat') is not None) for p in atlas_parts])
    flat = (FL[TT[t]] * b).sum(1) > 0.5
    if flat.any():
        colr = [p['flat'] for p in atlas_parts if p.get('flat') is not None][0]
        acc[flat] = np.asarray(colr)[None, :] * (0.94 + 0.06 * np.clip(P[flat, 1] - 1.42, 0, 0.08)[:, None] / 0.08)
        wsum[flat] = 1.0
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
    col2 = np.where(vok[:, None], col, fillc)
    img[ok] = col2
    filled = push_pull_fill(img, ok)
    return filled, ok, valid, (UV, TT)
