import paths
import json, numpy as np
from glbio import Glb
from meshutil import weld, adjacency
import scipy.sparse.csgraph as cg
from refviews import load_views
from fit_face import warp_head, face_targets

views = load_views()
g = Glb(paths.TEMPLATE)
P = {p['material']: p for p in g.primitives()}
skin = P['Skin']
V = skin['POSITION'].astype(float)
Vw_, Tw, inv = weld(V, skin['indices'])
n, lab = cg.connected_components(adjacency(Tw, len(Vw_)))
headc = np.argmax(np.bincount(lab))
head_w = lab == headc
eye = P['high-poly']['POSITION'].astype(float)
eyeL = eye[:, 0] > 0
Vh = Vw_[head_w]
Vnew, eyes, info, _ = warp_head(Vh, views, [eye[eyeL], eye[~eyeL]])
print(json.dumps({k: (np.round(v, 4).tolist() if isinstance(v, (list, np.ndarray)) else round(float(v), 4)) for k, v in info.items()}))
out = Vw_.copy(); out[head_w] = Vnew
E2 = eye.copy(); E2[eyeL] = eyes[0]; E2[~eyeL] = eyes[1]
np.savez_compressed('step1_face.npz', welded=out, T=Tw, inv=inv, head=head_w, eyes=E2)
