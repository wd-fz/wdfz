import numpy as np

from finish_mesh import bell, deform, ease


def slope(p):
    x, y, z = p.T
    left = ease((x - 24.0) / 45.0)
    right = ease((-x - 32.0) / 40.0)
    scalp = ease((y - 1592.0) / 35.0) * ease((1737 - y) / 24.0)
    shift = (
        14.7 * left * bell(y, 1653, 63)
        - 6.7 * right * bell(y, 1632, 37)
        + 6.0 * right * bell(y, 1701, 36)
    )
    shift *= 0.86 + 0.14 * bell(z, -28.0, 60.0)
    # Crown breaks away into a few locks. Very little of the bulk moves at the front.
    lift = 1.4 * np.sin(0.083 * z + 0.11 * x) * ease((y - 1630.0) / 78.0) * (1 - ease((y - 1720) / 18))
    return np.column_stack([shift * scalp, lift, np.zeros(len(p))])


def lift_hair(actor):
    locks = actor.by_name("CombedLocks")
    deform(locks, lambda p: p + slope(p * 1000) / 1000)
    a = locks["POSITION"].reshape(-1, 13, 3, 3)
    pos = a[:, :, 1, :].astype(float) * 1000
    axis = pos - [0.0, 1614.0, -32.0]
    axis[:, :, 1] *= 0.62
    axis /= np.maximum(0.001, np.linalg.norm(axis, axis=2, keepdims=True))
    t = np.linspace(0.0, 1.0, 13)[None, :]
    i = np.arange(len(pos))[:, None]
    height = pos[:, :, 1]
    offset = (2.3 + np.sin(i * 0.63) * 1.2 + np.sin(i * 2.23) * 1.1) * np.sin(t * np.pi) ** 0.84
    offset += ease((t - 0.18) / 0.78) * (2.0 + 0.92 * np.sin(t * 9.41 + i * 1.04))
    offset *= ease((1739.0 - height) / 21.0)
    delta = offset[:, :, None] * axis
    delta[:, :, 1] += (
        ease((t - 0.28) / 0.68) * (-1.85 + np.cos(i * 0.36) * 2.31) * ease((1735 - height) / 15.0)
    )
    a += delta[:, :, None, :] / 1000.0
