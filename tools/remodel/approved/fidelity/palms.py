"""V01 wrist and sleeve profiles in bind space, shared by every grip."""

from io import BytesIO

import numpy as np
from atelier.core import reshape
from atelier.pigment import encode
from finish_mesh import bell, ease
from PIL import Image
from wraith.ink import raster


def garment(p, role, direction):
    pos = p["POSITION"].astype(float) * 1000.0
    x, y, z = pos.T
    d = -y
    a = np.arctan2(z, x * direction)
    body = p["material"] == "School sleeve"
    r = np.hypot(z, x)
    # The shell must continue along the sleeve instead of stopping
    # at the band which surrounds the wrist in the film.
    if role == "qiao":
        pull = 50.6 * ease((235.0 - d) / 40.0)
        if not body:
            pull = np.full_like(d, 50.6)
        else:
            pull = 47.9 * ease((241.0 - d) / 52.0)
        expand = 0.03 * ease((279.0 - d) / 79.0)
    elif role == "lin":
        pull = 4.3 * ease((163.0 - d) / 85.0)
        expand = (0.126 if body else 0.063) * ease((174.0 - d) / 89.0)
        if not body:
            pull -= 6.55 * ease((d - 34.0) / 12.0)
        else:
            pull += 1.7 * ease((63.0 - d) / 20.0)
    elif role == "shen":
        pull = 9.8 * ease((177.0 - d) / 106.0)
        expand = (0.135 if body else 0.102) * ease((194.0 - d) / 90.0)
        if body:
            pull += 4.82 * ease((106.0 - d) / 37.0)
        else:
            pull -= 3.2 * ease((d - 51.0) / 18.0)
    elif role == "xu":
        pull = 22.0 * ease((d - 22.0) / 72.0) * ease((192.0 - d) / 88.0)
        expand = (0.058 if body else 0.077) * ease((152.0 - d) / 57.0)
        if p["material"] == "V01_Poplin":
            pull += 4.63 * ease((83.0 - d) / 31.0)
            expand -= 0.08 * ease((80.0 - d) / 22.0)
        if p["material"] == "Sewn cuff":
            pull -= 3.1 * ease((d - 38.8) / 18.2)
    else:
        raise ValueError(role)
    if body:
        pleat = np.cos(5.0 * a + np.sin(d * 0.034) + d * 0.031)
        ripple = bell(d, 63.0, 19.0) if role != "qiao" else bell(d, 203.0, 10.0)
        expand += ripple * (0.036 * pleat + 0.031 * np.sin(d * 0.247 + np.sin(3.0 * a)))
    expand *= ease((r - 10.0) / 10.0)
    shape = pos + np.column_stack([x * expand, pull, z * expand])
    if role == "xu" and p["material"] in ("V01_Pearl", "V01_Thread"):
        origin = np.array([direction * 21.4, -29.0, -20.9])
        shape = origin + (shape - origin) * 1.31
        shape[:, 0] += direction * 0.64
        shape[:, 2] -= 0.74
    reshape(p, shape, 0.28)


def sports_ring(actor, p):
    # V01c shows a narrow perforated black band on the right wrist.
    # The working watch stays on the left, as in R03 and V03.
    pos = p["POSITION"].astype(float) * 1000.0
    d = -pos[:, 1]
    rz = pos[:, 2]
    rx = pos[:, 0]
    start = np.array(
        [
            18.0,
            24.0,
            29.5,
            35.3,
            43.0,
            51.6,
            61.9,
            72.7,
            84.6,
            97.0,
            112.0,
            128.0,
            143.0,
            157.0,
            167.0,
            175.0,
            180.0,
            198.4,
        ]
    )
    end = np.array(
        [
            18.0,
            19.6,
            21.2,
            23.1,
            34.6,
            37.4,
            39.2,
            49.0,
            62.0,
            78.0,
            93.0,
            104.0,
            115.0,
            124.0,
            130.0,
            134.0,
            137.0,
            147.8,
        ]
    )
    h = np.interp(d, start, end)
    h = np.where(d > 18.0, h, d)
    ridge = np.interp(
        d,
        start,
        [
            0.0,
            0.0,
            2.72,
            3.18,
            3.17,
            2.62,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0,
        ],
    )
    radius = np.maximum(np.hypot(rx, rz), 1.0e-5)
    w = 1.0 + ridge / radius
    shape = np.column_stack((rx * w, -h, rz * w))
    reshape(p, shape, 0.20)
    buf = actor.g.image_bytes(0)
    src = np.array(Image.open(BytesIO(buf))).astype(float)
    xyz = p["POSITION"].astype(float) * 1000.0

    def strap(points):
        x, y, z = points.T
        height = -y
        phase = np.arctan2(x, -z) * 27.0 + 4.6
        thickness = ease((height - 19.6) / 1.4) * ease((39.25 - height) / 1.68)
        leather = 34.0 + 1.26 * np.sin(phase * 5.34) * np.sin(2.9 * height)
        leather += 3.0 * np.cos(phase * 0.086)
        opening = np.abs((phase + 4.0) % 7.7 - 3.85)
        slot = ease((1.69 - opening) / 0.92) * ease((2.86 - abs(height - 29.6)) / 1.0)
        lip = bell(opening, 1.58, 0.36) * bell(height, 29.6, 2.76)
        hem = bell(height, 22.3, 0.57) + bell(height, 36.9, 0.56)
        leather += 6.7 * hem + 10.0 * lip - 21.0 * slot
        clasp = ease((7.0 - abs(phase - 4.0)) / 1.24)
        edge = ease((1.23 - abs(abs(phase - 4.0) - 6.1)) / 0.85)
        leather += clasp * 17.7 + edge * 24.2 - 24.3 * bell(phase, -3.8, 0.71)
        leather -= 12.5 * bell(phase, 2.0, 0.58) * ease((height - 29.0) / 1.1)
        return np.column_stack([thickness, leather, hem])

    take = raster(p, xyz, src.shape[1], src.shape[0], strap)
    tone = take[:, :, 1:2] + [-1.5, 0.6, 3.0]
    bufview = actor.doc["images"][0]["bufferView"]
    actor.changes[bufview] = encode(buf, src + (tone - src) * take[:, :, :1])


