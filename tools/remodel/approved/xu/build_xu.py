"""Rebuild R04 from the signed-off RGBA/RGB plate and original 59-joint rig."""
import argparse
import hashlib
import os
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path.insert(0, str(BASE))

SETTINGS = dict(id='xu', page=22, material='R04', accessories='headset',
                panels=dict(front=(1, 363), side=(367, 654), back=(659, 1003), close=(1007, 1535)),
                height=1.7006721, face_box=(4, 190, 102, 275),
                sheet_sha='80366000a77a1d592e4fa2e0459b8c758d81fbbe66c482fc1fe05b4b1f4712f4',
                template_sha='f85819cd4713245c757d7870daabf08f57e542c0612b345bf32cb3368c714fd6')


def configure():
    import items
    items.ITEMS['r04'] = SETTINGS
    os.environ['APPROVED_ITEM'] = 'r04'
    import paths
    import subprocess
    library = Path(paths.WORK)/'_fast.so'
    if not library.exists():
        subprocess.run(['cc', '-shared', '-fPIC', '-O3', '-o', str(library), str(BASE/'boy/r05_fit.c'), '-lm'], check=True)
    os.environ['APPROVED_RASTER_LIB'] = str(library)
    from boy import raster
    sys.modules['raster'] = raster
    return paths


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work', type=Path, default=BASE.parents[2] / 'build/approved/r04')
    parser.add_argument('--sheet', type=Path, required=True)
    parser.add_argument('--template', type=Path)
    parser.add_argument('--face-model', type=Path)
    parser.add_argument('--start', choices=('landmarks', 'mesh', 'bake', 'export'), default='landmarks')
    opts = parser.parse_args()
    work = opts.work.resolve()
    work.mkdir(parents=True, exist_ok=True)
    if not opts.template:
        import subprocess
        from items import TEMPLATE_COMMIT
        opts.template = work / 'template.glb'
        with opts.template.open('wb') as fp:
            subprocess.run(['git', 'show', TEMPLATE_COMMIT + ':assets/characters/xu.glb'],
                           cwd=BASE, check=True, stdout=fp)
    for which in ['work', 'sheet', 'template', 'face_model']:
        file = getattr(opts, which)
        if file:
            os.environ['APPROVED_' + which.upper()] = str(file.resolve())
        if which in ('template', 'sheet') and hashlib.sha256(file.read_bytes()).hexdigest() != SETTINGS[which + '_sha']:
            raise ValueError('unexpected ' + which + ' hash')
    os.chdir(work)
    paths = configure()
    if opts.start == 'landmarks':
        import build
        import urllib.request
        if not Path(paths.FACE_MODEL).exists():
            urllib.request.urlretrieve(build.FACE_MODEL_URL, paths.FACE_MODEL)
        if build.sha(paths.FACE_MODEL) != build.FACE_MODEL_SHA:
            raise ValueError('unexpected face detector hash')
        runpy.run_path(str(BASE / 'facelm.py'), run_name='__main__')
        runpy.run_path(str(BASE / 'boy/template_face.py'), run_name='__main__')
        from landmarks import fit
        fit()
    if opts.start in ('landmarks', 'mesh'):
        from model import assemble
        assemble()
    if opts.start != 'export':
        from project import bake
        bake()
    from model import write
    write()


if __name__ == '__main__':
    main()
