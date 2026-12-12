"""R01's accessories: the camera on its strap. Geometry from the sheet's front and close-up panels, hand-mapped
textures cut from the close-up, and the two materials the export adds after the cloth."""
import numpy as np
import trimesh
import cv2
from PIL import Image
from scipy.interpolate import splprep, splev
from scipy.spatial import cKDTree
from parts import ribbon, project_to_surface, box, cylinder_z
from refviews import SHEET
from meshutil import vertex_normals


def build(parts, jk, neck, Pc, Tc, tree):
    # --- strap: front runs on the jacket, then around the collar at the nape
    body = trimesh.Trimesh(np.vstack([jk['V'], Pc]), np.vstack([jk['T'], Tc + len(jk['V'])]), process=False)
    s = 555.6195965417867
    X = lambda u: (194.8 - (u - 1)) / s
    Y = lambda v: (980 - v) / s
    lug = {+1: (X(177.5), Y(332.5)), -1: (X(237.5), Y(332.5))}
    top = {+1: (X(162.5), Y(205)), -1: (X(235.0), Y(205))}

    def front_path(sg):
        pts, dirs = [], []
        for t in np.linspace(0, 1.08, 14):          # a little past the collar point, tucked under the flap
            x = lug[sg][0] + (top[sg][0] - lug[sg][0]) * t
            y = lug[sg][1] + (top[sg][1] - lug[sg][1]) * t
            pts.append((x, y, -0.3)); dirs.append((0, 0, -1.0))
        out, nrm = project_to_surface(body, np.array(pts), np.array(dirs), offset=0.004)
        out[-2:] -= nrm[-2:] * 0.006                # last samples sink under the painted collar edge
        return out, nrm

    def smooth_ribbon(path, nrm, n):
        tck, u = splprep(path.T, s=1e-5, k=3)
        uu = np.linspace(0, 1, n)
        p = np.array(splev(uu, tck)).T
        nn = np.array([np.interp(uu, u, nrm[:, k]) for k in range(3)]).T
        nn /= np.linalg.norm(nn, axis=1, keepdims=True)
        return p, nn

    pieces = []
    for sg in (+1, -1):
        p, nn = front_path(sg)
        pieces.append(smooth_ribbon(p, nn, 60))
    # the run behind the neck stays hidden under the collar, so it is not modelled (it poked through at one side)
    Ps, Ts, UVs, Ls = [], [], [], 0.0
    off = 0
    for p, nn in pieces:
        P_, T_, UV_, L_ = ribbon(p, nn, width=0.0125)
        UV_[:, 1] *= L_
        Ps.append(P_); Ts.append(T_ + off); UVs.append(UV_); off += len(P_); Ls = max(Ls, L_)
    Ps = np.vstack(Ps); Ts = np.vstack(Ts); UVs = np.vstack(UVs)
    UVs[:, 1] /= Ls
    tree_b = cKDTree(np.vstack([jk['V'], Pc]))
    Wb = np.vstack([jk['W'], parts['collar']['W']])
    _, nn = tree_b.query(Ps)
    parts['strap'] = dict(V=Ps, T=Ts, W=Wb[nn], UV=UVs, length=Ls)
    print('strap length', round(Ls, 3))

    # --- camera: body and lens, back resting on the jacket
    cx, cy = (X(179) + X(239)) / 2, (Y(330) + Y(370)) / 2
    ray = trimesh.ray.ray_triangle.RayMeshIntersector(body)
    loc, _, _ = ray.intersects_location([[cx, cy, -1.0]], [[0, 0, 1.0]])
    zf = loc[:, 2].min()
    depth = 0.026
    bw = X(179) - X(239); bh = bw * 105 / 176          # keep the close-up's aspect (176 x 105 px)
    Pb, Tb, Fb = box((cx, cy, zf - 0.004 - depth / 2), (bw, bh, depth))
    lx, ly = X(179) - bw * 101 / 176, cy + bh / 2 - bh * 67 / 105   # lens centre as in the close-up
    Pl, Tl, Kl = cylinder_z((lx, ly), 0.0222, zf - 0.004 - depth, zf - 0.004 - depth - 0.016)
    _, nn = tree.query([[cx, cy, zf]])
    wcam = jk['W'][nn[0]]
    parts['camera_body'] = dict(V=Pb, T=Tb, W=np.repeat(wcam[None], len(Pb), 0), faces=Fb)
    parts['camera_lens'] = dict(V=Pl, T=Tl, W=np.repeat(wcam[None], len(Pl), 0), kind=Kl, centre=(lx, ly), radius=0.0222)
    print('camera centre', round(cx, 3), round(cy, 3), 'jacket front z', round(zf, 3))


