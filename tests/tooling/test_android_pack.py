import hashlib
from io import BytesIO
from pathlib import Path
import struct
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from ci import android_pack as android


class AndroidPackTests(unittest.TestCase):
    @unittest.skipUnless(sys.platform.startswith("linux"), "Android exporter uses Linux libzstd")
    def test_native_scene_blocks_and_stage(self):
        codec = android.SceneCompressor()
        raw = b"geometry" * 512
        block = codec.encode(raw)
        tail = codec.encode(b"")
        for n in (1, 256, 257):
            sizes = struct.pack(f"<{n+1}I", *([len(block)] * n), len(tail))
            original = (b"RSCC" + struct.pack("<3I", 2, len(raw), len(raw)*n)
                        + sizes + block * n + tail + b"RSCC")
            result = codec.compact(original)
            self.assertLess(len(result), len(original))
            self.assertEqual(codec.unpack(result), raw * n)
        for corrupt in (original[:12], original[:-5] + b"RSCC", original + b"RSCC"):
            with self.assertRaises(ValueError):
                codec.compact(corrupt)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            model = root / "assets/room.glb"
            model.parent.mkdir()
            model.touch()
            (root / "assets/room.glb.import").write_text('path="res://.godot/imported/room.glb-id.scn"\n')
            cache = root / ".godot/imported"
            cache.mkdir(parents=True)
            (cache / "room.glb-id.scn").write_bytes(original)
            (cache / "stale.scn").write_bytes(b"RSCC")
            (root / "exterior").mkdir()
            (root / "exterior/out_0.scn").write_bytes(original)
            expected = android.stage_scenes(root, root)
            self.assertEqual(set(expected), {"assets/assets/room.glb.packed.scn", "assets/assets/campus/resident/out_0.scn"})
            self.assertEqual((root / "scenes/room.glb-id.scn").read_bytes(), result)
            self.assertEqual((cache / "room.glb-id.scn").read_bytes(), original)

    def test_sparse_index_must_match_real_assets(self):
        payload = b"scene"
        path = b"assets/model.scn"
        index = struct.pack("<4s5IQQ", b"GDPC", 4, 4, 7, 2, 6, 0, 104) + bytes(64)
        index += struct.pack("<II", 1, len(path)) + path
        index += struct.pack("<QQ16sI", 0, len(payload), hashlib.md5(payload, usedforsecurity=False).digest(), 0)
        name = "assets/" + path.decode()
        scenes = {name: hashlib.sha256(payload).hexdigest()}
        for body in (payload, b"stale"):
            with zipfile.ZipFile(BytesIO(), "w") as apk:
                apk.writestr("assets/assets.sparsepck", index)
                apk.writestr(name, body)
                if body != payload:
                    with self.assertRaisesRegex(ValueError, "Stale"):
                        android.verify_index(apk, scenes)
                    continue
                self.assertEqual(android.verify_index(apk, scenes), 1)
                with self.assertRaisesRegex(ValueError, "changed"):
                    android.verify_index(apk, {name: "incorrect"})
                apk.writestr("assets/assets/packed_fallback/sample.bin", b"extra")
                with self.assertRaisesRegex(ValueError, "Unindexed"):
                    android.verify_index(apk, scenes)
