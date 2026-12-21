"""Use the existing lock sections, plait and frayed patch. Units are mm."""

import subprocess
import tempfile
from io import BytesIO
from pathlib import Path

import numpy as np
from finish_mesh import bell, ease
from PIL import Image

from .core import band, island, reshape


def boy(a):
    skin = a.by_name("Skin")
    fringe = a.by_name("R05_Fringe")
    for part in (skin, fringe):
        v = part["POSITION"].astype(float) * 1000.0
        x, y, z = v.copy().T
        h = island(skin, 1) if part is skin else np.ones(len(x))
        side = ease((abs(x) - 44) / 37)
        temple = side * ease((-z + 28) / 63.0)
        edge = bell(y, 1580, 53)
        # Follow the temple instead of spreading a rigid dome to the ears.
        v[:, 0] -= (
            np.sign(x) * h * ease((y - 1580) / 73) * side * (8.4 - 2.3 * bell(z, -70.0, 58.0))
        )
        v[:, 1] += h * (14.8 * edge * temple + 3.3 * bell(y, 1589, 37) * ease((-z - 140) / 30))
        v[:, 2] += h * ease((-z - 103) / 64.0) * (4.3 + 1.6 * side)
        v[:, 1] -= h * ease((y - 1666.0) / 57.0) * 4.78
        if part is skin:
            ear = (
                island(part)
                * ease((abs(x) - 59.0) / 11.0)
                * band(y, 1533.0, 1631.0, 23.0)
                * band(z, -76.0, -6.0, 18.0)
            )
            flare = ear * (0.68 + 0.32 * bell(y, 1578.0, 24.0))
            v[:, 0] += np.sign(x) * flare * 7.6
            v[:, 1] -= ear * 5.4
            v[:, 2] -= ear * 4.6
        reshape(part, v)


def wisps(a):
    part = a.by_name("R05_Flyaways")
    v = part["POSITION"].astype(float) * 1000.0
    for s, base in [(-1, 0), (1, 2856)]:
        for m, rows in ((28, 18), (14, 15)):
            seg = v[base : base + m * rows * 4].reshape(m, rows, 4, 3)
            base += seg.size // 3
            avg = seg.mean(axis=2)
            t = np.linspace(0, 1, rows)[None, :]
            k = np.arange(m)[:, None]
            h = k / (m - 1.0)
            # Retain a few loose strands across the temples. Redistribute the
            # rest into overlapping locks to fill the bare area over each ear.
            flow = ease(t / 0.29) * (1.0 - 0.23 * ease((t - 0.76) / 0.24))
            outer = rows == 15
            phase = k * 1.83 + 2.4 * t + s * 0.53
            width = 1.0 + flow * ((2.28 if outer else 1.16) * (0.63 + 0.37 * np.sin(phase)) + 0.43)
            if not outer:
                width = 1.0 + (width - 1.0) * ease((h + 0.05) / 0.65)
            drift = (
                (2.4 + 1.4 * np.sin(phase + 2.1)) if outer else (4.1 + 6.6 * bell(h, 0.28, 0.24))
            )
            tip = avg.copy()
            tip[:, :, 0] += s * flow * (drift + 1.22 * np.cos(phase + t * 4.4))
            tip[:, :, 1] += flow * (2.0 + 1.75 * np.cos(phase))
            tip[:, :, 2] += flow * ((6.6 + 3.6 * np.cos(2.7 * h)) if outer else 2.75 * h)
            # Turn the outer locks towards the cheek and sweep them
            # forward past the zygoma as they narrow towards the jaw.
            if outer:
                inward = ease((1590.0 - avg[:, :, 1]) / 85.0)
                strength = ease((abs(avg[:, :, 0]) - 50.0) / 16.0)
                tip[:, :, 0] -= s * flow * (7.5 + inward * (18.6 if s > 0 else 11.1)) * strength
                tip[:, :, 2] -= flow * (
                    15.0 + 31.0 * inward + 4.5 * ease((avg[:, :, 2] + 90.0) / 23.0)
                )
            else:
                lower = ease((1586.0 - avg[:, :, 1]) / 87.0)
                exposed = ease((abs(avg[:, :, 0]) - 52.0) / 16.0)
                tip[:, :, 0] -= s * flow * exposed * (3.0 + lower * (11.0 if s > 0 else 5.0))
                tip[:, :, 2] -= flow * exposed * (10.0 + 7.0 * lower)
            # Loose tips cross the high point of the cheek in the reference.
            if not outer:
                tip[:, :, 0] -= flow * s * bell(h, 0.31, 0.24) * (5.0 + 3.2 * lower)
                tip[:, :, 2] -= flow * bell(h, 0.31, 0.24) * 6.8
            seg[:] = tip[:, :, None, :] + (seg - avg[:, :, None, :]) * width[:, :, None, None]
    reshape(part, v, 0.19)
    slot = a.source(part)
    im = Image.open(BytesIO(a.g.image_bytes(slot)))
    buf = np.array(im)
    alpha = buf[:, :, 3].astype(float)
    buf[:, :, 3] = np.minimum(228, np.rint(alpha * 1.55))
    stream = BytesIO()
    Image.fromarray(buf).save(stream, format="PNG", optimize=True)
    a.changes[a.doc["images"][slot]["bufferView"]] = stream.getvalue()


