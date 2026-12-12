"""Reject landmarks that project through an open mouth or past the cheek to the back of the skull."""
import json
from pathlib import Path

def visible_hits():
    path = Path('template_landmarks.json')
    data = json.loads(path.read_text())
    points = data['points']
    misses = [i for i, p in enumerate(points) if p[2] > -.050]
    for i in misses:
        points[i] = [float('nan')]*3
    path.write_text(json.dumps(data))
    print('Discarded', len(misses), 'backfacing template hits')

if __name__ == '__main__':
    visible_hits()
