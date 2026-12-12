"""Landmark-registered close-up projections, relief, hair and articulated details."""

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import minimum_filter, distance_transform_edt
from core import smooth, tubes, sample, grid, cv2, vertex_normals
from loop import loop_subdivide
from tailor import VIEWS

# left/right eye, tip of nose, mouth centre, chin, crown, left/right
# cheek limits at the eye line, roll from the eye baseline. X03 landmarks
# are the boundaries of the smooth inset instead of ocular landmarks.
MARKS = {
    "patroller": ((707, 214), (796, 202), (755, 248), (788, 321), (790, 385), (757, 7), 680, 862),
    "roam": ((808, 140), (911, 141), (893, 186), (898, 245), (906, 315), (833, 8), 746, 939),
    "corridor": ((707, 189), (781, 189), (745, 231), (743, 270), (737, 320), (749, 5), 665, 835),
    "teacher": ((694, 238), (801, 212), (748, 314), (784, 367), (799, 435), (765, 3), 664, 901),
    "person": ((755, 259), (876, 246), (832, 323), (833, 373), (838, 429), (807, 6), 710, 905),
    "perimeter": ((771, 249), (852, 230), (821, 290), (834, 332), (834, 367), (796, 75), 736, 901),
    "x07": ((729, 170), (766, 167), (748, 191), (750, 210), (749, 228), (746, 85), 715, 784),
    "x07b": ((831, 179), (861, 179), (847, 199), (847, 212), (847, 232), (847, 112), 821, 879),
    "mouthless": ((133, 112), (205, 111), (167, 160), (168, 195), (169, 226), (165, 0), 100, 234),
    "wide": ((451, 124), (526, 121), (493, 172), (495, 201), (495, 238), (493, 0), 420, 558),
    "offset": ((775, 117), (849, 116), (811, 169), (815, 198), (816, 231), (816, 0), 743, 884),
}
MARKS["sit"] = MARKS["person"]
# Change in cheek span, chin width, brow ridge depth, nose projection (mm).
SCULPT = {
    "patroller": (1.04, 1.08, 5, 2),
    "roam": (0.98, 1.02, 4, 3),
    "corridor": (0.96, 0.93, 0, 0),
    "teacher": (1.045, 1.13, 4, 5),
    "person": (0.97, 0.91, 2, 0.5),
    "perimeter": (1.06, 1.14, 5, 4),
    "x07": (0.95, 0.89, 1, 2),
    "x07b": (0.93, 0.92, 3, 1),
    "mouthless": (0.984, 0.95, 1, 0),
    "wide": (1.03, 1.045, 3, 1.5),
    "offset": (0.98, 1.04, 1.4, 1.2),
}
SCULPT["sit"] = SCULPT["person"]


