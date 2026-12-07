"""Where the approved-sheet rebuild reads and writes, and which item it builds. Set by build.py through the environment."""
import os
from items import ITEMS, TEMPLATE_COMMIT

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
ITEM = os.environ.get('APPROVED_ITEM', 'r01')
CFG = ITEMS[ITEM]
WORK = os.environ.get('APPROVED_WORK', os.path.join(ROOT, 'build', 'approved', ITEM))
SHEET = os.environ.get('APPROVED_SHEET', os.path.join(WORK, ITEM.upper() + '.jpg'))
TEMPLATE = os.environ.get('APPROVED_TEMPLATE', os.path.join(ROOT, 'assets', 'characters', CFG['id'] + '.glb'))
FACE_MODEL = os.environ.get('APPROVED_FACE_MODEL', os.path.join(WORK, 'face_landmarker.task'))
PANELS = CFG['panels']
