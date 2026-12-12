"""R03's accessories: the ponytail, the crew neck's band and the wristwatch.

Ponytail: the dark pixels below the tie in the side and back panels. The fits leave them out (the scalp fit by
items.py 'scalp_ignore', the body fit through mask()), and the ponytail is built from them: one elliptical ring per
height, as deep as the side panel and as wide as the back panel show it. It moves with the head at the tie and
with the back where it lies on the T-shirt (ponytail_weights). It is baked from those pixels only, on its own small atlas; being on the centre line it also takes the mirrored
side panel (bake.py 'mirror').

Crew band: the template T-shirt's neckline is up to 2.4 cm lower than the sheet's at the sides and the back. A band
from the fitted neckline up to the sheet's neckline (sheet_neckline), hugging the neck, closed the gap, but standing
2 cm up the neck it looked like a stand-up collar: step3a.py lifts the neckline to 4 mm under the sheet's there
(items.py 'lift_neckline'), and the band is a thin rib from it up to the sheet's. It is baked in the skin atlas
with the close-up, like R01's shirt collar, from the T-shirt's red only. The template's neck skin stops at the old
T-shirt's neckline, 3 cm above the fitted one at the back: it is drawn down under the fitted neckline first
(extend_neck), or the band had to climb the neck to hide the opening.

T-shirt: takes the piping along its raglan seams, which the cloth's skin rule left out (shirt_pixels), but
not from the mirrored side panel (shirt_pixels_mirrored). The T-shirt and the trousers do not take each other's
colours (trouser_pixels), which printed bands along the hem where it is not quite at the sheet's.

Watch: the template's own wristwatch (material CampusCloth, vertex colours), on the left wrist (-X) as in the
sheet, moved with the fitted arm."""
import numpy as np
from scipy import ndimage
import paths

WORK = paths.WORK
CACHE = {}
# where the ponytail can be in each panel (panel pixels): below the tie and behind the head and the neck. In the
# side panel it hangs against the backdrop and is told by its darkness; in the back panel it lies over the neck
# and the T-shirt and is told by its lack of colour (skin and T-shirt are reddish). Down to row 137 the back
# panel keeps to the ponytail's own width: beside it is the hair of the nape, and just under the tie the
# ponytail's highlights are as light as the backdrop
ROI = {'side': dict(rows=(62, 238), cols=(177, 230), top=None),
       'back': dict(rows=(74, 250), cols=(145, 212), top=(137, 160, 198))}
BACK_WIDTH_FROM = 137           # back panel rows above this one are the nape's hair or a box: no width from them
TIE_WIDTH = 0.035               # metres: the hair gathered in the tie
DARK = 0.16                     # side: hair luminance; the T-shirt's shadows next to the ponytail stay above it
CLEAR = 0.004                   # the ponytail keeps this far off the back of the neck and the T-shirt
CREW_GR = 0.62                  # the T-shirt's red: green under 0.62 of red (skin keeps 0.72 and more)
CREW_GAP = (0.004, 0.0005)      # the band off the neck at its foot and at its top edge: 2 mm off at the top, a dark
                                # slit showed at -X; inside the skin, its edge followed the skin's facets
NECK_TUCK = 0.008               # the neck skin reaches this far under the T-shirt's neckline (extend_neck)
PIPING_PX = 2                   # the piping is 2-3 pixels wide in the panels; the arms and the neck are far wider
SKIN_ATLAS_ROUGHNESS = {'crew': 0.92}   # the band is cloth in the skin atlas: the T-shirt's roughness (export_glb.py)


def _luminance(img):
    return img[..., 0] * 0.299 + img[..., 1] * 0.587 + img[..., 2] * 0.114


def ponytail_mask(view):
    """Ponytail pixels of a panel (none in the front and close-up panels)."""
    key = 'pony_' + view.name
    if key in CACHE:
        return CACHE[key]
    m = np.zeros(view.mask.shape, bool)
    roi = ROI.get(view.name)
    if roi is not None:
        r0, r1 = roi['rows']; c0, c1 = roi['cols']
        box = np.zeros_like(m); box[r0:r1, c0:c1] = True
        if roi['top'] is not None:
            r, a, b = roi['top']
            box[r0:r, :a] = False; box[r0:r, b:] = False
        img = view.image; L = _luminance(img)
        if view.name == 'side':
            hair = L < DARK
        else:
            hair = (img.max(2) - img.min(2) < 0.09) & (L < 0.3)
        hair &= view.mask & box
        hair = ndimage.binary_closing(hair, iterations=2) & box
        lab, n = ndimage.label(hair)
        if n:
            sizes = ndimage.sum(hair, lab, range(1, n + 1))
            m = ndimage.binary_fill_holes(lab == 1 + int(np.argmax(sizes)))
    CACHE[key] = m
    return m