def portrait_texture(a):
    # Rectify the tilted close-ups in a piecewise anatomical frame. A simple
    # planar homography would leave the nose and the far eye misregistered.
    left, right, nose, lip, chin, top, lo, hi = MARKS[a.role]
    line = (np.array(left) + np.array(right)) * 0.5
    pitch = (right[1] - left[1]) / (right[0] - left[0])
    keys = [-130, -63, 0, 44, 76, 121]
    mid = np.array([top, 0.53 * np.array(top) + 0.47 * line, line, nose, lip, chin])
    h, w = 1024, 768
    y, x = np.mgrid[-147 : 191 : complex(h), -113 : 113 : complex(w)].astype("f")
    cx, cy = np.moveaxis(PchipInterpolator(keys, mid)(np.clip(y, -130, 121)), -1, 0)
    half = (right[0] - left[0]) * 0.5
    spread = np.interp(y, keys, [1.27, 1.12, 1, 0.96, 0.96, 0.94])
    width = np.where(x < 0, line[0] - lo, hi - line[0])
    delta = np.sign(x) * (
        np.minimum(abs(x), 32) / 32 * half + np.maximum(abs(x) - 32, 0) / 38 * (width - half)
    )
    delta *= spread
    u = cx + delta
    v = cy + pitch * delta
    skin = sample(a.image, u, v)
    # Sample unoccluded cheek and jaw skin on the near side of each
    # close-up. A two-axis warp avoids repeating one scan line behind
    # the ears or projecting the lips down the length of the neck.
    patches = {
        "patroller": (748, 140, 25, 27),
        "roam": (805, 191, 16, 22),
        "corridor": (753, 203, 28, 39),
        "teacher": (869, 303, 19, 26),
        "person": (765, 315, 18, 21),
        "sit": (765, 315, 18, 21),
        "perimeter": (865, 275, 15, 13),
        "x07": (736, 193, 6, 8),
        "x07b": (838, 194, 5, 6),
        "mouthless": (169, 251, 23, 13),
        "wide": (496, 257, 24, 14),
        "offset": (814, 254, 22, 16),
    }
    u0, v0, uw, vh = patches[a.role]
    du = np.sin(0.052 * x + 0.29 * np.sin(y * 0.023))
    dv = np.sin(0.039 * y + 0.31 * np.sin(x * 0.059))
    band = sample(a.image, u0 + du * uw, v0 + dv * vh)
    if a.item == 3:
        # On X03 the charcoal inset ends against a pale nape.
        neck = sample(a.image, 844 + du * 11, 279 + dv * 14)
        edge = smooth(105, 136, y)[..., None]
        band = np.uint8(band * (1 - edge) + neck * edge)
    if a.item == 8:
        # Use the entire available width at the base of the neck.
        # The top row of the sheet contains three separate shirt collars.
        neck = sample(a.image, u0 + np.clip(.42 * x, -27, 27), v0 + np.clip(.49 * (y - 139), -12, 14))
        edge = smooth(105, 132, y)[..., None]
        band = np.uint8(band * (1 - edge) + neck * edge)
    band = cv2.GaussianBlur(band, (7, 7), 1.5)
    # Occlusion under the jaw, behind the ears and at the hairline.
    shadow = 1 - 0.24 * np.exp(-((y - 121) / 19)**2) - 0.21 * smooth(52, 99, abs(x))
    if a.item != 8:
        shadow -= 0.22 * smooth(45, 79, abs(x)) * smooth(-2, 45, y)
    band = np.uint8(band * shadow[..., None])
    if a.item in (4, 8):
        # At this yaw the far cheek runs into the background or collar.
        # Reuse the visible opposite cheek outside the mouth and brow.
        blend = (smooth(22, 45, -x) * smooth(18, 39, y))[..., None]
        skin = np.uint8(skin * (1 - blend) + skin[:, ::-1] * blend)
        if a.item == 8:
            blend = (smooth(39, 65, abs(x)) * smooth(48, 81, y))[..., None]
            skin = np.uint8(skin * (1 - blend) + band * blend)
    if a.item == 1:
        band = np.uint8(band * 0.58)
    fade = smooth(54, 75, abs(x)) + smooth(99, 121, y)
    if a.item == 6:
        # The wall occludes the near jaw in the lower part of this panel.
        fade += smooth(64, 93, y) * smooth(27, 50, x)
    fade = np.clip(fade, 0, 1)[..., None]
    skin = np.uint8(skin * (1 - fade) + band * fade)
    if a.item == 4:
        # Remove the photographed rims before fitting the physical pair.
        mask = np.zeros((h, w), np.uint8)
        for centre, axes, rot in [((679, 288), (41, 23), -6), ((785, 261), (48, 26), -15)]:
            co, si = np.cos(np.radians(rot)), np.sin(np.radians(rot))
            dx, dy = u - centre[0], v - centre[1]
            r = ((co * dx + si * dy) / axes[0]) ** 2 + ((-si * dx + co * dy) / axes[1]) ** 2
            mask[abs(r - 1) < 0.24] = 255
        mask[(u > 709) & (u < 747) & (abs(v - 270 + 0.23 * (u - 722)) < 4)] = 255
        mask[(u > 829) & (abs(v - 239 + 0.87 * (u - 833)) < 4)] = 255
        skin = cv2.inpaint(skin, mask, 5, cv2.INPAINT_TELEA)
    # On the near-profile X02 the second eye and jaw are hidden beyond
    # the outline. Use the opposite temple, retaining the visible grin.
    if a.item == 2:
        mix = (smooth(16, 30, x) * (1 - smooth(35, 60, y)) + smooth(930, 944, u)).clip(0, 1)[..., None]
        skin = np.uint8((1 - mix) * skin + mix * skin[:, ::-1])
    if a.item == 3:
        skin = np.uint8(skin * 0.93)
    if a.role in ("wide", "roam", "x07b", "person", "sit", "teacher", "perimeter"):
        # Leave the lip edge intact. Teeth are individual crowns, so the
        # photographed row is removed to prevent a double set in profile.
        zone = smooth(42, 28, abs(x)) * smooth(15, 9, abs(y - 75))
        zone = zone[..., None]
        skin = np.uint8(skin * (1 - zone) + cv2.GaussianBlur(skin, (33, 33), 8) * zone * 0.70)
    # Bake a matte diffuse surface. Hair roots under the moving lock
    # geometry are dark enough to read as hair at oblique angles.
    hairline = {1: -69, 2: -43, 3: -53, 4: -82, 5: -73, 6: -54, 7: -66, 8: -81}[a.item]
    edge = hairline + 85 * smooth(39, 91, abs(x)) + 6 * np.sin(0.30 * x)
    hair = smooth(edge + 11, edge - 6, y)
    skin = np.uint8(skin * (1 - 0.62 * hair[..., None]))
    band = np.uint8(band * (1 - 0.64 * smooth(46, 12, y)[..., None]))
    pigment = {1: .73, 2: .76, 3: .83, 4: .95, 5: .97, 6: .85, 7: (.87 if a.role == "x07" else .84), 8: .93}[a.item]
    return np.uint8(np.clip(np.hstack([skin, cv2.resize(band, (256, h))]) * pigment, 0, 255))


