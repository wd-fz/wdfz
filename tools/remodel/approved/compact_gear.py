"""Blender offline geometry in actor-local Godot coordinates, dimensions in mm."""

import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector


class Surface:
    def __init__(self):
        self.vertices = []
        self.colors = []
        self.faces = []
        self.normals = []

    def point(self, xyz, color, normal):
        self.vertices.append(list(Vector(xyz) * 0.001))
        self.normals.append(list(Vector(normal).normalized()))
        self.colors.append(color)
        return len(self.colors) - 1

    def tri(self, i, j, k):
        a, b, c = (Vector(self.vertices[x]) for x in (i, j, k))
        n = (b - a).cross(c - a)
        if n.length < 1e-9:
            raise ValueError("degenerate triangle")
        if n.dot(Vector(self.normals[i]) + Vector(self.normals[j]) + Vector(self.normals[k])) < 0:
            j, k = k, j
        self.faces.append((i, j, k))

    def strips(self, first, second, sides):
        for i in range(sides):
            j = (i + 1) % sides
            self.tri(first + i, second + i, second + j)
            self.tri(first + i, second + j, first + j)

    def disk(self, centre, first, sides):
        for j in range(sides):
            self.tri(centre, first + j, first + (j + 1) % sides)

    def write(self, dst, key, limit):
        # Opposite directions meet along a shared edge. The thin cloth and
        # eight stays have open borders and are double-sided in the game.
        edges = set()
        for tri in self.faces:
            for i, j in zip(tri, tri[1:] + tri[:1]):
                if (i, j) in edges:
                    raise ValueError(f"{key}: inconsistent winding at {i}, {j}")
                edges.add((i, j))
        mesh = bpy.data.meshes.new(key)
        mesh.from_pydata(self.vertices, [], self.faces)
        if mesh.validate(verbose=True):
            raise ValueError("unexpected Blender mesh repair")
        mesh.update()
        if len(mesh.vertices) > limit[0] or len(mesh.polygons) > limit[1]:
            raise ValueError("mesh budget")
        if not all(p.area > 1e-10 for p in mesh.polygons):
            raise ValueError("zero area")
        print(f"{key}: {len(mesh.vertices)} vertices, {len(mesh.polygons)} triangles")
        triangles = [i for a, b, c in self.faces for i in (a, c, b)]
        path = dst / (key + ".json")
        path.write_text(
            json.dumps(
                {
                    "vertices": self.vertices,
                    "normals": self.normals,
                    "colors": self.colors,
                    "indices": triangles,
                }
            )
        )


def torch():
    # Origin follows the knurled barrel. Lens faces the negative Y axis.
    mesh = Surface()
    sides = 10

    def rim(y, radius, color, axis=None):
        first = len(mesh.vertices)
        for i in range(sides):
            t = math.tau * i / sides
            x, z = math.cos(t), math.sin(t)
            c = color if isinstance(color, str) else color[i % len(color)]
            mesh.point((radius * x, y, radius * z), c, axis if axis else (x, 0, z))
        return first

    prev = None
    for y, r, c in [
        (-124.8, 24.6, "202327"),
        (-125.0, 31.0, "151619"),
        (-72.0, 30.35, "242628"),
        (-47.0, 20.1, "323639"),
        (-42.1, 17.8, ["24292d", "34373a"]),
        (56.4, 17.8, ["303638", "191d21"]),
        (96.5, 19.1, "353a40"),
    ]:
        row = rim(y, r, c, (0, -1, 0) if y == -124.8 else None)
        if prev is not None:
            mesh.strips(prev, row, sides)
        prev = row
    for y, r, c, d in [(-124.8, 24.6, "fff1d0", -1), (96.5, 19.1, "21262a", 1)]:
        row = rim(y, r, c, (0, d, 0))
        cap = mesh.point((0, y, 0), "fffefe" if d == -1 else "333639", (0, d, 0))
        mesh.disk(cap, row, sides)
    return mesh


