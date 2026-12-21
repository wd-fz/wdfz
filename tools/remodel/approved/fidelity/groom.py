"""Turn and taper damp locks in millimetres, keeping their original root rings.

The head, hair cap, face details and every other lock remain obstacles.
Use the skinned export's float32 precision even in Blender.
"""

import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np


def groom(actor):
    from atelier.core import ids, reshape
    from atelier.figures import FORM

    first = (
        FORM[actor.role][0]
        if actor.role in FORM
        else (4 if actor.role in ("x07", "x07b") else 0)
    )
    fixed = []
    faces = []
    pieces = []
    payload = {"role": actor.role}
    for p in actor.parts[first:]:
        if p["material"] == "Stray hairs" and actor.role not in (
            "patroller",
            "teacher",
            "roam",
            "corridor",
            "perimeter",
        ):
            # The long tied hair has its own topology and pivot.
            # X05 is tested against the entire arc in echo/motion.py.
            if actor.role in ("person", "sit"):
                continue
            faces.append(p["indices"].astype(int) + sum(map(len, fixed)))
            fixed.append(p["POSITION"].astype(float) * 1000.0)
            continue
        if p["material"] in ("Damp strands", "Stray hairs"):
            i = len(pieces)
            pieces.append(p)
            payload["block" + str(i)] = ids(p)
            payload["v" + str(i)] = p["POSITION"].astype(float) * 1000.0
            payload["t" + str(i)] = p["indices"].astype(int)
            continue
        faces.append(p["indices"].astype(int) + sum(map(len, fixed)))
        fixed.append(p["POSITION"].astype(float) * 1000.0)
    if len(pieces) not in (1, 2):
        raise ValueError("Missing damp lock surface")
    with TemporaryDirectory() as temp:
        f = Path(temp) / "input.npz"
        np.savez(f, fixed=np.vstack(fixed), triangles=np.vstack(faces), **payload)
        output = Path(temp) / "locks.npz"
        subprocess.run(
            [
                "blender",
                "-b",
                "--factory-startup",
                "-t",
                "2",
                "--python-exit-code",
                "1",
                "-P",
                __file__,
                "--",
                str(f),
                str(output),
            ],
            check=True,
        )
        with np.load(output) as result:
            for i, p in enumerate(pieces):
                reshape(p, result["v" + str(i)], 0.32)


def arc(n):
    x = np.linspace(0.0, 1.0, n)
    return x**1.52 * (2.28 - 1.28 * x)


def alterations(role, strand, width, key):
    n = len(strand)
    centre = strand.mean(1)
    r = arc(n)
    half = np.sin(np.pi * np.linspace(0.0, 1.0, n)) ** 1.2
    x, y, z = centre[-1]
    tangent = np.sign(x)
    level = abs(x)
    offset = np.zeros_like(centre)
    f = 0.5 + 0.5 * np.sin(2.727 * key)
    g = 0.5 + 0.5 * np.cos(1.417 * key)
    taper = 0.0
    ear = role == "roam" and 65.0 < level and 23.0 < y < 161.0 and -59.0 < z < 51.0
    if ear:
        # Aim for a veil in front of the helix. The longer locks
        # follow the cheek, shorter strands curl over the upper ear.
        stop = np.array([tangent * (87.0 + f * 8.0), 42.0 + 43.0 * g, -27.0 + 37.0 * f])
        if y < 82.0:
            stop[1] = max(17.0, y - 13.5)
        if level > 104.0:
            stop[0] += tangent * 3.0
        offset = (stop - centre[-1])[None, :] * r[:, None]
        offset[:, 0] += tangent * (6.5 + 2.6 * g) * half
        taper = 0.34 + f * 0.29
    elif 100.0 < y and level > 49.0:
        # Break the old comb-like rim. A few lighter hairs lift
        # above a closer underlying mass at the crown.
        offset[:, 0] = tangent * r * ((f - 0.72) * 6.9)
        offset[:, 1] = r * (f * 5.2 - 6.7)
        offset[:, 2] = half * (g - 0.5) * 7.2
        taper = 0.12 + 0.1 * g
    elif z < -47.0:
        offset[:, 0] = r * (f - 0.45) * 7.0
        offset[:, 1] = r * (-7.4 + 9.4 * g)
        taper = 0.11 + 0.17 * g
    else:
        offset[:, 1] = r * (-5.0 + 3.1 * f)
        taper = 0.1
    # Offset only the free end on a second attempt. That gives
    # interleaved locks room to move without changing the part line.
    if role in ("person", "sit", "x07", "x07b", "mouthless", "wide", "offset"):
        if role == "sit" and y < 24.0:
            return
        if z > 19.0 or z > 4.0 and y > 142.0:
            return
        # Side pieces hug the cheek, the shorter fringe leaves the
        # unclouded eye partially uncovered.
        tilt = tangent * (6.0 + 2.5 * f)
        taper = 0.53 + 0.57 * f
        if z < -61.0 and level < 55.0:
            tilt = tangent * (16.0 + 9.0 * g)
            taper = 0.75 + 0.66 * g
        offset[:, 0] = r * tilt + tangent * half * (1.5 + 1.3 * g)
        offset[:, 1] = r * (1.0 - f * 7.5)
        offset[:, 2] = r * (f - 0.42) * 8.0 - half * 5.3
    axis = strand - centre[:, None, :]
    width_gain = (0.65 * half + 0.6 * r)[:, None, None] * taper
    if role in ("patroller", "perimeter") and z > 66.0 and y < 105.0:
        # The full nod in the catch animation almost touches the lapel.
        return
    if ear and n >= 9:
        # Fan longer side locks sideways under the shorter ones.
        # Some sit on the crown, others already reach past the ear.
        for j in range(20):
            k = key * 1.761 + 2.39 * j
            center = centre.copy()
            extent = 13.0 + 18.0 * g
            end = np.array(
                [
                    tangent * (84.0 + (j % 4) * 2.4 + f),
                    35.0 + extent,
                    -31.0 + 16.0 * np.sin(k),
                ]
            )
            end[1] = min(y - 3.0, end[1])
            h = np.linspace(0.0, 1.0, n)
            w = h ** (1.25 + (j % 4) * 0.56)
            mid = np.array(
                [tangent * (5.0 + 4.0 * np.cos(k)), -3.5, 8.0 * np.sin(0.67 * k)]
            )
            center += w[:, None] * (end - centre[-1]) + mid * half[:, None]
            center[0] = centre[0]
            advance = (center - centre)[:, None, :]
            twine = (1.08 * half + 0.84 * h)[:, None, None] * axis
            for amt in (1.0, 0.67, 0.38):
                yield strand + amt * (advance + twine * (1.0 - 0.16 * (j % 4)))
    for amount in (1.0, 0.8, 0.59, 0.43, 0.3, 0.19, 0.11, 0.055):
        for tip in [False, True] if ear else [False]:
            c = offset.copy()
            if tip:
                c *= r[:, None] ** 2
                c[:, 0] += 4.0 * tangent * half
            yield strand + amount * (c[:, None, :] + axis * width_gain)


