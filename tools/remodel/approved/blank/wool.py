"""Purl columns, dust caught between stitches, a sunken backing and turned welt."""

import numpy as np
from pupils.shape import bell, ease
from pupils.tone import LATTICE
from scipy.ndimage import map_coordinates
from wraith import ink
from wraith.broadcloth import topstitch


def stain(pic, x, y, z, fine, mid, blot):
    # Register only the old chalk splash over the ribs. Discard the
    # baked-on shirt, seam, shadow and buttons of the former geometry.
    u = 377.6 - 1.25 * x + 0.84 * mid
    v = 976.0 - 1.62 * (y - 942.0) + 2.18 * blot
    mark = ink.sample(pic, u, v).mean(1)
    fleck = np.clip(mark - 19.8, 0.0, 64.0)
    front = ease((-z - 57.0) / 43.0) * ease((abs(x) - 26.0) / 25.0) * ease((145.0 - abs(x)) / 43.0)
    front *= ease((1364.0 - y) / 68.0) * ease((y - 973.0) / 65.0)
    fall = map_coordinates(LATTICE, [0.061 * x, 0.0095 * y, 0.065 * z], order=1, mode="grid-wrap")
    pill = ease((fine + 0.27 * mid + 0.61 * blot - 1.78) / 1.87)
    bleed = (
        bell(x, 56.0 + 0.043 * (y - 1103.0), 36.0)
        * bell(y, 1150.0, 117.0)
        * ease((fall + 0.67) / 1.42)
    )
    lint = np.clip((fall + 0.64 * mid + 0.38 * blot - 0.67), 0.0, 2.0)
    return (
        fleck * front * 1.45
        + pill * (17.0 + 6.72 * lint)
        + 2.26 * lint
        + front * bleed * (6.0 + 6.87 * lint)
    )


def jersey(d, grain, pic):
    x, y, z, nx, ny, nz, ao, lining, rim, part, u, v = d.T
    fine, mid, blot = grain
    trunk = part < 0.5
    # Stitch pitch is local to each panel. Change direction over the
    # reverse of the neck rib and the welt at the bottom of the knit.
    run = np.where(trunk, np.minimum(u - 7.0, 1090.0 - u), u)
    height = np.where(trunk, y, y - 0.15 * z)
    vneck = ease((v - 45.0) / 137.0)
    near = ease((y - 1289.0) / 88.0)
    w = 20.0 + 11.48 * near + 3.94 * (1.0 - vneck)
    seam = run - w
    turn = 1.0 - ease((v - 28.0) / 34.0)
    band = np.maximum(1.0 - ease((seam + 1.2) / 3.5), turn) * trunk
    cloth = np.where(trunk, ease((v - 905.0) / 30.0), ease((v - 421.0) / 19.0))
    cross = height * 1.28 + 0.91 * np.sin(0.054 * run + 0.081 * height) + 0.23 * mid
    yarn = run * 1.74 + 0.74 * np.sin(0.072 * height + run * 0.33) + 0.16 * mid
    twist = np.sin(yarn + 1.52 * np.cos(cross)) + 0.68 * np.cos(1.21 * yarn - 0.41 * cross)
    nap = 1.27 * twist + 3.01 * fine + 1.28 * mid + 1.41 * blot
    chalk = stain(pic, x, y, z, fine, mid, blot)
    base = np.array([21.0, 21.3, 25.4]) + (nap + chalk)[:, None]
    rib = 1.48 * height + 0.49 * np.sin(0.27 * run + 0.12 * y) + 0.064 * mid
    rib += 0.77 * bell(run, 1.0, 16.0) * bell(y, 1284.0, 233.0)
    rib = np.where(turn > 0.5, 1.21 * run + 0.4 * np.sin(0.24 * height), rib)
    seam_dark = topstitch(abs(seam), height) * ease((v - 22.0) / 17.0) * trunk
    tape = np.where(trunk, v - 38.0, v - 429.0)
    comb = 8.72 * np.cos(rib) - 2.72 * np.cos(2.0 * rib)
    base += ((comb + 2.14) * band + 0.72 * seam_dark)[:, None]
    # Raised bottom welt and cuff gathering. Break it with a thread
    # where the wrist protrudes from the lining.
    ridge = np.cos(1.17 * run + 0.38 * np.sin(0.124 * y) + 0.134 * mid)
    selvedge = cloth * (4.31 * ridge + 1.67 * np.sin(2.11 * run) - 0.97)
    selvedge += np.where(trunk, topstitch(v - 918.0, u), topstitch(tape, u)) * 0.7
    selvedge += trunk * topstitch(v - 53.0, u) * 0.62
    base += selvedge[:, None]
    # A jacket sleeve sags on the back of the elbow.
    shadow = bell(y, 1142.0 + 0.26 * z, 69.0) * ease((z + 8.0) / 42.0)
    sleeve = topstitch(z + 24.0, y) * ease((abs(x) - 216.0) / 39.0) * 0.41
    base += (~trunk)[:, None] * (sleeve + shadow * (1.77 * mid + 2.94 * blot))[:, None]
    # The torn lip catches dry fibres while the sunken gap remains dark.
    cut = ease((x * -1.0 - 136.0) / 27.0) * bell(y, 1427.0, 63.0)
    flake = ease((0.54 * blot + 0.51 * mid + 0.53 * fine - 0.1) / 1.06)
    harsh = bell(y + 0.63 * z - 1.78 * x, 1717.0, 32.0)
    backing = (
        np.array([11.0, 10.0, 14.0]) + (nap * 0.71 + cut * harsh * (16.1 + 28.0 * flake))[:, None]
    )
    base = ink.tint(base, backing, lining)
    raw = rim * (13.7 + 22.0 * flake + 14.0 * mid + 9.46 * fine)
    # Single pale lips in the direction of torn yarn, darker under
    # raised fibres. Avoid a uniformly bright ring around the hole.
    crease = bell(y + 0.49 * x - 0.75 * z + mid * 1.53, 1359.0, 13.0)
    raw += rim * (17.0 * ease((ny - 0.05) / 0.74) + 19.0 * crease - 5.27)
    under = bell(y + 0.71 * x - 0.68 * z + mid, 1291.0, 8.26)
    base = ink.tint(base, 6.0 + base * 0.29, under * lining)
    base += raw[:, None] * [1.05, 1.0, 1.12]
    dry = bell(y + z * 1.07 - x * 0.56, 1476.0, 29.0) * bell(x, -157.0, 25.0)
    base += (dry * (16.4 * flake + 4.22 * mid))[:, None]
    # A thin streak of lifted lint follows the split down the arm.
    trail = bell(y - 0.74 * z, 1412.0, 66.0) * bell(x, -199.0, 37.0)
    edge = bell(z - 0.16 * (y - 1388.0) + 1.52 * mid, -38.0, 2.87)
    base += ((16.4 + 26.9 * flake) * trail * edge * ease(1.0 - lining))[:, None]
    return base
