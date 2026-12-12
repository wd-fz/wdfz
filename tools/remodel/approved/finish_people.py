"""Final bind-space sculpt and reference-detail bake for R01-04, R05 male and R06."""

from pathlib import Path
import argparse
import os
import subprocess
from tempfile import TemporaryDirectory

import cv2
import numpy as np
from PIL import Image
from io import BytesIO

from balance_people import VIEWS, project
from finish_mesh import Finish, ease, bell, deform, unit
from pixel_review import references, groups, rgb

CAST = ("lin", "shen", "qiao", "xu", "class_boy", "teacher")


def temple(role, p):
    x, y, z = p.T
    u, v, w = p.T.copy()
    # Fitted landmarks stay in metres. Move the lid and globe together.
    if role == "xu":
        face = ease((-0.018 - z) / 0.05) * ease((y - 1.465) / 0.045)
        mid = bell(y, 1.574, 0.058) * face
        v -= 0.0054 * mid
        u -= 0.0018 * mid
        w += 0.0019 * bell(y, 1.536, 0.018) * bell(x, -0.003, 0.019) * face
        v -= 0.0027 * bell(y, 1.511, 0.016) * face
        u += 0.0024 * np.tanh(x / 0.045) * bell(y, 1.534, 0.037) * face
        # Let the tucked bob break below the ear instead of forming a shelf.
        edge = (
            ease((np.abs(x) - 0.052) / 0.032)
            * ease((0.026 + z) / 0.045)
            * bell(y, 1.484, 0.045)
        )
        v -= edge * (0.007 + 0.003 * np.sin(157 * x + 71 * z))
        u -= edge * 0.004 * np.sign(x)
    elif role == "qiao":
        e = ease((np.abs(x) - 0.042) / 0.023) * bell(y, 1.572, 0.035)
        u += 0.0026 * e * np.sign(x)
        w -= 0.0021 * e
        v -= 0.0011 * e
        w += 0.0018 * bell(x, 0, 0.02) * bell(y, 1.553, 0.02) * ease(-z / 0.03)
    elif role == "shen":
        a = bell(y, 1.539, 0.026) * ease((np.abs(x + 0.005) - 0.029) / 0.030)
        u += np.tanh((x + 0.005) * 80) * a * 0.0028
        w -= 0.0014 * a
    elif role == "lin":
        a = bell(y, 1.547, 0.035) * ease((np.abs(x + 0.010) - 0.028) / 0.027)
        u += np.tanh((x + 0.010) * 100) * a * 0.0036
        w -= 0.0012 * a
    elif role == "teacher":
        a = ease((np.abs(x) - 0.051) / 0.022) * bell(y, 1.580, 0.032)
        u += 0.0018 * a * np.sign(x)
        w -= 0.0035 * a
        v -= 0.0015 * bell(y, 1.692, 0.023) * ease((x - 0.026) / 0.024)
    elif role == "class_boy":
        a = bell(y, 1.531, 0.028) * ease((np.abs(x) - 0.024) / 0.032)
        u += 0.0024 * np.sign(x) * a
        w += (
            0.0020
            * bell(y, 1.494, 0.017)
            * bell(x, -0.004, 0.022)
            * ease((-0.070 - z) / 0.025)
        )
    # Soften the helmet-like crown with continuous waves following each part.
    start, part, radius, depth, freq = {
        "lin": (1.676, -0.026, 0.048, 0.0036, 93),
        "shen": (1.646, -0.004, 0.050, 0.0039, 110),
        "qiao": (1.670, 0.001, 0.050, 0.0019, 82),
        "xu": (1.637, -0.016, 0.054, 0.0029, 86),
        "class_boy": (1.636, -0.018, 0.065, 0.0043, 169),
        "teacher": (1.676, -0.027, 0.055, 0.0045, 100),
    }[role]
    t = ease((y - start) / 0.045)
    phase = freq * (x - part) + 0.8 * np.sin(39 * z) + 0.25 * np.sin(69 * x + 22 * y)
    lift = (
        t
        * depth
        * (0.40 + 0.39 * np.sin(phase) + 0.21 * np.cos(phase * 1.8))
        * bell(x, part, radius * 1.65)
    )
    v += lift
    u += t * depth * 0.55 * np.sin(z * 54 + x * 46)
    return np.column_stack([u, v, w])


