"""Open and bind a sealed page block, then print the school reader."""

from io import BytesIO

import numpy as np
from meshutil import vertex_normals
from PIL import Image, ImageDraw, ImageFont
from pupils.atlas import encode
from pupils.shape import unit

MID = -52.0
HEIGHT = 1270.0
PITCH = 0.17
SLOPES = (0.253, 0.563)
Z0 = -486.0
Z1 = -260.0
HALF = 245.0


def leaves():
    pages = []

    def quad(verts, ref, kind="edge"):
        v = np.stack(verts)
        u = np.full((4, 2), [0.984, 0.25 if kind == "paper" else 0.75])
        if kind in ("text", "cover"):
            u[:, 0] = 0.488 + 0.471 * (v[:, 0] - MID) / 248.7
            u[:, 1] = (0.016 if kind == "text" else 0.512) + 0.468 * (v[:, 2] - Z0) / (Z1 - Z0)
        if kind == "cover":
            u[:, 0] = 0.976 - u[:, 0]
        if kind == "paper":
            # The short fore-edge band is shared between all four page blocks.
            bottom = (
                HEIGHT
                - PITCH * (v[:, 2] + 395.0)
                + np.maximum(SLOPES[0] * (v[:, 0] - MID), -SLOPES[1] * (v[:, 0] - MID))
            )
            u[:, 1] = np.where(v[:, 1] - bottom > 3.0, 0.053, 0.433)
        a, b, c, d = v
        normal = np.cross(b - a, c - a) + np.cross(c - a, d - a)
        if np.dot(normal, ref) < 0:
            ix = [0, 3, 2, 1]
            v = v[ix]
            u = u[ix]
        pages.append((v, u))

    def mark(x, z, h):
        rising = abs(x) * SLOPES[0 if x >= 0.0 else 1]
        bottom = HEIGHT - PITCH * (z + 395.0) + rising
        return np.array([MID + x, bottom + h, z])

    def ring(x):
        p = abs(x) / HALF
        thick = 10.2 + 4.8 * np.sin(p * np.pi) ** 0.86 + 1.28 * np.sin(2.0 * p * np.pi)
        return np.stack(
            [
                mark(x, z, h)
                for z, h in [
                    (Z0, 0.0),
                    (Z1, 0.0),
                    (Z1, 2.28),
                    (Z1 - 3.0, 2.28),
                    (Z1 - 3.0, thick),
                    (Z0 + 3.0, thick),
                    (Z0 + 3.0, 2.28),
                    (Z0, 2.28),
                ]
            ]
        )

    lines = np.linspace(-HALF, HALF, 31)
    rims = [ring(x) for x in lines]
    for a, b in zip(rims, rims[1:]):
        for j, (normal, kind) in enumerate(
            [
                ([0, -1, 0], "cover"),
                ([0, 0, 1], "edge"),
                ([0, 1, 0], "edge"),
                ([0, 0, 1], "paper"),
                ([0, 1, 0], "text"),
                ([0, 0, -1], "paper"),
                ([0, 1, 0], "edge"),
                ([0, 0, -1], "edge"),
            ]
        ):
            i = (j + 1) % 8
            quad([a[j], a[i], b[i], b[j]], normal, kind)
    for s, rim in [(-1, rims[0]), (1, rims[-1])]:
        a, b, c, d, e, f, g, h = rim
        u, w, p, z = [
            mark(248.7 * s, y, t) for y, t in [(Z0, 0.0), (Z1, 0.0), (Z1, 2.28), (Z0, 2.28)]
        ]
        mid = mark(246.8 * s, (Z0 + Z1) * 0.5, 2.28)
        quad([d, e, f, g], [s, 0, 0], "paper")
        quad([a, b, w, u], [0, -1, 0], "cover")
        quad([w, p, c, b], [0, 0, 1])
        quad([a, h, z, u], [0, 0, -1])
        quad([u, z, p, w], [s, 0, 0])
        quad([p, c, d, mid], [0, 1, 0])
        quad([g, h, mid, d], [0, 1, 0])
        quad([mid, h, z, p], [0, 1, 0])
    vertices, uv = map(np.vstack, zip(*pages))
    tris = (np.arange(256)[:, None, None] * 4 + np.array([[0, 1, 2], [0, 2, 3]])).reshape(-1, 3)
    return vertices, uv, tris


def book(p, pose):
    v, uv, tri = leaves()
    j = np.tile([8, 17, 0, 1], (len(v), 1))
    k = np.clip(0.5 + (v[:, 0] - MID) / 394.0, 0.0, 1.0)
    w = np.c_[k, 1.0 - k, np.zeros((len(k), 2))]
    inv = np.linalg.inv(np.einsum("ij,ijkl->ikl", w, pose[j]))
    rest = np.einsum("ijk,ik->ij", inv[:, :3], np.c_[v * 0.001, np.ones(len(v))])
    norm = unit(np.einsum("ijk,ik->ij", inv[:, :3, :3], vertex_normals(v, tri)))
    for name, val in [
        ("indices", tri),
        ("POSITION", rest),
        ("TEXCOORD_0", uv),
        ("JOINTS_0", j),
        ("WEIGHTS_0", w),
        ("NORMAL", norm),
    ]:
        if p[name].shape != val.shape:
            raise ValueError(name)
        p[name][:] = val