def mask(view):
    return ponytail_mask(view)


def _rows(m):
    """Per panel row: first and last pixel of the mask (NaN where empty)."""
    lo = np.full(m.shape[0], np.nan); hi = np.full(m.shape[0], np.nan)
    for r in np.where(m.any(1))[0]:
        xs = np.where(m[r])[0]
        lo[r], hi[r] = xs[0], xs[-1] + 1
    return lo, hi


def _smooth(y, sigma):
    ok = np.isfinite(y)
    if ok.sum() < 2:
        return y
    yi = np.interp(np.arange(len(y)), np.where(ok)[0], y[ok])
    return ndimage.gaussian_filter1d(yi, sigma, mode='nearest')


def ponytail(views, body=None, n_seg=24, step=0.006):
    """Rings from the tie to the tip; returns V, T and the height of the tie. `body` (vertices of the neck and the
    T-shirt) pushes the rings below the nape back until they clear it."""
    sv, bv = views['side'], views['back']
    ms, mb = ponytail_mask(sv), ponytail_mask(bv)
    s_lo, s_hi = _rows(ms); b_lo, b_hi = _rows(mb)
    rs = np.where(ms.any(1))[0]; rb = np.where(mb.any(1))[0]
    # heights in metres: the side panel sets the top (the tie), the lower tip of the two panels the end
    y_top = (sv.base - rs[0]) / sv.scale
    y_tip = min((sv.base - rs[-1]) / sv.scale, (bv.base - rb[-1]) / bv.scale)
    zf = (_smooth(s_lo, 2.0) - sv.cx) / sv.scale; zb = (_smooth(s_hi, 2.0) - sv.cx) / sv.scale
    xl = (_smooth(b_lo, 2.0) - bv.cx) / bv.scale; xr = (_smooth(b_hi, 2.0) - bv.cx) / bv.scale

    def at(Y, lo, hi, view, first, last):
        r = np.clip(view.base - Y * view.scale, first, last)
        return np.interp(r, np.arange(len(lo)), lo), np.interp(r, np.arange(len(hi)), hi)

    # above BACK_WIDTH_FROM the width narrows in a straight line to the tie
    y_w = (bv.base - BACK_WIDTH_FROM) / bv.scale
    xw0, xw1 = at(y_w, xl, xr, bv, BACK_WIDTH_FROM, rb[-1])
    ys = np.arange(y_top, y_tip, -step)
    rings = []
    for Y in ys:
        z0, z1 = at(Y, zf, zb, sv, rs[0], rs[-1])
        if Y > y_w:
            t = (Y - y_w) / max(y_top - y_w, 1e-6)
            xc = (xw0 + xw1) / 2; a = (1 - t) * (xw1 - xw0) / 2 + t * TIE_WIDTH / 2
        else:
            x0, x1 = at(Y, xl, xr, bv, BACK_WIDTH_FROM, rb[-1])
            xc = (x0 + x1) / 2; a = (x1 - x0) / 2
        rings.append([xc, (z0 + z1) / 2, max(a, 0.004), max((z1 - z0) / 2, 0.004), Y])
    rings = np.array(rings)
    # the last rings close in on the tip
    k = min(4, len(rings) - 1)
    rings[-k:, 2] *= np.linspace(1, 0.25, k); rings[-k:, 3] *= np.linspace(1, 0.25, k)
    # below the nape the ponytail lies on the neck and the T-shirt's back: where the fitted body stands further
    # back than the sheet's, the ring goes back with it (the photo's ponytail rests on the shirt)
    push = np.zeros(len(rings))
    if body is not None:
        for i, (xc, zc, a, b, Y) in enumerate(rings):
            if Y > 1.50:
                continue
            near = body[(np.abs(body[:, 1] - Y) < 0.008) & (np.abs(body[:, 0] - xc) < max(a, 0.01))]
            if len(near):
                push[i] = max(near[:, 2].max() + CLEAR - (zc - b), 0.0)
        # spread to the neighbouring rings so the ponytail bends instead of stepping
        push = ndimage.gaussian_filter1d(ndimage.maximum_filter1d(push, 5), 1.5)
        rings[:, 1] += push
    pushed = push.max()
    # the tube starts inside the head: two smaller rings rising forward from the tie into the scalp, and a cap,
    # so no open end shows
    top = rings[0]
    lead = [top * [1, 1, 0.5, 0.5, 1] + [0, -0.018, 0, 0, 0.012], top * [1, 1, 0.8, 0.8, 1] + [0, -0.008, 0, 0, 0.006]]
    rings = np.vstack([lead, rings])
    ang = np.linspace(0, 2 * np.pi, n_seg, endpoint=False)
    V = []
    for xc, zc, a, b, Y in rings:
        V.append(np.stack([xc + a * np.sin(ang), np.full(n_seg, Y), zc + b * np.cos(ang)], 1))
    V = np.concatenate(V)
    centres = rings[:, [0, 4, 1]]
    tip = len(V); V = np.vstack([V, [[rings[-1, 0], y_tip - 0.004, rings[-1, 1]]]])
    cap = len(V); V = np.vstack([V, [centres[0]]])
    # each face is turned away from a point inside it: the middle of its two rings' centres; the tip's cone away
    # from a point above the last ring, the cap away from the next ring
    T, ref = [], []
    for i in range(len(rings) - 1):
        m = (centres[i] + centres[i + 1]) / 2
        for j in range(n_seg):
            a = i * n_seg + j; b = i * n_seg + (j + 1) % n_seg
            T += [(a, b, b + n_seg), (a, b + n_seg, a + n_seg)]; ref += [m, m]
    last = (len(rings) - 1) * n_seg
    for j in range(n_seg):
        T.append((last + j, last + (j + 1) % n_seg, tip)); ref.append(centres[-1] + [0, 0.01, 0])
        T.append((j, (j + 1) % n_seg, cap)); ref.append(centres[1])
    T = np.array(T); ref = np.array(ref)
    nrm = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    flip = ((V[T].mean(1) - ref) * nrm).sum(1) < 0
    T[flip] = T[flip][:, ::-1]
    print('ponytail: rings', len(rings), 'top', round(y_top, 3), 'tip', round(y_tip, 3),
          'max width', round(2 * rings[:, 2].max(), 3), 'max depth', round(2 * rings[:, 3].max(), 3),
          'pushed back', round(pushed, 4), flush=True)
    return V, T, y_top


