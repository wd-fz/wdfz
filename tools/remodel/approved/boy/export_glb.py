"""Write the item's GLB: the rebuilt meshes and textures on the playable rig (same joints and clips)."""
import paths
import json, struct, io, pickle, sys
import numpy as np
from PIL import Image
from meshutil import vertex_normals
import importlib

W_ = paths.WORK + '/'
TEMPLATE = paths.TEMPLATE
ACC = importlib.import_module(paths.CFG['accessories'])


def read_glb(path):
    f = open(path, 'rb').read()
    n = struct.unpack('<I', f[12:16])[0]
    doc = json.loads(f[20:20 + n])
    off = 20 + n
    bn = struct.unpack('<I', f[off:off + 4])[0]
    return doc, f[off + 8:off + 8 + bn]


class Writer:
    def __init__(self):
        self.bin = bytearray(); self.views = []; self.accessors = []

    def view(self, data, target=None):
        while len(self.bin) % 4:
            self.bin += b'\x00'
        v = {'buffer': 0, 'byteOffset': len(self.bin), 'byteLength': len(data)}
        if target:
            v['target'] = target
        self.bin += data
        self.views.append(v)
        return len(self.views) - 1

    def accessor(self, arr, ctype, atype, target=None, minmax=False, normalized=False):
        arr = np.ascontiguousarray(arr)
        vi = self.view(arr.tobytes(), target)
        a = {'bufferView': vi, 'componentType': ctype, 'count': int(arr.shape[0]), 'type': atype}
        if normalized:
            a['normalized'] = True
        if minmax:
            a['min'] = arr.min(0).tolist() if arr.ndim > 1 else [float(arr.min())]
            a['max'] = arr.max(0).tolist() if arr.ndim > 1 else [float(arr.max())]
        self.accessors.append(a)
        return len(self.accessors) - 1

    def raw_accessor(self, doc, binary, idx):
        """Copy an accessor (and its data) from the template."""
        a = dict(doc['accessors'][idx]); bv = doc['bufferViews'][a['bufferView']]
        start = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
        comp = {5126: 4, 5123: 2, 5125: 4, 5121: 1}[a['componentType']]
        ncomp = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}[a['type']]
        length = a['count'] * comp * ncomp
        stride = bv.get('byteStride')
        if stride and stride != comp * ncomp:
            raise ValueError('strided accessor')
        vi = self.view(bytes(binary[start:start + length]))
        a['bufferView'] = vi; a.pop('byteOffset', None)
        self.accessors.append(a)
        return len(self.accessors) - 1


def tangents(V, N, UV, T):
    """Per-vertex tangents (xyz, handedness) from the UV gradients, as glTF wants for normal maps."""
    t = np.zeros_like(V); bt = np.zeros_like(V)
    e1 = V[T[:, 1]] - V[T[:, 0]]; e2 = V[T[:, 2]] - V[T[:, 0]]
    d1 = UV[T[:, 1]] - UV[T[:, 0]]; d2 = UV[T[:, 2]] - UV[T[:, 0]]
    r = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
    r = np.where(np.abs(r) < 1e-12, 1e-12, r)[:, None]
    sdir = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / r
    tdir = (e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) / r
    for k in range(3):
        np.add.at(t, T[:, k], sdir); np.add.at(bt, T[:, k], tdir)
    t = t - N * (N * t).sum(1, keepdims=True)
    bad = np.linalg.norm(t, axis=1) < 1e-9
    t[bad] = np.cross(N[bad], [0.0, 1.0, 0.0]) + 1e-6
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    hand = np.where((np.cross(N, t) * bt).sum(1) < 0, -1.0, 1.0)
    return np.column_stack([t, hand])


