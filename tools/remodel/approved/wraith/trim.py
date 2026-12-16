"""Share the cloth atlas with lining, black tape, buttons and frayed thread."""

import numpy as np
from pupils.shape import bell, ease


def panel(width, height, x0, x1, y0, y1):
    x = np.linspace(x0, x1, width)
    y = np.linspace(y0, y1, height)
    return np.stack(np.meshgrid(x, y), axis=-1).reshape(-1, 2)


def texture(a, slot, tex):
    p = a.parts[slot]
    assert tex.shape == (len(p["POSITION"]), 2)
    p["TEXCOORD_0"] = (tex / [2048.0, 1024.0]).astype("f")
    material = a.doc["materials"][a.specs[slot]["material"]]["pbrMetallicRoughness"]
    material.update(baseColorFactor=[1.0, 1.0, 1.0, 1.0], baseColorTexture={"index": 4})


def apply(a, canvas):
    rng = np.random.default_rng(21361)
    lining = a.parts[2]
    v = lining["POSITION"].astype(float) * 1000.0
    # Blank armhole windows in the original coat chart are large enough
    # for the whole bib and both shirt points, each with a filter gutter.
    q = panel(15, 15, 206.0, 318.0, 82.0, 226.0)
    q[:, 0] = 262.0 + 0.66 * v[:225, 0]
    q[:, 1] = 82.0 + ((1528.0 - v[:225, 1]) / 628.0) ** 0.72 * 144.0
    verts = v[297:]
    inner = np.c_[869.0 + 0.249 * verts[:, 0], 192.0 - 0.207 * (verts[:, 2] + 29.0)]
    texture(
        a,
        2,
        np.vstack(
            [
                q,
                panel(6, 6, 780.0, 828.0, 82.0, 145.0),
                panel(6, 6, 842.0, 890.0, 82.0, 145.0),
                inner,
            ]
        ),
    )
    y, x = np.mgrid[79:230, 202:323]
    d = np.abs(x - 262.0)
    flap = bell(d, 6.0, 0.92) * 6.2 - 10.0 * bell(d, 8.0, 0.97)
    wave = 2.5 * np.sin(0.31 * x + 0.041 * y) + 2.4 * np.cos(0.163 * x - 0.007 * y)
    muslin = rng.normal(0.0, 2.06, x.shape) + 1.27 * np.sin(2.94 * x + 0.67 * y)
    fold = 1.0 - 0.36 * ease((d - 13.0) / 39.0) - 0.27 * ease((y - 147.0) / 73.0)
    body = (22.0 + wave + muslin + flap) * fold
    body *= 1.0 - 0.55 * ease((116.0 - y - d * 0.42) / 13.0)
    body -= 6.1 * bell(d, 19.0, 9.0) * bell(y, 108.0, 11.0)
    canvas[79:230, 202:323] = body[:, :, None] + [0.0, 1.0, 4.0]
    for x0 in [780, 842]:
        y, x = np.mgrid[-3:67, -3:52]
        edge = bell(x, 3.0, 1.0) + bell(x, 45.0, 1.0) + bell(y, 60.0, 1.0)
        points = (
            35.0
            + 0.088 * y
            + 6.3 * edge
            + np.sin(0.64 * x + 0.33 * y)
            + rng.normal(0.0, 2.48, x.shape)
        )
        points += 5.6 * np.cos(0.139 * x + 0.027 * y)
        points -= 11.0 * ease((18.0 - y) / 22.0)
        canvas[79:149, x0 - 3 : x0 + 52] = points[:, :, None] + [0.4, 0.9, 4.0]
    canvas[164:221, 841:898] = np.array([14.0, 15.0, 17.0]) + rng.normal(0.0, 1.53, (57, 57, 1))
    braid = []
    for x0 in [778, 810]:
        braid.append(panel(5, 14, x0, x0 + 22, 160, 225))
        y, x = np.mgrid[-4:70, -4:27]
        edge = bell(abs(x - 11.0), 8.5, 1.32)
        grain = np.sin(2.36 * y + 0.73 * x) + np.sin(1.72 * x - 0.32 * y)
        tape = 48.0 + 2.0 * grain + 11.0 * edge + rng.normal(0.0, 2.43, y.shape)
        tape *= 0.72 + 0.28 * ease((y + 0.3) / 17.0)
        canvas[156:230, x0 - 4 : x0 + 27] = tape[:, :, None] + [0.0, 1.0, 5.0]
    texture(a, 3, np.vstack(braid))
    buttons = []
    for count in [8] * 6 + [6] * 4:
        angle = np.arange(count) * 2.0 * np.pi / count
        q = np.c_[np.cos(angle), np.sin(angle)]
        buttons.append(np.vstack([q * 10.3, q * 10.0, q * 7.82, [0.0, 0.0]]) + [1882.0, 1002.0])
    texture(a, 5, np.vstack(buttons))
    y, x = np.mgrid[-14:15, -14:15]
    r = np.hypot(x, y)
    holes = bell(np.hypot(abs(x) - 2.3, abs(y) - 2.3), 0.0, 1.57)
    rim = 12.0 * bell(r, 7.65, 1.21) - 6.0 * bell(r, 5.8, 0.93)
    horn = (
        20.0
        + rim
        - 16.0 * holes
        + 2.67 * np.sin(0.47 * y - 0.29 * x)
        + rng.normal(0.0, 1.93, x.shape)
    )
    canvas[988:1017, 1868:1897] = horn[:, :, None] + [0.0, 1.0, 4.0]
