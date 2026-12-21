"""Final material-space pass for the 17 approved sheets.

Work at the authored physical scale. Do not bake the reference camera,
a ground plane, the background or fixed light streaks into the material.
The three output layers share the same wet/dry and wear fields.
"""

import cv2
import numpy as np
from campus_variation import LUMA
from reference_surface_patterns import fade

# Exposure of the diffuse pigment, in hundredths, after removing the
# photographed light. Thin layers, clear finishes and emission need a
# different response from plaster, foliage and cloth.
DYE = {
    "A": [78, 83, 78, 76, 88, 73, 74, 79, 86],
    "B": [86, 82, 85, 89, 85, 87, 77, 78, 87],
    "C": [76, 82, 84, 91, 95, 77, 87, 87, 74],
    "D": [84, 73, 76, 82, 76, 84, 81, 86, 83],
    "E": [78, 87, 82, 76, 85, 73, 76, 75, 85],
    "F": [83, 78, 87, 81, 74, 78, 91, 85, 85],
    "G": [90, 85, 83, 97, 92, 81, 96, 79, 105],
    "H": [83, 85, 88, 89, 82, 88, 91, 79, 84],
    "I": [72, 88, 95, 80, 73, 74, 82, 90, 95],
    "J": [86, 88, 83, 81, 88, 80, 89, 84, 74],
    "K": [88, 92, 85, 85, 91, 80, 78, 79, 77],
    "L": [82, 81, 82, 86, 97, 81, 92, 105, 87],
    "M": [74, 92, 76, 74, 87, 79, 71, 68, 79],
    "N": [95, 82, 89, 83, 83, 83, 78, 88, 80],
    "O": [65, 72, 72, 73, 86, 87, 79, 92, 87],
    "P": [79, 87, 96, 85, 112, 95, 88, 76, 89],
    "Q": [79, 75, 86, 72, 81, 76, 84, 79, 83],
}


def coat(finish, raw, field, surface, rgb):
    code = finish.id
    c = rgb[:, :, :3]
    # Fit the local hue, rejecting both deep occlusion and isolated white
    # glints. A tinted translucent layer must remain transparent at the edges.
    stock = raw if isinstance(raw, list) else [raw]
    sample = np.median([np.median(a, axis=(0, 1)) for a in stock], axis=0)
    base = np.mean(c, axis=(0, 1))
    hue = (sample + 16) / ((sample @ LUMA) + 16) - (base + 16) / ((base @ LUMA) + 16)
    tint = np.clip(hue, -0.21, 0.21)
    if code.startswith(("A", "B", "D", "E", "F", "H", "I", "Q")):
        c *= 1 + 0.55 * tint
    elif code not in ("K03", "N08", "J09", "L04", "M09"):
        c *= 1 + 0.28 * tint
    c *= DYE[code[0]][int(code[1:]) - 1] * 0.01
    # Keep low-cost and close colours in the same palette. Only the micro
    # details are allowed to disappear in the base-level mip chain.
    if code in {
        "A01",
        "A02",
        "A03",
        "A04",
        "A05",
        "A06",
        "A07",
        "A08",
        "B01",
        "B02",
        "B03",
        "B04",
        "B05",
        "B07",
        "B08",
        "B09",
        "C06",
        "C08",
        "C09",
        "D01",
        "D02",
        "D03",
        "D04",
        "D05",
        "D06",
        "D07",
        "D08",
        "E01",
        "E02",
        "E06",
        "E07",
        "O07",
        "Q03",
        "Q08",
    }:
        weather(code, c, surface, field)
    elif code in {"A09", "Q02", "Q07", "G08", "N05", "G09"}:
        grain(code, c, surface, field)
    elif code in {
        "D09",
        "N08",
        "K03",
        "N07",
        "N03",
        "N09",
        "K07",
        "K01",
        "K06",
        "K05",
        "N04",
    }:
        hardware(code, c, surface, field)
    elif code in {
        "F01",
        "F02",
        "F03",
        "F05",
        "I03",
        "G01",
        "J09",
        "I04",
        "K09",
        "G06",
        "I07",
    }:
        joinery(code, c, surface, field)
    elif code in {
        "O09",
        "P07",
        "M08",
        "Q04",
        "C01",
        "C03",
        "Q05",
        "P04",
        "L01",
        "L03",
        "L04",
        "N06",
    }:
        optics(code, c, surface, field)
    elif code in {"H01", "H02", "H03", "H04", "H05", "H06", "H07", "H08", "H09"}:
        skin_and_hair(code, c, surface, field)
    else:
        # Smooth out over-exposed folds and reinforce local, backlit detail
        # separately from the medium-frequency pattern already in the weave.
        if code in {
            "F04",
            "F06",
            "F07",
            "F08",
            "G04",
            "G07",
            "N01",
            "N02",
            "K04",
            "N06",
            "Q06",
            "Q01",
            "O01",
        }:
            c *= (1 + 0.04 * field.big + 0.027 * field.mid)[..., None]
            surface.roughness_offset += 0.043 * field.big + 0.013 * field.mid
        elif code in {
            "E03",
            "E04",
            "E05",
            "E08",
            "E09",
            "G02",
            "G03",
            "I01",
            "I02",
            "I05",
            "I06",
            "I08",
            "O02",
        }:
            c *= (1 + 0.14 * surface.lightness + 0.024 * field.mid)[..., None]
        elif code in {
            "J01",
            "J02",
            "J03",
            "J07",
            "J08",
            "P03",
            "P06",
            "J04",
            "J05",
            "J06",
        }:
            wear = fade(
                0.14, 0.74, 0.59 * field.big + 0.27 * field.mid + 0.27 * field.fine
            )
            c *= 1 - wear[..., None] * [0.042, 0.056, 0.081]
            surface.roughness_offset += 0.035 * wear
        elif rgb.shape[2] == 4:
            # Preserve the original silhouette, coverage and legibility of
            # translucent overlays, foliage and printed marks.
            c *= (0.985 + 0.03 * rgb[:, :, 3] / 255)[..., None]
    return rgb