def neckline_rows(view, cols, r0=140, r1=205):
    """Per column: the first row from r0 down where the T-shirt's red begins (two rows running); NaN if none."""
    img = view.image
    red = (img[..., 1] < img[..., 0] * CREW_GR) & (img[..., 0] > 0.25) & view.mask
    out = np.full(len(cols), np.nan)
    for k, c in enumerate(np.round(cols).astype(int)):
        if c < 1 or c > view.w - 2:
            continue
        col = red[r0:r1, c - 1:c + 2].mean(1) > 0.5
        hit = np.where(col[:-1] & col[1:])[0]
        if len(hit):
            out[k] = r0 + hit[0]
    return out


def hem_rows(view, cols, r0=380, r1=560):
    """Per column: the last row (from r0 down to r1) of the T-shirt's red, its hem; NaN if none."""
    img = view.image
    red = (img[..., 1] < img[..., 0] * CREW_GR) & (img[..., 0] > 0.2) & view.mask
    out = np.full(len(cols), np.nan)
    for k, c in enumerate(np.round(cols).astype(int)):
        if c < 1 or c > view.w - 2:
            continue
        col = red[r0:r1, c - 1:c + 2].mean(1) > 0.5
        hit = np.where(col[:-1] & col[1:])[0]
        if len(hit):
            out[k] = r0 + hit[-1] + 1
    return out


