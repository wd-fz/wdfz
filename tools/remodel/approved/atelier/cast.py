"""Facial planes at profile, eyeglass arms and pinna of the live cast."""

import numpy as np
from finish_mesh import bell, ease

from .core import band, island, reshape


def webbing(actor, patterns):
    # Use the continuous rails before the last rigid bag translation as
    # the pattern, keeping the shipping indices and bone weights.
    first = actor.role == "lin"
    rail, item = ("R01Strap", "R01Camera") if first else ("R02Strap", "R02Bag")
    p = actor.by_name(rail)
    original_rail = p["POSITION"].astype(float) * 1000.0
    src = patterns.by_name(rail)
    for k in ("POSITION", "NORMAL", "TANGENT"):
        if k in p:
            p[k][:] = src[k]
    v = p["POSITION"].astype(float) * 1000.0
    h = actor.by_name(item)
    move = np.mean(h["POSITION"] - patterns.by_name(item)["POSITION"], axis=0) * 1000.0
    if first:
        # Keep the camera anchors, distribute the compression along both
        # rails rather than snapping back right above the shackle.
        original = patterns.by_name(item)["POSITION"].mean(0) * 1000
        lift = ease((110.0 - np.linalg.norm(v - original, axis=1)) / 80.0)
        rail = np.tile(np.arange(60), 4)
        along = np.repeat(lift[::60], 60) * (1.0 - ease(rail / 26.0))
        v += (along * 0.85 + lift * 0.15)[:, None] * move
    else:
        ratio = 0.94
        h["POSITION"][:] -= move * (1.0 - ratio) * 0.001
        u = np.tile(np.arange(165), 2)
        support = 1.0 - ease((u - 1.0) / 33.0) + ease((u - 108.0) / 54.0)
        v += support[:, None] * move * ratio
        # Ease the two turns where the old rail doubled back. Preserve
        # the signed normal against both the pattern and the shipping mesh.
        from portrait.condition import constrain

        constrain(original_rail, p["indices"], v, verbose=False, min_area=0.01, min_cos=0.08)
    reshape(p, v)


def lin(actor):
    skin = actor.by_name("Skin")
    v = skin["POSITION"].astype(float) * 1000
    x, y, z = v.copy().T
    # R01 profile: bring the bridge out in front of the upper lip. The
    # radix stays in the brow and the outer alar wings taper into the cheeks.
    front = ease((-z - 97) / 20)
    line = bell(x, 0, 10.9) * front
    v[:, 2] -= line * (
        3.25 * bell(y, 1575.4, 10.4) + 1.35 * bell(y, 1588, 10) - 1.38 * bell(y, 1607, 8.9)
    )
    v[:, 1] += front * bell(x, 0, 9.8) * 0.48 * bell(y, 1570, 8.0)
    # Keep the mentolabial fold just under the lower lip and round the
    # point of the chin instead of making the whole mandible protrude.
    chin = front * bell(x, 0, 25.7)
    v[:, 2] += chin * (2.92 * bell(y, 1518.8, 6.75) - 1.03 * bell(y, 1505, 7.1))
    v[:, 1] += 1.75 * bell(x, 0, 31) * bell(y, 1492, 8.5) * front
    jaw = bell(abs(x), 41, 16) * bell(y, 1512, 15) * bell(z, -82, 31)
    v[:, 1] += 0.95 * jaw
    v[:, 0] -= np.sign(x) * 1.15 * jaw
    reshape(skin, v)


def shen(actor):
    lens = actor.by_name("R02Glasses")
    v = lens["POSITION"].astype(float) * 1000
    # R02 has a fine lower rim and a darker top rail. Keep the two
    # hinge and nose-bridge junctions seated on their existing welds.
    for start in (0, 288):
        rail = v[start : start + 288].reshape(4, 72, 3)
        axis = rail.mean(0)
        mid = abs(axis[:, 0] + 5.5)
        free = ease((mid - 9.0) / 7.0) * ease((52.0 - mid) / 8.0)
        upper = ease((axis[:, 1] - 1580.0) / 28.0)
        shrink = free * (0.16 + 0.10 * upper)
        rail[:, :, :2] += (axis[:, :2] - rail[:, :, :2]) * shrink[None, :, None]
    for start, side in ((620, 1), (732, -1)):
        strips = v[start : start + 112].reshape(4, 28, 3)
        axis = strips.mean(0)
        u = np.linspace(0, 1, len(axis))
        hinge = ease(u / 0.13)
        ear = ease((u - 0.72) / 0.25)
        middle = hinge * (1 - ear)
        rel = strips - axis
        # Slightly deeper acetate rail, with a supporting flat shoe behind
        # the ear. Keep the hinge and the top of the lens in contact.
        rel[:, :, 1] *= 1 + 0.35 * middle + 0.11 * ear
        rel[:, :, 0] *= 1 + 0.27 * middle
        axis[:, 0] += side * (0.88 * middle + 0.34 * ear)
        axis[:, 1] += -1.74 * middle - 0.36 * ear
        strips[:] = axis + rel
    reshape(lens, v)
    # Both the opaque cap and combed shells must follow the shortened cut.
    skin = actor.by_name("Skin")
    cap = island(skin, 1)
    v = skin["POSITION"].astype(float) * 1000
    x, y, z = v.copy().T
    # Undo the radial expansion on the two shirt panels weighted to
    # Neck. Blend it back on the throat above the collar stand.
    neck_weight = ((skin["JOINTS_0"] == 3) * skin["WEIGHTS_0"]).sum(1)
    mask = (~cap) * (1.0 - ease((y - 1464.0) / 38.0))
    scale = 0.1 * neck_weight * ease((1530.0 - y) / 30.0) * ease((y - 1410.0) / 30.0)
    v[:, [0, 2]] -= (v[:, [0, 2]] - [1.12075, -2.58445]) * (mask * scale / (1.0 + scale))[:, None]
    v[:, 1] -= cap * ease((y - 1652) / 53) * 7.25
    v[:, 0] -= np.sign(x + 5.5) * cap * ease((abs(x + 5.5) - 49) / 33) * ease((y - 1608) / 36) * 4.5
    reshape(skin, v)


