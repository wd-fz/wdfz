"""Godot comparison and pose sheets for the R05 girl. Run under a display or xvfb-run."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parent
ROOT = TOOLS.parents[2]
NAPE = ('idle_loop','walk_loop','run_loop','sit_loop','read_loop','search_loop')
BG = '#15191e'


def capture(work, godot):
    sys.path.insert(1,str(TOOLS))
    from build import capture_config
    from items import ITEMS
    env = dict(os.environ,APPROVED_WORK=str(work),APPROVED_ITEM='r05',
               APPROVED_SHEET=str(work/'R05.png'),APPROVED_RASTER_LIB=str(work/'_fast.so'),
               PYTHONPATH=os.pathsep.join([str(HERE),str(TOOLS/'boy'),str(TOOLS),os.getenv('PYTHONPATH','')]))
    config = capture_config(str(work),env,'r05',ITEMS['r05'])
    config['out'] = str(work/'glshots')
    for shot in config['views']:
        shot['px'] = [768,1024]
        if shot['name']=='right':
            shot['centre'][0] *= -1
    for shot in config['persp']:
        shot['px'] = [600,800]
    face = [.0009556209733642888,1.55,-.086]
    config['persp'][-1].update(px=[768,768],at=face,fov=32)
    config['persp'].extend([
        dict(name='face_r',at=face,fov=33,px=[768,768],**{'from':[.412,1.56,-.485]}),
        dict(name='portrait',at=[0,1.449,-.056],fov=36,px=[800,1000],**{'from':[-.22,1.525,-1.03]}),
        dict(name='nape',at=[-.008,1.446,.061],fov=37,px=[800,1000],**{'from':[-.32,1.57,.86]}),
        dict(name='tear',at=[-.16,1.086,-.034],fov=32,px=[800,1000],**{'from':[-.70,1.17,-.475]})])
    cfg = work/'capture.json'
    cfg.write_text(json.dumps(config,indent=1))
    project = work/'godot'
    project.mkdir(exist_ok=True)
    (project/'project.godot').write_text('config_version=5\n[application]\nconfig/name="R05 Classmate"\n')
    cmd = [godot,'--path',str(project),'--rendering-driver','opengl3','--rendering-method',
           'gl_compatibility','--windowed','--resolution','800x800','--audio-driver','Dummy','--script']
    subprocess.run(cmd+[str(TOOLS/'boy/studio.gd'),'--',str(cfg)],check=True)
    check = cmd+[str(TOOLS/'pose_check.gd'),'--',config['glb']]
    subprocess.run(check+[str(work/'poses'),'all'],check=True)
    subprocess.run(check+[str(work/'nape'),','.join(NAPE),'back'],check=True)


def paste(board,path,x,y,w,h):
    with Image.open(path) as im:
        board.paste(im.convert('RGB').resize((w,h),Image.Resampling.LANCZOS),(x,y))


def compose(work,out):
    sys.path.insert(1,str(TOOLS))
    os.environ['APPROVED_ITEM'] = 'r05'
    from compose import main
    from glbio import Glb
    shots = work/'glshots'
    main(work/'R05.png',shots,out)
    # The accessory sheet retains the original 4:5 or square camera aspect.
    board = Image.new('RGB',(1944,800),BG)
    for i,name in enumerate(('portrait','nape','tear')):
        paste(board,shots/(name+'.png'),652*i,0,640,800)
    board.save(out/'04-近景与发辫破袖.jpg',quality=94)
    board = Image.new('RGB',(1548,768),BG)
    for i,name in enumerate(('face_q','face_r')):
        paste(board,shots/(name+'.png'),780*i,0,768,768)
    board.save(out/'05-斜侧脸与领口.jpg',quality=94)
    font = ImageFont.truetype('DejaVuSans.ttf',22)
    clips = [a['name'] for a in Glb(work/'class_girl_r05.glb').doc['animations']]
    for page in range(2):
        board = Image.new('RGB',(1730,7*414),BG)
        pen = ImageDraw.Draw(board)
        for i,name in enumerate(clips[page*13:page*13+13]):
            x,y = i%2*876,i//2*414
            pen.text((x+10,y+5),name+'    0%   50%   95%',font=font,fill='#dcd8cc')
            for frame,pc in enumerate((0,50,95)):
                paste(board,work/'poses'/f'{name}_{pc:02d}.png',x+frame*285,y+32,280,380)
        board.save(out/f'06-全部动画抽帧{page+1}.jpg',quality=90)
    board = Image.new('RGB',(1800,6*342),BG)
    pen = ImageDraw.Draw(board)
    for row,name in enumerate(NAPE):
        pen.text((12,342*row+4),name+'    0%   50%   95%',font=font,fill='#dcd8cc')
        for pair,pc in enumerate((0,50,95)):
            for col,angle in enumerate(('s','q')):
                paste(board,work/'nape'/f'{name}_{pc:02d}_{angle}.png',pair*600+col*296,342*row+33,292,292)
    board = board.crop((0,0,1800,6*342-12))
    board.save(out/'07-动作中的发辫与后领.jpg',quality=90)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work',type=Path,default=ROOT/'build/approved/girl')
    parser.add_argument('--out',type=Path,default=ROOT/'pictures/审定原图逐项重建模/R05-girl')
    parser.add_argument('--godot',default='godot')
    parser.add_argument('--compose-only',action='store_true')
    args = parser.parse_args()
    if not args.compose_only:
        capture(args.work.resolve(),args.godot)
    compose(args.work.resolve(),args.out)
