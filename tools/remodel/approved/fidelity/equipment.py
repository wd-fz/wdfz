"""V02/V03. Preserve contact points across both sets of held props."""

import numpy as np
from finish_mesh import deform, ease


def surfaces(asset, node):
    mesh = next(n["mesh"] for n in asset.doc["nodes"] if n["name"] == node)
    slots = {id(v) for v in asset.doc["meshes"][mesh]["primitives"]}
    return [
        p for spec, p in zip(asset.specs, asset.parts, strict=True) if id(spec) in slots
    ]


def barrel(p):
    # The folded field torch originally had a 49 mm grip in the light
    # version and a 36 mm grip in close-up. Keep the underside of the lens
    # on the table at Y=0 and step down towards the thumb rest.
    q = p.copy()
    t = p[:, 2] * 1000.0
    factor = np.interp(
        t,
        [-125, -92, -80, -72, -63, -58, -51, -46, -38, 51, 63, 75, 97],
        [
            1,
            0.99,
            0.92,
            0.74,
            0.66,
            0.69,
            0.694,
            0.68,
            0.718,
            0.718,
            0.72,
            0.779,
            0.779,
        ],
    )
    q[:, :2] = (q[:, :2] - [0, 0.04]) * factor[:, None] + [0, 0.04]
    return q


def telephone(p):
    # Rounded metal frame and glass sit at the same heights as V03_LCD.
    q = p.copy()
    q[:, 0] *= 0.986
    q[:, 1] = (q[:, 1] - 0.001) * 0.948 + 0.0008
    return q


def crook(p):
    # The two shafts coincide. Change the grip diameter, keeping
    # the hook direction intact in this asset’s own coordinates.
    q = p.copy()
    grow = 1.0 + 0.101 * ease((0.054 - p[:, 1]) / 0.018) * ease(
        (p[:, 1] + 0.069) / 0.029
    )
    q[:, [0, 2]] *= grow[:, None]
    return q


def housing(p):
    q = p.copy()
    q[:, 0] = (p[:, 0] + 0.0345) * (0.02697 / 0.045) - 0.01697
    q[:, 1] = (p[:, 1] - 0.001) * (0.00936 / 0.012) + 0.00321
    q[:, 2] *= 0.00801 / 0.0105
    return q


def card(p):
    # Keep the raised magnetic strip on the face of the thinner laminate.
    q = p.copy()
    q[:, 0] *= 45 / 47
    q[:, 1] = 0.00195 + (p[:, 1] - 0.002) * 0.46
    q[:, 2] *= 30 / 32
    return q


def sealed(p):
    q = p.copy()
    q[:, 1] = (q[:, 1] - 0.0128) * 0.84 + 0.007
    return q


def unwrapped(p):
    q = p.copy()
    q[:, 1] = (q[:, 1] - 0.009) * 0.984 + 0.007
    q[:, 2] *= 0.882
    return q


def tear_strip(p):
    q = p.copy()
    q[:, 0] = (q[:, 0] + 0.014) * 0.368 - 0.014
    q[:, 1] = (q[:, 1] - 0.0058) * 0.52
    return q


def field_tools(asset):
    for part in surfaces(asset, "torch"):
        deform(part, barrel)
    for part in surfaces(asset, "phone"):
        deform(part, telephone)
    for part in surfaces(asset, "snack"):
        deform(part, sealed)
    for part in surfaces(asset, "card"):
        deform(part, card)
    for part in surfaces(asset, "usb"):
        if part["material"] != "Finish_K04":
            continue
        # This primitive contains the grip followed by the insulator.
        # Keep the plug, contacts and the last 81 insulator vertices intact.
        p = part["POSITION"]
        if len(p) != 273 or np.min(p[192:, 0]) < 0.0069:
            raise ValueError("Unexpected field USB topology")
        body = {
            k: part[k][:192] for k in ("POSITION", "NORMAL", "TANGENT") if k in part
        }
        deform(body, housing)


def cap_height(p):
    # Both models turn about the centre of the screw cap.
    q = p.copy()
    q[:, 1] = 1.20 * p[:, 1] + 0.00014
    return q


def field_rain(asset):
    for part in surfaces(asset, "open_snack"):
        deform(part, unwrapped)
    for part in surfaces(asset, "foil_tab"):
        deform(part, tear_strip)
    for part in surfaces(asset, "open_umbrella"):
        if part["material"] == "Finish_N04":
            deform(part, crook)
    for part in surfaces(asset, "bottle_cap"):
        deform(part, cap_height)


def bezel(p):
    # Widen the leading lip without shifting the switch or grip contact.
    q = p.copy()
    scale = 1.0 + 0.095 * ease((-p[:, 2] - 0.080) / 0.026)
    q[:, :2] = (q[:, :2] - [0, 0.040]) * scale[:, None] + [0, 0.040]
    return q


def lift(p):
    # Move the ribs together with the canopy. Keep the lower telescoping
    # sections, stops and the handle in the original grasp.
    q = p.copy()
    q[:, 1] += 0.045 * ease((p[:, 1] - 0.137) / 0.165)
    return q


def clock(face):
    # The fixed dial is decorative. Align hour, minute and sweep hands
    # independently around the spindle without turning the minute indices.
    start = 60 * 56
    count = 38
    assert len(face["POSITION"]) == start + 3 * count
    for i, degrees in enumerate((68.0, -74.0, -22.0)):
        where = slice(start + i * count, start + (i + 1) * count)
        phase = np.radians(degrees)
        c, s = np.cos(phase), np.sin(phase)
        b = np.array([[c, s], [-s, c]])
        origin = np.array([0.0, -0.021])
        v = face["POSITION"][where, :2]
        assert np.linalg.norm(v - origin, axis=1).min() < 0.0004
        v[:] = (v - origin) @ b + origin
        for name in ("NORMAL", "TANGENT"):
            if name in face:
                r = face[name][where, :2]
                r[:] = r @ b


def close_tools(asset):
    for part in surfaces(asset, "torch"):
        deform(part, bezel)
    for part in surfaces(asset, "open_umbrella"):
        deform(part, lift)
    for part in surfaces(asset, "strap_watch"):
        if part["material"] == "V03_Indices":
            clock(part)
