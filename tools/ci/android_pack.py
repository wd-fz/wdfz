"""Prepare seekable Android scenes before Godot creates its asset index."""
import ctypes
import hashlib
from io import BytesIO
import re
import struct

from .package_size_report import PCK_HEADER, PCK_ENTRY, read_exact

BLOCK = 1024 * 1024


class SceneCompressor:
    """Use native Godot RSCC blocks for seekable, lossless scenes."""

    def __init__(self):
        # Linux Android builders already ship libzstd. Do not load it for other platforms.
        self.lib = ctypes.CDLL("libzstd.so.1")
        size, ptr = ctypes.c_size_t, ctypes.c_void_p
        for method, params in (("compressBound", [size]), ("decompress", [ptr, size, ptr, size]),
                               ("compress", [ptr, size, ptr, size, ctypes.c_int])):
            function = getattr(self.lib, "ZSTD_" + method)
            function.argtypes = params
            function.restype = size

    def decode(self, data, length):
        buf = ctypes.create_string_buffer(length)
        if self.lib.ZSTD_decompress(buf, length, data, len(data)) != length:
            raise ValueError("Invalid Android scene block")
        return buf.raw

    def encode(self, data):
        buf = ctypes.create_string_buffer(self.lib.ZSTD_compressBound(len(data)))
        length = self.lib.ZSTD_compress(buf, len(buf), data, len(data), 19)
        if length > len(buf):
            raise ValueError("Android scene compression failed")
        return buf[:length]

    def unpack(self, data):
        if not data.startswith(b"RSCC"):
            raise ValueError("Invalid Android scene header")
        if len(data) < 24 or data[-4:] != b"RSCC":
            raise ValueError("Invalid Android scene container")
        mode, block, length = struct.unpack_from("<III", data, 4)
        if mode != 2 or not 0 < block <= BLOCK or length > 512 * BLOCK:
            raise ValueError("Unsupported Android scene format")
        count = length // block + 1
        cursor = 16 + count * 4
        if cursor > len(data) - 4:
            raise ValueError("Invalid Android scene table")
        result = bytearray()
        for index in range(count):
            offset = 16 + 4 * index
            size, = struct.unpack_from("<I", data, offset)
            if not size or cursor + size > len(data) - 4:
                raise ValueError("Truncated Android scene block")
            chunk = data[cursor:cursor + size]
            cursor += size
            expected = min(block, length - index * block)
            raw = self.decode(chunk, expected)
            result.extend(raw)
        if cursor != len(data) - 4:
            raise ValueError("Trailing data in Android scene")
        return bytes(result)

    def compact(self, data):
        raw = self.unpack(data)
        block = min(BLOCK, len(raw) + 1)
        # An exact multiple must include Godot's final empty Zstandard frame.
        chunks = [self.encode(raw[i:i + block]) for i in range(0, len(raw) + 1, block)]
        sizes = struct.pack(f"<{len(chunks)}I", *map(len, chunks))
        candidate = b"RSCC" + struct.pack("<III", 2, block, len(raw)) + sizes + b"".join(chunks) + b"RSCC"
        if len(candidate) >= len(data):
            return data
        if self.unpack(candidate) != raw:
            raise ValueError("Android scene round trip failed")
        return candidate


def stage_scenes(root, stage):
    """Use this checkout's imports, never stale files from a previous export."""
    codec = SceneCompressor()
    destination = stage / "scenes"
    destination.mkdir()
    sources = {p: "assets/campus/resident/" + p.name for p in (stage / "exterior").glob("out_*.scn")}
    for record in (root / "assets").rglob("*.glb.import"):
        model = record.with_suffix("")
        if not model.is_file() or "campus_q4" in record.parts:
            continue
        match = re.search(r'^path="res://\.godot/imported/([^/"]+\.scn)"$', record.read_text(), re.M)
        if match:
            path = root / ".godot/imported" / match[1]
            if path.is_file():
                sources[path] = model.relative_to(root).as_posix() + ".packed.scn"
    expected = {}
    for source, target in sources.items():
        original = source.read_bytes()
        if not original.startswith(b"RSCC"):
            continue
        data = codec.compact(original)
        (destination / source.name).write_bytes(data)
        expected["assets/" + target] = hashlib.sha256(data).hexdigest()
    return expected


def verify_index(archive, scenes):
    """Check Godot 4.7's sparse PCK against the final signed Android assets."""
    if len(archive.namelist()) != len(set(archive.namelist())):
        raise ValueError("Duplicate APK path")
    stream = BytesIO(archive.read("assets/assets.sparsepck"))
    magic, version, _, _, _, flags, base = PCK_HEADER.unpack(read_exact(stream, PCK_HEADER.size))
    if (magic, version, flags, base) != (b"GDPC", 4, 6, 0):
        raise ValueError("Unsupported Android sparse PCK")
    directory, = struct.unpack("<Q", read_exact(stream, 8))
    stream.seek(directory)
    count, = struct.unpack("<I", read_exact(stream, 4))
    seen = set()
    for _ in range(count):
        length, = struct.unpack("<I", read_exact(stream, 4))
        path = "assets/" + read_exact(stream, length).rstrip(b"\0").decode("utf-8")
        offset, size, checksum, entry_flags = PCK_ENTRY.unpack(read_exact(stream, PCK_ENTRY.size))
        if offset or entry_flags or path in seen or "\0" in path:
            raise ValueError(f"Invalid sparse PCK entry: {path}")
        seen.add(path)
        data = archive.read(path)
        if len(data) != size or hashlib.md5(data, usedforsecurity=False).digest() != checksum:
            raise ValueError(f"Stale sparse PCK entry: {path}")
        if path in scenes and hashlib.sha256(data).hexdigest() != scenes[path]:
            raise ValueError(f"Android scene changed during export: {path}")
    if stream.read(1) or not scenes or not scenes.keys() <= seen:
        raise ValueError("Incomplete Android scene index")
    for name in archive.namelist():
        if name.startswith("assets/assets/") and not name.endswith("/") and name not in seen:
            raise ValueError(f"Unindexed Android asset: {name}")
    return count