SHEET_IMG = None


def sheet():
    global SHEET_IMG
    if SHEET_IMG is None:
        SHEET_IMG = np.asarray(Image.open(SHEET).convert('RGB')).astype(np.float32) / 255
    return SHEET_IMG


def camera_texture(size=512):
    """Layout (pixels, v down): front face [0,0]-[512,324]; lens cap [0,330]-[160,490];
    side strip [170,330]-[330,490]; top/back blocks [340,330]-[500,490]."""
    S = sheet()
    tex = np.zeros((size, size, 3), np.float32)
    body = S[908:1013, 1240:1416]                      # camera front in the close-up (rows, cols)
    tex[0:324, 0:512] = cv2.resize(body, (512, 324), interpolation=cv2.INTER_AREA)
    lens = S[975 - 40:975 + 40, 1341 - 40:1341 + 40]
    tex[330:490, 0:160] = cv2.resize(lens, (160, 160), interpolation=cv2.INTER_CUBIC)
    left = body[:, 2:8].mean(1, keepdims=True)         # column at the body edge: silver top, black bottom
    tex[330:490, 170:330] = cv2.resize(np.repeat(left, 8, 1), (160, 160), interpolation=cv2.INTER_LINEAR)
    top = body[8:28, 20:165].reshape(-1, 3).mean(0)
    dark = body[70:110, 20:60].reshape(-1, 3).mean(0)
    tex[330:410, 340:500] = top
    tex[410:490, 340:500] = dark
    tex[490:, :] = dark
    return tex


def strap_texture():
    """Straighten the left strap of the close-up (from (1201,620) to (1233,890)) into a 16 x 256 strip."""
    S = sheet()
    a = np.array([1201.0, 620.0]); b = np.array([1233.0, 890.0])
    t = np.linspace(0, 1, 256)
    d = (b - a) / np.linalg.norm(b - a); nrm = np.array([-d[1], d[0]])
    s = np.linspace(-7, 7, 16)
    pts = a[None, None, :] + t[:, None, None] * (b - a)[None, None, :] + s[None, :, None] * nrm[None, None, :]
    mapx = pts[..., 0].astype(np.float32); mapy = pts[..., 1].astype(np.float32)
    strip = cv2.remap(S, mapx, mapy, cv2.INTER_LINEAR)
    return strip   # (256, 16, 3) rows along the strap


def camera_uvs(faces, kind_lens, Pb, Pl, lens_centre, radius):
    """UVs (u right, v down in texture pixels / 512) for the camera box faces and the lens."""
    uvb = np.zeros((len(Pb), 2))
    rect = {'front': (0, 0, 512, 324), 'left': (170, 330, 330, 490), 'right': (170, 330, 330, 490),
            'top': (340, 330, 500, 410), 'back': (340, 410, 500, 490), 'bottom': (340, 410, 500, 490)}
    corner_uv = [(0, 1), (1, 1), (1, 0), (0, 0)]   # quad order: (-,-) (+,-) (+,+) (-,+) -> v down
    for i in range(0, len(Pb), 4):
        x0, y0, x1, y1 = rect[faces[i]]
        for k in range(4):
            cu, cv_ = corner_uv[k]
            if faces[i] == 'front':
                cu = 1 - cu                             # front face seen from -Z: +X is image left
            uvb[i + k] = (x0 + cu * (x1 - x0), y0 + cv_ * (y1 - y0))
    uvl = np.zeros((len(Pl), 2))
    for i, p in enumerate(Pl):
        if kind_lens[i] == 'cap':
            dx = (p[0] - lens_centre[0]) / radius; dy = (p[1] - lens_centre[1]) / radius
            uvl[i] = (80 - dx * 80 * 0.95, 410 - dy * 80 * 0.95)
        else:
            uvl[i] = (420, 450)
    return uvb / 512, uvl / 512


