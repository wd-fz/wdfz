"""Ignore regions and hair masks on the reference views (panel pixels)."""
import numpy as np
from scipy import ndimage
import cv2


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
    # remove dilation into face/skin: keep only where hair or background-adjacent
    if view.name == 'front':
        ig[145:207, 120:270] = True       # stand collar and polo collar
    elif view.name == 'back':
        ig[140:172, 135:255] = True       # collar and strap at the nape
    elif view.name == 'side':
        ig[140:178, 105:205] = True       # collar
        ig[326:380, 60:100] = True        # camera
        cv2.line(ig.view(np.uint8), (86, 332), (106, 240), 1, 9)  # strap leaving the chest
        ig = ig.astype(bool)
    return ig, hm
