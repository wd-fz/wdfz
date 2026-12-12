"""Compare reference and rebuilt geometry, skin, transforms and animation samples."""

from core import ROOT, DIR, SHEETS, Glb, template, np


def measurements(g):
    points = []
    faces = 0
    nodes = g.doc["nodes"]
    parent = {j: i for i, n in enumerate(nodes) for j in n.get("children", [])}
    for index, node in enumerate(nodes):
        if "mesh" not in node:
            continue
        mesh = g.doc["meshes"][node["mesh"]]
        for section in mesh["primitives"]:
            pos = g.accessor(section["attributes"]["POSITION"])
            assert np.isfinite(pos).all()
            tri = g.accessor(section["indices"])
            assert np.max(tri) < len(pos)
            # X02's enamel inherits the two ancestors above its own node.
            j = index
            while j is not None:
                n = nodes[j]
                assert not any(key in n for key in ("scale", "rotation", "matrix"))
                pos = pos + n.get("translation", [0, 0, 0])
                j = parent.get(j)
            points.append(pos)
            faces += len(tri) // 3
            for key in ("TEXCOORD_0", "NORMAL"):
                arr = g.accessor(section["attributes"][key])
                assert len(arr) == len(pos) and np.isfinite(arr).all()
            if "skin" in node:
                joints = g.accessor(section["attributes"]["JOINTS_0"])
                weights = g.accessor(section["attributes"]["WEIGHTS_0"])
                assert joints.max() < len(g.doc["skins"][node["skin"]]["joints"])
                assert np.allclose(weights.sum(1), 1, atol=0.0001)
            if "weights" in mesh:
                assert len(section["targets"]) == len(mesh["weights"])
    return faces, np.ptp(np.vstack(points), axis=0)


def animation_bounds(g):
    """Sample each clip at every key. Collect soles and moving head heights in rig space."""
    from scipy.spatial.transform import Rotation, Slerp

    nodes = g.doc["nodes"]
    parent = {j: i for i, n in enumerate(nodes) for j in n.get("children", [])}
    loose = next(i for i, n in enumerate(nodes) if n["name"] == "Head")
    skin = g.doc["skins"][0]
    inv = g.accessor(skin["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1)
    body = [q for q in g.primitives() if "WEIGHTS_0" in q]
    skull = np.vstack([g.accessor(s["attributes"]["POSITION"]) for s in g.doc["meshes"][1]["primitives"]])
    result = {}
    for clip in g.doc["animations"]:
        keys = np.unique(np.vstack([g.accessor(s["input"]) for s in clip["samplers"]]))
        local = np.broadcast_to(np.eye(4), (len(keys), len(nodes), 4, 4)).copy()
        for j, n in enumerate(nodes):
            local[:, j, :3, 3] = n.get("translation", [0, 0, 0])
        for channel in clip["channels"]:
            ref = clip["samplers"][channel["sampler"]]
            times = g.accessor(ref["input"]).ravel()
            assert ref.get("interpolation", "LINEAR") == "LINEAR"
            target = channel["target"]
            dst = local[:, target["node"]]
            value = g.accessor(ref["output"])
            if target["path"] == "translation":
                dst[:, :3, 3] = np.stack([np.interp(keys, times, v) for v in value.T], axis=1)
            else:
                assert target["path"] == "rotation"
                dst[:, :3, :3] = Slerp(times, Rotation.from_quat(value))(keys).as_matrix()
        for j in skin["joints"]:
            local[:, j] = local[:, parent[j]] @ local[:, j]
        pose = local[:, skin["joints"]] @ inv
        height = np.ones(len(keys)) * np.inf
        peak = (skull @ local[:, loose, 1, :3].T + local[:, loose, 1, 3]).max(0)
        for q in body:
            p = q["POSITION"]
            j, w = q["JOINTS_0"], q["WEIGHTS_0"]
            for key, mats in enumerate(pose):
                # Each vertex uses up to four transforms. Check horizontal
                # finite values as well as the contact floor in every key.
                x = np.einsum("ij,ijab->iab", w, mats[j, :3])
                pts = np.einsum("ijk,ik->ij", x[:, :, :3], p) + x[:, :, 3]
                assert np.isfinite(pts).all()
                height[key] = min(height[key], pts[:, 1].min())
        result[clip["name"]] = (height, peak)
    return result


def check(role):
    old = template("person" if role.startswith("x07") else role)
    new = Glb(ROOT / DIR / "approved" / (role + ".glb"))
    assert old.doc["nodes"] == new.doc["nodes"]
    for x, y in zip(old.doc["meshes"], new.doc["meshes"], strict=True):
        for key in ["name", "weights", "extras"]:
            assert x.get(key) == y.get(key)
    for x, y in zip(old.doc.get("skins", []), new.doc.get("skins", []), strict=True):
        assert x["joints"] == y["joints"]
        assert np.array_equal(old.accessor(x["inverseBindMatrices"]), new.accessor(y["inverseBindMatrices"]))
    for x, y in zip(old.doc.get("animations", []), new.doc.get("animations", []), strict=True):
        assert x["name"] == y["name"] and x["channels"] == y["channels"]
        for i, j in zip(x["samplers"], y["samplers"], strict=True):
            assert i.get("interpolation") == j.get("interpolation")
            for key in ["input", "output"]:
                assert np.array_equal(old.accessor(i[key]), new.accessor(j[key]))
    if new.doc.get("animations"):
        reference = animation_bounds(old)
        for clip, (sole, crown) in animation_bounds(new).items():
            before, head = reference[clip]
            print(
                f"  {clip:12}  {len(sole):2d} keys  sole Δ {np.abs(sole-before).max()*1000:.1f} mm  crown Δ {np.abs(crown-head).max()*1000:.1f} mm"
            )
    f0, b0 = measurements(old)
    f1, b1 = measurements(new)
    if SHEETS[role] < 8 and role != "sit":
        assert abs(b1[1] - b0[1]) < 0.003
        assert abs(b1[1] - old.doc["nodes"][0]["extras"]["standing_height_m"]) < 0.003
    print(f"X{SHEETS[role]:02} {role:12} {f0:6} -> {f1:6}   {b0.round(3)} -> {b1.round(3)}")


if __name__ == "__main__":
    for name in SHEETS:
        check(name)
