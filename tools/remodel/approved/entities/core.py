"""Common glTF, projection and skinning routines for X01–X09."""

from copy import deepcopy
from pathlib import Path
from tempfile import NamedTemporaryFile
import sys, hashlib, subprocess
import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.extend([str(HERE.parent), str(HERE.parent.parent)])
from glbio import Glb
from meshutil import vertex_normals
from student_cast import ROOT, GLB, posed_bones
from student_motion import pose

BASE = "a7368773c396ee7ea20532604a30890156a29cce"
DIR = Path("assets/campus/figures/otherworld")
SHEETS = {
    "patroller": 1,
    "roam": 2,
    "corridor": 3,
    "teacher": 4,
    "person": 5,
    "sit": 5,
    "perimeter": 6,
    "x07": 7,
    "x07b": 7,
    "mouthless": 8,
    "wide": 8,
    "offset": 8,
    "hand": 8,
}
DIGEST = [
    "0677eef72990a1d059cd956a248670e7e25ee4d2b015e1b20b1258d11f417f94",
    "8c4c757c7d51bbdbd56661b9b0dd82ca97777352a955f9547d8bea03f253182f",
    "fbca88e401e465bd554c8d3818f99dea40f47c39e4ca20c2fb9423e1fc5e30e7",
    "ae320db532dc85c13d5273da7329b1d8f6cec09a2b0687b8cc1d13a56f1ca66f",
    "54d868a3662426522828287c904d01b2933677474c84f20a1f422e59f35cb8e2",
    "e7c19e1bc3636c0c889a3c7ce2a50e04da13be525c82301db7baf7d8e17cd0d8",
    "a746ef3f9a3df1e8887138f2d6b0d7ce9dcc16d3fbac2274641b4bef40fc52ac",
    "d079750e377706df4a65504c1745bc7a57afa89ed602f5c8caba12fb3b0feffb",
    "2d72d142079959f367f009a05ed93f008535d77f1d51feaef01edb8e71f22265",
]


def sheet(folder, i):
    (path,) = folder.glob(f"X{i:02}-*.png")
    if hashlib.sha256(path.read_bytes()).hexdigest() != DIGEST[i - 1]:
        raise ValueError(f"X{i:02}: source SHA-256 mismatch")
    return cv2.imread(str(path))


def template(role):
    # Always read the frozen source, even inside a tree with rebuilt models.
    data = subprocess.check_output(["git", "show", f"{BASE}:{DIR}/{role}.glb"], cwd=ROOT)
    with NamedTemporaryFile() as tmp:
        tmp.write(data)
        tmp.flush()
        return Glb(tmp.name)


def sample(image, x, y):
    # Landmarks are specified in the 960 × 640 proof coordinate system.
    x, y = np.broadcast_arrays(x, y)
    return cv2.remap(
        image,
        np.float32((x + 0.5) * 1.6 - 0.5),
        np.float32((y + 0.5) * 1.6 - 0.5),
        cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_REPLICATE,
    )


def smooth(a, b, x):
    f = np.clip((x - a) / (b - a), 0, 1)
    return f * f * (3 - 2 * f)


def unit(v):
    return v / np.maximum(1e-12, np.linalg.norm(v, axis=-1, keepdims=True))


def grid(rows, cols):
    base = np.arange(rows * cols).reshape(rows, cols)[:-1, :-1].reshape(-1, 1)
    return np.vstack([base + [0, 1, cols], base + [cols, 1, cols + 1]])


def tubes(paths, radii, sides=5):
    """Parallel transport along each lock, stitch or lifted edge."""
    paths = np.asarray(paths)
    n, m = paths.shape[:2]
    along = unit(np.gradient(paths, axis=1))
    frame = np.eye(3)[np.argmin(abs(along[:, 0]), axis=1)]
    u = np.empty_like(paths)
    for i in range(m):
        v = unit(np.cross(along[:, i], frame))
        frame = np.cross(v, along[:, i])
        u[:, i] = frame
    v = np.cross(along, u)
    a = np.linspace(0, np.pi * 2, sides, endpoint=False)[None, None, :, None]
    p = paths[:, :, None, :] + np.broadcast_to(radii, (n, m))[:, :, None, None] * (
        np.cos(a) * u[:, :, None] + np.sin(a) * v[:, :, None]
    )
    idx = np.arange(n * m * sides).reshape(n, m, sides)[:, :-1]
    nxt = np.roll(idx, -1, axis=2)
    t = np.concatenate([np.stack([idx, nxt, idx + sides], -1), np.stack([idx + sides, nxt, nxt + sides], -1)])
    return p.reshape(-1, 3), t.reshape(-1, 3)