def fabric_normal(src, dst, strength=2.0):
    """A weave-and-crease normal map from the fine detail of the baked cloth colours."""
    from scipy import ndimage
    im = np.asarray(Image.open(src).convert('RGB')).astype(np.float32) / 255
    L = im @ np.array([0.299, 0.587, 0.114], np.float32)
    h = ndimage.gaussian_filter(L - ndimage.gaussian_filter(L, 4.0), 0.7)
    gx = ndimage.sobel(h, axis=1); gy = ndimage.sobel(h, axis=0)
    n = np.dstack([-gx * strength, gy * strength, np.ones_like(h)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    Image.fromarray(((n * 0.5 + 0.5) * 255).astype(np.uint8)).resize((im.shape[1] // 2, im.shape[0] // 2), Image.LANCZOS).save(dst)


def top4(Wd):
    idx = np.argsort(-Wd, 1)[:, :4]
    w = np.take_along_axis(Wd, idx, 1)
    w = w / np.maximum(w.sum(1, keepdims=True), 1e-9)
    return idx.astype(np.uint16), w.astype(np.float32)


def orient_outward(V, T, outward):
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    c = V[T].mean(1)
    flip = (n * outward(c)).sum(1) < 0
    T = T.copy(); T[flip] = T[flip][:, ::-1]
    return T


def build(parts, joint_world, out_path, tex_quality=96):
    doc, binary = read_glb(TEMPLATE)
    names = [doc['nodes'][i]['name'] for i in doc['skins'][0]['joints']]
    w = Writer()
    # ---- primitives
    prims = []

    def add_prim(V, N, UV, T, Wd, material, tangent=None, colors=None):
        J4, W4 = top4(Wd)
        attrs = {'POSITION': w.accessor(V.astype(np.float32), 5126, 'VEC3', 34962, minmax=True),
                 'NORMAL': w.accessor(N.astype(np.float32), 5126, 'VEC3', 34962),
                 'TEXCOORD_0': w.accessor(UV.astype(np.float32), 5126, 'VEC2', 34962),
                 'JOINTS_0': w.accessor(J4, 5123, 'VEC4', 34962),
                 'WEIGHTS_0': w.accessor(W4, 5126, 'VEC4', 34962)}
        if tangent is not None:
            attrs['TANGENT'] = w.accessor(tangent.astype(np.float32), 5126, 'VEC4', 34962)
        if colors is not None:
            attrs['COLOR_0'] = w.accessor(colors.astype(np.float32), 5126, 'VEC4', 34962)
        ind = w.accessor(T.astype(np.uint32).ravel(), 5125, 'SCALAR', 34963)
        prims.append({'attributes': attrs, 'indices': ind, 'material': material})

    # surfaces: 0 Skin (head, hands), 1 high-poly (eyes: the cutscenes fit eyelids to it), 2 cloth, then accessories
    for mat_i, atlas, keep in ((0, 'skin', lambda k: k != 'eyes'), (1, 'skin', lambda k: k == 'eyes'),
                               (2, 'cloth', lambda k: True)):
        Vs, Ns, UVs, Ts, Ws = [], [], [], [], []
        off = 0
        for k, p in parts.items():
            if p.get('atlas') != atlas or not keep(k):
                continue
            vm = p['vmap']
            N = (p['N'] if p.get('N') is not None else vertex_normals(p['V'], p['T']))[vm]
            Vs.append(p['V'][vm]); Ns.append(N)
            UVs.append(np.stack([p['uv'][:, 0], 1 - p['uv'][:, 1]], 1))
            Ts.append(p['Tuv'] + off); Ws.append(p['W'][vm]); off += len(vm)
        V_, N_, UV_, T_ = np.vstack(Vs), np.vstack(Ns), np.vstack(UVs), np.vstack(Ts)
        add_prim(V_, N_, UV_, T_, np.vstack(Ws), mat_i, tangents(V_, N_, UV_, T_) if atlas == 'cloth' or hasattr(ACC, 'detail') else None)
    # the item's accessories, each with its own material after the cloth (R01: camera 3, strap 4)
    ACC.prims(parts, add_prim, 3, orient_outward)
    # ---- images, textures, materials
    images, textures = [], []

    def add_image(path, fmt='JPEG'):
        im = Image.open(path)
        # Preserve the physical taper of the fine hair strands. RGB-only
        # conversion made their transparent tips render as opaque needles.
        if fmt != 'PNG' or im.mode != 'RGBA':
            im = im.convert('RGB')
        buf = io.BytesIO()
        if path.endswith('tex_cloth.png'):
            import cv2
            a=np.asarray(im).astype(np.float32)
            rng=np.random.default_rng(31)
            yarn=rng.normal(0,1,a.shape[:2]).astype(np.float32)
            fibers=cv2.GaussianBlur(yarn,(5,5),.87)
            a=a+.63*(a-cv2.GaussianBlur(a,(13,13),2.7))+(yarn*.76+fibers*1.2)[:,:,None]*np.clip(a*.045,1,4.4)
            im=Image.fromarray(np.clip(a,0,255).astype('uint8'))
        if fmt == 'JPEG':
            im.save(buf, 'JPEG', quality=tex_quality, subsampling=0)
            mime = 'image/jpeg'
        else:
            im.save(buf, 'PNG'); mime = 'image/png'
        vi = w.view(buf.getvalue())
        images.append({'bufferView': vi, 'mimeType': mime, 'name': path.split('/')[-1].split('.')[0]})
        textures.append({'sampler': 0, 'source': len(images) - 1})
        return len(textures) - 1

    t_skin = add_image(W_ + 'tex_skin.png'); t_cloth = add_image(W_ + 'tex_cloth.png')
    sk = np.asarray(Image.open(W_ + 'tex_skin.png').convert('RGB')).astype(np.float32) / 255
    lum = sk @ np.array([0.299, 0.587, 0.114])
    sat = sk.max(2) - sk.min(2)
    hairish = np.clip((0.22 - lum) / 0.08, 0, 1) * np.clip((0.12 - sat) / 0.06, 0, 1)
    rough = 0.71 + 0.25 * hairish
    # cloth baked in the skin atlas takes the cloth's roughness (R03's crew band: as shiny as the skin, it shone
    # pale pink beside the T-shirt), over its UV islands and the bake's padding round them
    for k, r in getattr(ACC, 'SKIN_ATLAS_ROUGHNESS', {}).items():
        p = parts[k]
        if p.get('atlas') != 'skin':
            continue
        from raster import silhouette
        from scipy import ndimage
        h, w_px = sk.shape[:2]
        uvp = np.stack([p['uv'][:, 0] * w_px, (1 - p['uv'][:, 1]) * h], 1)
        isl = ndimage.binary_dilation(silhouette(uvp, p['Tuv'], (h, w_px)) > 0, iterations=4)
        rough = np.where(isl, r, rough)
    mr = np.zeros(sk.shape, np.uint8); mr[..., 1] = (rough * 255).astype(np.uint8)
    # roughness varies slowly (hair against skin): half resolution keeps the texture memory near the old model's
    Image.fromarray(mr).resize((sk.shape[1] // 2, sk.shape[0] // 2), Image.LANCZOS).save(W_ + 'tex_skin_mr.png')
    t_skin_mr = add_image(W_ + 'tex_skin_mr.png', 'PNG')
    acc_tex = ACC.images(add_image, W_)
    fabric_normal(W_ + 'tex_cloth.png', W_ + 'tex_cloth_normal.png')
    if hasattr(ACC, 'detail'):
        ACC.detail(parts, W_, acc_tex, add_image)
    t_cloth_n = add_image(W_ + 'tex_cloth_normal.png')
    # names the game looks for: Skin, high-poly (eyes) and a fabric material whose name contains casualsuit
    materials = [
        {'name': 'Skin', 'pbrMetallicRoughness': {'baseColorTexture': {'index': t_skin}, 'metallicFactor': 0.0, 'roughnessFactor': 1.0,
                                                  'metallicRoughnessTexture': {'index': t_skin_mr}},
         'extensions': {'KHR_materials_specular': {'specularFactor': 0.29}}},
        # the eyes are matte: the sheet's own catchlight is in the texture, and a glossy eyeball added a second
        # highlight that smeared into a grey streak across the iris under a side light (R02's close-up)
        {'name': 'high-poly', 'pbrMetallicRoughness': {'baseColorTexture': {'index': t_skin}, 'metallicFactor': 0.0, 'roughnessFactor': 1.0},
         'extensions': {'KHR_materials_specular': {'specularFactor': 0.15}}},
        {'name': paths.CFG['material'] + '_casualsuit', 'pbrMetallicRoughness': {'baseColorTexture': {'index': t_cloth}, 'metallicFactor': 0.0, 'roughnessFactor': 0.92},
         'normalTexture': {'index': t_cloth_n, 'scale': 0.6},
         'extensions': {'KHR_materials_specular': {'specularFactor': 0.5}}},
    ] + ACC.materials(acc_tex)
    if 'skin_normal' in acc_tex:
        materials[0]['normalTexture'] = {'index': acc_tex['skin_normal'], 'scale': .45}
    # ---- skeleton: same nodes, joints moved to the new body
    nodes = json.loads(json.dumps(doc['nodes']))
    idx_of = {nd['name']: i for i, nd in enumerate(nodes)}
    parent = {}
    for i, nd in enumerate(nodes):
        for c in nd.get('children', []):
            parent[c] = i
    world = {}
    for name, p in joint_world.items():
        world[idx_of[name]] = np.asarray(p, float)
    for i, nd in enumerate(nodes):
        if i in world and parent.get(i) in world:
            nd['translation'] = (world[i] - world[parent[i]]).tolist()
    ibm = np.zeros((len(names), 4, 4), np.float32)
    for k, name in enumerate(names):
        m = np.eye(4); m[:3, 3] = -world[idx_of[name]]
        ibm[k] = m.T     # column-major
    skin = dict(doc['skins'][0]); skin['inverseBindMatrices'] = w.accessor(ibm.reshape(-1, 16), 5126, 'MAT4')
    # ---- animations copied verbatim
    anims = []
    for a in doc['animations']:
        a2 = {'name': a['name'], 'channels': a['channels'], 'samplers': []}
        for s in a['samplers']:
            a2['samplers'].append({'input': w.raw_accessor(doc, binary, s['input']),
                                   'output': w.raw_accessor(doc, binary, s['output']),
                                   'interpolation': s.get('interpolation', 'LINEAR')})
        anims.append(a2)
    meshes = [{'name': 'CampusStudent', 'primitives': prims}]
    if hasattr(ACC, 'meshes'):
        meshes = ACC.meshes(prims)
    out_doc = {'asset': {'version': '2.0', 'generator': 'WDFZ approved-sheet rebuild'}, 'scene': 0,
               'extensionsUsed': ['KHR_materials_specular'],
               'scenes': doc['scenes'], 'nodes': nodes, 'meshes': meshes, 'skins': [skin],
               'animations': anims, 'materials': materials, 'images': images, 'textures': textures,
               'samplers': [{'magFilter': 9729, 'minFilter': 9987, 'wrapS': 10497, 'wrapT': 10497}],
               'accessors': w.accessors, 'bufferViews': w.views, 'buffers': [{'byteLength': len(w.bin)}]}
    js = json.dumps(out_doc, separators=(',', ':')).encode()
    while len(js) % 4:
        js += b' '
    while len(w.bin) % 4:
        w.bin += b'\x00'
    total = 12 + 8 + len(js) + 8 + len(w.bin)
    with open(out_path, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, total))
        f.write(struct.pack('<II', len(js), 0x4E4F534A)); f.write(js)
        f.write(struct.pack('<II', len(w.bin), 0x004E4942)); f.write(bytes(w.bin))
    return total


def joint_positions(parts):
    """Template joints moved with the body: rigid fit for the feet, local mean elsewhere."""
    from glbio import Glb
    g = Glb(TEMPLATE)
    sk = g.doc['skins'][0]; jn = [g.doc['nodes'][i]['name'] for i in sk['joints']]
    ibm = g.accessor(sk['inverseBindMatrices']).reshape(-1, 4, 4)
    J = {n: np.linalg.inv(m.T)[:3, 3] for n, m in zip(jn, ibm)}
    d = np.load(W_ + 'step3b_s.npz'); V0 = d['V0']; V = d['V']; Wd = d['W']
    comp = d['comp']; names = list(d['names'])
    out = {}
    # bare arms are fitted whole and rigidly (R03, step2c.py): the elbow, wrist and finger joints go with them
    arm = {}
    if paths.CFG.get('rigid_arms'):
        from meshutil import similarity
        for side in 'LR':
            sel = comp == names.index('hand' + side)
            arm[side] = similarity(V0[sel], V[sel])
    for k, n in enumerate(jn):
        if n.startswith(('Elbow', 'Hand', 'Fingers')) and n[-1] in arm:
            R, s, t = arm[n[-1]]
            out[n] = s * J[n] @ R.T + t
            continue
        if n.startswith(('Hand','Fingers')):
            sel=comp==names.index('hand'+n[-1])
            pts=V[sel]
            delta=parts['hand'+n[-1]]['V']-pts
            out[n]=J[n]+delta[np.linalg.norm(pts-J[n],axis=1)<.049].mean(0)
            continue
        if n=='Hips':
            out[n] = J[n]; continue
        if n.startswith(('Foot', 'Toe')):
            side = n[-1]
            sel = (comp == names.index('shoe' + side)) | (comp == names.index('sole' + side))
            A = np.column_stack([V0[sel], np.ones(sel.sum())])
            M, *_ = np.linalg.lstsq(A, V[sel], rcond=None)
            out[n] = np.append(J[n], 1) @ M
            continue
        near = (np.linalg.norm(V0 - J[n], axis=1) < 0.08) & (Wd[:, k] > 0.4)
        out[n] = J[n] + ((V - V0)[near].mean(0) if near.sum() >= 5 else 0)
    return out


if __name__ == '__main__':
    parts = pickle.load(open(W_ + 'step4.pkl', 'rb'))
    jw = joint_positions(parts)
    for k, v in jw.items():
        print(k, np.round(v, 4))
    size = build(parts, jw, sys.argv[1] if len(sys.argv) > 1 else W_ + paths.CFG['id'] + '_' + paths.ITEM + '.glb')
    print('glb bytes', size)
