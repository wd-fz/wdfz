import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from ci import fallback_sources


def fixture(image, note):
    binary = note + image
    document = json.dumps({
        "asset": {"version": "2.0"},
        "buffers": [{"byteLength": len(binary)}],
        "bufferViews": [{"buffer": 0, "byteOffset": len(note), "byteLength": len(image)}],
        "images": [{"bufferView": 0, "mimeType": "image/png"}],
    }).encode()
    document += b" " * (-len(document) % 4)
    binary += b"\0" * (-len(binary) % 4)
    prefix = struct.pack("<4sIII4s", b"glTF", 2, 28 + len(document) + len(binary), len(document), b"JSON")
    return prefix + document + struct.pack("<I4s", len(binary), b"BIN\x00") + binary


class FallbackSourcesTests(unittest.TestCase):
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
