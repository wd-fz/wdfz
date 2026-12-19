"""Bring the standing arms of the playable cast closer to the approved fronts.

R01–R05 show the arms hanging beside the thighs. The shipped idle clip holds
the upper arms 9–20 degrees out from the body. Only the two static ArmL/ArmR
keys of `idle_loop` change: each upper arm turns towards the body about the
body's forward axis, through the shoulder. Every other channel, the skin, the
mesh and the other clips are untouched.

The turn is limited by clearance: the skinned hand, fingers and forearm must
stay at least CLEAR metres from the skinned thighs, hips and clothing.
"""
import argparse
from pathlib import Path
import sys

import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gltf import Model, axis_angle, digest, mat_quat, quat_mat  # noqa: E402

ROOT = Path(__file__).resolve().parents[4]
CAST = ROOT/'assets/characters/approved'
# Target upper-arm angle from vertical, in degrees, read from the R01–R05 fronts.
TARGET = {'lin': 8.5, 'shen': 8.5, 'qiao': 6.5, 'class_boy': 7.0, 'class_girl': 7.0}
CLEAR = .003
ARM = ['HandL', 'FingersL', 'ElbowL', 'HandR', 'FingersR', 'ElbowR']
BODY = ['Hips', 'ThighL', 'ThighR', 'KneeL', 'KneeR', 'Spine']


def arm_angle(m, pose, side):
    w = m.world(pose)
    a = w[m.names['Arm'+side]][:3, 3]
    e = w[m.names['Elbow'+side]][:3, 3]
    d = e-a
    return np.degrees(np.arctan2(abs(d[0]), -d[1]))


def turned(m, clip, side, degrees, back=0.):
    """Copy of the idle pose with one upper arm turned towards the body and,
    optionally first swung back."""
    pose = m.sample(clip, 0.)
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


def solve(path, check_only=False):
    m = Model(path)
    clip = 'idle_loop'
    key = path.stem
    base = m.sample(clip, 0.)
    report = {}
    for side in 'LR':
        start = arm_angle(m, base, side)
        # Swinging the hand back beside the thigh was tried: the hips are wider
        # there than in front, so it allows less inward turn, not more.
        back = 0.
        want = max(0., start-TARGET[key])
        lo, hi = 0., want
        # Largest turn up to the target that keeps the clearance.
        for _ in range(12):
            mid = (lo+hi)/2 if hi-lo > .05 else hi
            pose, _ = turned(m, clip, side, mid, back)
            if clearance(m, pose) >= CLEAR:
                lo = mid
                if mid == hi:
                    break
            else:
                hi = mid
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
    args = parser.parse_args()
    for key in args.only:
        path = CAST/f'{key}.glb'
        before = digest(path)
        m, rep = solve(path, args.check)
        final = m.sample('idle_loop', 0.)
        text = ', '.join(f'{s} {a:.1f}° → {arm_angle(m, final, s):.1f}° (in {t:.1f}°, back {b:.1f}°)' for s, (a, t, b) in rep.items())
        print(key, text, f'clearance {clearance(m, final)*1000:.1f} mm', 'input', before[:12])
        if not args.check:
            m.save(path)


if __name__ == '__main__':
    main()
