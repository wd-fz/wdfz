"""Capture the signed-off plate cameras in an isolated Godot project."""
import argparse
import json
import os
from pathlib import Path
import subprocess

import numpy as np

import build_xu


def main():
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('--work',type=Path,required=True)
    arg.add_argument('--sheet',type=Path,required=True)
    arg.add_argument('--godot',default='godot')
    arg.add_argument('--quick',action='store_true')
    args=arg.parse_args()
    work=args.work.resolve()
    os.environ['APPROVED_WORK']=str(work)
    os.environ['APPROVED_SHEET']=str(args.sheet.resolve())
    os.chdir(work)
    build_xu.configure()
    from refviews import load_views
    from bake import Close
    f=load_views()['front']
    c=Close(f)
    fp=c.s*(c.R@np.array([c.w/2,c.h/2]))+c.t
    at=[(f.cx-fp[0])/f.scale,(f.base-fp[1])/f.scale]
    roll=float(np.degrees(np.arctan2(c.R[1,0],c.R[0,0])))
    k=1 if args.quick else 2
    views=[]
    for name,yaw in [('front',180),('side',-90),('back',0),('right',90)]:
        v=load_views()['side' if name=='right' else name]
        x=(v.w/2-v.cx)/v.scale*(-1 if name=='front' else 1)
        views.append(dict(name=name,yaw=yaw,centre=[x,(v.base-512)/v.scale],
                          size=1024/v.scale,px=[v.w*k,1024*k]))
    views.append(dict(name='close',yaw=180,centre=at,size=c.h*c.s/f.scale,px=[c.w*k,c.h*k],roll=roll))
    persp=[]
    for side,sign in [('left',-1),('right',1)]:
        persp.append({'name':'full_'+side,'from':[1.37*sign,1.17,-2.6],'at':[0,.865,0],
                      'fov':35,'px':[463*k,800*k]})
        persp.append({'name':'face_'+side,'from':[.36*sign,1.55,-.62],'at':[0,1.525,-.068],
                      'fov':35,'px':[612*k,612*k]})
    cfg=dict(glb=str(work/'xu_r04.glb'),out=str(work/'shots'),views=views,persp=persp)
    proj=work/'godot'
    proj.mkdir(exist_ok=True)
    (proj/'project.godot').write_text('config_version=5\n[application]\nconfig/name="R04"\n')
    (work/'capture.json').write_text(json.dumps(cfg,indent=1))
    subprocess.run([args.godot,'--path',str(proj),'--rendering-driver','vulkan',
        '--rendering-method','forward_plus','--windowed','--resolution','800x800',
        '--audio-driver','Dummy','--script',str(build_xu.BASE/'boy/studio.gd'),
        '--',str(work/'capture.json')],check=True)


if __name__=='__main__':
    main()
