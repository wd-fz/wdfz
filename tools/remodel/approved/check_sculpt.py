"""Verify the offline portrait pass against the *unaltered* v0.8.3 tree."""

import argparse
import tempfile
from pathlib import Path

import numpy as np
from check_rotations import ROOTS, compare
from clearance import Rig
from finish_mesh import Finish, unit
from meshutil import adjacency, weld
from portrait import camera, collar
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from sculpt_cast import CAST, ROLES, checked, prepare_raster
from trimesh.triangles import closest_point


def check_binding(source, result, work):
    # Recompute the strap and two collar leaves, then independently
    # derive the motion and clothing from the signed original.
    from portrait import check_posture

    ref = checked(source, ROLES["lin"][1])
    camera.fastening(ref)
    old = ref.by_name("Skin")
    v, t, back = weld(old["POSITION"], old["indices"], tol=1e-6)
    _, group = connected_components(adjacency(t, len(v)))
    leaves = (np.bincount(group)[group[back]] == 100) & (old["POSITION"][:, 1] > 1.38)
    if leaves.sum() != 207:
        raise ValueError("Unexpected R01 collar layout")
    expected = Finish(result)
    w = expected.by_name("Skin")["WEIGHTS_0"]
    w[:] = old["WEIGHTS_0"]
    collar.attach_polo(expected)
    old["WEIGHTS_0"][leaves] = w[leaves]
    for weights in (w[leaves], ref.by_name("R01Strap")["WEIGHTS_0"]):
        if np.min(weights) < 0.0 or not np.allclose(weights.sum(axis=1), 1.0, atol=1e-6, rtol=0):
            raise ValueError("Invalid influence on strap or collar")
    model = Finish(source)
    collar.raise_collar(model)
    camera.fastening(model)
    camera.leather(model)
    model.by_name("Skin")["WEIGHTS_0"][leaves] = w[leaves]
    check_posture.replay(ref, model, Finish(result), "lin")
    camera.seam(model)
    strap = model.by_name("R01Strap")
    actual = expected.by_name("R01Strap")
    for key in ("POSITION", "NORMAL", "WEIGHTS_0"):
        if not np.array_equal(strap[key], actual[key]):
            raise ValueError(f"R01 strap replay failed on {key}")
    if not np.isfinite(strap["WEIGHTS_0"]).all() or np.min(strap["WEIGHTS_0"]) < 0:
        raise ValueError("R01 invalid strap weights")
    ref.by_name("R01Strap")["WEIGHTS_0"][:] = strap["WEIGHTS_0"]
    template = work / "lin.glb"
    ref.save(template)
    if result.stat().st_size > source.stat().st_size:
        raise ValueError("R01 file budget exceeded")
    surfaces, triangles, _, size = compare(template, result)
    return surfaces, triangles, source.stat().st_size, size


def anchors(strap, cam, pose):
    # Test at the two lugs, in the camera's local frame. The first eight
    # vertices describe the rectangular body. Ignore the lens and buttons.
    box = cam["POSITION"][:8]
    matrix = np.sum(pose[cam["JOINTS_0"][0]] * cam["WEIGHTS_0"][0][:, None, None], axis=0)
    local = Rig.skin(strap, np.linalg.inv(matrix) @ pose).reshape(2, 2, 60, 3)
    u = np.linspace(0.02, 0.98, 13)[None, :, None, None]
    p = (1 - u) * local[:, 0, None, :2] + u * local[:, 1, None, :2]
    delta = np.maximum(box.min(0) - p, p - box.max(0))
    return np.linalg.norm(np.maximum(0, delta), axis=-1).min((1, 2)) * 1000


def clearance(strip, cloth):
    # Four samples per quad along the exposed strip, excluding the return
    # tucked beneath the lapel. Keep the nearest triangle's normal at seams.
    points = strip.reshape(2, 2, 60, 3)[:, :, :51]
    points = np.concatenate([points, points.mean(axis=1, keepdims=True)], axis=1)
    samples = np.concatenate([points, (points[:, :, :-1] + points[:, :, 1:]) / 2], axis=2).reshape(
        -1, 3
    )
    norm = unit(np.cross(cloth[:, 1] - cloth[:, 0], cloth[:, 2] - cloth[:, 0]))
    _, index = cKDTree(cloth.mean(axis=1)).query(samples, k=12)
    near = closest_point(cloth[index.ravel()], np.repeat(samples, 12, axis=0)).reshape(-1, 12, 3)
    delta = samples[:, None] - near
    closest = (np.arange(len(samples)), np.linalg.norm(delta, axis=2).argmin(axis=1))
    return np.min((delta[closest] * norm[index[closest]]).sum(axis=1)) * 1000


