"""Hands keep the template's shape and texture detail; only their colour is matched to the approved sheet."""
import io
import numpy as np
import scipy.sparse.csgraph as cg
from PIL import Image
from meshutil import adjacency


def skin_primitive(g):
    """The template's Skin primitive and its base-colour image (float RGB, rows = v)."""
    prim = {p['material']: p for p in g.primitives()}['Skin']
    mat = [m for m in g.doc['materials'] if m['name'] == 'Skin'][0]
    tex = g.doc['textures'][mat['pbrMetallicRoughness']['baseColorTexture']['index']]
    img = np.asarray(Image.open(io.BytesIO(g.image_bytes(tex['source']))).convert('RGB')).astype(np.float32) / 255
    return prim, img


def hand_corner_uvs(s1, prim):
    """Template UVs at the three corners of every hand triangle, in the order the hand parts keep them."""
    Ts = s1['T']
    n, lab = cg.connected_components(adjacency(Ts, len(s1['welded'])))
    tri_uv = prim['TEXCOORD_0'][prim['indices'].reshape(-1, 3)]
    out = {}
    for k in range(n):
        sel = lab == k
        if sel.sum() > 3000:
            continue                                   # the head
        name = 'handL' if s1['welded'][sel, 0].mean() > 0 else 'handR'
        out[name] = tri_uv[sel[Ts[:, 0]]]
    return out


def sample(img, uv):
    """Bilinear sample at glTF UVs (origin top-left)."""
    h, w = img.shape[:2]
    x = np.clip(uv[:, 0] * w - 0.5, 0, w - 1.001); y = np.clip(uv[:, 1] * h - 0.5, 0, h - 1.001)
    x0 = x.astype(int); y0 = y.astype(int); fx = (x - x0)[:, None]; fy = (y - y0)[:, None]
    return ((img[y0, x0] * (1 - fx) + img[y0, x0 + 1] * fx) * (1 - fy)
            + (img[y0 + 1, x0] * (1 - fx) + img[y0 + 1, x0 + 1] * fx) * fy)


def photo_skin_stats(views, points, skin_mask):
    """Mean and spread of the skin pixels around the given body points in the front and back panels."""
    px = []
    for name in ('front', 'back'):
        v = views[name]
        uv, _ = v.project(points)
        x0, y0 = np.floor(uv.min(0)).astype(int) - 4; x1, y1 = np.ceil(uv.max(0)).astype(int) + 4
        m = skin_mask(v)[max(y0, 0):y1, max(x0, 0):x1] > 0.6
        px.append(v.image[max(y0, 0):y1, max(x0, 0):x1][m])
    px = np.vstack(px)
    return px.mean(0), px.std(0)
