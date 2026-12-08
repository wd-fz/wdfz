"""Rebuild one item (R01 Lin Che, ...) from its approved sheet and render it in Godot. See tools/remodel/README.md.

Without a display, wrap it in a virtual screen tall enough for the 2048-pixel renders:
VK_ICD_FILENAMES=/opt/lavapipe/lvp_icd.json xvfb-run -a -s "-screen 0 1600x2200x24" \
    python3 tools/remodel/approved/build.py --item r01 --pdf wdfz-0.7.2-model-comparison.pdf --godot <godot 4.7.2>
"""
import argparse, glob, hashlib, json, os, shutil, subprocess, sys, urllib.request
from items import ITEMS, TEMPLATE_COMMIT

HERE = os.path.dirname(os.path.abspath(__file__))
FACE_MODEL_URL = 'https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task'
FACE_MODEL_SHA = '64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff'
STEPS = ['seg.py', 'register.py', 'facelm.py', 'template_face.py', 'step1_face.py', 'step2_body.py', 'step2c.py',
         'step3a.py', 'step3b.py', 'smooth_step.py', 'step3c.py', 'step4.py', 'acc_tex.py', 'export_glb.py']


def sha(path):
    return hashlib.sha256(open(path, 'rb').read()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--item', default='r01', choices=sorted(ITEMS))
    ap.add_argument('--work', help='work folder (default: build/approved/<item>)')
    ap.add_argument('--pdf', help='wdfz-0.7.2-model-comparison.pdf (release v0.7.2); needed once to extract the sheet')
    ap.add_argument('--template', help='the playable model before the rebuild (default: taken from git at TEMPLATE_COMMIT)')
    ap.add_argument('--godot', help='Godot 4.7.2 binary; renders the comparison views when given')
    ap.add_argument('--pictures', help='folder for the side-by-side sheets')
    ap.add_argument('--from-step', default=STEPS[0])
    a = ap.parse_args()
    cfg = ITEMS[a.item]
    work = os.path.abspath(a.work or os.path.join(HERE, '..', '..', '..', 'build', 'approved', a.item))
    os.makedirs(work, exist_ok=True)
    env = dict(os.environ, APPROVED_ITEM=a.item, APPROVED_WORK=work, PYTHONPATH=HERE + os.pathsep + os.environ.get('PYTHONPATH', ''))
    if a.template:
        env['APPROVED_TEMPLATE'] = os.path.abspath(a.template)
    sheet = os.path.join(work, a.item.upper() + '.jpg')
    if not os.path.exists(sheet):
        if not a.pdf:
            sys.exit(os.path.basename(sheet) + ' is missing: pass --pdf with the v0.7.2 model-comparison PDF')
        page = str(cfg['page'])
        subprocess.run(['pdfimages', '-j', '-f', page, '-l', page, a.pdf, os.path.join(work, 'page' + page)], check=True)
        shutil.copy(os.path.join(work, 'page' + page + '-000.jpg'), sheet)
    if sha(sheet) != cfg['sheet_sha']:
        sys.exit(os.path.basename(sheet) + ' does not match the approved sheet (SHA-256)')
    asset = 'assets/characters/%s.glb' % cfg['id']
    template = env.get('APPROVED_TEMPLATE', os.path.join(HERE, '..', '..', '..', asset))
    if sha(template) != cfg['template_sha'] and not a.template:
        # the asset is the rebuilt model once swapped in: take the template from the commit before any swap
        template = os.path.join(work, 'template_%s.glb' % cfg['id'])
        if not os.path.exists(template) or sha(template) != cfg['template_sha']:
            blob = subprocess.run(['git', 'show', TEMPLATE_COMMIT + ':' + asset], cwd=HERE,
                                  check=True, capture_output=True).stdout
            open(template, 'wb').write(blob)
        env['APPROVED_TEMPLATE'] = template
    if sha(template) != cfg['template_sha']:
        sys.exit('the template %s.glb does not match the pre-rebuild model (SHA-256)' % cfg['id'])
    model = os.path.join(work, 'face_landmarker.task')
    if not os.path.exists(model):
        urllib.request.urlretrieve(FACE_MODEL_URL, model)
    if sha(model) != FACE_MODEL_SHA:
        sys.exit('face_landmarker.task does not match the expected file')
    # files the item's accessory module makes on its own once a step has run (items.py 'remade'): a rerun from
    # that step or an earlier one must not find them, or the steps before it would read what the last run left
    # behind (R02: the panels cleaned along the modelled glasses frame) and the result would differ from a
    # build from an empty folder
    first = STEPS.index(a.from_step)
    for step, patterns in cfg.get('remade', {}).items():
        if STEPS.index(step) >= first:
            for pattern in patterns:
                for f in glob.glob(os.path.join(work, pattern)):
                    os.remove(f)
    for step in STEPS[first:]:
        print('==', step, flush=True)
        subprocess.run([sys.executable, os.path.join(HERE, step)] + ([os.path.join(work, '%s_%s.glb' % (cfg['id'], a.item))] if step == 'export_glb.py' else []),
                       cwd=work, env=env, check=True)
    subprocess.run([sys.executable, os.path.join(HERE, 'overlay_fit.py'), 'step3b_s.npz', 'V', 'overlay_final.png'], cwd=work, env=env, check=True)
    if a.godot:
        cap = capture_config(work, env, a.item, cfg)
        shots = os.path.join(work, 'shots')
        cap['out'] = shots
        cfg_path = os.path.join(work, 'capture.json')
        json.dump(cap, open(cfg_path, 'w'), indent=1)
        proj = os.path.join(work, 'godot')
        os.makedirs(proj, exist_ok=True)
        open(os.path.join(proj, 'project.godot'), 'w').write(
            'config_version=5\n\n[application]\n\nconfig/name="approved-capture"\n\n'
            '[rendering]\n\nrenderer/rendering_method="forward_plus"\n')
        cmd = [a.godot, '--path', proj, '--rendering-driver', 'vulkan', '--windowed', '--resolution', '800x800',
               '--script', os.path.join(HERE, 'capture_rebuild.gd'), '--', cfg_path]
        subprocess.run(cmd, check=True)
        if a.pictures:
            subprocess.run([sys.executable, os.path.join(HERE, 'compose.py'), sheet, shots, a.pictures], check=True)


def capture_config(work, env, item, cfg):
    """Orthographic cameras that reproduce the sheet's panels; perspective views for a 3-D impression."""
    code = ("import json, numpy as np\nfrom bake import Close\nfrom refviews import load_views\n"
            "v = load_views(); c = Close(v['front']); f = v['front']\n"
            "fp = c.s * (c.R @ np.array([c.w / 2, c.h / 2])) + c.t\n"
            "print(json.dumps([(f.cx - fp[0]) / f.scale, (f.base - fp[1]) / f.scale, c.h * c.s / f.scale,"
            " float(np.degrees(np.arctan2(c.R[1, 0], c.R[0, 0])))]))\n")
    out = subprocess.run([sys.executable, '-c', code], cwd=work, env=env, check=True, capture_output=True, text=True)
    cx, cy, size, roll = json.loads(out.stdout.strip().splitlines()[-1])
    reg = json.load(open(os.path.join(work, 'registration.json')))

    def ortho(name, yaw, panel_w, r, horiz):
        s = r['scale']; base = r['bottom'] + 1
        return {'name': name, 'yaw': yaw, 'centre': [horiz, (base - 512) / s], 'size': 1024 / s, 'px': [panel_w * 2, 2048]}

    f, sd, b = reg['front'], reg['side'], reg['back']
    wd = {k: b_ - a_ + 1 for k, (a_, b_) in cfg['panels'].items()}   # panel widths in sheet pixels
    face = cfg['height'] - 0.15                                     # eye level, below the top of the hair
    return {
        'glb': os.path.join(work, '%s_%s.glb' % (cfg['id'], item)),
        'views': [ortho('front', 180, wd['front'], f, (f['cx'] - wd['front'] / 2) / f['scale']),
                  ortho('side', -90, wd['side'], sd, (wd['side'] / 2 - sd['cx']) / sd['scale']),
                  ortho('back', 0, wd['back'], b, (wd['back'] / 2 - b['cx']) / b['scale']),
                  {'name': 'close', 'yaw': 180, 'centre': [cx, cy], 'size': size, 'px': [wd['close'] * 2, 2048], 'roll': roll},
                  ortho('right', 90, wd['side'], sd, -(wd['side'] / 2 - sd['cx']) / sd['scale'])],
        'persp': [{'name': 'q_front_left', 'from': [-1.35, 1.25, -2.6], 'at': [0.0, 0.92, 0.0], 'fov': 34, 'px': [1200, 1600]},
                  {'name': 'q_front_right', 'from': [1.35, 1.25, -2.6], 'at': [0.0, 0.92, 0.0], 'fov': 34, 'px': [1200, 1600]},
                  {'name': 'face_q', 'from': [-0.28, face + 0.035, -0.62], 'at': [-0.005, face, -0.06], 'fov': 26, 'px': [1200, 1200]}],
    }


if __name__ == '__main__':
    main()