def check_strap(actor, frames):
    rig = Rig(actor.g)
    camera_mesh = actor.by_name("R01Camera")
    strap = actor.by_name("R01Strap")
    shirt = actor.by_name("R01_casualsuit")
    v = shirt["POSITION"]
    select = (v[:, 1] > 1.09) & (v[:, 1] < 1.48) & (v[:, 2] < -0.012) & (abs(v[:, 0]) < 0.164)
    faces = shirt["indices"]
    faces = (np.cumsum(select) - 1)[faces[select[faces].all(1)]]
    body = {k: shirt[k][select] for k in ("POSITION", "JOINTS_0", "WEIGHTS_0")}
    t = strap["indices"]
    e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])

    def lengths(p):
        return np.linalg.norm(p[e[:, 0]] - p[e[:, 1]], axis=1)

    base = lengths(strap["POSITION"])
    samples = []
    for clip in actor.doc["animations"]:
        for progress in np.linspace(0, 1, frames):
            pose = rig.pose(clip, progress)
            strip = Rig.skin(strap, pose)
            gap = anchors(strap, camera_mesh, pose).max()
            above = clearance(strip, Rig.skin(body, pose)[faces])
            strain = lengths(strip) / base
            samples.append((gap, above, strain.min(), strain.max()))
    gap, above, low, high = np.array(samples).T
    print(
        f"R01: {len(samples)} poses, anchor gap {gap.max():.3f} mm, clearance {above.min():.3f} mm, "
        f"edge ratio {low.min():.3f}..{high.max():.3f}"
    )
    if (
        not np.isfinite(samples).all()
        or gap.max() > 0.01
        or above.min() <= 0.0
        or low.min() < 0.5
        or high.max() > 1.35
    ):
        raise ValueError("R01: detached, embedded or severely stretched strap")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("result", type=Path)
    p.add_argument("--frames", type=int, default=13)
    args = p.parse_args()
    paths = sorted(f for folder in ROOTS for f in (args.source / "assets" / folder).rglob("*.glb"))
    if len(paths) != 86 or args.source.resolve() == args.result.resolve() or args.frames < 3:
        p.error("need separate v0.8.3 and result trees, and at least 3 poses per clip")
    checks = []
    with tempfile.TemporaryDirectory() as folder:
        prepare_raster(Path(folder))
        for source in paths:
            name = source.relative_to(args.source)
            result = args.result / name
            if name == CAST / "lin.glb":
                checks.append(check_binding(source, result, Path(folder)))
                check_strap(Finish(result), args.frames)
            elif name == CAST / "shen.glb":
                from portrait import check_shen

                original = checked(source, ROLES["shen"][1])
                checks.append(check_shen.binding(original, source, result, Path(folder)))
                check_shen.test(Finish(result), args.frames)
            elif name == CAST / "qiao.glb":
                from portrait import check_qiao

                original = checked(source, ROLES["qiao"][1])
                checks.append(check_qiao.binding(original, source, result, Path(folder)))
                check_qiao.test(Finish(result), args.frames)
            elif name == CAST / "xu.glb":
                from portrait import check_xu

                original = checked(source, ROLES["xu"][1])
                checks.append(check_xu.binding(original, source, result, Path(folder)))
                check_xu.test(Finish(result), args.frames)
                furniture = args.result / "assets/campus/architecture/furnishings.glb"
                check_xu.classroom(Finish(result), furniture, args.frames)
            elif name == CAST / "teacher.glb":
                from faculty import verify

                checks.append(verify.replay(source, result, Path(folder), args.frames))
            elif name == CAST / "classmates.glb":
                import sculpt_seated

                checks.append(sculpt_seated.verify(source, result, Path(folder)))
            elif name in {CAST / "class_boy.glb", CAST / "class_girl.glb"}:
                from pupils import verify

                checks.append(verify.replay(source, result, Path(folder)))
                furniture = args.result / "assets/campus/architecture/furnishings.glb"
                verify.test(Finish(result), args.frames, furniture)
            else:
                checks.append(compare(source, result))
    surfaces, tris, before, after = np.sum(checks, axis=0)
    print(f"{len(checks)} GLBs, {surfaces} surfaces, {tris} triangles, {before} -> {after} bytes")


if __name__ == "__main__":
    main()
