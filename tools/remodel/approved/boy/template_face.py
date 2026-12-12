"""Render the template head and locate the same 478 landmarks on it."""
import paths
import io, json
import numpy as np
from PIL import Image
from glbio import Glb
from raster import zbuffer
from facelm import landmarks

g = Glb(paths.TEMPLATE)
prims = g.primitives()
skin = [p for p in prims if p['material'] == 'Skin'][0]
eyes = [p for p in prims if p['material'] == 'high-poly'][0]
def albedo(name):
    material = next(m for m in g.doc['materials'] if m.get('name') == name)
    slot = material['pbrMetallicRoughness']['baseColorTexture']['index']
    image_id = g.doc['textures'][slot]['source']
    return Image.open(io.BytesIO(g.image_bytes(image_id))).convert('RGB')
tex = albedo(skin['material'])
tex_e = albedo(eyes['material'])
print('tex', tex.size, tex_e.size)

def render(parts, ppm, x0, x1, y0, y1):
    """Front view (camera at -Z looking +Z). Image x right = -X."""
    W = int((x1 - x0) * ppm); H = int((y1 - y0) * ppm)
    allV, allT, allUV, which = [], [], [], []
    off = 0
    for k, (p, t) in enumerate(parts):
        allV.append(p['POSITION']); allT.append(p['indices'] + off); allUV.append(p['TEXCOORD_0'])
        which += [k] * len(p['indices'])
        off += len(p['POSITION'])
    V = np.concatenate(allV); T = np.concatenate(allT); UV = np.concatenate(allUV); which = np.array(which)
    u = (-V[:, 0] - x0) * ppm
    v = (y1 - V[:, 1]) * ppm
    zb, tid, bary = zbuffer(np.stack([u, v], 1), V[:, 2], T, (H, W))
    img = np.full((H, W, 3), 60, np.float32)
    ok = tid >= 0
    tt = T[tid[ok]]
    uvp = (UV[tt] * bary[ok][..., None]).sum(1)
    # normals for shading
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    nn = n[tid[ok]]
    shade = np.clip(0.35 + 0.75 * np.abs(nn[:, 2]), 0, 1.1)
    cols = np.zeros((ok.sum(), 3), np.float32)
    for k, (p, t) in enumerate(parts):
        sel = which[tid[ok]] == k
        arr = np.asarray(t, np.float32)
        th, tw = arr.shape[:2]
        px = np.clip((uvp[sel, 0] % 1) * tw, 0, tw - 1).astype(int)
        py = np.clip((uvp[sel, 1] % 1) * th, 0, th - 1).astype(int)
        cols[sel] = arr[py, px]
    img[ok] = cols * shade[:, None]
    return np.clip(img, 0, 255).astype(np.uint8), (V, T, zb, tid, bary, u, v)

ppm = 4000.0
x0, x1, y0, y1 = -0.12, 0.12, 1.42, 1.76
img, (V, T, zb, tid, bary, u, v) = render([(skin, tex), (eyes, tex_e)], ppm, x0, x1, y0, y1)
Image.fromarray(img).save('template_front.png')
pts, mat = landmarks(img)
print('landmarks', None if pts is None else pts.shape)
# map landmark pixels to 3D template points via barycentric on the hit triangle
H, W = tid.shape
out3d = []
for x, y, z in pts:
    xi, yi = int(np.clip(x, 0, W - 1)), int(np.clip(y, 0, H - 1))
    t = tid[yi, xi]
    if t < 0:
        out3d.append([np.nan] * 3); continue
    b = bary[yi, xi]
    out3d.append((V[T[t]] * b[:, None]).sum(0).tolist())
json.dump({'pixels': pts.tolist(), 'points': out3d, 'ppm': ppm, 'x0': x0, 'y1': y1}, open('template_landmarks.json', 'w'))
from PIL import ImageDraw
im2 = Image.fromarray(img); dr = ImageDraw.Draw(im2)
for x, y, z in pts: dr.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(255, 40, 40))
im2.resize((im2.width // 2, im2.height // 2)).save('template_front_lm.png')
