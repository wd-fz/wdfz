"""Clothing lofts measured in reference space. +X is screen left in the front view."""

import numpy as np
from scipy.interpolate import PchipInterpolator
from core import grid, smooth, sample, tubes, cv2, vertex_normals

# centre, crown, sole, side centre, rear centre, rear crown and sole.
VIEWS = {
    1: (111, 16, 618, 301, 485, 17, 618),
    2: (117, 11, 616, 314, 503, 10, 616),
    3: (117, 19, 599, 297, 478, 17, 596),
    4: (117, 13, 607, 311, 486, 16, 606),
    5: (103, 10, 610, None, 553, 10, 606),
    6: (98, 18, 593, None, 520, 18, 591),
    # Hidden limb lengths in X07 use the homologous articulated X05 pose.
    7: (103, 10, 610, 505, 553, 10, 606),
}

# y, half-width, sagittal radius, lateral offset, sagittal offset.
# Each tuple of tables describes trunk, half-sleeve, trouser leg.
PROFILES = {
    1: (
        [
            (76, 23, 24, 0, -12),
            (91, 30, 32, 0, -8),
            (103, 47, 40, 0, -4),
            (118, 66, 42, 0, 1),
            (141, 63, 44, 0, 3),
            (181, 57, 47, 0, 1),
            (243, 56, 48, 0, 0),
            (302, 61, 51, 0, 0),
            (409, 74, 57, 0, -1),
            (492, 79, 61, 0, -1),
            (530, 82, 64, 0, -1),
        ],
        [
            (113, 5, 7, 56, 3),
            (120, 13, 15, 60, 3),
            (145, 18, 20, 62, 4),
            (210, 17, 20, 69, 4),
            (266, 16, 17, 72, -2),
            (296, 15, 17, 73, -10),
        ],
        [
            (266, 31, 39, 29, 4),
            (340, 28, 39, 34, -2),
            (428, 26, 32, 37, -3),
            (521, 23, 27, 39, 3),
            (570, 23, 26, 41, 7),
            (590, 19, 24, 42, 8),
        ],
    ),
    2: (
        [
            (75, 20, 23, 0, -12),
            (89, 27, 30, 0, -8),
            (103, 57, 40, 0, 0),
            (118, 66, 40, 0, 2),
            (180, 60, 43, 0, 0),
            (264, 60, 46, 0, 1),
            (298, 62, 47, 0, 0),
            (359, 65, 50, 0, 0),
            (414, 70, 56, 0, 0),
        ],
        [
            (104, 5, 7, 56, 1),
            (112, 13, 17, 60, 0),
            (151, 18, 23, 62, 2),
            (202, 17, 20, 69, -1),
            (266, 16, 19, 75, -9),
            (270, 18, 20, 75, -10),
            (286, 17, 18, 75, -12),
            (292, 13, 12, 74, -13),
        ],
        [
            (270, 31, 38, 29, 4),
            (370, 27, 33, 34, -2),
            (413, 24, 30, 40, -5),
            (482, 21, 26, 44, 1),
            (536, 20, 25, 48, 6),
            (553, 21, 26, 49, 7),
            (564, 17, 24, 49, 8),
            (581, 19, 25, 49, 8),
        ],
    ),
    3: (
        [
            (84, 21, 21, 0, -9),
            (98, 29, 28, 0, -6),
            (112, 55, 37, 0, 1),
            (121, 61, 40, 0, 5),
            (151, 55, 40, 0, 5),
            (223, 49, 40, 0, 3),
            (258, 52, 40, 0, 3),
            (271, 49, 38, 0, 3),
            (287, 49, 39, 0, 3),
        ],
        [
            (113, 4, 6, 54, 3),
            (121, 11, 15, 56, 2),
            (163, 13, 18, 58, 1),
            (220, 13, 16, 59, 2),
            (263, 12, 15, 61, -4),
            (277, 14, 16, 61, -10),
            (289, 12, 14, 60, -12),
            (302, 9, 12, 59, -14),
        ],
        [
            (260, 27, 39, 24, 4),
            (291, 26, 39, 25, 4),
            (345, 24, 36, 26, -1),
            (412, 20, 29, 28, -5),
            (454, 18, 26, 29, -3),
            (532, 19, 25, 28, 5),
            (554, 18, 23, 28, 6),
            (568, 15, 22, 28, 6),
        ],
    ),
    4: (
        [
            (87, 21, 22, 0, -10),
            (99, 28, 30, 0, -8),
            (116, 60, 42, 0, 0),
            (130, 65, 42, 0, 4),
            (160, 60, 43, 0, 1),
            (235, 58, 43, 0, 1),
            (277, 61, 46, 0, 2),
            (307, 60, 48, 0, 2),
        ],
        [
            (118, 5, 7, 56, 2),
            (126, 12, 17, 59, 2),
            (163, 16, 19, 62, 4),
            (207, 15, 20, 66, 4),
            (250, 16, 20, 68, 0),
            (290, 15, 17, 68, -8),
            (301, 14, 16, 67, -10),
            (313, 11, 13, 66, -12),
        ],
        [
            (280, 31, 42, 28, 3),
            (325, 29, 41, 28, 3),
            (381, 26, 36, 30, -2),
            (453, 23, 30, 31, -5),
            (531, 23, 28, 32, 3),
            (551, 24, 28, 32, 5),
            (577, 21, 26, 34, 6),
        ],
    ),
    5: (
        [
            (94, 20, 23, 0, -5),
            (105, 34, 31, 0, 0),
            (117, 54, 38, 0, 0),
            (132, 57, 41, 0, 3),
            (161, 52, 43, 0, 2),
            (215, 51, 42, 0, 1),
            (271, 57, 45, 0, 2),
            (284, 55, 43, 0, 3),
            (288, 53, 42, 0, 2),
            (299, 53, 42, 0, 2),
        ],
        [
            (116, 5, 8, 48, 0),
            (126, 13, 16, 50, 1),
            (167, 15, 20, 56, 0),
            (207, 15, 18, 61, 1),
            (258, 15, 18, 66, 1),
            (277, 16, 17, 66, -2),
            (291, 14, 16, 65, -6),
            (295, 12, 13, 64, -7),
            (309, 10, 12, 64, -10),
        ],
        [
            (271, 29, 37, 26, 4),
            (305, 28, 39, 26, 3),
            (350, 27, 34, 27, -1),
            (427, 23, 31, 27, -6),
            (499, 22, 27, 26, 0),
            (546, 23, 27, 26, 4),
            (561, 21, 26, 26, 5),
            (582, 20, 25, 26, 6),
        ],
    ),
    6: (
        [
            (86, 21, 21, 0, -9),
            (98, 27, 30, 0, -5),
            (112, 56, 41, 0, 1),
            (126, 63, 43, 0, 3),
            (163, 62, 45, 0, 1),
            (227, 56, 44, 0, 1),
            (279, 58, 45, 0, 2),
            (290, 56, 44, 0, 1),
            (302, 56, 43, 0, 1),
        ],
        [
            (113, 6, 8, 56, 1),
            (124, 12, 15, 59, 3),
            (155, 14, 17, 61, 5),
            (218, 15, 18, 67, 5),
            (269, 15, 18, 70, -5),
            (287, 15, 17, 69, -7),
            (291, 12, 13, 68, -9),
            (304, 11, 12, 67, -10),
        ],
        [
            (275, 30, 41, 27, 4),
            (318, 29, 40, 28, 3),
            (368, 27, 38, 30, -2),
            (433, 22, 31, 31, -6),
            (508, 22, 27, 32, 3),
            (540, 22, 26, 33, 6),
            (552, 22, 26, 34, 6),
            (567, 19, 23, 35, 6),
        ],
    ),
}
PROFILES[7] = PROFILES[5]

