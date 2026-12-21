"""Reuse identical static byte ranges without sharing editable accessors."""

import json
import struct

from glbio import Glb


def share(path, *, small_first=False):
    source = Glb(path)
    doc = source.doc
    assert len(doc["buffers"]) == 1
    seen = {}
    packed = bytearray()
    expected = []
    for view in doc["bufferViews"]:
        start = view.get("byteOffset", 0)
        data = bytes(source.bin[start : start + view["byteLength"]])
        expected.append(data)
    # Small streams first keep offset fields compact enough to preserve
    # the original model and mesh names even for tightly packed assets.
    streams = sorted(expected, key=len) if small_first else expected
    for data in streams:
        if data not in seen:
            seen[data] = len(packed)
            packed.extend(data)
            packed.extend(b"\0" * (-len(packed) % 4))
    for view, data in zip(doc["bufferViews"], expected, strict=True):
        view["byteOffset"] = seen[data]
    doc["buffers"][0]["byteLength"] = len(packed)
    body = json.dumps(doc, separators=(",", ":")).encode()
    body += b" " * (-len(body) % 4)
    length = 28 + len(body) + len(packed)
    path.write_bytes(
        struct.pack("<4sIII4s", b"glTF", 2, length, len(body), b"JSON")
        + body
        + struct.pack("<I4s", len(packed), b"BIN\0")
        + packed
    )
    result = Glb(path)
    for view, data in zip(result.doc["bufferViews"], expected, strict=True):
        at, size = view["byteOffset"], view["byteLength"]
        assert bytes(result.bin[at : at + size]) == data