def normal_texture(pic, detail):
    # Blend the micro-relief of the corresponding O finish with the fine
    # luminance gradients from this item's actual projection.
    tiles = cv2.imread(str(ROOT / f"assets/campus/finishes/maps/O0{detail}_normal.png"))
    gray = cv2.cvtColor(pic, cv2.COLOR_BGR2GRAY).astype(np.float32)
    high = cv2.GaussianBlur(gray, (5, 5), 0.85) - cv2.GaussianBlur(gray, (13, 13), 2.1)
    dy, dx = np.gradient(high)
    vec = np.stack([-dx, dy], axis=-1) * (0.021 if detail == 1 else 0.028)
    h, w = pic.shape[:2]
    repeat = 3 if detail == 2 else 2
    tiles = cv2.resize(np.tile(tiles, (repeat, repeat, 1)), (w, h), interpolation=cv2.INTER_AREA)
    vec += (tiles[:, :, 2:0:-1].astype("f") / 127.5 - 1) * 0.65
    xyz = unit(np.dstack((vec, np.ones_like(dx))))
    return np.uint8(np.clip(127.5 + 127.5 * xyz[:, :, ::-1], 0, 255))


def tangents(p, n, uv, t):
    a, b, c = t.T
    e = p[b] - p[a]
    f = p[c] - p[a]
    u, v = (uv[b] - uv[a]).T
    s, r = (uv[c] - uv[a]).T
    det = u * r - s * v
    inv = np.divide(1.0, det, out=np.zeros_like(det), where=abs(det) > 1e-10)[:, None]
    d = inv * (e * r[:, None] - f * v[:, None])
    q = inv * (f * u[:, None] - e * s[:, None])
    tan = np.zeros_like(p)
    bitan = np.zeros_like(p)
    for i in t.T:
        np.add.at(tan, i, d)
        np.add.at(bitan, i, q)
    tan -= n * np.sum(tan * n, axis=1)[:, None]
    bad = np.linalg.norm(tan, axis=1) < 1e-8
    tan[bad] = np.cross(n[bad], np.eye(3)[np.argmin(abs(n[bad]), axis=1)])
    tan = unit(tan)
    return np.column_stack([tan, np.where(np.sum(np.cross(n, tan) * bitan, axis=1) < 0, -1, 1)])