def weather(code, c, surface, f):
    # Water runs down the wall across courses. Traffic wears adjacent paving
    # blocks together. The seams keep their surveyed spacing and width.
    up = code.startswith("A") or code in ("C06", "C08", "C09", "O07")
    flow = f.noise(31 if up else 6, 4 if up else 9)
    wet = fade(-0.04, 0.64, 0.42 * flow + 0.54 * f.big + 0.22 * f.mid + 0.045 * f.fine)
    chips = fade(0.28, 0.83, 0.61 * f.mid + 0.44 * f.fine + 0.31 * f.grit)
    dents = np.minimum(np.clip(surface.accent, 0, 1), 0.96)
    if code in ("A01", "A02", "B02", "B03", "B05", "C08", "D01", "O07", "Q03"):
        soil = f.noise(15, 6)
        c *= (1 + 0.098 * soil - 0.28 * wet - 0.083 * chips)[..., None]
        c += (0.13 * chips * (0.35 + dents * 0.65))[..., None] * (104 - c)
        surface.height -= 0.11 * chips
        if code == "A01":
            c *= 1 - (0.13 * wet + 0.045 * soil)[..., None] * [0.38, 0.12, 0.04]
        if code in ("D01", "B02", "B05"):
            surface.roughness_offset -= 0.18 * wet
    elif code in ("E01", "E06", "E07"):
        # The short grass patch was sampled horizontally from a landscape
        # photo. Blend independent patches at two angles in turf / soil.
        if code == "E01":
            # Non-axis-aligned integer bases preserve periodicity at both seams.
            grain = c.copy()
            mixed = np.zeros_like(c)
            for weight, a, b in ((0.36, 1, 1), (0.39, -1, 1), (0.25, 1, -2)):
                xx = ((a * f.u + b * f.v) * len(c) - 0.5).astype("float32")
                yy = ((-b * f.u + a * f.v) * len(c) - 0.5).astype("float32")
                mixed += weight * cv2.remap(
                    grain, xx, yy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP
                )
            c[:] = mixed
            surface.height = 0.45 * surface.height + 0.25 * f.fine + 0.18 * f.grit
            c *= np.array([0.86, 0.98, 0.89])
        c *= (1 + 0.21 * f.mid + 0.08 * f.fine - 0.25 * wet)[..., None]
    else:
        c *= (1 + 0.054 * f.big + 0.024 * f.mid - 0.19 * wet - 0.09 * chips)[..., None]
    surface.roughness_offset -= wet * (0.084 if up else 0.119)
    surface.roughness_offset += 0.048 * chips


