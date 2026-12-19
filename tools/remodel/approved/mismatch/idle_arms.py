"""Bring the standing arms of the playable cast closer to the approved fronts.

R01–R05 show the arms hanging beside the thighs. The shipped idle clip holds
the upper arms 9–20 degrees out from the body. Only the two static ArmL/ArmR
keys of `idle_loop` change: each upper arm turns towards the body about the
body's forward axis, through the shoulder. Every other channel, the skin, the
mesh and the other clips are untouched.

The turn is limited by clearance, checked at PHASES points through the clip:
the skinned hand, fingers and forearm must stay at least CLEAR metres from the
skinned thighs, hips and clothing, and no more hand points may sink over 1 mm
behind those surfaces than with the shipped keys. (The first version checked
only vertex distances at the first frame; tools/remodel/approved/clearance.py
then found the hands of R01 and R02 pressing into the trousers mid-breath.
`--from REV` restores the arm keys of that revision before solving again.)
"""
import argparse
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gltf import Model, axis_angle, digest, mat_quat, quat_mat  # noqa: E402

ROOT = Path(__file__).resolve().parents[4]
CAST = ROOT/'assets/characters/approved'
# Target upper-arm angle from vertical, in degrees, read from the R01–R05 fronts.
TARGET = {'lin': 8.5, 'shen': 8.5, 'qiao': 6.5, 'class_boy': 7.0, 'class_girl': 7.0}
CLEAR = .003
PHASES = 8
DISTAL = ['HandL', 'FingersL', 'HandR', 'FingersR']
ARM = ['HandL', 'FingersL', 'ElbowL', 'HandR', 'FingersR', 'ElbowR']
BODY = ['Hips', 'ThighL', 'ThighR', 'KneeL', 'KneeR', 'Spine']


def arm_angle(m, pose, side):
    w = m.world(pose)
    a = w[m.names['Arm'+side]][:3, 3]
    e = w[m.names['Elbow'+side]][:3, 3]
    d = e-a
    return np.degrees(np.arctan2(abs(d[0]), -d[1]))


def turned(m, clip, side, degrees, back=0., u=0., pose=None):
    """Copy of the idle pose with one upper arm turned towards the body and,
    optionally first swung back."""
    pose = m.sample(clip, u) if pose is None else pose
    node = m.names['Arm'+side]
    parent = m.parent[node]
    w = m.world(pose)
    pr = w[parent][:3, :3]
    pr = pr/np.linalg.norm(pr, axis=0)
    # The left arm sits on +X; turning about +Z by a negative angle lowers it.
    sign = -1. if side == 'L' else 1.
    g = axis_angle([0, 0, 1], np.radians(sign*degrees)) @ axis_angle([1, 0, 0], np.radians(-back))
    local = pr.T @ g @ pr
    q = pose[node].get('rotation', np.array(m.doc['nodes'][node].get('rotation', [0, 0, 0, 1]), float))
    new = mat_quat(local @ quat_mat(q))
    pose[node]['rotation'] = new
    return pose, local


def clearance(m, pose):
    hands, body = [], []
    for _, _, _, mat, p in m.primitives():
        if 'JOINTS_0' not in p['attributes']:
            continue
        pts = m.skinned(p, pose)
        arm = m.bone_weight(p, ARM)
        trunk = m.bone_weight(p, BODY)
        hands.append(pts[arm > .6])
        body.append(pts[(trunk > .6) & (arm < .05)])
    hands = np.vstack([h for h in hands if len(h)])
    body = np.vstack([b for b in body if len(b)])
    d, _ = cKDTree(body).query(hands)
    return float(d.min())


def sunk(m, pose):
    """Hand and finger points more than 1 mm behind the trunk and leg surfaces."""
    hands, P, N = [], [], []
    for _, _, _, mat, p in m.primitives():
        if 'JOINTS_0' not in p['attributes']:
            continue
        x = m.skinned(p, pose)
        hands.append(x[m.bone_weight(p, DISTAL) > .5])
        body = (m.bone_weight(p, BODY) > .6) & (m.bone_weight(p, ARM) < .05)
        t = m.get(p['indices']).reshape(-1, 3)
        t = t[body[t].all(1)]
        if not len(t):
            continue
        n = np.cross(x[t[:, 1]]-x[t[:, 0]], x[t[:, 2]]-x[t[:, 0]])
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        for q in (x[t].mean(1), x[t[:, 0]], x[t[:, 1]], x[t[:, 2]]):
            P.append(q)
            N.append(n)
    hands = np.vstack([h for h in hands if len(h)])
    P, N = np.vstack(P), np.vstack(N)
    d, k = cKDTree(P).query(hands)
    depth = -np.einsum('ij,ij->i', hands-P[k], N[k])
    return int(((d < .05) & (depth > .001)).sum())


