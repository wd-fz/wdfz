"""Reference views of the item's approved sheet in a metric frame (metres, model faces -Z)."""
import paths
import json
import numpy as np
from PIL import Image
from scipy import ndimage

WORK = paths.WORK
SHEET = paths.SHEET
PANELS = paths.PANELS
HEIGHT = paths.CFG['height']  # top of hair, metres (unchanged from the playable model)


class View:
    def __init__(self, name, reg):
        self.name = name
        a, b = PANELS[name]
        self.offset = a
        self.image = clean(name, np.asarray(Image.open(SHEET).convert('RGB').crop((a, 0, b + 1, 1024))).astype(np.float32) / 255)
        if name != 'close':
            m1 = np.asarray(Image.open(f'{WORK}/mask_isnet-general-use_{name}.png')).astype(np.float32) / 255
            m2 = np.asarray(Image.open(f'{WORK}/mask_u2net_human_seg_{name}.png')).astype(np.float32) / 255
            self.matte = m1
            self.mask = (0.6 * m1 + 0.4 * m2) > 0.5
            self.scale = reg['scale']
            self.base = reg['bottom'] + 1
            self.cx = reg['cx']
        self.h, self.w = self.image.shape[:2]

    # metric -> panel pixel
    def project(self, P):
        P = np.asarray(P, float)
        if self.name == 'front':
            u = self.cx - P[..., 0] * self.scale
            d = P[..., 2]
        elif self.name == 'back':
            u = self.cx + P[..., 0] * self.scale
            d = -P[..., 2]
        elif self.name == 'side':
            u = self.cx + P[..., 2] * self.scale
            d = P[..., 0]
        elif self.name == 'right':  # mirrored side view for the person's right side (+X)
            u = self.cx + P[..., 2] * self.scale
            d = -P[..., 0]
        v = self.base - P[..., 1] * self.scale
        return np.stack([u, v], -1), d

    def direction(self):
        """Unit vector from the subject toward this view's camera."""
        return {'front': np.array([0, 0, -1.]), 'back': np.array([0, 0, 1.]),
                'side': np.array([-1., 0, 0]), 'right': np.array([1., 0, 0])}[self.name]


def accessories():
    import importlib
    return importlib.import_module(paths.CFG['accessories'])


def clean(name, img):
    """A panel with what the item's accessories remove from it (R02: the glasses frame, painted over)."""
    acc = accessories()
    return acc.clean(name, img) if hasattr(acc, 'clean') else img


def accessory_mask(view):
    """Pixels of a panel that show the item's accessories (None: no such pixels are marked)."""
    acc = accessories()
    return acc.mask(view) if hasattr(acc, 'mask') else None


def load_views():
    reg = json.load(open(paths.WORK + '/registration.json'))
    return {k: View(k, reg[k]) for k in ('front', 'side', 'back')}


def with_right(views):
    """The panels plus the side panel mirrored for the person's other side (+X): one side photo serves both."""
    import copy
    out = dict(views)
    r = copy.copy(views['side']); r.name = 'right'
    out['right'] = r
    return out


def signed_distance(mask):
    inside = ndimage.distance_transform_edt(mask)
    outside = ndimage.distance_transform_edt(~mask)
    return outside - inside  # negative inside