def grain(code, c, s, f):
    # Long, narrow photographed strips used to be stretched as a single
    # square (e.g. a 7 px wide fence wire). Break up the anisotropy in
    # material space and reconstruct the rolled or pitted surface.
    u, v = f.u, f.v
    base = c.mean((0, 1))
    residual = np.clip(c - base, -24, 24)
    if code == "A09":
        seam = abs(u - 0.5 + 0.017 * f.big + 0.008 * f.mid + 0.006 * f.fine)
        trough = 1 - fade(0.045, 0.105, seam)
        aggregate = fade(0.32, 0.72, f.fine * 0.55 + f.grit * 0.58 + f.mid * 0.28)
        c[:] = (
            base
            * (
                1.0
                + 0.17 * f.mid
                + 0.14 * f.fine
                + 0.082 * f.grit
                - 0.5 * trough
                - 0.19 * aggregate
            )[..., None]
            + 0.11 * residual
        )
        s.height = (
            0.72 - 0.55 * trough + 0.067 * f.fine + 0.075 * f.grit - 0.115 * aggregate
        )
        s.roughness_offset = 0.035 * f.mid - 0.11 * trough
    elif code == "Q02":
        # Q02 coats the cylindrical wire itself. Diamond-shaped gaps are
        # provided by the fence geometry, never painted holes.
        _, joint, zinc = f.cells(31, 30)
        oxide = fade(0.29, 0.83, 0.63 * f.big + 0.38 * f.mid + 0.28 * zinc)
        c[:] = (
            base * (0.89 + 0.23 * zinc + 0.081 * f.fine + 0.052 * f.grit)[..., None]
            + 0.105 * residual
        )
        c *= 1.0 - oxide[..., None] * [0.12, 0.48, 0.73]
        s.height = 0.043 * zinc + 0.071 * joint + 0.022 * f.fine
        s.roughness_offset = 0.074 * zinc + 0.24 * oxide
    elif code in ("N05", "G08"):
        axis = v if code == "G08" else u
        t = (axis * (11 if code == "N05" else 8) + 0.024 * f.big) % 1
        land = fade(0.072, 0.16, np.minimum(t, 1 - t))
        dust = fade(0.13, 0.76, 0.48 * f.mid + 0.49 * f.big + 0.23 * f.fine)
        c[:] = (
            base * (0.63 + 0.38 * land + 0.13 * f.fine + 0.084 * f.grit)[..., None]
            + 0.32 * residual
        )
        c += dust[..., None] * [13, 11, 6]
        s.height = 0.14 + 0.69 * land + 0.038 * f.fine + 0.021 * f.grit
        s.roughness_offset = 0.042 * f.mid - 0.058 * land
    elif code == "G09":
        c[:] = (
            base
            * (0.94 + 0.11 * f.noise(57, 16) + 0.07 * f.fine + 0.16 * s.lightness)[
                ..., None
            ]
            + 0.41 * residual
        )
    else:
        c[:] = (
            base
            * (1.0 + 0.14 * f.noise(7, 78) + 0.093 * f.mid + 0.037 * f.fine)[..., None]
            + 0.38 * residual
        )