def sculpt(a):
    role = a.role
    for p in a.parts:
        mat = p["material"]
        if mat in (
            "Skin",
            "high-poly",
            "CombedLocks",
            "R04_Locks",
            "R06_CombedHair",
            "teeth_base",
            "R05_Fringe",
            "R03Ponytail",
        ):
            deform(p, lambda v: temple(role, v))
        if mat in ("R01Camera", "R01Strap"):
            # Shorten both leather ends without sliding the loop across the collar.
            def lift(v):
                t = ease((1.355 - v[:, 1]) / 0.177)
                u = v + t[:, None] * [0.0, 0.055, -0.006]
                if mat == "R01Strap":
                    u[:, 0] -= 0.009 * ease((v[:, 1] - 1.17) / 0.16)
                    u[:, 1] += 0.005 * ease((v[:, 1] - 1.33) / 0.075)
                    u[:, 2] += 0.009 * ease((v[:, 1] - 1.375) / 0.032)
                return u

            deform(p, lift)
        if mat == "R02Glasses":

            def frames(v):
                x, y, z = v.T
                r = x + 0.005
                arm = ease((np.abs(r) - 0.051) / 0.020)
                top = ease((y - 1.586) / 0.018)
                lower = (1 - top) * bell(np.abs(r), 0.052, 0.017)
                return v + np.column_stack(
                    [
                        -0.0028 * np.sign(r) * lower,
                        0.0084 * arm - 0.005 * bell(r, 0, 0.009),
                        np.zeros_like(x),
                    ]
                )

            deform(p, frames)
        if mat == "R04_Headphones":

            def cup(v):
                x, y, z = v.T
                pad = ease((-0.038 - z) / 0.032)
                return v + np.column_stack(
                    [
                        0.002 * np.tanh(80 * x) * pad,
                        -0.0016 * pad,
                        0.0013 * np.sin(600 * y) * pad * bell(np.abs(x), 0.038, 0.012),
                    ]
                )

            deform(p, cup)
        if mat in ("R02_casualsuit", "R02_Piping"):

            def fold(v):
                x, y, z = v.T
                hem = (
                    bell(y, 1.394, 0.031)
                    * ease((-0.027 - z) / 0.041)
                    * ease((0.119 - np.abs(x)) / 0.034)
                )
                return v + np.column_stack(
                    [
                        -0.0028 * hem,
                        -0.005 * hem * bell(x, -0.011, 0.024),
                        -0.0023 * hem,
                    ]
                )

            deform(p, fold)
        if mat in (
            "R01_casualsuit",
            "R03_casualsuit",
            "R04_casualsuit",
            "R06_casualsuit",
        ):

            def edge(v):
                x, y, z = v.T
                r = np.abs(x)
                if role == "qiao":
                    seam = bell(r, 0.118, 0.029) * bell(y, 1.372, 0.066)
                    trim = bell(y, 1.365 + 3.45 * x * x, 0.0064) * ease(
                        (0.088 - r) / 0.028
                    )
                    return v + np.column_stack(
                        [
                            np.sign(x) * seam * 0.0018,
                            0.00125 * seam,
                            -0.0017 * (seam + trim) * ease(-z / 0.05),
                        ]
                    )
                if role == "xu":
                    band = bell(y, 1.322 + 0.95 * r, 0.010) * ease((0.127 - r) / 0.046)
                elif role == "teacher":
                    band = bell(r, 0.090 + 0.27 * (y - 1.351), 0.012) * bell(
                        y, 1.315, 0.140
                    )
                else:
                    band = bell(y, 1.399, 0.017) * bell(x, -0.007, 0.106)
                return v + np.column_stack(
                    [0 * x, 0 * x, -0.0020 * band * ease(-z / 0.045)]
                )

            deform(p, edge)


def shape(args, role):
    a = Finish(args.source / (role + ".glb"))
    sculpt(a)
    if role in ("lin", "shen", "qiao"):
        from boy.raster import zbuffer
        from groom import locks

        hair = a.by_name("CombedLocks")
        skin = a.by_name("Skin")
        xyz, nn, uv, tri = locks(
            role, skin, skin["POSITION"].astype(float), zbuffer, crown=True
        )
        for k in ("WEIGHTS_0", "JOINTS_0"):
            hair[k] = np.tile(hair[k][:1], (len(xyz), 1))
        hair.update(POSITION=xyz, NORMAL=nn, TEXCOORD_0=uv, indices=tri)
    a.save(args.output / (role + ".glb"))


