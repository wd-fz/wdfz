"""Read, pose and rewrite the shipped character glTF files in place.

Positions, normals and animation keys keep their accessors, counts and
component types, so a patched file keeps its index buffers, UVs, skin and
byte layout. Images may be replaced through `pack`.
"""
from hashlib import sha256
from pathlib import Path
import json
import struct

import numpy as np

COMP = {5126: 'f4', 5123: 'u2', 5121: 'u1', 5125: 'u4', 5122: 'i2', 5120: 'i1'}
NUM = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def quat_mat(q):
    x, y, z, w = q
    return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
                     [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
                     [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])


def mat_quat(m):
    t = np.trace(m)
    if t > 0:
        s = np.sqrt(t + 1.) * 2
        q = [(m[2, 1]-m[1, 2])/s, (m[0, 2]-m[2, 0])/s, (m[1, 0]-m[0, 1])/s, .25*s]
    elif m[0, 0] > m[1, 1] and m[0, 0] > m[2, 2]:
        s = np.sqrt(1. + m[0, 0] - m[1, 1] - m[2, 2]) * 2
        q = [.25*s, (m[0, 1]+m[1, 0])/s, (m[0, 2]+m[2, 0])/s, (m[2, 1]-m[1, 2])/s]
    elif m[1, 1] > m[2, 2]:
        s = np.sqrt(1. + m[1, 1] - m[0, 0] - m[2, 2]) * 2
        q = [(m[0, 1]+m[1, 0])/s, .25*s, (m[1, 2]+m[2, 1])/s, (m[0, 2]-m[2, 0])/s]
    else:
        s = np.sqrt(1. + m[2, 2] - m[0, 0] - m[1, 1]) * 2
        q = [(m[0, 2]+m[2, 0])/s, (m[1, 2]+m[2, 1])/s, .25*s, (m[1, 0]-m[0, 1])/s]
    q = np.array(q)
    return q / np.linalg.norm(q)


def axis_angle(axis, angle):
    axis = np.asarray(axis, float)
    axis = axis / np.linalg.norm(axis)
    c, s = np.cos(angle), np.sin(angle)
    x, y, z = axis
    return np.array([[c+x*x*(1-c), x*y*(1-c)-z*s, x*z*(1-c)+y*s],
                     [y*x*(1-c)+z*s, c+y*y*(1-c), y*z*(1-c)-x*s],
                     [z*x*(1-c)-y*s, z*y*(1-c)+x*s, c+z*z*(1-c)]])


def slerp(a, b, u):
    d = float(np.dot(a, b))
    if d < 0:
        b, d = -b, -d
    if d > .9995:
        q = a + u*(b-a)
        return q/np.linalg.norm(q)
    th = np.arccos(d)
    return (np.sin((1-u)*th)*a + np.sin(u*th)*b)/np.sin(th)