def hardware(code, c, s, f):
    u, v = f.u, f.v
    base = c.mean((0, 1))
    residual = np.clip(c - base, -40, 40)
    if code in ("N08", "D09"):
        # A period includes both painted bands. The photographed black strip
        # must continue diagonally across the wrap.
        axis = (2 * u - v + 0.007 * f.fine + 0.005 * f.mid) % 1.0
        yellow = fade(0.235, 0.261, abs(axis - 0.5))
        wear = fade(0.25, 0.73, 0.73 * f.mid + 0.26 * f.fine + 0.29 * f.grit)
        c[:] = (
            np.array([25, 28, 26]) + yellow[..., None] * [112, 82, 10] + 0.15 * residual
        )
        c *= (1 + 0.095 * f.big + 0.109 * f.fine + 0.071 * f.grit)[..., None]
        c += wear[..., None] * (np.array([72, 72, 64]) - c)
        s.height = 0.05 * f.grit - 0.23 * wear + 0.094 * f.fine
        s.roughness_offset = 0.04 * f.mid + 0.18 * wear
    if code == "K03":
        # Gold sleeve with graphite bands and a narrow pressed silver rim.
        t = (v + 0.0025 * f.mid) % 1.0
        sleeve = fade(0.37, 0.383, t) * (1 - fade(0.918, 0.926, t))
        rim = fade(0.948, 0.96, t) * (1 - fade(0.985, 0.994, t))
        c[:] = (
            np.array([23, 24, 22])
            + sleeve[..., None] * [103, 63, 7]
            + rim[..., None] * 107
            + 0.17 * residual
        )
        s.height = 0.17 * sleeve + 0.13 * rim + 0.02 * f.fine
        s.roughness_offset = 0.087 * (1 - sleeve) + 0.012 * f.fine
    if code == "K07":
        # Lacquer under a crumpled foil fold has a darker red shoulder.
        crease = abs(u - 0.43 - 0.13 * np.sin(np.pi * 2 * (v + 0.058)) + 0.04 * f.big)
        ridge = np.exp(-((crease / 0.022) ** 2))
        c *= np.array([1.0, 0.63, 0.62])
        c *= (1 - 0.28 * ridge + 0.037 * f.mid)[..., None]
        s.height -= 0.34 * ridge
        s.roughness_offset += 0.088 * ridge
    if code == "N07":
        # Paired chequers and darkened cavities. Suppress the photographed
        # cross-light that would otherwise repeat at the wrong pitch.
        i, j = u * 6, v * 6
        flip = (np.floor(i) + np.floor(j)) % 2 * 2 - 1
        x, y = i % 1 - 0.5, j % 1 - 0.5
        r = ((x + flip * y) / 0.54) ** 2 + ((x - flip * y) / 0.14) ** 2
        ridge = 1 - fade(0.23, 1, r)
        rust = fade(0.22, 0.8, 0.59 * f.big + 0.54 * f.mid + 0.2 * f.fine)
        c[:] = (
            base * (0.75 + 0.27 * ridge + 0.088 * f.fine + 0.096 * f.grit)[..., None]
            + 0.095 * residual
        )
        c += rust[..., None] * [17, -3, -11]
        s.height = 0.72 * ridge + 0.068 * f.fine + 0.021 * f.grit
        s.roughness_offset = 0.24 * rust - 0.085 * ridge
    if code == "N03":
        # Return the two leather panels towards the seam. Stitch pitch in mm
        # follows the 240 mm swatch. Side piping gets its own rolled normal.
        axis = abs(u - 0.5 + 0.003 * f.big + 0.0018 * f.mid)
        dip = np.exp(-((axis / 0.021) ** 2))
        lip = np.exp(-(((axis - 0.039) / 0.022) ** 2))
        needle = np.exp(-(((axis - 0.044) / 0.006) ** 2)) * fade(
            0.19, 0.38, abs(np.sin(np.pi * 35 * v))
        )
        c *= (1.0 - 0.48 * dip + 0.081 * lip + 0.12 * needle)[..., None]
        s.height += -0.31 * dip + 0.183 * lip + 0.097 * needle
        s.roughness_offset += 0.063 * dip - 0.093 * lip
    if code == "N09":
        ribs = np.cos(2 * np.pi * (16 * u - 2 * v + 0.007 * f.mid))
        fine = np.sin(2 * np.pi * (48 * u - 6 * v))
        c[:] = base * 0.92 + 0.66 * residual
        c *= (1 + 0.075 * ribs + 0.033 * fine)[..., None]
        s.height = s.height * 0.51 + 0.22 * ribs + 0.027 * fine
    if code in ("K01", "K05", "K06", "N04"):
        wear = fade(0.21, 0.82, 0.61 * f.mid + 0.41 * f.big + 0.32 * f.fine)
        if code == "K01":
            c *= (1 + 0.95 * s.lightness - 0.12 * s.accent)[..., None]
        if code == "K05":
            c *= [1, 0.96, 0.83]
        if code == "N04":
            c[:] = base + 0.36 * residual
            c *= (1 + 0.815 * s.lightness + 0.042 * f.grit)[..., None]
        c *= 1 - wear[..., None] * [0.095, 0.135, 0.15]
        s.roughness_offset += 0.086 * wear