def teacher(actor):
    skin = actor.by_name("Skin")
    v = skin["POSITION"].astype(float) * 1000
    x, y, z = v.copy().T
    # This mesh contains the scalp as a separate connected component.
    # Select the lobule and outer helix only, feathering before the stem.
    ear = island(skin) * ease((abs(x) - 66) / 10) * band(y, 1545, 1618, 13) * band(z, -43, 9, 9)
    from scipy.spatial import cKDTree

    hair = actor.by_name("R06_CombedHair")["POSITION"] * 1000.0
    # Feather to zero on the patch overlapped by the short sideburns.
    ear *= ease((cKDTree(hair).query(v)[0] - 6.0) / 7.0)
    v[:, 0] += np.sign(x) * ear * (2.03 + 0.85 * bell(y, 1570, 11))
    v[:, 1] += ear * ((y - 1595) * 0.088 - 0.15)
    v[:, 2] -= ear * (1.48 + 0.32 * bell(y, 1589, 21))
    reshape(skin, v)


def qiao(actor):
    from .complexion import piping

    piping(actor)


def xu(actor):
    from portrait.xu_mesh import pieces

    from .core import ids

    shape = {p["material"]: p["POSITION"].astype(float) * 1000 for p in actor.parts}
    for name, p, mask, *_ in pieces(actor):
        pos = shape[p["material"]]
        q = pos[mask]
        x, y, z = q.copy().T
        if name == "skirt":
            train = ease((951 - y) / 343) * ease((z - 6) / 118)
            train *= 0.26 + 0.74 * ease((abs(x) - 71.0) / 64.0 + (y - 586.0) / 113.0)
            q[:, 2] += train * 27.0
            q[:, 0] += train * x * 0.056
            q[:, 1] -= train * 5.0
        if name.startswith("can"):
            q[:, 2] += -0.89 + 0.153 * (y - 1388.0)
            q[:, 1] += 2.55 - 0.072 * (z + 100.0)
            q[:, 0] -= np.sign(x) * 2.35
        if name == "loop":
            bridge = ease((-z - 3.0) / 86)
            q[:, 2] += (1.44 + 0.07 * (y - 1402.0)) * bridge
            q[:, 0] -= np.sign(x) * bridge * 2.35
            q[:, 1] += 4.2 * bridge
        if name == "bob":
            q[:, 1] -= 6.9 * ease((y - 1630.0) / 65.0)
            q[:, 0] -= 3.65 * ease((x - 75.0) / 32) * ease((y - 1470.0) / 64)
        if name == "sweepL":
            q[:, 0] -= 2.67 * ease((1595.0 - y) / 56.0)
            q[:, 2] += 2.94 * ease((1597.0 - y) / 56.0)
        pos[mask] = q
    for mat in ("R04_casualsuit", "R04_Headphones", "Skin"):
        reshape(actor.by_name(mat), shape[mat])
    locks = actor.by_name("R04_Locks")
    v = shape["R04_Locks"]
    # Only the six loose tendrils in front of her left ear. Narrow the
    # individual strands, tuck the tips behind the curve of the cheek.
    groups = ids(locks)
    for idx in range(5712, 6384, 112):
        m = groups == groups[idx]
        if m.sum() != 112:
            raise ValueError("Unexpected R04 strand")
        q = v[m].reshape(-1, 4, 3)
        c = q.mean(1)
        h = ease((1608.0 - c[:, 1]) / 62.0)
        q[:] = c[:, None, :] + (q - c[:, None, :]) * (1.0 - 0.36 * h[:, None, None])
        q[:, :, 0] -= 4.15 * h[:, None]
        q[:, :, 1] += 4.2 * h[:, None]
        q[:, :, 2] += 6.5 * h[:, None]
        v[m] = q.reshape(-1, 3)
    reshape(locks, v)


def class_boy(actor):
    from .pupils_fit import boy

    boy(actor)


def class_girl(actor):
    from .pupils_fit import plait, turn_patch, wisps

    wisps(actor)
    plait(actor)
    turn_patch(actor)
