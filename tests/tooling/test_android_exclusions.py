"""Keep Android's retired art list narrow, including references resolved at runtime."""
import configparser
from fnmatch import fnmatchcase
import json
from pathlib import Path
import re
import struct
import unittest
from urllib.parse import unquote


ROOT = Path(__file__).resolve().parents[2]
FINISHES = set("H01 H02 H03 H04 H05 H06 H07 H08 H09 I01 I03 I05 I06 I07 I09 O01 O02".split())
HAND = re.compile(r"assets/campus/hands/articulated/(lin|qiao|shen|xu)_[LR]_(Hand skin|School sleeve|Sewn cuff)\.jpg")


def retired(path):
    if path == "assets/ui/menu_photo.jpg" or HAND.fullmatch(path):
        return True
    match = re.fullmatch(r"assets/campus/finishes/(?:maps/)?([A-Z]\d\d)(?:\.tres|(?:_normal|_orm|_detail)?\.png)", path)
    return bool(match and match[1] in FINISHES)


# ReferenceFinishes constructs paths from slot IDs, including those read from
# glTF material names and the instance lookup JSON. Check the IDs, not just paths.
REFERENCE = re.compile(
    r'(?<![a-zA-Z0-9])(?:' + "|".join(sorted(FINISHES)) + r')(?![a-zA-Z0-9])'
    r'|menu_photo\.jpg|hands/articulated/(?!skin_detail/)'
    r'|_(?:Hand skin|School sleeve|Sewn cuff)\.jpg'
    r'|["\x27](?:[HIO]0?%0?2?[ds]|%s%02d)|["\x27][HIO]0?["\x27]\s*\+'
)


class AndroidExclusionTests(unittest.TestCase):
    def test_only_retired_art_is_removed_and_only_on_android(self):
        config = configparser.ConfigParser(interpolation=None)
        config.read(ROOT / "export_presets.cfg", encoding="utf-8")
        files = {path.relative_to(ROOT).as_posix() for path in (ROOT / "assets").rglob("*")
                 if path.is_file() and path.suffix != ".import"}
        expected = {path for path in files if retired(path)}
        self.assertEqual({Path(p).stem for p in expected if p.endswith(".tres")}, FINISHES)
        android = set()
        for section in config.sections():
            if section.endswith(".options"):
                continue
            preset = config[section]
            filters = preset["exclude_filter"].strip('"').split(",")
            matches = {path for path in files if any(fnmatchcase(path.lower(), pattern.lower()) for pattern in filters)}
            if preset["platform"] == '"Android"':
                android.add(preset["name"].strip('"'))
                # Existing shared exclusions include the retired model tier and authoring indexes.
                selected = {path for path in matches if path.startswith((
                    "assets/campus/finishes/", "assets/campus/hands/", "assets/ui/"))
                    and path.endswith((".tres", ".png", ".jpg", ".webp", ".svg", ".glb"))}
                self.assertSetEqual(selected, expected, section)
            else:
                self.assertFalse(matches & expected, section)
        self.assertEqual(android, {"Android Debug", "Android Release"})

    def test_no_runtime_references(self):
        suffixes = {".gd", ".tscn", ".tres", ".json", ".gdshader", ".gdshaderinc", ".godot"}
        paths = [ROOT / "project.godot"]
        for folder in ("game", "assets", "content", "addons/package_optimizer"):
            paths.extend(p for p in (ROOT / folder).rglob("*") if p.is_file() and p.suffix in suffixes)
        for path in paths:
            name = path.relative_to(ROOT).as_posix()
            if not retired(name):
                self.assertIsNone(REFERENCE.search(path.read_text(encoding="utf-8")), name)

    def test_no_glb_references(self):
        for path in (ROOT / "assets").rglob("*.glb"):
            with path.open("rb") as stream:
                magic, version, _, length, kind = struct.unpack("<4sIII4s", stream.read(20))
                self.assertEqual((magic, version, kind), (b"glTF", 2, b"JSON"))
                document = json.loads(stream.read(length))
            # Include URI-escaped spaces and JSON-escaped characters in model dependencies.
            self.assertIsNone(REFERENCE.search(unquote(json.dumps(document))), path.relative_to(ROOT))