def joinery(code, c, s, f):
    if code in ("F01", "F02", "F03"):
        # Parallel board fibres, wandering with the grain. Keep desk edges,
        # scratches and the broad finger-worn patch on separate scales.
        arc = f.u + 0.017 * f.noise(7, 3) + 0.009 * f.mid
        fibres = 0.56 * f.noise(87, 9) + 0.44 * np.sin(np.pi * 2 * 41 * arc)
        old = fade(0.08, 0.86, 0.71 * f.big + 0.28 * f.mid + 0.34 * f.fine)
        c *= (1 + 0.093 * fibres - 0.14 * old + 0.093 * f.big)[..., None]
        c *= [1.0, 0.959, 0.895]
        s.height += 0.054 * fibres - 0.055 * old
        s.roughness_offset += (
            -0.055 * f.big if code == "F01" else 0.079 * fibres - 0.142 * old
        )
    if code == "F05":
        c *= (1 + 0.064 * f.fine + 0.035 * f.grit)[..., None]
        s.roughness_offset += 0.045 * f.fine
    if code in ("I03", "G01", "J09", "I04", "K09"):
        c *= (1 + 0.021 * f.mid + 0.39 * s.lightness)[..., None]
        if code == "I03":
            c *= [0.94, 0.983, 1.06]
        if code == "J09":
            c *= [1.0, 0.78, 0.71]
        s.roughness_offset += 0.026 * f.mid
    if code in ("G06", "I07"):
        fold = 0.53 * f.big + 0.42 * f.mid + 0.29 * f.fine
        c *= (1.0 + 0.069 * fold)[..., None]
        s.roughness_offset -= 0.129 * fold


def optics(code, c, s, f):
    base = c.mean((0, 1))
    residual = np.clip(c - base, -46, 46)
    if code == "Q04":
        c[:] = (
            base * (1 + 0.108 * f.noise(7, 51) + 0.041 * f.fine)[..., None]
            + 0.35 * residual
        )
    elif code == "M08":
        # The static layer belongs to a dark corridor. Keep its vertical
        # offsets but split up long bright blocks with scanlines.
        lines = f.noise(3, 96)
        c *= (0.89 + 0.21 * lines + 0.06 * f.fine)[..., None]
        c *= [0.78, 0.99, 1.04]
    elif code in ("O09", "P07"):
        # The source spans one local crack / paper chip. Break aligned
        # cracks at the repeat boundary, preserving small-scale texture.
        c[:] = base + 0.72 * residual
        c *= (1.0 + 0.062 * f.mid)[..., None]
    elif code in ("P04", "Q05", "N06"):
        c *= (1 + 0.028 * f.big + 0.08 * s.lightness)[..., None]
    elif code in ("L01", "L03", "L04"):
        c[:] = base + 0.65 * residual
        c *= (1.0 + 0.063 * f.noise(36, 5))[..., None]
    else:
        c[:] = base + 0.76 * residual
        c *= (1.0 + 0.035 * f.big)[..., None]


def skin_and_hair(code, c, s, f):
    # H01–H05 are finish swatches. The fitted faces have separate atlases.
    if code in ("H08", "H09", "H07"):
        fibres = f.noise(88, 6)
        c *= (1 + 0.084 * fibres)[..., None]
        c *= [1.04, 0.96, 0.90] if code == "H07" else [0.89, 0.97, 1.07]
        s.roughness_offset += 0.047 * fibres
    elif code == "H06":
        c *= np.array([1.0, 0.962, 0.91])
    else:
        c *= (1 + 0.018 * f.fine - 0.021 * f.mid)[..., None]
        c *= [0.96, 0.98, 1.0]
        s.roughness_offset += 0.037 * f.mid
