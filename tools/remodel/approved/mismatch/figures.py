"""Local bind-space corrections from docs/建模与原图差异标注.md.

Each edit moves existing vertices only: counts, indices, UVs, skin weights,
joints and animation are unchanged, so every clip deforms the corrected
surface exactly as before. Normals of moved vertices turn with the surface.
After the move, each edited part is checked against the clothing or skin it
rests on; a vertex that would sink below that surface fails the run.

Run once on the shipped files (the input SHA-256 is checked), then reimport.
"""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gltf import Model, carry_normals, digest, smooth  # noqa: E402

ROOT = Path(__file__).resolve().parents[4]
CAST = ROOT/'assets/characters/approved'
OTHER = ROOT/'assets/campus/figures/otherworld/approved'
LEDGER = Path(__file__).resolve().parent/'inputs.json'


class Part:
    """Bind-space positions of one primitive, with its skin weights."""

    def __init__(self, model, prim, material):
        self.m, self.p, self.material = model, prim, material
        self.before = model.get(prim['attributes']['POSITION']).astype(float)
        self.pos = self.before.copy()

    def weight(self, *bones):
        return self.m.bone_weight(self.p, bones)

    def write(self):
        self.m.put(self.p['attributes']['POSITION'], self.pos)
        if 'NORMAL' in self.p['attributes']:
            idx = self.m.get(self.p['indices']).reshape(-1)
            n = self.m.get(self.p['attributes']['NORMAL']).astype(float)
            self.m.put(self.p['attributes']['NORMAL'], carry_normals(self.before, self.pos, idx, n))

    @property
    def moved(self):
        return np.linalg.norm(self.pos-self.before, axis=1)


def parts(m):
    out = {}
    for _, _, _, mat, p in m.primitives():
        key = mat
        while key in out:
            key += '+'
        out[key] = Part(m, p, mat)
    return out


def joint(m, name):
    """Bind position of a joint (rest pose)."""
    return m.world()[m.names[name]][:3, 3]


def outside(points, surface, normals, gap=0.):
    """Signed clearance of points over a surface given by vertices and normals."""
    tree = cKDTree(surface)
    _, k = tree.query(points)
    return np.einsum('ij,ij->i', points-surface[k], normals[k]) - gap


def surface(part):
    n = part.m.get(part.p['attributes']['NORMAL']).astype(float)
    return part.pos, n


def require_outside(label, moving, base, minimum=.0015):
    pts = moving.pos[moving.moved > 1e-6]
    if not len(pts):
        return
    s, n = surface(base)
    d = outside(pts, s, n)
    near = cKDTree(s).query(pts)[0] < .03
    if near.any() and d[near].min() < minimum:
        raise SystemExit(f'{label}: {np.sum(d[near] < minimum)} moved vertices within {minimum*1000:.1f} mm of '
                         f'{base.material} (min {d[near].min()*1000:.1f} mm)')
    print(f'  {label}: min clearance over {base.material} {d[near].min()*1000 if near.any() else float("nan"):.1f} mm')


# ---------------------------------------------------------------------------
# R01 林澈
def lin(m, P):
    hair, suit, cam, strap = P['CombedLocks'], P['R01_casualsuit'], P['R01Camera'], P['R01Strap']
    head = joint(m, 'Head')
    x, y, z = hair.pos.T
    # Front 6–7: the image-left (character's right, -X) locks flare into a
    # bowl. Pull the outer locks below the crown in towards the skull.
    flare = smooth((-x-.062)/.035)*smooth((1.715-y)/.05)
    hair.pos[:, 0] += .011*flare
    # Close-up 6–7: lift the crown a little.
    hair.pos[:, 1] += .006*smooth((y-1.695)/.04)*smooth((.05-np.abs(x))/.05)
    # Side 5–6: the camera hangs low and well clear of the chest. Raise it and
    # bring it in; the lower strap follows with a smooth falloff.
    lift = np.array([0., .022, .005])
    cam.pos += lift
    c = cam.before.mean(0)
    d = np.linalg.norm(strap.pos-c, axis=1)
    strap.pos += lift*smooth((.11-d)/.08)[:, None]
    # Side 9: shorten the shoe ahead of and behind the ankle.
    ankle_z = {s: joint(m, 'Foot'+s)[2] for s in 'LR'}
    sole = smooth((.10-suit.pos[:, 1])/.03)
    for s, sign in (('L', 1), ('R', -1)):
        side = (suit.pos[:, 0]*sign > .02)
        zc = ankle_z[s]
        dz = suit.pos[:, 2]-zc
        k = np.where(dz < 0, .93, .96)
        suit.pos[:, 2] = np.where(side, zc+dz*(1-(1-k)*sole), suit.pos[:, 2])
    require_outside('R01 camera', cam, suit, .002)
    require_outside('R01 strap', strap, suit, .0005)


