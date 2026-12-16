"""Narrow the rigid lower neck into the concealed opening under the collar."""

from pupils.shape import ease


def neck(v):
    q = v.copy()
    x, y, z = v.T
    lower = ease((-y - 66.0) / 68.0) * ease((z + 70.0) / 30.0)
    q[:, 0] *= 1.0 - 0.47 * lower
    q[:, 2] += lower * (16.0 + 0.64 * (z - 31.0) - z)
    q[:, 1] += lower * (-149.0 - y) * 0.84
    q[:, 2] += (
        ease((-q[:, 1] - 82.0) / 60.0)
        * ease((q[:, 2] + 70.0) / 36.0)
        * ease((45.0 - q[:, 2]) / 59.0)
        * 33.0
    )
    q[:, 0] *= 1.0 - 0.063 * lower
    return q


def pivot(a, first=8, location=(0.0, -38.0, 10.0)):
    import numpy as np

    # Move the unused head bind and rigid portrait origin together.
    # The same neck turn now pivots just below the base of the skull.
    nodes = a.doc["nodes"]
    offset = np.array(location) * 0.001
    assert nodes[5]["name"] == "Head" and nodes[25]["name"] == "Visage"
    for j in [5, 25]:
        nodes[j]["translation"] = (np.array(nodes[j]["translation"]) + offset).tolist()
    origin = nodes[0]["extras"]
    for key in ["eye_midpoint", "lip_midpoint"]:
        origin[key] = (np.array(origin[key]) - offset).tolist()
    for p in a.parts[first:]:
        p["POSITION"] = (p["POSITION"] - offset).astype("f")
    skin = a.doc["skins"][0]
    index = skin["inverseBindMatrices"]
    stream = a.g.accessor(index).copy()
    stream[skin["joints"].index(5), 12:15] = -np.array(nodes[25]["translation"])
    a.stream(index, stream)
