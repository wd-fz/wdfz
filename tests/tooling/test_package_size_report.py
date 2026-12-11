import hashlib
import io
from pathlib import Path
import struct
import sys
import tempfile
import unittest
import warnings
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from ci import package_size_report


class PackageSizeReportTests(unittest.TestCase):
    def test_apk_counts_physical_bytes_and_follows_typed_paths(self):
        with tempfile.TemporaryDirectory() as folder:
            apk = Path(folder) / "game.apk"
            image = b"test texture" * 6
            with zipfile.ZipFile(apk, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                archive.writestr("assets/assets/campus_q1/copy.ctex", image)
                archive.writestr("assets/assets/campus_q3/copy.ctex", image)
                archive.writestr("assets/assets/characters/lin.glb.source", b"glTF")
                archive.writestr("assets/assets/campus_q3/copy.png.import",
                                 b'[remap]\npath.etc2="res://assets/campus_q3/copy.ctex"\n')
            digest = hashlib.sha256(apk.read_bytes()).hexdigest()
            report = package_size_report.audit_package(apk, {"bytes": apk.stat().st_size, "sha256": digest})
            self.assertEqual(report["overhead_bytes"] + report["stored_bytes"], apk.stat().st_size)
            self.assertEqual(report["exact_duplicate_groups"], 1)
            self.assertEqual(report["unresolved_import_targets"], 0)
            target, = report["imports"]["assets/campus_q3/copy.png.import"]
            self.assertEqual((target["format"], target["sha256"]), ("etc2", hashlib.sha256(image).hexdigest()))
            self.assertEqual(report["quality_tiers"]["Q1"]["entries"], 1)
            self.assertEqual(report["categories"]["original_model_fallback"]["content_bytes"], 4)
            with self.assertRaisesRegex(ValueError, "build metadata"):
                package_size_report.audit_package(apk, {"bytes": apk.stat().st_size, "sha256": "0" * 64})

    def test_duplicate_paths_and_corrupt_zip_are_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            archive_path = Path(folder) / "bad.zip"
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", UserWarning)
                with zipfile.ZipFile(archive_path, "w") as archive:
                    archive.writestr("same", b"first")
                    archive.writestr("same", b"second")
            with self.assertRaisesRegex(ValueError, "duplicate ZIP path"):
                package_size_report.audit_package(archive_path)
            with zipfile.ZipFile(archive_path, "w") as archive:
                archive.writestr("data", b"original")
            archive_path.write_bytes(archive_path.read_bytes().replace(b"original", b"modified", 1))
            with self.assertRaises(zipfile.BadZipFile):
                package_size_report.audit_package(archive_path)

    def test_pck_audits_different_container_and_detects_bad_data(self):
        name = b"assets/packed_textures/fixture.ctex\0"
        payload = b"texture"
        header = struct.pack("<4s5IQQ", b"GDPC", 4, 4, 7, 2, 2, 112, 128).ljust(112, b"\0")
        table = struct.pack("<II", 1, len(name)) + name + struct.pack(
            "<QQ16sI", 0, len(payload), hashlib.md5(payload, usedforsecurity=False).digest(), 0,
        )
        data = header + payload.ljust(16, b"\0") + table
        report = package_size_report.inspect_pck(io.BytesIO(data), len(data))
        self.assertEqual(report["optimizer_payload"]["unique_textures"], 1)
        self.assertEqual((report["format"], report["stored_bytes"]), ("pck", len(payload)))
        self.assertEqual(report["container_bytes"] - report["stored_bytes"], report["overhead_bytes"])
        with self.assertRaisesRegex(ValueError, "checksum"):
            corrupt = data.replace(payload, b"changed", 1)
            package_size_report.inspect_pck(io.BytesIO(corrupt), len(corrupt))