def arrange(src, dst):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from meshutil import vertex_normals
    from pupils.shape import bvh, normal, self_hits, unit
    from wraith.locks import clearance

    data = np.load(src)
    role = str(data["role"])
    v, t, group = data["v0"], data["t0"], data["block0"]
    if "v1" in data:
        v = np.vstack([v, data["v1"]])
        t = np.vstack([t, data["t1"] + len(data["v0"])])
        group = np.r_[group, data["block1"] + group.max() + 1]
    owners = group[t[:, 0]]
    solid = bvh(data["fixed"], data["triangles"])
    original = bvh(v, t)
    moved = set()
    busy = []
    tips = []
    # Largest locks first. Additional tie breaks are by source ID.
    for g in np.argsort(-np.bincount(group), kind="stable"):
        ii = np.where(group == g)[0]
        d = {21: 3, 24: 3, 30: 3, 36: 4, 40: 4, 44: 4, 48: 4}[len(ii)]
        local = t[owners == g]
        tri = np.searchsorted(ii, local)
        old = v[ii].reshape(-1, d, 3)
        facing = normal(v[ii], tri)
        area = np.linalg.norm(
            np.cross(*(v[ii][tri[:, j]] - v[ii][tri[:, 0]] for j in (1, 2))), axis=1
        )
        for q in alterations(role, old, d, g):
            if np.linalg.norm((q[-1] - old[-1]).mean(0)) > 73.0:
                continue
            sample = q.reshape(-1, 3)
            # Avoid folded ends or long, stretched triangles.
            axes = np.cross(*(sample[tri[:, j]] - sample[tri[:, 0]] for j in (1, 2)))
            if (
                np.sum(facing * axes, axis=1)
                < np.maximum(0.37 * area, 0.4 * np.linalg.norm(axes, axis=1))
            ).any():
                continue
            if (
                np.linalg.norm(axes, axis=1) > area * (3.54 if role == "roam" else 2.72)
            ).any():
                continue
            padded = clearance(sample, tri, d)
            if solid.overlap(padded) or any(b.overlap(padded) for b in busy):
                continue
            if any(
                owners[j] != g and owners[j] not in moved
                for j, _ in original.overlap(padded)
            ):
                continue
            raw = bvh(sample, tri)
            if solid.overlap(raw) or any(b.overlap(raw) for b in busy):
                continue
            if any(
                owners[j] != g and owners[j] not in moved
                for j, _ in original.overlap(raw)
            ):
                continue
            if len(self_hits(sample, tri)):
                continue
            normals = unit(vertex_normals(sample, tri)[tri].mean(1))
            if (normals * unit(axes)).sum(1).min() < 0.11:
                continue
            if not np.array_equal(q[0], old[0]):
                raise ValueError("Detached root")
            tips.append(np.linalg.norm((q[-1] - old[-1]).mean(0)))
            v[ii] = sample
            busy.append(raw)
            moved.add(g)
            break
    if not tips:
        raise ValueError("No clear locks")
    print(
        role,
        "damp locks",
        len(tips),
        "/",
        len(set(group)),
        "max sweep",
        max(tips),
        "over 6mm",
        sum(i > 6.0 for i in tips),
    )
    np.savez(dst, v0=v[: len(data["v0"])], v1=v[len(data["v0"]) :])


if __name__ == "__main__":
    arrange(*sys.argv[-2:])