def sheet_hem(P, phis, views):
    """The sheet's hem height at the points P (on the hem, at the angles phis round the body's axis): the front
    panel's for the front, the back panel's for the back; the sides, where the arms hang over the hem in the side
    panel, between the two."""
    fv, bv = views['front'], views['back']
    yf = (fv.base - hem_rows(fv, fv.project(P)[0][:, 0])) / fv.scale
    yb = (bv.base - hem_rows(bv, bv.project(P)[0][:, 0])) / bv.scale
    wf = np.clip(-np.cos(phis), 0, 1) ** 2 * np.isfinite(yf) * (np.abs(np.cos(phis)) > 0.5)
    wb = np.clip(np.cos(phis), 0, 1) ** 2 * np.isfinite(yb) * (np.abs(np.cos(phis)) > 0.5)
    y = (wf * np.nan_to_num(yf) + wb * np.nan_to_num(yb)) / np.where(wf + wb > 0, wf + wb, np.nan)
    return _periodic_fill(y)


def _periodic_fill(y, sigma=2.0):
    ok = np.isfinite(y); n = len(y); i = np.arange(n)
    if ok.sum() < 2:
        return y
    yi = np.interp(i, np.concatenate([i[ok] - n, i[ok], i[ok] + n]), np.tile(y[ok], 3))
    return ndimage.gaussian_filter1d(yi, sigma, mode='wrap')


def crew_pixels(img, mask=None):
    """Pixels the crew band may take: the T-shirt's red, not the skin above it nor the shadow under the chin
    (bake.py 'take'; the back of the band, under the ponytail, fills from its front and sides)."""
    m = (img[..., 1] < img[..., 0] * CREW_GR) & (img[..., 0] > 0.2)
    if mask is not None:
        m &= mask
    return ndimage.binary_erosion(m, iterations=1)


def _shirt_red(img, mask=None):
    m = (img[..., 1] < img[..., 0] * CREW_GR) & (img[..., 0] > 0.2)
    return m if mask is None else m & mask


def _trouser_blue(img, mask=None):
    m = (img[..., 2] > img[..., 0] + 0.03) & (img[..., 0] < 0.4)
    return m if mask is None else m & mask


def shirt_pixels(img, mask=None):
    """Pixels the T-shirt may take (bake.py 'take'): all but the sheet's skin, as for the rest of the cloth,
    except the piping along the raglan seams. The piping is cream and takes the skin rule; left out, the
    T-shirt lost it, and where the rule missed a few of its pixels they printed as blots. Nor the trousers'
    blue: where our hem hangs a little lower than the sheet's it printed a band of it along the hem."""
    from bake import skin_cover
    return (1 - skin_cover(img, mask, min_width=PIPING_PX)) * ~ndimage.binary_dilation(_trouser_blue(img, mask))


def shirt_pixels_mirrored(img, mask=None):
    """What the T-shirt takes from the mirrored side panel (bake.py 'take_mirror'), its +X side: the red only.
    The bare +X arm hangs further back than the side panel's, and the mirrored piping printed a cream blot on
    the back by the armpit; the front and back panels give that side's piping."""
    from bake import skin_cover
    return (1 - skin_cover(img, mask)) * ~ndimage.binary_dilation(_trouser_blue(img, mask))


def trouser_pixels(img, mask=None):
    """Pixels the trousers may take (bake.py 'take'): all but the sheet's skin, as for the rest of the cloth, nor
    the T-shirt's red: where the sheet's hem hangs a little lower than ours the trousers printed a band of it
    under the hem."""
    from bake import skin_cover
    return (1 - skin_cover(img, mask)) * ~ndimage.binary_dilation(_shirt_red(img, mask))


def _hits(head_mesh, c, phi, y):
    """Distance from the vertical axis through c to the skin along each (phi, y) ray; NaN where it misses."""
    import trimesh
    ray = trimesh.ray.ray_triangle.RayMeshIntersector(head_mesh)
    phi = np.ravel(phi); y = np.ravel(y)
    o = np.stack([np.full(len(phi), c[0]), y, np.full(len(phi), c[2])], 1)
    d = np.stack([np.sin(phi), np.zeros(len(phi)), np.cos(phi)], 1)
    loc, ri, _ = ray.intersects_location(o, d, multiple_hits=False)
    r = np.full(len(phi), np.nan)
    r[ri] = np.hypot(*(loc - o[ri])[:, [0, 2]].T)
    return r


def _neck_axis(hd, loop):
    """A point on the neck's vertical axis: the middle of the neck just above the T-shirt, under the jaw."""
    slab = hd['V'][(hd['V'][:, 1] > 1.462) & (hd['V'][:, 1] < 1.476)]
    if not len(slab):
        return loop.mean(0)
    return np.array([(slab[:, 0].min() + slab[:, 0].max()) / 2, 1.47, (slab[:, 2].min() + slab[:, 2].max()) / 2])


