"""Compile the high-detail props from metric sections and the A–Q surface library.

blender -b -t 2 --factory-startup --python-exit-code 1 -P tools/remodel/approved/surfaces/objects.py
"""
import csv
from math import cos, sin, tau
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parents[1]
sys.path[:0] = [str(HERE), str(TOOLS)]
import blender_reference_props as workshop
from reference_prop_details import detailed_objects, detailed_vehicle, fixtures, revolve, skin
from reference_props import Object
from small_fittings import desk_items, fittings, folded_stocks, instruments, sundries, trim_surfaces, wheels
from fittings import banner, cabin_trim, documents, meniscus, wrap_leather

with (TOOLS / 'reference_surfaces.csv').open(encoding='utf-8') as stream:
    PERIOD = {r['id']: float(r['span_m']) for r in csv.DictReader(stream)}


def metric(mapping):
    # Preserve drawn UVs (lathed, pleated, printed or curved parts). Replace
    # the default per-object frequency with the actual stock width in metres.
    for name, obj in mapping.items():
        for code, part in obj.parts.items():
            if name == 'anniversary_cloth' and code == 'J09':
                # DayBanner projects the complete 1024 x 96 text here.
                continue
            v = np.asarray(part.vertices)
            uv = np.asarray(part.uv)
            for axis, pair in enumerate(((2, 1), (0, 2), (0, 1))):
                sample = v[:, pair]
                generic = np.max(abs(uv - (sample * part.scale + .5)), axis=1) < 1e-7
                uv[generic] = sample[generic] * (1, -1 if axis != 1 else 1) / PERIOD[code] + .5
            # One exposed print per photo or stamp. The plate's measurements
            # are independent of the repeating grain of the silver stock.
            if code == 'M04':
                # Run the grain down the stock. Wrap across the narrow faces
                # without projecting the pores through a sharp corner.
                order = np.argsort(np.ptp(v,axis=0))
                wide,along = order[1:]
                thin = order[0]
                for start,count in part.polygons:
                    span = slice(start,start+count)
                    cross = wide if np.ptp(v[span,wide]) > np.ptp(v[span,thin]) else thin
                    plane = (along,cross) if np.ptp(v[span,along]) > .0001 else (wide,thin)
                    uv[span] = v[span][:,plane] / PERIOD[code] + (.47,.56)
            if name == 'campus_print' and code == 'P07':
                uv = v[:, (0, 2)] / (.035, .046) + .5
            if name in ('map', 'atlas') and code == 'J08':
                uv = v[:, (0, 2)] / (.32, .231) + .5
            if name == 'phone' and code == 'K04':
                uv = v[:, (0, 2)] / (.071, .145) + .5
            if name == 'driver_rim' and code == 'N03':
                wrap_leather(part, uv)
            if name == 'dashboard' and code == 'N05':
                uv = (v[:, (0, 2)] + (0, .51)) / (.39, .54) + .5
            part.uv = uv.tolist()
    return mapping


def reverse_sheet(obj, code, count, thickness, selector=None):
    # Seal a curved sheet with its own reverse, sharing the same edge along
    # every fold. Return faces only at the free margins, never at a crease.
    p = obj.part(code)
    edges = {}
    dy = np.array([0., thickness, 0.])
    # Each leaf has its own intervening ink geometry in the source. Select
    # the sheet itself before adding its reverse, never the paths on top.
    faces = p.polygons[:count] if selector is None else [
        (i, n) for i, n in p.polygons if selector(np.asarray(p.vertices[i:i+n]))]
    assert len(faces) == count, (code, len(faces))
    for first, n in faces:
        points = np.asarray(p.vertices[first:first+n])
        if np.cross(points[1] - points[0], points[2] - points[0])[1] < 0:
            points = points[::-1]
            p.vertices[first:first+n] = points
            p.uv[first:first+n] = p.uv[first:first+n][::-1]
            p.normals[first:first+n] = [-normal for normal in p.normals[first:first+n][::-1]]
        p.face(points[::-1] - dy, 'dedecd')
        for a, b in zip(points, np.roll(points, -1, axis=0)):
            key = tuple(sorted((tuple(np.round(a, 6)), tuple(np.round(b, 6)))))
            if key in edges:
                edges.pop(key)
            else:
                edges[key] = (a, b)
    for a, b in edges.values():
        p.face((b, a, a-dy, b-dy), 'cabda4')


