"""Parametric fits for hands (similarity) and shoes (scaled box-like affine) against view masks."""
import numpy as np
import cv2
from scipy.optimize import minimize
from scipy.spatial.transform import Rotation


def window_sil(V, T, view, win):
    x0, y0, x1, y1 = win
    uv, _ = view.project(V)
    sub = 4
    img = np.zeros(((y1 - y0) * sub, (x1 - x0) * sub), np.uint8)
    pts = np.round((uv[T] - [x0, y0]) * sub * 16).astype(np.int32)
    for p in pts:
        cv2.fillConvexPoly(img, p, 255, shift=4)
    return cv2.resize(img, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA) / 255.0


def iou(a, b):
    return np.minimum(a, b).sum() / max(np.maximum(a, b).sum(), 1e-6)


def fit_group(V, T, pivot, views_targets, mode='hand', static=None, x0=None, occluders=None, scale_reg=0.0):
    """views_targets: list of (view, target window array, window, weight). scale_reg (shoes): weight that holds
    the per-axis scales near the template's (items.py 'shoe_scale_reg')."""
    def transform(theta):
        if mode == 'hand':
            t = theta[:3]; r = theta[3:6]; s = np.exp(theta[6])
            R = Rotation.from_rotvec(r).as_matrix()
            return (s * (V - pivot) @ R.T) + pivot + t
        else:  # shoe: translation, yaw, per-axis scale in the shoe frame
            t = theta[:3]; yaw = theta[3]; sc = np.exp(theta[4:7])
            R = Rotation.from_rotvec([0, yaw, 0]).as_matrix()
            return ((V - pivot) * sc) @ R.T + pivot + t

    def cost(theta):
        W = transform(theta)
        c = 0
        for view, tgt, win, w in views_targets:
            sil = window_sil(W, T, view, win)
            if occluders is not None:
                occ = occluders[view.name]
                sil = sil * (1 - occ)
                tgt = tgt * (1 - occ)
            if static is not None:
                sil = np.maximum(sil, static[view.name])
            c += w * (1 - iou(sil, tgt))
        reg = 0.02 * np.sum(theta[3:] ** 2) + (2.0 * theta[6] ** 2 if mode == 'hand' else 0.0)
        if scale_reg and mode != 'hand':
            reg += scale_reg * np.sum(theta[4:7] ** 2)
        return c + reg

    n = 7
    x0 = np.zeros(n) if x0 is None else x0
    steps = np.array([0.01, 0.01, 0.01, 0.06, 0.06, 0.06, 0.05]) if mode == 'hand' else \
        np.array([0.01, 0.005, 0.01, 0.06, 0.06, 0.06, 0.06])
    simplex = np.vstack([x0] + [x0 + np.eye(n)[k] * steps[k] for k in range(n)])
    res = minimize(cost, x0, method='Nelder-Mead', options={'initial_simplex': simplex, 'maxiter': 700,
                                                             'xatol': 1e-4, 'fatol': 1e-5})
    return transform(res.x), res
