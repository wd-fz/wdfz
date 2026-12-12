"""Unlit textured orthographic preview of the skin and cloth parts (for checking against the sheet; accessories left out)."""
import paths
import json
import numpy as np, pickle, sys
from PIL import Image
from raster import zbuffer

W = paths.WORK + '/'


def load_textures():
    return {k: np.asarray(Image.open(W + f'tex_{k}.png').convert('RGB')).astype(np.float32) / 255 for k in ('skin', 'cloth')}


def gather(parts):
    """Flatten the atlas parts into (V, T, UV, texture id) with per-vertex UVs; accessories are left out."""
    Vs, Ts, UVs, TX = [], [], [], []
    off = 0
    names = ['skin', 'cloth']
    for k, p in parts.items():
        if 'atlas' not in p:
            continue
        V = p['V'][p['vmap']]; T = p['Tuv']; uv = np.stack([p['uv'][:, 0], 1 - p['uv'][:, 1]], 1)
        Vs.append(V); Ts.append(T + off); UVs.append(uv); TX.append(np.full(len(T), names.index(p['atlas']))); off += len(V)
    return np.vstack(Vs), np.vstack(Ts), np.vstack(UVs), np.concatenate(TX)


def render(parts, view='front', ppm=555.62, size=(1024, 380), base_px=980, cx=194.8, yaw=0.0):
    tex = load_textures(); order = ['skin', 'cloth']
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
    reg = json.load(open(W + 'registration.json'))
    top, bot = [], []
    for name in ('front', 'side', 'back'):
        a, b = paths.PANELS[name]; r = reg[name]
        top.append(sheet[:, a:b + 1])
        bot.append(render(parts, name, r['scale'], (1024, b - a + 1), r['bottom'] + 1, r['cx']))
    top = np.concatenate(top, 1); bot = np.concatenate(bot, 1)
    out = np.concatenate([top, np.ones((1024, 8, 3)), bot], 1)
    Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).save(W + 'compare_tex.png')
    print(out.shape)
