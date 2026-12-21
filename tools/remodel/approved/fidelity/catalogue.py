"""Colour and local forming for the two campus catalogue LODs.

Space is millimetres for measurements. Hand contacts already fitted in V
are immutable; finish changes on those objects affect only the stock colour.
"""

import numpy as np
from finish_mesh import bell, deform, ease, unit

from fidelity import equipment
from fidelity.equipment import surfaces


def adjust(p, code, name):
    x, y, z = p.T
    q = p.copy()
    if name == "can":
        # Fold the thin wall under the crimp. Preserve the tab, pressed base
        # and rolled lip; a single map moves both sides of each break.
        band = ease((y - 7) / 22) * ease((94 - y) / 19)
        sag = bell(y - 0.62 * x + 0.33 * z, 54, 13)
        dent = bell(x, -7, 17) * ease((z - 6) / 13) * bell(y + 0.23 * x, 60, 27)
        edge = bell(y + 0.32 * x + 0.21 * z, 30, 6)
        q[:, 2] -= band * (5.7 * dent + 3.65 * sag * ease((z - 2) / 13))
        q[:, 0] -= band * ease((x - 6) / 14) * (5.15 * sag - 1.57 * edge)
        q[:, 1] += band * (1.35 * edge - 2.42 * dent)
    elif name == "bottle":
        # Press five lobes into the PET base. Leave the bearing ring down
        # and carry the ribs through all transparent and tinted islands.
        r = np.hypot(x, z)
        a = np.arctan2(x, z)
        foot = 0.5 + 0.5 * np.cos(5 * a + 0.19)
        low = ease((40 - y) / 18) * ease((r - 9) / 14)
        band = bell(y, 48, 4) + bell(y, 73, 4) + bell(y, 98, 4) + bell(y, 122, 4)
        q[:, 1] += 2.84 * foot * low * ease((19 - y) / 14)
        factor = 1.0 - 0.119 * foot * low * ease(y / 9) - 0.046 * band
        q[:, [0, 2]] *= factor[:, None]
    elif name in ("key", "archivekey", "broadcastkey", "roomkey"):
        # A rolled bow and a burnished step on the shoulder.
        q[:, 1] += 0.24 * ease((y - 2) / 3) * bell(x, -30, 9) * np.cos(z * 0.26)
    elif name == "brolly":
        # Crimp the wrapped fabric at its tie, well short of the hook.
        t = np.arctan2(y - 37, x)
        w = ease((z + 230) / 123) * ease((146 - z) / 45)
        r = np.hypot(x, y - 37)
        fold = np.sin(7 * t + z * 0.005) * 0.071 * ease((r - 8) / 22)
        q[:, [0, 1]] = [0, 37] + (q[:, [0, 1]] - [0, 37]) * (
            1 + w * (fold - 0.068 * bell(z, 34, 16))
        )[:, None]
    elif name in (
        "map",
        "atlas",
        "paper_sample",
        "paper_sample_notch",
        "envelope",
        "campus_print",
        "hw",
        "notebook",
        "memo",
        "leave",
        "seal",
        "notice_fake",
    ) or name.startswith("notice"):
        # Carry the drawing, backing and exposed return along the same curl.
        # Stay clear of the centre where the folded map is grasped.
        if name.startswith("paper_sample"):
            q[:, 2] += 0.75 * np.sin(x * 0.033) * ease((abs(y) - 40) / 67)
        elif name == "campus_print":
            q[:, 1] += 0.57 * ease((x + 17) / 26) * ease((z - 5) / 14)
        elif name in ("hw", "notebook"):
            q[:, 1] += 2.45 * ease((x - 44) / 32) * ease((-z - 31) / 65) * ease(y / 6)
        elif name == "envelope":
            q[:, 1] += 0.68 * ease((x - 56) / 35) * np.sin(z * 0.048)
        elif name not in ("map", "atlas"):
            q[:, 1] += 0.97 * ease((abs(x) - 28) / 31) * np.sin(z * 0.035 + 0.7)
    elif name == "anniversary_cloth":
        q[:, 2] += (
            ease((6300 - abs(x)) / 1370)
            * ease((400 - y) / 760)
            * (11 * np.sin(0.0028 * x + 0.0017 * y) + 17 * np.sin(0.0046 * x))
        )
    elif name == "rain_ripple":
        a = np.arctan2(z, x)
        q[:, [0, 2]] *= (1 + 0.026 * np.sin(3 * a) + 0.016 * np.cos(5 * a))[:, None]
        q[:, 1] *= 1 + 0.11 * np.sin(2 * a - 0.7)
    elif name == "reagent_meniscus":
        q[:, 1] += 0.94 * bell(y, 54, 8) * ease((np.hypot(x, z) - 19) / 7)
    elif name == "clock_face" and code == "P05":
        # Keep 11:40. Widen the hands transversely, without moving either
        # spindle or the twelve hour and forty-eight minute index centres.
        for depth, angle in ((68, 8), (73, 11 + 2 / 3)):
            phi = 2 * np.pi * angle / 12
            tangent = np.array([np.cos(phi), -np.sin(phi)])
            at = abs(z - depth) < 0.21
            q[at, :2] += 0.4 * np.outer(p[at, :2] @ tangent, tangent)
        radial = unit(p[:, :2])
        q[:, :2] -= (
            radial
            * (ease((63.0 - z) / 1.2) * ease((168 - np.hypot(x, y)) / 5) * 4.8)[:, None]
        )
    return q


