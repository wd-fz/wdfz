"""Where the approved-sheet rebuild reads and writes. Set by build_r01.py through the environment."""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
WORK = os.environ.get('APPROVED_WORK', os.path.join(ROOT, 'build', 'approved', 'r01'))
SHEET = os.environ.get('APPROVED_SHEET', os.path.join(WORK, 'R01.jpg'))
TEMPLATE = os.environ.get('APPROVED_TEMPLATE', os.path.join(ROOT, 'assets', 'characters', 'lin.glb'))
FACE_MODEL = os.environ.get('APPROVED_FACE_MODEL', os.path.join(WORK, 'face_landmarker.task'))
