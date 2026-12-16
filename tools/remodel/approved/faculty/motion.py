"""Blender BVH checks on actual exported positions, weights and joint poses."""

import sys
from pathlib import Path

import numpy as np


def support(hand, digits, book, faces):
    # Intersect vertical rays with the actual underside of each cover, not
    # its bounding box. Separate the three supporting pads on each hand.
    a, b, c = book[faces].transpose(1, 0, 2)
    u, v = b - a, c - a
    n = np.cross(u, v)
    side = n[:, 1] < -0.8 * np.linalg.norm(n, axis=1)
    x = (a[:, 0] + b[:, 0] + c[:, 0]) / 3
    gaps = []
    for k in (0, 1, 2, 5, 6, 7):
        subset = side & ((x < -171.0) if k >= 5 else (x > 97.0))
        p = hand[digits == k]
        start = a[subset, None]
        du, dv = u[subset, None], v[subset, None]
        delta = p - start
        den = du[:, :, 0] * dv[:, :, 2] - du[:, :, 2] * dv[:, :, 0]
        i = (delta[:, :, 0] * dv[:, :, 2] - delta[:, :, 2] * dv[:, :, 0]) / den
        j = (delta[:, :, 2] * du[:, :, 0] - delta[:, :, 0] * du[:, :, 2]) / den
        valid = (i >= -1e-5) & (j >= -1e-5) & (i + j <= 1.00001)
        gap = (du[:, :, 1] * i + dv[:, :, 1] * j - delta[:, :, 1])[valid]
        if not gap.size:
            raise ValueError(f"reader detached from finger {k}")
        gaps.append(gap.min())
    return gaps


def pose(d, M, read):
    from pupils.shape import bvh, self_hits

    def posed(k):
        j, w = d[k + "_j"], d[k + "_w"].astype(float)
        w /= w.sum(axis=1, keepdims=True)
        mat = np.einsum("vk,vkij->vij", w, M[j])
        x = np.c_[d[k], np.full(len(j), 1.0e3)]
        return np.einsum("vij,vj->vi", mat[:, :3], x)

    parts = ["v", "cap", "hair", "frame", "glass", "eyes", "hands", "coat", "pants"]
    if read:
        parts.append("book")
    xyz = {k: posed(k) for k in parts}
    tree = {k: bvh(v, d[k + "_t"]) for k, v in xyz.items()}
    v, coat = xyz["v"], xyz["coat"]
    # Reassemble the 40 shared vertices for the test. A BVH query of
    # independent surfaces would count the intentional stitched edge.
    index = np.arange(len(coat)) + len(v)
    ct, ring = d["ct"], d["ring"]
    if np.linalg.norm(coat[ct] - v[ring], axis=1).max() > 0.001:
        raise ValueError("moving neckline split")
    index[ct] = ring
    jacket = np.vstack((v, coat))
    f = np.vstack((d["v_t"], index[d["coat_t"]]))
    if len(self_hits(jacket, f)):
        raise ValueError("head, neck or coat intersect")
    for k in ("hands", "pants", "book"):
        if k in xyz and len(self_hits(xyz[k], d[k + "_t"])):
            raise ValueError(f"self-intersection in {k}")
    for k, others in [
        ("frame", ("v", "cap", "hair", "eyes")),
        ("glass", ("v", "cap", "hair", "eyes")),
        ("eyes", ("v",)),
        ("hands", ("coat", "pants", "v")),
        ("coat", ("pants",)),
        ("book", ("hands", "coat", "v", "frame")),
    ]:
        if k not in xyz:
            continue
        for other in others:
            hits = tree[k].overlap(tree[other])
            if hits:
                raise ValueError(f"contact {k} and {other} ({len(hits)})")
    # Two narrow rings form a buried hairline. Only root segments of
    # the 701 combed strips may meet the skin or hair cap.
    if any(not d["edge"][i] for i, _ in tree["cap"].overlap(tree["v"])):
        raise ValueError("scalp inside head")
    roots = set()
    for k, limit in [("v", 4), ("cap", 4)]:
        for i, _ in tree["hair"].overlap(tree[k]):
            if i % 28 >= limit:
                raise ValueError(f"hair tip cuts into {k}")
            roots.add(i // 28)
    if len(roots) != 701:
        raise ValueError(f"attached strands {len(roots)}/701")
    if read:
        return support(xyz["hands"], d["digits"], xyz["book"], d["book_t"])


def main():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    with np.load(sys.argv[-1]) as data:
        d = dict(data)
    samples = []
    for i, (M, read) in enumerate(zip(d["poses"], d["read"], strict=True)):
        try:
            gaps = pose(d, M, read)
        except ValueError as error:
            raise ValueError(f"teacher pose {i}") from error
        if read:
            samples.append(gaps)
    a = np.asarray(samples)
    if not np.isfinite(a).all() or a.min() <= 0 or a.max() > 0.3:
        raise ValueError("teacher grip clearance")
    print(
        f"R06 {len(d['poses'])} poses, {len(samples)} reader samples, six support gaps {a.min():.3f}..{a.max():.3f} mm"
    )


if __name__ == "__main__":
    main()
