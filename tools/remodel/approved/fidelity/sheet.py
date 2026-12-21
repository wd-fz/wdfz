"""Build small indexed, UV-mapped pieces in an existing GLB material slot.

All construction coordinates are millimetres. The inherited budget belongs to
this one primitive, so a cheaper part can never pay for a more expensive one.
"""

import numpy as np
from finish_mesh import unit


class Sheet:
    def __init__(self, part, keep=None, scale=260):
        self.part = part
        self.scale = scale
        self.blocks = []
        self.vertices = self.faces = 0
        if keep is not None:
            mask = keep[part["indices"]]
            inside = mask.all(1)
            if not np.array_equal(inside, mask.any(1)):
                raise ValueError("Retained only part of a connected element")
            ids = (keep.cumsum() - 1)[part["indices"][inside]]
            self.add(
                {
                    k: v[keep]
                    for k, v in part.items()
                    if k not in ("material", "indices")
                },
                ids,
            )

    def add(self, block, indices):
        self.blocks.append(dict(block, indices=indices.astype(int) + self.vertices))
        self.vertices += len(block["POSITION"])
        self.faces += len(indices)

    def grid(self, points, shade, toward=None, uv=None, loop=False, reverse=False):
        """Smooth a rectangular patch. Close the row seam for turned parts."""
        p = np.array(points, float)
        nr, nc, _ = p.shape
        grid = np.arange(nr * nc).reshape(nr, nc)
        a, b, c, d = (grid[:-1, :-1], grid[1:, :-1], grid[1:, 1:], grid[:-1, 1:])
        ids = (
            np.array([[a, b, c], [a, c, d]])
            .reshape(2, 3, -1)
            .transpose(2, 0, 1)
            .reshape(-1, 3)
        )
        pos = p.reshape(-1, 3)
        pts = pos[ids]
        fn = np.cross(pts[:, 1] - pts[:, 0], pts[:, 2] - pts[:, 0])
        if (np.linalg.norm(fn, axis=1) < 1.0e-6).any():
            raise ValueError(
                ("collapsed patch", pts[np.linalg.norm(fn, axis=1).argmin()])
            )
        if toward is not None:
            reverse = fn.sum(0) @ toward < 0
        if reverse:
            ids = ids[:, ::-1]
            fn = -fn
        if uv is None:
            s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=2).mean(1))]
            t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=1), axis=2).mean(0))]
            uv = np.stack(np.meshgrid(s, t, indexing="ij"), -1) / self.scale
        uv = np.array(uv).reshape(-1, 2)
        # Edge directions in texture space give a stable TBN even on narrow lips.
        e, f = (pos[ids[:, i]] - pos[ids[:, 0]] for i in (1, 2))
        u, v = (uv[ids[:, i]] - uv[ids[:, 0]] for i in (1, 2))
        raw = e * v[:, 1:] - f * u[:, 1:]
        det = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
        if (np.abs(det) < 1.0e-15).any():
            raise ValueError("folded UV")

        def smooth(attr):
            out = np.zeros_like(pos)
            for order in ids.T:
                np.add.at(out, order, unit(attr))
            if loop:
                assert np.allclose(p[0], p[-1], atol=1.0e-6)
                out[:nc] += out[-nc:]
                out[-nc:] = out[:nc]
            return unit(out)

        n = smooth(fn)
        tangent = smooth(raw * np.sign(det)[:, None])
        tangent = unit(tangent - np.sum(n * tangent, axis=1, keepdims=True) * n)
        tint = np.broadcast_to(shade, (nr, nc, 3)).reshape(-1, 3)
        if np.sign(det).min() != np.sign(det).max():
            raise ValueError("mixed UV orientations")
        self.add(
            {
                "POSITION": pos * 0.001,
                "NORMAL": n,
                "TANGENT": np.c_[tangent, np.full(len(n), np.sign(det[0]))],
                "TEXCOORD_0": uv,
                "COLOR_0": np.c_[tint, np.ones(len(n))],
            },
            ids,
        )

    def apply(self):
        p = self.part
        if self.vertices > len(p["POSITION"]) or self.faces > len(p["indices"]):
            raise ValueError(
                (
                    p["material"],
                    self.vertices,
                    len(p["POSITION"]),
                    self.faces,
                    len(p["indices"]),
                )
            )
        for k in p:
            if k != "material":
                p[k] = np.concatenate([b[k] for b in self.blocks]).astype(p[k].dtype)
        for k in ("NORMAL", "TANGENT"):
            if np.min(np.linalg.norm(p[k][:, :3], axis=1)) < 0.98:
                raise ValueError((p["material"], k, "zero axis"))


class Envelope:
    """Sample the outermost point of the actual triangulated metal stamping."""

    def __init__(self, p, axis, sign=1):
        self.sign = sign
        dim = [i for i in range(3) if i != axis] + [axis]
        v = p["POSITION"].astype(float)[p["indices"]] * 1000
        a, b, c = v[:, :, dim].transpose(1, 0, 2)
        e, f = b - a, c - a
        det = e[:, 0] * f[:, 1] - e[:, 1] * f[:, 0]
        ok = np.abs(det) > 1.0e-6
        a, e, f = a[ok], e[ok], f[ok]
        self.origin = a
        self.plane = np.stack((e, f), axis=1)
        self.inv = np.linalg.inv(self.plane[:, :, :2])

    def __call__(self, points):
        pts = np.asarray(points)
        flat = pts.reshape(-1, 2)
        depths = []
        for i in range(0, len(flat), 48):
            dx = flat[i : i + 48, None] - self.origin[None, :, :2]
            coeff = np.einsum("nki,kij->nkj", dx, self.inv)
            hit = (coeff.min(2) > -1.0e-6) & (coeff.sum(2) < 1.000001)
            w = self.origin[None, :, 2] + np.einsum(
                "nki,ki->nk", coeff, self.plane[:, :, 2]
            )
            h = np.where(hit, w * self.sign, -np.inf).max(1)
            if not np.all(np.isfinite(h)):
                raise ValueError(("off sheet", flat[i + np.argmin(h)]))
            depths.extend(h * self.sign)
        return np.reshape(depths, pts.shape[:-1])
