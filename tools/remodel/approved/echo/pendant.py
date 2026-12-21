"""Put the existing eleventh surface under the knot without another material."""

from wraith import chart

from . import poise, tail
from .coif import HINGE


def install(a, fall, seated, pivot):
    v, f, u, n = tail.finish(fall, seated)
    chart.install(a.parts[10], v - HINGE, f, u, n)
    face = next(node for node in a.doc["nodes"] if node["name"] == "Visage")
    assert not face.get("children")
    face["children"] = [len(a.doc["nodes"])]
    prim = a.doc["meshes"][face["mesh"]]["primitives"].pop()
    a.doc["nodes"].append(
        {
            "name": "Ponytail",
            "mesh": len(a.doc["meshes"]),
            "translation": poise.elastic(HINGE, pivot, seated).tolist(),
        }
    )
    a.doc["meshes"].append({"name": "Ponytail", "primitives": [prim]})