def latch():
    # K06. A folded keeper and a sliding square bolt over the zinc plate.
    # Overall envelope is still 52 x 69 mm, origin at the backing plate.
    obj = Object(12)
    obj.box('K06', (0, 0, 0), (.052, .069, .003), 'aeb7b6')
    obj.box('K06', (-.004, 0, .003), (.043, .034, .003), 'c5c8c4')
    for x in (-.017, .017):
        for y in (-.024, .024):
            revolve(obj, 'K06', [(.0038, .0013), (.0036, .0034), (.0024, .004)],
                    'z', (x, y, 0), 14, 'c6c9c5')
            for dx, dy in ((.0019, .0004), (.0004, .0019)):
                obj.box('N02', (x, y, .0041), (dx*2, dy*2, .00024), '51554e')
    for x in (-.008, .018):
        for y in (-.008, .008):
            obj.box('K06', (x, y, .0086), (.006, .004, .009), 'b0b8b8')
        curve = [(x, -.010, .010), (x, -.010, .013), (x, -.008, .0136),
                 (x, .008, .0136), (x, .010, .013), (x, .010, .010)]
        obj.path('K06', curve, .0024, 'dad9cc', 8)
    obj.box('K06', (0, 0, .0086), (.050, .0114, .0067))
    obj.box('K06', (.003, -.0088, .009), (.0046, .013, .0063), 'd9d8d2')
    return obj


def objects():
    models = detailed_objects()
    models['cabinet_latch'] = latch()
    for name in ('atlas', 'map'):
        reverse_sheet(models[name], 'J08', 4 * 9 * 4, .00034, lambda p:
                      len(p) == 4 and np.ptp(p[:, 0]) > .015 and np.ptp(p[:, 2]) > .015)
    reverse_sheet(models['envelope'], 'J03', 1, .00029, lambda p:
                  len(p) == 3 and np.ptp(p[:, 0]) > .2 and p[:, 1].min() > .011)
    reverse_sheet(models['paper'], 'J01', 4, .00027)
    documents(models)
    # J02. The binding wire crosses the spine and turns into the book block.
    for name in ('notebook', 'hw'):
        book = models[name]
        reverse_sheet(book, 'J02', 1, .00022, lambda p:
                      len(p) == 3 and np.ptp(p[:, 0]) > .030 and p[:, 1].max() > .029)
        for z in (-.061, .061):
            book.path('K06', [(-.071, .0152, z-.005), (-.073, .0175, z-.004),
                              (-.073, .0175, z+.004), (-.071, .0152, z+.005)],
                      .00035, 'b2aea1', 6)
    # K04. Return lip around the cover glass, microphone openings, separate
    # ear-piece grille and stepped ring around the lens.
    phone = models['phone']
    outline = []
    for i, (cx, cz) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for a in np.linspace(i * tau / 4, (i+1) * tau / 4, 9):
            outline.append((cx*.029+.0065*cos(a), .0125, cz*.066+.0065*sin(a)))
    phone.path('K01', outline + outline[:1], .00067, 'a7b4b7', 6)
    phone.ring('K01', -.021, .0142, -.061, .00227, .00227, .00032, n=18)
    for x in np.linspace(-.0068, .0068, 11):
        phone.box('K01', (x, .01433, -.062), (.00032, .00022, .00163), '646f72')
    for side in (-1, 1):
        for x in np.linspace(.011, .026, 6):
            phone.rod('N02', (x*side, .006, .0748), (x*side, .006, .0751), .00086, tint='424d53', n=8)
    # K03. Rolled lips and the crimp of the sleeve sit below the positive tip.
    battery = models['battery']
    for z in (-.024, .025):
        revolve(battery, 'K06', [(.0125, z-.0006), (.01288, z), (.0125, z+.0006)],
                'z', (0, .013, 0), 24, 'e4dac3', close=False)
    # K08. Several embossed, shallow ribs between the moulded feet and shoulder.
    bottle = models['bottle']
    for i in range(5):
        a = tau*i/5
        bottle.path('K08', [(r*cos(a), y, -r*sin(a)) for r, y in [
            (.022, .008), (.027, .012), (.031, .018), (.032, .022), (.0326, .026)]],
                    .00054, 'bbcecf', 6)
    # K07. The two punched openings are separated by a stiffening bridge.
    can = models['can']
    can.path('K06', [(-.006, .116, -.002), (-.003, .1163, -.001),
                     (.003, .1163, -.001), (.007, .116, -.002)], .00084, 'd7dcd8', 6)
    # K09. Eight rounded stitched returns track the gathered waterproof cloth.
    umbrella = models['brolly']
    for i in range(8):
        a = tau*i/8
        def rail(b, r, z):
            return (r*cos(a+b), .037+r*sin(a+b), z)
        umbrella.path('K09', [rail(0, .004, -.25), rail(.44, .021, -.205),
                               rail(.44, .035, .089), rail(.44, .023, .136)], .00061, '81969b', 5)
    folded_stocks(models)
    sundries(models)
    desk_items(models)
    return metric(models)