def bake(args, role):
    from boy.raster import zbuffer

    a = Finish(args.source / (role + ".glb"))
    originals = references(args.originals)
    refs = {
        Path(shot).stem: rgb(originals[name]).crop(rect)
        for name, _, rect, shot in groups()
        if shot.startswith("R/" + role + "/")
    }
    solid = [
        p
        for p in a.parts
        if p["material"]
        not in ("R06_ReadingBook", "CombedLocks", "ClearPrescriptionGlass")
    ]
    xyz = np.vstack([p["POSITION"] for p in solid])
    starts = np.cumsum([0] + [len(p["POSITION"]) for p in solid])
    faces = np.vstack(
        [p["indices"].astype(int) + start for start, p in zip(starts, solid)]
    )
    layers = []
    for view in VIEWS[role]:
        key = view["name"]
        ref = np.asarray(refs[key], np.float32)
        shot = np.asarray(rgb(args.frames / role / (key + ".png")), np.float32)
        if ref.shape != shot.shape:
            raise ValueError("Use native renders")
        xy, d = project(xyz, view)
        depth, hit, _ = zbuffer(xy, d, faces, ref.shape[:2])
        # Deep occlusion boundaries and the studio background must never get
        # projected onto clothing. This is a bake mask only, not a review mask.
        conf = cv2.distanceTransform((hit >= 0).astype("uint8"), cv2.DIST_L2, 3)
        detail = (ref - shot).clip(-67, 67)
        smooth = cv2.GaussianBlur(detail, (0, 0), 2)
        detail = 0.81 * smooth + 1.19 * (detail - smooth)
        scale = 1.0 if key == "close" else 0.50
        if key == "side":
            scale = 0.30
        change = scale * np.clip(detail, -58, 58) * ease((conf[:, :, None] - 0.6) / 4)
        # Remove reference-only silhouettes (camera strap, frame and the
        # model's outer jaw). A crease must not leave a second shadow when
        # an accessory follows its bone during motion.
        yy, xx = np.indices(ref.shape[:2])
        if key == "close":
            if role == "lin":
                leather = np.minimum(
                    abs(xx - 156 - 0.112 * (yy - 605)),
                    abs(xx - 387 + 0.024 * (yy - 605)),
                )
                change *= (
                    1 - (ease((23 - leather) / 7) * ease((yy - 585) / 18))[:, :, None]
                )
                change *= (
                    1
                    - (ease((yy - 882) / 15) * ease((119 - abs(xx - 285)) / 16))[
                        :, :, None
                    ]
                )
            if role in ("shen", "teacher"):
                # The metal frame is a separate mesh. Reject edges that only
                # occur on the original side of the portrait.
                gl = bell(yy, 303 if role == "shen" else 280, 50)
                change *= (1 - 0.98 * gl * ease((85 - ref.mean(2)) / 44))[:, :, None]
            if role == "shen":
                change *= (
                    1 - 0.8 * bell(yy, 706, 79) * ease((abs(xx - 282) - 108) / 39)
                )[:, :, None]
            if role not in ("class_boy",):
                face = ease((yy - 260) / 50) * ease((507 - yy) / 55)
                backdrop = ease((ref[:, :, 2] - ref[:, :, 0] + 6) / 9)
                change *= (
                    1 - face * backdrop * ease((abs(xx - ref.shape[1] * 0.5) - 79) / 23)
                )[:, :, None]
        if role == "shen" and key == "close":
            # Canvas belongs to its own skinned diagonal ribbon. Its trace
            # disappears behind the upper lapel in the portrait.
            trace = abs(xx - 37 - 0.617 * (yy - 645))
            change *= 1 - (ease((62 - trace) / 15) * ease((yy - 600) / 36))[:, :, None]
        layers.append((view, depth, change))
    for src in (0, 1):
        affected = [p for p in solid if a.source(p) == src]
        tex = Image.open(BytesIO(a.g.image_bytes(src))).convert("RGB")
        w, h = tex.size
        image = np.asarray(tex, np.float32)
        coords = np.vstack([p["POSITION"] for p in affected])
        uv = np.vstack([p["TEXCOORD_0"] for p in affected]) * [w, h]
        normal = np.vstack([p["NORMAL"] for p in affected])
        ix = np.cumsum([0] + [len(p["POSITION"]) for p in affected])
        triangles = np.vstack(
            [p["indices"].astype(int) + start for start, p in zip(ix, affected)]
        )
        _, hit, bary = zbuffer(uv, np.zeros(len(uv)), triangles, (h, w))
        valid = hit >= 0
        delta = np.zeros_like(image)
        points = np.flatnonzero(valid)
        # Limit temporary arrays to one strip even for the 2K clothing atlas.
        for block in np.array_split(points, len(points) // 90000 + 1):
            tri = triangles[hit.ravel()[block]]
            b = bary.reshape(-1, 3)[block]
            pos = np.einsum("ni,nij->nj", b, coords[tri])
            n = unit(np.einsum("ni,nij->nj", b, normal[tri]))
            total = np.zeros_like(pos)
            weight = np.zeros(len(pos))
            for view, depth, detail in layers:
                xy, d = project(pos, view)
                x, y = np.floor(xy).astype(int).T
                hh, ww = depth.shape
                close = view["name"] == "close"
                facing = {
                    "front": -n[:, 2],
                    "close": -n[:, 2],
                    "back": n[:, 2],
                    "side": -n[:, 0],
                }[view["name"]]
                ok = np.flatnonzero(
                    (x >= 1) & (x < ww - 1) & (y >= 1) & (y < hh - 1) & (facing > 0.09)
                )
                ok = ok[
                    np.abs(depth[y[ok], x[ok]] - d[ok]) < (0.0018 if close else 0.0035)
                ]
                if not len(ok):
                    continue
                # Bilinear colour sampling at texel centres. Visibility uses
                # nearest depth, so a foreground ear cannot bleed into a neck.
                xx, yy = (xy[ok] - 0.5).T
                i, j = np.floor(xx).astype(int), np.floor(yy).astype(int)
                u, v = (xx - i)[:, None], (yy - j)[:, None]
                signal = (1 - v) * (
                    (1 - u) * detail[j, i] + u * detail[j, i + 1]
                ) + v * ((1 - u) * detail[j + 1, i] + u * detail[j + 1, i + 1])
                strength = ease((facing[ok] - 0.09) / 0.66)
                if close:
                    strength *= ease(
                        np.minimum.reduce([xx, yy, ww - xx, hh - yy]) / 24.0
                    )
                f = strength * (8.0 if close else 1.0)
                # Leave stray hairs and accessories on their own surfaces.
                total[ok] += signal * f[:, None]
                weight[ok] += f
            corr = total / (weight[:, None] + 0.19)
            if src == 0:
                corr *= ease((pos[:, 1:2] - 1.32) / 0.080)
            # Protect black fibres and small highlights from clipping.
            old = image.reshape(-1, 3)[block]
            delta.reshape(-1, 3)[block] = np.clip(corr, -0.64 * old, 18 + 0.78 * old)
        dist, label = cv2.distanceTransformWithLabels(
            (~valid).astype("uint8"), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL
        )
        margin = (~valid) & (dist < 5.0)
        delta[margin] = delta[valid][label[margin] - 1]
        a.write_image(src, image + delta)
    a.save(args.output / (role + ".glb"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=["shape", "bake"])
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("roles", nargs="*", default=CAST)
    parser.add_argument("--originals", type=Path)
    parser.add_argument("--frames", type=Path)
    args = parser.parse_args()
    if args.source.resolve() == args.output.resolve():
        parser.error("Separate the pass directories")
    if args.step == "bake" and not (args.originals and args.frames):
        parser.error("Supply reference and render directories")
    cv2.setNumThreads(1)
    with TemporaryDirectory() as tmp:
        if args.step == "bake" or set(args.roles).intersection(("lin", "shen", "qiao")):
            lib = Path(tmp) / "raster.so"
            subprocess.run(
                [
                    "cc",
                    "-O3",
                    "-fPIC",
                    "-shared",
                    str(Path(__file__).parent / "boy/r05_fit.c"),
                    "-o",
                    str(lib),
                    "-lm",
                ],
                check=True,
            )
            os.environ["APPROVED_RASTER_LIB"] = str(lib)
        for role in args.roles:
            (shape if args.step == "shape" else bake)(args, role)
            print(role, flush=True)


if __name__ == "__main__":
    main()