def typeset(a, face):
    src = a.source(a.by_name("R06_ReadingBook"))
    scale = 3
    paper = (221, 212, 191)
    leather = (98, 46, 40)
    gilt = (190, 145, 86)
    ink = (63, 56, 52)
    red = (137, 58, 47)
    item = Image.new("RGB", (768 * scale, 768 * scale), paper)
    pen = ImageDraw.Draw(item)

    def line(box, colour, width=1):
        pen.line(
            tuple(int(p * scale) for p in box), fill=colour, width=max(1, round(width * scale))
        )

    def box(bounds, colour=None, fill=None, width=1):
        pen.rectangle(
            tuple(int(p * scale) for p in bounds),
            outline=colour,
            fill=fill,
            width=max(1, round(width * scale)),
        )

    def write(x, y, s, pt, colour=ink, anchor="lm"):
        font = ImageFont.truetype(BytesIO(face), int(pt * scale))
        pen.text((x * scale, y * scale), s, font=font, fill=colour, anchor=anchor)

    for left, no, label in [
        (43, 24, "校园读本   /   课堂阅读"),
        (404, 25, "第三课   /   阅读与表达"),
    ]:
        write(left, 41, label, 10, red)
        line((left, 54, left + 302, 54), red, 1.4)
        line((left, 325, left + 302, 325), red, 0.75)
        write(left + 151, 339, str(no), 11, ink, "mm")
    write(194, 82, "雨 过 长 廊", 22, ink, "mm")
    left = [
        "　　铃声停了。走廊里还有一阵脚步声，",
        "从窗口走到门边，又慢慢地走远。",
        "　　雨下得很轻。我把窗户推开一条缝，",
        "水顺着屋檐，落在楼下的铁皮上。",
        "　　隔着操场，我看见一个撑伞的人。",
        "他在教学楼门口站了一会儿，抬头望了望。",
        "我也抬起头，窗子里只有自己的脸。",
        "　　老师把书合上，教室里安静下来。",
        "　　下课铃响了。后排有人问，刚才从窗前",
        "经过的人，到底是谁？",
    ]
    for i, text in enumerate(left):
        write(44, 116 + 20.7 * i, text, 13.7)
    write(404, 82, "一  声音的远近", 16, red)
    write(404, 111, "第一遍，请先把眼睛闭上，听一听。", 13.7)
    write(404, 134, "把两种声音出现的地方画在纸上。", 13.7)
    write(404, 157, "开窗后，雨声有什么不同？", 13.7)
    write(404, 190, "二  再读一遍", 16, red)
    write(404, 219, "说明你想让同学在哪里停顿。", 13.7)
    box((403, 242, 706, 309), fill=(207, 196, 173))
    line((403, 242, 403, 309), red, 2.3)
    write(414, 257, "写作练习", 12.6, red)
    write(414, 277, "试着用一段话写出你上学时的路。", 12.4)
    write(414, 295, "不用颜色，只写你在路上听到的声音。", 12.4)
    # Printed cloth boards and recessed spine.
    box((0, 384, 768, 768), fill=leather)
    for start in [13, 376]:
        for inset in [20, 24]:
            box((start + inset, 394 + inset, start + 360 - inset, 751 - inset), gilt, width=0.86)
    box((363, 384, 386, 768), fill=(63, 28, 26))
    for i in [359.0, 367.0, 382.0, 389.0]:
        line((i, 386, i, 766), gilt, 0.91)
    write(557, 482, "武 大 附 中", 13, gilt, "mm")
    line((472, 511, 642, 511), gilt, 1.0)
    write(557, 554, "校园读本", 38, (211, 167, 106), "mm")
    line((472, 593, 642, 593), gilt, 1.0)
    write(557, 623, "教 师 用 书", 15, gilt, "mm")
    write(193, 685, "武 大 附 中", 12, gilt, "mm")
    pix = np.asarray(item.resize((768, 768), Image.Resampling.LANCZOS)).astype(float)
    y, x = np.indices((768, 768))
    rng = np.random.default_rng(6306)
    spine = abs(x - 374.5)
    fade = 24.0 * np.exp(-spine / 18.0) + 9.0 * np.exp(-((np.abs(spine - 358.0) / 9.0) ** 2))
    grain = rng.standard_normal((768, 768))
    linen = 3.1 * np.sin(x * 2.36 + 0.03 * y) + 1.54 * np.sin(y * 3.1 + 0.17 * x) + 2.73 * grain
    value = np.where(y < 384, grain * 1.89 - fade, linen - 0.71 * fade)
    pix += value[:, :, None]
    edge = (x > 747) & (y < 384)
    layers = 10.7 * np.sin(0.22 * y) + 5.1 * np.sin(0.51 * y) + 3.82 * np.cos(0.083 * y)
    pix[edge] = np.array([206.0, 192.0, 163.0]) + (layers + grain)[edge, None]
    encode(a, src, pix)
