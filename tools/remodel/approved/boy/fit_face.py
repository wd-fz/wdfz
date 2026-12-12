"""Warp the template head so its features sit on the approved photo."""
import paths
import json
import numpy as np
from scipy.spatial import cKDTree
from refviews import load_views

lm = json.load(open('face_landmarks.json'))
tl = json.load(open('template_landmarks.json'))


def close_to_front():
    F = np.array(lm['front']); C = np.array(lm['close'])
    A = C[:468, :2]; B = F[:468, :2]
    ma, mb = A.mean(0), B.mean(0)
    U, S, Vt = np.linalg.svd((A - ma).T @ (B - mb))
    R = (U @ Vt).T
    s = S.sum() / ((A - ma) ** 2).sum()
    t = mb - s * R @ ma
    return s, R, t


def targets(views):
    """Metric 3-D targets for the 478 landmarks (x, y from the photo; z from the template plus
    the photo's relative depth, and the side-view profile on the midline)."""
    f = views['front']
    s, R, t = close_to_front()
    C = np.array(lm['close'])
    xy = (s * (R @ C[:, :2].T)).T + t  # front panel px
    X = -(xy[:, 0] - f.cx) / f.scale
    Y = (f.base - xy[:, 1]) / f.scale
    dz_r = C[:, 2] * s / f.scale  # metric, relative
    tp = np.array(tl['points'])
    dz_t = np.array(tl['pixels'])[:, 2] / tl['ppm']
    return np.stack([X, Y], 1), dz_r, dz_t, tp


def side_profile(views):
    """Frontmost Z of the side silhouette for each pixel row."""
    sv = views['side']
    rows = {}
    for v in range(sv.h):
        cols = np.where(sv.mask[v])[0]
        if len(cols):
            rows[v] = (cols[0] - sv.cx) / sv.scale
    return rows


MIDLINE = [10, 151, 9, 8, 168, 6, 197, 195, 5, 4, 1, 19, 94, 2, 164, 0, 11, 12, 13, 14, 15, 16, 17, 18, 200, 199, 175, 152]
PROFILE = [9, 8, 168, 6, 197, 195, 5, 4, 1, 2, 164, 0, 17, 18, 200, 199, 175, 152]


def similarity3(A, B, w=None):
    """Least-squares s,R,t with B ~ s R A + t."""
    w = np.ones(len(A)) if w is None else w
    W = w / w.sum()
    ma = (A * W[:, None]).sum(0); mb = (B * W[:, None]).sum(0)
    A0 = A - ma; B0 = B - mb
    H = (A0 * W[:, None]).T @ B0
    U, S, Vt = np.linalg.svd(H)
    D = np.eye(3); D[2, 2] = np.sign(np.linalg.det(Vt.T @ U.T))
    R = Vt.T @ D @ U.T
    s = (S * np.diag(D)).sum() / (W[:, None] * A0 ** 2).sum()
    t = mb - s * R @ ma
    return s, R, t


PROFILE_LOW = [6, 197, 195, 5, 4, 1, 2, 164, 0, 17, 18, 200, 199, 175, 152]


def face_targets(views):
    xy, dz_r, dz_t, tp = targets(views)
    prof = side_profile(views)
    sv = views['side']
    pz = []
    for i in PROFILE_LOW:
        row = int(round(sv.base - xy[i, 1] * sv.scale))
        pz.append(prof[row])
    # R05 profile in the side frame, adjusting for the chin sitting higher than in the front panel.
    pz=(np.array(paths.CFG.get("profile", [333,332,330,328,326,327,334,336,335.5,341,344,344.5,345.5,348,354]))-sv.cx)/sv.scale
    # depth scale of the photo's relative depths, anchored on the measured profile
    A = np.stack([np.ones(len(PROFILE_LOW)), dz_r[PROFILE_LOW] - dz_r[1]], 1)
    z0, alpha = np.linalg.lstsq(A, pz, rcond=None)[0]
    alpha = np.clip(alpha,.89,1.055)
    Zmp = z0 + alpha * (dz_r - dz_r[1])
    tgt = np.column_stack([xy, Zmp])
    return tgt, tp, dict(zip(PROFILE_LOW, pz)), alpha


def warp_head(Vh, views, eye_sets):
    """Return warped head vertices and the per-eye translations."""
    from scipy.interpolate import RBFInterpolator
    tgt, tp, prof, alpha = face_targets(views)
    ok = ~np.isnan(tp).any(1)
    idx = np.where(ok)[0][:468]
    # rigid+scale alignment from x,y (photo) and midline profile depths
    w = np.ones(len(idx))
    s, R, t = similarity3(tp[idx], tgt[idx], w)
    aligned = (s * (R @ tp.T)).T + t
    Va = (s * (R @ Vh.T)).T + t
    # residual targets: x,y from photo; z blends the aligned template and the photo depth
    goal = aligned.copy()
    goal[:, :2] = tgt[:, :2]
    goal[:, 2] = 0.5 * aligned[:, 2] + 0.5 * tgt[:, 2]
    for i, z in prof.items():
        goal[i, 2] = z
    disp = goal[idx] - aligned[idx]
    # pins: back of skull, top, neck; hold them where the similarity put them
    c = aligned[idx].mean(0)
    rel = Va - c
    pin_sel = (rel[:, 2] > 0.035) | (rel[:, 1] < -0.115)
    pins = Va[pin_sel][::6]
    P = np.vstack([aligned[idx], pins])
    D = np.vstack([disp, np.zeros((len(pins), 3))])
    rbf = RBFInterpolator(P, D, kernel='thin_plate_spline', smoothing=2e-6)
    Vw = Va + rbf(Va)
    eyes = []
    for E in eye_sets:
        Ea = (s * (R @ E.T)).T + t
        cen = Ea.mean(0)
        d = rbf(cen[None])[0]
        eyes.append(Ea + d)
    info = dict(scale=s, rotation=R.tolist(), translation=t.tolist(), alpha=alpha,
                residual=np.abs(disp).max(0).tolist())
    return Vw, eyes, info, (s, R, t, rbf)