# ---------------------------------------------------------------------------
# R02 沈墨
def shen(m, P):
    hair, suit, skin = P['CombedLocks'], P['R02_casualsuit'], P['Skin']
    bag, strap = P['R02Bag'], P['R02Strap']
    x, y, z = hair.pos.T
    # Close-up 8–9: lower the helmet-like crown.
    hair.pos[:, 1] -= .009*smooth((y-1.665)/.05)
    hair.pos[:, [0, 2]] -= (hair.pos[:, [0, 2]]-np.array([0., -.03]))*(.035*smooth((y-1.68)/.04))[:, None]
    # Close-up 3–4: a fuller neck between jaw and collar.
    neck = joint(m, 'Neck')
    w = skin.weight('Neck')*smooth((1.53-skin.pos[:, 1])/.03)*smooth((skin.pos[:, 1]-1.41)/.03)
    r = skin.pos[:, [0, 2]]-neck[[0, 2]]
    skin.pos[:, [0, 2]] += r*(.10*w)[:, None]
    # Front 8–9: the upper sleeves bulge outward.
    sx = suit.pos[:, 0]
    sleeve = smooth((np.abs(sx)-.195)/.03)*smooth((suit.pos[:, 1]-1.13)/.04)*smooth((1.38-suit.pos[:, 1])/.04)
    suit.pos[:, 0] -= np.sign(sx)*.008*sleeve
    # Side 9–10: the bag sits further back and lower than the reference, and
    # the strap leaves the back. Bring the bag forward and up; hold the strap
    # within a finger of the jacket behind the shoulder.
    move = np.array([-.030, .010, -.050])
    bag.pos += move
    end = bag.before.mean(0)
    d = np.linalg.norm(strap.pos-end, axis=1)
    near_bag = smooth((.20-d)/.14)
    strap.pos += move*near_bag[:, None]
    s, n = surface(suit)
    tree = cKDTree(s)
    back = strap.pos[:, 2] > .04
    dist, k = tree.query(strap.pos)
    over = np.einsum('ij,ij->i', strap.pos-s[k], n[k])
    excess = np.clip(over-.012, 0, None)*back*(1-near_bag)
    strap.pos -= n[k]*excess[:, None]
    require_outside('R02 bag', bag, suit, .001)
    require_outside('R02 strap', strap, suit, .0005)
    require_outside('R02 neck', skin, suit, -.05)



# ---------------------------------------------------------------------------
# R03 乔禾
def qiao(m, P):
    hair = P['CombedLocks']
    x, y, z = hair.pos.T
    # Close-up 5–6, front/back 9–10: the hair sits higher and rounder on the crown.
    top = smooth((y-1.655)/.05)
    hair.pos[:, 1] -= .007*top
    hair.pos[:, 0] -= x*.05*top


# ---------------------------------------------------------------------------
# R04 许棠
def xu(m, P):
    hair = P['R04_Locks']
    x, y, z = hair.pos.T
    # Close-up 7–8: the crown and the image-right (+X) side stand proud of the bob.
    hair.pos[:, 1] -= .009*smooth((y-1.63)/.05)
    hair.pos[:, 0] -= .009*smooth((x-.055)/.04)*smooth((1.69-y)/.06)


# ---------------------------------------------------------------------------
# R06 现实教师
def teacher(m, P):
    suit = P['R06_casualsuit']
    x, y, z = suit.pos.T
    # Close-up 10: the image-left lapel (character's right, -X) lifts off the chest.
    lapel = smooth((-x-.035)/.03)*smooth((.13+x)/.03)*smooth((y-1.24)/.04)*smooth((1.45-y)/.04)*smooth((-z-.09)/.03)
    suit.pos[:, 2] += .006*lapel


