"""Check the finish library and the geometry interface of the three GLB catalogues."""
from collections import Counter
import json
from pathlib import Path
import re
import struct

import numpy as np
from PIL import Image

CAMPUS = Path(__file__).resolve().parents[4] / 'assets/campus'
CODES = {f'{letter}{n:02}' for letter in 'ABCDEFGHIJKLMNOPQ' for n in range(1, 10)}


def maps():
    finishes = CAMPUS / 'finishes'
    expected = set()
    for code in sorted(CODES):
        data = (finishes / f'{code}.tres').read_text()
        assert f'resource_name = "WDFZ_REF_{code}"' in data, code
        assert f'path="res://assets/campus/finishes/maps/{code}.png"' in data, code
        assert f'metadata/reference_id = "{code}"' in data, code
        assert float(re.search(r'reference_span_m = ([.0-9]+)', data)[1]) > 0, code
        suffixes = ['']
        if float(re.search(r'reference_relief_mm = ([.0-9]+)', data)[1]) > 0:
            suffixes.append('_normal')
        if 'reference_near_color = true' in data:
            suffixes.append('_detail')
        if 'reference_orm = true' in data:
            suffixes.append('_orm')
        for suffix in suffixes:
            path = finishes / 'maps' / f'{code}{suffix}.png'
            expected.add(path)
            with Image.open(path) as image:
                assert image.width == image.height and image.width >= 256, path
                limits = image.getextrema()
                if image.mode == 'RGBA':
                    assert limits[3][1] > 0, path
                if suffix == '_normal':
                    assert limits[2][0] >= 127, path
                if suffix in ('', '_detail'):
                    assert any(x < y for x, y in limits), path
    assert expected == set((finishes / 'maps').glob('*.png'))
    print(len(CODES), 'finishes', len(expected), 'maps', Counter(p.stem[3:] or 'base' for p in expected))


def read_field(doc, data, index):
    field = doc['accessors'][index]
    view = doc['bufferViews'][field['bufferView']]
    dtype = {5121:'u1', 5123:'<u2', 5125:'<u4', 5126:'<f4'}[field['componentType']]
    offset = view.get('byteOffset', 0) + field.get('byteOffset', 0)
    width = {'VEC2':2, 'VEC3':3, 'SCALAR':1}[field['type']]
    return np.ndarray((field['count'], width), dtype=dtype, buffer=data, offset=offset,
                      strides=(view.get('byteStride', np.dtype(dtype).itemsize * width),
                               np.dtype(dtype).itemsize))


def banner_print(doc, data, part):
    # The in-game DayBanner text must span the entire cloth once.
    uv = read_field(doc, data, part['attributes']['TEXCOORD_0'])
    faces = read_field(doc, data, part['indices']).reshape(-1, 3)
    a, b, c = uv[faces].transpose(1, 0, 2)
    u, v = (b - a).T
    x, y = (c - a).T
    area = (u*y - x*v) * .5
    assert np.allclose(uv.min(0), 0) and np.allclose(uv.max(0), 1)
    assert np.all(area < 0), (area.min(), area.max())
    assert abs(area.sum() + 1) < 1.e-5


def closed_sheet(doc, data, part, name):
    # Join geometric positions split by UV / tangent seams in the exporter.
    positions = read_field(doc, data, part['attributes']['POSITION'])
    indices = read_field(doc, data, part['indices']).reshape(-1,3)
    _, vertex = np.unique(positions, axis=0, return_inverse=True)
    triangles = vertex[indices]
    sides = np.concatenate([triangles[:,[0,1]], triangles[:,[1,2]], triangles[:,[2,0]]])
    _, count = np.unique(np.sort(sides, axis=1), axis=0, return_counts=True)
    assert np.all(count == 2), (name, Counter(count))


def catalogue(path):
    with path.open('rb') as f:
        assert f.read(4) == b'glTF'
        f.seek(12)
        size, kind = struct.unpack('<I4s', f.read(8))
        assert kind == b'JSON'
        doc = json.loads(f.read(size))
        size, kind = struct.unpack('<I4s', f.read(8))
        assert kind == b'BIN\0'
        body = f.read(size)
    entries = {}
    for node in doc['nodes']:
        if 'mesh' not in node:
            continue
        parts = doc['meshes'][node['mesh']]['primitives']
        if path.parent.name == 'approved' and node['name'] == 'anniversary_cloth':
            assert len(parts) == 1
            banner_print(doc, body, parts[0])
        codes, bounds, triangles = set(), [], 0
        for part in parts:
            if path.parent.name == 'approved' and node['name'] in ('map','atlas','paper','envelope'):
                closed_sheet(doc, body, part, node['name'])
            assert {'POSITION','COLOR_0','NORMAL','TANGENT','TEXCOORD_0'} <= part['attributes'].keys()
            accessor = doc['accessors'][part['attributes']['POSITION']]
            codes.add(doc['materials'][part['material']]['name'].removeprefix('Finish_'))
            triangles += doc['accessors'][part['indices']]['count'] // 3
            bounds.append([accessor['min'], accessor['max']])
        extent = np.array(bounds)
        assert codes <= CODES and triangles > 0
        entries[node['name']] = (codes, np.r_[extent[:,0].min(0), extent[:,1].max(0)], triangles)
    return entries


def models():
    props = CAMPUS / 'props'
    for name in ('school_objects', 'school_fixtures', 'garage_vehicle'):
        previous = catalogue(props / (name + '.glb'))
        current = catalogue(props / 'approved' / (name + '.glb'))
        assert current.keys() == previous.keys()
        largest = 0
        for key, (codes, extent, _) in current.items():
            before, original, _ = previous[key]
            assert before <= codes, (name, key, before - codes)
            diff = abs(extent - original).max() * 1000
            assert diff <= 1, (name, key, diff)
            largest = max(largest, diff)
        print(name, len(current), 'meshes', sum(x[-1] for x in current.values()),
              'triangles, maximum coordinate delta %.4f mm' % largest)


if __name__ == '__main__':
    models()
    maps()
