"""R01, R02. Refit the uniform trousers and overlap the waist under the jacket."""

import subprocess
import tempfile
from pathlib import Path

import numpy as np
from finish_mesh import bell, ease
from meshutil import adjacency, vertex_normals
from scipy.sparse.csgraph import connected_components

from .condition import constrain
from .sportswear import iron, knees, partslist, prune, rig, surface
from .xu_action import bind


def cutline(r):
    if r in ("class_boy", "class_girl"):
        return "R05_casualsuit"
    return {"lin": "R01_casualsuit", "shen": "R02_casualsuit", "qiao": "R03_casualsuit"}[r]


def release(v, t, w):
    """Untangle the original crotch using the rounded export coordinates."""
    with tempfile.TemporaryDirectory() as folder:
        job = Path(folder) / "trousers.npz"
        out = Path(folder) / "relaxed.npz"
        np.savez(job, pants_v=v, pants_t=t, pants_w=w)
        subprocess.run(
            [
                "blender",
                "--background",
                "--factory-startup",
                "-t",
                "2",
                "--python-exit-code",
                "1",
                "--python",
                str(Path(__file__).with_name("drape.py")),
                "--",
                str(job),
                str(out),
            ],
            check=True,
        )
        with np.load(out) as f:
            return f["pants"]


def denim(a, r):
    p, _, _, u, f, b, g = partslist(a, cutline(r))
    keep = np.bincount(g)[g] == 3485
    if keep.sum() != 3485:
        raise ValueError("trousers topology")
    region = keep[b]
    index = np.cumsum(keep) - 1
    back = index[b[region]]
    v = u[keep]
    t = index[f[keep[f].all(1)]]
    w = np.zeros((len(v), 23))
    w[back] = (np.eye(23)[p["JOINTS_0"][region]] * p["WEIGHTS_0"][region, :, None]).sum(1)
    q = iron(release(v, t, w), t, 2, 0.34)
    if r == "shen":
        q[:, 2] += 11.8 * bell(q[:, 1], 566.0, 93.0) * ease((-q[:, 2] - 25.0) / 82.0)
    weights = knees(q, w, hipwidth=488.0, inner=210.0)
    band = 0.072 * ease((q[:, 1] - 892.0) / 110.0)
    q[:, 0] *= 1.0 - band
    q[:, 2] -= band * (q[:, 2] + 19.0)
    p["POSITION"][region] = q[back] * 0.001
    surface(p, region, vertex_normals(q, t)[back], ease(np.linalg.norm(q - v, axis=1)[back] / 2.0))
    rig(p, region, weights[back])


def torso(v, t):
    low = v[:, 1] < 1190.0
    A = adjacency(t, len(v))
    _, g = connected_components(A[low][:, low])
    sel = np.zeros(len(v), bool)
    sel[low] = g == np.bincount(g).argmax()
    return sel


def cut(v, t, w, part, model, settings):
    shave, live, hip, pitch, top = settings
    x, y, z = v.T
    q = v.copy()
    if part == "pants":
        taper = ease((y - 765.0) / 154.0)
        q[:, 0] -= x * shave * taper
        q[:, 2] -= (z + 14.0) * shave * taper
        return q, w
    body = torso(v, t)
    h = 900.0 if model == "lin" else 893.0
    hem = ease((h + 168.0 - y) / 134.0) * body
    front = ease((-z + 30.0) / 140.0)
    q[:, 1] += pitch * front * hem
    # borrow hip rotation from the jogging bottoms; relax at waist
    stretch = ease((h + top - y) / (top + 3.0))
    if model in ("class_boy", "class_girl"):
        # Let the longer front panel travel with the thigh. Ease it
        # back into the chest above the bend rather than ending abruptly.
        stretch *= ease((1190.0 - y) / 120.0)
    thigh = stretch * (hip + live * front) * body
    leg = ease(0.5 + x / 209.0)
    out = w * (1.0 - thigh[:, None])
    out[:, 10] += thigh * leg
    out[:, 19] += thigh * (1.0 - leg)
    fade = ease((1164.0 - y) / 99.0) * body
    A = adjacency(t, len(q))
    D = A.sum(1).A
    for _ in range(7):
        out += 0.64 * fade[:, None] * (A @ out / D - out)
    smooth = fade * ease((-z - 40.0) / 82.0) * ease((y - 910.0) / 40.0)
    for _ in range(5):
        q += 0.38 * smooth[:, None] * (A @ q / D - q)
    if model in ("shen", "class_boy", "class_girl"):
        # Smooth handoff from pelvis to spine. Never split both thighs
        # across three torso bones. Only four weights are stored per row.
        f = ease((y - 979.0) / 66.0) * body
        if model in ("class_boy", "class_girl"):
            f = ease((y - 954.0) / 78.0) * body
        out[:, 1] += out[:, 0] * f
        out[:, 0] *= 1.0 - f
        c = ease((1045.0 - y) / 35.0) * body
        if model in ("class_boy", "class_girl"):
            c = ease((1132.0 - y) / 55.0) * body
        out[:, 1] += out[:, 2] * c
        out[:, 2] *= 1.0 - c
    return q, prune(out)