def paper_tint(p, name, color):
    x, y, z = p.T
    if name == "paper":
        color *= (0.78 + 0.19 * ease((y - 2) / 19) + 0.014 * np.sin(z * 0.11))[:, None]
    elif name in ("map", "atlas"):
        color *= (0.87 + 0.12 * ease((y - 2) / 16) + 0.03 * np.cos(z * 0.068))[:, None]
    elif name == "campus_print":
        edge = ease((abs(x) - 10) / 7) + ease((abs(z) - 16) / 7)
        color *= (0.84 + 0.074 * edge)[:, None] * [0.99, 0.96, 0.86]
    else:
        # A separate, warm cut edge below the pressed stock.
        color *= (1.0 - 0.14 * ease((3 - y) / 3))[:, None] * [0.959, 0.951, 0.927]


def stain(piece, code, name):
    pos = piece["POSITION"].astype(float) * 1000
    x, y, z = pos.T
    n = piece["NORMAL"].astype(float)
    color = piece["COLOR_0"][:, :3].astype(float)
    # Exposed edges catch more light than the oxide or coating below.
    tilt = 0.86 + 0.12 * np.clip(n[:, 1], -0.8, 1)
    if name == "battery" and code == "K03":
        # The stamp runs round the cylinder on the Z axle. A planar UV had
        # painted one black line from terminal to terminal.
        piece["TEXCOORD_0"][:] = np.stack([0.5 + x / 29.0, 0.49 - z / 52.0], axis=1)
        color[:] = [0.83, 0.82, 0.65]
    elif name == "battery":
        color *= (0.76 + 0.18 * ease((z - 23) / 4))[:, None]
    elif name == "clock_face":
        if code == "P03":
            color *= np.array([1.63, 1.70, 1.76])
        elif code == "P05":
            color *= np.where(z[:, None] > 64, 0.105, 0.186)
        elif code == "O08":
            color *= (0.63 + 0.36 * ease((z - 60) / 15))[:, None]
        else:
            color *= [0.83, 0.79, 0.73]
    elif name in (
        "paper",
        "paper_sample",
        "paper_sample_notch",
        "campus_print",
        "hw",
        "notebook",
        "envelope",
        "memo",
        "leave",
        "seal",
        "map",
        "atlas",
    ) or name.startswith("notice"):
        paper_tint(pos, name, color)
    elif name == "torch":
        if code == "K01":
            color *= (0.73 + 0.21 * ease((-z - 63) / 44))[:, None]
        if code in ("K06", "L02"):
            color = np.minimum(1.0, color * 1.2 + [0.04, 0.057, 0.05])
        if code == "K02":
            color = np.minimum(1.0, color * 1.24)
    elif name == "phone":
        color *= 0.72 if code in ("K04", "K01") else 0.96
    elif code == "K05":
        tarnish = bell(x + 0.25 * z, -15, 17)
        color *= (0.94 - 0.25 * tarnish)[:, None] * [0.95, 0.94, 0.89]
    elif name == "can":
        if code == "K07":
            color *= (1.07 - 0.24 * bell(y, 56, 9) + 0.13 * bell(y, 91, 8))[:, None] * [
                1.0,
                0.96,
                1.11,
            ]
        else:
            color *= (0.66 + 0.24 * ease((y - 100) / 14))[:, None]
    elif name == "bottle":
        if code == "K08":
            foot = bell(y, 18, 13)
            color *= (0.79 + 0.33 * foot + 0.21 * bell(y, 126, 7))[:, None] * [
                0.85,
                0.98,
                1.05,
            ]
        else:
            color *= 0.84
    elif name == "brolly":
        color *= (0.68 + 0.18 * ease((y - 14) / 51))[:, None]
    elif name == "cabinet_latch":
        color *= (0.62 + 0.35 * ease(z / 10))[:, None] * [0.93, 1.0, 0.98]
    elif name in ("mirror_frame", "mirror_glass"):
        edge = ease((abs(x) - 156) / 146)
        color *= (0.76 + 0.13 * edge)[:, None] * [0.86, 1.0, 1.01]
    elif name == "anniversary_cloth":
        fade = ease((abs(y) - 446) / 115)
        color *= (0.79 + 0.12 * fade)[:, None]
    elif name == "concrete_fracture":
        color *= (1.24 - 0.27 * ease((y - 0.2) / 0.36))[:, None]
    elif name == "rain_ripple":
        color *= (0.72 + 0.27 * ease(y / 4))[:, None]
    elif name == "reagent_meniscus":
        color *= (0.73 + 0.2 * bell(y, 54, 5))[:, None] * [0.69, 1.0, 0.9]
    elif name == "clock_cover":
        color *= (0.87 + 0.11 * bell(np.hypot(x, y), 154, 43))[:, None]
    else:
        color *= (0.945 + 0.33 * (tilt - 0.83))[:, None]
    piece["COLOR_0"][:, :3] = np.clip(color, 0, 1)


