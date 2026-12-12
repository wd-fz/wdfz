"""Project rectified photographed patches onto individual courses and broad spans."""
from dataclasses import replace

import cv2
import numpy as np

from campus_variation import STOCK, Stock, masonry, blended_photos, LUMA
from reference_surface_patterns import Surface, blend_texture_edges, fade

# The measured unit dimensions are independent of the texture repeat.
COURSES = {
    'A02': (9, 4, 0), 'B03': (6, 6, 0), 'B05': (4, 7, .5),
    'B07': (2, 2, 0), 'B08': (2, 2, 0), 'C08': (7, 6, .5),
    'O07': (4, 12, .5), 'Q03': (3, 3, 0),
}
LONG = {
    'A02': 3, 'A03': 2, 'A05': 5, 'A07': 4, 'A08': 4,
    'B01': 4, 'B03': 4, 'B05': 3, 'B07': 3, 'B08': 3, 'C08': 3, 'C09': 4,
    'D04': 4, 'D05': 7, 'D06': 6, 'D07': 6, 'D08': 3, 'E07': 4,
    'O07': 3, 'Q03': 3,
}


def palette(finish, raw):
    swatches = np.stack(raw)
    if finish.id in ('A01', 'A02', 'B02', 'B03', 'B05', 'B07', 'B08', 'D01', 'O07', 'Q03'):
        # The grazing highlights in the corridor photograph belong to the
        # camera. Remove them before sampling each paving stone independently.
        for image in swatches:
            shade = cv2.GaussianBlur(image @ LUMA, (0, 0), 19)
            image *= ((np.median(shade) + 4) / (shade + 4))[:, :, None]
    target = np.float32(list(bytes.fromhex(finish.pigment)))
    medians = np.median(swatches, axis=(1, 2))
    # Correct for the night lights and different exposure of the two faces.
    balance = (target + 14) / (medians[:, None, None, :] + 14)
    stock = (swatches + 14) * balance - 14
    contrast = .80 if finish.id in ('E01', 'E06', 'D03', 'D05', 'E07') else .62
    stock = target + np.clip(stock - target, -target * .80, target * .75) * contrast
    return np.float32(stock)


def project_span(finish, raw, field):
    code = finish.id
    stock = STOCK.get(code)
    if stock:
        scale = stock.repeats
        finish = replace(finish, relief_mm=stock.relief_mm)
    else:
        scale = LONG[code]
        stock = Stock('', (), scale, finish.relief_mm, COURSES.get(code, ()))
    finish = replace(finish, span_m=round(finish.span_m * scale, 4))
    photos = palette(finish, raw)
    if stock.courses:
        rgb, surface = masonry(finish, stock, field, photos)
        across, rows, stagger = stock.courses
        v = field.v * rows * scale
        u = field.u * across * scale + v.astype(int) % 2 * stagger
        # Integrate sub-texel grout. At 9.60 m across 1024 pixels an ordinary
        # point sample can entirely miss a 5 mm joint along a row of tiles.
        pixel = finish.span_m / field.u.shape[0]
        edge = np.minimum(abs(u - np.rint(u)) / across, abs(v - np.rint(v)) / rows)
        edge = edge * finish.span_m / scale + .00065 * field.fine
        half = .0055 if code in ('A01', 'D01', 'O07') else .0033
        area = np.clip((half - edge) / pixel + .5, 0., 1.)
        mortar = np.float32(list(bytes.fromhex(finish.secondary)))
        rgb += (mortar * .54 - rgb) * area[..., None]
        surface.height = np.minimum(surface.height, .94 - .8 * area)
        if code == 'C08':
            ridge = .5 + .5 * np.cos((u - .5) * np.pi * 2)
            surface.height += .70 * ridge
            rgb *= (.83 + .15 * ridge)[..., None]
        if code == 'B03':
            studs = np.maximum(0, np.cos(2 * np.pi * 5 * u) * .5 + np.cos(2 * np.pi * 5 * v) * .5)
            surface.height += studs * .41
            rgb *= (1 + studs * .085)[..., None]
        # Sparse dark runoff crosses the mortar. No individual tile contains a
        # snapshot of the whole shadow. The wet edges also have lower roughness.
        wet = fade(.12, .74, field.big * .45 + field.noise(27, 4) * .55 + field.mid * .15)
        surface.roughness_offset -= wet * .21
        rgb *= (1 - wet * .26)[..., None]
    else:
        for photo in photos:
            blend_texture_edges(photo)
        directional = code in ('F01', 'A07', 'A08', 'B01', 'E01')
        rgb = blended_photos(field, photos, max(2, scale - 1), scale + 2, scale, directional)
        # Broad shifts of tone are continuous through the wrap and under mipmapping.
        rgb *= (1 + .057 * field.big + .025 * field.mid)[..., None]
        zero = np.zeros_like(field.u)
        surface = Surface(zero, zero, zero, roughness_offset=.032 * field.mid)
    lum = rgb @ LUMA
    avg = sum(np.roll(lum, i, axis=k) for i in (-2, 2) for k in (0, 1)) * .25
    grain = np.clip((lum - avg) / 79., -.35, .35)
    surface.height = surface.height + grain * (.45 if stock.courses else 1.)
    surface.roughness_offset -= grain * .18
    return finish, rgb, surface
