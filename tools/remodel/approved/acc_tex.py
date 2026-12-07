"""Hand-mapped textures for the camera and the strap, cut from the close-up panel of the approved sheet."""
import numpy as np
import cv2
from PIL import Image
from refviews import SHEET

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


if __name__ == '__main__':
    # run in the work folder: writes the camera and strap textures that export_glb.py packs
    for name, tex in (('tex_camera.png', camera_texture()), ('tex_strap.png', strap_texture())):
        Image.fromarray((np.clip(tex, 0, 1) * 255).astype(np.uint8)).save(name)