def match_body(piece, code, name):
    for obj, fn in (
        ("phone", equipment.telephone),
        ("card", equipment.card),
        ("snack", equipment.sealed),
        ("torch", equipment.barrel),
    ):
        if name == obj:
            deform(piece, fn)
            return
    if name != "usb":
        return
    p = piece["POSITION"]
    if code == "K04":
        # Extra insulation bevel in the detailed copy. The housing and
        # insulator are separate shells and the plug must stay full size.
        assert len(p) == 274 and np.min(p[192:, 0]) >= 0.0069
        body = {k: piece[k][:192] for k in ("POSITION", "NORMAL", "TANGENT")}
        deform(body, equipment.housing)
    elif code in ("K06", "N02"):

        def ring(pos):
            take = pos[:, 0] < 0
            q = pos.copy()
            q[take] = equipment.housing(pos[take])
            q[take, 2] = pos[take, 2] * (0.02697 / 0.045)
            return q

        deform(piece, ring)


def catalogue(asset, rich):
    for node in asset.doc["nodes"]:
        if "mesh" not in node:
            continue
        name = node["name"]
        for piece in surfaces(asset, name):
            code = piece["material"].removeprefix("Finish_")
            if rich:
                match_body(piece, code, name)
            deform(
                piece,
                lambda pos, code=code, name=name: (
                    adjust(pos * 1000, code, name) * 0.001
                ),
            )
            if name == "anniversary_cloth":
                # Both grids sample the same billow, including the visible
                # depth of the sag. Match the envelope, preserving tension.
                depth = piece["POSITION"][:, 2]
                scale = 0.127 / np.ptp(depth)
                base = depth.min()

                def billow(p, base=base, scale=scale):
                    q = p.copy()
                    q[:, 2] = (p[:, 2] - base) * scale - 0.049
                    return q

                deform(piece, billow)
            stain(piece, code, name)
