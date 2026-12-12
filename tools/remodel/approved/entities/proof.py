"""Assemble the numbered comparisons from unaltered studio frames and source crops."""

from argparse import ArgumentParser
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps
from core import ROOT, sheet
from capture import factors

BG = "#11151b"
W = 2272


def font(size):
    return ImageFont.truetype("DejaVuSans.ttf", size)


def panel(image, xywh, src, label=None, bg="#25282e"):
    x, y, w, h = xywh
    image.paste(bg, (x, y, x + w, y + h))
    tile = ImageOps.contain(src, (w, h), Image.Resampling.LANCZOS)
    image.paste(tile, (x + (w - tile.width) // 2, y + (h - tile.height) // 2))
    if label:
        draw = ImageDraw.Draw(image)
        draw.text((x + 12, y + 11), label, font=font(16), fill="#e1e4e8", stroke_width=2, stroke_fill=BG)


def canvas(i, h, split):
    out = Image.new("RGB", (W, h), BG)
    d = ImageDraw.Draw(out)
    d.text((24, 15), f"X{i:02}   /   REFERENCE", fill="#c1c3c7", font=font(25))
    d.text((split, 15), "GODOT  4.7.2     /     3D", fill="#9dc8c6", font=font(25))
    return out


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("work", type=Path)
    cli.add_argument("--out", type=Path, default=ROOT / "pictures/审定原图逐项重建模/X")
    args = cli.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)

    def shot(role, name):
        return Image.open(args.work / "shots" / f"{role}-{name}.png").convert("RGB")

    def save(im, name):
        im.save(args.out / (name + ".jpg"), quality=94, subsampling=0, optimize=True)

    for i, role in enumerate(["patroller", "roam", "corridor", "teacher", "person", "perimeter", "x07"], 1):
        ref = Image.fromarray(sheet(args.source, i)[:, :, ::-1])
        start = [594, 609, 573, 586, 650, 620, 650][i - 1]
        out = canvas(i, 1484, 1095)
        panel(out, (20, 60, 1056, 704), ref)
        if i == 7:
            crop = ref.crop((1040, 78, 1480, 680))
        else:
            crop = ref.crop((int(start * 1.6), 0, 1536, 744))
        panel(out, (20, 776, 590, 690), crop)
        pose = ["walk", "walk", "walk", "walk", "drill", "wall", "palm"][i - 1]
        panel(out, (622, 776, 454, 690), shot(role, pose), pose.upper())
        for j, name in enumerate(["front", "side", "back"]):
            other = "sit" if i == 5 and j == 1 else role
            panel(out, (1095 + j * 389, 60, 378, 704), shot(other, name), name.upper())
        panel(out, (1095, 776, 572, 690), shot(role, "close"), "FRONT")
        panel(
            out,
            (1679, 776, 572, 690),
            shot("x07b" if i == 7 else role, "close" if i == 7 else "angled"),
            "B" if i == 7 else "3/4",
        )
        save(out, f"X{i:02}")
    # The paired portraits are independent meshes. No staging reference
    # geometry is embedded in the model or added to the framebuffer.
    out = canvas(7, 1088, 860)
    ref = Image.fromarray(sheet(args.source, 7)[:, :, ::-1])
    panel(out, (20, 60, 823, 1008), ref.crop((968, 5, 1534, 1020)))
    for j, role in enumerate(["x07", "x07b"]):
        panel(out, (860 + 700 * j, 60, 688, 1008), shot(role, "angled"), "A" if j == 0 else "B")
    save(out, "X07-02")
    src = Image.fromarray(sheet(args.source, 8)[:, :, ::-1])
    out = canvas(8, 1708, 582)
    for row, role in enumerate(["mouthless", "wide", "offset"]):
        y = 60 + 545 * row
        panel(out, (20, y, 540, 533), src.crop((row * 512, 0, row * 512 + 512, 512)))
        if row:
            panel(out, (582, y, 549, 533), shot(role, "close"), "FRONT")
            panel(out, (1143, y, 549, 533), shot(role, "angled"), "3/4")
            panel(out, (1703, y, 549, 533), shot(role, "jaw"), "JAW")
        else:
            panel(out, (582, y, 829, 533), shot(role, "close"), "FRONT")
            panel(out, (1423, y, 829, 533), shot(role, "angled"), "3/4")
    save(out, "X08-01")
    out = canvas(8, 1508, 1120)
    for j, name in enumerate(["top", "curl", "grip"]):
        y = 60 + 478 * j
        panel(out, (20, y, 1080, 465), src.crop((j * 512, 518, j * 512 + 512, 1024)))
        panel(out, (1120, y, 1132, 465), shot("hand", name), name.upper())
    save(out, "X08-02")
    out = canvas(9, 1210, 1100)
    src = Image.fromarray(sheet(args.source, 9)[:, :, ::-1])
    for j, role in enumerate(["patroller", "roam"]):
        y = 60 + 570 * j
        panel(out, (20, y, 1060, 558), src.crop((254, 512 * j, 1384, 512 * j + 512)))
        for k, (actor, v, label) in enumerate(
            [("class_boy", "base", "R05"), (role, "base", "1.00"), (role, "scaled", str(factors()[role]))]
        ):
            panel(out, (1100 + 386 * k, y, 375, 558), shot(actor, v), label)
    save(out, "X09")


if __name__ == "__main__":
    main()
