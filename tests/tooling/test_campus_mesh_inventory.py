import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from benchmarks import campus_mesh_inventory as inventory


class CampusMeshInventoryTests(unittest.TestCase):
    def test_named_nodes_preserve_parent_identity_across_reordering(self):
        door = {"name": "leaf", "extras": {"door_key": "room:1:2", "state": "closed", "c": 1, "r": 2}}
        original = inventory.node_table({"nodes": [{"name": "floor", "children": [1]}, door]}, "room")
        reordered = inventory.node_table({"nodes": [door, {"name": "floor", "children": [0]}]}, "room")
        self.assertEqual(original, reordered)
        self.assertEqual(original["leaf"]["door"], door["extras"])
        moved = inventory.node_table({"nodes": [{**door, "translation": [1, 0, 0]}]}, "room")
        self.assertNotEqual(original["leaf"]["transform_sha256"], moved["leaf"]["transform_sha256"])
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            inventory.node_table({"nodes": [door, door]}, "room")
        with self.assertRaisesRegex(ValueError, "hierarchy"):
            inventory.node_table({"nodes": [{"name": "floor", "children": [1]}]}, "room")

    def test_tier_equality_does_not_merge_layout_or_import_contracts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            campus = root / "assets/campus"
            layouts = campus / "layout"
            layouts.mkdir(parents=True)
            (campus / "room_models.json").write_text('{"other": "teach1"}')
            for room in ("teach1", "other"):
                (layouts / (room + ".json")).write_text(json.dumps({
                    "id": room, "doors": [{"key": room}], "boxes": [{"x": 1}],
                }))
            source = ROOT / "assets/campus/scenes/teach1.glb"
            for tier, directory in inventory.TIERS.items():
                dest = root / "assets" / directory / "scenes" / source.name
                dest.parent.mkdir(parents=True)
                shutil.copyfile(source, dest)
                dest.with_suffix(".glb.import").write_text("meshes/generate_lods=" + ("false" if tier == "Q0" else "true"))
            result = inventory.inventory(root)
            low = result["tiers"]["Q0"][0]
            high = result["tiers"]["Q3"][0]
            self.assertEqual(low["source_sha256"], hashlib.sha256(source.read_bytes()).hexdigest())
            self.assertEqual(low["primitives"], high["primitives"])
            self.assertNotEqual(low["mesh_import_settings"], high["mesh_import_settings"])
            self.assertIn("POSITION", low["primitives"][0]["attributes"])
            self.assertGreater(result["summary"]["cross_tier_geometry_groups"], 0)
            self.assertEqual(set(low["layouts"]), {"teach1", "other"})
            contracts = result["layout_contracts"]
            self.assertEqual(contracts["teach1"]["collision_sha256"], contracts["other"]["collision_sha256"])
            self.assertNotEqual(contracts["teach1"]["doors_sha256"], contracts["other"]["doors_sha256"])
            dest.rename(dest.with_name("wrong.glb"))
            with self.assertRaisesRegex(ValueError, "model sets differ"):
                inventory.inventory(root)
