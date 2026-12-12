"""Pair the full approved material cells with unretouched Godot viewport renders."""
import argparse
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

TOOLS = Path(__file__).resolve().parents[2]
DEST = TOOLS.parents[1] / 'pictures' / '审定原图逐项重建模' / 'A-Q'
GROUPS = {letter: [f'{letter}{i:02}' for i in range(1, 10)] for letter in 'ABCDEFGHIJKLMNOPQ'}
OBJECTS = {
    '01': GROUPS['K'],
    '02': 'J01 J02 J03 J07 J08 J09 L06 P06 P07'.split(),
    '03': 'N01 N02 N03 N04 N05 N09 L07 M05 O06'.split(),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('materials', type=Path)
    parser.add_argument('captures', type=Path)
    parser.add_argument('--only', nargs='+', choices=list(GROUPS) + list(OBJECTS))
    parser.add_argument('--font', type=Path, default='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
    args = parser.parse_args()
    catalog = json.loads((TOOLS / 'reference_image_regions.json').read_text(encoding='utf-8'))
    DEST.mkdir(exist_ok=True, parents=True)
    font = ImageFont.truetype(str(args.font), 19, index=2)
    heading = ImageFont.truetype(str(args.font), 28, index=2)

    @lru_cache(maxsize=3)
    def source(group):
        sheet = args.materials / Path(catalog[group]['file']).name
        if sha256(sheet.read_bytes()).hexdigest() != catalog[group]['sha256']:
            raise ValueError(f'Incorrect source for {group}')
        return Image.open(sheet).convert('RGB')

    for name in args.only or [*GROUPS, *OBJECTS]:
        mesh = name in OBJECTS
        ids = OBJECTS[name] if mesh else GROUPS[name]
        board = Image.new('RGB', (3124, 1256), '#101719')
        draw = ImageDraw.Draw(board)
        title = f'模型  {name}' if mesh else f'{name}01 — {name}09'
        kind = '三维模型' if mesh else '材质试样'
        draw.text((18, 12), f'{title}     /     审定原图', font=heading, fill='#e7eff0')
        draw.text((1572, 12), 'Godot  4.7.2     /     '+kind, font=heading, fill='#e7eff0')
        draw.text((3100, 19), 'Forward+     ·     Vulkan', anchor='ra', font=font, fill='#9db4b3')
        for i, code in enumerate(ids):
            original = source(code[0])
            y, x = divmod(int(code[1:]) - 1, 3)
            rect = (x * 512, round(y * 1024 / 3), (x+1) * 512, round((y+1) * 1024 / 3))
            left = original.crop(rect)
            frame = args.captures / (('mesh-' if mesh else '') + code + '.png')
            with Image.open(frame) as image:
                right = image.convert('RGB')
            if right.getextrema()[0][0] == right.getextrema()[0][1]:
                raise ValueError(f'Uniform output {frame}')
            right.thumbnail((512, 358), Image.Resampling.LANCZOS)
            row, col = divmod(i, 3)
            top = 94 + row * 386
            for side, cell in enumerate((left, right)):
                x = 14 + side * 1558 + col * 514
                board.paste(cell, (x + (512 - cell.width)//2, top + (358 - cell.height)//2))
                draw.rectangle((x+4, top-26, x+55, top-1), '#13282c')
                draw.text((x+30, top-14), code, anchor='mm', font=font, fill='#b7dbd6')
        dest = DEST / (('模型-' if mesh else '') + name + '.jpg')
        board.save(dest, quality=93, subsampling=0, optimize=True)
        print(dest.name, flush=True)


if __name__ == '__main__':
    main()
