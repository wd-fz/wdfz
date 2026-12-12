"""R06 tailored jacket, neck seam, hand clearance and hairline."""

import numpy as np
from parts import boundary_loops


def ease(t):
    a = np.clip(t, 0, 1)
    return a * a * (3 - 2 * a)


def seam(part, inner, outer, border):
    """Join both exact loops. Carry the jacket weights on every rim vertex."""
    a = part["V"][inner]
    b = outer["V"][border]
    n = len(part["V"])
    part["V"] = np.vstack([part["V"], b])
    part["W"] = np.vstack([part["W"], outer["W"][border]])

    def angles(points):
        return np.arctan2(points[:, 0], points[:, 2] + 0.015)

    g, h = angles(a), angles(b)
    left, right = inner[np.argsort(g)], n + np.argsort(h)
    g, h = np.sort(g), np.sort(h)
    i, j = len(g) - 1, len(h) - 1
    tri = []
    for k in np.argsort(np.r_[g, h]):
        if k < len(g):
            tri.append([left[i], left[k], right[j]])
            i = k
        else:
            tri.append([left[i], right[k - len(g)], right[j]])
            j = k - len(g)
    F = np.array(tri)
    P = part["V"]
    mid = P[F].mean(1)
    norm = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    flip = np.sum(norm * (mid - [0, 1.38, -0.015]), axis=1) < 0
    F[flip] = F[flip, ::-1]
    part["T"] = np.vstack([part["T"], F])


def shape(parts, neck):
    head, jacket = parts["head"], parts["jacket"]
    p = head["V"]
    loop = max(boundary_loops(head["T"], len(p)), key=len)
    # The original neckline lies well in front of the new throat. Move its
    # base forward into the shirt and bridge the remaining oblique gap.
    base = ease((1.504 - p[:, 1]) / 0.069)
    p[:, 2] -= base * 0.021
    p[:, 0] *= 1 - base * 0.065
    seam(head, loop, jacket, neck)
    # Forehead fringe, with a shorter edge at the parting and temple.
    h = parts["hair"]["V"]
    h[:, 1] += (1.7318 - h[:, 1].max()) * ease((h[:, 1] - 1.675) / 0.052)
    edge = ease((-0.070 - h[:, 2]) / 0.028) * ease((1.695 - h[:, 1]) / 0.036)
    h[:, 1] += edge * 0.009
    h[:, 2] += edge * 0.0025
    # The sleeve ends were beyond the dark contour. Return them with the hand.
    for hand, sign in [("handL", 1.0), ("handR", -1.0)]:
        p = parts[hand]["V"]
        palm = ease((0.918 - p[:, 1]) / 0.108)
        finger = ease((0.817 - p[:, 1]) / 0.116)
        p[:, 0] += sign * (0.017 * palm + 0.007 * finger)
        p[:, 2] = -0.031 + (p[:, 2] + 0.031) * (1 - 0.27 * palm - 0.11 * finger)
        p[:, 1] += 0.012 * palm + 0.037 * finger
    p = jacket["V"]
    wrist = ease((abs(p[:, 0]) - 0.17) / 0.026) * ease((1.027 - p[:, 1]) / 0.14)
    p[:, 0] += np.sign(p[:, 0]) * 0.004 * wrist
    p[:, 1] += wrist * 0.001
    # Remove the side-view hump: the trouser outline was pushed out to
    # the edge of the hand and rear jacket in the unmasked three-view fit.
    p = parts["trousers"]["V"]
    seat = ease((p[:, 1] - 0.625) / 0.155) * ease((0.97 - p[:, 1]) / 0.125)
    p[:, 0] *= 1 - 0.109 * seat
    p[:, 2] -= ease((p[:, 2] - 0.055) / 0.038) * seat * 0.012
    # Keep the lower hems from shrinking through the shoe uppers.
    for loop in boundary_loops(parts["trousers"]["T"], len(p)):
        if p[loop, 1].mean() < 0.15:
            p[loop, 1] = 0.086 + np.clip(p[loop, 1] - 0.088, -0.005, 0.006)


def touch_up():
    """Use the portrait near the eyes, keep the fringe clear of skin pixels."""
    import pickle
    from PIL import Image
    from bake import Close, bilinear, uv_raster
    from refviews import load_views
    from scipy.ndimage import distance_transform_edt

    with open("step4.pkl", "rb") as source:
        parts = pickle.load(source)
    views = load_views()
    c = Close(views["front"])
    img = np.array(Image.open("tex_skin.png")).astype(np.float32) / 255
    for member in ["head", "eyes", "hair"]:
        p = parts[member]
        tid, bary = uv_raster(p["uv"], p["Tuv"], len(img))
        mask = tid >= 0
        tri = p["vmap"][p["Tuv"][tid[mask]]]
        Q = np.sum(p["V"][tri] * bary[mask][:, :, None], 1)
        uv, _ = c.project(Q)
        x, y, z = np.abs(Q[:, 0]), Q[:, 1], Q[:, 2]
        shade = img[mask]
        photo = bilinear(c.image, uv)
        if member == "eyes":
            shade = photo * 1.10
        elif member == "head":
            # Preserve the high-frequency details in front of the ears and
            # around the nose. Stay inside the side-view transition band.
            w = ease((0.072 - x) / 0.016) * ease((-0.059 - z) / 0.032)
            w *= ease((y - 1.498) / 0.05) * ease((1.686 - y) / 0.026)
            shade = shade * (1 - w[:, None]) + photo * w[:, None]
            # A front-facing patch of shirt should not print onto the neck.
            tan = np.maximum(shade[:, 0] - shade[:, 2], 0.0)
            w = ease((1.488 - y) / 0.032) * ease((0.055 - tan) / 0.055)
            shade += (np.array([0.42, 0.337, 0.306]) - shade) * w[:, None] * 0.72
        else:
            core = c.hair_core()
            # The fringe partially covers the forehead in the reference.
            # Extend nearby dark hair colours across translucent edge pixels.
            valid = (core[:, :, 0] - core[:, :, 2] < 0.014) & (core.mean(2) < 0.202)
            iy, ix = distance_transform_edt(~valid, return_distances=False, return_indices=True)
            front = bilinear(core[iy, ix], uv)
            w = ease((-0.029 - z) / 0.057)
            shade += (front - shade) * w[:, None]
            # The skirt tucked below the hairline takes strand colour, even
            # where the template normals point into the skin.
            wrong = (shade[:, 0] - shade[:, 2] > 0.016) | (shade.mean(1) > 0.206)
            shade[wrong] = 0.94 * front[wrong]
        patch = np.zeros_like(img)
        patch[mask] = shade
        dist, (iy, ix) = distance_transform_edt(~mask, return_indices=True)
        around = dist <= 3
        img[around] = patch[iy[around], ix[around]]
    Image.fromarray(np.clip(np.rint(img * 255), 0, 255).astype("uint8")).save("tex_skin.png")