def _at_angle(c, pts, phis, vals):
    """vals given at points round the axis through c, interpolated (periodically) at the angles phis."""
    a = np.arctan2(pts[:, 0] - c[0], pts[:, 2] - c[2])
    o = np.argsort(a)
    return np.interp(phis, np.concatenate([a[o] - 2 * np.pi, a[o], a[o] + 2 * np.pi]), np.tile(vals[o], 3))


def extend_neck(parts, jk, neck, rows=4):
    """The template's neck skin stops at the old T-shirt's neckline (the skin under it was cut away), up to
    3 cm above the fitted one at the back: between the two the neck was open. Its edge is drawn straight down,
    a few rings at a time, to NECK_TUCK under the fitted neckline. The new rings blend from the neck's
    weights to the T-shirt's, as the crew band over them does."""
    from parts import boundary_loops, loop_order
    from scipy.spatial import cKDTree
    hd = parts['head']; V, T, W = hd['V'], hd['T'], hd['W']
    edge = loop_order(T, min(boundary_loops(T, len(V)), key=lambda l: V[l, 1].mean()))
    loop = jk['V'][neck]
    c = _neck_axis(hd, loop)
    P = V[edge]
    phi = np.arctan2(P[:, 0] - c[0], P[:, 2] - c[2])
    y_b = np.minimum(_at_angle(c, loop, phi, loop[:, 1]) - NECK_TUCK, P[:, 1] - 0.004)
    _, nj = cKDTree(jk['V']).query(np.column_stack([P[:, 0], y_b, P[:, 2]]))
    n = len(edge); n0 = len(V)
    Vn, Wn = [], []
    for k in range(1, rows + 1):
        t = k / rows
        Vn.append(np.column_stack([P[:, 0], P[:, 1] + t * (y_b - P[:, 1]), P[:, 2]]))
        Wn.append((1 - t) * W[edge] + t * jk['W'][nj])
    Vn = np.vstack(Vn); Wn = np.vstack(Wn)
    Wn /= Wn.sum(1, keepdims=True)
    ring = [edge] + [n0 + k * n + np.arange(n) for k in range(rows)]
    Tn = []
    for a, b in zip(ring[:-1], ring[1:]):
        for j in range(n):
            j2 = (j + 1) % n
            Tn += [(a[j], a[j2], b[j2]), (a[j], b[j2], b[j])]
    Tn = np.array(Tn)
    Va = np.vstack([V, Vn])
    cen = Va[Tn].mean(1); nrm = np.cross(Va[Tn[:, 1]] - Va[Tn[:, 0]], Va[Tn[:, 2]] - Va[Tn[:, 0]])
    flip = ((cen[:, [0, 2]] - c[[0, 2]]) * nrm[:, [0, 2]]).sum(1) < 0
    Tn[flip] = Tn[flip][:, ::-1]
    hd['V'] = Va; hd['T'] = np.vstack([T, Tn]); hd['W'] = np.vstack([W, Wn])
    at = lambda a: int(np.argmin(np.abs(np.angle(np.exp(1j * (phi - a))))))
    print('neck drawn down: edge at front %.3f side %.3f back %.3f -> %.3f %.3f %.3f (%d verts)'
          % (P[at(np.pi), 1], P[at(-np.pi / 2), 1], P[at(0.0), 1], y_b[at(np.pi)], y_b[at(-np.pi / 2)], y_b[at(0.0)], len(Vn)),
          flush=True)


def sheet_neckline(head_mesh, c, phis, views):
    """The sheet's neckline height at each angle round the vertical axis through c (evenly spaced, all round):
    a point on the neck at each angle, looked up in the panel that faces it, the front panel for the front, the
    side panel for the sides and the back (the back panel's is under the ponytail)."""
    rn = _hits(head_mesh, c, phis, np.full(len(phis), 1.47))
    rn = np.where(np.isfinite(rn), rn, np.nanmedian(rn))
    pts = np.stack([c[0] + rn * np.sin(phis), np.full(len(phis), 1.47), c[2] + rn * np.cos(phis)], 1)
    fv, sv = views['front'], views['side']
    yf = (fv.base - neckline_rows(fv, fv.project(pts)[0][:, 0])) / fv.scale
    ys = (sv.base - neckline_rows(sv, sv.project(pts)[0][:, 0])) / sv.scale
    wf = np.clip(-np.cos(phis), 0, 1) ** 2 * np.isfinite(yf)
    ws = (np.sin(phis) ** 2 + np.clip(np.cos(phis), 0, 1) ** 2) * np.isfinite(ys)
    y1 = (wf * np.nan_to_num(yf) + ws * np.nan_to_num(ys)) / np.where(wf + ws > 0, wf + ws, np.nan)
    return _periodic_fill(y1)


