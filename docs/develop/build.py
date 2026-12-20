"""Generate the public dashboard from reviewed summaries and the canonical status table."""
from pathlib import Path
import json, re, shutil, sys, os

root = Path(__file__).resolve().parents[2]
src = root / 'docs/develop'
dest = Path(sys.argv[1])
dest.mkdir(parents=True, exist_ok=True)
review = 'review/2026-12-07.md'
lines = (root/review).read_text().splitlines()
meta = json.loads((src/'records.json').read_text())
rows = []
for i, line in enumerate(lines, 1):
    cells = [x.strip() for x in line.strip('|').split('|')]
    if len(cells)<5 or not re.fullmatch('R-[0-9]+', cells[0]) or cells[1] not in ['P0','P1','P2']:
        continue
    key, priority, state = cells[:3]
    if state not in ['已完成','待验证','未完成','待完成']:
        raise ValueError(line[:25])
    item = meta.pop(key)
    # Never publish raw review history, issue bodies or unreviewed Markdown.
    rows.append(dict(item,id=key,priority=priority,original=state,
                     status='未完成' if state=='待完成' else state,line=i))
if meta or not rows:
    raise ValueError(f'Check review IDs: {list(meta)}')
for name in ['index.html','style.css','app.js']:
    shutil.copyfile(src/name,dest/name)
(dest/'data.json').write_text(json.dumps(dict(rows=rows,review=review,
    sha=os.getenv('GITHUB_SHA','main')),ensure_ascii=False,indent=2))
