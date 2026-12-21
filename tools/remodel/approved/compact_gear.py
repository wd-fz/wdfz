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
        if (
            n.dot(
                Vector(self.normals[i])
                + Vector(self.normals[j])
                + Vector(self.normals[k])
            )
            < 0
        ):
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
    # The barrel has the same grip and a flared head matching the inspected
    # light. Two flat n-gons free a full ring for the collar and the groove.
    mesh = Surface()
    sides = 9

    def ring(y, radius, color, slope, disc=0):
        start = len(mesh.vertices)
        for i in range(sides):
            a = math.tau * i / sides + math.pi / 18
            x, z = math.cos(a), math.sin(a)
            rgb = color if isinstance(color, str) else color[i % len(color)]
            n = (x, slope, z) if not disc else (0.22 * x, disc, 0.22 * z)
            mesh.point((radius * x, y, radius * z), rgb, n)
        return start

    prev = None
    for y, radius, color, slope in [
        (-122.6, 25.0, "414a50", -2.3),
        (-125.0, 33.0, "171b1d", -0.75),
        (-96.4, 33.95, ("464e55", "30383c", "2d3437"), 0.11),
        (-95.0, 31.5, "090c0d", 1.3),
        (-86.0, 31.2, "485057", 0.21),
        (-50.0, 18.0, ("12181d", "1c2024", "191e22"), 0.18),
        (69.0, 17.85, ("393f43", "222629", "2c3236"), -0.15),
        (97.0, 19.25, "171a1d", 0.28),
    ]:
        row = ring(y, radius, color, slope)
        if prev is not None:
            mesh.strips(prev, row, sides)
        prev = row
    for y, radius, color, axis in [
        (
            -122.6,
            25.0,
            (
                "dce4e7",
                "637479",
                "829198",
                "92a5ad",
                "eff4f6",
                "b1c4cd",
                "d9e1e5",
                "46606c",
                "5b6b78",
            ),
            -1,
        ),
        (97.0, 19.25, "272b2e", 1),
    ]:
        row = ring(y, radius, color, 0.0, axis)
        for i in range(1, sides - 1):
            mesh.tri(row, row + i, row + i + 1)
    return mesh


def umbrella():
    mesh = Surface()
    # Split each panel into a narrow rib and two fabric spans.
    peak = mesh.point((0, 574, 0), "181c1d", (0, 1, 0))
    for row, (r, y, slope) in enumerate(
        [(148, 557, 0.245), (309, 499, 0.51), (436, 430, 0.75)]
    ):
        first = len(mesh.vertices)
        for i in range(24):
            rib, place = divmod(i, 3)
            a = (rib + [0.0, 0.022, 0.5][place]) * math.tau / 8
            x, z = math.cos(a), math.sin(a)
            rr = r * [1.0, 0.999, 0.945][place]
            height = y + ([0.0, -2.5, [2.8, 5.1, 12.5][row]][place])
            color = [
                ["141a20", "394048", "23272d"],
                ["0b1013", "44484e", "222732"],
                ["0b0d11", "252931", "181b1e"],
            ][row][place]
            ridge = [0.142, -0.055, 0.0][place] * [1.3, 1.7, 1.73][row]
            mesh.point(
                (x * rr, height, z * rr),
                color,
                (x * slope - z * ridge, 1.0, z * slope + x * ridge),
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
        for k in (-2.05, 2.05):
            mesh.point((x * 2 - z * k, 390, z * 2 + x * k), "555f6a", n)
        mesh.point((x * 239, 527, z * 239), "9b9fa1", n)
        mesh.tri(base, base + 1, base + 2)
    # Five-sided steel shaft, ferrule and a continuous curved handle.
    rings = [
        (0, 573, 3.4, "9099a3"),
        (0, 390, 4.5, "838899"),
        (0, 64, 4.35, "717781"),
        (0, 54, 9.2, "202323"),
        (0, -44, 9.2, "191715"),
        (0, -64, 9.1, "131214"),
        (-8, -84, 9.1, "292420"),
        (-29, -93, 9.1, "19181a"),
        (-50, -84, 9.1, "221e1c"),
        (-58, -64, 9.1, "312b28"),
        (-58, -41, 9.6, "171717"),
    ]
    for i, (x, y, r, color) in enumerate(rings):
        first = len(mesh.vertices)
        tangent = Vector(rings[min(i + 1, len(rings) - 1)][:2]) - Vector(
            rings[max(i - 1, 0)][:2]
        )
        tangent.normalize()
        for j in range(5):
            a = j * math.tau / 5
            n = Vector((-tangent.y * math.cos(a), tangent.x * math.cos(a), math.sin(a)))
            mesh.point(Vector((x, y, 0)) + n * r, color, n)
        if i:
            mesh.strips(first - 5, first, 5)
        else:
            pole = first
    mesh.disk(mesh.point((0, 583, 0), "30333b", (0, 1, 0)), pole, 5)
    mesh.disk(mesh.point((-58, -40, 0), "6a6d77", (0, 1, 0)), first, 5)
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

                # Model an anodised aluminium edge with a soft return into
                # the black glass. The four face normals retain a reflection
                # as the camera orbits. No separate emissive screen.
                bevel = [0.68, 0.64, 0.28] if axis == 2 else [0.29, 0.29, 0.58]
                normal = [
                    direction[i] * (1.0 if i == axis else bevel[i]) for i in range(3)
                ]
                if axis == 2:
                    c = (
                        (
                            ("425762" if a < 0 else "151e23")
                            if b > 0
                            else ("07090d" if a < 0 else "0e151a")
                        )
                        if side > 0
                        else ("222831" if b > 0 else "101418")
                    )
                else:
                    c = (
                        ("83909d" if direction[1] > 0 else "555b63")
                        if direction[2] > 0
                        else "1b2026"
                    )
                mesh.point(pt, c, normal)
            mesh.tri(first, first + 1, first + 2)
            mesh.tri(first, first + 2, first + 3)
    return mesh


def build(dst):
    dst.mkdir(parents=True, exist_ok=True)
    for key, fn, limit in [
        ("torch", torch, (92, 140)),
        ("umbrella", umbrella, (154, 238)),
        ("phone", phone, (24, 12)),
    ]:
        fn().write(dst, key, limit)


if __name__ == "__main__":
    if "--" not in sys.argv or len(sys.argv) - sys.argv.index("--") != 2:
        raise SystemExit("provide a destination directory after --")
    build(Path(sys.argv[-1]))
