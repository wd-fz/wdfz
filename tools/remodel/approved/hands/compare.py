"""Put every V panel next to the matching Godot render without retouching either."""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps
from atlas import ROOT, verify, SHEETS

OUT = ROOT/'pictures/审定原图逐项重建模/V'
LAYOUT = [(2,2),(3,1),(2,2),(3,2),(3,2),(3,2),(2,2),(2,2)]


def compare(shots, output, number):
    cols,rows = LAYOUT[number-1]
    ref = Image.fromarray(SHEETS[number])
    scene_w,scene_h = 768,512
    original_w = 332 if number==2 else scene_w if cols==2 else 512
    original_h = 664 if number==2 else 512
    gap,margin = 8,18
    h = max(scene_h,original_h)
    w = original_w+scene_w+gap
    canvas = Image.new('RGB',(w+2*margin,2*margin+38+(h+gap)*(rows*cols)-gap),'#181c22')
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype('DejaVuSans.ttf',21)
    name = f'V{number:02d}'
    draw.text((margin,margin-2),name+'    /    PNG',font=font,fill='#f0ede6')
    draw.text((margin+original_w+gap,margin-2),'Godot 4.7.2     /     3D',font=font,fill='#f0ede6')
    for i in range(cols*rows):
        x,y = i%cols,i//cols
        view = ref.crop((x*1536//cols,y*1024//rows,(x+1)*1536//cols,(y+1)*1024//rows))
        frame = Image.open(shots/(name+chr(97+i)+'.png')).convert('RGB')
        origin = margin+38+i*(h+gap)
        view = ImageOps.contain(view,(original_w,h),Image.Resampling.LANCZOS)
        frame = ImageOps.contain(frame,(scene_w,h),Image.Resampling.LANCZOS)
        canvas.paste(view,(margin,origin+(h-view.height)//2))
        canvas.paste(frame,(margin+original_w+gap,origin+(h-frame.height)//2))
    canvas.save(output/(name+'.jpg'),quality=93,subsampling=0,optimize=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sheets',type=Path)
    parser.add_argument('shots',type=Path)
    parser.add_argument('--output',type=Path,default=OUT)
    args = parser.parse_args()
    verify(args.sheets)
    args.output.mkdir(exist_ok=True,parents=True)
    for number in range(1,9):
        compare(args.shots,args.output,number)


if __name__=='__main__':
    main()
