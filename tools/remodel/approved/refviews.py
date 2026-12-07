"""Reference views of the approved R01 sheet in a metric frame (metres, model faces -Z)."""
import paths
import json
import numpy as np
from PIL import Image
from scipy import ndimage

R01 = paths.WORK
SHEET = paths.SHEET
PANELS = {'front': (1, 382), 'side': (386, 663), 'back': (667, 1038), 'close': (1041, 1535)}
HEIGHT = 1.735  # top of hair, metres (unchanged from the playable model)


class View:
    def __init__(self, name, reg):
        self.name = name
        a, b = PANELS[name]
        self.offset = a
        self.image = np.asarray(Image.open(SHEET).convert('RGB').crop((a, 0, b + 1, 1024))).astype(np.float32) / 255
        if name != 'close':
            m1 = np.asarray(Image.open(f'{R01}/mask_isnet-general-use_{name}.png')).astype(np.float32) / 255
            m2 = np.asarray(Image.open(f'{R01}/mask_u2net_human_seg_{name}.png')).astype(np.float32) / 255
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


def load_views():
    reg = json.load(open(paths.WORK + '/registration.json'))
    return {k: View(k, reg[k]) for k in ('front', 'side', 'back')}


def signed_distance(mask):
    inside = ndimage.distance_transform_edt(mask)
    outside = ndimage.distance_transform_edt(~mask)
    return outside - inside  # negative inside
