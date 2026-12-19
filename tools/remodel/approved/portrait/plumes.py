"""R03. Move a subset of the old scalp strips to the tied hair.

The cast's old card orientation is preserved. The transverse direction
of each strip comes from its tangent and the initial face normals.
"""

import numpy as np

from finish_mesh import ease, unit
from meshutil import vertex_normals
from portrait.condition import constrain
from portrait.sportswear import prune, rig

STRIPS = np.r_[0:18, 19:36:2, 91:109, 110:127:2]


def mask(n):
    return np.isin(np.arange(n) // 39, STRIPS)


def select(part):
    src = part["POSITION"].astype(float) * 1000.0
    rows = src.reshape(-1, 13, 3, 3)
    a, b, c = src[part["indices"]].transpose(1, 0, 2)
    normals = unit(np.cross(b - a, c - a)).reshape(-1, 2, 12, 2, 3)
    guide = unit(normals[STRIPS].mean((1, 3)))
    rail = np.concatenate([guide[:, :1], unit(guide[:, 1:] + guide[:, :-1]), guide[:, -1:]], 1)
    return rows[STRIPS], rail


def first(a):
    return next(p for p in a.g.primitives() if p["material"] == "R03Ponytail")


def stations():
    index = np.arange(len(STRIPS))[:, None]
    time = np.linspace(0.0, 1.0, 13)[None, :]
    steps = time + 0.026 * np.sin(time * 2.0 * np.pi)
    end = 54.5 + 2.38 * np.cos(index * 3.84) + 1.6 * np.sin(index * 1.415)
    # Shorter locks emerge low enough to soften the silhouette at the
    # very tip. The two layers overlap instead of sharing a cut line.
    loose = (index % 3) != 0
    start = np.where(loose, 41.9 + 6.03 * np.sin(1.034 * index), 4.47)
    end = np.where(loose, 59.9 + 2.16 * np.cos(2.196 * index) + 1.36 * np.cos(1.534 * index), end)
    along = start + steps * (end - start)
    return time, index, along


def binding(actor):
    _, _, r = stations()
    tail = first(actor)
    part = actor.by_name("CombedLocks")
    _, s = np.unique(np.round(tail["POSITION"][:, 1].astype(float) * 1.0e3, 2), return_inverse=True)
    # Linear skinning folds the middle of the ponytail when a large
    # pitch change is concentrated within a few rings. Keep the elastic
    # firmly on the head. Spread the drop to the neck over 36 sections,
    # easing both ends without a steep sigmoid at the shoulders.
    rows = np.arange(57, dtype=float)
    u = np.clip((rows - 5.0) / 36.0, 0.0, 1.0)
    h = 0.086
    neck = np.where(
        u < h, 0.5 * u * u / h, np.where(u > 1.0 - h, 1.0 - h - 0.5 * (1.0 - u) ** 2 / h, u - 0.5 * h)
    )
    neck /= 1.0 - h
    rings = np.zeros((57, 23))
    rings[:, 4] = 1.0 - neck
    rings[:, 2] = neck * ease((rows - 18.0) / 23.0)
    rings[:, 3] = neck - rings[:, 2]
    body = actor.by_name("R03Ponytail")
    # Store each joint once, including on rows with one active weight.
    body["JOINTS_0"][:] = [2, 3, 4, 0]
    body["WEIGHTS_0"][:] = rings[56 - s][:, [2, 3, 4, 0]]
    low = np.minimum(55, np.floor(r).astype(int))
    delta = np.minimum(1.0, r - low)[:, :, None]
    pose = (1.0 - delta) * rings[low] + delta * rings[low + 1]
    compact = prune(pose.reshape(-1, 23))
    rig(part, mask(len(part["POSITION"])), np.repeat(compact, 3, axis=0))


def place(actor):
    part = actor.by_name("CombedLocks")
    src = next(p for p in actor.g.primitives() if p["material"] == "CombedLocks")
    initial, rail = select(src)
    t, i, r = stations()
    side = np.where(i < len(i) // 2, -1.0, 1.0)
    phase = i * 2.617
    loose = (i % 3) != 0
    angle = 0.56 + 1.59 * ((5 * i + 3) % 23) / 22.0
    angle = side * (angle + 0.18 * np.sin(6.7 * t + phase) + 0.21 * np.cos(4.14 * t + 1.8 * phase))
    wobble = 0.85 + 1.35 * np.cos(phase + 15.0 * t) + 2.85 * np.sin(phase * 2.13 + 9.3 * t)
    # Follow the actual measured cross sections of the finished ponytail.
    base = first(actor)
    v = actor.by_name("R03Ponytail")["POSITION"].astype(float) * 1000.0
    _, k = np.unique(np.round(base["POSITION"][:, 1].astype(float) * 1e3, 2), return_inverse=True)
    s = 56 - k
    extent = np.full((2, 57, 3), np.inf)
    np.minimum.at(extent[0], s, v)
    np.minimum.at(extent[1], s, -v)
    middle = 0.5 * (extent[0] - extent[1])
    radius = -0.5 * (extent[0] + extent[1])
    from scipy.interpolate import PchipInterpolator

    c = PchipInterpolator(np.arange(57), middle)(np.minimum(r, 56.0))
    a = PchipInterpolator(np.arange(57), radius)(np.minimum(r, 55.0))
    c[:, :, 1] -= np.maximum(0.0, r - 56.0) * 5.13
    burst = ease((t - 0.014) / 0.248)
    fan = 3.7 + 2.53 * np.cos(i * 3.15) + wobble + np.sin(t * 11.3 + phase * 1.7) * 2.57
    fan = np.where(loose, 0.74 * fan, fan)
    spread = -7.74 + (7.74 + fan) * burst
    spread += t**5 * (3.3 + 5.17 * np.sin(phase + 1.0) + 1.47 * wobble)
    # Twist the loose tips outwards and let the short curls lean
    # towards the shoulder. Slow the narrowing of the inner sections.
    length = ease((r - 44.0) / 12.0)
    tuft = 1.0 + 0.34 * np.sin(phase * 0.19)
    a[:, :, 0] = np.maximum(a[:, :, 0], (11.2 + 5.1 * np.sin(phase * 0.67)) * length)
    a[:, :, 2] = np.maximum(a[:, :, 2], (8.2 + 2.45 * np.sin(phase * 0.31)) * length)
    c[:, :, 0] += length * (5.0 * np.cos(0.47 * phase) * np.sin(t * 7.25) + 2.68 * np.sin(0.91 * phase))
    c[:, :, 0] += np.sin(angle) * (a[:, :, 0] + spread)
    c[:, :, 2] += np.cos(angle) * (a[:, :, 2] + spread)
    # Let flyaway ends clear the shoulder even when the head turns.
    base_center = PchipInterpolator(np.arange(57), middle)(np.minimum(r, 56.0))
    plane = 68.0 + 39.0 * ease((r - 12.0) / 28.0) - 6.0 * ease((r - 49.0) / 8.0)
    c[:, :, 2] = np.maximum(c[:, :, 2], plane + 1.25 * np.sin(0.8 * phase + 0.16 * r))
    c[:, :1] = 0.32 * c[:, :1] + 0.68 * base_center[:, :1]
    c[:, 1:2] = 0.57 * c[:, 1:2] + 0.43 * base_center[:, 1:2]
    c[:, 2:3] = 0.90 * c[:, 2:3] + 0.10 * base_center[:, 2:3]
    for _ in range(2):
        c[:, 1:-1] = 0.15 * (c[:, :-2] + c[:, 2:]) + 0.70 * c[:, 1:-1]
    d = unit(np.gradient(c, axis=1))
    cross = unit(np.cross(d, rail))
    width = (
        np.where(loose, 2.87 * tuft, 1.12)
        * (0.93 + 0.27 * np.cos(i * 1.35) + 0.22 * np.sin(phase + 6.0 * t))
        * (1.0 - 0.47 * t**3)
    )
    q = (
        c[:, :, None, :]
        + (cross * width[:, :, None])[:, :, None, :] * np.array([-1.0, 0.0, 1.0])[None, None, :, None]
    )
    p = q.reshape(-1, 3)
    subset = mask(len(part["POSITION"]))
    tr = part["indices"]
    f = (np.cumsum(subset) - 1)[tr[subset[tr].all(1)]]
    constrain(initial.reshape(-1, 3), f, p, min_area=0.038, min_cos=0.054)
    part["POSITION"][subset] = p * 0.001
    part["NORMAL"][subset] = vertex_normals(p, f)
    binding(actor)
