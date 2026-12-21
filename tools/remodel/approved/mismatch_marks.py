"""Mark where a rebuilt model's silhouette departs from its approved reference window.

For every reference window this writes one sheet: the reference, the Godot frame rendered at the
same orthographic camera, and the reference with both outlines (red = reference, cyan = model).
Regions where only one of the two silhouettes is present are boxed and numbered:
  red box  – the reference has volume there that the model lacks (model too narrow / short / missing part)
  cyan box – the model has volume the reference does not (model too wide / long / extra part)
The reference silhouette is found with GrabCut seeded by the model silhouette, so a box means the
outlines disagree by more than ``--min-area`` pixels after a small opening; it does not judge colour,
texture or facial detail. Those are listed by hand in docs/建模与原图差异标注.md.

Usage (from the repository root; the PDF is the v0.7.2 release attachment):
  python3 tools/remodel/approved/mismatch_marks.py <pages dir from pdfimages> <frames dir> <out dir>
<pages dir> holds pNN-000.jpg as written by ``pdfimages -j -f NN -l NN <pdf> <dir>/pNN``.
<frames dir> holds R/<role>/<view>.png from capture_people.py and X/shots/<tag>.png from
entities/capture.py (WDFZ_NATIVE_CELLS=1).
"""
import argparse
import csv
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from entities.cells import cells as entity_cells

PAGES = {"R01": 19, "R02": 20, "R03": 21, "R04": 22, "R05": 23, "R06": 26,
         "X01": 27, "X02": 28, "X03": 29, "X04": 30, "X05": 31, "X06": 32, "X07": 33, "X08": 34, "X09": 36}
PEOPLE = {
    "R01": ("lin", [(1, 382), (386, 663), (667, 1038), (1041, 1535)]),
    "R02": ("shen", [(0, 352), (355, 665), (667, 1010), (1013, 1535)]),
    "R03": ("qiao", [(0, 380), (386, 667), (673, 1032), (1039, 1535)]),
    "R04": ("xu", [(1, 363), (367, 654), (659, 1003), (1007, 1535)]),
    "R06": ("teacher", [(1, 376), (379, 645), (648, 1013), (1016, 1535)]),
}
ANGLES = ("front", "side", "back", "close")
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def windows():
    for name, (role, spans) in PEOPLE.items():
        for angle, (a, b) in zip(ANGLES, spans):
            yield name, f"{role}-{angle}", (a, 0, b + 1, 1024), f"R/{role}/{angle}.png"
    for j, role in enumerate(("class_boy", "class_girl")):
        for i, angle in enumerate(ANGLES):
            yield "R05", f"{role}-{angle}", (i * 384, j * 512, (i + 1) * 384, (j + 1) * 512), f"R/{role}/{angle}.png"
    for name, role, angle, rect in entity_cells():
        if name in ("X08", "X09"):
            continue  # close-up crops and scale line-ups: judged by hand, not by silhouette
        yield name, f"{role}-{angle}", rect, f"X/shots/{role}-{angle}.png"