def textures():
    """Run in the work folder: the camera and strap textures the export packs."""
    for name, tex in (('tex_camera.png', camera_texture()), ('tex_strap.png', strap_texture())):
        Image.fromarray((np.clip(tex, 0, 1) * 255).astype(np.uint8)).save(name)


def prims(parts, add_prim, first, orient_outward):
    """Camera (material first) and strap (first + 1) for the export."""
    # camera
    cb, cl = parts['camera_body'], parts['camera_lens']
    uvb, _ = camera_uvs(cb['faces'], [], cb['V'], np.zeros((0, 3)), (0, 0), 1)
    _, uvl = camera_uvs(np.array([]), cl['kind'], np.zeros((0, 3)), cl['V'], cl['centre'], cl['radius'])
    centre = cb['V'].mean(0)
    Tb = orient_outward(cb['V'], cb['T'], lambda c: c - centre)
    Nb = np.zeros_like(cb['V'])
    for i in range(0, len(cb['V']), 4):
        q = cb['V'][i:i + 4]; n = q.mean(0) - centre
        ax = np.argmax(np.abs(n) / (np.ptp(cb['V'], 0) / 2)); nn = np.zeros(3); nn[ax] = np.sign(n[ax])
        Nb[i:i + 4] = nn
    lc = np.array([cl['centre'][0], cl['centre'][1]])
    Tl = orient_outward(cl['V'], cl['T'], lambda c: np.column_stack([c[:, 0] - lc[0], c[:, 1] - lc[1],
                                                                     np.where(np.abs(np.hypot(c[:, 0] - lc[0], c[:, 1] - lc[1])) < cl['radius'] * 0.9, -1.0, 0.0)]))
    Nl = np.zeros_like(cl['V'])
    barrel = cl['kind'] == 'barrel'
    Nl[barrel, 0] = cl['V'][barrel, 0] - lc[0]; Nl[barrel, 1] = cl['V'][barrel, 1] - lc[1]
    Nl[~barrel] = (0, 0, -1)
    Nl /= np.linalg.norm(Nl, axis=1, keepdims=True)
    add_prim(np.vstack([cb['V'], cl['V']]), np.vstack([Nb, Nl]), np.vstack([uvb, uvl]),
             np.vstack([Tb, Tl + len(cb['V'])]), np.vstack([cb['W'], cl['W']]), first)
    # strap (double sided)
    st = parts['strap']
    out = lambda c: np.column_stack([c[:, 0], np.zeros(len(c)), c[:, 2] + 0.01])
    Ts_ = orient_outward(st['V'], st['T'], out)
    Ns_ = vertex_normals(st['V'], Ts_)
    uvs = np.stack([st['UV'][:, 0], st['UV'][:, 1] * st['length'] / 0.152], 1)
    add_prim(st['V'], Ns_, uvs, Ts_, st['W'], first + 1)


def images(add_image, work):
    return [add_image(work + 'tex_camera.png'), add_image(work + 'tex_strap.png', 'PNG')]


def materials(tex):
    t_cam, t_strap = tex
    return [
        {'name': 'R01Camera', 'pbrMetallicRoughness': {'baseColorTexture': {'index': t_cam}, 'metallicFactor': 0.2, 'roughnessFactor': 0.45}},
        {'name': 'R01Strap', 'doubleSided': True, 'pbrMetallicRoughness': {'baseColorTexture': {'index': t_strap}, 'metallicFactor': 0.0, 'roughnessFactor': 0.7}},
    ]