def crew_band(parts, jk, neck, views, n=64, rows=5):
    """Band from the fitted T-shirt neckline up to the sheet's (sheet_neckline), round the neck. It lies on the neck
    drawn down by extend_neck."""
    import trimesh
    from scipy.spatial import cKDTree
    hd = parts['head']
    head_mesh = trimesh.Trimesh(hd['V'], hd['T'], process=False)
    loop = jk['V'][neck]
    c = _neck_axis(hd, loop)
    phis = np.linspace(-np.pi, np.pi, n, endpoint=False)
    y0 = _at_angle(c, loop, phis, loop[:, 1])
    r0 = _at_angle(c, loop, phis, np.hypot(loop[:, 0] - c[0], loop[:, 2] - c[2]))
    y_sheet = sheet_neckline(head_mesh, c, phis, views)
    y1 = np.maximum(ndimage.gaussian_filter1d(np.maximum(y_sheet, y0 + 0.003), 1.5, mode='wrap'), y0 + 0.003)
    # rings from the T-shirt's edge to the top edge on the skin; they keep off the neck wherever it is there
    r_top = _hits(head_mesh, c, phis, y1)
    r_top = np.where(np.isfinite(r_top), r_top, r0) + CREW_GAP[1]
    ts = np.linspace(0, 1, rows)
    V = []
    for t in ts:
        y = y0 + t * (y1 - y0)
        s = t * t * (3 - 2 * t)
        r = (1 - s) * r0 + s * r_top
        if 0 < t < 1:
            gap = CREW_GAP[0] * (1 - t) + CREW_GAP[1] * t
            under = _hits(head_mesh, c, phis, y) + gap
            r = np.where(np.isfinite(under), np.maximum(r, under), r)
        V.append(np.stack([c[0] + r * np.sin(phis), y, c[2] + r * np.cos(phis)], 1))
    V = np.concatenate(V)
    T = []
    for i in range(rows - 1):
        for j in range(n):
            a = i * n + j; b = i * n + (j + 1) % n
            T += [(a, b, b + n), (a, b + n, a + n)]
    T = np.array(T)
    cen = V[T].mean(1); nrm = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    flip = ((cen[:, [0, 2]] - c[[0, 2]]) * nrm[:, [0, 2]]).sum(1) < 0
    T[flip] = T[flip][:, ::-1]
    # weights: the T-shirt's at the foot, the neck's at the top edge
    _, nj = cKDTree(jk['V']).query(V); _, nh = cKDTree(hd['V']).query(V)
    tv = np.repeat(ts, n)[:, None]
    W = (1 - tv) * jk['W'][nj] + tv * hd['W'][nh]
    W /= W.sum(1, keepdims=True)
    at = lambda a: int(np.argmin(np.abs(np.angle(np.exp(1j * (phis - a))))))
    print('crew band: T-shirt edge / sheet neckline / top edge, m: front %.3f/%.3f/%.3f side %.3f/%.3f/%.3f '
          'back %.3f/%.3f/%.3f' % tuple(v[at(a)] for a in (np.pi, -np.pi / 2, 0.0) for v in (y0, y_sheet, y1)), flush=True)
    return V, T, W


