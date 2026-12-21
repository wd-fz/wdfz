"""X07 moves a raised hand up the pane while the second face leans in."""

import numpy as np
from atelier.core import band, reshape
from finish_mesh import bell, ease
from scipy.spatial.transform import Rotation


def silhouette(actor):
    laughing = actor.role == "x07b"
    if actor.role not in ("x07", "x07b"):
        raise ValueError(actor.role)
    for i, p in enumerate(actor.parts):
        pos = p["POSITION"].astype(float) * 1000.0
        x, y, z = pos.T
        if i >= 4:
            # The drape behind each face is not a separate child. Move the
            # hairline, elastic, long tail, eyes and jaw with the skull.
            roll = Rotation.from_euler(
                "YXZ", [-0.019, -0.027, -0.052] if laughing else [0.017, -0.019, 0.022]
            )
            delta = roll.apply(pos) - pos
            delta += np.array([14.6, 9.7, -3.0] if laughing else [5.8, 15.4, -0.8])
            if i == 4:
                guard = np.maximum(ease((y + 87.0) / 63.0), ease((-z - 53.0) / 17.0))
                delta *= guard[:, None]
            reshape(p, pos + delta, 0.36)
            continue
        if i == 3:
            # The complete hand has <1 mm of clearance in the glass pose.
            continue
        outer = ease((abs(x) - 61.0) / 110.0)
        arm = ease((abs(x) - 102.0) / 79.0)
        shoulder = band(y, 1186.0, 1449.0, 129.0)
        chest = band(y, 999.0, 1455.0, 158.0)
        inner = ease((162.0 - abs(x)) / 61.0)
        flow = band(y, 267.0, 885.0, 168.0) * ease((120.0 - abs(x)) / 52.0)
        # Keep the shoulder of the pressing arm and the wrist cuff clear.
        dx = shoulder * (4.2 + 3.8 * inner)
        dx -= 4.7 * outer * np.sign(x) * band(y, 983.0, 1251.0, 146.0)
        dy = shoulder * (13.0 + 21.0 * outer + 13.0 * bell(abs(x), 117.0, 65.0))
        dy += 22.0 * inner * chest * ease((11.0 - z) / 94.0)
        dy -= 7.1 * arm * ease((y - 1226.0) / 152.0)
        dz = chest * (4.1 - 0.053 * z) + flow * (0.027 * z + 5.1)
        dz += 9.1 * bell(y, 115.0, 68.0) * ease((y - 20.0) / 66.0)
        sleeve = 1.0 - arm * ease((y - 1081.0) / 127.0)
        reshape(p, pos + np.column_stack((dx, dy, dz)) * sleeve[:, None], 0.36)


def animate(actor, source, work, frames):
    from clearance import Rig
    from pane.build import ROLES
    from wraith import verify

    from fidelity.assets import Asset

    spec = next(s for s in ROLES if s.actor == actor.role)
    verify.layout(Asset(source), actor, spec)
    rig = Rig(actor.g)
    poses = {}
    for clip in actor.doc["animations"]:
        m = np.stack(
            [rig.pose(clip, t) for t in np.linspace(0.0, 1.0, max(257, frames))]
        )
        anchor = m[:, 4] @ np.linalg.inv(rig.ibm[4].astype(float))
        poses[clip["name"].removesuffix("_loop")] = np.concatenate(
            [m, anchor[:, None]], axis=1
        )
    verify.test(actor.parts, poses, work, frames, spec)


def glaze(actor, strength=1.0):
    """Dark track jacket and muted face in the unlit stairwell.

    A pane, wipe mark, handle, reflected second body and tarnish all cross
    the clothing in X07. Use a shared palette in material space. Never
    project the composited glass or either face onto the second actor.
    """
    from io import BytesIO

    from atelier.pigment import encode
    from PIL import Image

    for i in (0, 2, 3, 4, 6, 8):
        spec = actor.doc["images"][i]
        old = actor.g.image_bytes(i)
        rgb = np.asarray(Image.open(BytesIO(old)), dtype=np.float32)
        level = rgb.mean(2, keepdims=True)
        blue = np.array([0.95, 1.02, 1.1])
        if i == 4:
            high = ease((level - 37.0) / 55.0)
            # Preserve the satin piping at the dark shoulder seam.
            desired = (0.6 * rgb + 0.4 * level) * blue * (0.98 - 0.42 * high) + high * [
                0.0,
                0.73,
                1.96,
            ]
        elif i in (0, 8):
            # A cool shadow without crushing either of the two expressions.
            desired = rgb * (0.88 if i == 0 else 0.84) * [0.96, 1.0, 1.04]
        elif i == 6:
            desired = (0.7 * rgb + 0.3 * level) * 0.72 * blue
        elif i == 3:
            # A little more separation between wet locks and the dark cap.
            desired = rgb * [1.18, 1.21, 1.24] + [1.1, 1.3, 1.5]
        else:
            desired = rgb * 0.94
        # Preserve the highlights and the original black border of UV islands.
        amount = (
            strength * ease(level / 4.0) * (1.0 - 0.62 * ease((level - 154.0) / 58.0))
        )
        actor.changes[spec["bufferView"]] = encode(old, rgb + (desired - rgb) * amount)
