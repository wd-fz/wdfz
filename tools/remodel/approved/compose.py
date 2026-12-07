"""Side-by-side sheets: approved panels above, Godot renders below; plus the 3/4 views."""
import sys, os
from PIL import Image, ImageDraw
import paths

PANELS = {k: (a, b + 1) for k, (a, b) in paths.PANELS.items()}


def main(sheet_path, shots, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    sheet = Image.open(sheet_path).convert('RGB')
    gap = 6
    W = sum(b - a for a, b in PANELS.values()) + gap * 3
    out = Image.new('RGB', (W, 2048 + 14), (255, 255, 255))
    x = 0
    for n, (a, b) in PANELS.items():
        out.paste(sheet.crop((a, 0, b, 1024)), (x, 0))
        r = Image.open(os.path.join(shots, n + '.png')).convert('RGB').resize((b - a, 1024), Image.LANCZOS)
        out.paste(r, (x, 1024 + 14)); x += b - a + gap
    out.save(os.path.join(out_dir, '01-审定原图与Godot正侧背特写对照.jpg'), quality=92)
    a = Image.open(os.path.join(shots, 'q_front_left.png')).convert('RGB').resize((750, 1000), Image.LANCZOS)
    c = Image.open(os.path.join(shots, 'q_front_right.png')).convert('RGB').resize((750, 1000), Image.LANCZOS)
    f = Image.open(os.path.join(shots, 'face_q.png')).convert('RGB').resize((1000, 1000), Image.LANCZOS)
    out2 = Image.new('RGB', (750 * 2 + 1000 + 2 * gap, 1000), (255, 255, 255))
    out2.paste(a, (0, 0)); out2.paste(f, (750 + gap, 0)); out2.paste(c, (1750 + 2 * gap, 0))
    out2.save(os.path.join(out_dir, '02-Godot左前右前与面部四分之三.jpg'), quality=92)
    sw = PANELS['side'][1] - PANELS['side'][0]
    s = Image.open(os.path.join(shots, 'side.png')).convert('RGB').resize((sw, 1024), Image.LANCZOS)
    r = Image.open(os.path.join(shots, 'right.png')).convert('RGB').resize((sw, 1024), Image.LANCZOS)
    out3 = Image.new('RGB', (sw * 2 + gap, 1024), (255, 255, 255))
    out3.paste(s, (0, 0)); out3.paste(r, (sw + gap, 0))
    out3.save(os.path.join(out_dir, '03-Godot左右两侧.jpg'), quality=92)


if __name__ == '__main__':
    main(*sys.argv[1:4])
