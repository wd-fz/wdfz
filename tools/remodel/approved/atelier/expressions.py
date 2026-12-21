"""Sculpt the local face, keeping the same deformation on hair, teeth and flakes."""

from finish_mesh import bell, deform, ease


def face(points, role):
    v = points * 1000.0
    x, y, z = v.copy().T
    r = abs(x)
    front = ease((-z - 30.0) / 50.0)
    if role == "patroller":
        # Cross the cheek with the top bandage. The far end rides higher.
        v[:, 1] -= front * (7.2 + 0.139 * x) * bell(y, 21.0, 43.0)
        v[:, 1] -= front * 4.2 * bell(r, 12.0, 12.0) * bell(y, 104.0, 12.0)
        v[:, 2] += front * 3.4 * bell(r, 31.0, 15.0) * bell(y, 85.0, 12.0)
        v[:, 0] += x * 0.050 * bell(y, 53.0, 26.0)
    elif role == "roam":
        # The grin turns up to one side, following the cheek fracture.
        smile = bell(y, 8.0, 38.0) * front
        v[:, 1] += smile * (x * 0.145 - 2.7)
        v[:, 0] += smile * (x * 0.11 + 2.3)
        v[:, 2] += 3.75 * bell(r, 33.0, 15.0) * bell(y, 84.0, 12.0) * front
        v[:, 1] -= 7.3 * ease((y - 151.0) / 68.0)
    elif role == "corridor":
        v[:, 0] += x * (0.046 * bell(y, 63.0, 42.0) - 0.05 * bell(y, -9.0, 23.0))
        v[:, 2] -= 4.7 * bell(r, 7.0, 31.0) * bell(y, 9.0, 55.0) * front
        v[:, 1] += 5.0 * ease((y - 103.0) / 71.0)
    elif role == "teacher":
        v[:, 1] -= front * (x * 0.058 + 4.2) * bell(y, 73.0, 25.0)
        v[:, 2] += 2.85 * bell(y, 108.0, 15.0) * bell(r, 33.0, 17.0) * front
        v[:, 1] += front * bell(y, 32.0, 23.0) * (0.096 * x - 1.9)
        v[:, 0] += x * 0.065 * bell(y, 53.0, 52.0)
        v[:, 1] -= 5.3 * ease((y - 200.0) / 49.0)
    elif role in ("person", "sit"):
        v[:, 1] -= (2.6 + 0.10 * x) * bell(y, 5.0, 29.0) * front
        v[:, 0] += x * front * (0.084 * bell(y, 5.0, 23.0) + 0.032 * bell(y, 76.0, 31.0))
        v[:, 2] += front * 3.5 * bell(y, 74.0, 16.0) * bell(r, 33.0, 15.0)
        v[:, 1] -= 6.5 * bell(y, 127.0, 34.0) * ease((-z - 73.0) / 46.0)
    elif role == "perimeter":
        # Tuck the tip up under the lower lip while broadening the jaw.
        v[:, 1] += 6.6 * bell(y, 3.0, 36.0) * front
        v[:, 0] += 0.064 * x * bell(y, 39.0, 44.0) - 0.033 * x * bell(y, 126.0, 27.0)
        v[:, 1] -= 9.6 * ease((y - 151.0) / 88.0)
        v[:, 2] += 4.3 * bell(y, 111.0, 21.0) * bell(r, 32.0, 19.0) * front
    # Feather to a fixed neck below the line of the chin.
    # Damp the displacement where a wispy strand or a lifted chip is
    # separated from the skin by less than a millimetre. Use the same
    # factor on both X05 rigs so they do not change face when seated.
    gain = {
        "patroller": 1.0,
        "roam": 0.64,
        "teacher": 0.42,
        "corridor": 0.62,
        "person": 0.27,
        "sit": 0.27,
        "perimeter": 0.28,
    }[role]
    return points + (v * 0.001 - points) * (gain * ease((y + 54.0) / 49.0))[:, None]


def sculpt(a):
    start = len(a.doc["meshes"][0]["primitives"])
    for p in a.parts[start:]:
        if a.role in ("person", "sit") and p["material"].endswith("hairs"):
            continue
        deform(p, lambda v: face(v, a.role))
