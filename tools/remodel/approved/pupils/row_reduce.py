"""Protect sensitive vertices by simplifying in pose space and rechecking in Blender."""

import ctypes
import subprocess
from pathlib import Path

import meshoptimizer as opt
import numpy as np
from finish_mesh import unit
from meshutil import vertex_normals, weld
from portrait.crew import boundaries

from . import row_collar, row_hair, row_trim
from .row_pose import pieces, settle

LIMITS = {
    "head": 6500,
    "hands": 2290,
    "rear": 112,
    "lobe": 16,
    "crown": 1650,
    "eye": 760,
    "bite": 724,
    "coat": 2624,
    "trousers": 1570,
    "shoe": 850,
    "sock": 178,
    "frayedsleeve": 303,
    "jersey": 624,
}
GIRL = {
    **LIMITS,
    "head": 7850,
    "hands": 2534,
    "crown": 1964,
    "coat": 2720,
    "lapel": 1300,
    "eye": 864,
    "bite": 1250,
    "frayedsleeve": 363,
}
# ClassmatesView uses the .82 anchor relative to each tile. The chair is at .80.
OFFSET = np.array([0.0, 0.0, -20.0])


def furniture(scene):
    props = {}
    for i, p in enumerate(scene.parts[:7]):
        pos = p["POSITION"].astype(float) * 1000.0
        props["prop" + str(i)] = (
            pos + [0.0, 0.0, -560.0 if i < 3 else -20.0],
            p["indices"].astype(int),
        )
    return props


def inspect(out, props, work, complete=False):
    f = work / "row.npz"
    tubes = {k: n for k, (n, _) in row_hair.TUBES.items() if k in out}
    nodes = {k: (s.v + OFFSET, s.t) for k, s in out.items()}
    nodes.update(props)
    np.savez(
        f,
        keys=list(out),
        props=list(props),
        tubes=list(tubes),
        counts=list(tubes.values()),
        complete=complete,
        **{k + "_v": v for k, (v, _) in nodes.items()},
        **{k + "_t": t for k, (_, t) in nodes.items()},
    )
    subprocess.run(
        [
            "blender",
            "--background",
            "--factory-startup",
            "--python-exit-code",
            "1",
            "--python",
            str(Path(__file__).with_name("row_blender.py")),
            "--",
            str(f),
        ],
        check=True,
    )
    with np.load(f.with_suffix(".errors.npz")) as errors:
        return {k: errors[k] for k in errors.files}


def reduce(s, budget, lock):
    if len(s.t) <= budget:
        return np.arange(len(s.v)), s
    # meshoptimizer 0.2.30a0 lacks this ctypes declaration. In particular
    # target_error is a float and every count and stride is a size_t.
    func = opt.simplifier.lib.meshopt_simplifyWithAttributes
    if func.argtypes is None:
        ptr, size = ctypes.c_void_p, ctypes.c_size_t
        func.argtypes = [
            ptr,
            ptr,
            size,
            ptr,
            size,
            size,
            ptr,
            size,
            ptr,
            size,
            ptr,
            size,
            ctypes.c_float,
            ctypes.c_uint,
            ptr,
        ]
        func.restype = size
    idx = np.ascontiguousarray(s.t, np.uint32).reshape(-1)
    dst = np.empty_like(idx)
    v = np.ascontiguousarray(s.v * 0.001, "f")
    attrs = np.ascontiguousarray(np.column_stack([s.normals, s.uv]), "f")
    w = np.array([0.004, 0.004, 0.004, 0.025, 0.025], dtype="f")
    count = opt.simplify_with_attributes(
        dst, idx, v, attrs, w, vertex_lock=lock, target_index_count=3 * budget, target_error=0.12
    )
    ids, t = np.unique(dst[:count], return_inverse=True)
    return ids, s.take(ids, t)


def folded(s):
    v, f, _ = weld(s.v, s.t, 0.001)
    a, b, c = v[f].transpose(1, 0, 2)
    cross = np.cross(b - a, c - a)
    normal = unit(cross)
    smooth = unit(vertex_normals(v, f)[f].mean(1))
    author = unit(s.normals[s.t].mean(1))
    return np.flatnonzero(
        ((smooth * normal).sum(1) < 0.12)
        | ((normal * author).sum(1) < 0.02)
        | (np.linalg.norm(cross, axis=1) < 0.001)
    )


def guard(s, k):
    lock = np.zeros(len(s.v), np.uint8)
    if k in ("head", "jersey", "coat"):
        v, t, back = weld(s.v, s.t, 0.001)
        edges = boundaries(t)
        if k == "coat":
            edges = edges[v[edges, 1] > 970]
        lock[np.isin(back, edges)] = 1
    return lock


def solve(actor, props, work, *, limits=None, fit_tips=None):
    boy = actor.role == "class_boy"
    if limits is None:
        limits = LIMITS if boy else GIRL
    src = pieces(actor)
    out = {k: row_hair.simplify(s, k) for k, s in src.items() if k in row_hair.BANKS}
    locks = {k: guard(s, k) for k, s in src.items() if k in limits}
    if boy:
        del out["cord"]
    ids = {}
    redo = set(locks)
    for step in range(16):
        bad = {}
        for k in sorted(redo):
            ids[k], out[k] = reduce(src[k], limits[k], locks[k])
            invalid = folded(out[k])
            if len(invalid):
                bad[k] = invalid
        for k, faces in inspect(out, props, work).items():
            bad[k] = np.union1d(bad.get(k, []), faces).astype(int)
        if not bad:
            break
        redo = set(bad) & set(locks)
        for k in redo:
            s = src[k]
            local = np.unique(ids[k][out[k].t[bad[k]]])
            before = locks[k].sum()
            _, t, back = weld(s.v, s.t, 0.001)
            locks[k][np.isin(back, back[local])] = 1
            if before == locks[k].sum() or step > 4 or k == "lapel":
                near = t[np.isin(t, back[local]).any(1)].ravel()
                locks[k][np.isin(back, near)] = 1
    else:
        raise ValueError(f"Unresolved R05 surfaces: {bad.keys()}")
    settle(out["hands"])
    if boy:
        row_collar.tailor(actor, src, out)
        out["fringe"] = row_hair.groom(src["fringe"], out["head"], out["crown"])
    else:
        out["flyaways"] = row_hair.simplify(src["flyaways"], "flyaways")
    if fit_tips is not None and not boy:
        fit_tips(out["flyaways"])
    out["tape"] = row_trim.tape(src["tape"], out["coat"])
    for side in (1, -1):
        out[f"lining{side}"] = row_trim.lining(out["coat"], out["hands"], side, boy)
    for k, p in out.items():
        if k in row_hair.TUBES:
            cosine = row_hair.radial_cos(p.v, p.t, row_hair.TUBES[k][1])
            if cosine.min() < 0.15:
                raise ValueError(f"Folded tube: {k}")
        elif len(folded(p)):
            raise ValueError(f"Folded surface: {k}")
    errors = inspect(out, props, work, True)
    if errors:
        raise ValueError(f"R05 final contact: {errors}")
    return out