def plait(a):
    part = a.by_name("R05_Braid")
    q = part["POSITION"].astype(float) * 1000
    v = q.copy()
    # Equivalent cross sections through the braid include all loose fibres.
    # Attenuate over the shoulder bend so the tie stays attached.
    from scipy.ndimage import gaussian_filter1d

    m = q[:, 2] < -56.0
    y = np.rint(q[m, 1]).astype(int)
    count = np.bincount(y, minlength=1701).astype(float)
    w = gaussian_filter1d(count, 9)
    for k in [0, 2]:
        axis = gaussian_filter1d(np.bincount(y, weights=q[m, k], minlength=1701), 9) / np.maximum(
            w, 1.0e-9
        )
        u = np.interp(q[:, 1], np.arange(len(axis)), axis)
        fall = ease((-q[:, 2] - 75.0) / 38.0) * ease((1422.0 - q[:, 1]) / 70.0)
        v[:, k] += fall * (0.155 * (u - q[:, k]) + (1.7 if k == 0 else -0.2))
    # Lift only the turn that rides on top of the raised collar.
    x, y, z = q.copy().T
    turn = (
        ease((y - 1396) / 57.0)
        * ease((1531 - y) / 54.0)
        * ease((z + 130.0) / 57.0)
        * ease((72.0 - z) / 53.0)
    )
    v[:, 1] += 5.6 * turn
    v[:, 0] -= 1.3 * turn
    reshape(part, v)


def turn_patch(a):
    garment = a.by_name("R05_casualsuit")
    patch = a.by_name("R05_FrayedSleeve")
    with tempfile.TemporaryDirectory() as d:
        src = Path(d) / "materials.npz"
        result = Path(d) / "drape.npz"
        np.savez(
            src,
            sleeve=garment["POSITION"] * 1000,
            faces=garment["indices"],
            patch=patch["POSITION"] * 1000,
            tri=patch["indices"],
        )
        subprocess.run(
            [
                "blender",
                "--background",
                "--factory-startup",
                "--python-exit-code",
                "1",
                "--python",
                str(Path(__file__).with_name("drape.py")),
                "--",
                str(src),
                str(result),
            ],
            check=True,
        )
        with np.load(result) as output:
            q, tri, bary = output["q"], output["tri"], output["bary"]
    from portrait.sportswear import prune
    from portrait.xu_action import bind

    weights = (
        np.eye(len(a.doc["skins"][0]["joints"]))[garment["JOINTS_0"]]
        * garment["WEIGHTS_0"][:, :, None]
    ).sum(1)
    remap = np.einsum("ij,ijk->ik", bary, weights[tri])
    bind(patch, slice(None), np.arange(len(q)), prune(remap))
    reshape(patch, q, 0.12)
