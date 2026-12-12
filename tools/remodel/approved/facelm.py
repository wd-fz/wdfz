import paths
import sys, json
import numpy as np
import mediapipe as mp
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision
from PIL import Image

MODEL = paths.FACE_MODEL


def landmarks(rgb):
    opts = vision.FaceLandmarkerOptions(base_options=mpt.BaseOptions(model_asset_path=MODEL),
                                        output_face_blendshapes=False,
                                        output_facial_transformation_matrixes=True,
                                        num_faces=1)
    det = vision.FaceLandmarker.create_from_options(opts)
    img = mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb))
    res = det.detect(img)
    if not res.face_landmarks:
        return None, None
    h, w = rgb.shape[:2]
    pts = np.array([[p.x * w, p.y * h, p.z * w] for p in res.face_landmarks[0]])
    mat = np.array(res.facial_transformation_matrixes[0]) if res.facial_transformation_matrixes else None
    return pts, mat


if __name__ == '__main__':
    im = np.asarray(Image.open(paths.SHEET).convert('RGB'))
    out = {}
    r0, r1, c0, c1 = paths.CFG.get('face_box', (0, 200, 100, 290))   # the head in the front panel
    for name in ('front', 'close'):
        a, b = paths.PANELS[name]
        crop = im[:, a:b + 1]
        if name == 'front':
            # upscale the head region for detection
            sub = crop[r0:r1, c0:c1]
            big = np.asarray(Image.fromarray(sub).resize((sub.shape[1] * 4, sub.shape[0] * 4), Image.LANCZOS))
            pts, mat = landmarks(big)
            if pts is not None:
                pts[:, :2] = pts[:, :2] / 4 + [c0, r0]
                pts[:, 2] /= 4
        else:
            pts, mat = landmarks(crop)
        print(name, None if pts is None else pts.shape)
        if pts is not None:
            out[name] = pts.tolist()
            if mat is not None: out[name + '_matrix'] = mat.tolist()
    json.dump(out, open('face_landmarks.json', 'w'))
