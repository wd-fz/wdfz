"""Ignore regions and hair masks on the reference views (panel pixels)."""
import numpy as np
from scipy import ndimage
import cv2
import paths


def luminance(img):
    return img[..., 0] * 0.299 + img[..., 1] * 0.587 + img[..., 2] * 0.114


def hair_mask(view, neck_row=150):
    """Use the hand-traced fringe, including the fine gaps across the forehead."""
    name = getattr(view, 'name', 'close')
    if name == 'right':
        name = 'side'
    mask = cv2.imread(f'{paths.WORK}/hair_{name}.png', cv2.IMREAD_GRAYSCALE)
    if mask is None:
        raise FileNotFoundError(f'Missing hair mask for {name}')
    return mask > 127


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
