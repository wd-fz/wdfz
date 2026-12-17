"""Validate imported geometry, skew and animations in Blender."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
from clearance import Rig
from meshutil import weld


def read(d):
    parts = []
    for h in sorted(d.glob("*.json"), key=lambda h: int(h.stem)):
        assert len(parts) == int(h.stem)
        for name in json.loads(h.read_text()):
            i = len(parts)

            def take(field, kind="f", k=3):
                return np.fromfile(d / f"{i}-{field}.bin", dtype=kind).reshape(-1, k)

            p = {"material": name, "POSITION": take(0), "indices": take(12, "i")[:, ::-1]}
            if (d / f"{i}-10.bin").exists():
                p.update(JOINTS_0=take(10, "i", 4), WEIGHTS_0=take(11, "f", 4))
            parts.append(p)
    cols = np.fromfile(d / "motion.bin", dtype="f").reshape(-1, 4, 3)
    seq = np.broadcast_to(np.eye(4), (len(cols), 4, 4)).copy()
    seq[:, :3] = cols.transpose(0, 2, 1)
    return parts, seq


def frames(d, steps, parts, seq):
    if d.name == "hand":
        for k in seq.reshape(steps * 5, 21, 4, 4):
            yield [Rig.skin(p, k) for p in parts]
    else:
        for row in seq.reshape(3, 2 * steps + 3, 4, 4):
            for k in row[3:].reshape(-1, 2, 4, 4):

                def points(i, p):
                    if "JOINTS_0" in p:
                        return Rig.skin(p, row[2] @ k)
                    if i in [5, 6]:
                        m = row[i - 5]
                        return p["POSITION"] @ m[:3, :3].T + m[:3, 3]
                    return p["POSITION"].astype(float)

                yield [points(i, p) for i, p in enumerate(parts)]


def check(d, steps):
    from glbio import Glb
    from pupils.shape import bvh

    parts, seq = read(d)
    before = Glb(d.with_suffix(".glb")).primitives()
    charts = []
    for i, (p, expected) in enumerate(zip(parts, before, strict=True)):
        if p["material"] != expected["material"] or len(p["indices"]) != len(expected["indices"]):
            raise ValueError(f"stale imported surface {d.name} {i}")
        q, f, b = weld(p["POSITION"].astype(float) * 1000, p["indices"], 0.0001)
        idx = np.zeros(len(q), int)
        idx[b] = np.arange(len(b))
        charts.append((idx, f))
    for k, pose in enumerate(frames(d, steps, parts, seq)):
        blocks = []
        for i, (v, (idx, f)) in enumerate(zip(pose, charts, strict=True)):
            q = v[idx] * 1e3
            if not np.isfinite(q).all():
                raise ValueError(f"{d.name} {i}: bad position")
            tree = bvh(q, f)
            if d.name == "hand" or not k or i in [0, 1, 7]:
                if any(a < b and not set(f[a]).intersection(f[b]) for a, b in tree.overlap(tree)):
                    raise ValueError(f"{d.name} pose {k} self-intersection on surface {i}")
            for j, other in enumerate(blocks):
                # Static pairs move together with the head. Retest the jaw,
                # skin and collar separately, as well as every finger pose.
                if d.name != "hand" and k and i not in [7, len(parts) - 1] and j not in [0, 1]:
                    continue
                if tree.overlap(other):
                    raise ValueError(f"{d.name} pose {k}, intersection of surfaces {i} and {j}")
            blocks.append(tree)
    print(f"{d.name} imported: {k + 1} poses, {len(charts)} surfaces clear", flush=True)


if __name__ == "__main__":
    work = Path(sys.argv[-2])
    for name in ("hand", "mouthless", "wide", "offset"):
        check(work / name, int(sys.argv[-1]))