def vehicle():
    models = detailed_vehicle()
    sedan = models['sedan']
    # N04. Two moulded beads and recessed shoulder blocks wrap each wheel.
    for x in (-1.2, 1.24):
        for side in (-1, 1):
            z = side * .77
            for r, depth in ((.212, .092), (.268, .0914)):
                pts = [(x+r*cos(a), .32+r*sin(a), z+side*depth) for a in np.linspace(0, tau, 49)]
                sedan.path('N04', pts, .0022, 'a5aba5', 5)
            for i in range(28):
                a = tau * (i+.5) / 28
                b = a + .029
                sedan.part('N04').beam((x+.307*cos(a), .32+.307*sin(a), z+.062*side),
                                       (x+.279*cos(b), .32+.279*sin(b), z+.086*side),
                                       .020, .004, '88928d')
    # N05. Recesses remain open at the front of the mat for water to run out.
    dash = models['dashboard']
    for x in np.linspace(-.163, .163, 17):
        dash.path('N05', [(x, -.797, -.742), (x, -.794, -.729),
                          (x, -.794, -.306), (x, -.797, -.291)], .0033, 'abb3ad', 5)
    # N03. Double seam, corresponding to the stitched leather sample.
    for side in (-1, 1):
        for x in (.476, .764):
            for z in np.linspace(-.37, -.04, 16):
                xx = x+side*.003
                dash.rod('N03', (xx, -.5748, z), (xx, -.5749, z+.010), .00089, tint='d1c5b5', n=5)
    cabin_trim(dash)
    wheel = models['driver_rim']
    for side in (-1, 1):
        for level in (.020, .028, .036):
            wheel.box('N02', (.119*side, level, .0101), (.021, .0038, .0016), '71797b')
    instruments(dash, wheel)
    wheels(models)
    return metric(models)


def hardware():
    models = fixtures()
    models['anniversary_cloth'] = banner()
    meniscus(models["reagent_meniscus"])
    # The splash pool instances this ring many times. Sculpt the crest in
    # six rows sharing one material (24 * 5 * 2 = 240 triangles).
    rain = models['rain_ripple']
    rain.parts.clear()
    rows = []
    angles = np.linspace(0, tau, 24, endpoint=False)
    for r, h in ((.035, 0), (.040, .0016), (.047, .0048), (.050, .0043), (.055, .0015), (.060, 0)):
        rows.append([((r+.0013*sin(3*a))*cos(a),
                      h*(.74+.19*cos(7*a)+.07*cos(4*a)),
                      (r+.0013*sin(3*a))*sin(a)) for a in angles])
    skin(rain, "L07", rows)
    # L06. Pressed mounting clips hold the mirror inside its channel.
    frame = models['mirror_frame']
    for side in (-1, 1):
        for y in (-.327, .327):
            frame.box('K06', (.322*side, y, .008), (.024, .035, .005), 'a7aaa4')
            revolve(frame, 'K06', [(.0035, .010), (.0032, .0105), (.002, .0108)], 'z',
                    (.326*side, y, 0), 12)
    # P06. The brass ferrule and inner dial lip remain independent of the cover.
    face = models['clock_face']
    revolve(face, 'K05', [(.187, .0616), (.189, .0621), (.190, .0619)],
            'z', n=64, tint='9e9a8b', close=False)
    fittings(models)
    trim_surfaces(models)
    return metric(models)


if __name__ == '__main__':
    workshop.DEST = workshop.DEST / 'approved'
    workshop.DEST.mkdir(exist_ok=True)
    for key, maker in (('objects', objects), ('vehicle', vehicle), ('fixtures', hardware)):
        if '--' in sys.argv and key not in sys.argv[sys.argv.index('--') + 1:]:
            continue
        package, _ = workshop.PACKAGES[key]
        workshop.PACKAGES[key] = package, maker
        workshop.build(key, None)
