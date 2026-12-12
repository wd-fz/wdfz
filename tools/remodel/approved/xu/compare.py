"""Assemble the R04 reference contact sheets. All result panels come from render.py."""
import argparse
from pathlib import Path

from PIL import Image

from build_xu import SETTINGS


def spread(images, stack=False, gap=6):
    sizes = [p.size for p in images]
    axis = 1 if stack else 0
    size = list(sizes[0])
    size[axis] = sum(s[axis] for s in sizes) + gap*(len(images)-1)
    out = Image.new('RGB',size,'white')
    pos = [0,0]
    for im in images:
        assert im.size[1-axis]==size[1-axis]
        out.paste(im,tuple(pos))
        pos[axis] += im.size[axis]+gap
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work',type=Path,required=True)
    parser.add_argument('--sheet',type=Path,required=True)
    parser.add_argument('--pictures',type=Path,required=True)
    args=parser.parse_args()
    out=args.pictures
    out.mkdir(parents=True,exist_ok=True)
    ref=Image.open(args.sheet).convert('RGB')
    def shot(name,height=1024):
        im=Image.open(args.work/'shots'/(name+'.png')).convert('RGB')
        return im.resize((round(height*im.width/im.height),height),Image.Resampling.LANCZOS)
    panels=SETTINGS['panels']
    originals=[ref.crop((a,0,b+1,1024)) for a,b in panels.values()]
    comparison=spread([spread(originals),spread([shot(name) for name in panels])],stack=True,gap=14)
    comparison.save(out/'01-审定原图与Godot正侧背特写对照.jpg',quality=94,subsampling=0)
    angles=spread([shot('full_left',1000),shot('face_left',1000),shot('face_right',1000),shot('full_right',1000)])
    angles.save(out/'02-Godot左前右前与面部四分之三.jpg',quality=93,subsampling=0)
    sides=spread([shot('side',1536),shot('right',1536)])
    sides.save(out/'03-Godot左右两侧.jpg',quality=94,subsampling=0)


if __name__=='__main__':
    main()
