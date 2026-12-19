import hashlib
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from ci import fallback_sources


def fixture(image, note):
    binary = note + image
    return make_glb(binary, [{"buffer": 0, "byteOffset": len(note), "byteLength": len(image)}],
                    [{"bufferView": 0, "mimeType": "image/png"}])


def geometry(binary, spans):
    return make_glb(binary, [{"buffer": 0, "byteOffset": off, "byteLength": size} for off, size in spans], [])


def make_glb(binary, views, images):
    document = json.dumps({
        "asset": {"version": "2.0"},
        "buffers": [{"byteLength": len(binary)}],
        "bufferViews": views,
        "images": images,
    }).encode()
    document += b" " * (-len(document) % 4)
    binary += b"\0" * (-len(binary) % 4)
    prefix = struct.pack("<4sIII4s", b"glTF", 2, 28 + len(document) + len(binary), len(document), b"JSON")
    return prefix + document + struct.pack("<I4s", len(binary), b"BIN\x00") + binary


class FallbackSourcesTests(unittest.TestCase):
    def test_raw_png_set_follows_actual_glb_references(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            scenes = root / "assets/campus_q0/scenes"
            textures = scenes.parent / "textures"
            scenes.mkdir(parents=True)
            textures.mkdir()
            (textures / "unused.png").touch()
            room = scenes / "room.glb"
            image = {"uri": "../textures/used%20map.png"}
            room.write_bytes(make_glb(b"", [], [image, image]))
            with self.assertRaisesRegex(ValueError, "external image"):
                fallback_sources.external_images(root)
            used = textures / "used map.png"
            used.touch()
            self.assertEqual(fallback_sources.external_images(root), [used])


    @unittest.skipUnless(sys.platform.startswith("linux"), "Android exporter uses Linux libzstd")
    def test_compact_stages_verified_shared_and_standalone_models(self):
        shared = b"WDZ1" + bytes(256 * 1024)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / "assets/characters"
            folder.mkdir(parents=True)
            models = {
                "a": fixture(shared, b"a" * 256000),
                "b": fixture(shared, b"b" * 256000),
                "c": fixture(b"unique", b"c" * 256000),
            }
            for name, raw in models.items():
                (folder / f"{name}.glb").write_bytes(raw)
            dest = root / "staged"
            stats = fallback_sources.stage(root, dest, compact=True)
            self.assertEqual((stats["models_shared"], stats["compressed_files"]), (2, 4))
            self.assertEqual(stats["bytes_after"], sum(p.stat().st_size for p in dest.rglob("*") if p.is_file()))
            for name, raw in models.items():
                packed = (dest / "assets/characters" / f"{name}.glb.source").read_bytes()
                self.assertEqual(fallback_sources.is_shared(packed), name != "c")
                restored = fallback_sources.restore_original(packed, lambda key: (dest / "chunks" / key).read_bytes())
                self.assertEqual(restored, raw)
                # Legacy shared buffers are arbitrary binary, even when their prefix looks like a frame.
                self.assertEqual(fallback_sources.restore_original(packed, lambda key: shared), raw)
            chunk = next((dest / "chunks").iterdir()).read_bytes()
            self.assertLess(len(chunk), len(zlib.compress(shared, 9)) - 6)
            self.assertFalse(fallback_sources.is_shared(chunk))

    @unittest.skipUnless(sys.platform.startswith("linux"), "Android exporter uses Linux libzstd")
    def test_compressed_fallback_limits_and_integrity(self):
        small = hashlib.sha256(b"small").digest() * 8
        self.assertEqual(fallback_sources._compact(small), small)
        frame = fallback_sources._compact(b"glTF" + bytes(256000))
        self.assertTrue(frame.startswith(fallback_sources.ZSTD))
        with self.assertRaisesRegex(ValueError, "Truncated"):
            fallback_sources.restore_original(frame[:20], None)
        with self.assertRaisesRegex(ValueError, "length"):
            fallback_sources.restore_original(frame[:8] + struct.pack("<I", 0xffffffff) + frame[12:], None)
        with self.assertRaisesRegex(ValueError, "Damaged"):
            fallback_sources.restore_original(frame[:12] + bytes(32) + frame[44:], None)

    def test_identical_adjacent_buffers_share_one_chunk_without_images(self):
        block = fallback_sources.MIN_BUFFER_BYTES
        a, b = b"a" * block, b"b" * block
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / "assets/characters"
            folder.mkdir(parents=True)
            dest = root / "staged"
            inputs = {}
            for i in range(2):
                path = folder / f"{i}.glb"
                inputs[path] = geometry(a + b + bytes([i]) * 8, [(0, block), (block, block), (block * 2, 8)])
                path.write_bytes(inputs[path])
            original = fallback_sources.stage(root, root / "images", include_buffers=False)
            self.assertEqual(original["models_shared"], 0)
            stats = fallback_sources.stage(root, dest)
            self.assertEqual((stats["models_shared"], stats["unique_images"], stats["unique_buffers"]), (2, 0, 1))
            self.assertEqual(next((dest / "chunks").iterdir()).read_bytes(), a + b)
            for path, raw in inputs.items():
                packed = (dest / path.relative_to(root)).with_suffix(".glb.source").read_bytes()
                restored = fallback_sources.restore_original(packed, lambda name: (dest / "chunks" / name).read_bytes())
                self.assertEqual(restored, raw)

    def test_views_with_different_neighbours_stay_separate(self):
        block = fallback_sources.MIN_BUFFER_BYTES
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / "assets/characters"
            folder.mkdir(parents=True)
            for index, order in enumerate((b"ab", b"ab", b"ba")):
                raw = geometry(b"".join(bytes([b]) * block for b in order), [(0, block), (block, block)])
                (folder / f"{index}.glb").write_bytes(raw)
            stats = fallback_sources.stage(root, root / "stage")
            self.assertEqual((stats["models_shared"], stats["unique_buffers"]), (3, 2))

    def test_overlap_aliases_gaps_and_bounds(self):
        size = fallback_sources.MIN_BUFFER_BYTES
        raw = b"x" * (4 * size)
        views = [(0, 2*size), (size, size), (2*size + 4, size), (2*size + 4, size)]
        spans = fallback_sources._spans(geometry(raw, views), True)
        self.assertEqual(len(spans), 1)
        self.assertEqual(spans[0][1:], (size, False))
        with self.assertRaisesRegex(ValueError, "outside"):
            fallback_sources._spans(geometry(raw, [(4*size - 1, size)]), True)

    def test_two_models_restore_exact_originals(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            models = root / "assets/characters"
            models.mkdir(parents=True)
            image = bytes(range(256)) * 2
            originals = {
                "a": fixture(image, b"first"),
                "b": fixture(image, b"different retained bytes"),
                "c": fixture(b"unique image", b"third"),
            }
            for name, content in originals.items():
                (models / (name + ".glb")).write_bytes(content)
            destination = root / "stage"
            stats = fallback_sources.stage(root, destination)
            self.assertEqual((stats["models_shared"], stats["unique_images"]), (2, 1))
            self.assertLess(stats["bytes_after"], stats["bytes_before"])
            chunk = next((destination / "chunks").iterdir())
            self.assertEqual(chunk.read_bytes(), image)
            for name in ("a", "b"):
                packed = (destination / "assets/characters" / (name + ".glb.source")).read_bytes()
                self.assertEqual(fallback_sources.restore_original(packed, lambda file: chunk.read_bytes()), originals[name])
                with self.assertRaisesRegex(ValueError, "damaged"):
                    fallback_sources.restore_original(packed, lambda file: bytes(len(image)))
            self.assertFalse((destination / "assets/characters/c.glb.source").exists())
            self.assertEqual(fallback_sources.restore_original(originals["c"], None), originals["c"])

    def test_rejects_truncated_or_overlapping_tables(self):
        with self.assertRaisesRegex(ValueError, "Truncated"):
            fallback_sources.restore_original(fallback_sources.MAGIC, None)
        broken = fallback_sources.HEADER.pack(fallback_sources.MAGIC, 128, 4)
        with self.assertRaisesRegex(ValueError, "table"):
            fallback_sources.restore_original(broken, None)
        broken = fallback_sources.HEADER.pack(fallback_sources.MAGIC, 128, 1)
        broken += fallback_sources.RECORD.pack(127, 2, bytes(32))
        with self.assertRaisesRegex(ValueError, "span"):
            fallback_sources.restore_original(broken, None)
