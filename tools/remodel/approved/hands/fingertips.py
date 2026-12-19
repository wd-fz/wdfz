"""Even out the darkened fingertips of the V01–V08 hand skin.

The palm projection left the last phalanx of each finger visibly darker than
the rest of the finger (docs/建模与原图差异标注.md, V01). The approved V01
hands keep an even skin tone to the tips. Only the albedo texels covered by
the distal phalanges change: each channel is scaled towards the middle
phalanges of the same hand, with a soft edge across the joint crease.
Geometry, UVs, skin and animation are untouched. Run after build.py.
"""
import argparse
from io import BytesIO
from pathlib import Path
import sys

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'mismatch'))
from gltf import Model  # noqa: E402

DEST = Path(__file__).resolve().parents[4]/'assets/campus/hands/approved'
ROLES = ('lin', 'shen', 'qiao', 'xu')
TIPS = [f'F{i}_3' for i in range(1, 6)]
MIDDLE = [f'F{i}_2' for i in range(1, 6)]


def coverage(uv, faces, weight, size):
    """Per-texel average of a vertex weight over the triangles that cover it."""
    acc = np.zeros((size, size), np.float32)
    hit = np.zeros((size, size), np.float32)
    px = uv*(size-1)
    for f in faces:
        w = float(weight[f].mean())
        tri = np.rint(px[f]).astype(np.int32)
        m = np.zeros((size, size), np.uint8)
        cv2.fillConvexPoly(m, tri, 1)
        acc += m*w
        hit += m
    return np.where(hit > 0, acc/np.maximum(hit, 1), 0.), hit > 0


def fix(path, strength):
    m = Model(path)
    prim = next(p for _, _, _, mat, p in m.primitives() if mat == 'Hand skin')
    mat = m.doc['materials'][prim['material']]
    image = m.doc['textures'][mat['pbrMetallicRoughness']['baseColorTexture']['index']]['source']
    albedo = np.asarray(Image.open(BytesIO(m.image(image))).convert('RGB')).astype(np.float32)
    size = albedo.shape[0]
    uv = m.get(prim['attributes']['TEXCOORD_0']).astype(float)
    faces = m.get(prim['indices']).reshape(-1, 3)
    tip, _ = coverage(uv, faces, m.bone_weight(prim, TIPS), size)
    mid, _ = coverage(uv, faces, m.bone_weight(prim, MIDDLE), size)
    tip = cv2.GaussianBlur(tip, (0, 0), 3)
    # The darkening is patchy (background grey bled in at the silhouette of
    # the projection), so the median tone barely moves. Lift only the texels
    # darker than the middle phalanges, towards their tone and hue.
    target = np.median(albedo[mid > .6], 0)
    lum = albedo.mean(2, keepdims=True)
    lift = np.clip(target.mean()/np.maximum(lum, 1), 1., 1.7)
    tinted = albedo*lift
    # Grey shadow carries little red: pull its hue towards the skin as well.
    hue = target/target.mean()
    tinted = tinted*(1-.5*(lift-1)/.7) + (lum*lift*hue)*(.5*(lift-1)/.7)
    weight = np.clip(tip*1.25, 0, 1)[..., None]*strength
    out = albedo*(1-weight)+np.clip(tinted, 0, 255)*weight
    gain = float((lift[tip > .6]).mean())
    buf = BytesIO()
    Image.fromarray(np.rint(out).astype(np.uint8)).save(buf, 'JPEG', quality=92, optimize=True)
    m.replace_image(image, buf.getvalue(), 'image/jpeg')
    m.save(path)
    return gain, int((tip > .6).sum())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=DEST)
    parser.add_argument('--strength', type=float, default=.85)
    args = parser.parse_args()
    for role in ROLES:
        for side in 'LR':
            gain, texels = fix(args.output/f'{role}_{side}.glb', args.strength)
            print(role, side, f'mean lift {gain:.3f}', texels, 'texels')


if __name__ == '__main__':
    main()