class Actor:
    def __init__(self, role, pictures):
        self.role = role
        self.item = SHEETS[role]
        self.image = pictures[self.item]
        self.close = self.item == 8 and role != "hand"
        self.ref = template("person" if self.item == 7 else role)
        self.src = template("person") if role == "sit" else self.ref
        self.parts = self.src.primitives()
        self.lm = self.ref.doc["nodes"][0].get("extras", {})
        self.out = GLB()
        self.groups = {}
        self.doc = self.out.doc
        self.doc["asset"]["generator"] = "WDFZ approved projective reconstruction / X%02d" % self.item
        self.doc["materials"] = []
        for k in ("nodes", "scenes", "skins", "animations", "meshes"):
            if k in self.ref.doc:
                self.doc[k] = deepcopy(self.ref.doc[k])
            else:
                self.doc.pop(k, None)
        for m in self.doc["meshes"]:
            m["primitives"] = []

        def copy(i):
            acc = self.ref.doc["accessors"][i]
            return self.out.array(self.ref.accessor(i), acc["type"], bounds="min" in acc)

        for s in self.doc.get("skins", []):
            s["inverseBindMatrices"] = copy(s["inverseBindMatrices"])
        for clip in self.doc.get("animations", []):
            for samp in clip["samplers"]:
                for key in ("input", "output"):
                    samp[key] = copy(samp[key])
        if self.item <= 7:
            self.pivot = np.array(self.src.doc["nodes"][25]["translation"])
            self.height = self.lm["standing_height_m"]
            nodes = self.src.doc["nodes"]
            joints = self.src.doc["skins"][0]["joints"]
            inv = (
                self.src.accessor(self.src.doc["skins"][0]["inverseBindMatrices"])
                .reshape(-1, 4, 4)
                .transpose(0, 2, 1)
            )
            parents = {child: i for i, n in enumerate(nodes) for child in n.get("children", [])}
            self.bones = {
                nodes[i]["name"]: (nodes[parents[i]]["name"] if parents[i] else None, -inv[j, :3, 3])
                for j, i in enumerate(joints)
            }
            self.names = list(self.bones)
            if role == "sit":
                # X05 has both forearms above the knees, nearly horizontal.
                # Keep the held seat and head anchors identical to the original.
                shift, angles = pose("sit", 0.22)
                for side, sign in (("L", 1), ("R", -1)):
                    angles["Arm" + side] = (65, sign * 10, 0)
                    angles["Elbow" + side] = (31, 0, -sign * 5)
                    angles["Hand" + side] = (-5, 0, 0)
                transforms = posed_bones(self.bones, shift, angles)
                for side in ("L", "R"):
                    assert 0.74 < transforms["Fingers" + side][1, 3] < 0.79
                self.seated = np.array(list(transforms.values())) @ inv
                assert np.allclose(transforms["Head"][:3, 3], self.doc["nodes"][2]["translation"])

    def texture(self, pic):
        d = self.doc
        data = cv2.imencode(".jpg", pic, [cv2.IMWRITE_JPEG_QUALITY, 95])[1].tobytes()
        idx = len(d.setdefault("images", []))
        d["images"].append(dict(mimeType="image/jpeg", bufferView=len(d["bufferViews"])))
        d.setdefault("textures", []).append(dict(source=idx))
        d["bufferViews"].append(dict(buffer=0, byteLength=len(data), byteOffset=len(self.out.binary)))
        self.out.binary.extend(data + b"\0" * (-len(data) % 4))
        return dict(index=idx)

    def mat(self, name, pic=None, rgb="ffffff", rough=0.93, detail=0, metal=0.0, opacity=1.0):
        color = np.array(list(bytes.fromhex(rgb))) / 255.0
        factor = np.where(color <= 0.04045, color / 12.92, ((color + 0.055) / 1.055) ** 2.4)
        pbr = dict(metallicFactor=metal, roughnessFactor=rough, baseColorFactor=[*factor, opacity])
        mat = dict(name=name, pbrMetallicRoughness=pbr, doubleSided=True)
        if opacity < 1:
            mat["alphaMode"] = "BLEND"
        if pic is not None:
            pbr["baseColorTexture"] = self.texture(pic)
            if detail:
                mat["normalTexture"] = self.texture(normal_texture(pic, detail))
        self.doc["materials"].append(mat)
        return len(self.doc["materials"]) - 1

    def add(self, mesh, p, t, mat, uv=None, binding=None, normals=None):
        p = np.asarray(p, float)
        t = np.asarray(t, int)
        if isinstance(mesh, str):
            mesh = next(i for i, m in enumerate(self.doc["meshes"]) if m["name"] == mesh)
        if self.role == "sit" and mesh == 0:
            j, w = binding
            x = np.einsum("ik,ikab->iab", w, self.seated[j])
            p = np.einsum("ijk,ik->ij", x[:, :3, :3], p) + x[:, :3, 3]
            normals = None
            binding = None
        if self.close and self.doc["meshes"][mesh]["name"] in ("Face", "Hair", "Mouth") and binding is None:
            jaw = (
                smooth(-0.032, -0.062, p[:, 1]) * smooth(-0.025, -0.068, p[:, 2])
                if mesh == 0
                else np.zeros(len(p))
            )
            binding = (np.tile([0, 1, 0, 0], (len(p), 1)), np.column_stack([1 - jaw, jaw, jaw * 0, jaw * 0]))
        if uv is None:
            uv = p[:, :2]
        if normals is None:
            normals = vertex_normals(p, t)
        attrs = dict(POSITION=p, NORMAL=normals, TEXCOORD_0=uv)
        if binding is not None:
            attrs.update(JOINTS_0=binding[0], WEIGHTS_0=binding[1])
        self.groups.setdefault((mesh, mat), []).append((attrs, t))

    def finish(self, path):
        faces = 0
        for (mi, mat), chunks in self.groups.items():
            m = self.doc["meshes"][mi]
            attrs = {key: np.vstack([a[key] for a, _ in chunks]) for key in chunks[0][0]}
            start = np.cumsum([0] + [len(a["POSITION"]) for a, t in chunks])
            t = np.vstack([pair[1] + off for pair, off in zip(chunks, start)])
            p = attrs["POSITION"]
            a, b, c = p[t].transpose(1, 0, 2)
            t = t[np.linalg.norm(np.cross(b - a, c - a), axis=1) > 1.0e-13]
            used, idx = np.unique(t, return_inverse=True)
            t = idx.reshape(-1, 3)
            assert len(used) < 65536 and len(t)
            attrs = {key: v[used] for key, v in attrs.items()}
            p = attrs["POSITION"]
            n = attrs["NORMAL"]
            n[np.linalg.norm(n, axis=1) < 0.01] = [0, 1, 0]
            attrs["NORMAL"] = unit(n)
            if "normalTexture" in self.doc["materials"][mat]:
                attrs["TANGENT"] = tangents(p, attrs["NORMAL"], attrs["TEXCOORD_0"], t)
            if "WEIGHTS_0" in attrs:
                assert np.allclose(attrs["WEIGHTS_0"].sum(1), 1, atol=0.0001)
            assert all(np.isfinite(v).all() for v in attrs.values())
            slots = {
                key: self.out.array(
                    v, "VEC%d" % v.shape[1], "B" if key == "JOINTS_0" else "f", bounds=key == "POSITION"
                )
                for key, v in attrs.items()
            }
            entry = dict(material=mat, attributes=slots, indices=self.out.array(t.ravel(), "SCALAR", "H"))
            if m.get("weights"):
                jaw = smooth(
                    self.lm["lip_midpoint"][1] + 0.003, self.lm["lip_midpoint"][1] - 0.023, p[:, 1]
                ) * smooth(-0.025, -0.067, p[:, 2])
                entry["targets"] = [
                    dict(POSITION=self.out.array(jaw[:, None] * [0, -0.024, 0.005], "VEC3", bounds=True))
                ]
            m["primitives"].append(entry)
            faces += len(t)
        assert all(m["primitives"] for m in self.doc["meshes"])
        self.out.save(path)
        print(
            f"X{self.item:02} {self.role:12} {faces:6d} tris  {path.stat().st_size/1e6:.2f} MB  {hashlib.sha256(path.read_bytes()).hexdigest()[:12]}",
            flush=True,
        )
