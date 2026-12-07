"""Minimal glTF binary reader for the project's character files."""
import json, struct
import numpy as np

COMP = {5126: 'f4', 5123: 'u2', 5121: 'u1', 5125: 'u4', 5122: 'i2', 5120: 'i1'}
NUM = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}


class Glb:
    def __init__(self, path):
        b = open(path, 'rb').read()
        clen, _ = struct.unpack('<II', b[12:20])
        self.doc = json.loads(b[20:20 + clen])
        off = 20 + clen
        blen, _ = struct.unpack('<II', b[off:off + 8])
        self.bin = b[off + 8:off + 8 + blen]

    def accessor(self, i):
        a = self.doc['accessors'][i]
        bv = self.doc['bufferViews'][a['bufferView']]
        dt = np.dtype(COMP[a['componentType']])
        n = NUM[a['type']]
        start = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
        stride = bv.get('byteStride', 0)
        if stride and stride != n * dt.itemsize:
            raw = np.frombuffer(self.bin, np.uint8, count=stride * a['count'], offset=start).reshape(a['count'], stride)
            arr = raw[:, :n * dt.itemsize].copy().view(dt).reshape(a['count'], n)
        else:
            arr = np.frombuffer(self.bin, dt, count=a['count'] * n, offset=start).reshape(a['count'], n)
        if a.get('normalized'):
            arr = arr.astype('f4') / np.iinfo(dt).max
        return arr

    def image_bytes(self, i):
        im = self.doc['images'][i]
        bv = self.doc['bufferViews'][im['bufferView']]
        s = bv.get('byteOffset', 0)
        return self.bin[s:s + bv['byteLength']]

    def primitives(self):
        out = []
        for mesh in self.doc['meshes']:
            for p in mesh['primitives']:
                at = p['attributes']
                d = {k: self.accessor(v) for k, v in at.items()}
                d['indices'] = self.accessor(p['indices']).reshape(-1, 3)
                d['material'] = self.doc['materials'][p['material']]['name'] if 'material' in p else None
                out.append(d)
        return out
