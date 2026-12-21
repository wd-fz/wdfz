"""Observations in the original camera coordinates, without resizing."""

import json
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from compare_match import foreground, reference_mask, views
from pixel_review import references

TOOL = Path(__file__).resolve().parents[1]
PEOPLE = json.loads((TOOL / "reference_views.json").read_text())
BOUNDS = {
    # Lower head, upper face. A fixed division in world millimetres on
    # the original cameras, used only for diagnostics. A fringe and
    # sideburns may cross this height, so report the entire head as well.
    "lin": (1475, 1625),
    "shen": (1467, 1615),
    "qiao": (1465, 1638),
    "xu": (1445, 1605),
    "class_boy": (1440, 1608),
    "class_girl": (1424, 1610),
    "teacher": (1450, 1638),
}


def capture(path):
    with Image.open(path) as im:
        if im.format != "PNG":
            raise ValueError(path)
        return np.asarray(im.convert("RGB"), dtype=np.int16)


class Observations:
    def __init__(self, root, before):
        self.files = references(root)
        self.before = before
        self.target = lru_cache(maxsize=10)(self._target)
        # R06 and X04 both contain a teacher. A name alone is ambiguous.
        self.views = {
            (sheet[0], name): (sheet, rect, path, mask)
            for sheet, name, rect, path, mask in views()
        }
        if len(self.views) != 105:
            raise ValueError("Duplicate reference cell")

    def _target(self, family, key):
        sheet, rect, path, segmented = self.views[family, key]
        with Image.open(self.files[sheet]) as im:
            original = im.crop(rect).convert("RGB")
        rgb = np.asarray(original)
        mask = None
        if segmented:
            past = capture(self.before / path)
            if past.shape != rgb.shape:
                raise ValueError(f"Wrong size: {path}")
            # GrabCut uses a global RNG. Reset it for every call to avoid
            # coupling the masks to argument order and which actors ran.
            cv2.setRNGSeed(17)
            hint = foreground(sheet, past).astype(np.uint8)
            mask = reference_mask(original, hint).astype(bool)
        return rgb, mask

    def materials(self, role, family, params, folder):
        for shot in params:
            name = shot["name"]
            key = role + "-" + name
            if (family, key) not in self.views:
                continue
            sheet, _, path, _ = self.views[family, key]
            source, mask = self.target(family, key)
            frame = capture(folder / path)
            if frame.shape != source.shape:
                raise ValueError(f"Wrong size: {path}")
            fg = foreground(sheet, frame)
            if mask is not None:
                fg &= mask
            yield shot, source, frame, fg

    def diagnostics(self, role, folder):
        """No fitting during this check. Keep the same foreground in both runs."""
        for shot in PEOPLE[role]:
            name = shot["name"]
            key = role + "-" + name
            sheet, _, path, _ = self.views["R", key]
            original, mask = self.target("R", key)
            h, w = mask.shape
            lo, hi = BOUNDS[role]
            height = 1000 * (
                (h / 2.0 - np.arange(h)[:, None] - 0.5) * shot["size"] / h
                + shot["centre"][1]
            )
            support = {
                "subject": mask,
                "head": mask & (height >= lo),
                "crown": mask & (height >= hi),
                "face": mask & (height >= lo) & (height < hi),
                "body": mask & (height < lo),
            }
            row = {"sheet": sheet, "actor": role, "angle": name, "pixels": w * h}
            for pre, root in (("before", self.before), ("after", folder)):
                a = capture(root / path)
                if a.shape != original.shape or a.std() < 1.0:
                    raise ValueError(f"Incomplete capture: {root / path}")
                f = foreground(sheet, a)
                residual = abs(a - original)
                row[pre + "_different"] = int(np.any(residual != 0, axis=2).sum())
                row[pre + "_absolute_rgb"] = int(residual.sum())
                row[pre + "_iou"] = np.count_nonzero(mask & f) / np.count_nonzero(
                    mask | f
                )
                for region, where in support.items():
                    if not where.any():
                        raise ValueError(f"Empty mask: {key}/{region}")
                    row[region + "_pixels"] = int(where.sum())
                    row[pre + "_" + region] = float(residual[where].mean())
            yield row