class Model:
    def __init__(self, path):
        self.path = Path(path)
        raw = self.path.read_bytes()
        clen = struct.unpack('<I', raw[12:16])[0]
        self.doc = json.loads(raw[20:20+clen])
        off = 20 + clen
        blen = struct.unpack('<I', raw[off:off+4])[0]
        self.bin = bytearray(raw[off+8:off+8+blen])
        self.names = {n.get('name', ''): i for i, n in enumerate(self.doc['nodes'])}
        self.parent = {}
        for i, n in enumerate(self.doc['nodes']):
            for c in n.get('children', []):
                self.parent[c] = i
        self.images = {}

    # --- accessors -------------------------------------------------------
    def _view(self, i):
        a = self.doc['accessors'][i]
        bv = self.doc['bufferViews'][a['bufferView']]
        dt = np.dtype(COMP[a['componentType']])
        n = NUM[a['type']]
        start = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
        stride = bv.get('byteStride', 0) or n*dt.itemsize
        return a, dt, n, start, stride

    def get(self, i):
        a, dt, n, start, stride = self._view(i)
        raw = np.frombuffer(self.bin, np.uint8, count=stride*(a['count']-1)+n*dt.itemsize, offset=start)
        out = np.empty((a['count'], n), dt)
        for k in range(a['count']):
            out[k] = np.frombuffer(raw[k*stride:k*stride+n*dt.itemsize].tobytes(), dt)
        if stride == n*dt.itemsize:
            out = np.frombuffer(self.bin, dt, count=a['count']*n, offset=start).reshape(a['count'], n).copy()
        if a.get('normalized'):
            out = out.astype('f4')/np.iinfo(dt).max
        return out

    def put(self, i, values):
        a, dt, n, start, stride = self._view(i)
        assert dt == np.float32 and not a.get('normalized')
        values = np.asarray(values, np.float32).reshape(a['count'], n)
        assert np.isfinite(values).all()
        if stride == n*4:
            self.bin[start:start+values.nbytes] = values.tobytes()
        else:
            for k in range(a['count']):
                self.bin[start+k*stride:start+k*stride+n*4] = values[k].tobytes()
        if 'min' in a:
            a['min'] = [float(v) for v in values.min(0)]
            a['max'] = [float(v) for v in values.max(0)]

    # --- scene -----------------------------------------------------------
    def primitives(self):
        for mi, mesh in enumerate(self.doc['meshes']):
            for pi, p in enumerate(mesh['primitives']):
                mat = self.doc['materials'][p['material']]['name'] if 'material' in p else ''
                yield mesh.get('name', ''), mi, pi, mat, p

    def mesh_node(self, mesh_index):
        for i, n in enumerate(self.doc['nodes']):
            if n.get('mesh') == mesh_index:
                return i
        return None

    def local(self, i, pose=None):
        n = self.doc['nodes'][i]
        t = np.array(n.get('translation', [0, 0, 0]), float)
        r = np.array(n.get('rotation', [0, 0, 0, 1]), float)
        s = np.array(n.get('scale', [1, 1, 1]), float)
        if pose and i in pose:
            t = pose[i].get('translation', t)
            r = pose[i].get('rotation', r)
            s = pose[i].get('scale', s)
        m = np.eye(4)
        m[:3, :3] = quat_mat(r) * s
        m[:3, 3] = t
        return m

    def world(self, pose=None):
        out = {}

        def solve(i):
            if i in out:
                return out[i]
            m = self.local(i, pose)
            if i in self.parent:
                m = solve(self.parent[i]) @ m
            out[i] = m
            return m
        for i in range(len(self.doc['nodes'])):
            solve(i)
        return out

    def clip(self, name):
        for a in self.doc['animations']:
            if a['name'] == name:
                return a
        raise KeyError(name)

    def sample(self, name, u):
        """Pose at normalised time u in [0, 1]."""
        a = self.clip(name)
        pose = {}
        end = max(float(self.get(s['input']).max()) for s in a['samplers'])
        t = u*end
        for ch in a['channels']:
            s = a['samplers'][ch['sampler']]
            ts = self.get(s['input'])[:, 0]
            vs = self.get(s['output'])
            k = int(np.clip(np.searchsorted(ts, t)-1, 0, len(ts)-1))
            k2 = min(k+1, len(ts)-1)
            w = 0. if k2 == k else float(np.clip((t-ts[k])/(ts[k2]-ts[k]), 0, 1))
            path = ch['target']['path']
            if path == 'rotation':
                v = slerp(vs[k].astype(float), vs[k2].astype(float), w)
            else:
                v = vs[k]*(1-w)+vs[k2]*w
            pose.setdefault(ch['target']['node'], {})[path] = np.asarray(v, float)
        return pose

    def joint_matrices(self, pose=None, skin=0):
        sk = self.doc['skins'][skin]
        ibm = self.get(sk['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
        w = self.world(pose)
        return np.stack([w[j] @ ibm[k] for k, j in enumerate(sk['joints'])])

    def skinned(self, p, pose=None, skin=0):
        pos = self.get(p['attributes']['POSITION']).astype(float)
        if 'JOINTS_0' not in p['attributes']:
            return pos
        j = self.get(p['attributes']['JOINTS_0']).astype(int)
        wt = self.get(p['attributes']['WEIGHTS_0']).astype(float)
        mats = self.joint_matrices(pose, skin)
        h = np.c_[pos, np.ones(len(pos))]
        out = np.zeros((len(pos), 3))
        for k in range(4):
            out += wt[:, k:k+1]*np.einsum('nij,nj->ni', mats[j[:, k]], h)[:, :3]
        return out

    def bone_weight(self, p, bones, skin=0):
        """Summed skin weight of the named joints for each vertex."""
        sk = self.doc['skins'][skin]
        ids = [sk['joints'].index(self.names[b]) for b in bones if b in self.names and self.names[b] in sk['joints']]
        if 'JOINTS_0' not in p['attributes']:
            return np.zeros(self.doc['accessors'][p['attributes']['POSITION']]['count'])
        j = self.get(p['attributes']['JOINTS_0']).astype(int)
        wt = self.get(p['attributes']['WEIGHTS_0']).astype(float)
        return sum((wt[:, k]*np.isin(j[:, k], ids)) for k in range(4))

    # --- writing ---------------------------------------------------------
    def save(self, dst):
        binary = bytearray()
        for i, v in enumerate(self.doc['bufferViews']):
            off = v.get('byteOffset', 0)
            data = self.images.get(i, bytes(self.bin[off:off+v['byteLength']]))
            v.update(byteOffset=len(binary), byteLength=len(data))
            binary.extend(data)
            binary.extend(b'\0'*(-len(binary) % 4))
        self.doc['buffers'][0]['byteLength'] = len(binary)
        body = json.dumps(self.doc, separators=(',', ':')).encode()
        body += b' '*(-len(body) % 4)
        Path(dst).write_bytes(struct.pack('<4sIII4s', b'glTF', 2, 28+len(body)+len(binary), len(body), b'JSON') +
                              body + struct.pack('<I4s', len(binary), b'BIN\0') + binary)

    def image(self, index):
        im = self.doc['images'][index]
        bv = self.doc['bufferViews'][im['bufferView']]
        s = bv.get('byteOffset', 0)
        return bytes(self.bin[s:s+bv['byteLength']])

    def replace_image(self, index, data, mime):
        im = self.doc['images'][index]
        self.images[im['bufferView']] = data
        im['mimeType'] = mime


def _geometric(pos, idx, weld):
    key = np.round(pos/weld).astype(np.int64)
    _, inv = np.unique(key, axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    f = idx.reshape(-1, 3)
    fn = np.cross(pos[f[:, 1]]-pos[f[:, 0]], pos[f[:, 2]]-pos[f[:, 0]])
    acc = np.zeros((inv.max()+1, 3))
    for k in range(3):
        np.add.at(acc, inv[f[:, k]], fn)
    n = acc[inv]
    return n/np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def carry_normals(before, after, idx, normals, weld=2e-5):
    """Turn each shipped normal by the change of its welded geometric normal.
    The authored smoothing survives; untouched vertices keep theirs exactly."""
    moved = np.linalg.norm(after-before, axis=1) > 1e-7
    if not moved.any():
        return normals
    g0 = _geometric(before, idx, weld)
    g1 = _geometric(after, idx, weld)
    out = normals.astype(float).copy()
    for i in np.nonzero(moved)[0]:
        a, b = g0[i], g1[i]
        v = np.cross(a, b)
        s = np.linalg.norm(v)
        c = float(np.dot(a, b))
        if s < 1e-9:
            continue
        out[i] = axis_angle(v, np.arctan2(s, c)) @ out[i]
    out /= np.linalg.norm(out, axis=1, keepdims=True)
    return out


def smooth(x):
    x = np.clip(x, 0., 1.)
    return x*x*(3-2*x)
