"""The read_loop prop. Construct in reading pose, then invert the two-hand skinning.
The open-book silhouette and colour scheme come from the old prop. No frame in the
approved portrait shows the textbook. The two exposed pages share a paper atlas.
"""

import numpy as np
from PIL import Image, ImageDraw
import paths


def pose(parts):
    from clearance import Rig
    from glbio import Glb
    from export_glb import joint_positions

    g = Glb(paths.TEMPLATE)
    r = Rig(g)
    r.ibm = r.ibm.copy()
    joints = joint_positions(parts)
    names = [g.doc["nodes"][idx]["name"] for idx in r.joints]
    for i, node in enumerate(r.joints):
        name = names[i]
        if name != "Hips":
            parent = g.doc["nodes"][r.parent[node]]["name"]
            r.rest[node][0] = joints[name] - joints[parent]
        r.ibm[i, :3, 3] = -joints[name]
    clip = next(a for a in g.doc["animations"] if a["name"] == "read_loop")
    return r, clip, names


def geometry(parts, add_prim, first):
    from meshutil import vertex_normals
    from export_glb import top4

    rig, clip, names = pose(parts)
    M = rig.pose(clip, 0.0)
    V, F, UV = [], [], []
    # The binding runs towards the chest, the lower cover rests against the
    # two raised hands. The page blocks meet exactly along that shared edge.
    mid = -0.052
    height = 1.271
    width = 0.246
    length = 0.236
    z_base = -0.492
    pitch = 0.31
    for side, sign in [("R", -1), ("L", 1)]:
        hand = parts["hand" + side]
        J, W = top4(hand["W"])
        H = rig.skin({"POSITION": hand["V"], "JOINTS_0": J, "WEIGHTS_0": W}, M)
        x, y, z = H[hand["V"][:, 1] < 0.88].T
        dx = sign * (x - mid)
        # Fit the lower cover plane to the fingertips rather than letting
        # the two halves pivot around one wrist like the old book.
        inside = (dx > 0) & (dx < width) & (z > z_base) & (z < z_base + length)
        slope = ((y + pitch * (z + 0.395) - height)[inside] / dx[inside]).max()

        def point(u, v, layer, bow=False):
            z = z_base + v * length
            y = height - pitch * (z + 0.395) + slope * width * u + layer
            if bow:
                y += 0.006 * np.sin(np.pi * u) ** 0.8
            return [mid + sign * width * u, y, z]

        def quad(points, coords, outward):
            first = len(V)
            n = np.cross(np.subtract(points[1], points[0]), np.subtract(points[2], points[0]))
            order = np.array([[0, 1, 2], [0, 2, 3]])
            if np.dot(n, outward) < 0:
                order = order[:, ::-1]
            V.extend(points)
            UV.extend(coords)
            F.extend(first + order)

        # Cover, spine, page block with curved top surface and edge strips.
        for paper in (False, True):
            u_max, top, bottom = (0.985, 0.012, 0.0024) if paper else (1.0, 0.0024, 0.0)
            a, b = (0.015, 0.985) if paper else (0.0, 1.0)
            solid = [[0.988, 0.25 if paper else 0.75]] * 4
            samples = np.linspace(0, u_max, 19)
            for u0, u1 in zip(samples, samples[1:]):
                grid = [(u0, a), (u1, a), (u1, b), (u0, b)]
                uv = [[0.488 + sign * 0.473 * u, 0.02 + 0.46 * v] for u, v in grid]
                cover = [[0.488 + sign * 0.473 * u, 0.52 + 0.46 * v] for u, v in grid]
                quad([point(u, v, top, paper) for u, v in grid], uv if paper else solid, [0, 1, 0])
                if not paper:
                    quad([point(u, v, bottom) for u, v in grid], cover, [0, -1, 0])
                for v, d in [(a, -1), (b, 1)]:
                    quad(
                        [
                            point(u0, v, bottom),
                            point(u1, v, bottom),
                            point(u1, v, top, paper),
                            point(u0, v, top, paper),
                        ],
                        solid,
                        [0, 0, d],
                    )
            quad(
                [
                    point(u_max, a, bottom),
                    point(u_max, b, bottom),
                    point(u_max, b, top, paper),
                    point(u_max, a, top, paper),
                ],
                solid,
                [sign, 0, 0],
            )
    P, F = np.array(V), np.array(F)
    W = np.zeros((len(P), len(names)))
    left = np.clip(0.5 + (P[:, 0] - mid) / 0.394, 0, 1)
    W[:, names.index("HandL")] = left
    W[:, names.index("HandR")] = 1 - left
    # Invert the actual blended transform, including the displaced joints.
    matrices = np.einsum("ij,jkl->ikl", W, M)
    inv = np.linalg.inv(matrices)
    V = np.einsum("ijk,ik->ij", inv, np.c_[P, np.ones(len(P))])[:, :3]
    normals = np.einsum("ijk,ik->ij", inv[:, :3, :3], vertex_normals(P, F))
    normals /= np.maximum(1e-9, np.linalg.norm(normals, axis=1)[:, None])
    add_prim(V, normals, np.array(UV), F, W, first)


def texture(work, add_image):
    rng = np.random.default_rng(6306)
    paper = Image.new("RGB", (768, 768), (224, 215, 191))
    draw = ImageDraw.Draw(paper)
    draw.rectangle((0, 384, 767, 767), fill=(104, 49, 43))
    for start in [16, 376]:
        # Recessed double rule, maroon binding and warm paper stock.
        for inset in [16, 20]:
            draw.rectangle(
                (start + inset, 408 + inset, start + 352 - inset, 747 - inset), outline=(172, 121, 76)
            )
        draw.line((start + 30, 54, start + 330, 54), fill=(133, 99, 67), width=2)
        for line in range(24):
            pos = 76 + 11 * line
            x = start + 33 + (16 if line % 6 == 0 else 0)
            end = start + (rng.integers(150, 280) if line % 6 == 5 else 330)
            while x < end - 6:
                width = rng.integers(4, 19)
                color = int(rng.integers(78, 126))
                draw.rectangle((x, pos, min(x + width, end), pos + 3), fill=(color, color - 5, color - 9))
                x += width + rng.integers(2, 6)
    draw.rectangle((365, 384, 384, 767), fill=(71, 35, 35))
    for i in [366, 382]:
        draw.line((i, 384, i, 767), fill=(142, 91, 54), width=2)
    pixels = np.array(paper).astype(float) + rng.normal(0, 3.1, (768, 768, 1))
    Image.fromarray(np.clip(pixels, 0, 255).astype("uint8")).save(work + "reading_book.png")
    return add_image(work + "reading_book.png")