def hem(a, r):
    p, V, T, u, f, b, l = partslist(a, cutline(r))
    settings = (
        (0.165, 0.386, 0.048, 6.0, 272.0) if r == "lin" else (0.174, 0.401, 0.037, 7.0, 353.0)
    )
    if r in ("class_boy", "class_girl"):
        settings = (0.165, 0.467, 0.04, 10.0, 482.0)
    for n, cnt in [("pants", 3485), ("jacket", 4910)]:
        reg = np.bincount(l)[l] == cnt
        idx = reg[b]
        back = (np.cumsum(reg) - 1)[b[idx]]
        v = u[reg]
        t = (np.cumsum(reg) - 1)[f[reg[f].all(1)]]
        w = np.zeros((len(v), 23))
        w[back] = (p["WEIGHTS_0"][idx, :, None] * np.eye(23)[p["JOINTS_0"][idx]]).sum(1)
        q, W = cut(v, t, w, n, r, settings)
        move = np.linalg.norm(q - v, axis=1)
        h = idx.copy()
        update = ((move > 0) | (abs(W - w).max(1) > 1e-6))[back]
        h[idx] = update
        j = back[update]
        bind(p, h, j, W)
        p["POSITION"][h] = q[j] * 0.001
        surface(p, h, vertex_normals(q, t)[j], ease(move[j] / 2.0))


def smooth_seams(a, r, original):
    """Open the folded rise and relax the lower sleeve without rounding the cuff."""
    p = a.by_name(cutline(r))
    from meshutil import weld

    V, T, B = weld(original.astype(float) * 1e3, p["indices"], 0.001)
    _, g = connected_components(adjacency(T, len(V)))
    for count in (3485, 4910):
        reg = np.bincount(g)[g] == count
        use = reg[B]
        index = np.cumsum(reg) - 1
        back = index[B[use]]
        v = V[reg]
        t = index[T[reg[T].all(1)]]
        goal = np.zeros_like(v)
        goal[back] = 1e3 * p["POSITION"][use].astype(float)
        x, y, z = goal.T
        if count == 3485:
            target = (
                ease((62.0 - abs(x)) / 42.0)
                * ease((80.0 - abs(y - 792.0)) / 59.0)
                * ease((82.0 - abs(z + 15.0)) / 37.0)
            )
        else:
            target = ease((x - 197.0) / 24.0) * ease((913.0 - y) / 49.0)
        q = goal.copy()
        A = adjacency(t, len(goal))
        h = A.sum(1).A
        for _ in range(5 if count == 3485 else 3):
            q += 0.26 * target[:, None] * (A @ q / h - q)
        # The schoolgirl's old upper sleeve is folded back through itself.
        # Her new panel was already constrained to the local outward normals.
        if count == 4910 and r != "class_girl":
            mask = v[:, 1] < 1185.0
            u = q[mask]
            constrain(
                v[mask],
                (np.cumsum(mask) - 1)[t[mask[t].all(1)]],
                u,
                min_area=0.055,
                min_cos=0.08,
                verbose=False,
            )
            q[mask] = u
        shift = np.linalg.norm(q - goal, axis=1)
        p["POSITION"][use] = q[back] * 0.001
        surface(p, use, vertex_normals(q, t)[back], ease(shift[back] / 0.38))
