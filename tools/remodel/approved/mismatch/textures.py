"""Albedo corrections from docs/建模与原图差异标注.md.

Only texels covered by a selected group of triangles change. The selection is
made in bind space, rasterised into the triangles' UVs and feathered, so the
UV seams and the rest of the atlas stay as they were. Geometry, UVs, skin and
animation are untouched.

    R01 袖口: the ribbed cuffs carry a grey band that the reference does not
              have. Texels lighter than the navy forearm are scaled towards
              its tone and hue.

R02's cheek streak is not in the albedo: the cheek texels are no darker than
the skin around them, and that skin is split over many small atlas islands.
It is left for a re-bake (see the annotation document).

Run once on the shipped files (the input SHA-256 is checked), then reimport.
"""
import argparse
from io import BytesIO
import json
from pathlib import Path
import sys

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from figures import CAST, joint, parts  # noqa: E402
from gltf import Model, digest  # noqa: E402

LEDGER = Path(__file__).resolve().parent/'textures.json'


def raster(uv, faces, keep, size):
    """Mask of the texels covered by the faces where keep is set."""
    mask = np.zeros((size, size), np.uint8)
    px = np.rint(uv*(size-1)).astype(np.int32)
    for f in faces[keep]:
        cv2.fillConvexPoly(mask, px[f], 1)
    return mask.astype(bool)


def albedo(m, part):
    mat = m.doc['materials'][part.p['material']]
    image = m.doc['textures'][mat['pbrMetallicRoughness']['baseColorTexture']['index']]['source']
    a = np.asarray(Image.open(BytesIO(m.image(image))).convert('RGB')).astype(np.float32)
    mime = m.doc['images'][image].get('mimeType', 'image/jpeg')
    return image, a, mime


def store(m, image, a, mime):
    buf = BytesIO()
    if mime == 'image/png':
        Image.fromarray(np.rint(a).astype(np.uint8)).save(buf, 'PNG', optimize=True)
    else:
        Image.fromarray(np.rint(a).astype(np.uint8)).save(buf, 'JPEG', quality=93, optimize=True)
    m.replace_image(image, buf.getvalue(), mime)


def select(part, w):
    faces = part.m.get(part.p['indices']).reshape(-1, 3)
    uv = part.m.get(part.p['attributes']['TEXCOORD_0']).astype(float)
    return uv, faces, w[faces].mean(1) > .5


def lin_cuffs(m, P):
    suit = P['R01_casualsuit']
    p = suit.pos
    cuff = np.zeros(len(p))
    forearm = np.zeros(len(p))
    for s in 'LR':
        h, e = joint(m, 'Hand'+s), joint(m, 'Elbow'+s)
        axis = (e-h)/np.linalg.norm(e-h)
        d = p-h
        t = d@axis
        r = np.linalg.norm(d-np.outer(t, axis), axis=1)
        cuff = np.maximum(cuff, ((t > -.04) & (t < .075) & (r < .07)).astype(float))
        forearm = np.maximum(forearm, ((t > .11) & (t < .22) & (r < .08)).astype(float))
    image, a, mime = albedo(m, suit)
    size = a.shape[0]
    uv, faces, keep = select(suit, cuff)
    mask = raster(uv, faces, keep, size)
    _, _, ref_keep = select(suit, forearm)
    ref = raster(uv, faces, ref_keep, size)
    target = np.median(a[ref], 0)
    lum = a.mean(2)
    # Only texels lighter than the forearm move; the rib shading stays.
    excess = np.clip(lum/target.mean()-1., 0, None)
    gain = 1/(1+excess)
    hue = target/target.mean()
    moved = a*gain[..., None]
    moved = moved*.5+(moved.mean(2, keepdims=True)*hue)*.5
    w = cv2.GaussianBlur(mask.astype(np.float32), (0, 0), 2.5)*mask
    w = (w*(excess > 0))[..., None]
    before = a[mask].mean(0)
    a = a*(1-w)+moved*w
    store(m, image, a, mime)
    print(f'  R01 cuffs: {int(mask.sum())} texels, mean {np.round(before, 1)} -> {np.round(a[mask].mean(0), 1)}, '
          f'forearm {np.round(target, 1)}')


EDITS = {
    'lin': (CAST/'lin.glb', lin_cuffs),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--only', nargs='*', default=list(EDITS))
    parser.add_argument('--out', type=Path, help='write here instead of in place (preview)')
    args = parser.parse_args()
    ledger = json.loads(LEDGER.read_text()) if LEDGER.exists() else {}
    for key in args.only:
        path, edit = EDITS[key]
        h = digest(path)
        if key in ledger:
            if h == ledger[key]['output']:
                print(key, 'already corrected')
                continue
            if h != ledger[key]['input']:
                raise SystemExit(f'{key}: input {h[:12]} is not the recorded source')
        m = Model(path)
        print(key)
        edit(m, parts(m))
        dst = args.out/path.name if args.out else path
        m.save(dst)
        if not args.out:
            ledger[key] = {'input': h, 'output': digest(path)}
            LEDGER.write_text(json.dumps(ledger, indent=1, sort_keys=True)+'\n')


if __name__ == '__main__':
    main()
