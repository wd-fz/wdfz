"""Share the load on the web between the thumb and index knuckle."""

import numpy as np
from meshutil import weld
from pupils.shape import avg, bell, ease


def spreadskin(p, gain=0.44, iterations=12):
    v = p["POSITION"].astype(float) * 1e3
    q, f, b = weld(v, p["indices"], 0.00019)
    idx = np.zeros(len(q), int)
    idx[b] = np.arange(len(v))
    adj = avg(f, len(q))
    w = np.zeros((len(q), 21))
    np.add.at(w, (np.arange(len(q))[:, None], p["JOINTS_0"][idx]), p["WEIGHTS_0"][idx])
    x, y, z = q.T
    sel = (
        ease((x - 18.0) / 9.0)
        * ease((49.0 - x) / 8.0)
        * ease((40.0 - y) / 11.0)
        * ease((y + 8.0) / 13.0)
        * ease((z + 88.0) / 17.0)
        * ease((-z - 31.0) / 21.0)
    )
    for _ in range(iterations):
        w += 0.76 * sel[:, None] * (adj @ w - w)
    bind = bell(x, 35.0, 9.0) * bell(z, -63.0, 15.0) * bell(y, 20.0, 18.0) * sel * gain
    w[:, 2] += bind * w[:, 3]
    w[:, 3] *= 1.0 - bind
    k = np.argsort(-w, axis=1, kind="stable")[:, :4]
    weights = np.take_along_axis(w, k, 1)
    weights /= weights.sum(1, keepdims=True)
    p["JOINTS_0"] = k[b].astype(np.uint8)
    p["WEIGHTS_0"] = weights[b].astype("f")
