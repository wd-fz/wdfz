import paths
import json, sys
import numpy as np
from PIL import Image
from glbio import Glb
from raster import silhouette

R01 = paths.WORK
PANELS = {'front': (1, 382), 'side': (386, 663), 'back': (667, 1038), 'close': (1041, 1535)}
H = 1.735


def mask(name, model='isnet-general-use'):
    return np.asarray(Image.open(f'{R01}/mask_{model}_{name}.png')).astype(np.float32) / 255


def extents(m):
    rows = np.where(m.max(1) > .5)[0]
    return rows[0], rows[-1]


def main():
    g = Glb(paths.TEMPLATE)
    prims = g.primitives()
    V = np.concatenate([p['POSITION'] for p in prims])
    T = []
    off = 0
    for p in prims:
        T.append(p['indices'] + off)
        off += len(p['POSITION'])
    T = np.concatenate(T)
    reg = {}
    out = []
    for view in ['front', 'side', 'back']:
        m = mask(view)
        top, bot = extents(m)
        s = (bot + 1 - top) / H  # px per metre (soles at bot+1 boundary)
        h, w = m.shape
        # template projection to this view
        if view == 'front':
            hx = -V[:, 0]
        elif view == 'back':
            hx = V[:, 0]
        else:
            hx = V[:, 2]
        # vertical: y px = (bot+1) - y*s
        vy = (bot + 1) - V[:, 1] * s
        # horizontal offset: search best IoU
        best = None
        for cx in np.arange(w * 0.4, w * 0.6, 1.0):
            uv = np.stack([cx + hx * s, vy], 1)
            sil = silhouette(uv, T, m.shape, sub=1) / 255.0
            iou = (np.minimum(sil, m).sum()) / (np.maximum(sil, m).sum())
            if best is None or iou > best[0]:
                best = (iou, cx, sil)
        iou, cx, sil = best
        reg[view] = {'top': int(top), 'bottom': int(bot), 'scale': float(s), 'cx': float(cx), 'iou': float(iou)}
        print(view, reg[view])
        a, b = PANELS[view]
        img = np.asarray(Image.open(paths.SHEET).convert('RGB').crop((a, 0, b + 1, 1024))).astype(float)
        ov = img * 0.55
        ov[..., 0] += 110 * (m > .5)
        ov[..., 2] += 140 * (sil > .5)
        out.append(np.clip(ov, 0, 255).astype(np.uint8))
    json.dump(reg, open('registration.json', 'w'), indent=1)
    Image.fromarray(np.concatenate(out, 1)).save('overlay_template.png')


main()