def through_clip(m, clip, turns):
    """Worst clearance and worst sunk count over the clip for given turns."""
    near, deep = np.inf, 0
    locals_ = {s: turned(m, clip, s, *turns[s])[1] for s in turns}
    for u in np.linspace(0., 1., PHASES, endpoint=False):
        pose = m.sample(clip, u)
        for s in turns:
            node = m.names['Arm'+s]
            q = pose[node].get('rotation', np.array(m.doc['nodes'][node].get('rotation', [0, 0, 0, 1]), float))
            pose[node]['rotation'] = mat_quat(locals_[s] @ quat_mat(q))
        near = min(near, clearance(m, pose))
        deep = max(deep, sunk(m, pose))
    return near, deep


def restore(m, path, rev):
    """Put back the ArmL/ArmR idle keys of path as it was at revision rev."""
    rel = path.relative_to(ROOT).as_posix()
    with tempfile.NamedTemporaryFile(suffix='.glb') as f:
        f.write(subprocess.run(['git', '-C', str(ROOT), 'show', f'{rev}:{rel}'], check=True,
                               capture_output=True).stdout)
        f.flush()
        old = Model(Path(f.name))
    for side in 'LR':
        mine, theirs = m.clip('idle_loop'), old.clip('idle_loop')
        node = m.names['Arm'+side]
        src = next(theirs['samplers'][c['sampler']]['output'] for c in theirs['channels']
                   if c['target']['node'] == old.names['Arm'+side] and c['target']['path'] == 'rotation')
        dst = next(mine['samplers'][c['sampler']]['output'] for c in mine['channels']
                   if c['target']['node'] == node and c['target']['path'] == 'rotation')
        m.put(dst, old.get(src).astype(float))


def solve(path, check_only=False, rev=None):
    m = Model(path)
    if rev:
        restore(m, path, rev)
    clip = 'idle_loop'
    key = path.stem
    base = m.sample(clip, 0.)
    report = {}
    _, allowed = through_clip(m, clip, {})
    turns = {}
    for side in 'LR':
        start = arm_angle(m, base, side)
        # Swinging the hand back beside the thigh was tried: the hips are wider
        # there than in front, so it allows less inward turn, not more.
        back = 0.
        want = max(0., start-TARGET[key])
        lo, hi = 0., want
        # Largest turn up to the target that keeps the clearance through the clip.
        for _ in range(12):
            mid = (lo+hi)/2 if hi-lo > .05 else hi
            near, deep = through_clip(m, clip, {**turns, side: (mid, back)})
            if near >= CLEAR and deep <= allowed:
                lo = mid
                if mid == hi:
                    break
            else:
                hi = mid
        turns[side] = (lo, back)
        report[side] = (start, lo, back)
    if check_only:
        return m, report
    a = m.clip(clip)
    for side in 'LR':
        node = m.names['Arm'+side]
        _, local = turned(m, clip, side, report[side][1], report[side][2])
        for ch in a['channels']:
            if ch['target']['node'] == node and ch['target']['path'] == 'rotation':
                s = a['samplers'][ch['sampler']]
                keys = m.get(s['output']).astype(float)
                m.put(s['output'], np.array([mat_quat(local @ quat_mat(k)) for k in keys]))
    return m, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--only', nargs='*', default=list(TARGET))
    parser.add_argument('--check', action='store_true', help='report without writing')
    parser.add_argument('--from', dest='rev', help='restore the arm keys of this git revision first')
    args = parser.parse_args()
    for key in args.only:
        path = CAST/f'{key}.glb'
        before = digest(path)
        m, rep = solve(path, args.check, args.rev)
        final = m.sample('idle_loop', 0.)
        text = ', '.join(f'{s} {a:.1f}° → {arm_angle(m, final, s):.1f}° (in {t:.1f}°, back {b:.1f}°)' for s, (a, t, b) in rep.items())
        near, deep = through_clip(m, 'idle_loop', {})
        print(key, text, f'clearance {near*1000:.1f} mm, sunk points {deep}', 'input', before[:12])
        if not args.check:
            m.save(path)


if __name__ == '__main__':
    main()
