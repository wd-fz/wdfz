"""Blender. Test head turns and independent drape against both pupil poses."""

import sys
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pupils.shape import bvh, ease
from wraith.motion import check_mesh, matrices


def looks(seated, full):
    yield (0.0, 0.0, 0.0)
    if not full:
        return
    # The head moves independently of the body in both classrooms.
    for yaw in np.linspace(-1.38, 1.38, 17):
        for pitch in [-0.13, 0.055]:
            for cant in [-0.19, 0.0, 0.19]:
                yield pitch, yaw, cant
    if seated:
        for t in np.linspace(0.0, 1.0, 16):
            yield -0.28 * t, 0.0, 0.0
        for yaw in np.linspace(-0.95, 0.95, 11):
            for pitch in [-0.17, 0.0, 0.17]:
                yield pitch, yaw, 0.16
        return
    # In the stage shots the skull faces +Z, so the inner face turns
    # by a further half turn. The assembly and ritual use different arcs.
    for pitch in np.linspace(0.0, 0.55, 15):
        yield pitch, 0.0, 0.0
    for yaw in np.linspace(-np.pi, np.pi, 49):
        yield 0.0, yaw, 0.0
        yield 0.1, yaw, -0.15
        yield 0.1, yaw, 0.15


def drill(phase):
    seconds = 3.4 * phase
    hold = ease((seconds - 1.48) / 0.36) * (1.0 - ease((seconds - 2.61) / 0.49))
    if hold == 0.0:
        yield (0.0, 0.0, 0.0)
    else:
        for yaw in np.linspace(-1.42, 1.42, 11):
            yield (-0.13 * hold, yaw * hold, 0.13 * hold)


def hair_turn(pitch, yaw, cant):
    arc = 0.25 * np.sin(yaw) ** 2 + 0.28 * abs(cant) + 0.76 * pitch
    return Rotation.from_euler(
        "ZX", [-cant - 0.27 * np.sin(yaw) ** 3, -arc - 0.075 * ease((pitch - 0.16) / 0.38)]
    ).as_matrix()


def clear(d, fixed, body, origin, neck, angles, label):
    # Invert the head transform and test in skull coordinates. This
    # keeps the BVH for the stationary face, teeth and locks reusable.
    reach = max(
        np.linalg.norm(d["head"], axis=1).max(),
        np.linalg.norm(d["tail"], axis=1).max() + np.linalg.norm(d["elastic"]),
    )
    tris = d["body_t"]
    near = tris[body[tris, 1].max(1) > origin[1] - reach - 1.0]
    sel, rows = np.unique(near, return_inverse=True)
    cloth = body[sel] - origin
    turns = 0
    for pitch, yaw, cant in angles:
        up = hair_turn(pitch, yaw, cant)
        tail = bvh(d["tail"] @ up.T + d["elastic"], d["tail_t"])
        r = neck @ Rotation.from_euler("YXZ", [yaw, pitch, cant]).as_matrix()
        shirt = bvh(cloth @ r, rows.reshape(-1, 3))
        for key, a, b in [
            ("head and hair", fixed, tail),
            ("head and collar", fixed, shirt),
            ("hair and uniform", tail, shirt),
        ]:
            hits = a.overlap(b)
            if hits:
                raise ValueError(f"{label} {key} {len(hits)} intersections at {pitch} {yaw} {cant}")
        turns += 1
    return turns


def desks(d):
    from glbio import Glb
    from pupils.row_desks import ASSETS, clutter

    anchor = d["anchor"]
    pupil = [
        bvh(d["body"], d["body_t"]),
        bvh(d["head"] + anchor, d["head_t"]),
        bvh(d["tail"] + anchor + d["elastic"], d["tail_t"]),
    ]

    def check(v, t, label):
        prop = bvh(v, t)
        for mesh in pupil:
            hits = prop.overlap(mesh)
            if hits:
                pt = v[t[hits[0][0]]].mean(0)
                raise ValueError(f"{label} {len(hits)} pupil contacts near {pt}")

    # Desk, BlueChair and LanguageChair. Desk and chair centres are
    # offset from the seated pupil, as in the classroom layout.
    school = Glb(ASSETS / "campus/architecture/furnishings.glb")
    for i, part in enumerate(school.primitives()[:7]):
        v = part["POSITION"].astype(float) * 1e3
        v[:, 2] -= 560.0 if i < 3 else 20.0
        check(v, part["indices"], f"furniture {i}")
    triangles = 0
    for quality in ("campus_q0", "campus_q1", "campus", "campus_q3", "campus_q4"):
        for floor in range(1, 6):
            pieces = 0
            for tri in clutter(ASSETS / quality, f"teach{floor}"):
                v = tri.reshape(-1, 3) * 1e3
                check(v, np.arange(len(v)).reshape(-1, 3), f"{quality} floor {floor}")
                pieces += len(tri)
            if not pieces and (quality != "campus_q0" or floor == 1):
                raise ValueError(f"missing desk clutter in {quality} floor {floor}")
            triangles += pieces
    print(f"desk, chair variants and {triangles} clutter triangles clear", flush=True)


def test(d):
    check_mesh(d["head"], d["head_t"], "face")
    check_mesh(d["tail"], d["tail_t"], "tail")
    fixed = bvh(d["head"], d["head_t"])
    v = d["body"]
    check_mesh(v, d["body_t"], "rest")
    turns = clear(d, fixed, v, d["anchor"], np.eye(3), looks(bool(d["seated"]), True), "rest")
    if d["seated"]:
        desks(d)
        print(f"seated pupil: {turns} head placements clear", flush=True)
        return
    bind = np.c_[v, np.full(len(v), 1000.0)]
    poses = 0
    for name in ("idle", "walk", "drill", "blends"):
        if name not in d:
            continue
        for i, m in enumerate(d[name]):
            q = matrices(m, bind, d["j"], d["w"])
            check_mesh(q, d["body_t"], f"{name} {i}")
            angles = looks(False, i == 0 and name == "idle")
            if name == "drill":
                angles = drill(i / (len(d[name]) - 1))
            turns += clear(d, fixed, q, m[-1, :3, 3] * 1000.0, m[-1, :3, :3], angles, f"{name} {i}")
            poses += 1
        print(f"{name}: {poses} body, {turns} head placements clear so far", flush=True)


if __name__ == "__main__":
    with np.load(sys.argv[-1]) as data:
        test(dict(data))