def model_mask(frame):
    """Everything not connected to the picture border through the flat backdrop colour."""
    rgb = np.asarray(frame.convert("RGB")).astype(np.int16)
    bg = np.median(np.concatenate([rgb[:2].reshape(-1, 3), rgb[-2:].reshape(-1, 3),
                                   rgb[:, :2].reshape(-1, 3), rgb[:, -2:].reshape(-1, 3)]), axis=0)
    flat = (np.abs(rgb - bg).max(axis=2) <= 3).astype(np.uint8)
    h, w = flat.shape
    _, labels = cv2.connectedComponents(flat, connectivity=4)
    border = set(np.unique(np.concatenate([labels[0], labels[-1], labels[:, 0], labels[:, -1]]))) - {0}
    backdrop = np.isin(labels, list(border)) & (flat > 0)
    mask = (~backdrop).astype(np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    return mask


def reference_mask(ref, seed):
    img = cv2.cvtColor(np.asarray(ref.convert("RGB")), cv2.COLOR_RGB2BGR)
    h, w = seed.shape
    band = max(6, int(0.035 * max(h, w)))
    far = cv2.dilate(seed, np.ones((2 * band * 2 + 1,) * 2, np.uint8))
    core = cv2.erode(seed, np.ones((band + 1,) * 2, np.uint8))
    gc = np.full((h, w), cv2.GC_PR_BGD, np.uint8)
    gc[far == 0] = cv2.GC_BGD
    gc[seed > 0] = cv2.GC_PR_FGD
    gc[core > 0] = cv2.GC_FGD
    # the picture border is background in every window
    gc[:2], gc[-2:], gc[:, :2], gc[:, -2:] = cv2.GC_BGD, cv2.GC_BGD, cv2.GC_BGD, cv2.GC_BGD
    bgd, fgd = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
    cv2.grabCut(img, gc, None, bgd, fgd, 6, cv2.GC_INIT_WITH_MASK)
    mask = np.isin(gc, (cv2.GC_FGD, cv2.GC_PR_FGD)).astype(np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    return mask


def regions(only, min_area):
    only = cv2.morphologyEx(only, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n, labels, stats, _ = cv2.connectedComponentsWithStats(only, 8)
    found = []
    for i in range(1, n):
        x, y, w, h, area = stats[i]
        if area >= min_area:
            found.append((int(x), int(y), int(w), int(h), int(area)))
    return sorted(found, key=lambda r: (r[1], r[0]))


def outline(mask, colour, canvas):
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cv2.drawContours(canvas, contours, -1, colour, 1)


def sheet(name, view, ref, frame, min_area):
    if frame.size != ref.size:
        frame = frame.resize(ref.size, Image.LANCZOS)
    m = model_mask(frame)
    r = reference_mask(ref, m)
    missing = regions(((r > 0) & (m == 0)).astype(np.uint8), min_area)
    extra = regions(((m > 0) & (r == 0)).astype(np.uint8), min_area)
    over = np.asarray(ref.convert("RGB")).copy()
    over = (over * 0.75).astype(np.uint8)
    outline(r, (255, 60, 60), over)
    outline(m, (60, 230, 255), over)
    w, h = ref.size
    out = Image.new("RGB", (w * 3 + 8, h + 34), (24, 24, 26))
    out.paste(ref.convert("RGB"), (0, 34))
    out.paste(frame.convert("RGB"), (w + 4, 34))
    ov = Image.fromarray(over)
    draw = ImageDraw.Draw(ov)
    size = max(12, h // 48)
    font = ImageFont.truetype(FONT, size)
    marks = []
    k = 0
    for kind, colour, boxes in (("missing", (255, 70, 70), missing), ("extra", (70, 230, 255), extra)):
        for x, y, bw, bh, area in boxes:
            k += 1
            draw.rectangle([x - 2, y - 2, x + bw + 2, y + bh + 2], outline=colour, width=2)
            draw.text((x + bw + 4 if x + bw + 4 + size < w else max(0, x - size - 2), y), str(k), fill=colour, font=font)
            marks.append(dict(sheet=name, view=view, no=k, kind=kind, x=x, y=y, w=bw, h=bh, area=area,
                              share=round(area / max(1, int(r.sum())), 4)))
    out.paste(ov, (2 * w + 8, 34))
    head = ImageDraw.Draw(out)
    hf = ImageFont.truetype(FONT, 16)
    head.text((6, 8), f"{name} {view}  reference", fill=(230, 230, 230), font=hf)
    head.text((w + 10, 8), "Godot", fill=(230, 230, 230), font=hf)
    head.text((2 * w + 14, 8), "red=ref cyan=model", fill=(230, 230, 230), font=hf)
    iou = float(((r > 0) & (m > 0)).sum()) / max(1, float(((r > 0) | (m > 0)).sum()))
    return out, marks, round(iou, 4)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pages", type=Path)
    ap.add_argument("frames", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--min-area", type=int, default=180)
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    rows, summary = [], []
    for name, view, rect, shot in windows():
        if a.only and name not in a.only:
            continue
        frame_path = a.frames / shot
        if not frame_path.exists():
            print("skip (no frame)", name, view)
            continue
        page = Image.open(a.pages / f"p{PAGES[name]}-000.jpg").convert("RGB")
        ref = page.crop(rect)
        img, marks, iou = sheet(name, view, ref, Image.open(frame_path), a.min_area)
        img.save(a.out / f"{name}-{view}.jpg", quality=88)
        rows += marks
        summary.append(dict(sheet=name, view=view, iou=iou, marks=len(marks)))
        print(name, view, "IoU", iou, "marks", len(marks))
    with open(a.out / "marks.csv", "w", newline="", encoding="utf-8") as f:
        if rows:
            wr = csv.DictWriter(f, fieldnames=list(rows[0]))
            wr.writeheader()
            wr.writerows(rows)
    (a.out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
