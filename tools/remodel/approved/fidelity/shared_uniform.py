"""One common classmate uniform for the normal and height-chart cameras.

Estimate the change of mean colour of each woven patch using both R05
and X09. Keep fine yarn and dirt coefficients, and the crest and neckline
in the portrait, intact. This changes no UVs or vertices.
"""

import subprocess
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

import cv2
import numpy as np
import scipy.sparse as sp
from finish_mesh import ease
from PIL import Image

from . import light
from .packing import _read_dct


def estimate(a, obs, folder):
    if a.parts[2]["material"] != "R05_casualsuit" or a.source(a.parts[2]) != 1:
        raise ValueError("Expect the shared uniform")
    buffer = Image.open(BytesIO(a.g.image_bytes(1)))
    if buffer.size != (2048, 2048) or [p[1:3] for p in buffer.layer] != [
        (2, 2),
        (1, 1),
        (1, 1),
    ]:
        raise ValueError("Unexpected texture")
    charts = np.vstack(
        [p.get("TEXCOORD_0", np.zeros((len(p["POSITION"]), 2))) for p in a.parts]
    )
    layers = []
    for family in ("R", "X"):
        info = light.parameters(a.role, family, folder)
        data = list(obs.materials(a.role, family, info, folder))
        parts, views = light.prepare(a, family, data)
        xyz, t, ind = parts
        for view, (_, target, frame, _) in zip(views, data, strict=True):
            if view.name == "close":
                continue
            h, w = frame.shape[:2]
            _, f, b = light.zbuffer(view.uv, view.depth, t, (h, w))
            take = (f >= 0) & (ind[t[f, 0]] == 2) & (view.weight > 0.05)
            valid = t[f[take]]
            coord = light.interpolate(charts, valid, b[take])
            bind = light.interpolate(xyz, valid, b[take])
            original = target[take].astype(float)
            pix = frame[take].astype(float)
            residual = original - pix
            # Protect the collar in R05. Folds that are visible from only one
            # direction may receive a colour measurement, never a background.
            strength = ease((1.32 - bind[:, 1]) / 0.09) * ease(
                (0.115 - bind[:, 2]) / 0.04
            )
            if family == "X":
                strength *= ease((0.02 - bind[:, 2]) / 0.04)
            m = 128
            uv = coord * m
            # Bilinear accumulation on native 16x16 colour blocks, with a
            # short falloff at the border of a measurement.
            grid = np.floor(uv - 0.5).astype(int)
            frac = ease((uv - 0.5 - grid - 0.2) / 0.6)
            total = sp.csr_matrix((len(grid), m * m))
            for ix in (0, 1):
                for iy in (0, 1):
                    q = grid + [ix, iy]
                    j = (q[:, 1] % m) * m + (q[:, 0] % m)
                    frac2 = (1.0 - np.abs(frac - [ix, iy])).prod(axis=1)
                    total += sp.csr_matrix(
                        (frac2, (np.arange(len(j)), j)), shape=total.shape
                    )
            layers.append((family, view.name, total, residual, strength, bind))
    return layers


def fit(layers, gain=1.0, smooth=0.3):
    m = 128
    base = np.zeros((m * m, 3))
    for _ in range(9):
        gradients = 0
        weights = 0
        for group, name, J, res, a, bind in layers:
            current = J @ base
            leftover = res - current
            if group == "R":
                importance = 1.0 + 8.0 * np.exp(-np.max(np.abs(res), 1) / 1.22)
                level = 1.09 if name == "front" else 1.26
                w = importance * level / (0.87 + np.mean(abs(leftover), 1))
            else:
                w = gain / (7.0 + np.mean(abs(leftover), 1))
            w = w * (0.15 + 0.85 * a)
            gradients += J.T @ (
                w[:, None] * np.clip(a[:, None] * res - current, -21.0, 21.0)
            )
            weights += J.T @ w
        step = (gradients - smooth * 0.03 * base) / (weights[:, None] + smooth * 0.06)
        base = np.clip(base + 0.83 * step, -12.0, 12.0)
    freeze = np.zeros(m * m, bool)
    for group, name, J, res, a, bind in layers:
        top = bind[:, 1] > 1.345
        freeze |= (J.T @ top.astype(float)) > 1e-8
    freeze = cv2.dilate(
        freeze.astype("uint8").reshape(m, m), np.ones((3, 3), "uint8")
    ).ravel()
    base[freeze != 0] = 0.0
    return base.reshape(m, m, 3)


def patch(a, delta):
    raw = a.g.image_bytes(1)
    with TemporaryDirectory() as temp:
        src = Path(temp) / "jacket.jpg"
        src.write_bytes(raw)
        photo = _read_dct(src)
        lum = delta @ np.array([0.299, 0.587, 0.114])
        planes = (lum, 0.564 * (delta[:, :, 2] - lum), 0.713 * (delta[:, :, 0] - lum))
        for j, (dct, data) in enumerate(zip((photo.Y, photo.Cb, photo.Cr), planes)):
            q = photo.qt[min(j, 1), 0, 0]
            mean = data if j else np.repeat(np.repeat(data, 2, 0), 2, 1)
            dc = np.round(mean * 8.0 / q).astype(np.int16)
            dct[:, :, 0, 0] += dc
        path = Path(temp) / "out.jpg"
        out = Path(temp) / "progressive.jpg"
        photo.write_dct(str(path), flags=["+OPTIMIZE_CODING"])
        subprocess.run(
            ["jpegtran", "-progressive", "-optimize", "-outfile", str(out), str(path)],
            check=True,
        )
        # Validation against the original image ceiling follows at export.
        a.changes[a.doc["images"][1]["bufferView"]] = out.read_bytes()
