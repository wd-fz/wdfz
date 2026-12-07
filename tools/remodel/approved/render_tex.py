"""Unlit textured orthographic preview of the assembled R01 parts (for checking against the sheet)."""
import paths
import numpy as np, pickle, sys
from PIL import Image
from raster import zbuffer
from acc_tex import camera_uvs

W = paths.WORK + '/'


def load_textures():
    tex = {k: np.asarray(Image.open(W + f'tex_{k}.png').convert('RGB')).astype(np.float32) / 255
           for k in ('skin', 'cloth', 'camera', 'strap')}
    return tex


def gather(parts):
    """Flatten parts into (V, T, UV, texture id) with per-vertex UVs."""
    Vs, Ts, UVs, TX = [], [], [], []
    off = 0
    names = ['skin', 'cloth', 'camera', 'strap']
    for k, p in parts.items():
        if 'atlas' in p:
            V = p['V'][p['vmap']]; T = p['Tuv']; uv = np.stack([p['uv'][:, 0], 1 - p['uv'][:, 1]], 1)
            t = names.index(p['atlas'])
        elif k == 'strap':
            V = p['V']; T = p['T']; uv = np.stack([p['UV'][:, 0], (p['UV'][:, 1] * p['length'] / 0.152) % 1.0], 1)
            t = 3
        elif k == 'camera_body':
            V = p['V']; T = p['T']; uv, _ = camera_uvs(p['faces'], [], p['V'], np.zeros((0, 3)), (0, 0), 1)
            t = 2
        elif k == 'camera_lens':
            V = p['V']; T = p['T']; _, uv = camera_uvs(np.array([]), p['kind'], np.zeros((0, 3)), p['V'], p['centre'], p['radius'])
            t = 2
        else:
            continue
        Vs.append(V); Ts.append(T + off); UVs.append(uv); TX.append(np.full(len(T), t)); off += len(V)
    return np.vstack(Vs), np.vstack(Ts), np.vstack(UVs), np.concatenate(TX)


def render(parts, view='front', ppm=555.62, size=(1024, 380), base_px=980, cx=194.8, yaw=0.0):
    tex = load_textures(); order = ['skin', 'cloth', 'camera', 'strap']
    V, T, UV, TX = gather(parts)
    a = np.radians(yaw)
    R = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
    Q = V @ R.T
    if view == 'front':
        u = cx - Q[:, 0] * ppm; d = Q[:, 2]
    elif view == 'back':
        u = cx + Q[:, 0] * ppm; d = -Q[:, 2]
    elif view == 'side':
        u = cx + Q[:, 2] * ppm; d = Q[:, 0]
    v = base_px - Q[:, 1] * ppm
    h, w = size
    zb, tid, bary = zbuffer(np.stack([u, v], 1), d, T, (h, w))
    img = np.full((h, w, 3), 0.17, np.float32)
    ok = tid >= 0
    t = tid[ok]; b = bary[ok]
    uv = (UV[T[t]] * b[..., None]).sum(1)
    col = np.zeros((len(t), 3), np.float32)
    for k, name in enumerate(order):
        m = TX[t] == k
        if not m.any():
            continue
        tx = tex[name]
        x = np.clip((uv[m, 0] * tx.shape[1]).astype(int), 0, tx.shape[1] - 1)
        y = np.clip((uv[m, 1] * tx.shape[0]).astype(int), 0, tx.shape[0] - 1)
        col[m] = tx[y, x]
    img[ok] = col
    return img


if __name__ == '__main__':
    parts = pickle.load(open(W + 'step4.pkl', 'rb'))
    sheet = np.asarray(Image.open(paths.SHEET).convert('RGB')).astype(np.float32) / 255
    f = render(parts, 'front', 555.62, (1024, 382), 980, 194.8)
    s = render(parts, 'side', 552.74, (1024, 278), 977, 166.2)
    b = render(parts, 'back', 551.59, (1024, 372), 977, 192.8)
    top = np.concatenate([sheet[:, 1:383], sheet[:, 386:664], sheet[:, 667:1039]], 1)
    bot = np.concatenate([f, s, b], 1)
    out = np.concatenate([top, np.ones((1024, 8, 3)), bot], 1)
    Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).save(W + 'compare_tex.png')
    print(out.shape)