def cut(actor):
    role, side = actor.role.split("_")
    for p in actor.parts:
        name = p["material"]
        if name == "Hand skin" and role in ("shen", "xu", "lin"):
            pos = p["POSITION"].astype(float) * 1000.0
            gap = {
                "lin": (3.8, 14.0, 0.087),
                "shen": (30.0, 13.0, 0.112),
                "xu": (10.0, 15.0, 0.091),
            }
            d, width, thin = gap[role]
            taper = 1.0 - thin * ease((-pos[:, 1] - d) / width)
            pos[:, [0, 2]] *= taper[:, None]
            reshape(p, pos, 0.3)
        if name == "Hand skin" and role == "qiao":
            if side == "R":
                sports_ring(actor, p)
            else:
                # Leave the watch strap and its clearance untouched.
                pos = p["POSITION"].astype(float) * 1000.0
                pos[:, 1] += 50.6 * ease((-pos[:, 1] - 62.0) / 122.0)
                reshape(p, pos, 0.24)
        if name in (
            "School sleeve",
            "Sewn cuff",
            "V01_Poplin",
            "V01_Pearl",
            "V01_Thread",
        ):
            garment(p, role, -1.0 if side == "L" else 1.0)


def piping(actor):
    """Follow the outside seam with the existing stripe and its relief."""
    import cv2

    role = actor.role.split("_")[0]
    if role not in ("lin", "shen"):
        return
    p = actor.parts[3]
    if p["material"] != "School sleeve":
        raise ValueError("Jacket changed")
    mat = actor.material(p)
    for j in (
        actor.source(p),
        actor.doc["textures"][mat["normalTexture"]["index"]]["source"],
    ):
        src = actor.g.image_bytes(j)
        base = np.asarray(Image.open(BytesIO(src)))
        h, w = base.shape[:2]
        y, x = np.mgrid[:h, :w].astype("f")
        start = 0.721 if role == "lin" else 0.73
        end = 0.622 if role == "lin" else 0.586
        half = 0.079 if role == "lin" else 0.050
        pos = np.interp(
            (x + 0.5) / w,
            [0.0, 0.45, end - half, end + half, 0.964, 1.0],
            [0.0, 0.45, start - 0.088, start + 0.088, 0.964, 1.0],
        )
        val = cv2.remap(
            base,
            (pos * w - 0.5).astype("f"),
            y,
            cv2.INTER_CUBIC,
            borderMode=cv2.BORDER_WRAP,
        ).astype(float)
        if j == actor.source(p):
            if role == "lin":
                seam = ease((0.012 - abs(x / w - end)) / 0.004)
                val = (
                    val + [-15.0, -11.0, -12.0] + seam[:, :, None] * [67.0, 61.0, 54.0]
                )
            else:
                seam = ease((0.038 - abs(x / w - end)) / 0.008)
                val = (
                    val + [-11.0, -10.0, -11.0] + seam[:, :, None] * [36.0, 36.0, 34.0]
                )
        if j == actor.source(p):
            result = encode(src, val)
        else:
            # The tangents and material slots stay intact. Renormalise
            # the interpolated fabric normal before lossless PNG packing.
            normal = val - 127.5
            for gain in (127.5, 120.0, 110.0, 96.0, 80.0):
                axes = normal.copy()
                axes[..., :2] *= gain / 127.5
                axes *= 127.5 / np.maximum(
                    np.linalg.norm(axes, axis=2, keepdims=True), 1.0e-5
                )
                img = Image.fromarray(
                    np.rint(axes + 127.5).clip(0, 255).astype("uint8")
                )
                output = BytesIO()
                img.save(output, "PNG", optimize=True)
                result = output.getvalue()
                if len(result) <= len(src):
                    break
            else:
                raise ValueError("Sleeve relief exceeds original budget")
        actor.changes[actor.doc["images"][j]["bufferView"]] = result