def watch(parts):
    """The template's wristwatch, moved by the similarity that takes the template arm onto the fitted one."""
    from glbio import Glb
    from meshutil import similarity
    g = Glb(paths.TEMPLATE)
    P = {p['material']: p for p in g.primitives()}['CampusCloth']
    d = np.load('step2_body.npz')
    arm = d['comp'] == list(d['names']).index('handR')
    R, s, t = similarity(d['V0'][arm], parts['handR']['V'])
    V = s * P['POSITION'].astype(float) @ R.T + t
    N = P['NORMAL'].astype(float) @ R.T
    NJ = parts['head']['W'].shape[1]
    J = P['JOINTS_0'].astype(int); Wt = P['WEIGHTS_0'].astype(float)
    W = np.zeros((len(V), NJ))
    for k in range(4):
        np.add.at(W, (np.arange(len(V)), J[:, k]), Wt[:, k])
    W /= W.sum(1, keepdims=True)
    print('watch: arm scale %.3f, turned %.1f deg, at' % (s, np.degrees(np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1)))),
          V.mean(0).round(3), flush=True)
    return dict(V=V, T=P['indices'].reshape(-1, 3).astype(int), W=W, N=N, C=P['COLOR_0'].astype(float))


def ponytail_weights(V, jk, hd, reach=(0.015, 0.04), sigma=2.0):
    """Each ring of the ponytail takes the mean weights of the back of the head, the neck and the T-shirt at its
    height, near the centre line, the same for the whole ring and smoothed from ring to ring: the head's at the
    tie, the chest's where it lies on the T-shirt. On the head bone alone the hanging part stayed put while the
    back swayed under it: the run clip drove it 1.8 cm into the T-shirt, the old model's short ponytail 2.6 mm."""
    P = np.vstack([jk['V'], hd['V']]); Wb = np.vstack([jk['W'], hd['W']])
    behind = P[:, 2] > 0
    ys, ring = np.unique(np.round(V[:, 1], 6), return_inverse=True)
    W = np.zeros((len(ys), Wb.shape[1]))
    for i, Y in enumerate(ys):
        xc = V[ring == i, 0].mean()
        near = behind & (np.abs(P[:, 1] - Y) < reach[0]) & (np.abs(P[:, 0] - xc) < reach[1])
        W[i] = Wb[near].mean(0) if near.any() else Wb[np.argmin(np.abs(P[:, 1] - Y) + np.abs(P[:, 0] - xc))]
    W = ndimage.gaussian_filter1d(W, sigma, axis=0, mode='nearest')
    W /= W.sum(1, keepdims=True)
    return W[ring]


def build(parts, jk, neck, Pc, Tc, tree):
    from refviews import load_views
    views = load_views()
    extend_neck(parts, jk, neck)
    hd = parts['head']
    body = np.vstack([jk['V'], hd['V'][hd['V'][:, 1] < 1.50]])
    V, T, y_top = ponytail(views, body)
    W = ponytail_weights(V, jk, hd)
    parts['ponytail'] = dict(V=V, T=T, W=W, acc=True, mirror=True)
    Vc, Tc_, Wc = crew_band(parts, jk, neck, views)
    parts['crew'] = dict(V=Vc, T=Tc_, W=Wc, take='crew_pixels')
    jk['take'] = 'shirt_pixels'; jk['take_mirror'] = 'shirt_pixels_mirrored'
    parts['trousers']['take'] = 'trouser_pixels'
    parts['watch'] = watch(parts)


# the ponytail gets its own small atlas, baked from its pixels only (step4)
ATLASES = {'ponytail': (['ponytail'], {}, 512)}


def textures():
    pass


def prims(parts, add_prim, first, orient_outward):
    from meshutil import vertex_normals
    p = parts['ponytail']; vm = p['vmap']
    add_prim(p['V'][vm], vertex_normals(p['V'], p['T'])[vm], np.stack([p['uv'][:, 0], 1 - p['uv'][:, 1]], 1), p['Tuv'], p['W'][vm], first)
    w = parts['watch']
    add_prim(w['V'], w['N'], np.zeros((len(w['V']), 2)), w['T'], w['W'], first + 1, colors=w['C'])


def images(add_image, work):
    return [add_image(work + 'tex_ponytail.png')]


def materials(tex):
    (t_pony,) = tex
    return [{'name': 'R03Ponytail', 'pbrMetallicRoughness': {'baseColorTexture': {'index': t_pony}, 'metallicFactor': 0.0, 'roughnessFactor': 0.9},
             'extensions': {'KHR_materials_specular': {'specularFactor': 0.4}}},
            # the template's own watch material: the game takes its colours from the vertices (render_materials.gd)
            {'name': 'CampusCloth', 'pbrMetallicRoughness': {'metallicFactor': 0.0, 'roughnessFactor': 0.83}}]
