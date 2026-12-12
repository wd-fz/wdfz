import sys, numpy as np
from PIL import Image
from refviews import load_views
from regions import ignore_mask
from raster import zbuffer

def overlay(npz, key='V', out='overlay_fit.png'):
    d = np.load(npz)
    V, T = d[key], d['T']
    views = load_views()
    tiles = []
    for k, v in views.items():
        uv, depth = v.project(V)
        zb, tid, bary = zbuffer(uv, depth, T, v.mask.shape)
        sil = tid >= 0
        ig, hm = ignore_mask(v)
        img = v.image * 0.5
        img[..., 0] += 0.5 * (v.mask & ~sil)
        img[..., 2] += 0.6 * (sil & ~v.mask)
        img[..., 1] += 0.25 * (sil & v.mask)
        tiles.append((np.clip(img, 0, 1) * 255).astype(np.uint8))
        iou = (sil & v.mask & ~ig).sum() / ((sil | v.mask) & ~ig).sum()
        print(k, 'IoU (outside ignore)', round(float(iou), 4))
    Image.fromarray(np.concatenate(tiles, 1)).save(out)

if __name__ == '__main__':
    overlay(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'V', sys.argv[3] if len(sys.argv) > 3 else 'overlay_fit.png')
