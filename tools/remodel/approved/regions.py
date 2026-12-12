"""Ignore regions and hair masks on the reference views (panel pixels)."""
import numpy as np
from scipy import ndimage
import cv2
import paths


def luminance(img):
    return img[..., 0] * 0.299 + img[..., 1] * 0.587 + img[..., 2] * 0.114


def hair_mask(view, neck_row=150):
    """Dark pixels of the person above the neck that connect to the crown."""
    L = luminance(view.image)
    m = view.mask.copy()
    dark = (L < 0.20) & (view.matte > 0.15)
    dark[neck_row:] = False
    lab, n = ndimage.label(dark)
    rows = np.where(view.mask.any(1))[0]
    top = rows[0]
    keep = np.zeros_like(dark)
    for k in range(1, n + 1):
        comp = lab == k
        ys = np.where(comp.any(1))[0]
        if ys[0] <= top + 12 and comp.sum() > 200:
            keep |= comp
    keep = ndimage.binary_closing(keep, iterations=2)
    keep = ndimage.binary_fill_holes(keep)
    return keep


def ignore_mask(view):
    ig = np.zeros(view.mask.shape, bool)
    hm = hair_mask(view)
    ig |= ndimage.binary_dilation(hm, iterations=3)
    # the item's own regions: collars and accessories that are modelled apart
    for r0, r1, c0, c1 in paths.CFG.get('ignore', {}).get(view.name, []):
        ig[r0:r1, c0:c1] = True
    from refviews import accessory_mask
    am = accessory_mask(view)
    if am is not None:
        ig |= am
    lines = paths.CFG.get('ignore_lines', {}).get(view.name, [])
    if lines:
        ig = ig.astype(np.uint8)
        for a, b, wd in lines:
            cv2.line(ig, a, b, 1, wd)
        ig = ig.astype(bool)
    return ig, hm