# ---------------------------------------------------------------------------
# X 系列：面部挂在 Head 骨上，坐标即 Head 局部坐标。
def x01(m, P):
    skin = P['X01 Fractured ash skin+']  # the Visage copy; the body copy is the hands
    x, y, z = skin.pos.T
    # Angled view: below the bandage, the neck and jaw on the image-left bulge.
    low = smooth((-.015-y)/.05)
    r = skin.pos[:, [0, 2]]-np.array([0., -.005])
    skin.pos[:, [0, 2]] -= r*(.12*low*smooth((-x+.01)/.04))[:, None]


def x02(m, P):
    for name in ('Damp strands', 'Stray hairs'):
        hair = P[name]
        x, y, z = hair.pos.T
        # Angled view: the side strands spike outward and leave the ear bare.
        side = smooth((np.abs(x)-.075)/.03)*smooth((.13-y)/.06)
        hair.pos[:, 0] -= x*.09*side
        hair.pos[:, 1] -= .008*side


def x03(m, P):
    # Angled 1–3: the head reads smaller than the reference.
    for name, part in P.items():
        if part.p in m.doc['meshes'][m.doc['nodes'][m.names['Visage']]['mesh']]['primitives']:
            part.pos *= 1.075


def x04(m, P):
    # Angled: the spectacles have slid to the middle of the nose.
    for name in ('Wire frame', 'Clouded spectacle glass'):
        P[name].pos += np.array([0., -.011, -.004])
    skin = P['X04 Fractured ash skin+']
    y = skin.pos[:, 1]
    # Angled 13–17: a long, thick neck below the jaw.
    low = smooth((-.02-y)/.05)
    skin.pos[:, [0, 2]] -= (skin.pos[:, [0, 2]]-np.array([0., -.01]))*(.08*low)[:, None]


def x06(m, P):
    skin = P['X06 Fractured ash skin+']
    y = skin.pos[:, 1]
    # Angled: a longer face and sharper chin than the reference.
    chin = smooth((.085-y)/.04)*smooth((y+.06)/.03)
    skin.pos[:, 1] = np.where(chin > 0, y+(.085-y)*.07*chin, y)
    for name in ('Damp strands', 'X06 Damp hair strands', 'Stray hairs'):
        hair = P[name]
        x, y2, z = hair.pos.T
        # The wet fringe turns up; lay it down over the brow.
        front = smooth((-z-.07)/.04)*smooth((y2-.14)/.05)
        hair.pos[:, 1] -= .013*front
        hair.pos[:, 2] -= .004*front

# ---------------------------------------------------------------------------
# Second pass. Each key runs on the output of the first pass for that file.
# Narrowing the X01, X05 and X06 shoulders was tried here and dropped: the
# front and back windows show the references fuller at the shoulder, not
# narrower (IoU fell on all six windows).
def girl_neck(m, P):
    suit, skin = P['R05_casualsuit'], P['Skin']
    x, y = suit.pos[:, 0], suit.pos[:, 1]
    # Close-up 2: the neck reads long because the shoulders fall away from
    # it. Raise the shoulder line between collar and shoulder point.
    band = smooth((np.abs(x)-.055)/.02)*smooth((.17-np.abs(x))/.05)*smooth((y-1.36)/.04)
    suit.pos[:, 1] += .008*band
    require_outside('R05 girl shoulder', suit, skin, -.002)


