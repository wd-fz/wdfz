"""Small numpy rasterizers: silhouettes and z-buffers for orthographic views."""
import numpy as np
import cv2


def silhouette(uv, tris, shape, sub=4):
    """uv: (N,2) pixel coords (x right, y down). Returns uint8 mask."""
    h, w = shape
    img = np.zeros((h * sub, w * sub), np.uint8)
    pts = np.round(uv[tris] * sub * 16).astype(np.int32)
    for p in pts:
        cv2.fillConvexPoly(img, p, 255, lineType=cv2.LINE_8, shift=4)
    return cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA)


def zbuffer(uv, depth, tris, shape, attr=None):
    """Nearest-depth rasterization (smaller depth = closer). Returns depth map and triangle id map
    and barycentric coords."""
    h, w = shape
    zb = np.full((h, w), np.inf, np.float32)
    tid = np.full((h, w), -1, np.int32)
    bary = np.zeros((h, w, 3), np.float32)
    P = uv[tris]  # (T,3,2)
    Z = depth[tris]
    x0 = np.clip(np.floor(P[:, :, 0].min(1)).astype(int), 0, w - 1)
    x1 = np.clip(np.ceil(P[:, :, 0].max(1)).astype(int), 0, w - 1)
    y0 = np.clip(np.floor(P[:, :, 1].min(1)).astype(int), 0, h - 1)
    y1 = np.clip(np.ceil(P[:, :, 1].max(1)).astype(int), 0, h - 1)
    for t in range(len(tris)):
        if x1[t] < x0[t] or y1[t] < y0[t]:
            continue
        xs = np.arange(x0[t], x1[t] + 1) + 0.5
        ys = np.arange(y0[t], y1[t] + 1) + 0.5
        X, Y = np.meshgrid(xs, ys)
        (ax, ay), (bx, by), (cx, cy) = P[t]
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-12:
            continue
        l0 = ((by - cy) * (X - cx) + (cx - bx) * (Y - cy)) / den
        l1 = ((cy - ay) * (X - cx) + (ax - cx) * (Y - cy)) / den
        l2 = 1 - l0 - l1
        inside = (l0 >= -1e-6) & (l1 >= -1e-6) & (l2 >= -1e-6)
        if not inside.any():
            continue
        z = l0 * Z[t, 0] + l1 * Z[t, 1] + l2 * Z[t, 2]
        sl = (slice(y0[t], y1[t] + 1), slice(x0[t], x1[t] + 1))
        cur = zb[sl]
        upd = inside & (z < cur)
        if upd.any():
            cur[upd] = z[upd]
            tid[sl][upd] = t
            bb = bary[sl]
            bb[upd] = np.stack([l0[upd], l1[upd], l2[upd]], -1)
    return zb, tid, bary
