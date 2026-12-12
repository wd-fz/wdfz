"""Rebuild the game finish library from the seventeen approved PNGs."""
import argparse
import csv
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import cv2
import numpy as np
from PIL import Image

from patches import PATCHES, ALTERNATES

TOOLS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(TOOLS))
from reference_finishes import Finish, OUTPUT, NEAR_SURFACES, bake_maps
from reference_surface_patterns import Field, PATTERNS, blend_texture_edges, fade
from campus_variation import STOCK, LUMA
from stock import LONG, project_span

cv2.setNumThreads(1)
cv2.ocl.setUseOpenCL(False)


def register(sheet, bounds, number, size):
    if len(bounds) == 4:
        x0, y0, x1, y1 = bounds
        bounds = (x0, y0, x1, y0, x1, y1, x0, y1)
    points = np.float32(bounds).reshape(4, 2)
    if not (np.all(points[:, 0] // 400 == number % 3) and
            np.all(np.floor(points[:, 1] * 3 / 800) == number // 3) and
            cv2.isContourConvex(points)):
        raise ValueError(f'Invalid sample in cell {number + 1}: {bounds}')
    points *= (sheet.shape[1] / 1200, sheet.shape[0] / 800)
    dst = np.float32([[0, 0], [1, 0], [1, 1], [0, 1]]) * (size - 1)
    return cv2.warpPerspective(sheet, cv2.getPerspectiveTransform(points, dst),
                               (size, size), flags=cv2.INTER_CUBIC).astype('float32')


def blur(samples, sigma):
    return cv2.GaussianBlur(samples, (0, 0), sigma)


def project(finish, raw, field, surface):
    code = finish.id
    size = raw.shape[0]
    single = code in {'H06', 'H07', 'O03', 'O05', 'O08', 'O09'}
    # Remove the long-range illumination of the night photographs, letting the
    # warm and cool shifts of the local patina survive. Dark stock has a noise floor.
    target = np.float32(list(bytes.fromhex(finish.pigment)))
    median = np.median(raw, axis=(0, 1))
    mean = raw @ LUMA
    shade = blur(mean, size * .088)
    gain = (np.median(shade) + 15) / (shade + 15)
    pigment = raw * np.clip(gain, .38, 2.5)[:, :, None]
    pigment = (pigment + 8) * (target + 8) / (median + 8) - 8
    rgb = np.minimum(pigment, target * 1.75 + 14)
    # Glossy objects reflect the ceiling lamps. Keep the fine scratches and
    # chipped metal, but let the engine supply the broad reflections once.
    microcontrast = {
        'N01': .18, 'K04': .14, 'K01': .36, 'K05': .72, 'K06': .70,
        'J09': .34, 'N03': .70,
    }.get(code)
    if microcontrast:
        pits = pigment - blur(pigment, size / 83.)
        signal = np.clip(pits, -16., 16.) + np.clip(pigment - target, -15, 15) * .33
        rgb = target + signal * microcontrast
    if not single:
        blend_texture_edges(rgb)
    # Use the same registered detail in colour, height, AO and roughness.
    tone = rgb @ LUMA
    grain = tone - blur(tone, size / 58)
    contrast = (grain / max(float(np.std(grain)) * 3, 6)).clip(-1, 1)
    if code in ('H06', 'H07', 'O03', 'O05', 'O08', 'O09', 'I03'):
        rgb = raw * np.clip((target @ LUMA) / (np.mean(mean) + 4), 1., 2.5)
    if code == 'I03':
        blend_texture_edges(rgb)
    if code == 'O03':
        surface.coverage = fade(1, 42, raw[:, :, 0] - raw[:, :, 1])
        rgb = target * (.79 + surface.coverage[:, :, None] * .79)
    if code == 'O05':
        surface.coverage = fade(1, 31, mean - blur(mean, 9))
        rgb = target * (.85 + surface.coverage[:, :, None] * .22)
    if code in ('D09', 'N08'):
        # One rectified period of actual yellow and black paint, with its chips.
        rgb = raw * np.clip(118. / (np.mean(mean) + 6), .8, 2.3)
        blend_texture_edges(rgb)
    if code in ('E03', 'E04', 'E05', 'E09'):
        rgb *= (1 + .20 * surface.lightness)[:, :, None]
    if code in ('M01', 'M02', 'M03', 'M09', 'P05'):
        # Isolate the transferred marks from the concrete or paper underneath.
        border = np.minimum(np.minimum(field.u, 1 - field.u), np.minimum(field.v, 1 - field.v))
        feather = fade(.01, .105, border)
        if code == 'M01':
            traced = fade(1.8, 15, mean - blur(mean, 13))
        elif code == 'M09':
            traced = fade(3, 22, raw[:, :, 0] - raw[:, :, 1])
        elif code == 'P05':
            traced = fade(14, 70, np.median(mean) - mean)
        elif code == 'M02':
            traced = fade(.04, .51, 1 - mean / (blur(mean, 24) + 2.))
        else:
            traced = fade(.05, .38, 1 - mean / (blur(mean, 15) + 1.))
        surface.coverage = blur(traced, .72) * feather
        surface.height = surface.coverage * .70
        rgb = target * (.87 + contrast[:, :, None] * .21)
    if code == 'M06':
        surface.coverage = fade(6, 48, mean - blur(mean, 3))
        rgb = target * (.93 + surface.coverage[:, :, None] * .07)
    if code == 'L09':
        surface.coverage = fade(6, 54, mean - blur(mean, 3))
        rgb = target * (.85 + surface.coverage[:, :, None] * .41)
    if code in ('B06', 'C03', 'G01', 'G08', 'K01', 'L03', 'L04'):
        # Align the boards, wire, seams and ribs with the corresponding relief.
        rgb *= (1 + .53 * surface.lightness - .15 * surface.accent)[:, :, None]
    relief = .40 if code[:1] in 'HI' else .27
    if microcontrast:
        surface.height *= min(1., microcontrast + .18)
        contrast *= microcontrast
    surface.height = surface.height * .68 + contrast * relief
    surface.roughness_offset = -.10 * contrast + surface.accent * .046
    if surface.coverage is not None:
        rgb = np.dstack((rgb, np.clip(surface.coverage, 0, 1) * 255))
    return rgb


def bake(finish, sheet, out):
    code = finish.id
    size = 512 if code in NEAR_SURFACES else 256
    pbr = None
    base = 256
    if code in STOCK:
        size = 512 if code == 'F01' else 1024
        pbr = 512
        base = 256 if code == 'F01' else 768
    elif code in LONG and size == 256:
        base = size = 384
        pbr = 256
    n = int(code[1:]) - 1
    field = Field(size, int.from_bytes(code.encode(), 'big'))
    patch = PATCHES[code[0]][n]
    if code in STOCK or code in LONG:
        raw = [register(sheet, region, n, 256) for region in (patch, *ALTERNATES.get(code, ()))]
        finish, rgb, surface = project_span(finish, raw, field)
    else:
        raw = register(sheet, patch, n, size)
        surface = PATTERNS[finish.pattern](field, finish.pattern)
        rgb = project(finish, raw, field, surface)
    bake_maps(finish, field, surface, rgb, base, out, pbr_size=pbr)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('materials', type=Path)
    parser.add_argument('--only', nargs='+', help='Letters or individual codes')
    parser.add_argument('--check', action='store_true', help='Rebake and compare files without replacing anything')
    args = parser.parse_args()
    catalog = json.loads((TOOLS / 'reference_image_regions.json').read_text(encoding='utf-8'))
    with (TOOLS / 'reference_surfaces.csv').open(encoding='utf-8') as f:
        finishes = {item.id: item for item in map(Finish.read, csv.DictReader(f))}
    assert list(finishes) == [f'{letter}{i:02}' for letter in 'ABCDEFGHIJKLMNOPQ' for i in range(1, 10)]
    requested = args.only or list(finishes)
    unknown = set(requested) - (set(finishes) | set(PATCHES))
    if unknown:
        parser.error(f'Unknown codes {unknown}')
    with TemporaryDirectory(prefix='.bake-', dir=OUTPUT.parent) as work:
        out = Path(work)
        (out / 'maps').mkdir()
        for group in 'ABCDEFGHIJKLMNOPQ':
            selected = [item for code, item in finishes.items() if code.startswith(group)
                        and (code in requested or group in requested)]
            if not selected:
                continue
            source = args.materials / Path(catalog[group]['file']).name
            if sha256(source.read_bytes()).hexdigest() != catalog[group]['sha256']:
                raise ValueError(f'Wrong SHA-256 for {source}')
            sheet = np.asarray(Image.open(source).convert('RGB'))
            for finish in selected:
                bake(finish, sheet, out)
                print(finish.id, flush=True)
        checked = 0
        for item in out.rglob('*'):
            if item.is_file():
                target = OUTPUT / item.relative_to(out)
                if not target.exists() or item.read_bytes() != target.read_bytes():
                    if args.check:
                        raise ValueError(f'Rebuild differs from {target}')
                    os.replace(item, target)
                checked += 1
        if args.check:
            print(f'{checked} files reproduced byte-for-byte')


if __name__ == '__main__':
    main()