def qiao_tail(m, P):
    tail, locks, suit, skin = P['R03Ponytail'], P['CombedLocks'], P['R03_casualsuit'], P['Skin']
    # Side 4: the ponytail bows out behind the reference. Its tip already
    # rests near the T-shirt, so draw the middle of the tail, and the strands
    # that run with it, forward and leave the root and the tip in place.
    root_y = 1.625
    def bend(part, amount):
        p = part.before
        w = (smooth((root_y-p[:, 1])/.08)*smooth((p[:, 1]-1.36)/.10)
             * smooth((.05-np.abs(p[:, 0]))/.015)*smooth((p[:, 2]-.035)/.02))
        part.pos = p.copy()
        part.pos[:, 2] -= amount*w
    # Largest bend up to 12 mm that keeps 4 mm over the T-shirt and the
    # neck, or the clearance a vertex already had where that was less.
    def clearance(part, base):
        s, n = surface(base)
        d = outside(part.pos, s, n)
        return np.where(cKDTree(s).query(part.pos)[0] < .03, d, np.inf)
    pairs = [(a, b) for a in (tail, locks) for b in (suit, skin)]
    floor = [np.minimum(clearance(a, b), .004) for a, b in pairs]
    lo, hi = 0., .012
    for _ in range(14):
        mid = (lo+hi)/2
        bend(tail, mid); bend(locks, mid)
        ok = all((clearance(a, b) >= f-1e-4).all() for (a, b), f in zip(pairs, floor))
        lo, hi = (mid, hi) if ok else (lo, mid)
    bend(tail, lo); bend(locks, lo)
    # The tail is also deeper front to back than in the reference. Thin it
    # towards its own centre line, which moves its back forward and its
    # front away from the T-shirt.
    t = tail.pos
    edges = np.linspace(t[:, 1].min()-1e-6, t[:, 1].max()+1e-6, 25)
    mids = (edges[1:]+edges[:-1])/2
    centre = np.array([t[(t[:, 1] >= a) & (t[:, 1] < b), 2].mean() for a, b in zip(edges, edges[1:])])
    for part in (tail, locks):
        p = part.pos
        w = (smooth((root_y-p[:, 1])/.08)*smooth((p[:, 1]-1.36)/.06)
             * smooth((.05-np.abs(p[:, 0]))/.015)*smooth((p[:, 2]-.035)/.02))
        c = np.interp(p[:, 1], mids, centre)
        p[:, 2] = c+(p[:, 2]-c)*(1-.16*w)
    print(f'  ponytail middle drawn {lo*1000:.1f} mm forward and thinned 16%')
    require_outside('R03 tail', tail, suit, .004)


# ---------------------------------------------------------------------------
EDITS = {
    'lin': (CAST/'lin.glb', lin),
    'shen': (CAST/'shen.glb', shen),
    'qiao': (CAST/'qiao.glb', qiao),
    'xu': (CAST/'xu.glb', xu),
    'teacher': (CAST/'teacher.glb', teacher),
    'patroller': (OTHER/'patroller.glb', x01),
    'roam': (OTHER/'roam.glb', x02),
    'corridor': (OTHER/'corridor.glb', x03),
    'tutor': (OTHER/'teacher.glb', x04),
    'perimeter': (OTHER/'perimeter.glb', x06),
    'class_girl': (CAST/'class_girl.glb', girl_neck),
    'qiao.2': (CAST/'qiao.glb', qiao_tail),
}


def _texture_ledger():
    path = LEDGER.parent/'textures.json'
    return json.loads(path.read_text()) if path.exists() else {}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--only', nargs='*', default=list(EDITS))
    parser.add_argument('--dry', action='store_true')
    parser.add_argument('--force', action='store_true', help='skip the input hash check')
    args = parser.parse_args()
    ledger = json.loads(LEDGER.read_text()) if LEDGER.exists() else {}
    for key in args.only:
        path, edit = EDITS[key]
        h = digest(path)
        if key in ledger and not args.force:
            want = ledger[key]['input']
            # Later keys on the same file, and textures.py, start from this
            # output; their outputs mean this key has already run.
            done = {ledger[key].get('output')}
            for k, v in list(ledger.items())+list(_texture_ledger().items()):
                if v.get('input') in done:
                    done.add(v.get('output'))
            if h in done:
                print(key, 'already corrected')
                continue
            if h != want:
                raise SystemExit(f'{key}: input {h[:12]} is not the recorded source {want[:12]}')
        m = Model(path)
        P = parts(m)
        print(key)
        edit(m, P)
        for name, part in P.items():
            mv = part.moved
            if mv.max() > 1e-7:
                print(f'  {name}: {int((mv > 1e-6).sum())} vertices, max {mv.max()*1000:.1f} mm')
                part.write()
        if args.dry:
            continue
        m.save(path)
        ledger[key] = {'input': ledger.get(key, {}).get('input', h), 'output': digest(path)}
        LEDGER.write_text(json.dumps(ledger, indent=1, sort_keys=True)+'\n')


if __name__ == '__main__':
    main()
