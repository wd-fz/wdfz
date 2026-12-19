"""Resew both cloth tapes and all 298 teeth against the moving R05 jacket."""

import numpy as np
from finish_mesh import unit
from meshutil import vertex_normals
from portrait.sportswear import prune, surface
from portrait.xu_action import bind

from pupils.parts import piece


def anchor(a):
    p, v, t, r, b = piece(a, "R05_casualsuit", 4910)
    w = np.zeros((len(v), 23))
    w[b] = (np.eye(23)[p["JOINTS_0"][r]] * p["WEIGHTS_0"][r][:, :, None]).sum(1)
    t = t[(v[t, 2] < -63.0).all(1) & (v[t, 0].min(1) < 18.0) & (v[t, 0].max(1) > -23.0)]
    return v, t, w


def sample(v, t, xy):
    A = v[t, :2]
    M = np.concatenate([np.swapaxes(A, 1, 2), np.ones((len(t), 1, 3))], axis=1)
    B = np.einsum("ijk,lk->lij", np.linalg.inv(M), np.c_[xy, np.ones(len(xy))])
    z = np.sum(v[t, 2] * B, axis=2)
    z[B.min(2) < -1.0e-7] = np.inf
    ix = z.argmin(1)
    k = np.arange(len(ix))
    return z[k, ix], t[ix], B[k, ix]


def tube(path, n, r, ref=(0.0, 0.0, 1.0)):
    direction = unit(np.gradient(path, axis=0))
    if np.linalg.norm(path[-1] - path[0]) < 1.0e-5:
        direction[[0, -1]] = unit(path[1] - path[-2])
    side = unit(np.cross(ref, direction))
    front = np.cross(direction, side)
    phase = 2.0 * np.pi * np.arange(n) / n
    cross = (
        side[:, None, :] * np.cos(phase)[None, :, None]
        + front[:, None, :] * np.sin(phase)[None, :, None]
    )
    return (path[:, None] + np.asarray(r).reshape(-1, 1, 1) * cross).reshape(-1, 3)


def sew(actor):
    v, t, w = anchor(actor)
    tape = actor.by_name("R05_Piping")
    chain = actor.by_name("R05_Slider")
    girl = actor.role == "class_girl"
    y = np.linspace(892.0, 1399.0, 149)
    x = -3.3 - 1.9 * np.sin((y - 890.0) * 0.0051)

    if girl:
        y = np.linspace(871.8, 1369.8, 149)
        x = -0.68 * np.sin((y - 871.8) * 0.01234)
    offset = (2.28, 3.18) if girl else (1.48, 2.58)

    def attach(p, start, path, n, r, weights, ref=(0.0, 0.0, 1.0)):
        sec = slice(start, start + len(path) * n)
        pts = tube(path, n, r, ref)
        if girl and p is tape:
            # The long front panel bends sharply during a vault.
            pts[:, 2] += 0.621 * (np.repeat(path[:, 2], n) - pts[:, 2])
        p["POSITION"][sec] = pts * 0.001
        bind(p, sec, np.repeat(np.arange(len(path)), n), prune(weights))

    for i, s in enumerate([-1.0, 1.0]):
        wave = ((np.arange(len(y)) % 2) == i).astype(float)
        for panel in [True, False]:
            width = (5.46 if girl else 5.08) if panel else 1.41 + 0.39 * wave
            xy = np.column_stack([x + s * width, y])
            z, j, b = sample(v, t, xy)
            if not np.all(np.isfinite(z)):
                raise ValueError("zip past edge of jacket")
            W = (w[j] * b[:, :, None]).sum(1)
            path = np.column_stack([xy, z - offset[0 if panel else 1]])
            if panel:
                attach(tape, 864 + i * 894, path, 6, 1.55, W)
            else:
                attach(chain, i * 745, path, 5, 0.95 + 0.14 * wave, W)
    # The eye closes across the two top stops. The tab hangs
    # through the eye at an angle. Keep the split at each UV seam.
    p = tape["POSITION"][:432].reshape(72, 6, 3)
    ends = p[[0, -1]].mean(1) * 1.0e3
    rim = np.eye(23)[tape["JOINTS_0"][[0, 426]]]
    ew = (rim * tape["WEIGHTS_0"][[0, 426], :, None]).sum(1)
    c = np.array([0.0, 1366.5, -122.4] if girl else [-3.7, 1394.0, -113.6])
    a = np.linspace(0.0, 2.0 * np.pi, 19)
    eye = c + np.column_stack([4.65 * np.cos(a), 5.45 * np.sin(a), 2.5 * np.sin(a)])
    attach(chain, 1562, eye, 6, 1.52, np.tile(W[-1], (19, 1)))
    tilt = np.deg2rad(54.0 + 15.0 * np.sin(a))
    side = np.column_stack([np.cos(tilt), np.zeros(len(a)), np.sin(tilt)])
    tab = c + [0.0, -11.4, -4.4]
    shape = 4.29 * np.cos(a)[:, None] * side + np.sin(a)[:, None] * [0.0, 9.96, 2.9]
    attach(
        chain,
        1676,
        tab + shape,
        6,
        1.23 - 0.115 * np.sin(a),
        np.tile(W[-1], (19, 1)),
        np.cross(side, [0.0, 9.96, 2.9]),
    )
    for i, sign in enumerate([-1.0, 1.0]):
        root = c + ([sign * 1.72, 5.3, 5.78] if girl else [sign * 1.65, 4.9, 5.35])
        q = np.linspace(0.0, 1.0, 6)[:, None]
        bridge = root * (1.0 - q) + q * ends[i]
        bridge[:, 1] += (1.83 if girl else 1.4) * np.sin(q[:, 0] * np.pi)
        attach(chain, 1490 + i * 36, bridge, 6, 1.24, (1.0 - q) * W[-1] + q * ew[i])

    for p, begin in [(tape, 864), (chain, 0)]:
        m = np.arange(len(p["POSITION"])) >= begin
        normals = vertex_normals(p["POSITION"].astype(float) * 1000.0, p["indices"])
        if p is chain:
            for j in [1562, 1676]:
                start = slice(j, j + 6)
                finish = slice(j + 108, j + 114)
                normals[start] = normals[finish] = unit(normals[start] + normals[finish])
        surface(p, m, normals[m], np.ones(m.sum()))