class Head:
    def __init__(self, a):
        self.a = a
        self.i = a.item
        self.m = 0 if a.close else 1

        self.k = a.lm["anatomy_scale"]
        self.eye = a.lm["eye_midpoint"][1]
        self.lip = a.lm["lip_midpoint"][1]
        self.rng = np.random.default_rng(725 + self.i)
        self.mask = portrait_texture(a)
        self.face_mat = a.mat("X%02d Fractured ash skin" % self.i, self.mask, detail=1)
        self.dry = a.mat("Lifted edges", rgb="453a34", rough=0.98)
        self.dark = a.mat("Fissure bed", rgb="160f11")
        self.hairshade = a.mat("Damp strands", rgb="090a0d", rough=0.89)
        self.highlight = a.mat("Stray hairs", rgb="15151c", rough=0.79)

    def uv(self, p):
        x, y, z = p.T
        d = (self.eye - y) / (self.eye - self.lip) * 76
        # Let U open up past the zygoma so the ear has its own span.
        x = x + np.tanh(x / .023) * smooth(-0.071, 0.029, z) * np.maximum(0, 0.106 * self.k - abs(x))
        d = np.where(y < -0.072, 113 + (-0.072 - y) * 665, d)
        return np.column_stack([(0.5 - x / (0.226 * self.k)) * 0.75, (d + 147) / 338]).clip(
            [0.004, 0.004], [0.746, 0.996]
        )

    def depth(self, x, y):
        return cv2.remap(
            self.zbuf,
            np.float32((np.asarray(x) + 0.128) * 2500),
            np.float32((0.176 - np.asarray(y)) * 2500),
            cv2.INTER_LINEAR,
        ).reshape(np.shape(x))

    def face(self):
        a = self.a
        base = a.parts[0 if a.close else (5 if self.i in [1, 2] else 4)]
        p = base["POSITION"].astype(float)
        t = base["indices"].astype(int)
        if a.close:
            p, t, _ = loop_subdivide(p, t)
        if not a.close:
            # Taper the donor collar flange. A tapered neck tucks behind
            # the new lapels even when the head turns independently.
            p[:, 0] *= 1 - 0.48 * smooth(-0.068, -0.141, p[:, 1])
            p[:, 2] *= 1 - 0.22 * smooth(-0.074, -0.139, p[:, 1])
        wide, chin, brow, nose = SCULPT[a.role]
        x, y, z = p.T
        front = smooth(0.025, -0.037, z)
        jaw = smooth(0.017, -0.063, y)
        wings = np.exp(-(((abs(x) - 0.055) / 0.029) ** 2))
        x *= 1 + front * wings * ((wide - 1) * (1 - jaw) + (chin - 1) * jaw)
        z -= front * (
            0.001
            * brow
            * np.exp(-(((y - self.eye - 0.013 - abs(x) * 0.115) / 0.013) ** 2) - (x / 0.065) ** 4)
            + 0.001 * nose * np.exp(-(((y - 0.005) / 0.022) ** 2) - (x / 0.019) ** 2)
        )
        if self.i == 4:
            z -= 0.003 * np.exp(-(((y + 0.049) / 0.035) ** 2) - (x / 0.043) ** 2) * front
        if self.i == 6:
            z -= 0.003 * np.exp(-(((y - 0.018) / 0.02) ** 2) - ((abs(x) - 0.052) / 0.02) ** 2) * front
        # Changes in the cheek plane must carry the wound bed, not just
        # its painted shadow. Leave the lid margins and tooth line in place.
        hollow, ridge, tilt = {
            "patroller": (.0037,.0028,-.18), "roam": (.0049,.0041,.25),
            "corridor": (.0018,.0014,.09), "teacher": (.0032,.0036,-.13),
            "person": (.0022,.0026,.17), "sit": (.0022,.0026,.17),
            "perimeter": (.0042,.0032,.10), "x07": (.0018,.0020,-.06),
            "x07b": (.0038,.0025,-.18), "wide": (.0032,.0027,.11),
            "offset": (.0045,.0042,-.39), "mouthless": (.0027,.0024,.07),
        }[a.role]
        arch = self.eye - .022 + tilt*x + .11*abs(x)
        cheek = np.exp(-((abs(x)-.052)/.022)**2)
        z += front*cheek*(hollow*np.exp(-((y-arch+.032)/.022)**2)
                          -ridge*np.exp(-((y-arch)/.013)**2))
        if a.role == 'mouthless':
            # Rounded continuation into the chin instead of a flat seal.
            z -= front*.0021*np.exp(-((y+.066)/.017)**2-(x/.036)**2)
        # Keep the scalp underneath the custom cap at the parting and sides.
        scalp = smooth(0.087, 0.135, y)
        x *= 1 - 0.08 * scalp
        z *= 1 - 0.09 * scalp
        y -= 0.009 * scalp
        if a.role == "offset":
            y += 0.003 * smooth(0.006, -0.036, x) * smooth(0.010, 0.037, y) * front
        # Lift the upper lip at the smirk, hollow the cheeks.
        if a.role in ("roam", "wide", "x07b", "person", "sit"):
            y += (
                front
                * np.exp(-(((y - self.lip) / 0.022) ** 2))
                * (0.006 * (x / 0.044) ** 2 - 0.004 * x / 0.04)
                * np.exp(-((x / 0.055) ** 6))
            )
            z += 0.0035 * front * np.exp(-(((y + 0.019) / 0.026) ** 2) - ((abs(x) - 0.053) / 0.014) ** 2)
        if a.role == "corridor":
            z -= front * 0.0035 * np.exp(-(((y - self.eye + 0.044) / 0.086) ** 2) - (x / 0.052) ** 2)
        # Height-mapped scales are attached to the cheek rather than drawn in
        # screen space. Keep ocular margins and the lip opening stationary.
        l = cv2.cvtColor(self.mask, cv2.COLOR_BGR2GRAY).astype("f")
        tone = cv2.GaussianBlur(l, (7, 7), 1.5) - cv2.GaussianBlur(l, (31, 31), 7.0)
        u, v = (self.uv(p) * 1023).astype(int).T
        quiet = smooth(0.008, 0.018, abs(y - self.lip)) * smooth(0.009, 0.019, abs(y - self.eye))
        z -= quiet * front * np.clip(tone[v, u] * 0.000067, -0.0013, 0.0013)
        if self.i == 3 or a.role == "mouthless":
            # Close the inset on a continuous oval. The annulus returns
            # beneath the surrounding cheek so no rectangular border can
            # project past the jaw or bridge the chin to the neck.
            cy = 0.011 if self.i == 3 else -0.036
            rx, ry = (0.066, 0.077) if self.i == 3 else (0.044, 0.028)
            cen = p[t].mean(1)
            r = (cen[:, 0] / rx) ** 2 + ((cen[:, 1] - cy) / ry) ** 2
            t = t[~((r < 0.64) & (cen[:, 2] < -0.04))]
            rho, angle = np.mgrid[0.0001:1:20j, -np.pi : np.pi : 65j]
            yv = cy + ry * rho * np.sin(angle)
            xv = rx * rho * np.cos(angle) * (1 - 0.20 * smooth(-0.015, -0.072, yv))
            zv = -0.102 * self.k + 0.021 * (xv / 0.064) ** 2 + 0.009 * ((yv - 0.023) / 0.105) ** 2
            zv -= 0.003 * (1 - rho * rho)
            zv += 0.016 * smooth(0.83, 1, rho)
            cover = np.stack([xv, yv, zv], -1).reshape(-1, 3)
            t = np.vstack([t, grid(*yv.shape) + len(p)])
            p = np.vstack([p, cover])
        # A depth raster is also the attachment field for spectacle rims,
        # frayed edges, teeth and cheek fissures.
        zbuf = np.full((1120, 640), 0.3, "f")
        keep = (p[:, 0] > -0.127) & (p[:, 0] < 0.127) & (p[:, 1] < 0.175)
        u, v = ((p[keep, :2] * [1, -1] + [0.128, 0.176]) * 2500).astype(int).T
        np.minimum.at(zbuf, (v, u), p[keep, 2])
        zbuf = minimum_filter(zbuf, size=7)
        ix = distance_transform_edt(zbuf > 0.25, return_distances=False, return_indices=True)
        self.zbuf = cv2.GaussianBlur(zbuf[tuple(ix)], (23, 23), 5)
        side = p[t, 2].mean(1) > 0.025
        n = vertex_normals(p, t)
        self.a.add(self.m, p, t[~side], self.face_mat, self.uv(p), normals=n)
        theta = np.arctan2(p[:, 0], p[:, 2])
        back_uv = np.column_stack([0.875 + theta * 0.082, self.uv(p)[:, 1]]).clip(
            [0.754, 0.01], [0.996, 0.99]
        )
        self.a.add(self.m, p, t[side], self.face_mat, back_uv, normals=n)

    def eyes(self):
        a = self.a
        eye_parts = [q for q in a.parts if q["material"] in ("Sunken iris", "Opaque cloudy cornea")]
        if not eye_parts:
            return
        mat = a.mat("X%02d Opaque cloudy cornea" % self.i, self.mask[:, :768], rough=0.55)
        for j, q in enumerate(eye_parts):
            centre = np.array(a.doc["nodes"][5 + j]["translation"]) if a.close else np.zeros(3)
            p = q["POSITION"].astype(float) + centre
            if a.role == "offset" and j == 0:
                p[:, 1] += 0.0024
            uv = self.uv(p)
            uv[:, 0] /= 0.75
            a.add(("EyeL" if j == 0 else "EyeR") if a.close else self.m, p - centre, q["indices"], mat, uv)

    def mouth(self):
        a = self.a
        if a.role in ("mouthless", "corridor", "x07"):
            return
        span, arch, cant = a.lm["lip_profile"]
        span *= self.k
        if a.role == "x07b":
            span = 0.039
            arch = 0.012
            cant = 0.002
        if a.role in ("offset", "perimeter"):
            span *= 0.91

        def seam(t):
            return self.lip + self.k * (arch * t * t + cant * t)

        def arch_z(x, y):
            # The depth field has no reliable samples inside the aperture.
            # Use the same unbroken dental arch on both sides of that gap.
            if a.role == "wide":
                return -0.099 + 0.023 * (x / 0.043) ** 2
            if a.role == "offset":
                return -0.093 + 0.013 * (x / 0.030) ** 2
            return self.depth(x, y)

        h = 0.009 if a.role in ("wide", "roam", "x07b") else 0.0045
        if a.role in ('wide','x07b'):
            h *= .79
        t, k = np.mgrid[-1:1:41j, -1:1:8j]
        x = span * t
        y = seam(t) + k * h * np.sqrt(np.clip(1 - t * t, 0, 1))
        z = arch_z(x, y) - 0.0018
        p = np.stack([x, y, z], -1).reshape(-1, 3)
        self.a.add(self.m, p, grid(*y.shape), self.dark)
        if a.role == "wide":
            # A deep inner wall follows the jaw through the opening action.
            u, v = np.mgrid[-1:1:29j, -1:1:18j]
            xx = u * span
            yy = seam(u) + 0.016 * v * np.sqrt(np.maximum(0.02, 1 - u**2))
            zz = -0.090 + 0.025 * u**2 + 0.007 * v**2
            p = np.stack([xx, yy, zz], -1).reshape(-1, 3)
            self.a.add(self.m, p, grid(*yy.shape), self.dark)
        # Separate enamel crowns around a curved dental arch. X02 and X08
        # expose dedicated mesh handles to the animation and lighting code.
        enamel = {2: "3e3425", 4: "413d37", 7: "37332b", 8: "463e37"}.get(self.i, "4a4136")
        pmat = a.mat("Damp enamel", rgb=enamel, rough=0.78)
        mesh = "Enamel" if self.i == 2 else "Mouth" if a.close else self.m
        for tooth, pos in enumerate(np.linspace(-0.78, 0.78, 10)):
            a0, b0 = np.mgrid[-np.pi * 0.5 : np.pi * 0.5 : 7j, 0 : np.pi * 2 : 11j]
            width = span*(.088 + .006*np.sin(tooth*2.4) - .008*abs(pos))
            factor = np.sqrt(1 - pos**2)
            length = h * (0.63 + 0.14 * np.sin(2.6 * tooth)) * factor
            if a.role == "wide":
                # The raised side of the grin exposes more of the uneven
                # crowns, with two shorter, recessed incisors opposite it.
                length *= 0.87 - .23 * pos
                if tooth in (4, 7):
                    length *= .69
            # Break the picket-fence edge. Each incisor changes tilt and
            # crown height, the outer teeth recede into the corner shadow.
            c = np.cos(a0) ** .53
            x = span * pos + width * c * np.cos(b0)
            y = seam(x / span) + length * (0.38 + np.sin(a0))
            y += .00053*np.sin(4.1*tooth) + (x-span*pos)*(.12+.1*np.sin(tooth))
            if a.role in ('wide','roam','x07b'):
                y -= .0011*(.72+np.sin(3.5*tooth))
                x += .00041*np.sin(a0)*np.cos(tooth)
            z = arch_z(x,y) - .0032 - .00155*c*np.sin(b0) + .0014*pos**2
            p = np.stack([x, y, z], -1).reshape(-1, 3)
            a.add(mesh, p, grid(*x.shape), pmat)
        # Lip edge, with albedo projected independently of the enamel.
        for sign in (-1, 1):
            x = np.linspace(-span, span, 48)
            y = seam(x / span) + sign * h * np.sqrt(1 - (x / span) ** 2)
            z = arch_z(x,y) - .0027
            lip = np.sqrt(np.maximum(.0,1-(x/span)**2))
            roll = (.00089 + .0015*lip) * (.93 if sign>0 else 1.07)
            z -= .00085*lip
            y += sign*.00056*lip*np.cos(x*92)
            p,t=tubes([np.stack([x,y,z],-1)],roll,7)
            a.add(self.m, p, t, self.face_mat, self.uv(p))

    def cracks(self):
        # Trace major split directions from each panel. Secondary branches
        # rise above the surface and terminate at sub-millimetre points.
        rows = {
            1: [(-0.055, 0.080, 0.023), (0.036, 0.112, 0.065)],
            2: [(0.043, 0.037, -0.046), (0.024, 0.021, -0.041), (-0.049, 0.066, 0.016)],
            3: [(0.052, 0.095, 0.052), (-0.017, 0.111, 0.055), (-0.041, 0.081, 0.045)],
            4: [(-0.051, 0.018, -0.041), (-0.027, -0.004, -0.059)],
            5: [(0.046, 0.023, -0.041), (-0.026, 0.085, 0.032)],
            6: [(0.019, 0.115, 0.062), (-0.045, 0.024, -0.040)],
            7: [(0.041, 0.022, -0.034), (-0.024, 0.076, 0.049)],
            8: [(0.043, 0.025, -0.046), (-0.047, 0.027, -0.035), (0.017, 0.104, 0.056)],
        }[self.i]
        if self.a.role == "offset":
            rows = [(-0.047, 0.032, -0.039), (-0.034, 0.018, -0.040), (0.025, 0.109, 0.061)]
        for x0, y0, y1 in rows:
            f = np.linspace(0, 1, 17)
            x = x0 + 0.004 * np.sin(f * 9) + self.rng.normal(0, 0.0016, len(f))
            y = y0 + f * (y1 - y0)
            z = self.depth(x, y) - 0.00095
            path = np.stack([x, y, z], 1)
            p, t = tubes([path], 0.00018 + 0.00037 * np.sin(f * np.pi), 4)
            self.a.add(self.m, p, t, self.dark)
            for j in [3, 9, 12]:
                xy = path[j : j + 4, :2].copy()
                xy[:, 0] += np.linspace(0.0001, 0.006, 4)
                zz = self.depth(*xy.T) - np.array([0.0003, 0.0018, 0.0023, 0.0001])
                flap = np.stack([path[j : j + 4], np.column_stack([xy, zz])], 1).reshape(-1, 3)
                self.a.add(self.m, flap, grid(4, 2), self.face_mat, self.uv(flap))

    def glasses(self):
        if self.i != 4:
            return
        metal = self.a.mat("Wire frame", rgb="37383c", metal=0.8, rough=0.32)
        lenses = self.a.mat("Clouded spectacle glass", rgb="9eabb9", rough=0.36, opacity=0.15)
        for s in (-1, 1):
            t = np.linspace(0, np.pi * 2, 49)
            x = s * 0.031 + np.sign(np.cos(t)) * abs(np.cos(t)) ** 0.72 * 0.027
            y = 0.021 + np.sign(np.sin(t)) * abs(np.sin(t)) ** 0.79 * 0.014 - 0.055 * x
            z = -0.126 + 5 * x * x
            rim = np.stack([x, y, z], 1)
            p, f = tubes([rim], 0.00105, 7)
            self.a.add(self.m, p, f, metal)
            glass = np.vstack([rim, np.mean(rim, 0) - [0, 0, 0.004]])
            tris = np.array([[49, j, j + 1] for j in range(48)])
            self.a.add(self.m, glass, tris, lenses)
            arm = np.array(
                [
                    [s * 0.057, 0.023, -0.109],
                    [s * 0.065, 0.030, -0.096],
                    [s * 0.076, 0.048, -0.018],
                    [s * 0.080, 0.042, 0.016],
                    [s * 0.080, 0.031, 0.019],
                ]
            )
            p, f = tubes([arm], 0.00147, 6)
            self.a.add(self.m, p, f, metal)
        p, f = tubes([[[-0.005, 0.024, -0.126], [0, 0.026, -0.127], [0.005, 0.024, -0.126]]], 0.00136)
        self.a.add(self.m, p, f, metal)

    def gauze(self):
        if self.i != 1:
            return
        # Angular strips hug the cheeks around to the nape. The upper and
        # lower selvedges part over one side of the teeth.
        for j, (level, width, slope) in enumerate(
            [(0.009, 0.038, 0.009), (-0.020, 0.031, -0.023), (-0.055, 0.035, 0.009), (-0.073, 0.029, -0.016)]
        ):
            f, theta = np.mgrid[-1:1:10j, -np.pi : np.pi : 91j]
            x = 0.085 * np.sin(theta)
            y = level + slope * np.sin(theta) + 0.018 * (1 - np.cos(theta)) + f * width * 0.5
            y += 0.0016 * np.sin(11 * theta + j) + 0.00074 * np.cos(26 * theta)
            z = -0.006 - 0.113 * np.cos(theta)
            blend = smooth(0.1, 0.6, np.cos(theta))
            z = z * (1 - blend) + np.minimum(z, self.depth(x, y) - 0.005) * blend
            z -= blend * (0.0018 * j + 0.0025 * np.cos(f * 2))
            pos = np.stack([x, y, z], -1)
            if j == 3:
                pos[:, :, 0] *= 0.91
                pos[:, :, 2] += np.maximum(0, -f) * 0.014 * blend
                pos[:, :, 1] += np.maximum(0, -f) * 0.004
            p = pos.reshape(-1, 3)
            t = grid(*x.shape)
            cx, cy, cz = p[t].mean(1).T
            cut = ((cx + 0.011) / 0.022) ** 2 + ((cy - self.lip - 0.30 * cx) / 0.008) ** 2 < 1
            uv = self.uv(p)
            sel = smooth(-0.074, -0.033, p[:, 2])
            uv[:, 0] = uv[:, 0] * (1 - sel) + (0.40 + 0.16 * np.sin(theta.ravel() * 3)) * sel
            uv[:, 1] = uv[:, 1] * (1 - sel) + (0.62 + 0.033 * f.ravel()) * sel
            self.a.add(self.m, p, t[~(cut & (cz < -0.07))], self.face_mat, uv)
            for edge in (pos[0], pos[-1]):
                pts, tris = tubes([edge], 0.00086, 5)
                self.a.add(self.m, pts, tris, self.face_mat, self.uv(pts))
                loose = edge[self.rng.integers(29, 62, size=14)]
                tail = loose + self.rng.uniform([-0.006, -0.018, -0.006], [0.006, -0.002, 0.002], loose.shape)
                mid = (loose + tail) * 0.5 + self.rng.normal(0, 0.0012, tail.shape)
                pts, tris = tubes(np.stack([loose, mid, tail], 1), [0.00039, 0.00026, 0.00009], 4)
                self.a.add(self.m, pts, tris, self.dry)

    def hair(self):
        a = self.a
        i = self.i
        k = self.k
        crop = {
            1: (658, 12, 898, 92),
            2: (742, 8, 933, 75),
            3: (658, 18, 849, 89),
            4: (619, 9, 711, 92),
            5: (700, 13, 938, 141),
            6: (723, 100, 854, 148),
            7: (715, 113, 730, 174),
            8: (53, 6, 110, 102),
        }[i]
        if i == 8:
            off = {"mouthless": 0, "wide": 320, "offset": 640}[a.role]
            crop = (crop[0] + off, 6, crop[2] + off, 109)
        top = a.height - a.pivot[1] if not a.close else 0.161
        long = i in [5, 7, 8]
        line = {1: 0.114, 2: 0.075, 3: 0.107, 4: 0.117, 5: 0.113, 6: 0.105, 7: 0.109, 8: 0.104}[i]
        base = 0.051 * k
        rx = k * (0.09 if i in [2, 3, 6, 8] else 0.085)
        rz = k * 0.114

        def shell(t, theta, extra=0):
            # Angle-dependent hairline. The parting and temples terminate
            # at different heights and the nape runs behind both ears.
            front = smooth(0.06, 0.85, np.cos(theta))
            end = (-0.041 + 0.057 * smooth(-1, 0.1, np.cos(theta))) * (1 - front) + (
                line + 0.008 * np.cos(5 * theta + 0.9)
            ) * front
            end += 0.023 * np.exp(-(((abs(theta) - 1.53) / 0.22) ** 2))
            if long:
                end -= .026 * np.exp(-(((abs(theta) - 1.09) / .39) ** 2))
            if i == 2:
                # Open the swept part on the brow. Short broken clumps cross it.
                end += front * (0.044 - 0.012 * np.sin(4 * theta + 0.5) + 0.008 * np.sin(13 * theta))
            if i == 5:
                end += front * (0.014 * np.exp(-((theta / 0.30) ** 2)) - 0.012)
            arc = np.arccos(np.clip((end - base) / (top - base), -0.97, 0.94))
            phi = arc * t
            ripple = 0.0017 * np.sin(23 * theta + 2.5 * t) + 0.0014 * np.cos(12 * theta - 5 * t)
            if i == 2:
                ripple += 0.0035 * np.sin(9 * theta - 4 * t) + 0.003 * np.cos(7 * theta + 2.3 * t)
            r = (1 + ripple / rx) * np.sin(phi)
            # Displace the part and break up the formerly level crown.
            root = {1: .014, 2: -.013, 3: .011, 4: -.020, 5: .005, 6: -.015, 7: .009, 8: .005}[i]
            xx = (rx + extra) * r * np.sin(theta) + root * (1 - t)**2
            yy = base + (top - base) * np.cos(phi) - 0.001 * t
            yy += extra * np.cos(phi) * smooth(.11, .64, phi)
            yy -= (0.004 + 0.0026 * np.sin(9 * theta - t*7) + .0014 * np.cos(14*theta + t)) * np.sin(np.pi*t)**2
            yy -= 0.004 * (1 + np.cos(theta * 4 + 0.4)) * np.sin(phi) ** 2
            zz = 0.005 - (rz + extra) * r * np.cos(theta)
            return np.stack([xx, yy, zz], -1)

        t, angle = np.mgrid[0.001:1:25j, -np.pi : np.pi : 73j]
        p = shell(t, angle)
        uv = np.stack([(angle / np.pi + 1) * 0.5, t], -1)
        f, theta = np.mgrid[0:1:384j, -np.pi : np.pi : 768j]
        x0, y0, x1, y1 = crop
        pic = sample(
            a.image, x0 + (x1 - x0) * (0.5 - 0.45 * np.sin(theta * 2.3 - 0.33 * f)), y0 + (y1 - y0) * f
        )
        pic = np.clip(pic.astype("f"), 0, 84)
        if i < 7:
            _, crown, floor, side, back, bt, bb = VIEWS[i]
            x, y, z = np.moveaxis(shell(f, theta), -1, 0)
            u = back + np.clip(x * (bb - bt) / a.height, -23, 23)
            v = bt + np.clip((top - y) * (bb - bt) / a.height, 7, 50)
            rear = sample(a.image, u, v)
            mix = smooth(0.1, -0.65, np.cos(theta))[..., None]
            pic = pic * (1 - mix) + rear * mix
            if side:
                profile = sample(
                    a.image,
                    side + np.clip((z + a.pivot[2]) * (floor - crown) / a.height, -31, 12),
                    crown + np.clip((top - y) * (floor - crown) / a.height, 9, 41),
                )
                mix = smooth(0.4, 0.07, abs(np.cos(theta)))[..., None]
                pic = pic * (1 - mix) + profile * mix
        # Cap the rim highlights embedded in the original. The individual
        # raised bundles carry the directional reflection in the renderer.
        pic *= (1 - 0.39 * smooth(35, 72, pic.mean(2)))[..., None]
        mat = a.mat("X%02d Damp hair strands" % i, np.uint8(pic * 0.66), rough=0.92)
        a.add(1, p.reshape(-1, 3), grid(*t.shape), mat, uv.reshape(-1, 2))
        rng = self.rng
        # Interleaved tapered locks and flyaways. Flyaways use a thinner
        # radius and separate specular response, not alpha-tested planes.
        for batch, count in enumerate((112, 66)):
            start = rng.uniform(-np.pi, np.pi, (count, 1))
            end = rng.uniform(0.70, 1.11, (count, 1))
            phase = rng.uniform(0, 6.28, (count, 1))
            length = np.linspace(0, 1, 9)[None, :]
            q = 0.17 + length * (end - 0.17)
            theta = start + 0.26 * np.sin(phase + q * 3.4) + 0.13 * np.sin(q * np.pi)
            lift = (0.009 + 0.008 * np.cos(phase)) * np.sin(np.pi * length) + 0.001
            if batch == 1:
                lift += 0.008 * np.sin(9 * length + phase)
            paths = shell(q, theta, lift)
            paths[:, :, 1] -= 0.004 * np.sin(phase * 2 + length * 6)
            paths[:, :, 1] = np.minimum(
                paths[:, :, 1], top - 0.0019 - 0.002 * (1 + np.sin(phase + length * 4))
            )
            paths[:, -2:, 1] -= rng.uniform(0.002, 0.026, (count, 1)) * [0.27, 1]
            radius = (0.00089 if batch == 0 else 0.00029) * (0.07 + np.sin(np.pi * length) ** 0.46)
            pts, tri = tubes(paths, radius, 4)
            a.add(1, pts, tri, self.hairshade if batch == 0 else self.highlight)
        # Layer clumped locks under the thin flyaways. Keep the swept part
        # offset on the short styles and centred on the tied-back styles.
        for side_view in (-1, 1):
            count = {1: 25, 2: 29, 3: 26, 4: 26, 5: 23, 6: 24, 7: 20, 8: 31}[i]
            t = np.linspace(0, 1, 13)[None, :]
            side = side_view
            offset = {1: 0.27, 2: -0.03, 3: 0.08, 4: -0.35, 5: 0.03, 6: -0.06, 7: 0.02, 8: 0.05}[i]
            start = offset + rng.uniform(-0.20, 0.20, (count, 1))
            width = rng.uniform(0.25 if i == 2 else 0.48, 1.87, (count, 1))
            sweep = width * side * np.sin(t * np.pi * 0.57)
            angle = start + sweep + rng.uniform(-0.27, 0.27, (count, 1)) * t**2
            if i == 2:
                angle += 0.12 * np.sin(10 * t + start * 9)
            v = 0.19 + t * 0.86
            spread = rng.uniform(0.004, 0.010 if long else 0.019, (count, 1))
            path = shell(v, angle, 0.002 + spread * np.sin(t * 2.55))
            length = {1: .042, 2: .075, 3: .069, 4: .043, 5: .089, 6: .055, 7: .080, 8: .122}[i]
            fall = rng.uniform(0.008, length, (count, 1))
            path[:, :, 1] -= fall * t**2.8
            # Draw damp locks away from the optical centres. Shorter on
            # the tied-back students, broken and asymmetric on the coats.
            clear = {1:.013,2:.006,3:.004,4:.014,5:.021,6:.009,7:.014,8:.028}[i]
            at_face=smooth(.012,-.055,path[:,:,2])*smooth(.11,.031,path[:,:,1])
            path[:,:,0]+=side*clear*at_face*t
            path[:,:,1]+=clear*.58*at_face*t
            # Keep each raised lock inside the original character height.
            path[:, :, 1] = np.minimum(path[:, :, 1], top - 0.004 - 0.0015 * np.sin(6 * t + start))
            path[:, :, 2] -= 0.012 * t * np.cos(angle)
            radius = rng.uniform(0.0011, 0.0037, (count, 1)) * (0.02 + (1 - t)**0.6)
            pts, tri = tubes(path, radius, 5)
            a.add(1, pts, tri, self.hairshade)
        # Wisps arch above the brow and droop in front of the cheek or ear.
        for b in range(2):
            n = 18 if b == 0 else 14
            sign = rng.choice([-1.0, 1.0], (n, 1))
            x0 = rng.uniform(-0.01, 0.048, (n, 1)) * sign
            x1 = rng.uniform(0.028, 0.082, (n, 1)) * sign
            if long:
                x1 = rng.uniform(0.048, 0.084, (n, 1)) * sign
            elif i == 2:
                x1 = rng.uniform(-0.04, 0.076, (n, 1)) * sign
            yy = rng.uniform(-0.048, 0.055, (n, 1)) if long else rng.uniform(0.012, 0.087, (n, 1))
            if a.role == "x07b":
                # Longer soaked fringe trapped between the brow and the glass.
                x1 *= .80
                yy -= .016
            if i == 4:
                yy += 0.022
            t = np.linspace(0, 1, 11)[None, :]
            x = x0 + (x1 - x0) * t + 0.006 * np.sin(5 * t + rng.uniform(0, 6.28, (n, 1)))
            y = top - 0.03 - (top - 0.03 - yy) * t
            z = -0.108 * k * np.sqrt(np.clip(1 - (x / rx) ** 2, 0.04, 1)) - 0.006 + 0.047 * (1 - t) ** 5
            z += 0.004 * np.sin(t * 6 + sign)
            z = np.minimum(z, self.depth(x, y) - 0.002)
            pts, tri = tubes(
                np.stack([x, y, z], -1), (0.00124 if not b else 0.00055) * (0.06 + (1 - t) ** 0.6), 5
            )
            a.add(1, pts, tri, self.hairshade)
        if long:
            # Irregular temple locks sit in front of each ear and continue
            # below the cheek without being painted onto the jaw.
            t = np.linspace(0, 1, 12)[None, :]
            for sign in (-1, 1):
                start = rng.uniform(.45, .97, (22, 1))
                theta = sign * (start + rng.uniform(.13, .46, (22, 1)) * np.sin(t * 2.3))
                drop = rng.uniform(.023, .095 if i == 8 else .062, (22, 1))
                strands = shell(.33 + t * .67, theta, .005 + .006 * np.sin(2.7*t))
                strands[:, :, 1] -= drop * t**2
                strands[:, :, 0] += sign * .007 * np.sin(8*t + 25*drop)
                strands[:, :, 2] -= .011 * t
                radii = rng.uniform(.00056, .00186, (22, 1)) * (.03 + (1-t)**.62)
                pts, tri = tubes(strands, radii, 4)
                a.add(1, pts, tri, self.hairshade)
            u, t = np.mgrid[0:1:33j, -np.pi : np.pi : 33j]
            r = np.interp(u, [0, 0.11, 0.23, 0.59, 0.86, 1], [0.044, 0.025, 0.048, 0.046, 0.031, 0.001])
            r += 0.003 * np.sin(11 * t + 3 * u) * np.sin(u * np.pi)
            x = r * np.sin(t) + 0.013 * np.sin(u * 5)
            y = 0.052 - u * 0.286 + 0.014 * np.sin(t * 4) * u
            z = 0.087 + 0.089 * np.sin(u * 1.52) - r * 0.68 * np.cos(t)
            uv = np.stack([0.15 + 0.68 * (t + np.pi) / (np.pi * 2), u], -1).reshape(-1, 2)
            a.add(1, np.stack([x, y, z], -1).reshape(-1, 3), grid(*x.shape), mat, uv)

    def bust(self):
        if not self.a.close:
            return
        a = self.a
        # Keep the cinematic neck and shoulders detachable. Narrow the
        # collar and project only the corresponding panel below its chin.
        q = a.parts[-1]
        p = q["POSITION"].astype(float)
        x, y, z = p.T
        x *= 1 - 0.11 * np.exp(-(((y + 0.113) / 0.033) ** 2))
        z -= 0.008 * np.exp(-((x / 0.058) ** 2) - ((y + 0.185) / 0.058) ** 2)
        u, v = np.mgrid[0:1:512j, 0:1:512j]
        off = {"mouthless": 0, "wide": 320, "offset": 640}[a.role]
        pic = sample(a.image, off + 6 + v * 306, 207 + u * 114)
        mat = a.mat("X08 Weathered fabric", pic, detail=2)
        uv = np.stack([np.clip(0.5 - x / 0.301, 0.01, 0.99), np.clip((-y - 0.058) / 0.122, 0.02, 0.98)], 1)
        # The uppermost pieces are neck, not jacket. Clip their stray tips.
        visible = ~((abs(x) < 0.046) & (y > -0.118) & (z < -0.045))
        faces = q["indices"][visible[q["indices"]].all(1)]
        a.add("Bodice", p, faces, mat, uv)

    def build(self):
        self.face()
        self.eyes()
        self.mouth()
        self.cracks()
        self.glasses()
        self.gauze()
        self.hair()
        self.bust()
