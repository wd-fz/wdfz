#!/usr/bin/env python3
"""Bind generated art cells to stable game IDs; PNGs are kept unchanged."""
import json
from pathlib import Path
import struct
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / "assets/ui/illustrations"
SHEETS = [
    ("visitor_items.svg", "items", 3, 1, ["id_sam", "id_jensen", "power_bank"]),
    ("items_01", "items", 4, 4, [
        "card", "phone", "chalk", "map", "key", "torch", "brolly", "coat",
        "pill", "notebook", "pen", "snack", "battery", "compass", "metronome", "goggles",
    ]),
    ("items_02", "items", 4, 4, [
        "hw", "coin", "usb", "watch", "memo", "roomkey", "coil", "lens",
        "vial", "atlas", "elixir", "seal", "leave", "paper", "medkit", "small_knife",
    ]),
    ("items_03", "items", 3, 3, [
        "top", "archivekey", "broadcastkey", "broadcastfuse", "notice_fake",
        "notice1", "notice2", "notice3", "notice4",
    ]),
    ("talents", "talents", 4, 2, ["tech", "code", "drive", "night", None, "immune", "ear", "random"]),
    ("phone_apps", "phone", 4, 2, ["home", "wireless", "location", "sync", "container", "camera", "plane", "battery"]),
]


def main():
    manifest = {}
    expansion = json.loads((ART / "expansion_sheets.json").read_text(encoding="utf-8"))
    for sheet, group, columns, rows, ids in SHEETS + expansion:
        entries = manifest.setdefault(group, {})
        source = ART / "atlases" / (sheet if sheet.endswith(".svg") else sheet + ".png")
        if len(ids) != columns * rows:
            raise ValueError(f"Invalid sheet: {sheet}")
        if source.suffix == ".svg":
            root = ElementTree.parse(source).getroot()
            width, height = int(root.attrib["width"]), int(root.attrib["height"])
        else:
            header = source.read_bytes()[:24]
            if header[:8] != b"\x89PNG\r\n\x1a\n":
                raise ValueError(f"Invalid PNG: {source}")
            width, height = struct.unpack(">II", header[16:24])
        folder = ART / group
        folder.mkdir(exist_ok=True)
        for index, name in enumerate(ids):
            if name is None:
                continue
            x = (index % columns) * width / columns
            y = (index // columns) * height / rows
            w, h = width / columns, height / rows
            # The memory tiles show the entire scene. Badges frame one
            # recognisable detail so the two screens read at different sizes.
            if sheet == "v080_campus" and group == "memories":
                x, y, w, h = x + 4, y + 4, w - 8, h - 8
            elif sheet == "v080_campus" and group == "achievements":
                x += (16, 235, 135, 4, 68, 94, 100, 116)[index]
                y += 26
                w = h = 270
            elif name == "h.rain_moth":
                x, y, w, h = x + 32, y + 32, w - 64, h - 64
            if x < 0 or y < 0 or x + w > width + 1e-6 or y + h > height + 1e-6:
                raise ValueError(f"Invalid art region: {group}/{name}")
            filename = name.replace(":", "_").replace(".", "_")
            resource = folder / f"{filename}.tres"
            if name in entries or "res://" + resource.relative_to(ROOT).as_posix() in entries.values():
                raise ValueError(f"Duplicate art ID or filename: {group}/{name}")
            texture_path = "res://" + source.relative_to(ROOT).as_posix()
            resource.write_text(
                '[gd_resource type="AtlasTexture" load_steps=2 format=3]\n\n'
                f'[ext_resource type="Texture2D" path="{texture_path}" id="1"]\n\n'
                '[resource]\natlas = ExtResource("1")\n'
                f'region = Rect2({x:g}, {y:g}, {w:g}, {h:g})\n'
                'filter_clip = true\n', encoding="utf-8",
            )
            entries[name] = "res://" + resource.relative_to(ROOT).as_posix()
    known_items = set(json.loads((ROOT / "assets/campus/layout/campus.json").read_text())["items"])
    if known_items != set(manifest["items"]):
        raise ValueError("Art IDs must cover the complete item catalog")
    (ART / "catalog.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("Art resources: " + ", ".join(f"{group}: {len(entries)}" for group, entries in manifest.items()))


if __name__ == "__main__":
    main()