# Centre and semi-axes of ragged holes, in the same front/rear coordinates.
TEARS = {
    1: [(0, -46, 283, 5, 13), (1, 67, 138, 11, 6)],
    2: [(0, -55, 382, 5, 12)],
    3: [(1, -54, 123, 7, 5)],
    4: [(1, -61, 134, 7, 3)],
    5: [(0, -39, 151, 9, 3)],
    6: [(1, -73, 225, 6, 7), (0, 39, 282, 7, 5)],
    7: [(1, 52, 156, 7, 3)],
}


def binding(actor, p, part, side=1):
    x, y, z = p.T
    s = "L" if side > 0 else "R"
    n = len(p)
    if part == 0:
        # Yoke, waist and the two independently swinging coat panels.
        j = np.tile([0, 1, 2, 0], (n, 1))
        chest = smooth(actor.height * 0.55, actor.height * 0.705, y)
        waist = smooth(actor.height * 0.48, actor.height * 0.61, y)
        w = np.column_stack([(1 - waist) * (1 - chest), waist * (1 - chest), chest, y * 0])
        if actor.item <= 2:
            leg = np.where(x >= 0, actor.names.index("ThighL"), actor.names.index("ThighR"))
            mix = smooth(1.01, 0.81, y) * (0.78 + 0.22 * smooth(0.0, 0.08, abs(x)))
            w *= 1 - mix[:, None]
            w[:, 3] = mix
            j[:, 3] = leg
    elif part == 1:
        el = actor.bones["Elbow" + s][1][1]
        ar = actor.bones["Arm" + s][1][1]
        sh = smooth(ar - 0.045, ar + 0.072, y) * smooth(0.229, 0.122, abs(x))
        flex = smooth(el + 0.077, el - 0.077, y)
        j = np.tile([2, actor.names.index("Arm" + s), actor.names.index("Elbow" + s), 0], (n, 1))
        w = np.column_stack([sh, (1 - sh) * (1 - flex), (1 - sh) * flex, y * 0])
    else:
        knee = actor.bones["Knee" + s][1][1]
        hip = actor.bones["Thigh" + s][1][1]
        bend = smooth(knee + 0.095, knee - 0.095, y)
        seat = smooth(hip - 0.103, hip + 0.047, y)
        j = np.tile([0, actor.names.index("Thigh" + s), actor.names.index("Knee" + s), 0], (n, 1))
        w = np.column_stack([seat, (1 - seat) * (1 - bend), bend, y * 0])
    return j, w