def umbrella():
    mesh = Surface()
    # Split each panel into a narrow rib and two fabric spans.
    peak = mesh.point((0, 531, 0), "3f414a", (0, 1, 0))
    for row, (r, y, slope) in enumerate([(148, 514, 0.19), (309, 464, 0.45), (436, 379, 0.72)]):
        first = len(mesh.vertices)
        for i in range(24):
            rib, place = divmod(i, 3)
            a = (rib + [0.0, 0.034, 0.5][place]) * math.tau / 8
            x, z = math.cos(a), math.sin(a)
            rr = r * [1.0, 0.997, 0.938][place]
            height = y + ([0.0, -2.15, [-1.8, -3.0, 11.5][row]][place])
            color = [
                ["343638", "484950", "3b3d44"],
                ["282932", "444649", "33353b"],
                ["1a1c20", "343638", "292a30"],
            ][row][place]
            ridge = [0.142, -0.055, 0.0][place] * [-0.61, 1.0, 0.78][row]
            mesh.point(
                (x * rr, height, z * rr), color, (x * slope - z * ridge, 1.0, z * slope + x * ridge)
            )
        if row == 0:
            mesh.disk(peak, first, 24)
        else:
            mesh.strips(first - 24, first, 24)
    # Needle-thin stays are broader at the sliding hub.
    for i in range(8):
        a = i * math.tau / 8
        x, z = math.cos(a), math.sin(a)
        n = (x * 0.62, -1.0, z * 0.62)
        base = len(mesh.vertices)
        for k in (-1.85, 1.85):
            mesh.point((x * 2 - z * k, 352, z * 2 + x * k), "b4b7b9", n)
        mesh.point((x * 239, 486, z * 239), "a9adb0", n)
        mesh.tri(base, base + 1, base + 2)
    # Five-sided steel shaft, ferrule and a continuous curved handle.
    rings = [
        (0, 530, 2.8, "9099a3"),
        (0, 352, 3.8, "838899"),
        (0, 64, 3.3, "c6cace"),
        (0, 54, 9.2, "34383e"),
        (0, -44, 9.2, "161a21"),
        (0, -64, 9.1, "1a1c23"),
        (-9, -85, 9.1, "292d33"),
        (-29, -94, 9.1, "1e2127"),
        (-49, -85, 9.1, "252930"),
        (-58, -64, 9.1, "2c2d30"),
        (-58, -46, 9.6, "363d46"),
    ]
    for i, (x, y, r, color) in enumerate(rings):
        first = len(mesh.vertices)
        tangent = Vector(rings[min(i + 1, len(rings) - 1)][:2]) - Vector(rings[max(i - 1, 0)][:2])
        tangent.normalize()
        for j in range(5):
            a = j * math.tau / 5
            n = Vector((-tangent.y * math.cos(a), tangent.x * math.cos(a), math.sin(a)))
            mesh.point(Vector((x, y, 0)) + n * r, color, n)
        if i:
            mesh.strips(first - 5, first, 5)
        else:
            pole = first
    mesh.disk(mesh.point((0, 536, 0), "30333b", (0, 1, 0)), pole, 5)
    mesh.disk(mesh.point((-58, -45, 0), "6a6d77", (0, 1, 0)), first, 5)
    return mesh


def phone():
    mesh = Surface()
    # The original box budget buys four independently shaded edge vertices
    # per side. The screen is on +Z before the original 0.35 rad hold tilt.
    extent = [33.5, 66.0, 4.5]
    for axis in range(3):
        for side in [-1, 1]:
            first = len(mesh.vertices)
            for a, b in [(-1, -1), (-1, 1), (1, 1), (1, -1)]:
                direction = [0, 0, 0]
                direction[axis] = side
                direction[(axis + 1) % 3] = a
                direction[(axis + 2) % 3] = b
                pt = [direction[i] * extent[i] for i in range(3)]
                normal = [direction[i] * (1.0 if i == axis else 0.13) for i in range(3)]
                if axis == 2:
                    c = (
                        ("94afcd" if b > 0 else "3f638b")
                        if side > 0
                        else ("2a303b" if a > 0 else "151923")
                    )
                else:
                    c = "5d6878" if direction[2] > 0 else "383d46"
                mesh.point(pt, c, normal)
            mesh.tri(first, first + 1, first + 2)
            mesh.tri(first, first + 2, first + 3)
    return mesh


def build(dst):
    dst.mkdir(parents=True, exist_ok=True)
    for key, fn, limit in [
        ("torch", torch, (106, 144)),
        ("umbrella", umbrella, (165, 240)),
        ("phone", phone, (24, 12)),
    ]:
        fn().write(dst, key, limit)


if __name__ == "__main__":
    if "--" not in sys.argv or len(sys.argv) - sys.argv.index("--") != 2:
        raise SystemExit("provide a destination directory after --")
    build(Path(sys.argv[-1]))
