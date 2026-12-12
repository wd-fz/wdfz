"""Bake A–Q relief into occupied UV islands. Keep the approved projected albedos verbatim."""
import argparse
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import struct

import cv2
import numpy as np
from PIL import Image
from glbio import Glb
from surfaces.inject import inject


def islands(mesh, size, regions):
    """Paint per-triangle region labels in glTF texture coordinates."""
    mask = np.zeros((size, size), np.uint8)
    pts = np.rint(mesh["TEXCOORD_0"] * (size - 1)).astype(np.int32)
    for tri, key in zip(pts[mesh["indices"]], regions):
        if key:
            cv2.fillConvexPoly(mask, tri, int(key))
    return mask


def pack(g, dst, changes):
    binary = bytearray()
    for i, v in enumerate(g.doc["bufferViews"]):
        off = v.get("byteOffset", 0)
        data = changes.get(i, g.bin[off:off+v["byteLength"]])
        v.update(byteOffset=len(binary), byteLength=len(data))
        binary.extend(data)
        binary.extend(b"\0" * (-len(binary) % 4))
    g.doc["buffers"][0]["byteLength"] = len(binary)
    body = json.dumps(g.doc, separators=(",", ":")).encode()
    body += b" " * (-len(body) % 4)
    dst.parent.mkdir(exist_ok=True, parents=True)
    dst.write_bytes(struct.pack("<4sIII4s", b"glTF", 2, 28+len(body)+len(binary), len(body), b"JSON") +
                    body + struct.pack("<I4s", len(binary), b"BIN\0") + binary)


def mix(path, regions, jobs):
    for group, texture, strength, repeats in jobs:
        mask = regions == group
        if not mask.any():
            raise ValueError("Unused relief region " + texture)
        print(texture, int(mask.sum()), "texels")
        inject(path, mask, texture, strength=strength, repeat=repeats)


def apply(source, target, work):
    g = Glb(source)
    d = g.doc
    changes = {}
    materials = {m["name"]: m for m in d["materials"]}
    geom = {p["material"]: p for p in g.primitives()}
    uniform = next(k for k in geom if "casualsuit" in k)
    cloth = geom[uniform]
    pos = cloth["POSITION"][cloth["indices"]].mean(axis=1)
    tex = d["textures"][materials[uniform]["normalTexture"]["index"]]
    ori = d["images"][tex["source"]]
    normal = work / "cloth.png"
    with Image.open(BytesIO(g.image_bytes(tex["source"]))) as base:
        size = base.width
        base.convert("RGB").save(normal)
    if uniform.startswith("R05"):
        # Narrow strips along the outer sleeves. Shoe height varies slightly with the student.
        x, y, z = pos.T
        sleeve = (np.abs(x) > .194) & (y > .8) & (y < 1.42) & (np.abs(z+.03) < .049)
        labels = np.select([y < .029, y < .116, sleeve, y > .89], [9, 8, 3, 1], default=4)
        region = islands(cloth, size, labels)
        mix(normal, region, [(1, "I01", .28, 6), (3, "I03", .24, 7), (4, "I04", .20, 6),
                             (8, "I08", .34, 6), (9, "I09", .36, 5)])
        changes[ori["bufferView"]] = normal.read_bytes()
        ori["mimeType"] = "image/png"
    if uniform[:3] in ("R01", "R02", "R03"):
        if "normalTexture" in materials["Skin"]:
            raise ValueError("Pass a fresh actor before surface processing")
        # Brow and hair islands share the skin atlas. Separate with the actual eye height and
        # the projected luminance, so a pale forehead does not get dark hair fibres.
        size = 768
        skin, eyes = geom["Skin"], geom["high-poly"]
        face_y = eyes["POSITION"][:, 1].mean()
        x, y, z = skin["POSITION"][skin["indices"]].mean(axis=1).T
        brow = (y > face_y+.002) & (y < face_y+.029) & (abs(x) < .070) & (z < -.05)
        labels = np.select([brow, y > face_y+.02, y > face_y-.125], [7, 8, 1], default=0)
        region = islands(skin, size, labels)
        diffuse = materials["Skin"]["pbrMetallicRoughness"]["baseColorTexture"]["index"]
        image = g.image_bytes(d["textures"][diffuse]["source"])
        lum = np.asarray(Image.open(BytesIO(image)).convert("L").resize((size, size)))
        region[(region >= 7) & (lum > 85)] = 1
        region[islands(eyes, size, np.full(len(eyes["indices"]), 6)) == 6] = 6
        path = work / "skin.png"
        Image.new("RGB", (size, size), (128, 128, 255)).save(path)
        mix(path, region, [(1, "H"+uniform[1:3], .31, 7), (6, "H06", .12, 6),
                           (7, "H07", .24, 6), (8, "H09" if uniform.startswith("R03") else "H08", .27, 6)])
        index = len(d["textures"])
        d["textures"].append({"source": len(d["images"])})
        changes[len(d["bufferViews"])] = path.read_bytes()
        d["images"].append({"mimeType": "image/png", "bufferView": len(d["bufferViews"]),
                            "name": uniform[:3]+"_microrelief"})
        d["bufferViews"].append({"buffer": 0, "byteLength": 0})
        for key in ("Skin", "high-poly"):
            materials[key]["normalTexture"] = {"index": index, "scale": .46}
    pack(g, target, changes)
    for original, saved in zip(g.primitives(), Glb(target).primitives()):
        assert all(np.array_equal(original[key], saved[key]) for key in ("POSITION", "indices", "TEXCOORD_0"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    args = parser.parse_args()
    with TemporaryDirectory() as directory:
        apply(args.source, args.target, Path(directory))