class Tailor:
    def __init__(self, a):
        self.a = a
        self.id = a.item
        self.cx, top, self.bottom, self.side, self.back, bt, bb = VIEWS[self.id]
        self.f = (self.bottom - top) / a.height
        self.by = lambda y: bb - (self.bottom - y) * (bb - bt) / (self.bottom - top)
        self.profiles = [
            PchipInterpolator(np.array(tab)[:, 0], np.array(tab)[:, 1:]) for tab in PROFILES[self.id]
        ]
        self.cloth = np.zeros((1024, 2048, 3), np.uint8)
        self.rng = np.random.default_rng(471 + self.id)

    def colour(self, part, side, y, angle):
        # Separate occlusion masks for each segment. The upper leg is hidden by
        # wool on the long coats, so extend the visible trouser weave underneath.
        i = self.id
        s = np.sin(angle)
        c = np.cos(angle)
        if part == 2 and i <= 2:
            y = np.maximum(y, 532 if i == 1 else 418)
        r, d, x, z = np.moveaxis(self.profiles[part](y), -1, 0)
        xx = x * side + s * (r - 1.6)
        if part == 0:
            cap = np.interp(y, [100, 150, 263, 287, 347], [56, 52, 51, 48, 50])
            # Fingers must not be baked into the fabric below the cuff.
            occlusion = smooth(262, 293, y) * smooth(362, 338, y)
            xx -= np.sign(xx) * np.maximum(0, abs(xx) - cap) * 1.55 * occlusion
        if part == 2:
            xx = np.sign(xx) * np.maximum(abs(xx), np.maximum(2, x - r + 2))
            xx = np.where(y < 356, np.clip(xx, -43, 43), xx)
        a = self.a.image
        front = sample(a, self.cx - xx, y)
        back_x = xx
        if part == 0:
            # Continue the visible weave under the sleeve. Holding the last
            # column fixed turned the shoulder into horizontal scan lines.
            edge = 45 + (r - 48) * smooth(327, 371, y)
            if i in (1, 2):
                edge = np.interp(y, [100, 280, 350, 530], [48, 51, 53, 75])
            back_x = xx - np.sign(xx) * np.maximum(0, abs(xx) - edge) * 1.72
        back = sample(a, self.back + back_x, self.by(y))
        if i == 7:
            # Use the unobscured mirror for torso, profile for the outer
            # sleeves and legs. Do not copy the pane or metal into clothing.
            if part == 0:
                front = sample(a, 753 - xx * 1.49, 241 + (y - 94) * 1.46)
            elif part == 1:
                front = sample(a, 504 + s * 10, 35 + (y - 10) * 0.933)
            else:
                front = sample(a, 495 + s * 7, np.clip(35 + (y - 10) * 0.933, 361, 561))
            back = sample(a, 748 + xx * 1.08, 330 + (y - 94) * 0.97) if part == 0 else front
            if part == 0 and self.a.role == "x07b":
                # The second figure has its own narrow window of visible
                # cloth from the neckline to the outside of the far shoulder.
                collar = sample(a, 851 - xx * 1.12, 237 + (y - 94) * 1.16)
                use = smooth(819, 842, 851 - xx * 1.12) * smooth(164, 135, y)
                front = np.uint8(front + (collar.astype(float) - front) * use[..., None])
        if part == 0 and i < 3:
            # Below the sleeve the original contains a narrow hand shadow.
            # Extend nearby cloth into these occluded strips.
            fill = smooth(39, 50, abs(xx)) * smooth(251, 281, y) * smooth(364, 337, y)
            adjacent = self.cx - np.sign(xx) * (34 + np.sin(angle * 7) * 6)
            front = np.uint8(front * (1 - fill[..., None]) + sample(a, adjacent, y) * fill[..., None])
            adjacent = self.back + np.sign(xx) * (35 + np.sin(angle * 9) * 6)
            back = np.uint8(back * (1 - fill[..., None]) + sample(a, adjacent, self.by(y)) * fill[..., None])
        color = back + (front.astype("f") - back) * smooth(-0.27, 0.27, c)[..., None]
        if self.side:
            sx = self.side + z - c * (d - 3)
            sy = y
            if i == 7:
                sy = 35 + (y - 10) * 0.933
                if part == 2:
                    sy = np.maximum(361, sy)
            profile = sample(a, sx, sy)
            mask = smooth(0.76, 0.25, abs(c))
            if part == 0:
                # The upper collar and lower hem are visible on either
                # side of the occluding arm in the profile.
                mask *= smooth(348, 375, y) + (smooth(125, 98, y) if i < 5 else 0)
            if i == 7 and part == 2:
                profile = sample(a, 511 - c * 10, np.clip(35 + (y - 10) * 0.933, 361, 565))
                mask *= smooth(0.25, 0.75, s * side)
            if part == 2 and i in (1, 2):
                mask *= smooth(410 if i == 2 else 532, 425 if i == 2 else 548, y)
            color += (profile - color) * mask[..., None]
        elif part == 1:
            # Register the stripe around the exposed deltoid and elbow.
            stripe = sample(a, self.cx - side * (x + (r - 5) + 2 * c), y)
            color += (stripe - color) * smooth(0.70, 0.98, side * s)[..., None]
        # Remove the photographed grazing highlights from the shoulder
        # and neck. Hanging folds and the lamp in the game supply them again.
        if part < 2:
            value = color.mean(2)
            highlight = smooth(93 if i == 5 else 48, 195 if i == 5 else 128, value)
            glint = smooth(177, 119, y) * highlight
            color *= 1 - 0.41 * glint[..., None]
        # Compensate the fill in the wool reference. Pale fabric and the
        # blue school stripes retain a higher diffuse reflectance.
        albedo = 0.73 + 0.14 * smooth(36, 90, color.mean(2))
        if i == 7:
            # The striped sleeves and trousers come from the dark side
            # view. Keep the cool highlights on the tracksuit weave.
            albedo = (.81, 1.04, 1.35)[part] if self.a.role == "x07" else (.57, .81, 1.07)[part]
            if part == 2:
                # Preserve the outer piping from the side view.
                albedo -= .33 * smooth(.71, .98, side * s)
        return np.uint8(np.clip(color * np.asarray(albedo)[..., None], 0, 255))

    def loft(self, part, side, slot, mat):
        i = self.id
        rows = [64 if i < 3 else 45, 35, 45][part]
        cols = [81, 27, 29][part]
        path = self.profiles[part]
        start, end = path.x[[0, -1]]
        t, angle = np.mgrid[0 : 1 : complex(rows), -np.pi : np.pi : complex(cols)]
        y = start + (end - start) * t
        r, d, x, z = np.moveaxis(path(y), -1, 0)
        # Narrow longitudinal creases, gathers at cuffs, knees and waist.
        crease = (
            0.6 * np.sin(9 * angle + 0.026 * y)
            + 0.41 * np.cos(15 * angle - 0.021 * y)
            + 0.35 * np.sin(6 * angle + 0.013 * y)
        )
        gather = np.exp(-(((y - np.array([end - 18, end - 25, end - 33])[part]) / 28) ** 2))
        if part:
            gather += 0.62 * np.exp(-(((t - 0.52) / 0.092) ** 2))
        crease += 1.8 * gather * np.sin(0.47 * y + 2.5 * np.cos(angle * 2) + angle * 3)
        # Hanging coats pull vertically from the fasteners, the thinner
        # school jacket pulls diagonally from the cuffs and waistband.
        phase = {1:.45,2:1.15,3:-.25,4:.76,5:1.5,6:-.8,7:.1}[i]
        if part == 0:
            crease += (1.16 if i in (1,2,4) else .78)*np.sin(14*angle+phase+1.3*t)*smooth(.19,.64,t)
            y += 1.7*np.sin(3*angle+phase)*smooth(.72,1,t)
        else:
            bend = np.exp(-((t-(.54 if part==1 else .62))/.124)**2)
            crease += bend*1.28*np.cos(31*t+side*angle*3+phase)
        if part == 0 and i <= 2:
            y[-1] += 1.5 * np.sin(angle[-1] * 13) + 0.75 * self.rng.normal(size=cols)
        if part == 2 and i <= 2:
            # The high thigh rings were poking through the back panel and
            # appearing as two dark rectangular patches above the knees.
            # Tuck the trousers underneath the actual local coat section.
            hem = self.profiles[0].x[-1]
            tuck = smooth(hem - 2, hem - 32, y)
            x -= 3.5 * tuck
            r -= 2.5 * tuck
            d -= 4 * tuck
        x = side * x + (r + crease) * np.sin(angle)
        if part == 0 and i <= 2:
            d += 8 * smooth(330, 415, y)
        z = z - (d + crease) * np.cos(angle)
        if part == 2 and i <= 2:
            coat_r, coat_d, _, coat_z = np.moveaxis(self.profiles[0](np.minimum(y, hem)), -1, 0)
            frac = np.hypot(x / (coat_r - 4), (z - coat_z) / (coat_d - 4))
            shrink = 1 - (1 - 1 / np.maximum(1, frac)) * smooth(hem + 12, hem - 8, y)
            x *= shrink
            z = coat_z + (z - coat_z) * shrink
        if part == 0 and i == 1:
            # Split the front below the last fastening and open the hem.
            spread = 13 * smooth(220, 526, y)
            x += np.where(angle >= 0, 1, -1) * spread * smooth(1.3, 0, abs(angle))
        points = np.stack([x / self.f, (self.bottom - y) / self.f, z / self.f], -1).reshape(-1, 3)
        tcoords = np.stack([(angle / np.pi + 1) * 0.5, t], -1).reshape(-1, 2)
        faces = grid(rows, cols)
        mid = points[faces].mean(1)
        retain = np.ones(len(faces), bool)
        if part == 0 and i == 1:
            retain &= ~((np.abs(angle.ravel()[faces]).max(1) < 0.09) & (mid[:, 1] < 1.19))
        for which, cx, cy, rx, ry in TEARS[i]:
            if which != part or (part and np.sign(cx) != side):
                continue
            px, py, pz = mid.T
            keep = (pz < 0) if not (i == 6 and part == 0) else (pz > 0)
            gap = ((px * self.f - cx) / rx) ** 2 + (
                (self.bottom - py * self.f - cy + 0.21 * (px * self.f - cx)) / ry
            ) ** 2
            retain &= ~(keep & (gap < 1.12))
            # Curl outward at the tear and add separate loose threads.
            vx, vy, vz = points.T
            rho = ((vx * self.f - cx) / rx) ** 2 + (
                (self.bottom - vy * self.f - cy + 0.21 * (vx * self.f - cx)) / ry
            ) ** 2
            rim = np.exp(-(((rho - 1.45) / 0.94) ** 2)) * ((vz > 0) if i == 6 and part == 0 else (vz < 0))
            points[:, 2] += np.sign(vz) * rim * (0.005 + 0.003 * np.sin(vy * 600))
            fringe = points[rim > 0.15]
            if len(fringe):
                starts = fringe[self.rng.integers(len(fringe), size=13)]
                endpts = starts + self.rng.normal(0, 0.004, (len(starts), 3)) + [0, -0.018, 0]
                middle = (starts + endpts) * 0.5 + self.rng.normal(0, 0.002, (len(starts), 3))
                p, f = tubes(np.stack([starts, middle, endpts], 1), [0.00073, 0.00046, 0.00012], 4)
                self.a.add(0, p, f, self.trim, binding=binding(self.a, p, part, side))
        x0, x1 = slot
        # Unwrap at the back. A separate UV rectangle for each articulated
        # segment lets the cuff move without borrowing the coat's projection.
        ys, angles = np.mgrid[start + 1 : end - 1 : 1008j, -np.pi : np.pi : complex(x1 - x0 - 16)]
        tex = self.colour(part, side, ys, angles)
        self.cloth[:, x0:x1] = cv2.copyMakeBorder(tex, 8, 8, 8, 8, cv2.BORDER_REPLICATE)
        uv = (tcoords * [x1 - x0 - 17, 1007] + [x0 + 8.5, 8.5]) / [2048, 1024]
        self.a.add(0, points, faces[retain], mat, uv, binding(self.a, points, part, side))
        if part == 0:
            self.torso = points.reshape(rows, cols, 3)
            self.torso_uv = uv.reshape(rows, cols, 2)
            # Underlayer in the opening, a genuine depth difference at the slit.
            if i == 1:
                p = self.torso[:, 34:47].copy()
                p[:, :, 2] += 0.044
                p = p.reshape(-1, 3)
                # End the lining at the hip. Splitting it before either leg
                # swings forward avoids stretching a single sheet between feet.
                tri = grid(rows, 13)
                tri = tri[p[tri, 1].mean(1) > 0.92]
                self.a.add(0, p, tri, self.lining, binding=binding(self.a, p, 0))

    def front(self, x, y, depth=0):
        x, y = np.broadcast_arrays(x, y)
        r, d, _, z = np.moveaxis(self.profiles[0](y), -1, 0)
        angle = np.arcsin(np.clip(x / r, -0.999, 0.999))
        p = np.stack([x / self.f, (self.bottom - y) / self.f, (z - d * np.cos(angle)) / self.f - depth], -1)
        u = ((angle / np.pi + 1) * 0.5 * 751 + 8.5) / 2048
        start, end = self.profiles[0].x[[0, -1]]
        v = ((y - start) / (end - start) * 1007 + 8.5) / 1024
        return p, np.stack([u, v], -1)

    def panel(self, pairs, material, depth=0.009):
        edges = np.array(pairs)
        q, r = np.mgrid[0 : 1 : complex(1 + 5 * (len(pairs) - 1)), 0:1:7j]
        knots = np.linspace(0, 1, len(pairs))
        x, y = [
            (1 - r) * np.interp(q, knots, edges[:, j]) + r * np.interp(q, knots, edges[:, j + 2])
            for j in (0, 1)
        ]
        p, uv = self.front(x, y, depth + 0.0056 * np.sin(np.pi * r) + .0013 * np.sin(np.pi * r * 2))
        p = p.reshape(-1, 3)
        self.a.add(0, p, grid(*x.shape), material, uv.reshape(-1, 2), binding(self.a, p, 0))

    def trim_work(self, mat):
        # Recessed shirt fronts, rolling lapels and separate collar points.
        i = self.id
        fold = {
            1: [
                (17, 86, 22, 87),
                (12, 119, 46, 125),
                (10, 136, 33, 129),
                (8, 147, 50, 141),
                (3, 221, 6, 224),
            ],
            2: [
                (17, 83, 24, 86),
                (14, 111, 43, 118),
                (13, 119, 29, 117),
                (10, 124, 37, 126),
                (1, 157, 4, 158),
            ],
            3: [(16, 91, 22, 90), (10, 118, 20, 124), (1, 149, 5, 156)],
            4: [(18, 95, 23, 97), (9, 120, 23, 141), (0, 172, 5, 182)],
            5: [(17, 99, 23, 99), (13, 114, 37, 122), (8, 122, 36, 126), (1, 140, 3, 143)],
            6: [(17, 89, 21, 90), (15, 108, 30, 106), (12, 119, 37, 125), (1, 140, 4, 143)],
            7: [(15, 97, 21, 98), (14, 118, 35, 117), (1, 137, 4, 140)],
        }[i]
        for side in [-1, 1]:
            self.panel(np.array(fold) * [side, 1, side, 1], mat)
            if i == 7 and self.a.role == "x07":
                # Pale inset at the shirt opening, the rolled edge sits above it.
                self.panel(
                    np.array([(14,103,16,105),(11,119,15,119),(1,136,3,136)]) * [side,1,side,1],
                    self.trim, .009
                )
            if i == 1:
                self.panel(
                    np.array([(16, 106, 18, 106), (10, 143, 13, 143), (0, 179, 3, 179)]) * [side, 1, side, 1],
                    self.cord,
                    0.018,
                )
        if i == 1:
            for side in [-1, 1]:
                self.panel(np.array([(2,174,3,174),(2,180,3,180)]) * [side,1,side,1], self.metal, .022)
            self.panel([(-3,174,3,174),(-3,175,3,175)], self.metal, .022)
            self.panel([(-2, 178, 2, 178), (-2, 198, 2, 198)], self.metal, 0.018)
            self.panel([(-9, 193, 9, 193), (-9, 213, 9, 213)], mat, 0.022)
        if i == 4:
            self.panel(
                [(-5, 120, 5, 120), (-3, 133, 3, 133), (-8, 157, 8, 157), (-2, 171, 2, 171)], mat, 0.015
            )
        if i in (5, 6, 7):
            self.panel([(-1.4, 140, 1.4, 140), (-1.5, 230, 1.5, 230), (-1.5, 298, 1.5, 298)], mat, 0.006)
        for pos in {
            1: [(34, 214), (34, 261), (-39, 214)],
            2: [(0, 166), (0, 208), (0, 252), (0, 298)],
            3: [(-3, j) for j in (164, 187, 212, 238, 261)],
            4: [(0, 189), (0, 219), (0, 249), (0, 275)],
        }.get(i, []):
            p, _ = self.front(*pos, 0.009)
            a, b = np.mgrid[0 : np.pi : 7j, 0 : np.pi * 2 : 13j]
            v = p + np.stack(
                [np.sin(a) * np.cos(b) * 0.011, np.sin(a) * np.sin(b) * 0.011, 0.004 * np.cos(a)], -1
            )
            v = v.reshape(-1, 3)
            self.a.add(0, v, grid(*a.shape), self.button, binding=binding(self.a, v, 0))

    def footwear(self, base, p, box):
        """Wrap the uppers from toe to heel using independent side profiles."""
        i = self.id
        image = self.a.image
        toe, rim, heel, sole = {
            1: (245, 592, 343, 618), 2: (260, 580, 349, 612),
            3: (245, 571, 331, 598), 4: (257, 582, 353, 606),
            5: (326, 556, 418, 591), 6: (316, 553, 218, 582),
            7: (465, 576, 538, 596),
        }[i]
        v, theta = np.mgrid[0:1:192j, -np.pi:np.pi:192j]
        s, c = np.sin(theta), np.cos(theta)
        l, t, r, b = box
        front = sample(image, (l + r) * .5 - .39 * (r - l) * s, t + (b - t) * (.12 + .79*v))
        if i == 7:
            back = front
        else:
            x0 = [0, 444, 456, 448, 454, 530, 482][i]
            back = sample(image, x0 + (r - l)*.31*s, self.by(t + (b - t)*(.12 + .79*v)))
        side = sample(image, toe + (heel - toe) * (.5 - .43*c), rim + (sole - rim) * (.08 + .84*v))
        blend = smooth(-.62, .62, c)[..., None]
        col = front * blend + back * (1 - blend)
        col += (side - col) * smooth(.92, .39, abs(c))[..., None]
        # The highlights at the toe of the photographed leather belong
        # to the studio lamp. Keep the grime and seams on the actual shoe.
        glint = smooth(42, 132, col.mean(2)) * (.19 if i in (5, 6, 7) else .54)
        col = np.uint8(col * (.91 - glint)[..., None])
        mat = self.a.mat(f"X{i:02} Scuffed soles and uppers", col, rough=.90, detail=2)
        x, y, z = p.T
        xz = np.column_stack([abs(x), z])
        offset = xz - .5 * (xz.min(0) + xz.max(0))
        dx, dz = (offset / np.ptp(xz, axis=0)).T
        turn = .5 + np.arctan2(dx, -dz) / (2*np.pi)
        uv = np.stack([turn, np.clip(1 - y/.105, .006, .994)], 1)
        # Duplicate the last strip at the heel seam, preserving the exact
        # position, smooth normals and joint weights on both sides.
        faces = base["indices"]
        seam = np.ptp(turn[faces], 1) > .5
        normal = vertex_normals(p, faces)
        bind = (base["JOINTS_0"], base["WEIGHTS_0"])
        self.a.add(0, p, faces[~seam], mat, uv, bind, normal)
        uv2 = uv.copy()
        uv2[turn < .5, 0] += 1
        self.a.add(0, p, faces[seam], mat, uv2, bind, normal)

    def extremities(self):
        # Keep anatomical finger articulation and sole contact. Register both
        # sides individually so that the reference's fingertips stay on skin.
        i = self.id
        for label in ("Scuffed soles and uppers", "Fractured ash skin"):
            base = next(b for b in self.a.parts if b["material"] == label)
            skin = label.startswith("Fractured")
            p = base["POSITION"].astype(float)
            faces = base["indices"]
            if skin:
                faces = faces[p[faces, 1].mean(1) < 1.19]
            mask = np.unique(faces)
            x, y, z = p.T
            s = np.sign(x)
            if skin:
                endpoint = self.profiles[1](self.profiles[1].x[-1])
                target = endpoint[2] / self.f
                wrist = self.a.bones["HandL"][1]
                x += s * (target + 0.015 - wrist[0])
                z += endpoint[3] / self.f - wrist[2]
                cuff = (self.bottom - self.profiles[1].x[-1]) / self.f
                x += s * 0.011 * smooth(wrist[1], wrist[1] - 0.15, y)
                y[:] = cuff + 0.035 + (y - wrist[1] - 0.030) * 0.82
                # Fit the upper wrist to the cuff centre. The first skin
                # ring is inset so the join remains closed on arm raises.
                blend = smooth(cuff - 0.055, cuff + 0.015, y)
                x -= s * 0.014 * blend
                z -= 0.009 * blend
                y += 0.017 * blend
                if i == 2:
                    # Fold the fingertips into the palm on the closed-hand pose.
                    flex = smooth(0.913, 0.797, y)
                    x += s * (0.018 * flex - 0.012 * flex**2)
                    z += (-0.034 - z) * 0.48 * smooth(.938, .867, y)
                    y += 0.064 * flex**1.75
                elif i <= 4:
                    z += (endpoint[3] / self.f - z) * .18 * smooth(cuff, cuff - .117, y)
            else:
                foot = self.profiles[2](self.profiles[2].x[-1])
                x += s * (foot[2] / self.f - self.a.bones["FootL"][1][0])
            box = {
                1: ((30, 296, 53, 342), (40, 584, 89, 617)),
                2: ((34, 292, 61, 320), (34, 574, 79, 611)),
                3: ((49, 304, 69, 348), (67, 564, 105, 597)),
                4: ((41, 311, 67, 352), (52, 575, 95, 604)),
                5: ((32, 310, 54, 348), (58, 581, 97, 607)),
                6: ((25, 303, 49, 343), (40, 563, 81, 590)),
                7: ((478, 321, 500, 352), (465, 577, 540, 597)),
            }[i][int(not skin)]
            if not skin:
                self.footwear(base, p, box)
                continue
            l, t, r, b = box
            u, v = np.mgrid[0:1:192j, 0:1:192j]
            img = sample(self.a.image, l + (r - l) * (0.16 + 0.68 * v), t + (b - t) * (0.09 + 0.79 * u))
            if i == 7:
                # Use the unobscured skin at the raised palm of this figure.
                palm = sample(self.a.image, 137 + 19 * v, 128 + 19 * u)
                img = np.uint8(.70 * palm + .30 * img)
            else:
                img = np.uint8(.88 * img)
            material = self.a.mat("X%02d " % i + label, img, rough=0.86, detail=1)
            horiz = 0.62 * abs(x) + 0.38 * z
            lo, hi = np.percentile(horiz[mask], [1, 99])
            u = np.clip((hi - horiz) / (hi - lo), 0, 1)
            v = np.clip((np.max(y[mask]) - y) / (np.ptp(y[mask]) + 0.0001), 0.005, 0.995)
            self.a.add(0, p, faces, material, np.column_stack([u, v]), (base["JOINTS_0"], base["WEIGHTS_0"]))

    def build(self):
        i = self.id
        self.trim = self.a.mat("Frayed warp", rgb="625c51")
        self.lining = self.a.mat("Lining", rgb="15151a")
        self.cord = self.a.mat("Lanyard", rgb="25262b")
        self.metal = self.a.mat("Clasp", rgb="968e89", rough=0.5, metal=0.55)
        self.button = self.a.mat("Fasteners", rgb="1c1c21", rough=0.7)
        mat = len(self.a.doc["materials"])
        self.loft(0, 1, (0, 768), mat)
        for j, s in enumerate([1, -1]):
            self.loft(1, s, (768 + 256 * j, 1024 + 256 * j), mat)
            self.loft(2, s, (1280 + 384 * j, 1664 + 384 * j), mat)
        self.a.mat(f"X{i:02} Weathered fabric", self.cloth, detail=2)
        self.trim_work(mat)
        self.extremities()
