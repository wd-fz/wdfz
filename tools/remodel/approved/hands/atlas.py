"""Verified V sheets, metric glTF output, surface normal and UV helpers."""
import hashlib
import json
from pathlib import Path
import struct
import sys

import cv2
import numpy as np
from PIL import Image

REMODEL = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REMODEL))
from student_cast import GLB, ROOT, color
from student_model import embed_image
from first_person_hands import Geometry, emit

HANDS = ROOT / 'assets/campus/hands'
DEST = HANDS / 'approved'
SHA = [
    '6ef88e37aa749b563b22d70be5e419fcd14fa7088aa07442d18416302aeb09bc',
    'e7e92503830bb3960760b80b00496db5e84a8b65c3190b9cdbf51962b85c9c84',
    'fd3bc4d8c567519802743e4452b266edc9f6404fe180bc81e16bb3e247bc089b',
    'f07e0116976db29f851e934938d721a0e92d0c28e757d424e82351d2cbfd6b39',
    '41e5fded6fab91f71ff49da1d488b871d5963cbe64ff96d4eb7772e5bffb17f0',
    '8911261e1aef1c9946b4421872861505c590b14b8624e54568f1c4f00c7e07e5',
    '584767699e1350b70aaf86965588db064c4bd785acfa5d93469e55fb43be6080',
    'dd5ad7aa591161aa909d7617f3e7c7febebd558376cfae3063168224ddecbc6f',
]
SHEETS = {}
# Landmarks below refer to a 1000px-wide contact sheet. Sample at native resolution.
SCALE = 1.536


def verify(folder):
    cv2.setNumThreads(1)
    for number, expected in enumerate(SHA, 1):
        path, = folder.glob(f'V{number:02d}*.png')
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(f'Unexpected file for V{number:02d}')
        SHEETS[number] = np.asarray(Image.open(path).convert('RGB'))


def rgb(data):
    return np.uint8(np.clip(data, 0, 255))


def patch(sheet, corners, w=192, h=192, gain=1.):
    """Rectify clockwise corners starting at the upper left."""
    pts = np.float32(corners).reshape(-1, 2)
    mapping = cv2.getPerspectiveTransform(pts*SCALE, np.float32([[0,0],[w-1,0],[w-1,h-1],[0,h-1]]))
    return rgb(cv2.warpPerspective(SHEETS[sheet], mapping, (w,h), flags=cv2.INTER_CUBIC)*gain)


def micro_normal(image, stock=None, amount=.35):
    lum = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY).astype('float32') / 255
    detail = cv2.GaussianBlur(lum,(3,3),.55) - cv2.GaussianBlur(lum,(0,0),5.)
    y,x = np.gradient(detail)
    n = np.stack([-x*amount, y*amount, np.ones_like(x)], axis=2)
    if stock:
        normal = np.asarray(Image.open(stock).convert('RGB'), dtype='float32')/127.5-1
        h,w = lum.shape
        nh,nw = normal.shape[:2]
        n[:,:,:2] += .47*np.tile(normal, (1+h//nh,1+w//nw,1))[:h,:w,:2]
    n /= np.linalg.norm(n,axis=2,keepdims=True)
    return rgb(127.5*(n+1))


class Library(GLB):
    def __init__(self):
        super().__init__()
        self.doc['materials'] = []
        self.doc['asset']['generator'] = 'WDFZ V01–V08 · articulated UV reconstruction'
        self.doc['nodes'] = [{'name':'Hands', 'children':[]}]
        self.materials = {}

    def material(self, name, tint='ffffff', image=None, rough=.74, metal=0., normal=None, glow=0., both=False):
        if name in self.materials:
            return self.materials[name]
        pbr = dict(baseColorFactor=[*color(tint),1.], metallicFactor=metal, roughnessFactor=rough)
        mat = dict(name=name, pbrMetallicRoughness=pbr, doubleSided=both)
        if image is not None:
            texture = embed_image(self, name, Image.fromarray(image), False)
            pbr['baseColorTexture'] = dict(index=texture)
            if glow:
                mat.update(emissiveFactor=[glow]*3,emissiveTexture=dict(index=texture))
        if normal is not None:
            h,w = normal.shape[:2]
            if w>384:
                normal = cv2.resize(normal,(w//2,h//2),interpolation=cv2.INTER_AREA)
            mat['normalTexture'] = dict(index=embed_image(self, name+'_relief', Image.fromarray(normal), True))
        idx = len(self.doc['materials'])
        self.doc['materials'].append(mat)
        self.materials[name] = idx
        return idx

    def save(self, path):
        for key in ('skins','animations'):
            if not self.doc[key]:
                del self.doc[key]
        super().save(path)


class Template:
    def __init__(self, path):
        blob = path.read_bytes()
        size = struct.unpack_from('<I', blob, 12)[0]
        self.doc = json.loads(blob[20:20+size])
        self.data = blob[28+size:]

    def arr(self, i):
        a = self.doc['accessors'][i]
        view = self.doc['bufferViews'][a['bufferView']]
        d = {'SCALAR':1,'VEC4':4,'VEC3':3,'VEC2':2,'MAT4':16}[a['type']]
        dtype = {5126:'<f4',5123:'<u2',5121:'u1'}[a['componentType']]
        return np.frombuffer(self.data, dtype, a['count']*d, view.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,d)

    def transfer_rig(self, lib):
        """Preserve the 18 rest frames and 12 calibrated animation clips bit-for-bit."""
        g = lib.doc
        g['nodes'] = self.doc['nodes']
        g['meshes'] = [{'name':'ArticulatedHand','primitives':[]}]
        g['skins'] = self.doc['skins']
        skin = g['skins'][0]
        skin['inverseBindMatrices'] = lib.array(self.arr(skin['inverseBindMatrices']), 'MAT4')
        g['animations'] = self.doc['animations']
        times = lib.array([0.,1.], 'SCALAR', bounds=True)
        for clip in g['animations']:
            for node in clip['samplers']:
                node.update(input=times, output=lib.array(self.arr(node['output']), 'VEC4'))
